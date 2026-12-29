"""Does the collision follow the visible machine? After every change of the shape bullets must still hit where the eye sees metal. Reads the finished files. python3 mil_the_mi4/tools/colfit.py
1. Distance from the collision surface to the visible one. 2. The doorway: open for bullets on the transport, shut on the CAS versions and shut for soldiers, as on the PR helicopters.
3. Slits: can the inner side of a layer be seen from anywhere outside? Two sheets with edges of different detail leave a slit that no distance shows."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import cas, model as M, preview as V
from bake import OFF
from bf2map import colmesh as C
from meshlib import norm, raster

SLIT = {0: 30, 1: 100, 2: 100}          # cm2 that a bullet, and a wheel or a boot, may find open
KIND = {0: ("bullets", .05), 1: ("vehicles", .15), 2: ("soldiers", .08)}          # 95 % of the surface must lie closer than this


def closest(p, T, K=48):
    """Distance of the points to the nearest triangle: exact for the K triangles whose bounding spheres are nearest."""
    c = T.mean(1); R = np.linalg.norm(T - c[:, None], axis=2).max(1); K = min(K, len(T)); d = np.linalg.norm(p[:, None] - c[None], axis=2) - R; j = np.argpartition(d, K - 1, axis=1)[:, :K]; a, ab, ac = T[j, 0], T[j, 1] - T[j, 0], T[j, 2] - T[j, 0]; n = np.cross(ab, ac); nn = np.maximum((n * n).sum(2), 1e-18)
    w = ((p[:, None] - a) * n).sum(2) / nn; q = p[:, None] - a - w[..., None] * n; u, v = (np.cross(q, ac) * n).sum(2) / nn, (np.cross(ab, q) * n).sum(2) / nn; r = np.where((u >= 0) & (v >= 0) & (u + v <= 1), np.abs(w) * np.sqrt(nn), 1e9)
    for o, e in ((a, ab), (a + ab, ac - ab), (a + ac, -ac)): s = np.clip(((p[:, None] - o) * e).sum(2) / np.maximum((e * e).sum(2), 1e-18), 0, 1); r = np.minimum(r, np.linalg.norm(p[:, None] - o - s[..., None] * e, axis=2))
    return r.min(1)


def points(T, step=.2):
    o = []
    for t in T: n = int(np.ceil(np.linalg.norm(t - np.roll(t, 1, 0), axis=1).max() / step)) + 1; i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); k = i + j <= n; o.append(t[0] + i[k][:, None] / n * (t[1] - t[0]) + j[k][:, None] / n * (t[2] - t[0]))
    return np.concatenate(o)


def tris(c): return c.verts[c.faces[:, :3]].astype(float)


def meets(T, o, d):
    """Does the ray hit one of the triangles within the left half of the machine?"""
    a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(d, b); e = (a * h).sum(1); f = np.divide(1, e, out=np.zeros_like(e), where=np.abs(e) > 1e-12); s = o - T[:, 0]; u = f * (s * h).sum(1); q = np.cross(s, a); v = f * (q @ d); t = f * (b * q).sum(1); return bool(((f != 0) & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < 1.6)).any())


def far(a): return closest(*a)


def slits(a):
    """Inner sides seen from one direction: [(cm2, place)]. One pixel is a centimetre."""
    T, d = a; r = norm(np.cross((0, 1, 0) if abs(d[1]) < .99 else (1, 0, 0), d)); u = np.cross(d, r); q = np.stack([T @ r, T @ u, T @ d], 2); lo = q[..., :2].min((0, 1)) - .02; q[..., :2] = (q[..., :2] - lo) * 100; W, H = np.ceil(q[..., :2].max((0, 1))).astype(int) + 2
    i, _, z = raster(q, int(W), int(H)); v = np.einsum("ij,ij->", T[:, 0], np.cross(T[:, 1], T[:, 2])); back = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) @ d) * np.sign(v) > 0; m = (i >= 0) & back[np.maximum(i, 0)]; m = np.logical_and.reduce([np.roll(m, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)])          # lines one or two pixels wide along an edge are rounding
    if not m.any(): return []
    y, x = np.nonzero(m); P = np.outer((x + .5) / 100 + lo[0], r) + np.outer((y + .5) / 100 + lo[1], u) + np.outer(z[y, x], d); k = np.unique(np.round(P / .4).astype(int), axis=0, return_inverse=True)[1].reshape(-1); return [(int((k == j).sum()), P[k == j].mean(0).round(2).tolist()) for j in np.unique(k)]


if __name__ == "__main__":
    b, *_ = V.scene(); see = np.concatenate([P for _, P, _, _ in V.soup(b, 1, 0, OFF)]); cm = C.parse((V.D / f"meshes/{V.N}.collisionmesh").read_bytes()); bad = 0; y0, y1 = M.DOORY; z1, z0 = M.DOOR; G = [(y, z) for y in np.linspace(y0 + .25, y1 - .25, 6) for z in np.linspace(z0 + .2, z1 - .2, 4)]
    doorway = lambda T: np.mean([meets(T, np.array([-2., y, z]), np.array([1., 0, 0])) for y, z in G]); body = {c.kind: tris(c) for c in cm.geoms[0][1]}
    with ProcessPoolExecutor(8) as ex:
        for k, T in body.items():
            p = points(T); w = (p[:, 0] < -.7) & (p[:, 2] < M.DOOR[0] + .05) & (p[:, 2] > M.DOOR[1] - .05); p = p[~w]; d = np.concatenate(list(ex.map(far, [(p[i:i + 250], see) for i in range(0, len(p), 250)]))); n, lim = KIND[k]; e = float(np.percentile(d, 95)); bad += e > lim          # without the doorway, where there is nothing to see
            print(f"{n}: {len(T)} triangles, from the visible surface: mean {d.mean() * 100:.1f} cm, 95 % closer than {e * 100:.1f} cm (limit {lim * 100:.0f}), farthest {d.max() * 100:.0f} cm at {p[d.argmax()].round(2).tolist()}")
    panel = C.parse((cas.OUT / f"{cas.S5}_racks/meshes/{cas.S5}_racks.collisionmesh").read_bytes()).geoms[0][0]; D = [("transport, bullets", body[0], 0), ("transport, soldiers", body[2], 1), ("CAS, bullets", np.concatenate([body[0], *[tris(c) for c in panel if c.kind == 0]]), 1)]
    for n, T, want in D: s = doorway(T); ok = abs(s - want) < .01; bad += not ok; print(f"doorway, {n}: {s:.0%} of the rays stopped, wanted {want:.0%}")
    n = 60; h = 1 - 2 * (np.arange(n) + .5) / n; w = np.pi * (1 + 5 ** .5) * np.arange(n); D = np.stack([np.cos(w) * np.sqrt(1 - h * h), h, np.sin(w) * np.sqrt(1 - h * h)], 1); shut = {0: np.concatenate([body[0], *[tris(c) for c in panel if c.kind == 0]]), 1: body[1], 2: body[2]}
    with ProcessPoolExecutor(8) as ex:
        for k, T in shut.items():
            R = sorted((q for r in ex.map(slits, [(T, d) for d in D]) for q in r), reverse=True); s = R[0][0] if R else 0; lim = SLIT[k]; bad += s > lim; print(f"{KIND[k][0]}: inner side seen from outside through a slit, at most {s} cm2 (limit {lim})" + (f" at {R[0][1]}, further {[q for q in R if q[0] > lim][1:5]}" if s > lim else ""))
    print("RESULT COLLISION:", "clean" if not bad else f"{bad} problems")
