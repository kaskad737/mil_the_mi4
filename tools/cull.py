"""Removes from the pilots' view (geom 0, lod 1) every triangle that cannot be seen from either pilot seat. A back face is invisible in game and hides nothing;
glass hides nothing. The head may move: 30 cm to any side, 20 cm up, full turn. The nose and the air intakes stay whole, without ragged edges."""
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from meshlib import raster, A
from show import near
import conf, model as M

EYES = (conf.EYE, (.47, 1.69, 1.07)); R = 1500; SIDE, UP, FACE = .30, .20, .12
MOVING = (5, 6, 7, 8, 9, 10)                   # sticks and the gun move: they hide nothing. The sticks always stay
STICKS = (8, 9, 10)                        # and the fan blades


def heads(k=1.):
    """Head positions around both seats, at least FACE from every pane of the canopy: nearer than that the camera itself cuts the glass and the posts."""
    o = []; pane = []; HB, HR = np.array(M.HB, float), np.array(M.HR, float)
    for s in (1, -1):
        for i in range(5):
            q = np.array([HB[i], HB[i + 1], HR[i + 1], HR[i]]) * [s, 1, 1]; n = np.cross(q[2] - q[0], q[3] - q[1]); n /= np.linalg.norm(n); pane.append((q.mean(0), n * np.sign(n @ (q.mean(0) - A(0, 1.4, .6)))))
    for e in EYES:
        for x in (-1, 0, 1):
            for y in (-.25, 0, .5, 1):
                for z in (-1, 0, 1):
                    p = A(*e) + A(x * SIDE * k, y * UP * k, z * SIDE * k)
                    for _ in range(20):
                        for c, n in pane: p = p - max(0, (p - c) @ n + FACE) * n
                    o.append(p)
    return np.unique(np.round(o, 3), axis=0)


def whole(m, off, ok):
    """Faces that stay even where the eye test did not reach: the nose with its underside, the air intakes, a main wheel of which any part is seen, and one more row around everything seen on the hull."""
    n = 0; out = ok.copy(); wheels = set(); i = 0
    for g in m.g:
        if g[3].startswith("wheel") and ok[i:i + len(g[2])].any(): wheels.add(g[5])
        i += len(g[2])
    for g in m.g:
        P = (g[0] + np.asarray(off.get(g[5], (0, 0, 0))))[g[2]]; k = ok[n:n + len(g[2])]; c = P.mean(1); q = np.zeros(len(P), bool); nm = g[3].split("@")[0]
        if nm == "body":
            q = c[:, 2] > .42
            if k.any(): key = np.round(P * 1000).astype(int); near_ = set(map(tuple, key[k].reshape(-1, 3))); q |= np.array([any(tuple(v) in near_ for v in f) for f in key])
        elif nm in ("earL", "earlip", "earin", "earback", "earwall", "fair", "win0", "win1", "win2", "win3"): q[:] = True
        elif nm.startswith("wheel") and g[5] in wheels: q[:] = True
        out[n:n + len(g[2])] |= q; n += len(g[2])
    return out


def seen(a):
    P, solid, eye = a; I = np.repeat(np.arange(len(P), dtype=float)[:, None, None], 3, 1).repeat(2, 2); hit = np.zeros(len(P), bool); n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); front = np.einsum("ij,ij->i", n, eye - P[:, 0]) > 0
    for f, u in (((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0)), ((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1))):
        f, u = A(*f), A(*u); r = np.cross(u, f)
        def draw(q):
            T, _, k = near(P[q], P[q], I[q], eye, f, .02)
            if not len(T): return None
            d = T - eye; c = d @ f; sc = np.stack([R / 2 * (1 + (d @ r) / c), R / 2 * (1 - (d @ u) / c), -1 / c], 2); i, _, z = raster(sc, R, R); return np.where(i >= 0, k[:, 0, 0].astype(int)[np.maximum(i, 0)], -1), z
        o = draw(front & solid); wall = np.full((R, R), 1e30)
        if o: hit[np.unique(o[0][o[0] >= 0])] = True; wall = o[1]
        rest = front & ~solid
        for _ in range(12):          # glass and moving parts: layer after layer
            o = draw(rest) if rest.any() else None
            if o is None or not (o[0] >= 0).any(): break
            s = np.unique(o[0][(o[0] >= 0) & (o[1] <= wall)]); hit[s] = True; rest[np.unique(o[0][o[0] >= 0])] = False
    return hit


def cull(m, off):
    """Drops unseen faces in place. -> (triangles before, after)"""
    P = np.concatenate([(g[0] + np.asarray(off.get(g[5], (0, 0, 0))))[g[2]] for g in m.g]); part = np.concatenate([np.full(len(g[2]), g[5]) for g in m.g]); solid = ~np.isin(part, MOVING) & np.concatenate([np.full(len(g[2]), g[4] != "glass") for g in m.g])
    with ProcessPoolExecutor(10) as ex: ok = np.any(list(ex.map(seen, [(P, solid, e) for e in heads()])), 0) | np.isin(part, STICKS)
    ok = whole(m, off, ok)
    n, out = 0, []
    for g in m.g:
        k = ok[n:n + len(g[2])]; n += len(g[2])
        if k.any(): out.append([*g[:2], g[2][k], *g[3:]])
    m.g = out; return n, int(ok.sum())
