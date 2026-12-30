"""Texture baking: every pixel knows its place on the machine, paint is applied in 3D."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from meshlib import raster, texel, noise, sky, norm, A, corner, impose, areas, touch, weld, pairs
import model as M, rivets, unwrap, hipoly

BUMP = 1024          # side of the normal map: 27 of the PR aircraft have it so
GREEN, BROWN, AQUA = A(80, 88, 63), A(112, 73, 52), A(120, 142, 144)      # side and patches from photos of No. 569, underside pale grey-blue as on the Hungarian and Albanian machines
PALE, TOPB = A(166, 170, 166), A(54, 56, 54)      # mechanical parts light grey (struts, hub, blade undersides), blade tops dark
# brown bands: for each side a row (height, front edge z, rear edge z); linear between rows
BANDS = {-1: [((-1.0, 2.7, 1.45), (-.3, 3.30, 1.35), (.3, 3.10, 1.25), (.9, 2.75, 1.20), (1.3, 2.50, 1.05), (2.2, 2.45, .95)),
              ((-1.0, -.75, -2.10), (-.3, -.85, -2.25), (.4, -.95, -2.50), (.9, -1.05, -2.95), (1.3, -1.20, -3.55), (1.8, -1.35, -3.95)),
              ((.6, -6.35, -7.75), (1.3, -6.60, -8.05), (1.9, -6.80, -8.30))],
         1: [((-1.0, 2.9, 1.00), (-.45, 3.45, 1.02), (-.1, 3.50, 1.05), (.3, 3.05, 1.10), (.9, 2.70, 1.15), (1.3, 2.50, 1.05), (2.2, 2.45, .95)),
             ((-1.0, -.95, -1.95), (-.3, -.80, -2.25), (.4, -1.00, -2.80), (.9, -1.20, -3.40), (1.3, -1.30, -3.85), (1.8, -1.35, -3.95)),
             ((.6, -6.20, -7.55), (1.3, -6.50, -7.95), (1.9, -6.80, -8.30))]}

# separate patches: height, z, half-sizes along y and z, tilt, +1 brown / -1 green
SPOTS = {-1: [(-.35, .35, .30, .42, .7, 1), (.75, -2.55, .24, .38, -.9, -1), (.95, -4.35, .20, .30, .5, 1), (-.25, 2.35, .26, .30, .8, -1), (1.15, -10.2, .4, .42, .8, 1), (-.05, 3.95, .30, .24, .4, 1)],
         1: [(-.45, -.05, .26, .34, -.8, 1), (-.25, -1.65, .28, .30, .9, -1), (1.15, -2.55, .22, .45, .8, -1), (.45, -3.55, .26, .28, -.6, 1), (1.10, -9.4, .4, .50, -.8, 1), (1.2, -5.15, .3, .30, .7, 1), (.45, 3.75, .22, .26, -.6, 1)]}


SCHEME = "mil"          # "nva" - Vietnamese machine, see vietnam()
VGREEN, VWHITE, VRED, VYEL = A(66, 72, 56), A(188, 189, 180), A(158, 38, 30), A(214, 172, 44)


class Noise:
    def __init__(self, seed): self.t = np.random.default_rng(seed).random((32, 32, 32)).astype(np.float32)
    def __call__(self, P, f):
        return noise(P, f, self.t)
    def fbm(self, P, f, n=4): return sum(self(P, f * 2 ** k) * .5 ** k for k in range(n)) / sum(.5 ** k for k in range(n))


sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


def texels(charts, meshes, sheet, W, H, SS=1):
    """Map: pixel -> point on the machine, normal, chart. The first chart placed wins."""
    names = [n for n, c in charts.d.items() if c["sheet"] == sheet]; ix = {n: i for i, n in enumerate(names)}
    P = np.zeros((H, W, 3)); N = np.zeros((H, W, 3)); K = np.full((H, W), -1, np.int32)
    for m, off in meshes:
        E = []
        for g in m.g:
            pts, st, F, ch = g[0], g[1], g[2], g[3]
            if ch not in ix: continue
            uv = charts.uv(ch, st) * [W, H]; p0 = pts + np.asarray(off.get(g[5], (0, 0, 0))); V, I = corner(p0, uv, F, 0, 60 if g[6] < 60 else g[6]); impose(V, p0, g[7])
            texel(V[:, 7:9][I], V[:, :6][I], ix[ch], P, N, K); E.append((V[:, 7:9][I], V[:, :6][I], ix[ch]))
        if E: rims(E, P, N, K)
    return names, P, N, K


def rims(E, P, N, K):
    """Pixels that a triangle touches without covering their middle. The texture filter reads them too, and a sharp corner may hold no middle of a pixel at all: left free, such a place takes the colour of
    the part that happens to lie beside it on the sheet - a coloured dot in the middle of a cap, a dark tip on a narrow triangle."""
    H, W = K.shape; uv, V = (np.concatenate([e[i] for e in E]).astype(float) for i in (0, 1)); ch = np.repeat(np.concatenate([np.full(len(e[0]), e[2]) for e in E]), 3)
    a, b, p, q = uv.reshape(-1, 2), np.roll(uv, -1, 1).reshape(-1, 2), V.reshape(-1, 6), np.roll(V, -1, 1).reshape(-1, 6); n = np.ceil(np.linalg.norm(b - a, axis=1) * 2).astype(int) + 1; r = np.repeat(np.arange(len(n)), n); s = ((np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)) / np.maximum(n[r] - 1, 1))[:, None]
    x, y = np.floor(a[r] + (b - a)[r] * s).astype(int).T; k = np.clip(y, 0, H - 1) * W + np.clip(x, 0, W - 1); ok = (x >= 0) & (x < W) & (y >= 0) & (y < H) & (K.reshape(-1)[k] < 0); k, r, s = k[ok], r[ok], s[ok]; k, i = np.unique(k, return_index=True); X = p[r[i]] + (q - p)[r[i]] * s[i]
    P.reshape(-1, 3)[k] = X[:, :3]; N.reshape(-1, 3)[k] = norm(X[:, 3:]); K.reshape(-1)[k] = ch[r[i]]


def remember(sheet, P, K, names):
    """Which chart and which point of the machine (in half millimetres) every pixel was painted for. uvmatch.py looks the finished meshes up in it."""
    f = Path(__file__).parents[2] / f"work/mi4uv/{sheet}_at.npz"; f.parent.mkdir(parents=True, exist_ok=True); np.savez(f, P=np.clip(np.round(P * 2000), -32768, 32767).astype(np.int16), K=K.astype(np.int16), names=np.array(names))


def dilate(a, mask, n=6):
    a = a.copy(); m = mask.copy()
    for _ in range(n):
        for d, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            r = np.roll(a, d, ax); rm = np.roll(m, d, ax); k = rm & ~m; a[k] = r[k]; m = m | k
    return a, m


def ao(P, N, tris, n=90, res=640, reach=None, down=.55):
    """Share of open sky (or of nearby space when reach is set)."""
    i = np.arange(n) + .5; y = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; D = np.stack([np.cos(a) * np.sqrt(1 - y * y), y, np.sin(a) * np.sqrt(1 - y * y)], 1)
    lo, hi = tris.reshape(-1, 3).min(0), tris.reshape(-1, 3).max(0); c = (lo + hi) / 2; R = np.linalg.norm(hi - lo) / 2; J = []
    for d in D: u = norm(np.cross(d, A(.3, .1, .95))); J.append((d, u, np.cross(d, u), 1. if d[1] > 0 else down))
    with ThreadPoolExecutor(6) as ex: w, s = map(sum, zip(*ex.map(lambda q: sky(P, N, tris, c, R, res, q, reach), [J[i::6] for i in range(6)])))
    return s / np.maximum(w, 1e-6)


def soften(v, m, k, r=5):
    """Blur along the UV: removes sawteeth from the grid used for shading. Neighbouring charts do not mix."""
    K = np.full(m.shape, -1); K[m] = k; X = np.zeros(m.shape); X[m] = v
    for _ in range(2):
        for ax in (0, 1):
            s, w = X * m, m.astype(float)
            for d in range(1, r + 1):
                for e in (-d, d): q = (np.roll(K, e, ax) == K) & m; s = s + np.roll(X, e, ax) * q; w = w + q
            X = s / np.maximum(w, 1)
    return X[m]


def cuts(m0, off, charts, sheet, W, H):
    """Where the UV cuts through one smooth surface: pixels just inside both sides of the cut, in pairs that show the same place."""
    P, N, U = [], [], []
    for g in m0.g:
        if charts.d.get(g[3], {}).get("sheet") == sheet: p = g[0] + np.asarray(off.get(g[5], (0, 0, 0))); V, I = corner(p, charts.uv(g[3], g[1]) * [W, H], g[2], 0, 60 if g[6] < 60 else g[6]); impose(V, p, g[7]); V = V.astype(float); P.append(V[:, :3][I]); N.append(V[:, 3:6][I]); U.append(V[:, 7:9][I])
    P, N, U = map(np.concatenate, (P, N, U)); i, a, j, b, same = pairs(weld(P))[1]; c, d = np.where(same, b, (b + 1) % 3), np.where(same, (b + 1) % 3, b); e = (a + 1) % 3
    k = (np.maximum(np.abs(U[i, a] - U[j, c]).max(1), np.abs(U[i, e] - U[j, d]).max(1)) > .05) & ((N[i, a] * N[j, c]).sum(1) > .97) & ((N[i, e] * N[j, d]).sum(1) > .97); i, a, e, j, c, d = (q[k] for q in (i, a, e, j, c, d))
    A1, B1, A2, B2 = U[i, a], U[i, e], U[j, c], U[j, d]; n = np.ceil(np.maximum(np.linalg.norm(B1 - A1, axis=1), np.linalg.norm(B2 - A2, axis=1))).astype(int) + 1; r = np.repeat(np.arange(len(n)), n); s = ((np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + .5) / n[r])[:, None]
    def inside(A_, B_, C_): q = (B_ - A_)[:, ::-1] * [-1, 1]; q = norm(q) * np.sign((q * (C_ - (A_ + B_) / 2)).sum(1))[:, None]; p = np.floor(A_[r] + (B_ - A_)[r] * s + q[r] * .5).astype(int); return np.clip(p[:, 1], 0, H - 1), np.clip(p[:, 0], 0, W - 1)
    return inside(A1, B1, U[i, 3 - a - e]), inside(A2, B2, U[j, 3 - c - d])


def level(v, m, K, S, r=8):
    """The shade runs on over the cuts of the UV. soften() blurs inside one chart, so at its edge it takes the mean from one side only and leaves a step. Both sides are pulled to their common value, and the pull fades within r pixels."""
    X = np.zeros(m.shape); X[m] = v; H, W = m.shape; a, b = S; k = m[a] & m[b]; a, b = [q[k] for q in a], [q[k] for q in b]; d = (X[b[0], b[1]] - X[a[0], a[1]]) / 2; at, val, wt = [], [], []
    for y in range(-r, r + 1):
        for x in range(-r, r + 1):
            w = 1 - np.hypot(x, y) / (r + 1)
            if w <= 0: continue
            for (p, q), e in ((a, d), (b, -d)): u, t = np.clip(p + y, 0, H - 1), np.clip(q + x, 0, W - 1); ok = K[u, t] == K[p, q]; at.append((u * W + t)[ok]); val.append(e[ok]); wt.append(np.full(ok.sum(), w * w))
    at, val, wt = map(np.concatenate, (at, val, wt)); s = np.bincount(at, wt, H * W); top = np.zeros(H * W); np.maximum.at(top, at, wt); return (X + (np.bincount(at, val * wt, H * W) / np.maximum(s, 1e-9) * np.sqrt(top)).reshape(H, W))[m]


def beside(charts, meshes, W, H, P3, N3, K, n=8):
    """Texels right beside a UV edge are blended into the edge by the texture filter. Far LODs put points from inside the hull there, and the cut shows as a dotted line.
    Such texels repeat the point and the normal of the nearest LOD0 texel, so both sides of a cut get the same paint. A free texel goes to the piece it lies closest to, whatever that piece is: otherwise the hull ran into the tips of small pieces packed beside it and left dark strokes there. Returns where rivets would be cut in half."""
    k0 = texels(charts, meshes[:1], "ext", W, H)[3]; whole = M.Mesh(charts); M.barrel(whole, 0); charts.d.pop("body", None); unwrap.split(whole); hole = texels(charts, [(whole, {})], "ext", W, H)[3] >= 0          # windows and doors that far LODs only paint must stay as they are
    near = (k0 >= 0) & (k0 == K); X, got = dilate(np.concatenate([P3, N3, K[..., None]], 2) * near[..., None], near, n); Y = dilate(K[..., None].astype(float), K >= 0, n)[0][..., 0]; f = got & ~near & ~hole & ((X[..., 6] == K) | (K < 0) & (Y == X[..., 6])); P3[f] = X[f, :3]; N3[f] = X[f, 3:6]; K[f] = X[f, 6].astype(int)
    off = ~near; return dilate(off[..., None], off, 2)[1] & np.isin(K, np.unique(k0[k0 >= 0]))


def slitlight(v, charts, meshes, W, H, m, K, P, n=40):
    """Far LODs fill the slits between UV petals with faces that run inside the hull and come out dark. Give those texels the shading of the nearest LOD0 texel, so no dark line follows the cuts."""
    near = texels(charts, meshes[:1], "ext", W, H)[3] == K; body = np.isin(K, [i for i, q in enumerate(q for q, c in charts.d.items() if c["sheet"] == "ext") if q.startswith(("body@", "boom@", "earL@"))])
    z = np.zeros(m.shape); z[m] = P[:, 2]; far = m & body & ~near & ((z < unwrap.ZK + .02) | (z > 1.2)); X = np.zeros((*m.shape, 1)); X[m, 0] = v; ok = near & m; Y, got = dilate(X, ok, n); X[far & got] = Y[far & got]; return X[m, 0]


line = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
box2 = lambda a, a0, a1, b, b0, b1, e=.006: sm(a0 - e, a0 + e, a) * (1 - sm(a1 - e, a1 + e, a)) * sm(b0 - e, b0 + e, b) * (1 - sm(b1 - e, b1 + e, b))


def screws(P, on):
    """Rows for rivets.place(): one row of screws along the middle of every strap over the posts of the canopy (photos 54, 228)."""
    Q = np.abs(P) * [1, 0, 1] + P * [0, 1, 0]; B, R = np.abs(np.array(M.HB)), np.abs(np.array(M.HR)); o = []
    for i in (1, 2, 3, 5):
        d = norm(R[i] - B[i]); f = [norm(np.cross(B[j + 1] - B[j], d)) for j in (i - 1, i)]; t = norm(np.cross(d, sum(q * np.sign(q @ [1., .5, 1.5]) for q in f))); v = Q - B[i]; o.append((v @ t, on & (np.linalg.norm(v - (v @ d)[:, None] * d, axis=1) < .035), .055))
    return o


def toward(P, L):
    """Distance from the points to a polyline."""
    d = np.full(len(P), 9.)
    for a, b in zip(L, L[1:]): e = b - a; s = np.clip((P - a) @ e / (e @ e), 0, 1); d = np.minimum(d, np.linalg.norm(P - a - s[:, None] * e, axis=1))
    return d


def over_line(P, L):
    """How high the points lie over the nearest place of a polyline."""
    d, h = np.full(len(P), 9.), np.zeros(len(P))
    for a, b in zip(L, L[1:]): e = b - a; s = np.clip((P - a) @ e / (e @ e), 0, 1); q = P - a - s[:, None] * e; r = np.linalg.norm(q, axis=1); k = r < d; d[k], h[k] = r[k], q[k, 1]
    return h


def rounded(q, u, v, r):
    """Distance to a convex quadrilateral with rounded corners: negative inside."""
    q = np.asarray(q, float); c = q.mean(0); o = []
    for a, b in zip(q, np.roll(q, -1, 0)):
        n = np.array([b[1] - a[1], a[0] - b[0]]); n /= np.linalg.norm(n); n *= np.sign(n @ (a - c)); o.append((u - a[0]) * n[0] + (v - a[1]) * n[1] + r)
    o = np.sort(np.array(o), 0)[-2:]; return np.hypot(np.maximum(o[0], 0), np.maximum(o[1], 0)) + np.minimum(o[1], 0) - r


def rim(a, a0, a1, b, b0, b1, w=.008):
    return box2(a, a0 - w, a1 + w, b, b0 - w, b1 + w) - box2(a, a0 + w, a1 - w, b, b0 + w, b1 - w)


MAINLEG = ("oleo", "oleo_cap", "varm", "varm_cap", "axle", "axle_cap", "axlek", "brktl", "brktp", "brktq", "brkth", "collar", "collar2", "collarb", "foot", "hosef2"); NOSELEG = ("nleg", "nleg2", "nbr", "fork", "naxle", "naxlek", "ncol", "nfoot", "nfoot2", "nleg_cap", "nbr_cap", "fork_cap", "naxle_cap", "pitot", "pitot_cap"); GEAR = MAINLEG + NOSELEG + ("foot",)          # legs in the colour of the belly, as on the Polish museum machine

GOND = ("gond", "gtub", "gbot", "grim", "grimt", "gplate", "gpane", "gpanc", "grail", "grailc", "gpend", "gpipe", "gpipe_cap", "gknob", "gant", "gfar", "gport")
FINJ, STABJ = (1.42, 1.90, 2.30), (.46, .78)          # joints of the fin by height, of the stabilizer by distance from the axis
SHADE = dict(arm=(136, 131, 116), horn=(136, 131, 116), swarm=(136, 131, 116), rod2=(142, 139, 126), eye=(142, 139, 126), swash=(134, 131, 120), hub=(138, 134, 122), grip=(150, 149, 142), comb=(128, 133, 136), pin=(108, 104, 98), dcap=(158, 160, 157), dcap2=(142, 139, 126))          # hub: warm forgings, pale covers, blue-grey steel combs (photos 42, 43, 56, 62)
HATCH = ((-1, 1.36, 1.60, -.63, -.46), (-1, -.98, -.66, -.36, -.08), (-1, 1.035, 1.175, .25, .43), (1, 1.18, 1.58, -.30, .02), (1, -.98, -.66, -.36, -.05), (1, -2.58, -2.36, .12, .40), (-1, -2.58, -2.36, .10, .36))      # hatches: side, z, z, y, y. Nothing may stand in front of them, check.py measures it


def letters(txt, u, v, h):
    """Share of paint of a line of block letters h metres high, centred at u = v = 0 (u to the right, v up)."""
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 96); a, b, c, d = f.getbbox(txt); im = Image.new("L", (c - a + 8, d - b + 8)); ImageDraw.Draw(im).text((4 - a, 4 - b), txt, 255, font=f); I = np.asarray(im) / 255.; k = (d - b) / h
    x, y = np.round(u * k + I.shape[1] / 2).astype(int), np.round(I.shape[0] / 2 - v * k).astype(int); ok = (x >= 0) & (y >= 0) & (x < I.shape[1]) & (y < I.shape[0]); o = np.zeros(len(u)); o[ok] = I[y[ok], x[ok]]; return o


def vietnam(P, N, hull, boom):
    """Vietnamese Mi-4 No. 151D from photos in the Hanoi museum (work/reference/mi4_vietnam): the flag before the tail boom and the number on it, white because red is lost on the green. The real one has blue sides, a white line and a black nose; the user wants it dark green all over."""
    x, y, z = P.T; f = Noise(6); big, fine = f.fbm(P, .8, 3), f.fbm(P, 7, 3); u = z * np.sign(x)          # u - to the right for a viewer standing at that side
    c = VGREEN * (1 + (big[:, None] - .5) * .22 + (fine[:, None] - .5) * .10)
    def on(q, v): nonlocal c; q = np.clip(q, 0, 1)[:, None]; c = c * (1 - q) + v * (.92 + .16 * fine[:, None]) * q
    side = hull * (np.abs(x) > .12)
    on(box2(z, -3.10, -2.38, y, .985, 1.43, .003) * side, VRED); a, v = (z + 2.74), (y - 1.205); an = np.arctan2(a, v) / (2 * np.pi / 5); an = np.abs(an - np.round(an)) * 2 * np.pi / 5; rr = np.hypot(a, v); R, q = .155, .155 * .382; n_ = A(q * np.sin(np.pi / 5), q * np.cos(np.pi / 5) - R); s_ = rr * np.sin(an) * -n_[1] + (rr * np.cos(an) - R) * n_[0]; on((1 - sm(-.003, .003, s_ / np.hypot(*n_))) * (rr < .2) * side, VYEL)          # flag with a five-pointed star
    on(letters("151D", u + 5.02 * np.sign(x), y - 1.10, .22) * boom * (np.abs(x) > .05), VWHITE * .85); return c


def ridge(z):
    """Distance from the axis to the edge where the cheeks under the nose meet the round hull."""
    q = np.linspace(M.GS, M.CHIN, 60); return np.interp(z, q, [M.under(v)[1] for v in q])


def gondola(P, nm, RP):
    """Rivets and joints of the gondola and of the belly around it (photos 36, 188, 228 and the close one of a Mi-4AV) -> rows for rivets.place() and the strength of the joints."""
    x, y, z = P.T; ax = np.abs(x); K = np.array(M.KEEL)[::-1]; Z = np.linspace(K[0, 0], K[-1, 0], 48); top = np.interp(z, Z, [M.hull_y(np.interp(q, K[:, 0], K[:, 2]), q) for q in Z]); T1 = M.hull_y(M.GW, M.GS)
    side, tub, plate, front, corner, belly = (nm == n for n in ("gond", "gtub", "gplate", "gpane", "gpanc", "body")); belly = belly & (y < -.45); wall = side | tub & (ax > M.EMB + .008); deep = y - np.where(tub, M.GB, np.interp(z, K[:, 0], K[:, 1]))
    L = float(np.hypot(M.GW - M.GX, M.GF - M.GS)); d, n = A(M.GX - M.GW, M.GF - M.GS) / L, A(M.GF - M.GS, M.GW - M.GX) / L; u = (ax - M.GW) * d[0] + (z - M.GS) * d[1]; v = (ax - M.GX) * n[0] + (z - M.GF) * n[1]          # along a corner pane from its rear edge, and outwards from it
    rows = [(z - q, side, RP) for q in (1.93, 1.30, 1.27, 1.112, .64, .23)] + [(y - top + .030, side & (z < 2.27), RP), (deep - .092, wall, RP)]
    rows += [(ax - M.EMB - .020, tub & (y < M.SILL - .036), RP), (u - .022, tub & (y < M.SILL - .036), RP), (y - M.SILL + .001, np.isin(nm, ["grail", "grailc"]), .05), (ax - M.GX + .012, front & (y > M.SILL + .015) & (y < M.GT - .035), .075), (y - M.GT + .013, front & (ax < M.GX - .03), .06), (u - .010, corner & (y > M.SILL + .015), .06), (y - (T1 + (M.GT - T1) * u / L) + .018, corner & (u > .02) & (u < L - .02), .05)]          # tub, rail under the glass, posts, upper frames
    lr = np.maximum(np.maximum(ax - M.EMB, y - M.OPEN[1]), M.OPEN[0] - y); rows += [(lr + .020, plate, RP), (ax - .128, plate & (lr < -.03), RP)]
    rows += [(z - M.GF - .026, belly & (ax < M.GX + .01), RP), (v - .028, belly & (ax >= M.GX) & (ax < M.GW + .02) & (z > M.GS - .01), RP), (ax - M.GW - .028, belly & (z < M.GS - .02) & (z > .74), RP), (ax - ridge(z) + .035, belly & (z > 2.46) & (z < 3.18), RP), (z - 2.98, belly & (ax < ridge(z) - .05), RP)]          # flange around the glass, edge of the cheeks, joint of the flat sheet
    patch = np.where(side & (x > 0), rounded([(.80, -1.10), (.80, -.93), (1.02, -.93), (1.02, -1.10)], z, y, .05), 9.); rows.append((patch + .018, side & (x > 0), RP))          # riveted patch on the right side only
    return rows, line(z, 1.14, .007) * side + line(deep, .066, .006) * wall + line(ax, .106, .005) * plate + line(patch, 0, .006) + line(z, 3.01, .007) * belly * (ax < ridge(z) - .01)


def leftside(P, N):
    """The camouflage of exterior() for loose points of the left side: the closed door of the CAS versions."""
    if SCHEME == "nva": return vietnam(P * [1, 1, 1], N, np.ones(len(P), bool), np.zeros(len(P), bool)) * (1 + .16 * np.clip(N[:, 1], -.3, 1))[:, None]
    n1, n2, n3 = Noise(4), Noise(9), Noise(21); x, y, z = P.T; big = n1.fbm(P * [1, 1, .8], .9, 3); fine = n2.fbm(P, 6, 4); fold = lambda v: 1 - np.abs(2 * v - 1) * 2
    broken = lambda Q: (n1.fbm(Q + 5.3, .85, 2) - .5) * 1.5 + fold(n2(Q + 1.7, 1.9)) * .20 + fold(n3(Q * [1, 1.2, 1] + 3.1, 4.3)) * .085 + (n2.fbm(Q, 6, 3) - .5) * .10
    Q = P * [0, 1, 1] - np.stack([np.abs(x), 0 * x, 0 * x], 1); d = np.max([np.minimum(np.interp(y, *np.array(b).T[[0, 1]]) - z, z - np.interp(y, *np.array(b).T[[0, 2]])) for b in BANDS[-1]], 0)
    for py, pz, ry, rz, tilt, sg in SPOTS[-1]:
        u, v = z - pz - (y - py) * tilt, y - py; g = (1 - np.hypot(u / rz, v / ry)) * min(ry, rz); d = np.maximum(d, g) if sg > 0 else np.minimum(d, -g)
    kb = sm(-.032, .032, d + broken(Q) * .62)[:, None]; c = GREEN * (1 - kb) + BROWN * kb; c = c * (1 + (big[:, None] - .5) * .22); c *= (1 + .16 * np.clip(N[:, 1], -.3, 1) + .2 * (fine - .5))[:, None]
    mud = np.clip(sm(.15, -.95, y) * (.20 + .8 * (fine - .4)), 0, 1)[:, None]; return c * (1 - .12 * mud) + A(86, 74, 55) * .12 * mud


def steep(b, m, K, dens):
    """Slope of a field per metre of the skin. Divided by it, a painted edge is equally soft everywhere; where the field is nearly level it would turn into a smudge."""
    F = np.zeros(m.shape); F[m] = b; s = []
    for ax in (0, 1):
        q = (np.roll(K, -1, ax) == K) & m; d = (np.roll(F, -1, ax) - F) * q; r = np.roll(d, 1, ax); w = np.roll(q, 1, ax); s.append((d + r) / np.maximum(q + w.astype(int), 1))
    return np.hypot(*s)[m] * dens[m]


def despeckle(b, m, K, P, dens, least=.06, cell=.025):
    """Drops specks of the brown field: lone islands (either colour) that show less than `least` square metres. Pieces of one island on neighbouring charts are told by common cells of space."""
    F = np.zeros(m.shape); F[m] = b; box = np.floor(P / cell).astype(np.int64) @ np.array([1, 4096, 4096 * 4096])
    for s in (1, -1):
        L = areas(m & (F * s > -.05), K)[m]; q = L >= 0; _, ix = np.unique(L[q], return_inverse=True); ix = ix.reshape(-1); own = np.arange(ix.max() + 1); size = np.bincount(ix, (F[m][q] * s > 0) / dens[m][q] ** 2)
        pair = np.unique(np.stack([box[q], ix], 1), axis=0); same = pair[1:, 0] == pair[:-1, 0]; link = np.unique(pair[np.append(same, False)][:, 1] * len(own) + pair[1:][same][:, 1])
        for _ in range(12): np.minimum.at(own, link // len(own), own[link % len(own)]); np.minimum.at(own, link % len(own), own[link // len(own)])
        k = np.bincount(own, size, len(own))[own][ix] < least; f = F[m]; at = np.nonzero(q)[0][k]; f[at] = -.05 * s; F[m] = f
    return F[m]


HEEL = -11.20          # last joint of the boom, behind it the heel under the fin is one piece (photos 13, 14)
FLUSH = ("body", "roof", "win", "skirt", "tailcap", "jamb"); SKINS = FLUSH + ("boom", "fin", "stab")          # FLUSH go on into one another and throw no contact shade


def contact(m0, names, P, N, k, reach=.085):
    """Short-range shade on the skin beside the parts that stand on it: brackets, handles, braces, intakes, gondola. The wide shading of ao() does not see things smaller than 5 cm.
    Returns it with the mask of the pixels that lie under such a part."""
    skin = np.array([n.startswith(SKINS) for n in names])[k]; at = np.nonzero(skin)[0]; X, Y = P[at], N[at]; cell = np.floor(X / .25).astype(int); lo = cell.min(0); D = cell.max(0) - lo + 1; key = np.ravel_multi_index((cell - lo).T, D); o = np.argsort(key, kind="stable"); key = key[o]; shade = np.ones(len(P)); under = np.zeros(len(P), bool)
    def one(T):
        a, b = T.min((0, 1)) - reach, T.max((0, 1)) + reach; u, v = np.clip(np.floor(a / .25).astype(int) - lo, 0, D - 1), np.clip(np.floor(b / .25).astype(int) - lo, 0, D - 1); K_ = np.ravel_multi_index(np.stack(np.meshgrid(*[np.arange(p, q + 1) for p, q in zip(u, v)], indexing="ij")).reshape(3, -1), D)
        i = np.concatenate([o[np.searchsorted(key, q):np.searchsorted(key, q, "right")] for q in K_]); i = i[((X[i] > a) & (X[i] < b)).all(1)]; return i, touch(X[i], Y[i], T, reach) if len(i) else np.zeros(0)
    parts = [g[0][g[2]].astype(float) for g in m0.g if g[4] == "ext" and g[5] == 0 and not g[3].startswith(FLUSH)]
    with ThreadPoolExecutor(6) as ex:
        for i, s in ex.map(one, parts): shade[at[i]] *= 1 - .62 * s; under[at[i]] |= s > .62          # a wall beside the point hides half of its sky, only a cover hides more
    return shade, under


def uncover(v, under, m, K, n=24):
    """Pixels under a part would be almost black, and a sliver of them shows as a dotted line along its edge. They repeat the shade of the nearest open pixel of the same chart."""
    X = np.zeros((*m.shape, 2)); X[m, 0] = v; X[..., 1] = K; ok = m.copy(); ok[m] = ~under; Y, got = dilate(X * ok[..., None], ok, n); f = m & ~ok & got & (Y[..., 1] == K); X[f] = Y[f]; return X[m, 0]


def slopes(h, m, K, dens):
    """Relief height in metres -> slope along u and v, metre per metre. Zero at chart edges."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 * dens; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2 * dens; same = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    same &= (np.roll(K, 1, 1) == K) & (np.roll(K, -1, 1) == K) & (np.roll(K, 1, 0) == K) & (np.roll(K, -1, 0) == K); return gx * same, gy * same, same


def lit(P3, gx, gy, same):
    """Light from above on the relief, for the colour sheet: -.26 to .26."""
    yy = P3[..., 1]; ux, uy = (np.roll(yy, -1, 1) - np.roll(yy, 1, 1)) * same, (np.roll(yy, -1, 0) - np.roll(yy, 1, 0)) * same; ul = np.maximum(np.hypot(ux, uy), 1e-6); return np.clip(-(gx * ux + gy * uy) / ul * .8, -.26, .26)


def crevice(h, K, r=4, deep=.012):
    """Shade beside baked parts: how much higher the surroundings within r pixels are, 0..1."""
    s, w = np.zeros_like(h), np.zeros_like(h)
    for a in range(-r, r + 1):
        for b in range(-r, r + 1):
            if a * a + b * b <= r * r: q = np.roll(K, (a, b), (0, 1)) == K; s += np.roll(h, (a, b), (0, 1)) * q; w += q
    return np.clip((s / np.maximum(w, 1) - h) / deep * 2, 0, 1)


def normals(gx, gy, k=1.):
    return norm(np.stack([-np.clip(gx, -.9, .9) * k, -np.clip(gy, -.9, .9) * k, np.ones_like(gx)], -1))


def density(charts, names, K):
    d = np.ones(K.shape) * 90
    for i, n in enumerate(names): q = charts.d[n]; r = q["rect"]; d[K == i] = max(r[2], r[3]) / max(q["w"], q["h"])
    return d


def ground(charts, meshes, tris, W, H):
    """The part of the exterior that does not depend on the paint scheme: points, normals, charts and shading of the pixels. Made once for both sheets."""
    names, P3, N3, K = texels(charts, meshes, "ext", W, H); remember("ext", P3, K, names); edge_ = beside(charts, meshes, W, H, P3, N3, K); m = K >= 0; P, k = P3[m], K[m]; S = cuts(*meshes[0], charts, "ext", W, H)
    return names, P3, N3, K, edge_, level(soften(slitlight(ao(P, N3[m], tris), charts, meshes, W, H, m, K, P), m, k), m, K, S), level(uncover(*contact(meshes[0][0], names, P, N3[m], k), m, K), m, K, S), hipoly.bake(meshes[0][0].hi, names, P3, N3, K), hipoly.bevels(meshes[:1], charts, names, P3, K, lambda g: charts.d[g[3]]["mat"] in ("metal", "step") and not g[3].startswith(("swash", "rod")), .006)


def layers(m, flat, dark, up):
    """What the outside sheet is multiplied from, for a new paint in Photoshop or GIMP: paint x shade x relief. export.py puts them into the archive."""
    X = np.zeros((*m.shape, 4)); X[m] = np.concatenate([np.clip(flat, 0, 255), np.clip(dark, 0, 1)[:, None] * 255], 1); X, _ = dilate(X, m, 16); f = Path(__file__).parents[2] / "work/mi4uv/layers.npz"; f.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(f, paint=np.round(X[..., :3]).astype(np.uint8), shade=np.round(X[..., 3]).astype(np.uint8), relief=np.clip(np.round(128 * (1 + up)), 0, 255).astype(np.uint8))


def exterior(charts, meshes, base, W, H):
    names, P3, N3, K, edge_, shade, near_, D_, bev = base; m = K >= 0; P, N, k = P3[m], N3[m], K[m]; x, y, z = P.T; ax = np.abs(x)
    full = names; names = [n.split("@")[0] for n in full]          # pieces of the barrel are painted as one
    n1, n2, n3 = Noise(4), Noise(9), Noise(21); mat = np.array([charts.d[n]["mat"] for n in full])[k]; nm = np.array(names)[k]
    big = n1.fbm(P * [1, 1, .8], .9, 3); fine = n2.fbm(P, 6, 4); grain = np.random.default_rng(1).normal(0, 1, len(P))
    col = np.zeros((len(P), 3)); gl = np.full(len(P), 40.); h = np.zeros(len(P))
    # --- paint from photos: green sides, wide brown bands, pale grey-blue underside
    # broken edge: large band shift + kinks (folded noise gives corners) + fine raggedness; the pattern differs per side
    fold = lambda v: 1 - np.abs(2 * v - 1) * 2
    def broken(Q): return (n1.fbm(Q + 5.3, .85, 2) - .5) * 1.5 + fold(n2(Q + 1.7, 1.9)) * .20 + fold(n3(Q * [1, 1.2, 1] + 3.1, 4.3)) * .085 + (n2.fbm(Q, 6, 3) - .5) * .10
    def field(s, Q):
        d = np.max([np.minimum(np.interp(y, *np.array(b).T[[0, 1]]) - z, z - np.interp(y, *np.array(b).T[[0, 2]])) for b in BANDS[s]], 0)
        for py, pz, ry, rz, tilt, sg in SPOTS[s]:
            u, v = z - pz - (y - py) * tilt, y - py; g = (1 - np.hypot(u / rz, v / ry)) * min(ry, rz); d = np.maximum(d, g) if sg > 0 else np.minimum(d, -g)
        return d + broken(Q) * .62
    wob = broken(P); e = .022; q = sm(-.22, .22, x); lf = field(-1, P * [0, 1, 1] - np.stack([ax, 0 * ax, 0 * ax], 1))
    # the side windows share UV between the two sides: near them the right side follows the left pattern so the joint has no step
    near = sm(.55, .95, y) * sm(-.55, .30, z) * sm(2.75, 2.40, z) * sm(.2, .5, ax); q = q * (1 - near)
    dn = density(charts, full, K); brown = despeckle(lf * (1 - q) + field(1, P) * q, m, K, P, dn)
    kb = sm(-e, e, brown / np.clip(steep(brown, m, K, dn), .35, 3)); skinny = np.array([n in GEAR for n in names])[k] | np.isin(nm, ["fin", "stabL", "stabtip", "stabflat", "skid", "skid2", "skidp", "bar", "baredge", "visor", "sillbar", "roofL", "roofR"]); well = np.array([n.startswith("hoodw") for n in names])[k]; kb = kb * ~skinny * (1 - sm(1.16, 1.24, y) * sm(.35, .5, N[:, 2]) * (z > 1) * ~well) * (1 - sm(1.90, 1.96, y) * (z > .8))
    c = GREEN * (1 - kb[:, None]) + BROWN * kb[:, None]; c = c * (1 + (big[:, None] - .5) * .22)
    lowy = np.interp(z, (-4.262, -4.14, -3.9, -3.6, -3.3, -3.0, -2.45, -2.1, 2.4, 3.1, 3.5, 3.9), (.873, .79, .56, .22, -.12, -.42, -.78, -.82, -.80, -.70, -.76, -1.2)); wz = np.interp(z, (-3.6, -2.6, -2.2), (1, .6, .22))
    bz = np.array(M.BOOM)[::-1]; lowy = np.where(z < M.JOIN, np.interp(z, bz[:, 0], bz[:, 1] - .47 * bz[:, 3]), lowy); wz = np.where(z < -3.6, np.interp(z, (-7., -4.2, -3.6), (.35, .60, 1)), wz)          # along the boom it stays at the same share of its height
    kt = sm(-.045, .045, lowy - y + wob * .42 * wz) * (mat == "skin") * (nm != "fin")
    chin = np.where((nm == "body") & (z > M.GS) & (z < M.CHIN) & (y < -.45), ridge(z) + .02 - ax, -9.); kt = np.maximum(kt, sm(-.03, .03, np.minimum(chin, 3.16 - z) + wob * .16))          # the raised flat underside of the nose with its cheeks belongs to the belly
    kt = np.where(np.isin(nm, ["stabL"]), sm(.1, -.1, N[:, 1]), kt); kt = np.where(np.isin(nm, GOND), 1, kt); kt = np.where(np.array([n in MAINLEG + NOSELEG for n in names])[k], 1, kt)[:, None]
    c = c * (1 - kt) + AQUA * kt * (1 + (big[:, None] - .5) * .16)
    if SCHEME == "nva":
        own = np.isin(nm, GOND) | np.array([n in GEAR for n in names])[k]; c = vietnam(P, N, np.isin(nm, ["body", "boom"]), nm == "boom"); q = own | np.isin(nm, ["fin", "stabL"]); c[q] = (VGREEN * (1 + (big[:, None] - .5) * .22))[q]
    zs = [3.50, 1.64, .98, .20, -.55, -1.10, -2.30, -2.66, -3.30, M.JOIN] + list(np.arange(-4.95, -11., -.82)) + [HEEL]; qy = M.belt(z); sz = M.seam_z(y); body_ = nm == "body"; fore = (z >= sz) & body_          # panel joints
    lid1, lid2 = M.lids(z); cap = body_ & (z > -1.10) & (z < .20)          # hinged lids of the fairing: their lower joint and the one between them
    row = np.where(z > 3.5, (y > .06) * 2, np.where(fore, (y > .36) * 2, np.where(z > -3.6, np.digitize(y, [-.42]) + (y > qy) + (cap & (y > lid1)), 1 + ((y > qy) & (z > HEEL))))); pid = np.digitize(z, sorted(zs)) + 30 * row + 100 * fore + 200 * ((x > 0) & (row == 1))          # the tone changes only where there is a joint
    roof = np.isin(nm, ["roofL", "roofR"]); pid[roof] = np.digitize(.3, sorted(zs)) + 60          # the canopy roof goes on from the strip behind it
    pane3 = np.isin(nm, ["win3", "win4"]); under = body_ & (z > M.FRAME) & (y > M.rail(z)) & (z < 1.86); door = pane3 | under; pid[door] = 399          # the sliding door and the panel behind it are one sheet down to the rail, though the model has them on two charts
    tone = np.random.default_rng(8).uniform(-1, 1, (400, 3)) * [.030, .022, .030] + np.random.default_rng(9).uniform(-.045, .045, (400, 1)); c = c * (1 + tone[pid] * (roof | pane3 | np.isin(nm, ["body", "boom"]))[:, None])          # panels of slightly different tone
    skin = np.isin(mat, ["skin"]); body = nm == "body"; bm = nm == "boom"; hull = body | bm
    # skin panels: joints and rivets
    seams = np.zeros(len(P)); rows = []; RP = .045; RK = .74          # real heads are about 8 mm every 25-30 mm; at this sharpness smaller ones would dissolve
    for q in zs:
        on = hull & ~under; dz = (z - q) / np.sqrt(np.clip(1 - N[:, 2] ** 2, .1, 1)); seams += line(dz, 0, .007) * on          # distance along the skin: the stern is steep
        for d in ((-.030, .030) if q in (3.50, M.JOIN) else (.030,)): rows.append((dz - d, on, RP))
    for q, on in ((qy, hull & (z < sz) & (z > HEEL)), (-.42, body & (z < 2.32) & (z > -3.6))): seams += line(y, q, .007) * on; rows += [(y - q + .03, on, RP)]          # the upper one rises at the stern and runs on along the boom
    over = cap & (y > lid1 - .004); seams += line(y, lid1, .007) * cap + line(y, lid2, .006) * cap + line(ax, M.SPINE, .006) * cap * (N[:, 1] > .5) + line(z, -.97, .007) * over; rows += [(y - lid1 + .03, cap, RP), (y - lid2 + .028, cap, RP), (ax - M.SPINE - .028, cap & (N[:, 1] > .5), RP), (z + .94, over, RP), (z + 1.035, over & (y > lid1 + .03), RP)]          # two hinged lids on each side, the strip between them along the top and the double joint of the arch behind them (photos 46-48)
    brow = toward(np.abs(P) * [1, 0, 1] + P * [0, 1, 0], np.abs(np.array(M.HR[:M.CK + 1]))); rows += [(brow - .062, roof, RP), (z - .92, roof & (brow > .09), RP), (ax - .40, roof & (brow > .09), RP)]          # canopy roof (photos 42, 54): a row along its edge behind the strap, two ribs that end at it
    # sliding door: gap in front of it, behind it and its handle (photos 104, 107); rows of screws on the straps of the glazing (54, 228)
    p_, q_ = M.HB[3], M.HR[3]; seams += line(z - (p_[2] + (q_[2] - p_[2]) * (y - p_[1]) / (q_[1] - p_[1])), -.052, .007) * door * (y < 1.93) + line(z, M.HB[4][2], .007) * under * (y < 1.05) + line(z, M.FRAME, .008) * body * (y > M.rail(M.FRAME)) * (y < 1.); grip = box2(z, 1.11, 1.21, y, 1.850, 1.870) * (nm == "win3")
    rows += screws(P, nm == "bar") + [(toward(np.abs(P) * [1, 0, 1] + P * [0, 1, 0], np.abs(M.outline(0)[0])) - .025, nm == "sillbar", .055), (brow - .013, (nm == "visor") & (over_line(np.abs(P) * [1, 0, 1] + P * [0, 1, 0], np.abs(np.array(M.HR[:M.CK + 1]))) > .005), .055)]          # on the brow along its upper face, which lies on the roof
    seams += line(z, sz, .009) * body                  # slanted cowling seam and a double row of rivets
    for d in (-.030, .030): rows.append((z - sz - d, body, RP))
    seams += line(y, .06, .008) * body * (z > 3.5); rows += [(y - .03, body & (z > 3.5), RP)]
    lid = body & (ax > .3); pz0, pz1, py0, py1 = M.LID   # cowling side panel: frame and rivets
    seams += rim(z, pz0, pz1, y, py0, py1, .007) * lid + line(y, py1, .010) * (z > pz0) * (z < pz1) * lid
    lr = np.maximum(np.maximum(pz0 - z, z - pz1), np.maximum(py0 - y, y - py1)); rows += [(lr - d, lid & (z < 3.47), RP) for d in (.030,)]
    on = body & (z >= sz) & (z < 3.5); seams += line(y, .36, .008) * on; rows += [(y - .39, on, RP)]; seams += line(x, 0, .008) * (body & (z < -2.66) & (y < 1.0) & (N[:, 1] < .5))
    hd = np.array([n.startswith("skirt") for n in names])[k]
    for q in FINJ: seams += line(y, q, .007) * (nm == "fin")
    for q in STABJ: seams += line(ax, q, .007) * (nm == "stabL")
    L, Rr = x < 0, x > 0; side = body & (ax > .6)
    for s, a0, a1, b0, b1 in HATCH:
        seams += rim(z, a0, a1, y, b0, b1) * (side & (L if s < 0 else Rr))
    vents = np.zeros(len(P))
    # louvred plate under the heel of the boom: rounded, riveted round its edge, slanted slots that end in a point (photo 14)
    gu, gv = z - (HEEL - .27), (np.arctan2(1.052 - y, ax) - np.radians(52)) * .19; a_, b_ = np.abs(gu) - .16, np.abs(gv) - .062; plate = np.hypot(np.maximum(a_, 0), np.maximum(b_, 0)) + np.minimum(np.maximum(a_, b_), 0) - .03; heel = bm & (z < HEEL - .02)
    seams += line(plate, 0, .006) * heel; rows += [(plate + .017, heel & (ax > .02), RP)]; gt = gu / .050 + gv * 5 + .5; ge = np.abs(gt - np.round(gt)) * .050 - .0125 * (1 - (gv / .062) ** 2); gills = (1 - sm(-.0025, .0025, ge)) * heel * (np.abs(gu) < .148) * (np.abs(gv) < .062); lips = line(ge, .004, .004) * heel * (np.abs(gu) < .152) * (np.abs(gv) < .066)
    for s, a, b in ((Rr, .30, -.62), (L, 1.06, -.62), (Rr, 1.10, -.62)): vents += box2(z, a, a + .16, y, b, b + .12) * (side & s)
    # cowling: slots on the nose, mesh windows on top
    fr = body & (z > 3.42) & (y > .10)
    X_, B_, T_ = M.NOSEG; sx = sum(sm(a + .008, a + .016, ax) * (1 - sm(b - .016, b - .008, ax)) for a, b in zip(X_, X_[1:])); slot = fr * sx * sm(B_[0], B_[0] + .02, y) * (1 - sm(-.02, 0, y - np.interp(ax, X_, T_)))
    # as in the photo: two fans of windows on each side, a solid strip in the middle; diamond mesh
    top = body & (N[:, 1] > .12) & (z > 2.12); dg = np.full(len(P), 9.)
    for s, sd in ((L, -1), (Rr, 1)):
        i = np.nonzero(top & s)[0]; dg[i] = np.min([rounded(q, ax[i], z[i], .028) for q in M.HOODWIN[sd]], 0)
    gr = 1 - sm(-.005, .005, dg); grr = np.exp(-((dg - .013) / .008) ** 2)
    # portholes painted for distant LODs, and the removed door
    wr = np.full(len(P), 9.)
    for s, Q in ((L, M.PORT), (Rr, M.PORT_R)):
        for a, b in Q: wr = np.where(side & s, np.minimum(wr, np.hypot(z - a, y - b)), wr)
    port = 1 - sm(.185, .195, wr); prim = line(wr, .215, .016)
    dd = np.full(len(P), 9.); i = np.nonzero(side & L)[0]; dd[i] = rounded([(M.DOOR[0], M.DOORY[0]), (M.DOOR[0], M.DOORY[1]), (M.DOOR[1], M.DOORT), (M.DOOR[1], M.DOORY[0])], z[i], y[i], M.DOORR); dr = (1 - sm(-.004, .002, dd)) * (side & L); seams += line(dd, .035, .008) * (side & L)
    # other rows: window frames, hatches, portholes, door, stringers, tail, fin, gondola, air intakes
    px = np.sqrt(m.sum() / (.87 * 2048 * 1024)); D = rivets.edge(K, np.isin(K, np.where([n.startswith(("skirt", "fin", "stabL")) for n in names])[0]), 9)[m]
    rows += [(D - 3.1 * px, hd | np.isin(nm, ["fin", "stabL"]), RP, 1.6)]
    nose = body & (z > 3.42) & (y > .09); rows += [(np.maximum(np.maximum(B_[0] - y, y - np.interp(ax, X_, T_)), np.maximum(X_[0] - ax, ax - X_[-1])) - .030, nose, RP)]
    l0 = M.LIGHT[0]; rows += [(np.hypot(x - l0[0], y - l0[1]) - l0[2] - .035, body & (z > 3.3), RP)]
    rows += [(dg - .030, top, RP), (wr - .245, side, RP)]
    rows += [(dd - .060, side & L, RP)]
    for s, a0, a1, b0, b1 in HATCH[:]: rows.append((np.maximum(np.maximum(a0 - z, z - a1), np.maximum(b0 - y, y - b1)) - .024, side & (L if s < 0 else Rr), RP))
    rows += [(y - q - .028, nm == "fin", RP) for q in FINJ] + [(ax - q - .026, nm == "stabL", RP) for q in STABJ]
    rg, sg_ = gondola(P, nm, RP); rows += rg + [(z - 1.72, nm == "earL", RP)]; seams += sg_
    cut = np.clip(slot + vents + gr + port + dr, 0, 1) > .05; bad = np.zeros((H, W), bool); bad[m] = cut
    for _ in range(2): bad = bad | np.roll(bad, 1, 0) | np.roll(bad, -1, 0) | np.roll(bad, 1, 1) | np.roll(bad, -1, 1)
    bad |= edge_
    RC = rivets.place(rows, P3, K, m, bad, px * RK); print("rivets on the texture:", len(RC)); dome, rhi, rlo, rid = (q[m] for q in rivets.draw(RC, P3, K, px * RK))
    h += -.0035 * np.clip(seams, 0, 1) + .0026 * dome - .012 * (slot + vents * (np.cos(y * 2 * np.pi / .03) > 0)) - .010 * gr + .006 * np.clip(grr, 0, 1) + .008 * prim
    h += .0016 * (n1.fbm(P, 2.2, 2) - .5) * hull * 6          # dented skin
    c *= (1 - .42 * np.clip(seams, 0, 1))[:, None]; c *= (1 + .16 * np.clip(lips - gills, 0, 1))[:, None]; c = c * (1 - .86 * gills[:, None]) + A(20, 20, 18) * .86 * gills[:, None]; h += .003 * lips - .006 * gills
    c *= (1 - .55 * sum(line(z, q - .004, .007) for q in np.linspace(pz1 - .004, pz0 + .004, 7)[1:]) * box2(z, pz0 - .01, pz1, y, py0, py1) * lid)[:, None]          # shadow under the louvre step
    # fading, streaks, dirt, soot
    c *= (1 + .16 * np.clip(N[:, 1], -.3, 1) + .03 * (fine - .5) * 4 + grain * .010)[:, None]
    low = sm(.15, -.95, y) * (hull | np.isin(nm, GOND)); mud = np.clip(low * (.20 + .8 * (fine - .4)), 0, 1)[:, None]; c = c * (1 - .12 * mud) + A(86, 74, 55) * .12 * mud          # clean machine: no streaks, oil or soot (user, version 19)
    c *= (1 - .40 * rlo)[:, None]; c = c + (A(196, 200, 184) - c) * (.32 * rhi)[:, None]
    vw = np.zeros(len(P))      # vent openings: painted on distant LODs
    for s, sd in ((L, -1), (Rr, 1)): q_ = np.array(M.VENT[sd]); vw += box2(z, q_[:, 0].min(), q_[:, 0].max(), y, q_[:, 1].min(), q_[:, 1].max(), .012) * (side & s)
    vents = np.clip(vents + vw, 0, 1)
    fport = nm == "gport"; c *= (1 - .30 * fport)[:, None]; notch = fport * (1 - sm(M.SLOT[0][0] - .006, M.SLOT[0][0] + .006, ax)) * sm(M.SLOT[1][1] - .008, M.SLOT[1][1] + .008, y)          # recessed plate with the notch for the gun
    for q, v, g in ((notch, A(18, 18, 17), 10), (grip, A(24, 24, 22), 14), (slot, A(16, 16, 15), 10), (gr, A(30, 30, 27) , 12), (vents, A(26, 26, 23), 10), (port, A(30, 36, 38), 190), (dr, A(24, 25, 23), 8)):
        q = np.clip(q, 0, 1)[:, None]; c = c * (1 - q) + v * q; gl = gl * (1 - q[:, 0]) + g * q[:, 0]
    w1, w2 = (x * 1.25 + z) / .042, (x * 1.25 - z) / .042; net = gr * np.maximum(line(w1 - np.round(w1), 0, .15), line(w2 - np.round(w2), 0, .15))
    eng = sm(.45, .75, n2.fbm(P * [1, .3, 1], 5, 2)) * gr; c = c * (1 - .45 * eng[:, None]) + A(74, 66, 54) * .45 * eng[:, None]          # the engine is faintly visible in the depth
    c *= (1 - .55 * gr * sm(-.035, -.004, dg))[:, None]; c = c * (1 - .8 * net[:, None]) + A(96, 97, 80) * .8 * net[:, None]; h += .006 * net
    c *= (1 + .16 * np.clip(grr, 0, 1) * (1 - gr))[:, None]
    c = c * (1 - .5 * np.clip(prim, 0, 1)[:, None] * (1 - port[:, None])) + A(60, 58, 46) * .5 * np.clip(prim, 0, 1)[:, None] * (1 - port[:, None])
    col[:] = c
    # --- other materials
    def put(name, v, g, var=.25):
        q = mat == name; col[q] = np.asarray(v) * (1 + (fine[q, None] - .5) * var * 2 + grain[q, None] * .015); gl[q] = g
    q = mat == "metal"; col[q] = c[q] * .85 + A(92, 92, 80) * .15 * (1 + (fine[q, None] - .5) * .5); gl[q] = 60
    rot = {g[3].split("@")[0] for g_, off in meshes if not off for g in g_.g}; q &= np.array([n in rot and n not in ("ttip", "bladeroot") for n in names])[k]; sh_ = np.array([SHADE.get(n, (146, 147, 142)) for n in names], float)[k]; col[q] = (sh_ * (1 + (n2.fbm(P, 2.5, 2)[:, None] - .5) * .12 + (fine[:, None] - .5) * .06))[q]; gl[q] = 70
    q = nm == "ttip"; col[q] = A(150, 36, 30)
    put("chrome", (150, 152, 150), 210, .15); put("exhaust", (122, 119, 112), 70, .35); put("dark", (14, 14, 13), 5); put("black", (26, 26, 25), 30); put("glassdark", (34, 40, 43), 200, .1); put("glassfar", (46, 50, 47), 150, .1)
    put("pglass", (40, 48, 50), 220, .1); put("hubcap", (134, 40, 28), 90, .35); put("beacon", (128, 24, 18), 150, .1); put("lamp", (176, 178, 172), 230, .05); put("navL", (150, 26, 20), 150, .1); put("navR", (26, 120, 60), 150, .1); put("earlip", BROWN * .85 if SCHEME == "mil" else VGREEN * .9, 45); put("lidw", (50, 45, 35), 25, .12)
    q = mat == "step"; col[q] = c[q] * (.80 + .20 * sm(-.5, .5, N[q, 1]))[:, None]; gl[q] = 40          # step on the main leg: painted like the leg, its ribs worn to a lighter shade
    # mesh in the hood windows: wire diamonds, faint fins of the engine behind them, equally dark in all the windows
    q = mat == "net"; w1, w2 = (x * 1.3 + z) / .036, (x * 1.3 - z) / .036; f1, f2 = np.abs(w1 - np.round(w1)), np.abs(w2 - np.round(w2)); wire = np.maximum(1 - sm(.09, .17, f1), 1 - sm(.09, .17, f2)); fins = .5 + .5 * np.cos(z * 2 * np.pi / .022)
    v = A(13, 13, 12) + A(16, 15, 12) * fins[:, None]; v = v * (1 - wire[:, None]) + A(84, 84, 70) * (.75 + .5 * fine)[:, None] * wire[:, None]; col[q] = v[q]; gl[q] = (12 + 50 * wire)[q]; h[q] = (.004 * wire)[q]
    q = mat == "ngrill"; shut = .5 + .5 * np.cos(y * 2 * np.pi / .045); v = A(15, 15, 14) + A(20, 20, 18) * shut[:, None]; col[q] = v[q]; gl[q] = 14; h[q] = (.004 * shut)[q]          # shutters behind the ribs
    for i, (a, b, r) in enumerate(M.LIGHT[:2]):
        q = mat == ("landl" if i == 0 else "landl2"); d = np.hypot(x - a, y - b) / r
        if i == 0: e = np.hypot(x - a, y - b - .012) / r; v = A(38, 38, 35) * (1 - .4 * line(d, .85, .08))[:, None]; v = v + (A(150, 152, 146) - v) * (1 - sm(.52, .60, e))[:, None]; v = v * (1 - .45 * line(e, .56, .05)[:, None]); v = v + (A(236, 234, 220) - v) * (1 - sm(.12, .24, e))[:, None]
        else:          # the small lamps look aside: distance from the middle in the plane of the lamp, seen along the machine their picture would be an ellipse beside the middle
            o = A(a, b, M.nose_z(a, b)); n_ = norm(A(M.nose_z(a - .02, b) - M.nose_z(a + .02, b), M.nose_z(a, b - .02) - M.nose_z(a, b + .02), .04)); w = np.stack([ax, y, z], 1) - o; d = np.linalg.norm(w - (w @ n_)[:, None] * n_, axis=1) / r
            v = A(38, 38, 35) * np.ones((len(P), 1)); v = v + (A(142, 144, 139) - v) * (1 - sm(.70, .78, d))[:, None]; v = v * (1 - .45 * line(d, .74, .06)[:, None]); v = v + (A(236, 234, 220) - v) * (1 - sm(.16, .32, d))[:, None]
        col[q] = v[q]; gl[q] = 190
    q = nm == "glampl"; g_ = [g[0] for m_, _ in meshes for g in m_.g if g[3] == "glampl"]
    if len(g_): o = (g_[0].min(0) + g_[0].max(0)) / 2; d = np.linalg.norm(P - o, axis=1) / .092; v = A(40, 40, 37) * np.ones((len(P), 1)); v = v + (A(150, 152, 146) - v) * (1 - sm(.80, .88, d))[:, None]; v = v * (1 - .40 * line(d, .84, .05)[:, None]) * (1 + .10 * np.cos(np.arctan2(P[:, 0] - o[0], P[:, 1] - o[1]) * 10) * (d < .8))[:, None]; v = v + (A(238, 236, 222) - v) * (1 - sm(.14, .30, d))[:, None]; col[q] = v[q]; gl[q] = 190          # lamp of the gondola: rim, ribbed reflector, bulb
    q = mat == "wheel"; rr = np.zeros(len(P)); st_ = None
    # wheels: radius comes from the profile curve (share along the UV)
    S3 = np.full((H, W), 0.)
    for g_, off in meshes:
        for g in g_.g:
            if g[3].split("@")[0] not in ("wheel", "wheelfar"): continue
            uv = charts.uv(g[3], g[1]) * [W, H]; i, b, _ = raster(np.concatenate([uv, np.zeros((len(uv), 1))], 1)[g[2]], W, H); mm = (i >= 0) & (S3 == 0)
            ctr = np.asarray(off.get(g[5], (0, 0, 0))) if g[5] else g[0].mean(0); pp = g[0] - (0 if g[5] else ctr); r = np.hypot(pp[:, 1], pp[:, 2]); S3[mm] = np.einsum("ij,ij->i", b[mm], (r / (.355 if r.max() > .26 else .2367))[g[2]][i[mm]])          # a disc piece ends before the tread, so the full radius is told by size
    rr = dilate(S3[..., None], S3 > 0, 3)[0][..., 0][m]          # the last pixels of a chart lie outside the triangles and have no radius of their own: without this they took the colour of the hub, a ring of light dots on the tyre
    q = mat == "wheel"; c0 = M.MAIN * [-1, 1, 1]; f = np.where(np.abs(np.abs(x) - M.MAIN[0]) < .3, 1., .24 / .36); an = np.arctan2(y - c0[1], z - c0[2]); u = (np.abs(x) - M.MAIN[0]) / f          # all wheels share the picture of the left main one
    rib = sum(line(u, v, .0050) for v in (-.052, -.026, 0, .026, .052)) * sm(.955, .975, rr); tyre = A(43, 42, 40) * (1 + (fine[:, None] - .5) * .16) * (1 + .10 * sm(.60, .95, rr))[:, None] * (1 - .55 * rib)[:, None]
    bolts = np.exp(-(np.hypot((rr - .435) * .355, (an / (np.pi / 4) - np.round(an / (np.pi / 4))) * np.pi / 4 * .435 * .355) / .0085) ** 2); hub = (AQUA if SCHEME == "mil" else A(150, 154, 148)) * (1 + (fine[:, None] - .5) * .10) * (1 - .45 * line(rr, .28, .022)[:, None]) * (1 - .50 * line(rr, .535, .022)[:, None]) * (1 - .40 * bolts)[:, None]
    w = sm(.545, .560, rr)[:, None]; col[q] = (hub * (1 - w) + tyre * w)[q]; gl[q] = (45 * (1 - w[:, 0]) + 10 * w[:, 0])[q]; h += q * (.0035 * bolts - .004 * rib)
    q = mat == "blade"; b = np.abs(z); dot = lambda u, v, r: np.clip(1.5 - np.hypot(u, v) / r, 0, 1)
    if q.any():
        up = sm(-.05, .05, N[:, 1])[:, None]; cc = (TOPB * up + PALE * .93 * (1 - up)) * (1 + (n2.fbm(P, 1.6, 2)[:, None] - .5) * .07); edge = sm(.09, .15, x)[:, None]; cc = cc * (1 - .35 * edge) + A(96, 96, 90) * .35 * edge; tip = sm(10.045, 10.055, b)[:, None]; cc = cc * (1 - tip) + A(168, 128, 34) * tip
        steel = 1 - sm(1.558, 1.566, b); cuff = (sm(1.558, 1.566, b) - sm(1.95, 1.956, b)) * (x > -.02) * (x < .13); cc = cc * (1 - .55 * cuff[:, None]) + A(120, 122, 120) * .55 * cuff[:, None]; cc = cc * (1 - steel[:, None]) + A(146, 150, 148) * (1 + (fine[:, None] - .5) * .06) * steel[:, None]          # the bare spar and the plate that joins it to the blade
        hd = sum(dot(x - u, (b - 1.06 + 50) % .070 - .035, .0085) for u in (.014, .086)) * (nm == "spar") * (np.abs(N[:, 1]) > .5); rs = sum(dot(x - u + .004, (b - 1.06 + 50) % .070 - .031, .0085) for u in (.014, .086)) * (nm == "spar") * (np.abs(N[:, 1]) > .5); cc = cc * (1 - .22 * np.clip(rs - hd, 0, 1))[:, None]; cc = cc * (1 - .5 * hd[:, None]) + A(172, 175, 170) * .5 * hd[:, None]; h += q * .003 * np.clip(hd, 0, 1); cc = cc * (1 - .30 * line(b, 1.955, .006) * (x > -.02) * (x < .13))[:, None]
        col[q] = cc[q]; gl[q] = 45; h -= q * .002 * sum(line(b, v, .01) for v in np.arange(2.13, 10.4, .43)) * (x < -.12)
    put("bladetip", (160, 122, 34), 30); q = mat == "tblade"
    if q.any():          # white wood with two red bands, a bolted steel plate at the root that narrows outwards (photos 19, 57-59)
        r = np.abs(y); cc = PALE * 1.04 * (1 + (fine[:, None] - .5) * .08); red = np.clip(sm(1.355, 1.365, r) - sm(1.475, 1.485, r) + sm(1.615, 1.625, r), 0, 1)[:, None]; cc = cc * (1 - red) + A(150, 36, 30) * red; w = np.interp(r, (.25, .34, .62), (.09, .09, .02)); pl = (1 - sm(-.004, .004, np.abs(z - .005) - w)) * (r < .63); cc = cc * (1 - pl[:, None]) + A(132, 135, 133) * pl[:, None]
        hd = pl * dot((r + 50) % .052 - .026, np.abs(z - .005) - w * .62, .008); cc = cc * (1 - .35 * line(np.abs(z - .005) - w, .002, .004) * (r < .63))[:, None]; cc = cc * (1 - .45 * hd[:, None]) + A(84, 86, 84) * .45 * hd[:, None]; col[q] = cc[q]; gl[q] = 50; h += q * (.003 * hd + .002 * pl)
    cov, dm = D_["cov"][m], D_["mat"][m]          # material of the baked parts
    for i, n in enumerate(D_["mats"]):
        q = (dm == i + 1)[:, None] * cov[:, None]; v, g = {"step": (c * .80 + A(120, 122, 116) * .20, 85), "skin": (c, 40), "metal": (c * .85 + A(92, 92, 80) * .15, 70), "black": (A(26, 26, 25) * (1 + (fine[:, None] - .5) * .5), 30)}[n]; q = q * (mat != "skin")[:, None] if n == "skin" else q; col = col * (1 - q) + v * q; gl = gl * (1 - q[:, 0]) + g * q[:, 0]
    col *= (1 - .55 * crevice(D_["h"], K)[m])[:, None]
    occ = np.where(np.isin(mat, ["blade", "bladetip", "tblade", "landl"]) | np.isin(nm, ["wheel", "wheelfar", *rot]), 1, shade); flat, dark = col, (.40 + .60 * np.clip(occ * 1.08, 0, 1) ** .9) * near_; col = col * dark[:, None]; gl *= .5 + .5 * occ
    C = np.zeros((H, W, 4)); C[..., :3] = GREEN * .8; C[..., 3] = 30; C[m, :3] = np.clip(col, 0, 255); C[m, 3] = np.clip(gl, 0, 255); Hh = np.zeros((H, W)); Hh[m] = h
    C, _ = dilate(C, m, 16); Hh, _ = dilate(Hh[..., None], m, 3); Hh = Hh[..., 0]
    # normals: relief slope in UV pixels
    gx, gy, same = slopes(Hh, m, K, dn); gx += D_["sx"] + bev[0]; gy += D_["sy"] + bev[1]
    # relief also baked into the colour: seams and rivets nearly vanish in the normal map from a distance
    up = lit(P3, gx, gy, same); C[..., :3] = np.clip(C[..., :3] * (1 + up)[..., None], 0, 255)
    if SCHEME == "mil": layers(m, flat, dark, up)
    w = m.astype(float); S = BUMP; f = H // S; sh = lambda a: a.reshape(S, f, S, f, -1).sum((1, 3)); n_ = sh(w[..., None]); v = norm(sh(normals(gx, gy, 1.1) * w[..., None]) + (n_ == 0) * A(0, 0, 1)); g_ = sh(C[..., 3:] * w[..., None]) / np.maximum(n_, 1) + (n_ == 0) * 30
    B = np.concatenate([np.round(v * 127 + 128), g_], -1); B, _ = dilate(B, n_[..., 0] > 0, 8); C[..., 3] = 255
    return C.astype(np.float32), np.clip(B, 0, 255).astype(np.float32), m


def interior(charts, meshes, tris, W, H):
    names, P3, N3, K = texels(charts, meshes, "int", W, H); remember("int", P3, K, names); m = K >= 0; P, N, k = P3[m], N3[m], K[m]; x, y, z = P.T; ax = np.abs(x)
    n1, n2, n3 = Noise(5), Noise(8), Noise(33); mat = np.array([charts.d[n]["mat"] for n in names])[k]; nm = np.array(names)[k]; fine = n2.fbm(P, 7, 4)[:, None]; big = n1.fbm(P, 1.6, 3)[:, None]
    base = dict(lining=(86, 98, 92), cabin=(118, 129, 129), bulk=(110, 121, 121), krear=(78, 88, 82), kside=(80, 92, 87), floor=(72, 70, 62), metalint=(84, 92, 91), canvas=(92, 86, 62), leather=(50, 41, 33), frame=(82, 97, 91), black=(28, 28, 27), panel=(40, 48, 47), console=(48, 56, 54), over=(52, 60, 57))
    c = np.zeros((len(P), 3)); g = np.full(len(P), 18.)
    for a, v in base.items(): c[mat == a] = v
    c *= 1 + (fine - .5) * .16 + (big - .5) * .10          # a clean machine
    cab = np.isin(mat, ["cabin"]); rib = sum(line((z - .02 + 50) % .47, .235, .028)[:, None] for _ in (0,)); c = np.where(cab[:, None], c * (1 + .22 * rib) * (1 - .30 * line((z + 50) % .47, .275, .018)[:, None]), c)
    for q in (-.30, .30, .71): c = np.where(cab[:, None], c * (1 - .25 * line(y, q - .02, .012)[:, None]) * (1 + .15 * line(y, q, .015)[:, None]), c)
    wr = np.full(len(P), 9.)
    for s, Q in ((x < 0, M.PORT), (x > 0, M.PORT_R)):
        for a, b in Q: wr = np.where(cab & s & (ax > .7), np.minimum(wr, np.hypot(z - a, y - b)), wr)
    q = (1 - sm(.18, .19, wr))[:, None]; c = c * (1 - q) + A(178, 192, 200) * q; g += 150 * q[:, 0]; c *= 1 - .5 * line(wr, .215, .014)[:, None]
    # floor: painted sheet with anti-slip strips along the gangway, joints with screws
    fl = mat == "floor"; f0 = fine[:, 0]; seam = np.clip(line((z + 50.1) % .80, .40, .008) + line(ax, .34, .007), 0, 1); bolt = np.exp(-(np.hypot((x + 50) % .17 - .085, np.abs((z + 50.1) % .80 - .40) - .035) / .009) ** 2); grip = (1 - sm(.255, .262, ax)) * sm(.02, .05, np.abs((z + 50.1) % .80 - .40)) * (.5 + .5 * np.cos(ax * 2 * np.pi / .065))
    sheet_ = A(88, 93, 91) * (1 + (f0[:, None] - .5) * .12) * (1 - .24 * grip[:, None]) * (1 - .45 * seam[:, None]) * (1 + .22 * bolt[:, None]); c = np.where(fl[:, None], sheet_, c); g = np.where(fl, 34, g)
    cv = mat == "canvas"; c = np.where(cv[:, None], c * (1 - .22 * (np.cos(z * 2 * np.pi / .52) > .975)[:, None]) * (1 - .1 * (np.cos(z * 2 * np.pi / .04) > .5)[:, None]), c)
    le = mat == "leather"; c = np.where(le[:, None], c * (1 - .25 * (np.cos((x * np.sign(x) - .47) * 2 * np.pi / .11) > .93)[:, None]), c)
    kr = mat == "krear"; c = np.where(kr[:, None], c * (1 - .4 * rim(x, -.32, .32, y, .55, 1.72, .010)[:, None]), c)
    ks = mat == "kside"
    for a0, a1, b0, b1 in ((.62, .92, .62, .90), (1.05, 1.45, .66, .88)): c = np.where(ks[:, None], c * (1 - .45 * rim(z, a0, a1, y, b0, b1, .008)[:, None]), c)
    # instruments: circle, marks, needle
    pn = mat == "panel"; dials = []
    for s in (-1, 1):
        for i, u in enumerate((-.135, -.045, .045, .135)): dials += [(s * .36 + u, 1.235, .042), (s * .36 + u, 1.125, .042)] + ([(s * .36 + u, 1.03, .036)] if i in (0, 1, 2) else [])
    dials += [(-.11, 1.24, .034), (0, 1.24, .034), (.11, 1.24, .034), (-.11, 1.15, .034), (0, 1.15, .034), (.11, 1.15, .034)]
    front = pn & (N[:, 2] < -.5); rng = np.random.default_rng(3)
    for a, b, r in dials:
        d = np.hypot(x - a, y - b); on = front & (d < r * 1.25); t = np.arctan2(y - b, x - a); e = d[on] / r; tt = t[on]; v = np.tile(A(16, 17, 17), (on.sum(), 1)); L = np.zeros(on.sum())
        L += (e > .72) * (e < .92) * (np.cos(tt * 12) > .75); nd = rng.uniform(-2.4, 2.4); L += (np.abs(np.sin(tt - nd)) * e < .09) * (np.cos(tt - nd) > 0) * (e < .7); v = v * (1 - np.clip(L, 0, 1)[:, None]) + A(205, 208, 190) * np.clip(L, 0, 1)[:, None]
        ring_ = (e > .98)[:, None]; v = np.where(ring_, A(12, 12, 12), v); v = np.where((e > 1.15)[:, None], c[on], v); c[on] = v; g[on] = 90
    sw = np.isin(mat, ["console", "over"]); gx, gy = ((x + 50) % .055) - .0275, (((z if False else np.where(mat == "over", z, y)) + 50) % .06) - .03; face = np.abs(np.where(mat == "over", N[:, 1], N[:, 2])) > .5; s_ = sw & face & (np.hypot(gx, gy) < .011); c[s_] = np.where((n3(P, 40)[s_] > .78)[:, None], A(150, 50, 36), A(150, 152, 142)); s_ = sw & face & (np.abs(gy) > .026); c[s_] *= .75          # switches only on the face of the panel: on its sides the dots would run out into stripes
    occ = ao(P, N, tris, n=70, res=700, reach=.55, down=1.)
    lit = np.where(np.isin(nm, ["cabin", "cfloor", "cfront", "crear", "benchL", "benchR", "backL", "backR", "bleg"]), .70 + .20 * np.exp(-((z + 1.68) / .9) ** 2), .86); c *= (lit * (.42 + .58 * occ))[:, None]
    C = np.zeros((H, W, 4)); C[..., :3] = 50; C[..., 3] = 15; C[m, :3] = np.clip(c, 0, 255); C[m, 3] = np.clip(g, 0, 255); C, _ = dilate(C, m, 12); return C.astype(np.float32), m


def glass(S=128):
    """Glazing: transparency as on the PR Mi-8 (alpha 48-103), dirtier toward the frame."""
    y, x = np.mgrid[0:S, 0:S] / (S - 1.); P = np.stack([x.ravel() * 2, y.ravel() * 2, np.zeros(S * S)], 1); f = Noise(5).fbm(P, 2.2, 4).reshape(S, S); st = Noise(8).fbm(P * [4, .5, 1], 2.5, 3).reshape(S, S)
    e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y)); d = np.clip(np.exp(-e / .06) * (.5 + f) + .25 * sm(.55, .8, st), 0, 1)
    return np.dstack([A(62, 76, 82) * (1 - d[..., None]) + A(120, 112, 90) * d[..., None], 50 + 52 * d]).astype(np.float32)


def rotor_disc(S=256):
    """Left - main rotor, right - tail rotor. Semi-transparent blur."""
    y, x = np.mgrid[0:S, 0:S]; r = np.hypot(x + .5 - S / 2, y + .5 - S / 2) / (S / 2 * .992); t = np.arctan2(y - S / 2, x - S / 2); out = []
    for blades, tips, a0 in ((4, [(.955, .995, (168, 128, 34))], 30), (3, [(.74, .81, (150, 36, 30)), (.89, 1, (150, 36, 30))], 44)):
        c = np.tile(A(52, 52, 49) if blades == 4 else PALE * .85, (S, S, 1)); a = a0 + 26 * np.maximum(0, np.cos(t * blades)) ** 6 + 60 * np.exp(-(r / .10) ** 2)
        for b0, b1, v in tips: q = (r > b0) & (r <= b1); c[q] = v; a = np.where(q, a * 1.25, a)
        a = a * (1 - sm(.985, 1., r)); out.append(np.dstack([c, a]))
    return np.concatenate(out, 1).astype(np.float32)
