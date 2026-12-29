"""Texture baking: every pixel knows its place on the machine, paint is applied in 3D."""
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor
from meshlib import raster, texel, noise, sky, norm, A, corner, impose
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
SPOTS = {-1: [(-.35, .35, .30, .42, .7, 1), (.75, -2.55, .24, .38, -.9, -1), (.95, -4.35, .20, .30, .5, 1), (-.25, 2.35, .26, .30, .8, -1), (1.35, -10.2, .4, .42, .8, 1), (-.05, 3.95, .30, .24, .4, 1)],
         1: [(-.45, -.05, .26, .34, -.8, 1), (-.25, -1.65, .28, .30, .9, -1), (1.15, -2.55, .22, .45, .8, -1), (.45, -3.55, .26, .28, -.6, 1), (1.30, -9.4, .4, .50, -.8, 1), (1.3, -5.15, .3, .30, .7, 1), (.45, 3.75, .22, .26, -.6, 1)]}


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
        for g in m.g:
            pts, st, F, ch = g[0], g[1], g[2], g[3]
            if ch not in ix: continue
            uv = charts.uv(ch, st) * [W, H]; p0 = pts + np.asarray(off.get(g[5], (0, 0, 0))); V, I = corner(p0, uv, F, 0, 60 if g[6] < 60 else g[6]); impose(V, p0, g[7])
            texel(V[:, 7:9][I], V[:, :6][I], ix[ch], P, N, K)
    return names, P, N, K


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


def beside(charts, meshes, W, H, P3, N3, K, n=8):
    """Texels right beside a UV edge are blended into the edge by the texture filter. Far LODs put points from inside the hull there, and the cut shows as a dotted line.
    Such texels repeat the point and the normal of the nearest LOD0 texel, so both sides of a cut get the same paint. Returns where rivets would be cut in half."""
    k0 = texels(charts, meshes[:1], "ext", W, H)[3]; whole = M.Mesh(charts); M.barrel(whole, 0); charts.d.pop("body", None); unwrap.split(whole); hole = texels(charts, [(whole, {})], "ext", W, H)[3] >= 0          # windows and doors that far LODs only paint must stay as they are
    near = (k0 >= 0) & (k0 == K); X, got = dilate(np.concatenate([P3, N3, K[..., None]], 2) * near[..., None], near, n); f = got & ~near & ~hole & ((X[..., 6] == K) | (K < 0)); P3[f] = X[f, :3]; N3[f] = X[f, 3:6]; K[f] = X[f, 6].astype(int)
    off = ~near; return dilate(off[..., None], off, 3)[1] & np.isin(K, np.unique(k0[k0 >= 0]))


def slitlight(v, charts, meshes, W, H, m, K, P, n=40):
    """Far LODs fill the slits between UV petals with faces that run inside the hull and come out dark. Give those texels the shading of the nearest LOD0 texel, so no dark line follows the cuts."""
    near = texels(charts, meshes[:1], "ext", W, H)[3] == K; body = np.isin(K, [i for i, q in enumerate(q for q, c in charts.d.items() if c["sheet"] == "ext") if q.startswith(("body@", "boom@", "earL@"))])
    z = np.zeros(m.shape); z[m] = P[:, 2]; far = m & body & ~near & ((z < unwrap.ZK + .02) | (z > 1.2)); X = np.zeros((*m.shape, 1)); X[m, 0] = v; ok = near & m; Y, got = dilate(X, ok, n); X[far & got] = Y[far & got]; return X[m, 0]


line = lambda x, c, w: np.exp(-((x - c) / w) ** 2)
box2 = lambda a, a0, a1, b, b0, b1, e=.006: sm(a0 - e, a0 + e, a) * (1 - sm(a1 - e, a1 + e, a)) * sm(b0 - e, b0 + e, b) * (1 - sm(b1 - e, b1 + e, b))


def rounded(q, u, v, r):
    """Distance to a convex quadrilateral with rounded corners: negative inside."""
    q = np.asarray(q, float); c = q.mean(0); o = []
    for a, b in zip(q, np.roll(q, -1, 0)):
        n = np.array([b[1] - a[1], a[0] - b[0]]); n /= np.linalg.norm(n); n *= np.sign(n @ (a - c)); o.append((u - a[0]) * n[0] + (v - a[1]) * n[1] + r)
    o = np.sort(np.array(o), 0)[-2:]; return np.hypot(np.maximum(o[0], 0), np.maximum(o[1], 0)) + np.minimum(o[1], 0) - r


def rim(a, a0, a1, b, b0, b1, w=.008):
    return box2(a, a0 - w, a1 + w, b, b0 - w, b1 + w) - box2(a, a0 + w, a1 - w, b, b0 + w, b1 - w)


MAINLEG = ("oleo", "oleo_cap", "varm", "varm_cap", "axle", "axle_cap", "brkt", "brktm", "brktb", "brktl", "brktc", "brktp", "brkth", "brkt2", "collar", "collar2", "foot"); NOSELEG = ("nleg", "nleg2", "nbr", "fork", "naxle", "ncol", "ndome", "nfoot", "nleg_cap", "nbr_cap", "fork_cap", "naxle_cap", "pitot", "pitot_cap"); GEAR = MAINLEG + NOSELEG + ("foot",)          # legs in the colour of the belly, as on the Polish museum machine

GOND = ("gond", "gtub", "gbot", "grim", "gpost", "gpost2", "gsill", "gsill2", "gsillm", "gsill2m", "gsillt", "gpipe", "gpipe_cap", "gant")
HATCH = ((-1, 1.36, 1.60, -.63, -.46), (-1, -.98, -.66, -.36, -.08), (-1, 1.035, 1.175, .25, .43), (1, 1.05, 1.45, -.30, .02), (1, -.98, -.62, -.36, -.05), (1, -2.58, -2.36, .12, .40), (-1, -2.58, -2.36, .10, .36))      # hatches: side, z, z, y, y. Nothing may stand in front of them, check.py measures it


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
    on(letters("151D", u + 5.02 * np.sign(x), y - 1.085, .22) * boom * (np.abs(x) > .05), VWHITE * .85); return c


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
    names, P3, N3, K = texels(charts, meshes, "ext", W, H); edge_ = beside(charts, meshes, W, H, P3, N3, K); m = K >= 0; P, k = P3[m], K[m]
    return names, P3, N3, K, edge_, soften(slitlight(ao(P, N3[m], tris), charts, meshes, W, H, m, K, P), m, k), hipoly.bake(meshes[0][0].hi, names, P3, N3, K), hipoly.bevels(meshes[:1], charts, names, P3, K, lambda g: charts.d[g[3]]["mat"] in ("metal", "step") and not g[3].startswith(("swash", "rod")), .006)


def exterior(charts, meshes, base, W, H):
    names, P3, N3, K, edge_, shade, D_, bev = base; m = K >= 0; P, N, k = P3[m], N3[m], K[m]; x, y, z = P.T; ax = np.abs(x)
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
    wob = broken(P); e = .032; q = sm(-.22, .22, x); lf = field(-1, P * [0, 1, 1] - np.stack([ax, 0 * ax, 0 * ax], 1))
    # hood sides and side windows share UV between the two sides: near them the right side follows the left pattern so the joint has no step
    near = sm(.55, .95, y) * sm(-2.35, -1.85, z) * sm(2.75, 2.40, z) * sm(.2, .5, ax); q = q * (1 - near)
    brown = lf * (1 - q) + field(1, P) * q
    kb = sm(-e, e, brown); skinny = np.array([n in GEAR for n in names])[k] | np.isin(nm, ["fin", "stabL"]); kb = kb * ~skinny * (1 - sm(1.16, 1.24, y) * sm(.35, .5, N[:, 2]) * (z > 1)) * (1 - sm(1.90, 1.96, y) * (z > .8))
    c = GREEN * (1 - kb[:, None]) + BROWN * kb[:, None]; c = c * (1 + (big[:, None] - .5) * .22)
    lowy = np.interp(z, (-4.3, -4.18, -3.6, -3.0, -2.45, -2.1, 2.4, 3.1, 3.5, 3.9), (1.02, .95, .38, -.38, -.78, -.82, -.80, -.70, -.76, -1.2)); wz = np.interp(z, (-3.6, -2.6, -2.2), (1, .6, .22))
    kt = np.where(nm == "boom", sm(.40, .54, -N[:, 1] + wob * .34), sm(-.045, .045, lowy - y + wob * .42 * wz) * (mat == "skin") * (nm != "fin"))
    kt = np.where(np.isin(nm, ["stabL"]), sm(.1, -.1, N[:, 1]), kt); kt = np.where(np.isin(nm, GOND), 1, kt); kt = np.where(np.array([n in MAINLEG + NOSELEG for n in names])[k], 1, kt)[:, None]
    c = c * (1 - kt) + AQUA * kt * (1 + (big[:, None] - .5) * .16)
    if SCHEME == "nva":
        own = np.isin(nm, GOND) | np.array([n in GEAR for n in names])[k]; c = vietnam(P, N, np.isin(nm, ["body", "boom"]), nm == "boom"); q = own | np.isin(nm, ["fin", "stabL"]); c[q] = (VGREEN * (1 + (big[:, None] - .5) * .22))[q]
    pid = np.digitize(z, [-11, -10.2, -9.4, -8.6, -7.8, -6.9, -6.1, -5.4, -4.05, -3.3, -2.66, -2.3, -1.1, -.55, .2, .98, 1.64, 2.6, 3.5]) + 30 * np.digitize(y, [-.42, .36, .98, 1.24]) + 200 * (x > 0)
    tone = np.random.default_rng(8).uniform(-1, 1, (400, 3)) * [.030, .022, .030] + np.random.default_rng(9).uniform(-.045, .045, (400, 1)); c = c * (1 + tone[pid] * np.isin(nm, ["body", "boom"])[:, None])          # panels of slightly different tone
    skin = np.isin(mat, ["skin"]); body = nm == "body"; bm = nm == "boom"; hull = body | bm
    # skin panels: joints and rivets
    seams = np.zeros(len(P)); rows = []; RP = .045; RK = .74          # real heads are about 8 mm every 25-30 mm; at this sharpness smaller ones would dissolve
    zs = [3.50, 1.64, .98, .20, -.55, -1.10, -2.30, -2.66, -3.30, -4.05] + list(np.arange(-4.95, -11.6, -.82)); along = np.where(ax > .5, y, x)
    for q in zs:
        on = hull; seams += line(z, q, .007) * on
        for d in ((-.030, .030) if q in (3.50, -4.05) else (.030,)): rows.append((z - q - d, on, RP))
    for q in (.98, -.42):
        on = body & (z < 2.32) & (z > -3.6); seams += line(y, q, .007) * on; rows += [(y - q + .03, on, RP)]
    sz = M.seam_z(y); seams += line(z, sz, .009) * body                  # slanted cowling seam and a double row of rivets
    for d in (-.030, .030): rows.append((z - sz - d, body, RP))
    seams += line(y, .06, .008) * body * (z > 3.5); rows += [(y - .03, body & (z > 3.5), RP)]
    lid = body & (ax > .3); pz0, pz1, py0, py1 = M.LID   # cowling side panel: frame and rivets
    seams += rim(z, pz0, pz1, y, py0, py1, .007) * lid + line(y, py1, .010) * (z > pz0) * (z < pz1) * lid
    lr = np.maximum(np.maximum(pz0 - z, z - pz1), np.maximum(py0 - y, y - py1)); rows += [(lr - d, lid & (z < 3.47), RP) for d in (.030,)]
    on = body & (z >= sz) & (z < 3.5); seams += line(y, .36, .008) * on; seams += line(y, 1.24, .006) * bm; seams += line(x, 0, .008) * (body & (z < -2.66) & (y < 1.0) & (N[:, 1] < .5))
    seams += line(y, 1.0, .008) * (body & (z < -2.66))
    hd = np.array([n.startswith(("hside", "skirt", "fair", "roof", "win")) for n in names])[k]
    rows += [(z - q, hd & (nm != "win0L"), RP) for q in (.42, -.4, -1.15)]
    fi = np.isin(nm, ["fin", "stabL", "stabR"])
    for q in (1.62, 1.95, 2.45): seams += line(y, q, .007) * (nm == "fin")
    for q in (.40, .70): seams += line(ax, q, .007) * np.isin(nm, ["stabL", "stabR"])
    seams += line(z, -9.86, .010) * np.isin(nm, ["stabL", "stabR"])
    L, Rr = x < 0, x > 0; side = body & (ax > .6)
    for s, a0, a1, b0, b1 in HATCH:
        seams += rim(z, a0, a1, y, b0, b1) * (side & (L if s < 0 else Rr))
    vents = np.zeros(len(P))
    for s, a, b in ((Rr, .30, -.62), (L, 1.06, -.62), (Rr, 1.10, -.62)): vents += box2(z, a, a + .16, y, b, b + .12) * (side & s)
    # cowling: slots on the nose, mesh windows on top
    fr = body & (z > 3.42) & (y > .10)
    X_, B_, T_ = M.NOSEG; sx = sum(sm(a + .008, a + .016, ax) * (1 - sm(b - .016, b - .008, ax)) for a, b in zip(X_, X_[1:])); slot = fr * sx * sm(B_[0], B_[0] + .02, y) * (1 - sm(-.02, 0, y - np.interp(ax, X_, T_)))
    # as in the photo: two fans of windows on each side, a solid strip in the middle; diamond mesh
    top = body & (N[:, 1] > .12) & (z > 2.2); dg = np.full(len(P), 9.)
    for s, sd in ((L, -1), (Rr, 1)):
        for q in M.HOODWIN[sd]: dg = np.where(top & s, np.minimum(dg, rounded(q, ax, z, .028)), dg)
    gr = 1 - sm(-.005, .005, dg); grr = np.exp(-((dg - .013) / .008) ** 2)
    # portholes painted for distant LODs, and the removed door
    wr = np.full(len(P), 9.)
    for s, Q in ((L, M.PORT), (Rr, M.PORT_R)):
        for a, b in Q: wr = np.where(side & s, np.minimum(wr, np.hypot(z - a, y - b)), wr)
    port = 1 - sm(.185, .195, wr); prim = line(wr, .215, .016)
    dd = rounded([(M.DOOR[0], M.DOORY[0]), (M.DOOR[0], M.DOORY[1]), (M.DOOR[1], M.DOORT), (M.DOOR[1], M.DOORY[0])], z, y, M.DOORR); dr = (1 - sm(-.004, .002, dd)) * (side & L); seams += line(dd, .035, .008) * (side & L)
    # other rows: window frames, hatches, portholes, door, stringers, tail, fin, gondola, air intakes
    px = np.sqrt(m.sum() / (.87 * 2048 * 1024)); D = rivets.edge(K, np.isin(K, np.where([n.startswith(("win", "hside", "skirt", "fair", "fin", "stabL")) and not n.startswith("win2") for n in names])[0]), 9)[m]
    rows += [(D - 3.1 * px, hd | np.isin(nm, ["fin", "stabL"]), RP, 1.6)]
    nose = body & (z > 3.42) & (y > .09); rows += [(np.maximum(np.maximum(B_[0] - y, y - np.interp(ax, X_, T_)), np.maximum(X_[0] - ax, ax - X_[-1])) - .030, nose, RP)]
    l0 = M.LIGHT[0]; rows += [(np.hypot(x - l0[0], y - l0[1]) - l0[2] - .035, body & (z > 3.3), RP)]
    rows += [(dg - .030, top, RP), (wr - .245, side, RP)]
    rows += [(dd - .060, side & L, RP)]
    for s, a0, a1, b0, b1 in HATCH[:]: rows.append((np.maximum(np.maximum(a0 - z, z - a1), np.maximum(b0 - y, y - b1)) - .024, side & (L if s < 0 else Rr), RP))
    rows += [(y - 1.21, bm, RP)]
    rows += [(y - q - .028, nm == "fin", RP) for q in (1.62, 1.95, 2.45)] + [(ax - q - .026, nm == "stabL", RP) for q in (.40, .70)]
    rows += [(z - q, nm == "gond", RP) for q in (.10, .62, 1.07, 1.60, 1.98)] + [(ax - M.EMB - .034, (nm == "gtub") & (y < M.SILL - .02) & (y > M.OPEN[0] - .03), RP), (y - M.SILL, np.isin(nm, ["gsill2", "gsill2m"]) & (N[:, 2] > .4), RP), (y + .852, np.isin(nm, ["gsill", "gsillm"]) & (N[:, 2] > .4), RP), (ax - M.GX + .010, (nm == "gpost") & (N[:, 2] > .95), RP)] + [(z - 1.72, nm == "earL", RP)]
    cut = np.clip(slot + vents + gr + port + dr, 0, 1) > .05; bad = np.zeros((H, W), bool); bad[m] = cut
    for _ in range(2): bad = bad | np.roll(bad, 1, 0) | np.roll(bad, -1, 0) | np.roll(bad, 1, 1) | np.roll(bad, -1, 1)
    bad |= edge_
    RC = rivets.place(rows, P3, K, m, bad, px * RK); print("rivets on the texture:", len(RC)); dome, rhi, rlo, rid = (q[m] for q in rivets.draw(RC, P3, K, px * RK))
    h += -.0035 * np.clip(seams, 0, 1) + .0026 * dome - .012 * (slot + vents * (np.cos(y * 2 * np.pi / .03) > 0)) - .010 * gr + .006 * np.clip(grr, 0, 1) + .008 * prim
    h += .0016 * (n1.fbm(P, 2.2, 2) - .5) * hull * 6          # dented skin
    c *= (1 - .42 * np.clip(seams, 0, 1))[:, None]
    c *= (1 - .55 * sum(line(z, q - .004, .007) for q in np.linspace(pz1 - .004, pz0 + .004, 7)[1:]) * box2(z, pz0 - .01, pz1, y, py0, py1) * lid)[:, None]          # shadow under the louvre step
    # fading, streaks, dirt, soot
    c *= (1 + .16 * np.clip(N[:, 1], -.3, 1) + .05 * (fine - .5) * 4 + grain * .012)[:, None]
    low = sm(.15, -.95, y) * (hull | np.isin(nm, GOND)); mud = np.clip(low * (.20 + .8 * (fine - .4)), 0, 1)[:, None]; c = c * (1 - .12 * mud) + A(86, 74, 55) * .12 * mud          # clean machine: no streaks, oil or soot (user, version 19)
    chip = (n3.fbm(P, 22, 2) > .80) * (np.clip(seams * 1.0, 0, 1) > .12) * skin; chip |= (n3.fbm(P, 24, 2) > .90) & skin; c[chip] = c[chip] * .35 + A(128, 126, 118) * .65; gl[chip] = 95
    c *= (1 - .40 * rlo)[:, None]; c = c + (A(196, 200, 184) - c) * (.32 * rhi)[:, None]
    rr_ = np.random.default_rng(5).random(len(RC) + 1); bare = (rr_[rid] < .04) & (rid >= 0); c[bare] = c[bare] * .35 + A(158, 157, 148) * .65; gl[bare] = 95          # some rivet heads worn to bare metal
    vw = np.zeros(len(P))      # vent openings: painted on distant LODs
    for s, sd in ((L, -1), (Rr, 1)): q_ = np.array(M.VENT[sd]); vw += box2(z, q_[:, 0].min(), q_[:, 0].max(), y, q_[:, 1].min(), q_[:, 1].max(), .012) * (side & s)
    vents = np.clip(vents + vw, 0, 1)
    for q, v, g in ((slot, A(16, 16, 15), 10), (gr, A(30, 30, 27) , 12), (vents, A(26, 26, 23), 10), (port, A(30, 36, 38), 190), (dr, A(24, 25, 23), 8)):
        q = np.clip(q, 0, 1)[:, None]; c = c * (1 - q) + v * q; gl = gl * (1 - q[:, 0]) + g * q[:, 0]
    w1, w2 = (x * 1.25 + z) / .042, (x * 1.25 - z) / .042; net = gr * np.maximum(line(w1 - np.round(w1), 0, .15), line(w2 - np.round(w2), 0, .15))
    eng = sm(.45, .75, n2.fbm(P * [1, .3, 1], 5, 2)) * gr; c = c * (1 - .45 * eng[:, None]) + A(74, 66, 54) * .45 * eng[:, None]          # the engine is faintly visible in the depth
    c *= (1 - .55 * gr * sm(-.035, -.004, dg))[:, None]; c = c * (1 - .8 * net[:, None]) + A(96, 97, 80) * .8 * net[:, None]; h += .006 * net
    c *= (1 + .16 * np.clip(grr, 0, 1) * (1 - gr))[:, None]
    c = c * (1 - .5 * np.clip(prim, 0, 1)[:, None] * (1 - port[:, None])) + A(60, 58, 46) * .5 * np.clip(prim, 0, 1)[:, None] * (1 - port[:, None])
    col[:] = c
    col[:] = c
    # --- other materials
    def put(name, v, g, var=.25):
        q = mat == name; col[q] = np.asarray(v) * (1 + (fine[q, None] - .5) * var * 2 + grain[q, None] * .015); gl[q] = g
    q = mat == "metal"; col[q] = c[q] * .85 + A(92, 92, 80) * .15 * (1 + (fine[q, None] - .5) * .5); gl[q] = 60
    st = n3.fbm(P * [3.2, .55, 3.2], 3.2, 3)          # worn blades only
    rot = {g[3].split("@")[0] for g_, off in meshes if not off for g in g_.g}; q &= np.array([n in rot and n not in ("ttip", "bladeroot") for n in names])[k]; col[q] = A(158, 162, 160) * (1 + (fine[q, None] - .5) * .5) * (1 - .35 * sm(.5, .72, st[q]))[:, None]; gl[q] = 70          # grey hub
    q = nm == "ttip"; col[q] = A(150, 36, 30)
    put("chrome", (150, 152, 150), 210, .15); put("exhaust", (122, 119, 112), 70, .35); put("dark", (14, 14, 13), 5); put("black", (26, 26, 25), 30); put("glassdark", (34, 40, 43), 200, .1); put("glassfar", (46, 50, 47), 150, .1)
    put("pglass", (40, 48, 50), 220, .1); put("hubcap", (134, 40, 28), 90, .35); put("beacon", (128, 24, 18), 150, .1); put("lamp", (176, 178, 172), 230, .05); put("navL", (150, 26, 20), 150, .1); put("navR", (26, 120, 60), 150, .1); put("earlip", BROWN * .85 if SCHEME == "mil" else VGREEN * .9, 45); put("lidw", (50, 45, 35), 25, .12)
    q = mat == "step"; col[q] = c[q] * (.80 + .20 * sm(-.5, .5, N[q, 1]))[:, None]; gl[q] = 40          # step on the main leg: painted like the leg, its ribs worn to a lighter shade
    # mesh in the hood windows: wire diamonds, engine behind
    q = mat == "net"; w1, w2 = (x * 1.3 + z) / .036, (x * 1.3 - z) / .036; f1, f2 = np.abs(w1 - np.round(w1)), np.abs(w2 - np.round(w2)); wire = np.maximum(1 - sm(.09, .17, f1), 1 - sm(.09, .17, f2)); fins = .5 + .5 * np.cos(z * 2 * np.pi / .022); blob = sm(.42, .70, n2.fbm(P * [1, .3, 1], 3.2, 2))
    v = A(13, 13, 12) + (A(62, 54, 42) * (.35 + .65 * fins)[:, None]) * blob[:, None]; v = v * (1 - wire[:, None]) + A(84, 84, 70) * (.75 + .5 * fine)[:, None] * wire[:, None]; col[q] = v[q]; gl[q] = (12 + 50 * wire)[q]; h[q] = (.004 * wire)[q]
    q = mat == "ngrill"; shut = .5 + .5 * np.cos(y * 2 * np.pi / .045); v = A(15, 15, 14) + A(20, 20, 18) * shut[:, None]; col[q] = v[q]; gl[q] = 14; h[q] = (.004 * shut)[q]          # shutters behind the ribs
    for i, (a, b, r) in enumerate(M.LIGHT[:2]):
        q = mat == ("landl" if i == 0 else "landl2"); d = np.hypot(np.where(i == 0, x, ax) - a, y - b) / r
        if i == 0: e = np.hypot(x - a, y - b - .012) / r; v = A(38, 38, 35) * (1 - .4 * line(d, .85, .08))[:, None]; v = v + (A(150, 152, 146) - v) * (1 - sm(.52, .60, e))[:, None]; v = v * (1 - .45 * line(e, .56, .05)[:, None]); v = v + (A(236, 234, 220) - v) * (1 - sm(.12, .24, e))[:, None]
        else: v = A(26, 27, 27) + A(70, 40, 34) * (1 - sm(.3, .45, d))[:, None]
        col[q] = v[q]; gl[q] = 190
    q = mat == "wheel"; rr = np.zeros(len(P)); st_ = None
    # wheels: radius comes from the profile curve (share along the UV)
    S3 = np.full((H, W), 0.)
    for g_, off in meshes:
        for g in g_.g:
            if g[3].split("@")[0] not in ("wheel", "wheelfar"): continue
            uv = charts.uv(g[3], g[1]) * [W, H]; i, b, _ = raster(np.concatenate([uv, np.zeros((len(uv), 1))], 1)[g[2]], W, H); mm = (i >= 0) & (S3 == 0)
            ctr = np.asarray(off.get(g[5], (0, 0, 0))) if g[5] else g[0].mean(0); pp = g[0] - (0 if g[5] else ctr); r = np.hypot(pp[:, 1], pp[:, 2]); S3[mm] = np.einsum("ij,ij->i", b[mm], (r / (.355 if r.max() > .26 else .2367))[g[2]][i[mm]])          # a disc piece ends before the tread, so the full radius is told by size
    rr = S3[m]; an = np.arctan2(1, 1)
    q = mat == "wheel"; tyre = A(44, 41, 37) * (1 + (fine[:, None] - .5) * .6) + A(26, 20, 12) * sm(.86, .97, rr)[:, None] * fine[:, None]; hub = (AQUA if SCHEME == "mil" else A(150, 154, 148)) * (1 - .5 * line(rr, .28, .03)[:, None]) * (1 - .55 * line(rr, .53, .035)[:, None])
    w = sm(.54, .57, rr)[:, None]; col[q] = (hub * (1 - w) + tyre * w)[q]; gl[q] = (45 * (1 - w[:, 0]) + 10 * w[:, 0])[q]; h += q * .004 * line(rr, .80, .02)
    q = mat == "blade"; b = np.abs(z)
    if q.any():
        up = sm(-.05, .05, N[:, 1])[:, None]; cc = (TOPB * up + PALE * .93 * (1 - up)) * (1 + (fine[:, None] - .5) * .16) * (1 + .10 * n1.fbm(P * [8, 1, .4], 2, 2)[:, None]); edge = sm(.09, .15, x)[:, None]; cc = cc * (1 - .35 * edge) + A(96, 96, 90) * .35 * edge
        tip = b > 10.05; cc[tip] = A(168, 128, 34) * (.85 + .3 * fine[tip, None]); col[q] = cc[q]; gl[q] = 45; h -= q * .002 * sum(line(b, v, .01) for v in np.arange(1.7, 10.4, .43)) * (x < -.12)
    put("bladetip", (160, 122, 34), 30); q = mat == "tblade"
    if q.any():
        cc = PALE * 1.04 * (1 + (fine[:, None] - .5) * .35); r = np.abs(y)
        for a0, a1, v in ((1.36, 1.46, (150, 36, 30)), (1.62, 1.9, (150, 36, 30))): t = (r > a0) & (r <= a1); cc[t] = A(*v) * (.85 + .3 * fine[t, None])
        col[q] = cc[q]; gl[q] = 50
    cov, dm = D_["cov"][m], D_["mat"][m]          # material of the baked parts
    for i, n in enumerate(D_["mats"]):
        q = (dm == i + 1)[:, None] * cov[:, None]; v, g = {"step": (c * .80 + A(120, 122, 116) * .20, 85), "skin": (c, 40), "metal": (c * .85 + A(92, 92, 80) * .15, 70), "black": (A(26, 26, 25) * (1 + (fine[:, None] - .5) * .5), 30)}[n]; q = q * (mat != "skin")[:, None] if n == "skin" else q; col = col * (1 - q) + v * q; gl = gl * (1 - q[:, 0]) + g * q[:, 0]
    col *= (1 - .55 * crevice(D_["h"], K)[m])[:, None]
    occ = np.where(np.isin(mat, ["blade", "bladetip", "tblade", "landl"]) | np.isin(nm, ["wheel", "wheelfar", *rot]), 1, shade); col *= (.40 + .60 * np.clip(occ * 1.08, 0, 1) ** .9)[:, None]; gl *= .5 + .5 * occ
    C = np.zeros((H, W, 4)); C[..., :3] = GREEN * .8; C[..., 3] = 30; C[m, :3] = np.clip(col, 0, 255); C[m, 3] = np.clip(gl, 0, 255); Hh = np.zeros((H, W)); Hh[m] = h
    C, _ = dilate(C, m, 16); Hh, _ = dilate(Hh[..., None], m, 3); Hh = Hh[..., 0]
    # normals: relief slope in UV pixels
    gx, gy, same = slopes(Hh, m, K, density(charts, full, K)); gx += D_["sx"] + bev[0]; gy += D_["sy"] + bev[1]
    # relief also baked into the colour: seams and rivets nearly vanish in the normal map from a distance
    C[..., :3] = np.clip(C[..., :3] * (1 + lit(P3, gx, gy, same))[..., None], 0, 255)
    w = m.astype(float); S = BUMP; f = H // S; sh = lambda a: a.reshape(S, f, S, f, -1).sum((1, 3)); n_ = sh(w[..., None]); v = norm(sh(normals(gx, gy, 1.1) * w[..., None]) + (n_ == 0) * A(0, 0, 1)); g_ = sh(C[..., 3:] * w[..., None]) / np.maximum(n_, 1) + (n_ == 0) * 30
    B = np.concatenate([np.round(v * 127 + 128), g_], -1); B, _ = dilate(B, n_[..., 0] > 0, 8); C[..., 3] = 255
    return C.astype(np.float32), np.clip(B, 0, 255).astype(np.float32), m


def interior(charts, meshes, tris, W, H):
    names, P3, N3, K = texels(charts, meshes, "int", W, H); m = K >= 0; P, N, k = P3[m], N3[m], K[m]; x, y, z = P.T; ax = np.abs(x)
    n1, n2, n3 = Noise(5), Noise(8), Noise(33); mat = np.array([charts.d[n]["mat"] for n in names])[k]; nm = np.array(names)[k]; fine = n2.fbm(P, 7, 4)[:, None]; big = n1.fbm(P, 1.6, 3)[:, None]
    base = dict(lining=(86, 98, 92), cabin=(98, 104, 94), bulk=(92, 98, 88), krear=(78, 88, 82), kside=(80, 92, 87), floor=(72, 70, 62), metalint=(70, 74, 68), canvas=(92, 86, 62), leather=(50, 41, 33), frame=(82, 97, 91), black=(28, 28, 27), panel=(40, 48, 47), console=(48, 56, 54), over=(52, 60, 57))
    c = np.zeros((len(P), 3)); g = np.full(len(P), 18.)
    for a, v in base.items(): c[mat == a] = v
    c *= 1 + (fine - .5) * .45 + (big - .5) * .3
    cab = np.isin(mat, ["cabin"]); rib = sum(line((z - .02 + 50) % .47, .235, .028)[:, None] for _ in (0,)); c = np.where(cab[:, None], c * (1 + .22 * rib) * (1 - .30 * line((z + 50) % .47, .275, .018)[:, None]), c)
    for q in (-.30, .30, .71): c = np.where(cab[:, None], c * (1 - .25 * line(y, q - .02, .012)[:, None]) * (1 + .15 * line(y, q, .015)[:, None]), c)
    wr = np.full(len(P), 9.)
    for s, Q in ((x < 0, M.PORT), (x > 0, M.PORT_R)):
        for a, b in Q: wr = np.where(cab & s & (ax > .7), np.minimum(wr, np.hypot(z - a, y - b)), wr)
    q = (1 - sm(.18, .19, wr))[:, None]; c = c * (1 - q) + A(178, 192, 200) * q; g += 150 * q[:, 0]; c *= 1 - .5 * line(wr, .215, .014)[:, None]
    # floor: steel tread plate, sheet joints with bolts, worn walkway, dirt
    fl = mat == "floor"; p = .062; u, w = (x + 50) / p, (z + 50) / p; iu, iw = np.floor(u), np.floor(w); sg = np.where((iu + iw) % 2 > 0, 1, -1); du, dw = u - iu - .5, w - iw - .5
    a_, b_ = (du + sg * dw) * .7071, (du - sg * dw) * .7071; lz = lambda o: np.clip(1.25 - np.hypot(a_ / .46, (b_ + o) / .17), 0, 1)
    f0 = fine[:, 0]; walk = 1 - sm(.18, .50, ax); steel = A(92, 95, 96) * (1 + (f0[:, None] - .5) * .30 + (big - .5) * .25)
    steel = steel * (1 - .34 * lz(-.10)[:, None]) + A(178, 180, 178) * (.38 + .30 * walk * f0)[:, None] * lz(.04)[:, None]
    seam = np.clip(line((z + 50.1) % .80, .40, .009) + line(ax, .34, .007), 0, 1); bolt = (np.hypot((x + 50) % .17 - .085, np.abs((z + 50.1) % .80 - .40) - .035) < .010)
    steel = steel * (1 - .62 * seam[:, None]); steel[bolt] = A(140, 142, 140)
    rs = (sm(.60, .80, n3.fbm(P, 4.2, 4)) * .55)[:, None]; steel = steel * (1 - rs) + A(92, 62, 42) * rs
    md = (sm(.46, .72, n1.fbm(P, 3.3, 3)) * .42)[:, None]; steel = steel * (1 - md) + A(70, 62, 48) * md
    c = np.where(fl[:, None], steel, c); g = np.where(fl, (70 + 60 * lz(0.)) * (1 - .6 * md[:, 0] - .5 * rs[:, 0]), g)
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
    sw = np.isin(mat, ["console", "over"]); gx, gy = ((x + 50) % .055) - .0275, (((z if False else np.where(mat == "over", z, y)) + 50) % .06) - .03; s_ = sw & (np.hypot(gx, gy) < .011); c[s_] = np.where((n3(P, 40)[s_] > .78)[:, None], A(150, 50, 36), A(150, 152, 142)); s_ = sw & (np.abs(gy) > .026); c[s_] *= .75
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
