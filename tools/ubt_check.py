"""The gondola gun: does it stay inside the walls, what does it hit, what does the gunner see. python3 mil_the_mi4/tools/ubt_check.py. From the finished files, not an in-game view."""
import re, zipfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from bf2map import staticmesh as S, dds
import cas, cas_check as CC, conf, holes, model as M, preview as PV, show
from prims import rot
from show import view

Y0, Y1, P0, P1 = *conf.YAW, *conf.PITCH; U = np.array(M.UBT); OFF = np.array([conf.BORE[0], -conf.BORE[1], conf.SET]); EYE = np.array([conf.RING[0] + conf.BORE[0], conf.RING[1] - conf.BORE[1], conf.BACK + conf.SET]); L = "weapons/stationary/berezin_ubt/"


def setting():
    """From the finished files of every version: start of the bullet in the gun, tilt of the gun in the mount (degrees, up is minus), eye."""
    o = {}; vec = lambda m: np.array([float(x) for x in m[1].split("/")]) if m else np.zeros(3)
    for f in [PV.D / "mil_the_mi4.tweak", *(q for k in cas.ALL for q in cas.OUT.rglob(k + ".tweak"))]:
        t = f.read_text().replace("\r", ""); m = re.search(r"addTemplate (\S+_ubt)\nObjectTemplate.setPosition (\S+)\n(?:ObjectTemplate.setRotation (\S+)\n)?(?:.*\n){2}ObjectTemplate.setPosition (\S+)", t); w = (PV.D if m[1] == conf.GUN else cas.OUT) / f"{m[1]}/{m[1]}.tweak"
        o[f.stem] = vec(re.search(r"projectileStartPosition (\S+)", w.read_text())), vec([0, m[3] or "0/0/0"])[1], vec([0, m[4]])
    return o


def miss(s, x):
    """Height of the bullet over the line of sight x metres away, m."""
    a = np.radians(-s[1]); y, z = s[0][1:]; return -conf.BORE[1] + y * np.cos(a) + z * np.sin(a) + x * np.tan(a) - conf.drop(x) - s[2][1]


SETS = setting(); START, TILT, EYE = SETS["mil_the_mi4"]


def setup():
    global GUN, TX
    CC.setup(); W = CC.W; m = PV.load(PV.D / f"{conf.GUN}/meshes/{conf.GUN}.bundledmesh"); GUN = [PV.soup(m, 1, l) for l in range(3)]; d = cas.ROOT / "work/castex"; T = []
    for n in ("berezin_c.dds", "berezin_b.dds"): f = d / n; f.write_bytes(W.read(L + "textures/" + n)) if not f.exists() else None; T.append(dds.read(f).astype(float))
    TX = dict(CC.TX); TX["ubt"] = tuple(T); TX["sight"] = (T[0], None)


def R(yaw, pit): return rot("y", yaw) @ rot("x", pit)


def gun(yaw=0, pit=0, l=0): r = R(yaw, pit); return [("sight" if i else "ubt", (P @ R(0, TILT).T + OFF) @ r.T + U, N @ (r @ R(0, TILT)).T, uv) for i, (_, P, N, uv) in enumerate(GUN[l])]


def hit(T, o, f):
    """Distance along the ray to the first triangle, front faces only when looking (cull)."""
    a = T[:, 0]; e1, e2 = T[:, 1] - a, T[:, 2] - a; h = np.cross(f, e2); det = np.einsum("ij,ij->i", e1, h); det = np.where(abs(det) < 1e-12, 1e-12, det); t0 = o - a; q = np.cross(t0, e1); u = np.einsum("ij,ij->i", t0, h) / det; w = q @ f / det; t = np.einsum("ij,ij->i", e2, q) / det; ok = (u >= 0) & (w >= 0) & (u + w <= 1) & (t > .02); return t[ok].min() if ok.any() else 99


def aim(yaw, pit): r = R(yaw, pit); f = r @ R(0, TILT) @ [0, 0, 1]; return U + r @ (OFF + R(0, TILT) @ START), f


def fire(a):
    k, y, p = a; s = CC.whole(k) if k else PV.soup(CC.SC[0], 1, 0, CC.OFF); T = np.concatenate([q[1] for q in s if q[0] != "ubt"]); o, f = aim(y, p); n = np.cross(f, [0, 1, 0]); n /= np.linalg.norm(n); m = np.cross(n, f)
    return k, y, p, min(hit(T, o + n * a_ + m * b_, f) for a_, b_ in ((0, 0), (.03, 0), (-.03, 0), (0, .03), (0, -.03)))


def pierce(A, B):
    """Edges of the triangles A that go through the triangles B -> how deep, metres, and the place."""
    E = np.concatenate([A[:, [0, 1]], A[:, [1, 2]], A[:, [2, 0]]]); l, h = E.min(1), E.max(1); u, v = B.min(1), B.max(1); i, j = np.nonzero((l[:, None] <= v).all(2) & (h[:, None] >= u).all(2)); T, a = B[j], E[i, 0]; d = E[i, 1] - a
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); k = np.linalg.norm(n, axis=1); n /= np.maximum(k, 1e-12)[:, None]; s0, s1 = np.einsum("ij,ij->i", a - T[:, 0], n), np.einsum("ij,ij->i", E[i, 1] - T[:, 0], n); ok = (s0 * s1 < 0) & (k > 1e-10); T, a, d, n, s0, s1 = (q[ok] for q in (T, a, d, n, s0, s1))
    p = a + d * (s0 / (s0 - s1))[:, None]; c = np.stack([np.einsum("ij,ij->i", np.cross(T[:, (q + 1) % 3] - T[:, q], p - T[:, q]), n) for q in range(3)], 1); q = (c > 0).all(1); return np.minimum(abs(s0), abs(s1))[q], p[q]


def clash(a):
    """Does the gun turned this way cut into the machine: walls, plate and glass of the gondola, its lining, seat and boxes, legs? Every edge of one against every triangle of the other, both ways."""
    y, p = a; m = np.concatenate([q[1] for q in PV.soup(CC.SC[0], 1, 0, CC.OFF)]); G = np.concatenate([q[1] for q in gun(y, p)]); lo, hi = G.min((0, 1)) - .01, G.max((0, 1)) + .01; m = m[(m.min(1) < hi).all(1) & (m.max(1) > lo).all(1)]
    o = [pierce(G, m), pierce(m, G)]; d, at = np.concatenate([q[0] for q in o]), np.concatenate([q[1] for q in o]); k = d > .0005; return y, p, round(float(d[k].max()), 4) if k.any() else 0., at[k][d[k].argmax()].round(3).tolist() if k.any() else None, int(k.sum())


def reticle():
    """Degrees between the middle of the screen and the line from the eye through the centre of the reticle (its place in the texture of the sight glass, the face turned to the gunner)."""
    _, P, _, uv = GUN[0][1]; c = np.array([.6396, .3118]); O = []
    for p, q in zip(P, uv.reshape(-1, 3, 2)):
        w = np.linalg.lstsq(np.stack([q[1] - q[0], q[2] - q[0]], 1), c - q[0], rcond=None)[0]; o = p[0] + w[0] * (p[1] - p[0]) + w[1] * (p[2] - p[0])
        if w.min() > -.001 and w.sum() < 1.001 and np.cross(p[1] - p[0], p[2] - p[0])[2] < 0: O.append(o)
    d = R(0, TILT) @ O[0] + OFF - EYE; return np.degrees(np.arctan2(d[:2], d[2])).round(2)


def glass(l):
    """Faults of the sight pane: open edges, turned normals, lopsided outline, rings that the gunner sees as ovals."""
    _, P, N, uv = GUN[l][1]; o = []; _, v = np.unique(P.reshape(-1, 3).round(5), axis=0, return_inverse=True); v = v.reshape(-1, 3); e = np.concatenate([v[:, [0, 1]], v[:, [1, 2]], v[:, [2, 0]]]); k = e[:, 0] * 100000 + e[:, 1]; b = e[:, 1] * 100000 + e[:, 0]
    if len(np.unique(k)) != len(k) or not np.isin(k, b).all(): o.append("pane is not closed")
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
    if np.einsum("ijk,ik->ij", N, n).min() < .5: o.append("pane normals")
    for w in (n @ [0, -.5, -.8660] > .9999, n @ [0, .5, .8660] > .9999):
        x, y = P[w][..., 0].ravel(), P[w][..., 1].ravel(); c = (x.min() + x.max()) / 2
        if max(min(np.hypot(2 * c - a - x, d - y)) for a, d in zip(x, y)) > .001: o.append("pane is lopsided")
        A = np.linalg.lstsq(np.c_[P[w][..., :2].reshape(-1, 2), np.ones(w.sum() * 3)], uv.reshape(-1, 3, 2)[w].reshape(-1, 2), rcond=None)[0]
        if abs(abs(A[1, 1] / A[0, 0]) - 1) > .02: o.append("rings are oval")
    return o


def below(a):
    """How many degrees under the aiming point the gunner still sees past his own machine."""
    y, p = a; T = np.concatenate([q[1] for q in PV.soup(CC.SC[0], 1, 0, CC.OFF) if q[0] != "glass"]); T = T[(T[..., 1].min(1) < -.55) & (T[..., 2].max(1) > 1)]; r = R(y, p); o = U + r @ EYE; n = -.5; F = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    for g in np.arange(0, 8.1, .5):
        f = r @ [0, -np.sin(np.radians(g)), np.cos(np.radians(g))]
        if hit(T[F @ f < 0], o, f) < 5: break          # the game does not draw faces seen from behind
        n = g
    return y, p, float(n)


def through(a):
    """Pixels of a wide screen where the gunner looks at his own machine from behind: the game draws nothing there. Happens when the eye leaves the gondola through the belly or a wall. zn - near plane of the camera, its real size in the game is not known."""
    y, p, zn = a; r = R(y, p); e = U + r @ EYE; holes.near = lambda P, N, UV, eye, f: show.near(P, N, UV, eye, f, zn); return y, p, zn, int((holes.look(PV.soup(CC.SC[0], 1, 0, CC.OFF), tuple(e), tuple(e + r @ [0, 0, 1]), W=516, H=216, fov=63) == 2).sum())


def posed(dy=0., l=0):
    """Outside model with the wheels moved by dy metres, vertex by vertex: the legs stretch."""
    b = CC.SC[0]; V = b.vertices.reshape(-1, b.stride // 4); p = V[:, 6].copy().view(np.uint32) & 255; X, N_ = V[:, :3].astype(float).copy(), V[:, 3:6].astype(float).copy(); I = np.asarray(b.indices); o = []
    for k, c in CC.OFF.items(): q = p == k; X[q] += np.asarray(c) + [0, dy * (k < 5), 0]
    for a in b.geoms[1][l].materials: i = (I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3); o.append((PV.kind(a), X[i], N_[i], V[i][..., 7:9]))
    return o


def shot(a):
    n, k, y, p, eye, at, w, h, kw = a; s = ([q for q in CC.whole(k) if q[0] != "ubt"] if k else posed() + PV.soup(CC.SC[1], 0, 0, at=M.HUB)) + gun(y, p)
    if eye is None: r = R(y, p); eye = U + r @ EYE; at = eye + r @ [0, 0, 1]
    return n, view(s, tuple(eye), tuple(at), w, h, tex=TX, **kw)


g = dict(fov=63)
J = [("1_side", None, 0, 0, (-3.2, -.9, 4.6), (-.1, -.90, 1.9), 800, 480, {}), ("2_low", None, 20, 30, (1.6, -1.5, 4.6), (0, -.90, 2.1), 800, 480, dict(fov=42)), ("3_front", None, -20, 15, (-1.1, -1.0, 4.2), (0, -.90, 2.1), 800, 480, dict(fov=42)), ("4_all", None, 0, 10, (-7.5, .6, 8.5), (0, .2, -.6), 800, 480, dict(fov=40)),
     ("5_eye0", None, 0, 0, None, None, 800, 480, g), ("6_eyedown", None, 0, P1, None, None, 800, 480, g), ("7_eyeright", None, Y1, 5, None, None, 800, 480, g), ("8_eye_cas", cas.MX, 0, -4, None, None, 800, 480, g)]

if __name__ == "__main__":
    setup(); bad = []; D = cas.ROOT / "mil_the_mi4/preview/ubt"; D.mkdir(parents=True, exist_ok=True)
    Q = [(k, y, p) for k in (None, cas.MX) for y in range(Y0, Y1 + 1, 5) for p in [P0, *range(0, P1, 5), P1]] + [(cas.AF, y, p) for y in (Y0, 0, Y1) for p in (P0, 0, 12, P1)]
    e = reticle(); print("reticle centre off the screen centre, degrees right/up:", e); bad += ["sight is off"] if abs(e).max() > .1 else []
    p = [(l, *glass(l)) for l in range(3) if glass(l)]; print("sight pane, faults:", p or "none"); bad += ["sight pane"] if p else []
    D_ = (10, 50, 100, 150, 200, 300)
    for k, q in SETS.items(): h = [round(100 * float(miss(q, x))) for x in D_]; print("bullet above/below the crosshair, cm at", D_, "m:", h, k); bad += ["sight not zeroed " + k] if max(abs(i) for i in h[1:5]) > 10 or abs(h[0]) > 16 or abs(q[0][0] + OFF[0] - q[2][0]) > .01 else []
    with ProcessPoolExecutor(6) as ex:
        C = list(ex.map(clash, [(y, p) for y in range(Y0, Y1 + 1, 5) for p in [P0, *range(0, P1, 5), P1]])); c = [q for q in C if q[2]]; print("gun cuts into the machine in", len(c), "of", len(C), "directions (yaw, pitch, depth m, place, edges):", sorted(c, key=lambda q: -q[2])[:6]); bad += ["gun in the walls"] if c else []
        V = list(ex.map(below, [(y, p) for y in (Y0, -15, 0, 10, Y1) for p in (P0, 0, 8, 15, P1)])); lo = min(v[2] for v in V); print("view below the crosshair, degrees: ahead", next(v[2] for v in V if v[:2] == (0, 0)), "worst", min(V, key=lambda v: v[2])); bad += ["sight blocked by the wall"] if lo < 1 else []
        X = list(ex.map(through, [(y, p, zn) for y in (Y0, -15, 0, 10, Y1) for p in (P0, 0, 10, P1) for zn in (.05, .1)])); print("camera through the wall, pixels: worst", max(X, key=lambda q: q[3])); bad += ["camera leaves the gondola"] if max(q[3] for q in X) > 100 else []
        F = ex.map(fire, Q, chunksize=8); I = ex.map(shot, J); own = [(k, y, p, round(float(d), 2)) for k, y, p, d in F if d < 50]; print("directions", len(Q), "hits itself:", len(own), own[:30]); im = [i for _, i in I]
    im = [np.asarray(i).clip(0, 255).astype(np.uint8) for i in im]; Image.fromarray(np.concatenate([np.concatenate(im[i:i + 2], 1) for i in range(0, 8, 2)])).save(D / "ubt.png"); print("RESULT UBT:", bad + (["shoots itself"] if own else []) or "clean")
