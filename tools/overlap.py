"""Does a part sit on something it must not cover: a louvred lid, grille, hatch, vent, window, door or another part? python3 mil_the_mi4/tools/overlap.py
Takes the points of every part that lie within NEAR of the skin (its footprint) and measures how far they go into the outline of each feature, frame and rivets included. Struts that pass in front at a distance are not counted: check.py watches the hatches for that."""
import sys
import numpy as np
import cas, model as M, paint
from bake import OFF
from meshlib import Charts

NEAR, STEP = .030, .006
OWN = dict(lid=(), grille=("ngrill", "slat"), light=("lring", "land", "_glass"), vent=("vent",), porthole=("pring", "pjamb", "_glass", "dring"), hatch=(), door=("door", "dhin", "dhandle", "dhole", "dedge", "dring", "_glass", "jround", "jamb", "sill", "tread", "cab", "cfl"), hood=("hoodw", "net"))          # parts that belong to the feature
SKIN = ("body", "boom", "fair", "hside", "roof", "skirt", "win", "frame_in", "roofin", "cabin", "cfloor", "bulk", "krear", "kside", "jamb", "pjamb", "jround")


def inside(q, poly):
    """Signed depth of the points in a convex or concave outline: positive inside, metres."""
    a, b = np.asarray(poly, float), np.roll(np.asarray(poly, float), -1, 0); d = b - a; w = q[:, None] - a; t = np.clip((w * d).sum(2) / (d * d).sum(1), 0, 1); r = np.linalg.norm(w - t[..., None] * d, axis=2).min(1)
    c = ((a[:, 1] > q[:, 1:2]) != (b[:, 1] > q[:, 1:2])) & (q[:, :1] < (b[:, 0] - a[:, 0]) * (q[:, 1:2] - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-9, b[:, 1] - a[:, 1]) + a[:, 0]); return np.where(c.sum(1) % 2 == 1, r, -r)


def features(cas_):
    """[(kind, name, plane, side, outline, margin of frame and rivets)]; plane: s - side (z, y), n - nose (x, y), t - top (x, z)."""
    r = lambda z0, z1, y0, y1: [(z0, y0), (z1, y0), (z1, y1), (z0, y1)]; o = []
    for s in (-1, 1):
        z0, z1, y0, y1 = M.LID; o.append(("lid", "side lid", "s", s, r(z0, z1, y0, y1), .052)); o.append(("vent", "vent", "s", s, M.vent(s), .026)); o += [("porthole", f"porthole {z}", "s", s, M.circle(z, y, 24), .040) for z, y in (M.PORT if s < 0 else M.PORT_R)]
        X, B, T = M.NOSEG; o.append(("grille", "nose grille", "n", s, [(s * x, y) for x, y in zip(X, B)] + [(s * x, y) for x, y in zip(X[::-1], T[::-1])], .028)); o += [("hood", f"hood window {i}", "t", s, h if np.sign(np.mean(h, 0)[0]) == s else np.asarray(h) * [-1, 1], .015) for i, h in enumerate(M.hoodholes(s))]
    o += [("hatch", f"hatch {a0} {b0}", "s", s, r(a0, a1, b0, b1), .010) for s, a0, a1, b0, b1 in paint.HATCH]; o += [("light", f"light {i}", "n", 0, [(x + q * np.cos(a), y + q * np.sin(a)) for a in np.linspace(0, 6.28, 25)[:-1]], .015) for i, (x, y, q) in enumerate(M.LIGHT)]
    return o + ([("door", "shut door", "s", -1, M.doorline(-.012), .0)] if cas_ else [])


def points(m):
    """Part (chart name, side) -> points on its surface."""
    o = {}
    for g in m.g:
        T = (g[0] + np.asarray(OFF.get(g[5] % 10 if isinstance(g[5], int) and g[5] < 100 else 0, (0, 0, 0))))[g[2]]; L = np.linalg.norm(np.roll(T, -1, 1) - T, axis=2).max(1)
        for t, l in zip(T, L): n = min(max(1, int(np.ceil(l / STEP))), 200); i, j = np.meshgrid(np.arange(n + 1), np.arange(n + 1)); k = i + j <= n; a, b = i[k] / n, j[k] / n; p = t[0] + a[:, None] * (t[1] - t[0]) + b[:, None] * (t[2] - t[0]); o.setdefault((g[3].split("@")[0], int(np.sign(t[:, 0].mean().round(3)))), []).append(p)
    return {k: np.concatenate(v) for k, v in o.items()}


HX = [np.linspace(-1.7, 2., 220), np.linspace(-4.2, 3.7, 400)]


def table():
    return np.array([[M.hull_x(y, z) for z in HX[1]] for y in HX[0]])


def height(P, plane, tb):
    """Distance from the skin along x, z or y, cut down by the slope."""
    x, y, z = P.T
    if plane == "s":
        i, j = np.interp(y, HX[0], np.arange(220.)), np.interp(z, HX[1], np.arange(400.)); a, b = np.minimum(i.astype(int), 218), np.minimum(j.astype(int), 398); u, v = i - a, j - b
        f = lambda a, b: tb[a, b]; h = (1 - u) * (1 - v) * f(a, b) + u * (1 - v) * f(a + 1, b) + (1 - u) * v * f(a, b + 1) + u * v * f(a + 1, b + 1); k = (f(a + 1, b) - f(a, b)) / (HX[0][1] - HX[0][0]); return (np.abs(x) - h) / np.hypot(1, k)
    if plane == "n": return np.array([q[2] - M.nose_z(q[0], q[1]) for q in P])
    return np.array([q[1] - M.on_top(1 if q[0] >= 0 else -1)(q[0], q[2])[0][1] for q in P])


def run():
    bad = []; tb = table()
    hull = points(M.outside(Charts(), 0))
    for name, Q, c in [("hull", hull, False), ("CAS", points(cas.racks(Charts(), cas.MX, 0)), True), ("CAS door", hull, True), ("April Fools", points(cas.racks(Charts(), cas.AF, 0)), True)]:
        for kind, fn, pl, s, poly, mar in features(c):
            if name == "CAS door" and kind != "door": continue
            for (part, sd), P in Q.items():
                if part.startswith(SKIN) or part.startswith(OWN[kind]) or (s and sd == -s): continue
                P = P[P[:, 0] * s > -.02] if s else P; u = P[:, [2, 1]] if pl == "s" else P[:, [0, 1]] if pl == "n" else P[:, [0, 2]]; lo, hi = np.min(poly, 0) - mar, np.max(poly, 0) + mar; k = ((u > lo) & (u < hi)).all(1)
                if pl == "n": k &= P[:, 2] > 3.0
                if pl == "t": k &= P[:, 1] > .8
                if not k.any(): continue
                P, u = P[k], u[k]; h = height(P, pl, tb); k = (h > -.004) & (h < NEAR)
                if not k.any(): continue
                d = inside(u[k], poly) + mar
                if d.max() > .002: i = d.argmax(); bad.append((name, part, "on " + fn, {-1: "left", 1: "right", 0: "middle"}[sd], "%.1f cm" % (100 * d[i]), P[k][i].round(2).tolist()))
    return sorted(set(map(lambda q: (*q[:5], tuple(q[5])), bad)), key=lambda q: -float(q[4].split()[0]))


if __name__ == "__main__":
    B = run()
    for q in B: print(*q)
    print("RESULT OVERLAP:", "clean" if not B else f"{len(B)} parts sit on something"); sys.exit(bool(B))
