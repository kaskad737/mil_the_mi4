"""Simple solids: loft, tube, box, lathe, framed window. UV in chart fractions [0..1]."""
import numpy as np
from meshlib import A, norm

FREE = dict(ext=.020, int=.026, pit=.0112)          # sheet -> metres at density 1 that make three free pixels and a rest for rounding: the flat faces of one part keep this distance on the UV


def grid(m, P, chart, size, sheet="ext", mat="skin", dens=1., part=0, skip=None, flip=False, s=None, t=None, crease=45, draw=None, cx=False):
    """P[i][j] - point grid. s, t - UV fractions. skip(i,j) - cut out a cell."""
    P = np.asarray(P, float); n, k = P.shape[:2]
    m.c.add(chart, size[0], size[1], sheet, mat, dens)
    s = np.linspace(0, 1, n) if s is None else np.asarray(s, float)
    t = np.linspace(0, 1, k) if t is None else np.asarray(t, float)
    S = np.broadcast_to(s[:, None], (n, k)) if s.ndim == 1 else s
    T = np.broadcast_to(t[None], (n, k)) if t.ndim == 1 else t
    F = []
    for i in range(n - 1):
        for j in range(k - 1):
            if skip and skip(i, j): continue
            a, b, c, d = i * k + j, (i + 1) * k + j, (i + 1) * k + j + 1, i * k + j + 1
            p = P.reshape(-1, 3)
            # the shorter diagonal
            F += [[a, b, c], [a, c, d]] if np.linalg.norm(p[a] - p[c]) <= np.linalg.norm(p[b] - p[d]) + 1e-6 else [[a, b, d], [b, c, d]]
    m.add(P.reshape(-1, 3), np.stack([S.reshape(-1), T.reshape(-1)], 1), F, chart, draw or sheet, part, crease, flip)


def tube(m, pts, r, seg, chart, sheet="ext", mat="metal", dens=.6, part=0, cap=False, crease=130, flat=1., mouth=None):
    """Pipe through the points. A ring at a bend lies in the plane that halves the bend and is stretched in it, as in a mitre joint: a ring turned towards one side squeezes the pipe on the other one.
    cap - closed ends; "own" gives every end its own place on the UV, for painted bars whose ends lie on different colours."""
    pts = np.asarray(pts, float); r = np.broadcast_to(np.asarray(r, float), (len(pts),))
    L = np.linalg.norm(np.diff(pts, axis=0), axis=1); assert L.min() > 1e-5, ("the same point twice: its ring would have no direction", chart); L = L.sum()
    loop = len(pts) > 3 and np.allclose(pts[0], pts[-1]); s = norm(np.diff(pts, axis=0)); a, b = np.concatenate([s[-1:] if loop else s[:1], s]), np.concatenate([s, s[:1] if loop else s[-1:]])          # directions before and behind every point; in a closed frame both ends meet in one ring
    along, d = a, norm(a + b); aside = norm(b - a); wide = 1 / np.maximum((d * a).sum(1), .66) - 1; up = norm(np.cross(pts[:-1] - pts.mean(0), pts[1:] - pts.mean(0)).sum(0)) if loop else A(0, 1, 0) if abs(d[0][1]) < .8 else A(1, 0, 0); e1 = None
    a = np.linspace(0, 2 * np.pi, seg + 1); G = []
    turned = lambda v, a, b: v - (b @ v) / (1 + a @ b) * (a + b)          # v, square to a, after the shortest turn from a to b
    for i, (p, q, w, u, k) in enumerate(zip(pts, d, r, aside, wide)):
        e1 = norm(np.cross(up, q) if loop or not i else turned(turned(e1, d[i - 1], along[i]), along[i], q)); e2 = np.cross(q, e1); o = w * (np.cos(a)[:, None] * e1 + flat * np.sin(a)[:, None] * e2)          # the section is carried along the tube, from ring to pipe to ring, so it does not twist at bends. Carried straight from ring to ring it collapses into a line where two square bends follow each other
        G.append(p + o + k * (o @ u)[:, None] * u)
    grid(m, G, chart, (L, 2 * np.pi * r.mean()), sheet, mat, dens, part, crease=crease, flip=True)
    if cap:
        for k, fl in ((0, False), (-1, True)):
            disc(m, G[k][:-1], pts[k], chart + "_cap" + ("01"[k] if cap == "own" else ""), (2 * r[k], 2 * r[k]), sheet, mat, dens, part, not fl)
    if mouth:       # tube cut: dark hole with a rim
        i = pts[-1] + (G[-1] - pts[-1]) * .82; grid(m, [G[-1], i], chart + "_lip", (.03, 2 * np.pi * r[-1]), sheet, mat, dens, part, flip=True)
        disc(m, i[:-1], pts[-1], chart + "_mouth", (2 * r[-1], 2 * r[-1]), sheet, mouth, dens, part, False)


def disc(m, ring, c, chart, size, sheet="ext", mat="metal", dens=.6, part=0, flip=False):
    n = len(ring); a = np.arange(n) / n * 2 * np.pi
    m.c.add(chart, size[0], size[1], sheet, mat, dens)
    P = np.concatenate([ring, [c]]); ST = np.concatenate([np.stack([.5 + .5 * np.cos(a), .5 + .5 * np.sin(a)], 1), [[.5, .5]]])
    m.add(P, ST, [[i, (i + 1) % n, n] for i in range(n)], chart, sheet, part, 45, flip)


def lathe(m, prof, seg, chart, axis, o, sheet="ext", mat="metal", dens=.8, part=0, crease=50, a0=0.):
    """prof: [(along the axis, radius)]"""
    axis = norm(np.asarray(axis, float)); up = A(0, 1, 0) if abs(axis[1]) < .8 else A(0, 0, 1)
    e1 = norm(np.cross(up, axis)); e2 = np.cross(axis, e1); a = np.linspace(0, 2 * np.pi, seg + 1) + a0
    G = [np.asarray(o) + x * axis + r * (np.cos(a)[:, None] * e1 + np.sin(a)[:, None] * e2) for x, r in prof]
    q = np.asarray(prof, float); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))])
    grid(m, G, chart, (l[-1], 2 * np.pi * max(q[:, 1]) * .8), sheet, mat, dens, part, s=l / l[-1], crease=crease, flip=True)


def box(m, c, size, chart, sheet="ext", mat="metal", dens=.6, part=0, R=None, faces="xXyYzZ", taper=None):
    """Box; faces in a row on the UV. R - 3x3 matrix (columns are axes)."""
    h = np.asarray(size, float) / 2; R = np.eye(3) if R is None else np.asarray(R, float)
    fs = {"x": ((-1, 0, 0), (0, 0, 1), (0, 1, 0)), "X": ((1, 0, 0), (0, 0, -1), (0, 1, 0)), "y": ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
          "Y": ((0, 1, 0), (1, 0, 0), (0, 0, -1)), "z": ((0, 0, -1), (-1, 0, 0), (0, 1, 0)), "Z": ((0, 0, 1), (1, 0, 0), (0, 1, 0))}
    dims = [(2 * abs(np.dot(h, fs[f][1])), 2 * abs(np.dot(h, fs[f][2]))) for f in faces]
    e_ = FREE.get(sheet, 0.) / dens; W = sum(d[0] for d in dims) + e_ * (len(dims) - 1); H = max(d[1] for d in dims); m.c.add(chart, W, H, sheet, mat, dens); x = 0
    P, ST, F = [], [], []
    for f, d in zip(faces, dims):
        if True:
            n, u, v = (np.array(q, float) for q in fs[f]); b = len(P)
            for a1, a2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                p = (n + a1 * u + a2 * v) * h
                if taper and p[1] > 0: p = p * [taper[0], 1, taper[1]]
                P.append(np.asarray(c) + R @ p)
                ST.append([(x + (a1 + 1) / 2 * d[0]) / W, (1 - (a2 + 1) / 2) * d[1] / H])
            q = np.array(P[b:]); nn = np.cross(q[1] - q[0], q[2] - q[0]); fl = nn @ (R @ n) < 0
            F += [[b, b + 1, b + 2], [b, b + 2, b + 3]] if not fl else [[b, b + 2, b + 1], [b, b + 3, b + 2]]
        x += d[0] + e_
    m.add(P, ST, F, chart, sheet, part, 30)


def solid(m, faces, chart, sheet="ext", mat="metal", dens=1., part=0):
    """Convex body from flat faces (lists of points), turned outwards; the faces lie in rows on the UV, tall ones first."""
    faces = [np.asarray(f, float) for f in faces]; mid = np.concatenate(faces).mean(0); Q = []
    for f in faces:
        n = np.cross(f, np.roll(f, -1, 0)).sum(0); f = f[::-1] if n @ (f.mean(0) - mid) < 0 else f; e = np.roll(f, -1, 0) - f; u = norm(e[np.linalg.norm(e, axis=1).argmax()]); n = norm(np.cross(f - f.mean(0), np.roll(f, -1, 0) - f.mean(0)).sum(0)); q = np.stack([f @ u, f @ np.cross(n, u)], 1); q -= q.min(0); Q.append((f, q))
    Q.sort(key=lambda a: -a[1][:, 1].max().round(5)); e_ = FREE.get(sheet, 0.) / dens; L = max(max(q[:, 0].max() for _, q in Q), 1.3 * np.sqrt(sum(np.prod(q.max(0)) for _, q in Q))); x = y = h = X = 0.; O = []
    for f, q in Q:
        w, k = q.max(0)
        if x and x + w > L + 1e-6: y += h; x = h = 0.
        O.append((f, q + [x, y])); X = max(X, x + w); x += w + e_; h = max(h, k + e_)
    Q, x, H = O, X, y + h - e_
    m.c.add(chart, x, H, sheet, mat, dens); P, S, F = [], [], []
    for f, q in Q: b = sum(map(len, P)); P.append(f); S.append(q / [x, H]); F += [[b, b + i, b + i + 1] for i in range(1, len(f) - 1)]
    m.add(np.concatenate(P), np.concatenate(S), F, chart, sheet, part, 30)


def cast(m, c, size, chart, R=None, ch=.2, bevel=0., back=True, **kw):
    """Machined block: rectangle with cut corners (ch - share of the shorter side) pulled along the third axis, bevelled at both ends. back=False - the end at -w is hidden and left out."""
    a, b, l = np.asarray(size, float) / 2; k = 2 * ch * min(a, b); R = np.eye(3) if R is None else np.asarray(R, float)
    def ring(w, d): x, y = a - d, b - d; return [np.asarray(c) + R @ np.array([p, q, w]) for p, q in ((-x + k, -y), (x - k, -y), (x, -y + k), (x, y - k), (x - k, y), (-x + k, y), (-x, y - k), (-x, -y + k))]
    r = [ring(-l + bevel, 0), ring(l - bevel, 0)] if bevel else [ring(-l, 0), ring(l, 0)]
    if bevel: r = ([ring(-l, bevel)] if back else []) + r + [ring(l, bevel)]
    solid(m, [[p[i], p[(i + 1) % 8], q[(i + 1) % 8], q[i]] for p, q in zip(r, r[1:]) for i in range(8)] + [r[-1]] + ([r[0]] if back else []), chart, **kw)


def poly(m, pts, chart, out, sheet="ext", mat="skin", dens=1., part=0, two=False, draw=None):
    """Convex polygon; out - where the normal points."""
    P = np.asarray(pts, float); n = np.cross(P[1] - P[0], P[2] - P[0]) if np.linalg.norm(np.cross(P[1] - P[0], P[2] - P[0])) > 1e-9 else np.cross(P[2] - P[0], P[3] - P[0])
    n = norm(n); u = norm(P[1] - P[0]); v = np.cross(n, u)
    q = np.stack([(P - P[0]) @ u, (P - P[0]) @ v], 1); q -= q.min(0); sz = np.maximum(q.max(0), 1e-3)
    m.c.add(chart, sz[0], sz[1], sheet, mat, dens)
    F = [[0, i, i + 1] for i in range(1, len(P) - 1)]
    fl = n @ np.asarray(out, float) < 0
    m.add(P, q / sz, F, chart, draw or sheet, part, 30, fl)
    if two: m.add(P, q / sz, F, chart, draw or sheet, part, 30, not fl)


def window(m, q, mg, chart, out, inner=True, glass=True, sheet="ext", dens=1., back=False):
    """Quadrilateral q (bottom-left, bottom-right, top-right, top-left) with a window; mg - margins in metres (bottom, right, top, left)."""
    q = [np.asarray(x, float) for x in q]
    w = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2; h = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2
    m.c.add(chart, w, h, sheet, "skin", dens)
    b = lambda s, t: (1 - t) * ((1 - s) * q[0] + s * q[1]) + t * ((1 - s) * q[3] + s * q[2])
    s0, s1, t0, t1 = mg[3] / w, 1 - mg[1] / w, mg[0] / h, 1 - mg[2] / h
    O = [(0, 0), (1, 0), (1, 1), (0, 1)]; I = [(s0, t0), (s1, t0), (s1, t1), (s0, t1)]
    P = [b(*x) for x in O + I]; ST = [(x[0], 1 - x[1]) for x in O + I]
    F = []
    for i in range(4): j = (i + 1) % 4; F += [[i, j, 4 + j], [i, 4 + j, 4 + i]]
    n = np.cross(P[1] - P[0], P[2] - P[0]); fl = n @ np.asarray(out, float) < 0
    m.add(P, ST, F, chart, "ext", 0, 30, fl)
    if inner or back:
        m.c.add("frame_in", .4, .4, "int", "frame", .6)
        n = norm(n) * (-1 if fl else 1)
        m.add(P, ST, F, "frame_in", "int", 0, 30, not fl)
    if glass:
        gp = [b(*x) for x in I]
        m.add(gp, [(x[0], x[1]) for x in O], [[0, 1, 2], [0, 2, 3]], "_glass", "glass", 0, 30, fl)
        if inner: m.add(gp, [(x[0], x[1]) for x in O], [[0, 1, 2], [0, 2, 3]], "_glass", "glass", 0, 30, not fl)


def rot(ax, deg):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]),
            "z": np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[ax]


# --- holes -------------------------------------------------------------
def flip(U, F, keep=()):
    """Turn inner edges until every pair of triangles has the best possible smallest angle (Delaunay). No vertex is added and the outline stays, so neighbours still fit. keep - edges that must stay."""
    U = np.asarray(U, float); F = [list(map(int, f)) for f in F]; cr = lambda a, b, c: (U[b][0] - U[a][0]) * (U[c][1] - U[a][1]) - (U[b][1] - U[a][1]) * (U[c][0] - U[a][0])
    def ang(a, b, c):
        o = []
        for p, q, s in ((a, b, c), (b, c, a), (c, a, b)): u, v = U[q] - U[p], U[s] - U[p]; o.append(np.arctan2(abs(u[0] * v[1] - u[1] * v[0]), u @ v))
        return min(o)
    E = {}
    for t, f in enumerate(F):
        for i in range(3): E.setdefault(frozenset((f[i], f[(i + 1) % 3])), set()).add(t)
    Q = list(E); n = 0
    while Q and n < 20000:
        e = Q.pop(); n += 1; ts = E.get(e)
        if ts is None or len(ts) != 2 or e in keep: continue
        s, t = ts; a = next((F[s][i] for i in range(3) if F[s][i] not in e), None); i = F[s].index(a) if a is not None else 0; b, c = F[s][(i + 1) % 3], F[s][(i + 2) % 3]; d = next((v for v in F[t] if v not in e), None)
        if a is None or d is None or a == d or frozenset((a, d)) in E: continue
        o = np.sign(cr(a, b, c)); w1, w2 = cr(a, b, d) * o, cr(a, d, c) * o
        if min(w1, w2) <= 1e-9 or min(ang(a, b, d), ang(a, d, c)) <= min(ang(a, b, c), ang(d, c, b)) + 1e-6: continue
        F[s], F[t] = [a, b, d], [a, d, c]; del E[e]; E[frozenset((a, d))] = {s, t}
        for q, old, new in ((frozenset((b, d)), t, s), (frozenset((c, a)), s, t)): E[q].discard(old); E[q].add(new)
        Q += [frozenset(q) for q in ((a, b), (b, d), (d, c), (c, a))]
    return np.array(F)


def inset(U, F, pts):
    """Add inner points (2D) to a triangulation, then turn the edges."""
    U, F = [tuple(u) for u in U], [list(f) for f in F]; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    for q in pts:
        for t, (a, b, c) in enumerate(F):
            w = np.array([cr(U[a], U[b], q), cr(U[b], U[c], q), cr(U[c], U[a], q)]) * np.sign(cr(U[a], U[b], U[c]))
            if (w > 1e-9).all(): n = len(U); U.append(tuple(q)); F[t] = [a, b, n]; F += [[b, c, n], [c, a, n]]; break
        F = flip(U, F).tolist()
    return np.array(U), np.array(F)


def earcut(O, holes=(), size=(1, 1)):
    """Triangles of a polygon with holes (2D). size - real lengths of the two axes. -> points (outer outline, then holes), index triples."""
    pts = [tuple(p) for p in O]; ar = lambda q: sum(q[i][0] * q[(i + 1) % len(q)][1] - q[(i + 1) % len(q)][0] * q[i][1] for i in range(len(q)))
    L = list(range(len(pts))); L = L if ar(O) > 0 else L[::-1]; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]); hs = []
    for h in holes:
        i = list(range(len(pts), len(pts) + len(h))); pts += [tuple(p) for p in h]; hs.append(i if ar(h) < 0 else i[::-1])
    for h in sorted(hs, key=lambda h: -max(pts[i][0] for i in h)):      # bridge to a hole: the shortest segment that crosses nothing
        E = [(L[i], L[(i + 1) % len(L)]) for i in range(len(L))] + [(g[i], g[(i + 1) % len(g)]) for g in hs for i in range(len(g))]
        def free(a, b): return not any(len({a, b, c, d}) == 4 and cr(pts[a], pts[b], pts[c]) * cr(pts[a], pts[b], pts[d]) < 0 and cr(pts[c], pts[d], pts[a]) * cr(pts[c], pts[d], pts[b]) < 0 for c, d in E)
        for d, j, k in sorted((np.hypot(pts[a][0] - pts[b][0], pts[a][1] - pts[b][1]), j, k) for j, a in enumerate(L) for k, b in enumerate(h)):
            if free(L[j], h[k]): L = L[:j + 1] + h[k:] + h[:k + 1] + L[j:]; break
    F = []
    while len(L) > 3:
        best = None
        for i in range(len(L)):
            a, b, c = L[i - 1], L[i], L[(i + 1) % len(L)]; A_, B_, C_ = pts[a], pts[b], pts[c]; w = cr(A_, B_, C_)
            if w <= 1e-10: continue
            if any(cr(A_, B_, pts[p]) >= -1e-12 and cr(B_, C_, pts[p]) >= -1e-12 and cr(C_, A_, pts[p]) >= -1e-12 for p in L if p not in (a, b, c) and pts[p] not in (A_, B_, C_)): continue
            l = max((A_[0] - B_[0]) ** 2 + (A_[1] - B_[1]) ** 2, (C_[0] - B_[0]) ** 2 + (C_[1] - B_[1]) ** 2, (A_[0] - C_[0]) ** 2 + (A_[1] - C_[1]) ** 2); q = w / l
            if best is None or q > best[0]: best = (q, i)
        if best is None: break
        i = best[1]; F.append([L[i - 1], L[i], L[(i + 1) % len(L)]]); L.pop(i)
    if len(L) == 3: F.append(L)
    pts = np.array(pts); return pts, flip(pts * size, F)


def rounded(Q, r, n=3):
    """Round the corners of a convex polygon with arcs."""
    Q = np.asarray(Q, float); o = []
    for i in range(len(Q)):
        a, b, c = Q[i - 1], Q[i], Q[(i + 1) % len(Q)]; u, v = a - b, c - b; k = min(r, .48 * np.linalg.norm(u), .48 * np.linalg.norm(v)); p, q = b + norm(u) * k, b + norm(v) * k
        for t in np.linspace(0, 1, n + 1): o.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    return np.array(o)


def relax(U, P, S, F, sf, tol=.009, rim=.03):
    """Split inner patch edges that cut a convex surface deeper than tol. The border stays untouched, otherwise a gap appears. No new point comes closer than rim to the border: the border is a straight chord under
    the convex surface, so every edge beside it looks too deep, and halving it would pile up flat triangles on the border for ever."""
    U, P, S, F = [tuple(u) for u in U], list(P), list(S), [tuple(f) for f in F]; edges = lambda: [frozenset((f[i], f[(i + 1) % 3])) for f in F for i in range(3)]; E = edges(); B = np.array([[U[k] for k in e] for e in set(E) if E.count(e) == 1], float); D = B[:, 1] - B[:, 0]
    away = lambda u: np.linalg.norm(u - B[:, 0] - np.clip(((u - B[:, 0]) * D).sum(1) / np.maximum((D * D).sum(1), 1e-12), 0, 1)[:, None] * D, axis=1).min()
    for _ in range(200):
        E = {}
        for t, f in enumerate(F):
            for i in range(3): E.setdefault(frozenset((f[i], f[(i + 1) % 3])), []).append(t)
        best = (tol, None)
        for e, ts in E.items():
            if len(ts) != 2: continue
            a, b = e; u = tuple((np.array(U[a]) + U[b]) / 2); q = sf(*u); d = np.linalg.norm(q[0] - (P[a] + P[b]) / 2)
            if d > best[0] and away(np.array(u)) > rim: best = (d, (a, b, ts, u, q))
        if best[1] is None: break
        a, b, ts, u, q = best[1]; n = len(P); U.append(u); P.append(np.array(q[0])); S.append(q[1:]); new = []
        for t in ts: f = F[t]; new += [tuple(n if v == b else v for v in f), tuple(n if v == a else v for v in f)]
        F = [tuple(f) for f in flip(U, [f for t, f in enumerate(F) if t not in ts] + new)]
    return np.array(P), np.array(S), np.array(F)


def pierced(m, G, holes, surf, st, side, chart, size, skip=None, s=None, t=None, cols=None, areas=(), **kw):
    """grid() with holes. holes: outlines (z, y); surf(z, y) -> (point, s, t). cols - allowed columns. Cells around a hole are replaced by an exact patch on the same vertices."""
    G = np.asarray(G, float); n, k = G.shape[:2]; cut = set(); R = []
    for h in holes:
        a = max(i for i in range(n) if G[i, 0, 2] >= h[:, 0].max() + .012); b = min(i for i in range(n) if G[i, 0, 2] <= h[:, 0].min() - .012); J = range(*cols) if cols else range(k)
        lo = [j for j in J if G[a:b + 1, j, 1].max() <= h[:, 1].min() - .012]; hi = [j for j in J if G[a:b + 1, j, 1].min() >= h[:, 1].max() + .012]
        c, d = (max(lo), min(hi)) if max(lo) < min(hi) else (max(hi), min(lo)); R.append((a, b, c, d, [h], (2, 1), surf, A(side, 0, 0))); cut |= {(i, j) for i in range(a, b) for j in range(c, d)}
    for q in areas: R.append(q); cut |= {(i, j) for i in range(q[0], q[1]) for j in range(q[2], q[3])}      # (rows, columns, outlines, projection, surface, facing)
    grid(m, G, chart, size, skip=lambda i, j: (i, j) in cut or bool(skip and skip(i, j)), s=s, t=t, **kw); g = m.g[-1]; tt = np.broadcast_to(np.asarray(t, float), (n, k))
    for a, b, c, d, hs, pr, sf, out in R:
        rim = [(i, c) for i in range(a, b)] + [(b, j) for j in range(c, d)] + [(i, d) for i in range(b, a, -1)] + [(a, j) for j in range(d, c, -1)]
        U, F = earcut([(G[i, j, pr[0]], G[i, j, pr[1]]) for i, j in rim], hs); H = [sf(*p) for h in hs for p in h]
        P = np.array([G[i, j] for i, j in rim] + [q[0] for q in H]); S = np.array([(s[i], tt[i, j]) for i, j in rim] + [q[1:] for q in H])
        if pr == (2, 0): P, S, F = relax(U, P, S, F, sf)      # the hood is strongly convex
        x = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) @ out; F = np.where((x < 0)[:, None], F[:, ::-1], F)
        g[2] = np.concatenate([g[2], F + len(g[0])]); g[0] = np.concatenate([g[0], P]); g[1] = np.concatenate([g[1], S])


def fan(m, ring, c, out, chart="_glass", draw="glass", part=0, two=False):
    """Flat or convex glass: outline and centre."""
    R = np.asarray(ring, float); n = len(R); P = np.concatenate([R, [c]]); a = np.arange(n) / n * 2 * np.pi; ST = np.concatenate([np.stack([.5 + .48 * np.cos(a), .5 + .48 * np.sin(a)], 1), [[.5, .5]]]); F = np.array([[i, (i + 1) % n, n] for i in range(n)])
    v = np.cross(R - P[-1], np.roll(R, -1, 0) - P[-1]).sum(0) @ np.asarray(out, float) < 0; m.add(P, ST, F, chart, draw, part, 80, v)
    if two: m.add(P, ST, F, chart, draw, part, 80, not v)


def panel(m, q, holes, chart, out, inner=False, glass=True, n=3, r=.06, gasket=True, back=True, edge=(), foot=None):
    """Cockpit wall q (bottom-front, bottom-rear, top-rear, top-front) with windows of any shape; holes in fractions (u back, v up), their corners get the radius r in n steps, n = 0 takes the outline as it is. edge - points of the neighbours on the outline, in fractions.
    foot - the line where the wall meets the skin, points from front to rear: the outer sheet ends there, the inner one goes on to the lower side of q."""
    q = [np.asarray(x, float) for x in q]; w = max(np.linalg.norm(q[1] - q[0]), np.linalg.norm(q[2] - q[3])); h = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2; m.c.add(chart, w, h, "ext", "skin", 1.1); m.c.add("frame_in", .4, .4, "int", "frame", .6)
    b = lambda u, v: (1 - v) * ((1 - u) * q[0] + u * q[1]) + v * ((1 - u) * q[3] + u * q[2]); H = [rounded(np.array(x) * [w, h], r, n) / [w, h] if n else np.array(x, float) for x in holes]; H = [x + (x.mean(0) - x) * (.008 / np.linalg.norm((x - x.mean(0)) * [w, h], axis=1))[:, None] for x in H] if gasket and not inner else H
    nn = np.cross(q[1] - q[0], q[3] - q[0]); fl = nn @ np.asarray(out, float) < 0; nn = norm(nn) * (-1 if fl else 1); rim = [(0, 0), (1, 0)]
    def sheet(low, fix, *a):          # the inner and the outer sheet lie in one plane: each is seen from its own side only. A few millimetres apart they left slits along the posts and the rims of the windows, and the sky shone through them
        U, F = earcut(sorted([*low, (1, 1), (0, 1), *edge], key=lambda e: np.arctan2(e[1] - .5, e[0] - .5)), H, (w, h)); m.add(np.array([fix.get(tuple(u), b(*u)) for u in U]), np.stack([U[:, 0], 1 - U[:, 1]], 1), F, *a)
    if foot is not None:
        at = {}
        for p in np.asarray(foot, float):
            u = np.array([.5, .1])
            for _ in range(20): k, v = u; J = np.stack([(1 - v) * (q[1] - q[0]) + v * (q[2] - q[3]), (1 - k) * (q[3] - q[0]) + k * (q[2] - q[1])], 1); u = u + np.linalg.lstsq(J, p - b(k, v), rcond=None)[0]
            at[tuple(float(x) for x in u)] = p
        sheet(list(at), at, chart, "ext", 0, 30, fl)
    else: sheet(rim, {}, chart, "ext", 0, 30, fl)
    if inner or back: sheet(rim, {}, "frame_in", "int", 0, 30, not fl)
    for x in H:
        R = np.array([b(*u) for u in x]); c = R.mean(0)
        if glass: fan(m, R, c, nn, two=inner)
        if gasket and not inner:      # rubber edging
            def bead(t):
                e = norm(R - c); L = [np.concatenate([X, X[:1]]) for X in [R + e * (.012 - .012 * np.cos(a)) + nn * (.009 * np.sin(a) - .001) for a in np.linspace(0, np.pi, 9)]]; grid(t, L, "gask", (.03, 1.6), crease=80); g = t.g[-1]
                if np.cross(g[0][g[2][:, 1]] - g[0][g[2][:, 0]], g[0][g[2][:, 2]] - g[0][g[2][:, 0]]).sum(0) @ nn < 0: g[2] = g[2][:, ::-1]
            m.bake((chart,), "black", bead)
