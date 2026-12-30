"""Nothing pokes through and nothing floats. Reads the finished files. python3 mil_the_mi4/tools/stick.py"""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import re
import conf, model as M, preview as V
from bake import OFF
from holes import near, norm, A, raster


def first(soup, eye, at, W=600, H=450, fov=70):
    """Which material is seen first at each point (back faces are invisible) and where it is in space."""
    eye, at = A(*eye), A(*at); f = norm(at - eye); r = norm(np.cross(A(0, 1, 0), f)); u = np.cross(f, r); s = H / 2 / np.tan(np.radians(fov / 2)); Z = np.full((H, W), 1e30); K = np.zeros((H, W), int)
    for n, (k, P, N, UV) in enumerate(soup):
        P, _, _ = near(P, N, UV, eye, f)
        if not len(P): continue
        d = P - eye; q = (np.einsum("ij,ij->i", np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), -d[:, 0]) > 0) | (k == "glass")
        if not q.any(): continue
        c = np.maximum(d @ f, .01)[q]; i, _, z = raster(np.stack([W / 2 + s * (d @ r)[q] / c, H / 2 - s * (d @ u)[q] / c, -1 / c], 2), W, H); b = (i >= 0) & (z < Z - 1e-9); Z[b] = z[b]; K[b] = {"ext": 1, "int": 2, "pit": 2, "glass": 3, "disk": 4, "gun": 1}[k]
    y, x = np.nonzero(K); dep = 1 / -Z[y, x]; X = eye + dep[:, None] * (f + ((x - W / 2) / s)[:, None] * r - ((y - H / 2) / s)[:, None] * u); return K, (y, x), X


def job(a):
    n, bad, *q = a; K, (y, x), X = first(*q); b = K[y, x] == bad
    if bad == 1: b &= ~((X[:, 0] < -.75) & (X[:, 2] < -1.0) & (X[:, 2] > -2.4))      # the door jamb is not skin
    return n, int(b.sum()), X[b].mean(0).round(2).tolist() if b.any() else None


def parts(soup):
    """Separate mesh pieces: vertices merged by position."""
    T = np.concatenate([x[1] for x in soup]); q = np.round(T.reshape(-1, 3) / .0015).astype(int); _, inv = np.unique(q, axis=0, return_inverse=True); inv = inv.reshape(-1, 3); p = np.arange(inv.max() + 1)
    while True:
        m = p[inv].min(1); o = p.copy()
        for c in range(3): np.minimum.at(p, inv[:, c], m)
        p = p[p]
        if (o == p).all(): break
    return T, p[inv[:, 0]]


def floating(T, L, cell=.02):
    """Pieces that touch nothing else (gap over about 2 cm)."""
    pts, own = [], []
    for t, l in zip(T, L):
        n = int(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])) / (cell * .8)) + 1; a, b = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); k = a + b <= n; a, b = a[k] / n, b[k] / n
        pts.append(t[0] + a[:, None] * (t[1] - t[0]) + b[:, None] * (t[2] - t[0])); own.append(np.full(len(a), l))
    P = np.concatenate(pts); O = np.concatenate(own); g = np.floor((P - P.min(0)) / cell).astype(np.int64) + 1; D = g.max(0) + 3; key = g[:, 0] * D[1] * D[2] + g[:, 1] * D[2] + g[:, 2]
    u = np.unique(np.stack([key, O], 1), axis=0); root = {l: l for l in np.unique(L)}
    def f(x):
        while root[x] != x: x = root[x]
        return x
    for dx in (0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                s = u[:, 0] + dx * D[1] * D[2] + dy * D[2] + dz; i = np.searchsorted(u[:, 0], s)
                for e in range(3):
                    j = np.minimum(i + e, len(u) - 1); h = (u[j, 0] == s) & (u[j, 1] != u[:, 1])
                    for a, b in np.unique(np.stack([u[h, 1], u[j[h], 1]], 1), axis=0): root[f(a)] = f(b)
    big = f(L[np.argmax(np.bincount(L)[L])]); return [(T[L == l].reshape(-1, 3).min(0).round(2).tolist(), T[L == l].reshape(-1, 3).max(0).round(2).tolist()) for l in root if f(l) != big]


def hang(a):
    """Pieces that hang in the air seen from d metres: a gap narrower than a pixel at that distance (1080 lines, 0.9 rad) does not count."""
    s, d = a; return floating(*parts(s), max(.02, d * .9 / 1080 / 2))


if __name__ == "__main__":
    b, r, t, tex, gun = V.scene(); J = []
    q = [(-1.0, -.72, -1.18), (-1.0, .74, -1.18), (-1.0, .74, -2.2), (-1.0, -.72, -2.2)]; q3 = [(-1.0, -.72, -1.1), (-1.0, -.72, -2.3), (-.3, -.86, -2.3), (-.3, -.86, -1.1)]; Q = np.array([[p[0], p[1], p[2]] for p in (q, q3)] + [[p[0], p[2], p[3]] for p in (q, q3)], float); door = [("glass", Q, Q * 0, Q[..., :2] * 0)]
    for l in (0, 1, 2):
        s = V.soup(b, 1, l, OFF) + door
        for y in range(0, 360, 15):
            for h in (-2.5, .6, 4): a = np.radians(y); J.append((f"cabin outwards, LOD{l}, {y}/{h}", 2, s, (6 * np.sin(a), h, 6 * np.cos(a) - .3), (0, .3, .2)))
    q2 = [(-1.25, -1.6, -.4), (-1.25, 1.2, -.4), (-1.25, 1.2, -9.), (-1.25, -1.6, -9.)]; w2 = [(-1.25, -1.6, -.4), (-1.25, -1.6, -9.), (-.7, -1.6, -9.), (-.7, -1.6, -.4)]; Q = np.array([[p[0], p[1], p[2]] for p in (q, w2)] + [[p[0], p[2], p[3]] for p in (q, w2)], float); d2 = [("glass", Q, Q * 0, Q[..., :2] * 0)]
    for n, l, e in (("pilot", 0, conf.EYE), ("co-pilot", 0, (.47, 1.69, 1.07)), ("passenger L", 1, V.px(1)), ("passenger R", 1, V.px(6))):
        s = V.soup(b, 0, l, OFF) + d2
        for y in range(0, 360, 45):
            for p in (-55, 0, 45): a, c = np.radians(y), np.radians(p); J.append((f"skin inwards, {n}, {y}/{p}", 1, s, e, tuple(A(*e) + [np.sin(a) * np.cos(c), np.sin(c), np.cos(a) * np.cos(c)])))
    with ProcessPoolExecutor(6) as ex: R = list(ex.map(job, J, chunksize=8))
    for g in ("cabin outwards, LOD0", "cabin outwards, LOD1", "cabin outwards, LOD2", "skin inwards, pilot", "skin inwards, co-pilot", "skin inwards, passenger L", "skin inwards, passenger R"):
        k = [x for x in R if x[0].startswith(g)]; print(g, "points:", sum(x[1] for x in k), sorted(k, key=lambda x: -x[1])[:3])
    A_ = [("outside LOD0", V.soup(b, 1, 0, OFF), 0), ("cabin", V.soup(b, 0, conf.CABIN, OFF), 0), ("main rotor", V.soup(r, 0, 0), 0), ("tail rotor", V.soup(t, 0, 0), 0)]
    # the machine as it stands at every distance: each part switches LODs at its own one, and at every step the rotors must stay on their shafts
    far = lambda f, g: [int(x) for x in re.findall(rf"setSubGeometryLodDistance {g} \d (\d+)", (V.D / f).read_text())]; D = far(f"{V.N}.tweak", 1), far(f"{V.N}_mainrotor/{V.N}_mainrotor.tweak", 0), far(f"{V.N}_tailrotor/{V.N}_tailrotor.tweak", 0); seen = set()
    for d in sorted({0, *sum(D, [])}):
        k = tuple(sum(d >= x for x in q) for q in D)
        if k not in seen: seen.add(k); A_.append((f"whole machine from {d} m, LOD {k}:", V.soup(b, 1, k[0], OFF) + V.soup(r, 0, k[1], at=M.HUB) + V.soup(t, 0, k[2], at=M.TAIL), d))
    # the armed versions the same way: a bar of a weapon rack that ends beside its spar is seen by no other check
    import cas, cas_check as CC
    CC.setup()
    for v in cas.ALL:
        E = [int(x) for x in re.findall(r"setSubGeometryLodDistance 0 \d (\d+)", (cas.OUT / (v if v == cas.AF else "") / f"{v}_racks/{v}_racks.tweak").read_text())]
        for d in sorted({0, *D[0], *E}): h, q = (sum(d >= x for x in c) for c in (D[0], E)); A_.append((f"{v} from {d} m, hull LOD {h}, racks LOD {q}:", V.soup(b, 1, h, OFF) + CC.rack(v, q) + sum((CC.stock(n, q, w) for n, p in CC.items(v) for w in p), []), d))
    bad = 0
    with ProcessPoolExecutor(8) as ex:
        for (n, *_), o in zip(A_, ex.map(hang, [q[1:] for q in A_])): bad += len(o); print("hangs in the air,", n, o or "none")
    print("RESULT:", "clean" if not bad else f"{bad} pieces hang in the air")
