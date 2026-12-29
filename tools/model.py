"""Militia Mi-4: geometry. Metres, +Z forward, +X right, +Y up, origin under the main rotor hub.
Outline taken from the Mi-4 side silhouette (length with tail rotor 16.8 m, disc 21 m)."""
import math, multiprocessing
import numpy as np
from meshlib import A, Mesh, Charts, norm, SKIN
from prims import *
import pit

GROUND = -1.90
# z, top, bottom, half-width, height of the widest point, top/bottom exponent
T = np.array([
    [3.90, .02, .02, .001, .02, 2, 2], [3.84, .26, -.22, .24, .02, 2, 2], [3.69, .51, -.43, .47, .03, 2, 2], [3.41, .77, -.58, .67, .06, 2, 2],
    [3.13, .94, -.68, .79, .10, 2, 2.05], [2.85, 1.07, -.77, .87, .14, 2, 2.15], [2.50, 1.22, -.84, .93, .19, 2, 2.3], [2.16, 1.34, -.88, .97, .23, 2.05, 2.7],
    [1.64, 1.42, -.88, 1.0, .27, 2.1, 3.0], [.42, 1.50, -.88, 1.0, .30, 2.1, 3.0], [-1.21, 1.58, -.88, 1.0, .30, 2.1, 3.0], [-2.16, 1.62, -.88, 1.0, .30, 2.1, 3.0],
    [-2.66, 1.62, -.87, .99, .32, 2.1, 3.0], [-3.00, 1.62, -.79, .95, .38, 2.1, 2.8], [-3.29, 1.62, -.645, .88, .46, 2.05, 2.4], [-3.57, 1.62, -.45, .78, .57, 2, 2.3],
    [-3.85, 1.62, -.16, .64, .74, 2, 2.2], [-4.08, 1.62, .22, .50, .93, 2, 2.1], [-4.27, 1.62, .84, .385, 1.24, 2, 2]])
Z = T[:, 0]
DOOR = (-1.21, -2.16)                      # left door opening along z
CUT = 36                                   # angle above which the skin is cut for the canopy
HOOD = (2.16, .42)                         # cut-out for the cockpit canopy
PORT = [(.64, .33), (-.24, .33)]           # left side portholes (z, y); the third was in the removed door
PORT_R = [(.64, .33), (-.24, .33), (-1.69, .33)]
MAIN = A(1.88, -1.54, -1.31); NOSE = A(.765, -1.66, 2.70)
HUB = A(0, 2.74, 0); TAIL = A(.44, 2.93, -12.92)
TYRE = [(-.07, 0), (-.09, .16), (-.075, .20), (-.11, .28), (-.07, .355), (.07, .355), (.11, .28), (.075, .20), (.09, .16), (.07, 0)]          # main wheel profile: along the axis, radius
FLOOR, CEIL = -.64, .90

MID, FAR = .5, 2.2          # levels between the round numbers: MID - LOD0 without its smallest parts, FAR - level 2 with a rounder hull. Tests like `lv < 2` and `lv < 3` work for them as they are
ALPHA = {0: [-90, -72, -63, -54, -46, -37, -28, -19, -9, 0, 9, 18.8, 27, 36, 45, 54, 63, 76, 90], 1: [-90, -76, -63, -46, -28, -14, 0, 18.8, 27, 36, 45, 54, 66, 78, 90], 2: [-90, -63, -46, -28, 0, 27, 54, 72, 90],
         3: [-90, -63, -46, -28, 0, 27, 54, 90], 4: [-90, -63, -46, -28, 0, 27, 54, 90]}          # every LOD has -63, -46, -28, 0, 27 and 54: the UV is cut there (unwrap.py)
STAT = {0: sorted(set(list(Z) + [3.78, 3.61, 3.51, 3.27, 2.99, 2.67, 2.33, 1.9, 1.05, .88, -.02, -.47, -1.47, -1.91, -2.42, -2.83, -2.92, -3.15, -3.43, -3.71, -3.97, -4.18]), reverse=True), 1: [3.9, 3.84, 3.78, 3.69, 3.56, 3.41, 3.27, 3.13, 2.85, 2.50, 2.16, 1.64, .88, .42, -.02, -.47, -1.21, -1.47, -1.91, -2.16, -2.66, -3.0, -3.29, -3.57, -3.85, -4.08, -4.27],
        2: [3.9, 3.69, 3.27, 2.85, 1.64, .42, -2.66, -3.29, -3.85, -4.27], 3: [3.9, 3.69, 3.27, 2.85, 1.64, .42, -2.66, -3.85, -4.27], 4: [3.9, 3.69, 3.27, 2.85, 1.64, .42, -2.66, -3.85, -4.27]}          # 3.69, 3.27, 2.85, 1.64, -2.66 and -3.85 are UV cuts too


ALPHA[FAR] = [-90, -76, -63, -46, -28, -14, 0, 14, 27, 40, 54, 66, 78, 90]; STAT[FAR] = [3.9, 3.84, 3.69, 3.41, 3.27, 2.85, 2.16, 1.64, .42, -1.21, -2.66, -3.0, -3.29, -3.57, -3.85, -4.08, -4.27]


def _pchip():
    """Smooth curve through key sections without overshoot (Fritsch-Carlson slopes)."""
    h = np.diff(-Z)[:, None]; d = np.diff(T[:, 1:], axis=0) / h; m = np.zeros((len(Z), 6)); w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = d[1:] * d[:-1] > 0
    m[1:-1] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, d[:-1], 1) + w2 / np.where(ok, d[1:], 1)), 0); m[0], m[-1] = d[0], d[-1]; return m


_M = _pchip()


def sec(z):
    x = float(np.clip(-z, -Z[0], -Z[-1])); i = int(np.clip(np.searchsorted(-Z, x, "right") - 1, 0, len(Z) - 2)); h = Z[i] - Z[i + 1]; t = (x + Z[i]) / h
    return list((1 + 2 * t) * (1 - t) ** 2 * T[i, 1:] + t * (1 - t) ** 2 * h * _M[i] + t * t * (3 - 2 * t) * T[i + 1, 1:] + t * t * (t - 1) * h * _M[i + 1])


def ring(z, al, side):
    """Section points; side -1 left, +1 right."""
    top, bot, w, mid, nu, nl = sec(z); a = np.radians(np.asarray(al, float)); up = a >= 0
    n = np.where(up, nu, nl); c, s = np.abs(np.cos(a)) ** (2 / n), np.abs(np.sin(a)) ** (2 / n)
    return np.stack([side * w * c, np.where(up, mid + (top - mid) * s, mid - (mid - bot) * s), np.full(len(a), z)], 1)


def fullring(z, al):
    L = ring(z, al, -1); return np.concatenate([L, ring(z, al, 1)[::-1][1:]])


def hull_y(x, z):
    """Bottom of the skin at distance x from the axis."""
    r = ring(z, np.linspace(-90, 0, 91), 1); return float(np.interp(abs(x), r[:, 0], r[:, 1]))


def hull_n(p):
    """Normal of the upper half of the skin at its point p."""
    al = np.linspace(0, 89.5, 180); s = 1 if p[0] >= 0 else -1; i = int(np.clip(np.argmin(np.linalg.norm(ring(p[2], al, s) - p, axis=1)), 1, 178)); r = ring(p[2], al, s)
    n = np.cross(r[i + 1] - r[i - 1], ring(p[2] + .03, al, s)[i] - ring(p[2] - .03, al, s)[i]); n = n / np.linalg.norm(n); return n * (1 if n[1] > 0 else -1)


def hull_normals(P, ST):
    """Normals of the smooth skin at vertices of the chart "body": patches around openings and coarse LODs then reflect like the whole hull. nan at both ends, where the skin closes."""
    o = np.full((len(P), 3), np.nan); t = np.asarray(ST, float)[:, 1]; al = np.interp(np.minimum(t, 1 - t) * 2 * _sv[-1], _sv, _al); sd = np.where(t < .5, -1, 1); C = {}
    def at(z, a, s):          # past -90 and 90 the section goes on along the other side
        if a > 90: a, s = 180 - a, -s
        if a < -90: a, s = -180 - a, -s
        k = (round(z, 5), round(a, 3), s)
        if k not in C: C[k] = ring(z, [a], s)[0]
        return C[k]
    for i, (p, a, s) in enumerate(zip(P, al, sd)):
        if not -4.2 < p[2] < 3.82: continue
        n = np.cross(at(p[2], a + 1.5, s) - at(p[2], a - 1.5, s), at(p[2] + .02, a, s) - at(p[2] - .02, a, s)) * s; o[i] = n / np.linalg.norm(n)
    return o


def hull_x(y, z):
    r = ring(z, np.linspace(-90, 90, 181), 1); return float(np.interp(y, r[:, 1], r[:, 0]))


_za = np.linspace(3.9, -4.27, 400)
_su = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_za), [abs(max(sec(a)[2] - sec(b)[2], sec(a)[0] - sec(b)[0], key=abs)) for a, b in zip(_za, _za[1:])]))])
_al = np.linspace(-90, 90, 181); _r = ring(-1., _al, -1)
_sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_r, axis=0), axis=1))])
BODY = (_su[-1], 2 * _sv[-1])
_bl = np.array([np.linalg.norm(np.diff(ring(z, _al, -1), axis=0), axis=1).sum() for z in _za[::8]]); BEND = (_su[::8] / _su[-1], np.maximum(_bl / _bl.max(), .02)); BODY = (_su[-1], 2 * _bl.max())      # UV width along z: nose and stern taper
ub = lambda z: np.interp(-np.asarray(z), -_za, _su) / _su[-1]
vb = lambda al: np.concatenate([np.interp(al, _al, _sv) / _sv[-1] / 2, 1 - (np.interp(al, _al, _sv) / _sv[-1] / 2)[::-1][1:]])


HOLE = .185                                # porthole opening radius
VENT = {-1: [(2.245, -.37), (1.965, -.37), (1.965, .04), (2.245, .04)], 1: [(2.235, -.55), (2.02, -.55), (2.02, .09), (2.235, .09)]}      # vent openings behind the cowling: short on the left, tall on the right


# hood windows (distance from the axis, z). Three rows from photos of the left side, the right side is mirrored
HOODWIN = {-1: [[(.07, 2.35), (.40, 2.215), (.40, 2.46), (.07, 2.55)], [(.465, 2.205), (.72, 2.205), (.665, 2.33), (.475, 2.475)],
                [(.07, 2.62), (.215, 2.60), (.205, 2.80), (.07, 2.82)], [(.275, 2.59), (.455, 2.545), (.415, 2.755), (.265, 2.795)], [(.52, 2.53), (.685, 2.42), (.615, 2.63), (.48, 2.70)],
                [(.07, 3.00), (.235, 2.975), (.10, 3.215), (.07, 3.22)], [(.30, 2.955), (.465, 2.915), (.34, 3.165), (.17, 3.205)], [(.525, 2.885), (.66, 2.80), (.585, 3.02), (.415, 3.105)]]}
HOODWIN[1] = HOODWIN[-1]      # symmetric: the project owner's decision, photos show only the left side
HOODZ = (2.16, 3.27)
LIGHT = [(0, -.22, .115), (.40, -.36, .052), (-.40, -.36, .052)]      # landing light on the axis and two small windows: x, y, radius


def seam_z(y):
    """Slanted cowling seam: between the window rows at the top, at the air intake at the bottom."""
    t = np.clip((np.asarray(y) - .2) / .9, 0, 1); return 2.32 + .60 * t * t * (3 - 2 * t)


def hoodholes(s):
    o = []
    for q in HOODWIN[s]:
        q = rounded([(z, s * x) for x, z in q], .032, 2); r = []
        for a, b in zip(q, np.roll(q, -1, 0)): k = max(1, int(np.linalg.norm(b - a) / .12)); r += [a + (b - a) * i / k for i in range(k)]
        o.append(np.array(r))
    return o


def on_top(s):
    def f(z, x):
        R = ring(z, _al[90:], 1)[::-1]; i = float(np.interp(abs(x), R[:, 0], np.arange(91))); t = float(np.interp(90 - i, _al, _sv) / _sv[-1] / 2); return A(x, float(np.interp(abs(x), R[:, 0], R[:, 1])), z), float(ub(z)), t if s < 0 else 1 - t
    return f


def circle(z, y, n, r=HOLE):
    a = np.arange(n) / n * 2 * np.pi; return np.stack([z + r * np.cos(a), y + r * np.sin(a)], 1)


def vent(s):
    q = rounded(VENT[s], .035, 2); o = []
    for a, b in zip(q, np.roll(q, -1, 0)): k = max(1, int(np.linalg.norm(b - a) / .13)); o += [a + (b - a) * i / k for i in range(k)]      # the side is curved: split long edges
    return np.array(o)


def openings(lv, s):
    """Openings in the skin of side s: portholes, on LOD0 also the vent."""
    return [circle(z, y, 14 if lv == 0 else 8) for z, y in (PORT if s < 0 else PORT_R)] + ([vent(s)] if lv == 0 else [])


def on_hull(s):
    def f(z, y):
        R = ring(z, _al, -1); i = float(np.interp(y, R[:, 1], np.arange(181))); al = -90 + i; t = float(np.interp(al, _al, _sv) / _sv[-1] / 2); return A(s * hull_x(y, z), y, z), float(ub(z)), t if s < 0 else 1 - t
    return f


DOORY = (float(ring(DOOR[0], [-46.], -1)[0, 1]), float(ring(DOOR[0], [18.8], -1)[0, 1])); DOORT = float(ring(DOOR[1], [18.8], -1)[0, 1])          # the skin narrows to the tail, so the cut is higher at its rear edge than at the front one
DOORR = .13          # doorway: bottom and top of the cut in the skin, radius of the corners (photos of Vantaa: all four are rounded)


def doorline(d=0., n=6):
    """Outline of the doorway as (z, y), moved inward by d."""
    a, b = DOOR[0] - d, DOOR[1] + d; lo, hi = DOORY[0] + d, DOORY[1] - d; r = DOORR - d * .5; o = []
    for cz, cy, a0 in ((a - r, hi - r, 0), (b + r, hi - r, 90), (b + r, lo + r, 180), (a - r, lo + r, 270)): o += [(cz + r * np.cos(q), cy + r * np.sin(q)) for q in np.radians(a0 + np.linspace(0, 90, n))]
    o = np.array(o); o[:, 1] += (doortop(o[:, 0]) - DOORY[1]) * (o[:, 1] - DOORY[0]) / (DOORY[1] - DOORY[0]); return o


def doortop(z):
    """Upper edge of the doorway at z."""
    return DOORY[1] + (DOORT - DOORY[1]) * (DOOR[0] - z) / (DOOR[0] - DOOR[1])


def doorcorners(m, lv, wall, cabin):
    """Rounds the corners of the rectangular cut: skin outside, cabin wall inside, curved reveal between them. cabin(z, y) -> point and UV of the wall."""
    n = 6 if lv == 0 else 3; skin = on_hull(-1); lo, hi = DOORY; wy = lambda y: FLOOR + (y - lo) / (hi - lo) * (.71 - FLOOR); inner = lambda z, y: cabin(z, wy(lo + (y - lo) * (hi - lo) / (doortop(z) - lo)))
    for i, (cz, cy) in enumerate(((DOOR[0], hi), (DOOR[1], DOORT), (DOOR[1], lo), (DOOR[0], lo))):
        arc = doorline(0, n)[i * n:(i + 1) * n]
        for sf, nm_, sh, mt, sg in ((skin, "body", "ext", "skin", -1), (inner, "cabin", "int", "cabin", 1)):
            V = [sf(cz, cy)] + [sf(*q) for q in arc]; P = np.array([q[0] for q in V], float); S = np.array([q[1:] for q in V], float); F = np.array([[0, j, j + 1] for j in range(1, len(V) - 1)]); w = np.cross(P[F[:, 1]] - P[0], P[F[:, 2]] - P[0])[:, 0].sum() * sg; m.add(P, S, F, nm_, sh, 0, 40, w < 0)
        sz, sy = np.sign(cz - sum(DOOR) / 2), np.sign(cy - (lo + hi) / 2); e_ = lambda q: (q[0] + sz * .007, q[1] - sy * .015) if abs(q[0] - cz) < 1e-6 else (q[0] - sz * .015, q[1] + sy * .007); arc = [e_(arc[0]), *arc, e_(arc[-1])]          # the strip runs on behind the straight reveals, so no crack is left
        o_, i_ = np.array([skin(*q)[0] for q in arc]), np.array([inner(*q)[0] for q in arc]); o_[[0, -1], 0] += .02 if lv == 0 else .045; o_[:, 0] += .006 * (lv > 0); grid(m, [o_, i_], "jround", (.12, .22), "int", "metalint", .8, crease=60); g = m.g[-1]; T_ = g[0][g[2]]; w = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]).sum(0)
        if w @ A(0, (lo + hi) / 2 - cy, sum(DOOR) / 2 - cz) < 0: g[2] = g[2][:, ::-1]


def porthole(m, surf, z, y, n, s, ring="pring"):
    """Rim and domed glass of a round window. surf(z, y) - point of the skin. Every row follows the skin, so on a curved side no gap opens between the rim, the skin and the glass."""
    a = np.arange(n + 1) / n * 2 * np.pi; at = lambda r, d: np.array([np.asarray(surf(z + r * np.cos(q), y + r * np.sin(q)), float) + A(s * d, 0, 0) for q in a])
    def out(): g = m.g[-1]; g[2] = g[2] if np.cross(g[0][g[2][:, 1]] - g[0][g[2][:, 0]], g[0][g[2][:, 2]] - g[0][g[2][:, 0]])[:, 0].sum() * s > 0 else g[2][:, ::-1]
    grid(m, [at(r, d) for d, r in ((-.02, .215), (.020, .205), (.006, .176))], ring, (.075, 1.08), mat="metal", dens=.8, crease=50); out()
    c = lambda k: np.stack([.5 + .48 * k * np.cos(a), .5 + .48 * k * np.sin(a)], 1); R = [at(HOLE, .012), at(HOLE * .66, .052)]; P = np.concatenate(R); k = n + 1; F = np.concatenate([[[j, k + j, k + j + 1], [j, k + j + 1, j + 1]] for j in range(n)]); m.add(P, np.concatenate([c(1), c(.66)]), F, "_glass", "glass", 0, 80); out(); fan(m, R[1][:-1], np.asarray(surf(z, y), float) + A(s * .072, 0, 0), (s, 0, 0))


def ports(m, lv, wall, out=True):
    """Transparent portholes: glass, rim, reveal to the cabin wall. out=False - inside view."""
    n = 14 if lv == 0 else 8
    for s in (-1, 1):
        for z, y in PORT if s < 0 else PORT_R:
            h = circle(z, y, n); O = np.array([on_hull(s)(*p)[0] for p in h]); I = np.array([[s * wall(p[1]), p[1], p[0]] for p in h]); c = lambda P: np.concatenate([P, P[:1]])
            grid(m, [c(O), c(I)], "pjamb", (.08, 1.2), "int", "metalint", .8, flip=s < 0, crease=60); o = A(s, 0, 0)
            if out and lv == 0:
                porthole(m, lambda *p: on_hull(s)(*p)[0], z, y, n, s)
            else: fan(m, O, O.mean(0) + o * (.01 if out else 0), o if out else -o)


def barrel(m, lv, door=False, hood=False, zmin=None, zmax=None, cut=False):
    m.c.add("body", *BODY, "ext", "skin", 1.); m.c.d["body"]["bend"] = BEND
    al = np.array(ALPHA[lv], float); st = [z for z in STAT[lv] if (zmin is None or z >= zmin - 1e-6) and (zmax is None or z <= zmax + 1e-6)]; k = len(al)

    def skip(i, j):
        zc = (st[i] + st[i + 1]) / 2
        left = j < k - 1; a = (al[j] + al[j + 1]) / 2 if left else (al[2 * k - 2 - j] + al[2 * k - 3 - j]) / 2
        if door and left and DOOR[1] < zc < DOOR[0] and -46 < a < 18.8: return True
        if lv >= 2: return .42 < zc < 1.64 and a > 54          # distant skin under the canopy is never seen
        return hood and HOOD[1] < zc < HOOD[0] and a > CUT
    kw = dict(mat="skin", skip=skip, s=ub(st), t=vb(al), crease=40 if lv < 3 else 70, flip=True); G = np.array([fullring(z, al) for z in st])
    if lv < 3 and st[-1] < -4.2: disc(m, G[-1][:-1], G[-1].mean(0), "tailcap", (.7, .7), mat="skin", dens=.7, flip=False)      # end cap at the tail boom
    if not cut: grid(m, G, "body", BODY, **kw); m.g[-1][7] = hull_normals(m.g[-1][0], m.g[-1][1]); return
    n = len(m.g); H = {s: openings(lv, s)[:None if cut is True else len(PORT if s < 0 else PORT_R)] for s in (-1, 1)}; half = Mesh(m.c)
    for s in (-1, 1):      # each side separately, then one group: shared normals on the axis
        c = (0, k) if s < 0 else (k - 1, 2 * k - 1); o = kw["skip"]; e = int(np.argmin(abs(al - CUT))); ar = [(int(np.argmin(abs(np.array(st) - HOODZ[1]))), int(np.argmin(abs(np.array(st) - HOODZ[0]))), *((e, k - 1) if s < 0 else (k - 1, 2 * k - 2 - e)), hoodholes(s), (2, 0), on_top(s), A(0, 1, 0))] if cut is True and lv == 0 else []
        pierced(half, G, H[s], on_hull(s), st, s, "body", BODY, cols=c, areas=ar, **{**kw, "skip": lambda i, j, s=s: (j < k - 1) != (s < 0) or skip(i, j)})
    a, b = half.g; m.g.append([np.concatenate([a[0], b[0]]), np.concatenate([a[1], b[1]]), np.concatenate([a[2], b[2] + len(a[0])]), *a[3:]])
    m.g[-1][7] = hull_normals(m.g[-1][0], m.g[-1][1])


def blunt(m, n0, z1, al):
    """Nose tip: a flat nonagon instead of a point where all the edges meet."""
    A9 = np.arange(-90, 271, 40.); q = np.where(A9 <= 90, A9, 180 - A9); zt = 3.875; P9 = np.array([ring(zt, [a], -1 if b <= 90 else 1)[0] for a, b in zip(q, A9)]); t9 = np.interp(q, _al, _sv) / _sv[-1] / 2; t9 = np.where(A9 <= 90, t9, 1 - t9)
    R = fullring(z1, al); tr = vb(al); k = len(R); P = np.concatenate([R, P9]); ST = np.stack([np.concatenate([np.full(k, ub(z1)), np.full(10, ub(zt))]), np.concatenate([tr, t9])], 1); F = []; i = j = 0
    while i < k - 1 or j < 9:          # strip between the ring and the nonagon
        if j == 9 or i < k - 1 and tr[i + 1] - t9[j] < t9[j + 1] - tr[i] + 1e-9: F.append([i, i + 1, k + j]); i += 1
        else: F.append([i, k + j + 1, k + j]); j += 1
    F = np.array(F + [[k, k + a, k + a + 1] for a in range(1, 8)]); c = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); F[c[:, 2] < 0] = F[c[:, 2] < 0][:, ::-1]
    for g in m.g[n0:]:
        if g[3] != "body": continue
        g[2] = g[2][g[0][g[2]][..., 2].min(1) < z1 - 1e-3]
    g = next(g for g in m.g[n0:] if g[3] == "body"); n = len(g[0]); g[0] = np.concatenate([g[0], P]); g[1] = np.concatenate([g[1], ST]); g[2] = np.concatenate([g[2], F + n])
    if g[7] is not None: g[7] = np.concatenate([g[7], np.full((len(P), 3), np.nan)])


def drum(m, lv, **kw):
    n0 = len(m.g); barrel(m, lv, **kw)
    if kw.get("zmax") is None: blunt(m, n0, STAT[lv][1], np.array(ALPHA[lv], float))



BOOM = [(-4.258, 1.235, .390, .398), (-6.4, 1.28, .32, .30), (-8.6, 1.32, .245, .215), (-10.8, 1.36, .17, .14), (-11.5, 1.37, .11, .10), (-11.9, 1.36, .001, .001)]


def boom(m, lv):
    n = {0: 16, 1: 12, FAR: 10, 2: 8, 3: 8, 4: 4}[lv]; b = {FAR: [BOOM[0], BOOM[2], BOOM[3], BOOM[4], BOOM[5]], 0: BOOM[:4] + [(-11.2, 1.365, .145, .122), (-11.5, 1.37, .11, .10), (-11.75, 1.365, .07, .065), BOOM[5]], 1: BOOM, 2: [BOOM[0], BOOM[3], BOOM[5]], 3: [BOOM[0], BOOM[3], BOOM[5]], 4: [BOOM[0], BOOM[3], BOOM[4]]}[lv]
    a = np.linspace(0, 2 * np.pi, n + 1) - np.pi / 2
    G = [np.stack([-rx * np.cos(a), y + ry * np.sin(a), np.full(n + 1, z)], 1) for z, y, rx, ry in b]
    grid(m, G, "boom", (7.63, 2.42), dens=.95, s=[(-4.18 - q[0]) / 7.72 for q in b], crease=60 if lv < 3 else 80, flip=True)


def foil(c, le, te, th, n=8, ax="x"):
    """Streamlined section: c - (y), edges along z, thickness along x."""
    t = np.linspace(0, 2 * np.pi, n + 1); z = (le + te) / 2 + (le - te) / 2 * np.cos(t); x = th / 2 * np.sin(t) * (.75 + .25 * np.cos(t)) / .8
    return np.stack([x, np.full(n + 1, c), z], 1)


def fin(m, lv):
    n = {0: 16, 1: 8, FAR: 8, 2: 6, 3: 4, 4: 4}[lv]
    st = [(1.36, -10.35, -11.75, .20), (1.62, -10.95, -11.83, .20), (1.95, -11.42, -12.12, .19), (2.95, -12.70, -13.06, .15), (3.03, -12.80, -13.02, .10)]
    if lv >= 2: st = [st[0], st[2], st[4]]
    if lv >= 3: st = [st[0], st[2]]
    G = np.array([foil(*s, n) for s in st]); grid(m, G, "fin", (2.4, 2.0), s=[(s[0] - 1.36) / 1.67 for s in st], flip=True, crease=50)
    if lv < 3:
        top = G[-1][:-1]; disc(m, top, top.mean(0), "fincap", (.2, .3), flip=False)
    if lv < 2:
        lathe(m, [(-.12, .0), (-.10, .09), (.05, .13), (.20, .075), (.40, .055), (.40, 0)], 12 if lv == 0 else 6, "tgear", (1, 0, 0), (0, TAIL[1], TAIL[2]), mat="metal")
    elif lv < 3: lathe(m, [(-.12, 0), (-.05, .11), (.42, .06), (.42, 0)], 5, "tgear", (1, 0, 0), (0, TAIL[1], TAIL[2]), mat="metal")          # carries the tail rotor
    for s in (-1, 1):
        if lv < 3:
            k = 6 if lv < 2 else 4; t = np.linspace(0, 2 * np.pi, k + 1); R = []
            for x, zl, zt, th, y in ((.12, -9.38, -10.02, .07, 1.36), (.99, -9.66, -10.00, .035, 1.39)):
                R.append(np.stack([np.full(k + 1, s * x), y + th / 2 * np.sin(t), (zl + zt) / 2 + (zl - zt) / 2 * np.cos(t)], 1))
            grid(m, R, "stabL", (.9, 1.25), flip=s < 0, crease=50)
            q = R[1][:-1]; disc(m, q, q.mean(0), "stabtip", (.05, .3), flip=s > 0)
        else:
            y = 1.36; poly(m, [(s * .1, y, -9.38), (s * .99, y, -9.66), (s * .99, y, -10.), (s * .1, y, -10.02)], "stabflat", (0, 1, 0), two=True)


# --- cockpit canopy: outline at the side and outline of the roof (left half) ---
HB = [(0, 1.30, 2.24), (-.42, 1.24, 2.10), (-.80, .96, 1.62), (-.83, .96, .80), (-.84, .99, .42), (-.80, 1.05, -.40), (-.60, 1.32, -1.15), (0, 1.56, -1.95)]
HR = [(0, 1.985, 1.60), (-.37, 1.965, 1.53), (-.645, 1.90, 1.24), (-.68, 1.92, .78), (-.695, 1.915, .42), (-.61, 1.86, -.40), (-.40, 1.74, -1.15), (0, 1.60, -1.92)]
HC = [(0, 2.01, 1.58), (0, 2.03, 1.42), (0, 2.05, 1.15), (0, 2.06, .78), (0, 2.06, .42), (0, 2.02, -.40), (0, 1.85, -1.15), (0, 1.60, -1.92)]
WIN = {0: (.07, .05, .06, .03), 1: (.08, .05, .07, .05), 2: (.10, .05, .08, .06), 3: (.12, .06, .08, .06)}


def curve(Q, k):
    """Point on a smooth curve through Q (Catmull-Rom), k - fractional index."""
    i = int(min(k, len(Q) - 2)); t = k - i; g = lambda j: A(*Q[min(max(j, 0), len(Q) - 1)])
    if t < 1e-9: return g(i)
    a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


def roof_row(k):
    """Roof cross arc from the side to the axis: steep edge, flat middle."""
    r, c = curve(HR, k), curve(HC, k); return [np.array([r[0] * np.cos(t * np.pi / 2), r[1] + (c[1] - r[1]) * np.sin(t * np.pi / 2) ** .8, r[2] + (c[2] - r[2]) * t]) for t in (0, .17, .34, .55, .77, 1)]


def nose_z(x, y):
    """Z of the nose skin at point (x, y)."""
    a, b = 2.6, 3.9
    for _ in range(30):
        z = (a + b) / 2; top, bot, w, mid, nu, nl = sec(z); q = (abs(x) / w) ** nu + (abs(y - mid) / max((top - mid) if y > mid else (mid - bot), 1e-6)) ** nu
        if q < 1: a = z
        else: b = z
    return a


DOORWIN = [[(.13, .40), (.05, .54), (.13, .885), (.90, .885), (.95, .46), (.84, .395)], [(.055, .085), (.07, .315), (.52, .335), (.90, .245), (.90, .185), (.16, .065)]]      # pilot door: upper window and lower wedge
REARWIN = [[(.14, .30), (.14, .84), (.70, .86), (.86, .72), (.84, .42), (.52, .29)]]      # behind the door: corners cut


def hood(m, lv, inner=False):
    mi = lambda p, s: A(p[0] * (1 if s < 0 else -1), p[1], p[2])
    ks = {0: range(8), 1: range(8), FAR: range(8), 2: [0, 1, 2, 4, 5, 7], 3: [0, 2, 4, 7], 4: [0, 2, 4, 7]}[lv]; ks = list(ks)
    for s in (-1, 1):
        n = "LR"[s > 0]
        for a, b in zip(ks, ks[1:]):
            q = [mi(HB[a], s), mi(HB[b], s), mi(HR[b], s), mi(HR[a], s)]
            out = A(q[0][0] + q[1][0], .5, (q[0] + q[1])[2] - 1.) if a < 2 else A(s, .2, 0)
            if lv < 2 and a in (2, 3): panel(m, q, DOORWIN if a == 2 else REARWIN, f"win{a}", out, inner=inner, n=2 if lv == 0 else 1, r=.075 if a == 2 else .05, gasket=lv == 0)
            elif lv < 2 and a in WIN:
                window(m, q, WIN[a], f"win{a}", out, inner=inner, dens=1.1, back=True)
            elif 2 <= lv < 3 and a < (4 if lv == FAR else 3):
                window(m, q, {0: WIN[0], 1: WIN[1]}.get(a, WIN[3]), f"win2_{a}", out, inner=False, glass=False, dens=.8)
                I = None
                h = np.linalg.norm(q[3] - q[0]); w = np.linalg.norm(q[1] - q[0]); mg = {0: WIN[0], 1: WIN[1]}.get(a, WIN[3])
                bb = lambda u, v: (1 - v) * ((1 - u) * q[0] + u * q[1]) + v * ((1 - u) * q[3] + u * q[2])
                poly(m, [bb(mg[3] / w, mg[0] / h), bb(1 - mg[1] / w, mg[0] / h), bb(1 - mg[1] / w, 1 - mg[2] / h), bb(mg[3] / w, 1 - mg[2] / h)], "glassdark", out, mat="glassdark", dens=.3)
            elif lv >= 3 and b <= 4:
                poly(m, q, "glassfar", out, mat="glassfar", dens=.35)
            elif lv > 0:
                poly(m, [p for p in q], f"hside{a}{b}", out)
            if b <= 4 and not inner and lv >= 2:      # skirt under the frame on distant LODs: closes the gap to the skin
                dn = .16 if lv < 3 else .42; e = [w * A(.97, 1, 1) - A(0, dn, .05) for w in q[:2]]
                poly(m, [e[0], e[1], q[1], q[0]], f"skirt{a}", out, dens=.6)
        if lv < 2:      # fairing: from the glazing frame to the edge of the skin cut-out, on the same vertices as the skin
            top = [mi(HB[k], s) for k in range(5)]; low = [ring(2.16, [g], s)[0] for g in sorted((g for g in ALPHA[lv] if g >= CUT), reverse=True)] + [ring(z, [CUT], s)[0] for z in STAT[lv] if HOOD[1] - 1e-6 <= z < 2.16 - 1e-6]
            i = j = 0; FP, FI = [], []
            while i < len(top) - 1 or j < len(low) - 1:
                di = np.linalg.norm(top[i + 1] - low[j]) if i < len(top) - 1 else 9; dj = np.linalg.norm(low[j + 1] - top[i]) if j < len(low) - 1 else 9
                t_ = [top[i], top[i + 1], low[j]] if di < dj else [top[i], low[j + 1], low[j]]
                c_ = np.cross(t_[1] - t_[0], t_[2] - t_[0])
                if np.linalg.norm(c_) > 1e-5: k = len(FP); FP += t_; FI.append([k, k + 1, k + 2] if c_ @ A(s * .6, 1, .3) > 0 else [k, k + 2, k + 1])
                if di < dj: i += 1
                else: j += 1
            if inner:       # the skin edge stands above the glazing frame; the pilots see that step from behind, so it needs an inner side
                for f in FI:
                    v = np.array([FP[i] for i in f]); n_ = np.cross(v[1] - v[0], v[2] - v[0])
                    if n_ @ (A(0, 1.6, 1.1) - v[0]) < 0: poly(m, list(v), "p_lip", -n_, "pit", "pfr", .8)
            FP = np.array(FP); m.c.add("fair", 1.95, .95, "ext", "skin", 1.2); m.add(FP, np.stack([(2.3 - FP[:, 2]) / 1.95, abs(FP[:, 0]) / .95], 1), FI, "fair", "ext", 0, 35, smooth=np.array([hull_n(p) if any(np.allclose(p, q) for q in low) else [np.nan] * 3 for p in FP]))
        if lv == 0:     # rounded roof, glazing frames, smooth fairing behind the cockpit
            kf = [0, 1, 2, 3, 4, 4.5, 5, 5.5, 6, 6.5, 7] if inner else [0, .5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.25, 4.5, 5, 5.5, 6, 6.5, 7]; k4 = kf.index(4); R = [[mi(p, s) for p in roof_row(k)] for k in kf]
            for i, k in enumerate(kf[:k4]):
                if k % 1: R[i][0] = (R[i - 1][0] + R[i + 1][0]) / 2          # the window frames are straight between the corners: the edge of the roof stays on them
            grid(m, R, "roof" + n, (3.6, .78), s=[(1.58 - roof_row(k)[-1][2]) / 3.5 for k in kf], flip=s < 0, crease=40)
            Sd = []
            for k in kf[k4:]:
                a, b = curve(HB, k), curve(HR, k); w = .035 * np.sin(np.pi * min(1, (k - 4) / 2.6)) if k < 6.6 else 0; Sd.append([mi((1 - t) * a + t * b + A(-w, w * .5, 0) * np.sin(np.pi * t), s) for t in (0, .25, .5, .75, 1)])
            grid(m, Sd, "hside", (2.5, .98), s=[(k - 4) / 3 for k in kf[k4:]], flip=s < 0, crease=40)
            for k in range(1 if s > 0 else 0, 0 if inner else 5):
                a, b = mi(HB[k], s), mi(HR[k], s); o = A(s * (0 if k == 0 else .8), .3, 1. if k < 2 else 0); o = o / np.linalg.norm(o) * .008; tube(m, [a + o, b + o], .019, 5, "bar", mat="skin", dens=.7, cap=True)
            if not inner: o = [A(s * .010, .004, .008) if k else A(0, .004, .012) for k in range(5)]; tube(m, [mi(HR[k], s) + o[k] for k in range(5)], .026, 6, "visor", mat="skin", dens=.7, cap=True); tube(m, [mi(HB[k], s) + o[k] * .5 for k in range(5)], .017, 5, "sillbar", mat="skin", dens=.7, cap=True)
        else:
            R = []
            for k in ks:
                p, c = mi(HR[k], s), A(*HC[k]); row = [p]
                if lv < 2: row.append(mi(roof_row(k)[3], s))
                row.append(c); R.append(row)
            grid(m, R, "roof" + n, (3.6, .78), s=[(1.58 - HC[k][2]) / 3.5 for k in ks], flip=s < 0, crease=40)
        if lv < 2:
            Q = (np.array(R) - A(0, .02 if inner else .032, 0))[:k4 + 1 if lv == 0 else 5]; grid(m, Q, "roofin", (1.3, .7), "int", "lining", .7, flip=s > 0)
    if lv < 2:     # shaft fairing and swashplate
        g = 10 if lv == 0 else 6
        lathe(m, [(0, .27), (.10, .20), (.22, .13), (.36, .10)], g, "mastfair", (0, 1, 0), (0, 1.99, 0), mat="skin")
        lathe(m, [(0, .09), (.01, .23), (.06, .23), (.07, .05)], g, "swash", (0, 1, 0), (0, 2.34, 0))
        if lv == 0:
            for a in range(4):
                c, d = math.cos(a * math.pi / 2 + .4), math.sin(a * math.pi / 2 + .4)
                tube(m, [(.2 * c, 2.02, .2 * d), (.2 * c, 2.36, .2 * d)], .016, 4, "rod")
        lathe(m, [(0, .06), (.05, .055), (.09, .0)], 6, "beacon", (0, 1, 0), (0, 2.05, .75), mat="beacon")

    elif lv < 3: lathe(m, [(0, .27), (.10, .20), (.36, .10), (.44, .10)], 6, "mastfair", (0, 1, 0), (0, 1.99, 0), mat="skin")          # up to the rotor hub: without it the rotor hangs in the air


def lipnormals(g, L):
    """Normals of a round lip from its own curve: along the section and around the mouth."""
    a = np.gradient(L, axis=0); w = np.concatenate([L[:, -2:-1], L, L[:, 1:2]], 1); b = w[:, 2:] - w[:, :-2]; n = norm(np.cross(a, b)).reshape(-1, 3); f = g[0][g[2]]; t = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); g[7] = n * np.sign((t * n[g[2]].mean(1)).sum())


def ears(m, lv):
    """Air intakes: tall D-shaped cut in front, dome at the back (from photos and drawing, not round)."""
    n = 16 if lv == 0 else 8 if lv < 2 else 6 if lv == FAR else 4; zw = 1.76; Y0, H0, W0 = .46, .315, .37
    for s in (-1, 1):
        a = np.linspace(-np.pi / 2, np.pi / 2, n + 1); a = np.sort(np.concatenate([a, *([[q, -q] for q in np.radians((73.5, 85.))])])) if lv == 0 else a; st = [(2.09, .975), (2.06, 1), (1.76, 1), (1.62, .965), (1.49, .87), (1.38, .72), (1.30, .55), (1.24, .34), (1.215, .12)] if lv == 0 else [(2.09, .975), (1.76, 1), (1.42, .78), (1.22, .15)] if lv < 2 else [(2.09, .975), (1.62, .965), (1.22, .15)]
        f = lambda k, z, d=0.: np.stack([s * (.88 + (W0 * k - d) * np.abs(np.cos(a)) ** .62), Y0 + (H0 * k - d) * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .80, np.full(len(a), z)], 1); G = [f(k, z) for z, k in st]
        def shape(P, z):          # the front cut stands off from the side and its corners are round (photos: a bean-shaped mouth), further back both run out into the side
            t = np.clip((z - zw) / (2.09 - zw), 0, 1); x0 = .88 + .105 * t; P[:, 0] = s * np.maximum(abs(P[:, 0]), x0); u = np.clip((abs(P[:, 0]) - x0) / .10, 0, 1); P[:, 1] -= np.sign(P[:, 1] - Y0) * .095 * t * (1 - np.sqrt(1 - (1 - u) ** 2)); return P
        for P, (z, _) in zip(G, st): shape(P, z)
        grid(m, G, "earL", (.90, 1.0), flip=s < 0, crease=55, s=[(2.09 - z) / .875 for z, _ in st], t=a / np.pi + .5); O = shape(f(.975, 2.09), 2.09); C = A(s * 1.115, Y0, 0); c = lambda P: np.concatenate([P, P[:1]])
        rim = lambda d, z: c(np.stack([C[0] + (O[:, 0] - C[0]) * (1 - d / .13), C[1] + (O[:, 1] - C[1]) * (1 - d / .31), np.full(len(a), z)], 1)); L = [rim(0, 2.09), rim(-.008, 2.100), rim(.004, 2.117), rim(.020, 2.113), rim(.030, 2.085)] if lv == 0 else [rim(0, 2.09), rim(.024, 2.09)]
        grid(m, L, "earlip", (.05, 1.7), mat="earlip", flip=s > 0, crease=70); lipnormals(m.g[-1], np.array(L)); i2 = rim(.034, 1.79); grid(m, [L[-1], i2], "earin", (.30, 1.6), mat="dark", flip=s > 0); m.c.add("earback", .5, .5, "ext", "dark", .4); fan(m, i2[:-1], i2[:-1].mean(0), (0, 0, 1), "earback", "ext")
        w = [P for P, (z, _) in zip(G, st) if z >= zw - 1e-6]; w = w if len(w) > 1 else [O, f(1, zw)]; poly(m, [P[0] for P in w] + [P[-1] for P in w[::-1]], "earwall", (-s, 0, 0), dens=.6)      # wall on the hull side
        if lv == 0:
            tube(m, [(s * 1.09, Y0 - .27, 2.03), (s * 1.09, Y0 + .27, 2.03)], .012, 4, "vane", mat="dark"); lathe(m, [(-.01, .024), (.012, .022), (.036, 0)], 6, "earlamp", (s, 0, 0), (s * (.88 + W0), Y0 + .02, 1.80), mat="beacon")


# Gondola, from photos of the Mi-4A at Vantaa and of the Mi-4AV: glass only in front (a wide flat pane and two narrow ones swept back), a riveted tub below it,
# the gun looks out through an open port in the middle of the tub, under the glass. Sides are solid. Scale from the front photos: distance between the nose legs
GW, GB, GF, GS, GX, SILL, EMB = .395, -1.585, 2.235, 2.02, .24, -1.25, .208          # half width, bottom, front, start of the corner panes, half width of the middle pane, lower edge of the glass, half width of the gun opening
OPEN = (-1.455, SILL - .014); LEDGE = OPEN[0] + .001      # bottom and top of the gun port; the ledge inside, on which the stand of the gun is bolted
UBT = A(0, -1.345, 2.17)                    # pivot of the gondola machine gun: above the tripod in the middle of the port. The stock gun has boxes 21 cm below the barrel, they need the depth of the tub

STERN = [(1.02, GB + .004, GW), (.62, -1.535, .385), (.28, -1.455, .350), (.02, -1.33, .295), (-.14, -1.17, .215), (-.225, -.98, .125), (-.25, -.80, .06)]          # behind the gunner: the bottom rises and the sides close like the stern of a boat, down to the second porthole (photos of both sides at Vantaa, two Polish and a Czechoslovak machine): z, bottom, half width


def away(m, c):
    """Turn the last added part so that it faces away from the point c."""
    g = m.g[-1]; T_ = g[0][g[2]]; n = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0])
    if np.einsum("ij,ij->", n, T_.mean(1) - A(*c)) < 0: g[2] = g[2][:, ::-1]


def facing(m, d):
    """Turn the last added part so that its first triangle looks along d."""
    g = m.g[-1]; a, b, c = g[0][g[2][0]]
    if np.cross(b - a, c - a) @ np.asarray(d, float) < 0: g[2] = g[2][:, ::-1]


def gunstand(m):
    """Stand of the gun: a tripod bolted to the ledge, the barrel lies on its small head. The stand does not move, the gun turns above it."""
    u = UBT; k = dict(mat="black", dens=1.); foot = A(u[0], LEDGE, u[2] - .012); lathe(m, [(0, .050), (.007, .050), (.007, 0)], 14, "hdisc", (0, 1, 0), foot, **k)
    lathe(m, [(-.050, .012), (-.046, .017), (-.027, .017), (-.024, .012), (-.024, 0)], 10, "hhead", (0, 1, 0), u, **k)
    for q in np.radians((90, 210, 330)): d = A(np.sin(q), 0, np.cos(q)); tube(m, [foot + d * .040 + A(0, .004, 0), u - A(0, .040, 0) + d * .008], .0065, 6, "hleg", **k)


def gframe(m):
    """Frame of the glass. All rails are cut on the same mitre lines, so no end sticks out at the corners."""
    pr, d, T0, T1, B0, B1 = .006, .020, -.905, -.80, SILL - .014, SILL + .014; q = A(.811, 0, .585); c, s_ = GX, GF; side = lambda x, k: A(x, 0, GS + (GW - x) * (GF - GS) / (GW - GX) + k / q[2])          # line of the corner pane moved out by k
    def corner_(k): return A(GX + (GF + k - side(GX, k)[2]) * (GW - GX) / (GS - GF), 0, GF + k)          # where the moved planes of both panes meet
    end = lambda k: A(GW + max(k, 0), 0, side(GW + max(k, 0), k)[2]); O, I = [end(pr), corner_(pr)], [end(-d), corner_(-d)]; mir = lambda p: p * [-1, 1, 1]; kw = dict(mat="skin", crease=30); up = lambda p, y: A(p[0], y, p[2])
    def rail(o, i, y0, y1, chart, yi=None):
        prof = lambda a, b: [up(b, y1), up(a, y1), up(a, y0), up(b, y0 if yi is None else yi), up(b, y1)]; g = [prof(a, b) for a, b in zip(o, i)]; L = np.linalg.norm(np.subtract(o[0], o[1])); grid(m, g, chart, (L, abs(y1 - y0) + 2 * (d + pr)), **kw); f = m.g[-1]; T_ = f[0][f[2]]; n_ = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]); mid_ = np.mean([up(p, (y0 + y1) / 2) for p in (*o, *i)], 0)
        if np.einsum("ij,ij->", n_, T_.mean(1) - mid_) < 0: f[2] = f[2][:, ::-1]
    for y0, y1, ch in ((T0, T1, "gsill"), (B0, B1, "gsill2")):
        for s in (-1, 1): w = (lambda p: p) if s > 0 else mir; rail([w(p) for p in O], [w(p) for p in I], y0, y1, ch, SILL - .001 if ch == "gsill2" else None)          # inside the side rails end flush with the shelf
        rail([mir(O[1]), O[1]], [mir(I[1]), I[1]], y0, y1, ch + "m")
    a = A(-1, 0, 0); b = (O[0] - O[1]) / np.linalg.norm(O[0] - O[1]); bi = (I[0] - I[1]) / np.linalg.norm(I[0] - I[1]); h = .024
    for s in (-1, 1):
        w = (lambda p: p) if s > 0 else mir
        for ring, ch, W_ in (([O[1] + a * h, O[1], O[1] + b * h, I[1] + bi * h * .6, I[1], I[1] + a * h * .6], "gpost", .15), ([O[0] - b * h * .8, O[0], I[0], I[0] - bi * h * .8], "gpost2", .10)):
            R = [w(p) for p in ring]; R.append(R[0]); ctr = np.mean(R[:-1], 0); grid(m, [[up(p, y) for p in R] for y in (T0, B1)], ch, (T0 - B1, W_), **kw); away(m, up(ctr, (T0 + B1) / 2))


def gondola(m, lv):
    ref = (0, -1.1, 1.3); q3 = lambda s: [A(s * GX, 0, GF), A(s * GW, 0, GS)]; up = lambda p, y: A(p[0], y, p[2])
    if lv == 0:
        G = []; c = .10; an = np.radians([0, 30, 60, 90]); st = [(GS, GB, GW), (1.55, GB, GW), *STERN]
        for z, b, w in st: k = min(c + .10 * np.clip((.62 - z) / .5, 0, 1), (-.72 - b) / 2, .7 * w); e = [(-w, -.72, z)] + [(-w + k - k * np.cos(q), b + k - k * np.sin(q), z) for q in an]; G.append(e + [(-x, y, q) for x, y, q in e[::-1]])
        L_ = np.cumsum([0] + [np.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(st, st[1:])]); grid(m, G, "gond", (2.9, 2.3), s=L_ / L_[-1], t=[0, .28, .30, .32, .34, .66, .68, .70, .72, 1], crease=40); away(m, ref)
        # tub under the glass: rows go down and curl under, columns go round the front
        plan = [(-GW, GS, 1, 0), (-.325, 2.140, .811, -.585), (-GX, GF, .512, -1), (-EMB, GF, 0, -1)]; plan += [(-x, z, -a, b) for x, z, a, b in plan[::-1]]; row = [(SILL, 0.), (OPEN[1], 0.), (OPEN[0], 0.)] + [(GB + c - c * np.sin(q), c - c * np.cos(q)) for q in an]
        P = [[(x + a * i, y, z + b * i) for x, z, a, b in plan] for y, i in row]; tt = np.cumsum([0] + [np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(plan, plan[1:])]); ss = np.cumsum([0] + [np.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(row, row[1:])]); grid(m, P, "gtub", (ss[-1], tt[-1]), s=ss / ss[-1], t=tt / tt[-1], skip=lambda i, j: j == 3 and i == 1, crease=35); away(m, ref)
        poly(m, P[-1], "gbot", (0, -1, 0))
        # gun port: open, with a raised rim
        lo, hi = OPEN; w = .016; f_ = GF + .010
        o = [(-EMB - w, lo - w), (EMB + w, lo - w), (EMB + w, hi + .010), (-EMB - w, hi + .010)]; i_ = [(-EMB, lo), (EMB, lo), (EMB, hi), (-EMB, hi)]; loop = lambda q, z: [(x, y, z) for x, y in q + q[:1]]
        grid(m, [loop(o, GF - .002), loop(o, f_), loop(i_, f_), loop(i_, GF - .020)], "grim", (.05, 1.0), crease=30); away(m, (0, (lo + hi) / 2, GF - .5))
        g = m.g[-1]; T_ = g[0][g[2]]; n_ = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]); k = np.argmax(np.abs(n_[:, 2])); g[2] = g[2][:, ::-1] if n_[k, 2] < 0 else g[2]
        # glazing: real glass in a riveted frame
        T_ = -.845; fan(m, [A(x, y, GF) for x, y in ((-GX, SILL), (GX, SILL), (GX, T_), (-GX, T_))], A(0, (SILL + T_) / 2, GF), (0, 0, 1)); fr = dict(mat="skin", dens=.7, cap=True); gframe(m)
        for s in (-1, 1):
            a, b = q3(s); q = [up(a, SILL), up(b, SILL), up(b, T_), up(a, T_)]; fan(m, q, sum(q) / 4, (s * .8, 0, .6))
            tube(m, [(s * .262, -.925, 2.248), (s * .33, -.945, 2.262), (s * .40, -.925, 2.20), (s * .415, -.850, 2.16)], .009, 5, "gpipe", **fr)
        # what is seen through the glass
        i_ = dict(sheet="int", mat="metalint", dens=.6); x, z0 = GW - .008, 1.02
        f = GB + .016; b_ = x - .050; fl = lambda y: b_ + (x - b_) * min(1, (y - f) / .09)          # the floor lies above the rounded corners of the tub
        for s in (-1, 1): poly(m, [(s * x, f + .09, z0), (s * x, f + .09, GS), (s * x, -.80, GS), (s * x, -.80, z0)], "gins", (-s, 0, 0), **i_); poly(m, [(s * b_, f, z0), (s * b_, f, GS), (s * x, f + .09, GS), (s * x, f + .09, z0)], "gins2", (-s, 1, 0), **i_)
        poly(m, [(-b_, f, z0), (b_, f, z0), (x, f + .09, z0), (x, -.80, z0), (-x, -.80, z0), (-x, f + .09, z0)], "ginb", (0, 0, 1), **i_); poly(m, [(-b_, f, z0), (b_, f, z0), (b_, f, GS), (.25, f, 2.08), (-.25, f, 2.08), (-b_, f, GS)], "ginf", (0, 1, 0), **i_)
        e = EMB; poly(m, [(-e, f, 2.08), (e, f, 2.08), (e, LEDGE, 2.08), (-e, LEDGE, 2.08)], "ginp", (0, 0, -1), **i_)          # inner side of the tub, low in the middle: there the gunner looks over the gun
        poly(m, [(-e, LEDGE, 2.08), (e, LEDGE, 2.08), (e, LEDGE, GF - .020), (-e, LEDGE, GF - .020)], "gshelf2", (0, 1, 0), **i_)
        for s in (-1, 1):
            poly(m, [(s * e, f, 2.08), (s * .25, f, 2.08), (s * .25, SILL, 2.08), (s * e, SILL, 2.08)], "ginp2", (0, 0, -1), **i_); poly(m, [(s * e, LEDGE, 2.08), (s * e, LEDGE, GF - .020), (s * e, SILL, GF - .020), (s * e, SILL, 2.08)], "gnotch", (-s, 0, 0), **i_)
            poly(m, [(s * .25, f, 2.08), (s * b_, f, GS), (s * x, f + .09, GS), (s * x, SILL, GS), (s * .25, SILL, 2.08)], "ginc", (-s, 0, -1), **i_); poly(m, [(s * e, SILL, 2.08), (s * .25, SILL, 2.08), (s * GX, SILL, GF), (s * e, SILL, GF)], "gshelf", (0, 1, 0), **i_)
            poly(m, [(s * .25, SILL, 2.08), (s * x, SILL, GS), (s * GW, SILL, GS), (s * GX, SILL, GF)], "gshelf3", (0, 1, 0), **i_)
        gunstand(m)
        box(m, (0, f + .025, 1.32), (.44, .05, .42), "gcush", "int", "leather", .6)
        for y in (-.97, -1.08): tube(m, [(-x, y, 1.12), (x, y, 1.12)], .013, 5, "gbar", "int", "metalint", .5)
        lathe(m, [(-.02, .165), (.030, .160), (.042, .140), (.044, 0)], 16, "gant", (0, -1, -.235), (0, -1.495 + .012, .45), mat="skin")          # round antenna under the tail end
        y = hull_y(.52, 2.0); ax_, o = (0, -.20, .98), A(.52, y - .005, 2.0); lathe(m, [(-.36, .0), (-.26, .055), (-.10, .100), (.03, .115), (.08, .112), (.090, .100)], 12, "glamp", ax_, o, mat="skin"); lathe(m, [(.088, .101), (.070, .055), (.062, 0)], 12, "glampl", ax_, o, mat="lamp")          # second landing light, on the right only
        return
    st = [(GF, -.86, GX), (GF, -1.47, GX), (GS, GB, GW)] + [STERN[i] for i in ((0, 2, 4, 6) if lv < 2 else (0, 3, 6))]; G = []
    for z, b, w in st:
        c = min(.07, (-.72 - b) / 3, .7 * w); G.append([(-w, -.72, z), (-w, b + c, z), (-w + c, b, z), (w - c, b, z), (w, b + c, z), (w, -.72, z)] if lv < 2 else [(-w, -.72, z), (-w, b, z), (w, b, z), (w, -.72, z)])
    grid(m, G, "gond", (2.6, 2.1), s=[0, .12, .22, .58, .80, .90, 1] if lv < 2 else [0, .12, .22, .58, .80, 1], t=[0, .30, .34, .66, .70, 1] if lv < 2 else [0, .32, .68, 1], crease=30); away(m, ref)
    poly(m, [(-EMB, OPEN[0], GF + .004), (EMB, OPEN[0], GF + .004), (EMB, OPEN[1], GF + .004), (-EMB, OPEN[1], GF + .004)], "gport", (0, 0, 1), mat="dark", dens=.3)
    k = GX - .012; poly(m, [(-k, SILL, GF + .006), (k, SILL, GF + .006), (k, -.87, GF + .006), (-k, -.87, GF + .006)], "gwin", (0, 0, 1), mat="glassdark", dens=.5)
    if lv < 3:
        for s in (-1, 1): a, b = q3(s); d = b - a; o = A(s * .81, 0, .585) * .006; a, b = a + d * .06 + o, b - d * .06 + o; poly(m, [up(a, SILL), up(b, SILL), up(b, -.86), up(a, -.87)], "gwin2", (s, 0, 1), mat="glassdark", dens=.5)


def bolt(m, n, o, r, h):
    """Hexagonal head on a washer, for the detailed mesh."""
    lathe(m, [(-.002, r * 1.45), (.0025, r * 1.35), (.003, 0)], 16, "washer", n, o, crease=40); lathe(m, [(.002, r * 1.08), (h * .75, r), (h, r * .72), (h, 0)], 6, "head", n, o, crease=30)


def strutfoot(m, s, p, d, lv):
    """Where the main leg meets the side (photo of No. 60): a bolted plate along the skin, a block with three lugs on it, two cheeks and a pin through the head of the leg. p - pin, d - down the leg."""
    y, z = p[1], p[2]; k = (hull_x(y + .05, z) - hull_x(y - .05, z)) / .10; u = norm(A(s * k, 1, 0)); n = norm(A(s, -k, 0)); w = np.cross(n, u); R = np.stack([w, u, n], 1); o = A(s * hull_x(y, z), y, z)
    kw = dict(R=R, mat="metal", dens=.8)
    if lv: cast(m, o + n * .010, (.36, .10, .05), "brkt", back=False, **kw); return
    cast(m, o + n * .008, (.44, .092, .034), "brkt", ch=.25, back=False, **kw); cast(m, o + n * .020 + u * .012, (.19, .20, .044), "brktm", ch=.25, back=False, **kw)
    for i in (-1, 1):
        for j, q in ((-1, .135), (1, .135), (-1, .190), (1, .190)): m.bake(("brkt",), "metal", lambda t: bolt(t, n, o + n * .025 + w * i * q + u * j * .023, .013, .010))
    for i in (-1, 0, 1): cast(m, o + n * .068 + u * .072 + w * i * .062, (.026, .085, .064), "brktl", ch=.35, back=False, **kw)
    for i in (-1, 1):
        c = o + w * i * .066; h = float((p - o) @ n); f = [c + n * .030 - u * .075, c + n * .030 + u * .045, c + n * (h + .030) + u * .022, c + n * (h + .042), c + n * (h + .030) - u * .030, c + n * (h - .035) - u * .055]; e = w * .011
        solid(m, [[q - e for q in f], [q + e for q in f]] + [[f[a] - e, f[(a + 1) % 6] - e, f[(a + 1) % 6] + e, f[a] + e] for a in range(1, 6)], "brktc", mat="metal", dens=.8)
    lathe(m, [(-.092, 0), (-.092, .020), (.092, .020), (.092, 0)], 8, "brktp", tuple(w), tuple(p), dens=.8, crease=30); lathe(m, [(-.034, 0), (-.034, .046), (.034, .046), (.034, 0)], 10, "brkth", tuple(w), tuple(p), dens=.8, crease=60)          # pin and the round head of the leg


def gear(m, lv, wheels=True, merged=False, sides=None):
    sg = {0: 12, 1: 6, FAR: 4, 2: 4, 3: 3}[lv]; ws = sides or {0: 26, 1: 12, FAR: 10, 2: 8, 3: 6}[lv]
    for k, s in enumerate((-1, 1)):
        ax = MAIN * [s, 1, 1]
        # Legs move with the wheels, as on the stock Lynx: the lower part belongs to the wheel (marker 100 + part), tubes between the hull and the wheel stretch and turn (110 + part)
        run = lv < 2 and wheels; pm, pn = (k + 1, k + 3) if run else (0, 0); own, pull = (lambda p: 100 + p if p else 0), (lambda p: 110 + p if p else 0)
        a, b = A(s * (hull_x(.98, -.92) + (.075 if lv < 2 else .02)), .98, -.92), ax + A(-s * .15, .06, 0); at = lambda q: a + (b - a) * q; d = (b - a) / np.linalg.norm(b - a)
        if lv < 3:
            tube(m, [at(0), at(.13), at(.132), at(.80)], [.050, .050, .066, .066], sg, "oleo", cap=True); tube(m, [at(.74), b], .044, sg, "oleo2", mat="chrome", part=pull(pm))          # sleeve on the hull, bright piston goes down with the wheel
            for z in (-.42, -2.05): tube(m, [(s * .56, hull_y(.56, z) + (.03 if lv else .01), z), ax + A(-s * .13, 0, 0)], .042, sg, "varm", part=pull(pm))
            tube(m, [ax - A(s * .18, 0, 0), ax + A(s * .02, 0, 0)], .05, sg, "axle", cap=True, part=own(pm))
        else: tube(m, [(s * .94, .98, -.92), ax], .06, 3, "oleo")
        if lv == 0:      # clamps, bracket, brake hose
            for q in (.40, .68):          # small step: a plate with a raised edge and anti-slip ribs, both baked
                p = at(q) + A(0, 0, -.125); box(m, p, (.075, .035, .13), "foot", mat="step", dens=2.6); top = p[1] + .0175
                def tread(t):
                    for z in np.linspace(-.044, .044, 6): tube(t, [p + A(-.026, .0175, z), p + A(.026, .0175, z)], .0045, 8, "rib")
                    e = [p + A(x, .0175, z) for x, z in ((-.034, -.061), (.034, -.061), (.034, .061), (-.034, .061))]; tube(t, e + e[:1], .0035, 8, "rim")
                m.bake(("foot",), "step", tread)
            for q in (.132, .66, .795): lathe(m, [(-.03, .046), (-.025, .080), (.025, .080), (.03, .046)], 10, "collar", tuple(d), at(q))
            lathe(m, [(-.05, .036), (-.045, .062), (.03, .062), (.035, .036)], 10, "collar2", tuple(d), at(.965), part=own(pm))
            for z in (-.42, -2.05): box(m, (s * .57, hull_y(.57, z) - .012, z), (.13, .06, .12), "brkt2")
            tube(m, [at(.79) + A(s * .06, .02, -.06), at(.86) + A(s * .10, 0, -.13), ax + A(-s * .14, .05, -.05)], .011, 5, "hose", mat="black", part=pull(pm))
        if lv < 2: strutfoot(m, s, a, d, lv)
        # Nose leg from photos (Vantaa; the Polish machine): it goes into the skin under a round fairing behind the exhaust pipe, a sleeve with two braces going back and inward at its lower end, a short bright piston, one curved half-fork on the outer side
        nx = NOSE * [s, 1, 1]; z = NOSE[2] + .06; Q = lambda x, y, dz=0.: A(nx[0] + s * x, y, z + dz); top = A(s * .715, -.51, z); jn = Q(0, -1.12)
        tube(m, [top, jn if lv < 2 else Q(0, -1.29 if lv < 3 else -1.62)], .055, sg, "nleg", cap=True)
        if 2 <= lv < 3: tube(m, [Q(0, -1.26), Q(.13, -1.42), A(nx[0] + s * .13, nx[1], nx[2]), A(nx[0] + s * .03, nx[1], nx[2])], .034, sg, "nleg2")
        if lv < 2:
            tube(m, [Q(0, -1.04), Q(0, -1.25)], .037, 10 if lv == 0 else 5, "npist", mat="chrome", part=pull(pn))
            tube(m, [Q(0, -1.225), Q(0, -1.27), Q(.018, -1.325), Q(.060, -1.365), Q(.105, -1.40), Q(.135, -1.47), A(nx[0] + s * .135, nx[1] + .02, nx[2])] if lv == 0 else [Q(0, -1.225), Q(.05, -1.355), Q(.135, -1.46), A(nx[0] + s * .135, nx[1], nx[2])], [.050, .050, .048, .048, .047, .043, .036] if lv == 0 else .044, 8 if lv == 0 else 5, "fork", cap=True, part=own(pn))
            tube(m, [nx + A(s * .175, 0, 0), nx - A(s * .02, 0, 0)], .030, 8 if lv == 0 else 5, "naxle", cap=True, part=own(pn))
            for x, w in ((.68, 1.80), (.30, 2.42)): tube(m, [Q(-.02, -1.05), (s * x, hull_y(x, w) + .06, w)], .024, 8 if lv == 0 else 5, "nbr")
        if lv == 0:
            for x, w in ((.68, 1.80), (.30, 2.42)): box(m, (s * x, hull_y(x, w) - .004, w), (.10, .035, .12), "nfoot")
            an = np.radians(np.arange(0, 91, 18)); lathe(m, [(-.07, .098)] + [(.055 * np.sin(q), .098 * np.cos(q)) for q in an], 14, "ndome", (s * .80, -.60, 0), A(s * (hull_x(-.505, z) - .012), -.505, z), mat="skin")
            for y, r in ((-1.045, .068), (-1.115, .062)): lathe(m, [(-.025, .030), (-.02, r), (.02, r), (.025, .030)], 8, "ncol", (0, 1, 0), Q(-.05 * (y + 1.12) / -.65, y))
            a = Q(-.02, -.97, .02); tube(m, [a, a + A(0, -.01, .07), a + A(0, -.01, .30), a + A(0, -.01, .45)], [.03, .024, .019, .017], 6, "pitot", cap=True)
        if not wheels: continue
        for c, r, w, p in ((ax, .36, .11, k + 1), (nx, .24, .065, k + 3)):
            f = r / .36; g = w / .11
            pr = [(x * g, y * f) for x, y in TYRE]
            if lv >= 2: pr = [pr[0], pr[3], pr[4], pr[5], pr[6], pr[9]]
            lathe(m, pr, ws if p < 3 else max(6, ws - 2), "wheel" if lv < 2 else "wheelfar", (1, 0, 0), c if merged else (0, 0, 0), mat="wheel", part=0 if merged else p, dens=1.3)


# Handrails (y, z, length) from photos of No. 03, No. 60, Vantaa, Khodynka and Nizhneudinsk. The two sides differ: the crew climbs in on the left (step, low rail, rail under the gutter),
# both sides have the rail over the second porthole, and the right one has one more behind the strut, where the left side has the door.
HANDLES = {-1: ((-.13, 1.57, .40), (.74, 1.25, .38), (.69, -.24, .46)), 1: ((.69, -.24, .46), (.68, -1.30, .32))}


def handle(m, s, y, z, L, k):
    """Handrail: two cast brackets and a round bar standing off the skin."""
    x = hull_x(y, z)
    for q in (-L / 2, L / 2): e = hull_x(y, z + q); e2 = max(hull_x(y + d, z + q) for d in (-.08, -.02, .04)); box(m, (s * (e + .032), y, z + q), (.084, .045, .034), "hbr" + k, mat="skin", dens=.7); box(m, (s * (e2 + .004), y - .02, z + q), (.016, .12, .055), "hbp" + k, mat="skin", dens=.7)
    tube(m, [(s * (hull_x(y, z + q) + .060), y + .006, z + q) for q in (-L / 2 - .03, L / 2 + .03)], .013, 7, "hrail" + k, cap=True)


NOSEG = ((.040, .108, .178, .248, .318), (.13, .13, .13, .135, .15), (.665, .660, .640, .605, .550))      # nose grille, one half: x of the ribs, bottom, top
SKIN.update({100 + p: (p, q, lambda V: np.ones(len(V), bool)) for p, q in ((1, MAIN * [-1, 1, 1]), (2, MAIN), (3, NOSE * [-1, 1, 1]), (4, NOSE))}); SKIN.update({110 + p: (p, q, lambda V, y=y: V[:, 1] < y) for p, q, y in ((1, MAIN * [-1, 1, 1], -1.2), (2, MAIN, -1.2), (3, NOSE * [-1, 1, 1], -1.15), (4, NOSE, -1.15))})


LID = (2.57, 3.21, -.34, .17)      # cowling side panel: z, z, y, y


def sidelid(m, s):
    """Louvred panel for the detailed mesh: flange for rivets, raised lip, six stepped slats. It is baked into the hull side below."""
    z0, z1, y0, y1 = LID; r = .045; surf = on_hull(s)
    def pt(z, y, d):
        p, u, v = surf(z, y); f = lambda a, b: np.asarray(surf(a, b)[0], float); n = np.cross(f(z + .01, y) - f(z - .01, y), f(z, y + .01) - f(z, y - .01)); n = n / np.linalg.norm(n); return np.asarray(p, float) + n * d * (1 if n[0] * s > 0 else -1), (u, v)
    q = []
    for cz, cy, a0 in ((z1 - r, y1 - r, 0), (z0 + r, y1 - r, 90), (z0 + r, y0 + r, 180), (z1 - r, y0 + r, 270)): q += [(cz, cy, np.cos(a), np.sin(a)) for a in np.radians(a0 + np.array([0, 30, 60, 90]))]
    o = []
    for a, b in zip(q, q[1:] + q[:1]): k = max(1, int(np.ceil(np.hypot(b[0] - a[0], b[1] - a[1]) / .10))); o += [tuple(np.array(a) + (np.array(b) - np.array(a)) * i / k) for i in range(k)]
    o.append(o[0]); prof = ((.050, -.012), (.046, .006), (.014, .006), (.008, .017), (-.006, .017), (-.011, -.002))          # nearly flush, as in photos of No. 01 red, Vantaa and Khodynka
    m.c.add("lidw", 1.2, .030, "ext", "lidw", 1.)
    def sheet(R, crease, wall):          # wall: wall rows. On the hull UV they collapse to a line, so they have their own chart with plain paint
        n, k = len(R), len(R[0]); P = np.array([[x[0] for x in w] for w in R]); ST = np.array([[x[1] for x in w] for w in R]); u = np.linspace(0, 1, k); q = np.array([(j, j + 1, k + j + 1, j, k + j + 1, k + j) for j in range(k - 1)]).reshape(-1, 3)
        f = np.cross(P[1:, :-1] - P[:-1, :-1], P[1:, 1:] - P[:-1, :-1]); fl = f[..., 0].sum() * s > 0; F = np.concatenate([q + i * k for i in range(n - 1) if i not in wall]); m.add(P.reshape(-1, 3), ST.reshape(-1, 2), F, "body", "ext", 0, crease, fl)
        for i in wall: m.add(P[i:i + 2].reshape(-1, 3), np.concatenate([np.stack([u, u * 0], 1), np.stack([u, u * 0 + 1], 1)]), q, "lidw", "ext", 0, crease, fl)
    sheet([[pt(cz + nz * (r + e), cy + ny * (r + e), d) for cz, cy, nz, ny in o] for e, d in prof], 40, (0, 2, 4))
    Z = np.linspace(z1 - .004, z0 + .004, 7); Y = np.linspace(y0 + .004, y1 - .004, 8); R = []
    for a, b in zip(Z, Z[1:]): R += [[pt(a - .004, y, .001) for y in Y], [pt(b, y, .014) for y in Y]]          # each slat rises toward the tail and ends in a step
    sheet(R + [[pt(Z[-1] - .004, y, .0) for y in Y]], 30, range(1, 12, 2))


EXH = [(.46, -.41, 3.25), (.56, -.50, 3.20), (.65, -.59, 3.13), (.73, -.68, 3.05), (.80, -.765, 2.96)]          # exhaust pipe: comes out under the cowling in front of the nose leg and turns outward, down and back


def bits(m, lv):
    """Small parts: exhaust, antennas, tail skid, steps, handrails."""
    for s in (-1, 1):
        tube(m, [(s * x, y, z) for x, y, z in (EXH if lv == 0 else EXH[::2] + EXH[-1:])], .092, 12 if lv == 0 else 6, "exh", mat="exhaust", mouth="dark")
        tube(m, [(s * .10, 1.24, -10.0), (0, .17, -10.75)], .018, 4 if lv == 0 else 3, "skid"); 
    tube(m, [(0, 1.24, -10.75), (0, .17, -10.75)], .018, 4 if lv == 0 else 3, "skid2")
    if lv == 0:
        nn = lambda x, y: norm(A(nose_z(x - .02, y) - nose_z(x + .02, y), nose_z(x, y - .02) - nose_z(x, y + .02), .04)); on = lambda x, y, d: A(x, y, nose_z(x, y)) + nn(x, y) * d
        for s in (-1, 1):      # nose grille: four slots on each side of the bridge
            X, B_, T_ = NOSEG; yy = lambda i, v: B_[i] + (T_[i] - B_[i]) * v
            grid(m, [[on(s * X[i], yy(i, v), .006) for v in np.linspace(0, 1, 6)] for i in range(5)], "ngrill", (.30, .60), mat="ngrill", dens=1.5, flip=s < 0, crease=70)
            m.bake(("ngrill",), "skin", lambda t: [tube(t, [on(s * X[i], yy(i, v), .010) for v in np.linspace(-.02, 1.02, 17)], .011, 12, "slat") for i in (1, 2, 3)])
            q = [(X[0], B_[0]), (X[4] - .03, B_[4]), (X[4], B_[4] + .03)] + [(X[4], yy(4, v)) for v in (.35, .7)] + [(X[4], T_[4] - .03), (X[4] - .03, T_[4] + .008)] + [(X[i], T_[i]) for i in (3, 2, 1)] + [(X[0] + .03, T_[0]), (X[0], T_[0] - .03)] + [(X[0], yy(0, v)) for v in (.66, .33)]
            tube(m, [on(s * x, y, .012) for x, y in q + q[:1]], .015, 5, "slatr", mat="skin", dens=.6)
            for i, h in enumerate(hoodholes(s)):      # hood window: rim and recessed mesh
                P = np.array([on_top(s)(*p)[0] for p in h]); N = np.array([hull_n(p) for p in P]); D = P - N * .028; c_ = lambda P: np.concatenate([P, P[:1]]); g0 = len(m.g); grid(m, [c_(P), c_(D)], "hoodw", (.04, 1.3), mat="skin", dens=1., crease=50); g = m.g[g0]; v = np.cross(g[0][g[2][:, 1]] - g[0][g[2][:, 0]], g[0][g[2][:, 2]] - g[0][g[2][:, 0]])
                if np.einsum("ij,ij->i", v, P.mean(0) - g[0][g[2]].mean(1)).sum() < 0: g[2] = g[2][:, ::-1]
                _, F = earcut(h); lo, sz = h.min(0), np.ptp(h, axis=0); n_ = f"net{i}"; m.c.add(n_, *sz, "ext", "net", 2.3); m.add(D, (h - lo) / sz if s < 0 else A(0, 1) + (h - lo) / sz * A(1, -1), F, n_, "ext", 0, 80, np.cross(D[F[:, 1]] - D[F[:, 0]], D[F[:, 2]] - D[F[:, 0]])[:, 1].sum() < 0)
        for s in (-1, 1): m.bake(("body",), "skin", lambda t: sidelid(t, s))
        for i, (x, y, r) in enumerate(LIGHT):
            d, o = nn(x, y), on(x, y, 0); k = 16 if i == 0 else 10; e = .012 if i else .02
            lathe(m, [(-.02, r * 1.10), (e, r * 1.07), (e + .003, r * .97), (e - .006, r * .93)], k, "lring", tuple(d), o, mat="skin", dens=.8); lathe(m, [(e - .008, r * .95), (e - .006, r * .5), (e - .005, 0)], k, "landl" if i == 0 else "lands", tuple(d), o, mat="landl" if i == 0 else "landl2", dens=3.)
            if i == 0: w = m.g[-1][0][:k]; fan(m, w + d * .004, o + d * (e + .022), d)
        for s in (-1, 1):
            for i, (y, z, l_) in enumerate(HANDLES[s]): handle(m, s, y, z, l_, "LR"[s > 0] + str(i))          # own place on the texture for each: the paint must match the skin behind it
            L = [(s * (hull_x(.915, z) + .010), .915, z) for z in np.linspace(1.70, .20, 5)]; tube(m, L, .017, 5, "ledge", mat="skin", dens=.7, cap=True); box(m, (s * (hull_x(.90, .19) + .004), .90, .18), (.03, .10, .09), "ledgep", mat="skin")      # rain gutter under the cockpit door
            V = vent(s); O = np.array([on_hull(s)(*p)[0] for p in V]); B = O * A(1, 1, 1) - A(s * .20, 0, 0); c_ = lambda P: np.concatenate([P, P[:1]])          # vent opening: frame, duct, flap
            rm = np.array([[p[0] + s * .012, *(p[1:] + norm(p[1:] - O[:, 1:].mean(0)) * .022)] for p in O]); m.bake(("body",), "skin", lambda t: grid(t, [c_(rm + (rm - O) * A(0, .12, .12) - A(s * .02, 0, 0)), c_(rm), c_(O + A(s * .006, 0, 0)), c_(O - A(s * .02, 0, 0) - (rm - O) * A(0, .2, .2))], "ventr", (.05, 1.4), flip=s > 0, crease=40))
            grid(m, [c_(O), c_(B)], "ventb", (.20, 1.4), mat="dark", dens=.5, flip=s > 0); m.c.add("ventk", .4, .4, "ext", "dark", .4); fan(m, B, B.mean(0), (s, 0, 0), "ventk", "ext"); zc, yc = V.mean(0); h_ = np.ptp(V[:, 1]) * .47
            [grid(m, [[(s * (hull_x(y, zc) - d), y, zc - e) for y in np.linspace(yc - h_, yc + h_, 5)] for d, e in ((.02, .06), (.06, .02), (.17, -.02))], "ventv", (.2, .6), mat="metal", dens=.6, flip=fl) for fl in (False, True)]
            q = [np.array(p) * [s, 1, 1] for p in (HB[0], HB[1], HR[1], HR[0])]; nn = np.cross(q[1] - q[0], q[3] - q[0]); nn = nn / np.linalg.norm(nn); nn = nn * np.sign(nn[2])
            on = lambda u, v, d: (1 - v) * ((1 - u) * q[0] + u * q[1]) + v * ((1 - u) * q[3] + u * q[2]) + nn * d       # point on the glass, d - gap
            tube(m, [on(.52, .03, .004), on(.52, .07, .022), on(.36, .40, .020)], .008, 4, "wiper", "ext", "black", cap=True); tube(m, [on(.44, .18, .010), on(.28, .62, .010)], .009, 4, "wiperb", "ext", "black", cap=True)
            lathe(m, [(-.01, 0), (0, .03), (.05, .03), (.08, 0)], 6, "nav" + "LR"[s > 0], (s, 0, 0), (s * .99, 1.39, -9.80), mat="nav" + "LR"[s > 0], dens=1.2)
            hx = lambda y, d: s * (hull_x(y, -1.75) + d); tube(m, [(hx(1.02, -.012), 1.02, -1.6), (hx(1.05, .045), 1.05, -1.6), (hx(1.05, .045), 1.05, -1.9), (hx(1.02, -.012), 1.02, -1.9)], .011, 4, "hold")
        box(m, (0, ring(-2.6, [90], 1)[0, 1] + .04, -2.6), (.03, .10, .30), "ant2")
        box(m, (0, .15, -10.75), (.10, .03, .16), "skidp")
        for z, h in ((-5.2, .16), (-7.6, .16), (-9.2, .42)): box(m, (0, 1.24 - .31 * (1 if z > -6 else .78) - h / 2 + .13, z), (.02, h, .05), "ant")
        tube(m, [(0, 1.60, -4.0), (0, 2.0, -4.18)], .014, 4, "mast"); tube(m, [(0, 1.985, -4.17), (0, 2.03, -1.0 + .4)], .005, 3, "wire")
        for s in (-1,):      # tubular step, on the left only (none on the right in any photo); stays behind z 1.70, the nose gear brace ends at z 1.80
            hp = lambda y, z: (s * (hull_x(y, z) - .01), y, z); q = lambda y, z: (s * .90, y, z); tube(m, [hp(-.70, 1.66), q(-1.33, 1.68)], .013, 6, "stepr", cap=True); tube(m, [q(-1.33, 1.70), q(-1.33, 1.42)], .015, 6, "stepb", cap=True); tube(m, [q(-1.33, 1.43), hp(-.70, 1.44)], .013, 6, "stepr", cap=True)
            tube(m, [q(-1.33, 1.43), q(-1.20, 1.13), q(-1.08, 1.12), q(-1.06, 1.44)], .011, 5, "stepl", cap=True); tube(m, [q(-1.06, 1.435), hp(-.72, 1.36)], .011, 5, "stepl2", cap=True)
        for y in (.36, -.38): box(m, (-hull_x(y, DOOR[1]) - .012, y, DOOR[1] - .075), (.035, .055, .12), "dhinge", mat="skin")          # the real door is hinged at its rear edge and has no rail


# --- inside ----------------------------------------------------------
CS = [(-.76, FLOOR), (-.925, -.30), (-.955, .30), (-.875, .71), (-.70, CEIL)]


def wallx(y): return float(np.interp(y, [q for _, q in CS], [-x for x, _ in CS]))


def cabin(m, lv, lvo=None):
    lvo = lv if lvo is None else lvo      # skin LOD around the door
    cabin_(m, lv, lvo)


def cabin_(m, lv, lvo):
    st = [1.15, .88, .42, -.02, -.47, -1.21, -1.47, -1.91, -2.16, -2.62, -3.35]; R = []
    for z in st:
        k = 1 if z > -3 else .66; l = [(x * k, (y if z > -3 or y > .35 else .35 - (.35 - y) * .55 / (.35 - FLOOR)), z) for x, y in CS]          # the rear floor is higher: the wall is squeezed evenly, a cut at one height left a ledge that flickered
        R.append(l + [(-x, y, z) for x, y, z in l[::-1]])
    ln = lambda i, j: DOOR[1] < (st[i] + st[i + 1]) / 2 < DOOR[0] and j < 3
    al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(R[0]), axis=0), axis=1))])
    if lv: st_ = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10]; R = [R[i] for i in st_]; st = [st[i] for i in st_]
    half = Mesh(m.c); t = al / al[-1]; k = len(CS); L = [y for _, y in CS]
    for s in (-1, 1):
        sf = lambda z, y, s=s: (A(s * wallx(y), y, z), (1.15 - z) / 4.7, (lambda q: q if s < 0 else 1 - q)(float(np.interp(y, L, t[:k]))))
        pierced(half, R, [circle(z, y, 14 if lv == 0 else 8) for z, y in (PORT if s < 0 else PORT_R)], sf, st, -s, "cabin", (4.7, al[-1]), cols=(0, k) if s < 0 else (k, 2 * k), sheet="int", mat="cabin", dens=.9, s=[(1.15 - z) / 4.7 for z in st], t=t, crease=35, skip=lambda i, j, s=s: (j > k - 1 if s < 0 else j < k) or ln(i, j))
    a, b = half.g; m.g.append([np.concatenate([a[0], b[0]]), np.concatenate([a[1], b[1]]), np.concatenate([a[2], b[2] + len(a[0])]), *a[3:]])
    F = [[(-r[0][0] * -1, r[0][1], r[0][2]), (-r[0][0], r[0][1], r[0][2])] for r in R]
    grid(m, F, "cfloor", (4.7, 1.55), "int", "floor", .9, s=[(1.15 - z) / 4.7 for z in st], flip=True, crease=25)
    poly(m, R[0], "cfront", (0, 0, -1), "int", "bulk", .8); poly(m, R[-1], "crear", (0, 0, 1), "int", "bulk", .6)
    doorcorners(m, lvo, wallx, lambda z, y: (A(-wallx(y), y, z), (1.15 - z) / 4.7, float(np.interp(y, L, t[:k]))))
    # door reveals
    aa = [q for q in ALPHA[lvo] if -46 <= q <= 18.8]; yo = ring(DOOR[0], aa, -1)[:, 1]; yi = FLOOR + (yo - yo[0]) / (yo[-1] - yo[0]) * (.71 - FLOOR)
    for q in (-.30, .30): yi[1 + np.argmin(abs(yi[1:-1] - q))] = q      # bends of the cabin wall land on vertices
    o = [ring(z, aa, -1) for z in DOOR]; i = [[A(-wallx(y), y, z) for y in yi] for z in DOOR]
    for k, d in ((0, -1), (1, 1)):
        grid(m, [o[k], i[k]], "jamb", (.12, 1.45), "int", "metalint", .8, t=(yi - yi[0]) / (yi[-1] - yi[0]), flip=d < 0)
    grid(m, [[o[0][0], o[1][0]], [i[0][0], i[1][0]]], "sill", (.12, .95), "int", "metalint", .8); box(m, (-.765, FLOOR - .002, sum(DOOR) / 2), (.13, .030, DOOR[0] - DOOR[1] - .004), "tread", "int", "metalint", .8)      # sill: faces up, tread plate on top
    grid(m, [[o[0][-1], o[1][-1]], [i[0][-1], i[1][-1]]], "sillt", (.12, .95), "int", "metalint", .8, flip=True)
    for s, z0, z1, n in ((-1, 1.05, -1.02, 4), (1, 1.05, -2.15, 6)):
        n_ = "LR"[s > 0]; box(m, (s * .70, -.232, (z0 + z1) / 2), (.38, .046, z0 - z1), "bench" + n_, "int", "canvas", .7); box(m, (s * .905, -.045, (z0 + z1) / 2), (.030, .31, z0 - z1), "back" + n_, "int", "canvas", .6)      # closed boxes: visible from the end and from behind
        if lv == 0:
            for q in np.linspace(z0 - .08, z1 + .08, 3 if n == 4 else 4): box(m, (s * .54, -.445, q), (.03, .39, .03), "bleg", "int", "metalint", .5)


STICK = A(.47, .505, 1.58)                  # stick hinge on the floor; parts 8 (captain, left) and 9 (co-pilot)


def sticks(m, lv):
    """Control stick: separate part with its origin at the hinge, so in game it swings from the floor."""
    k = 7 if lv == 0 else 5
    for s, p in ((-1, 5), (1, 6)):
        if lv == 0: lathe(m, [(0, .085), (.02, .075), (.05, .040), (.085, .022), (.09, 0)], 8, "boot", (0, 1, 0), STICK * [s, 1, 1], "int", "leather")
        tube(m, [(0, .0, 0), (0, .30, .005), (0, .48, -.06), (0, .62, -.165)], .015, k, "cyc", "int", "black", part=p); tube(m, [(0, .60, -.150), (0, .67, -.190), (0, .745, -.215)], [.024, .027, .024], k, "cycg", "int", "black", part=p, cap=True)
        box(m, (0, .725, -.185), (.030, .022, .03), "cycb", "int", "metalint", .8, part=p)


STEP, DECK = 1.16, .905                    # the cockpit stands on the cabin ceiling: seats on a deck, legs in a well ahead of the cabin


def shell(m, lv, sh="int", pre="k", mats=("floor", "krear", "lining", "kside")):
    """Cockpit walls and floor. Nothing may be below the deck behind STEP: the cabin is there."""
    y, d = .50, DECK; f, r, l, k = mats; W = lambda s, i: A(s, 1, 1) * np.abs(HB[i])
    poly(m, [(-.80, y, STEP), (.80, y, STEP), (.80, y, 1.62), (.58, y, 2.12), (-.58, y, 2.12), (-.80, y, 1.62)], pre + "floor", (0, 1, 0), sh, f, .8)
    poly(m, [(-.82, d, .42), (.82, d, .42), (.82, d, STEP), (-.82, d, STEP)], pre + "deck", (0, 1, 0), sh, f, .8); poly(m, [(-.80, y, STEP), (.80, y, STEP), (.82, d, STEP), (-.82, d, STEP)], pre + "step", (0, 0, 1), sh, k, .7)
    rw = [(.835, .985, .43)] + [(-p[0], p[1] - .006, .43) for p in (roof_row(4)[:-1] if lv == 0 else [roof_row(4)[0], roof_row(4)[3] - A(0, .012, 0)])]          # up to the roof and canopy sides
    poly(m, [(-.82, d, .43), (.82, d, .43)] + rw + [(0, 2.05, .43)] + [(-a, b, q) for a, b, q in rw[::-1]], pre + "rear", (0, 0, 1), sh, r, .8)
    poly(m, [(-.70, y, 2.10), (.70, y, 2.10), (.44, 1.27, 2.08), (-.44, 1.27, 2.08)], pre + "front", (0, 0, -1), sh, l, .5, two=pre == "k")
    for s in (-1, 1):
        t = (STEP - HB[3][2]) / (HB[2][2] - HB[3][2]); q = W(s, 3) + (W(s, 2) - W(s, 3)) * t
        poly(m, [(s * .82, d, .42), (s * .82, d, STEP), q, W(s, 3), W(s, 4)], pre + "side3", (-s, 0, 0), sh, k, .8); poly(m, [(s * .80, y, STEP), (s * .76, y, 1.62), W(s, 2), q, (s * .82, d, STEP)], pre + "side", (-s, 0, 0), sh, k, .8)
        poly(m, [(s * .76, y, 1.62), (s * .55, y, 2.10)] + [W(s, k_) for k_ in (1, 2)], pre + "side2", (-s, 0, -.5), sh, l, .5)


def cockpit(m, lv=0):
    """Cockpit as seen from outside through the glass. The cockpit for the pilots themselves: pit.py."""
    shell(m, lv)
    for s in (-1, 1):
        x = s * .47; box(m, (x, .940, 1.15), (.44, .07, .46), "seatp", "int", "leather", .9); box(m, (x, 1.22, .87), (.43, .56, .09), "seatk", "int", "leather", .9, R=rot("x", -8))
        box(m, (x, .705, 1.30), (.36, .40, .05), "seatb", "int", "metalint", .6)
    R = rot("x", 12); BRD = ((.58, -.21), (.58, .03), (.47, .20), (-.47, .20), (-.58, .03), (-.58, -.21)); poly(m, [A(0, 1.13, 1.78) + R @ A(x, y, -.03) for x, y in BRD[::-1]], "panel", (0, 0, -1), "int", "panel", 1.7); poly(m, [A(0, 1.13, 1.78) + R @ A(x, y, -.029) for x, y in BRD], "panelb", (0, 0, 1), "int", "black", .3)          # the back of the board can be seen from outside, through the windshield
    grid(m, [[(k * .44, 1.343, 1.93), (k * .60, 1.343, 1.66), (k * .60, 1.378, 1.66), (k * .44, 1.378, 1.93), (k * .44, 1.343, 1.93)] for k in (-1, 1)], "glare", (1.42, .55), "int", "black", .7, t=[0, .44, .5, .94, 1], crease=30, flip=True)
    for k in (-1, 1):   # shelf from the panel visor to the glazing frame
        a, b, c_, g, h = A(0, 1.377, 1.93), A(k * .44, 1.377, 1.93), A(k * .60, 1.377, 1.66), A(k * .415, 1.245, 2.09), A(0, 1.305, 2.23); e = A(k * .79, .97, 1.61)
        poly(m, [a, b, g, h], "shelf", (0, 1, 0), "int", "black", .5); poly(m, [b, c_, e, g], "shelf2", (k * .3, 1, 0), "int", "black", .5)
    box(m, (0, .78, 1.66), (.26, .56, .26), "console", "int", "console", 1.4, faces="xXzY")
    box(m, (0, 2.003, 1.05), (.34, .06, .46), "over", "int", "over", 1.4, faces="xXyzZ")


# --- LOD --------------------------------------------------------------
LEVELS, WLEVELS = (0, MID, 1, FAR, 2), (0, 1, FAR, 2)          # what the LODs of the hull and of the wreck are built from: each step drops about half of the triangles. PR has no vehicle with more than five
SMALL = ("gask", "lidw", "hoodw", "net", "slat", "lring", "land", "vent", "hhead", "hdisc", "hleg", "gpipe", "hbp", "wiper_cap", "wiperb", "earlamp", "brktb", "brktl", "brktp", "brktc")          # left out at MID: too small to see from 30 m, or the texture shows the same place


def middle(c):
    """LOD1: outline, windows, cabin and gondola of LOD0. No hood windows and vents cut into the skin (painted there anyway), no parts of a few centimetres, simple wheels."""
    m = Mesh(c); b = Mesh(c); drum(m, 0, door=True, hood=True, cut="ports"); boom(m, 0); fin(m, 0); hood(m, 0); ears(m, 0); cabin(m, 0); ports(m, 0, wallx); cockpit(m, 0); gondola(m, 0); gear(m, 1)
    bits(b, 0); m.g += [g for g in b.g if g[3] != "body" and g[4] != "glass"]; m.g = [g for g in m.g if not g[3].startswith(SMALL)]; return m


CULL = ("ndome", "bar_cap", "bleg", "exh", "stepr_cap", "stepl_cap", "stepl2_cap", "nleg_cap", "nbr_cap", "sillbar", "sillbar_cap", "pitot_cap", "ledge_cap", "visor_cap", "wiper_cap", "collar", "ncol", "nfoot", "slatr", "brkt", "brktm", "brktl", "brktc", "ant", "ant2", "lring", "swash", "rod")          # not the gun stand: its near side is hidden from outside, but the gunner sees it


def spread(fn, items):
    """fn over the items in 8 forked processes; fn may be a closure."""
    global _FN
    _FN = fn; c = multiprocessing.get_context("fork")
    with c.Pool(8) as p: return p.map(_call, items, chunksize=4)


def _call(a): return _FN(a)


def buried(m):
    """Drop triangles of small parts that lie inside other parts. A point counts as hidden only if in every direction a face turned to the viewer stands in front of it: the game does not draw faces from behind."""
    st = [g for g in m.g if not np.any(g[5]) and g[4] != "glass"]; T = np.concatenate([g[0][g[2]] for g in st]); e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; fn = np.cross(e1, e2); ce = T.mean(1); ra = np.linalg.norm(T - ce[:, None], axis=2).max(1)
    g_ = np.arange(260) + .5; ph = np.arccos(1 - 2 * g_ / 260); th = np.pi * (1 + 5 ** .5) * g_; D = np.stack([np.cos(th) * np.sin(ph), np.cos(ph), np.sin(th) * np.sin(ph)], 1); W = np.array([[1, 1, 1], [.8, .1, .1], [.1, .8, .1], [.1, .1, .8]]) / np.array([[3], [1], [1], [1]]); cut = 0
    def free(p, d, b):
        """Directions from the point p in which nothing hides it."""
        s_, dn = p - T[b, 0], d @ fn[b].T
        with np.errstate(all="ignore"): t = -(s_ * fn[b]).sum(1) / dn; k = np.cross(d[:, None], s_[None]); U = (e2[b] * k).sum(2) / dn; V_ = -(e1[b] * k).sum(2) / dn
        return d[~((dn > 0) & (t > 1e-4) & (U >= 0) & (V_ >= 0) & (U + V_ <= 1)).any(1)]
    def job(a):
        g, F = a; keep = []
        for f in F:
            q = g[0][f]; n = np.cross(q[1] - q[0], q[2] - q[0]); n = n / np.linalg.norm(n); d = D[D @ n > .03]; vis = False
            for p in W @ q + n * .0015:
                b = np.linalg.norm(ce - p, axis=1) < ra + .7; e = free(p, d[::14], b)
                if not len(e): e = free(p, d, b)
                if len(e) and len(free(p, e, slice(None))): vis = True; break          # nearby parts first, the whole machine only for the directions they leave open
            keep.append(vis)
        return keep
    G = [g for g in st if g[3].split("@")[0] in CULL and len(g[2])]; J = [(g, g[2][i:i + 24]) for g in G for i in range(0, len(g[2]), 24)]; R = spread(job, J); it = iter(R)
    for g in G: keep = np.array(sum((next(it) for _ in range(0, len(g[2]), 24)), [])); cut += int((~keep).sum()); g[2] = g[2][keep]
    m.g = [g for g in m.g if len(g[2])]; return cut


def weld(m, names=("roofL", "roofR", "hside", "fair", "win"), lim=32, round_=("roof", "hside"), wide=75):
    """One normal where separately made sheets of the nose meet, so the light runs over the joint. At every point the sheets that bend less than lim degrees from each other share a normal; real edges stay sharp, and so do the flat panes of the canopy.
    The roof is round, so inside it (round_) every point gets one normal up to a bend of wide degrees."""
    cos = lambda a: math.cos(math.radians(a)); key = lambda P: [tuple(k) for k in np.round(P * 2000).astype(int)]; skin = {}
    for g in m.g:          # the hull and the sheets that follow its formula set the normal for their neighbours
        if g[3] == "body" and g[7] is not None: skin.update({k: n for k, n in zip(key(g[0]), g[7]) if n[0] == n[0]})
    G = [g for g in m.g if g[3].startswith(names) and g[4] == "ext" or g[3] == "roofin"]; at = {}
    for i, g in enumerate(G):
        K = key(g[0]); fn = np.cross(g[0][g[2][:, 1]] - g[0][g[2][:, 0]], g[0][g[2][:, 2]] - g[0][g[2][:, 0]])
        for f, n in zip(g[2], fn):
            for v in f: at.setdefault(K[v], {}).setdefault(i, []).append(n)
    N = {}
    for k, L in at.items():
        own = {i: np.sum(n, 0) for i, n in L.items()}; left = set(own)
        while left:          # chains of sheets that meet at a small angle
            q = [left.pop()]; c = list(q)
            while q:
                a = q.pop(); near = [b for b in left if norm(own[a]) @ norm(own[b]) > cos(12 if G[a][3][:3] == G[b][3][:3] == "win" else lim) or G[a][3].startswith(round_) and G[b][3].startswith(round_) and norm(own[a]) @ norm(own[b]) > cos(wide)]; left -= set(near); q += near; c += near
            u = norm(np.array([n for i in c for n in L[i]])); s = norm(sum(own[i] for i in c)); s = skin[k] if k in skin and skin[k] @ s > cos(lim) else s; soft = all(G[i][3].startswith(round_) for i in c)
            if (len(c) > 1 or k in skin or soft) and (u @ s).min() > cos(wide if soft else lim): N.update({(i, k): s for i in c})
    for i, g in enumerate(G):
        S = np.full((len(g[0]), 3), np.nan) if g[7] is None else np.array(g[7], float)
        for j, k in enumerate(key(g[0])):
            if (i, k) in N: S[j] = N[i, k]
        g[7] = S


def outside(c, lv):
    m = outside_(c, lv)
    if lv < 2: weld(m)
    return m


def outside_(c, lv):
    if lv == MID: return middle(c)
    m = Mesh(c)
    drum(m, lv, door=lv < 2, hood=lv < 2, cut=lv < 2); boom(m, lv); fin(m, lv); hood(m, lv); ears(m, lv)
    if lv < 2: bits(m, lv); cabin(m, lv); ports(m, lv, wallx); cockpit(m, lv)
    if lv == FAR: bits(m, 1)
    if lv == 0: sticks(m, 1)
    gondola(m, lv); gear(m, lv, merged=lv >= 2); return m


def inside(c, lv):
    m = Mesh(c)
    if lv == 0:      # pilots
        drum(m, 0, hood=True, zmin=.42); drum(m, 1, door=True, zmax=.42); boom(m, 2); fin(m, 2)      # the own fuselage is visible through the rear window
        cabin(m, 0, 1); ports(m, 0, wallx, out=False)      # everything the pilots cannot see is removed later, see cull.py
        hood(m, 0, inner=True); ears(m, 0); shell(m, 0, "pit", "p_k", ("pf", "pq", "pw", "pw")); pit.pilots(m, HB, HR, roof_row)
        n = Mesh(c); gear(n, 1, sides=20); m.g += n.g; bits(m, 1)
    else:            # passengers
        drum(m, 1, door=True, hood=True); cabin(m, 0, 1); ports(m, 0, wallx, out=False); gear(m, 1); hood(m, 2); boom(m, 2)
    return m


def crumple(P, k=1.):
    P = np.asarray(P, float); q = P * 2.3
    n = np.stack([np.sin(q[:, 1] * 2.1 + q[:, 2] * 3.3) + np.sin(q[:, 2] * 5.1), np.sin(q[:, 0] * 2.7 + q[:, 2] * 2.9) + np.sin(q[:, 2] * 6.3 + 1), np.sin(q[:, 0] * 3.1 + q[:, 1] * 3.7)], 1)
    return P + k * .035 * n


def wreckfn(P):
    P = crumple(P); z = P[:, 2]; o = P.copy()
    t = np.clip((-5. - z) / .5, 0, 1)                       # tail boom broken
    a, b = np.radians(21.) * t, np.radians(13.) * t; d = z + 5.
    y, zz = P[:, 1] - 1.25, d
    o[:, 1] = 1.25 + y * np.cos(a) + zz * np.sin(a); z1 = -y * np.sin(a) * -1 * 0 + zz * np.cos(a)
    o[:, 0] = P[:, 0] + z1 * np.sin(b); o[:, 2] = -5. + z1 * np.cos(b)
    sag = np.clip(P[:, 1] - 1.2, 0, 1) * (z > -4.3)          # roof sagged
    o[:, 1] -= .35 * sag; r = np.radians(7.); x, y = o[:, 0].copy(), o[:, 1].copy()
    o[:, 0] = x * np.cos(r) - y * np.sin(r); o[:, 1] = x * np.sin(r) + y * np.cos(r) - .54
    return o


def wreck(c, lv):
    m = Mesh(c); L = lv
    drum(m, L, door=lv < 2, hood=lv < 2, cut="ports" if lv < 2 else False); boom(m, L); fin(m, L); hood(m, L); gondola(m, L)
    for g in m.g: g[7] = None if g[3] == "body" else g[7]          # crumpled skin: normals come from the dents
    ears(m, L)
    if lv < 2: cabin(m, L); ports(m, L, wallx); cockpit(m, lv)
    if lv == 0: bits(m, 1)
    m.g = [g for g in m.g if g[4] != "glass"]
    for g in m.g: g[4] = "wreck" if g[4] == "ext" else "wreckint"
    m.g = [g for g in m.g if not g[3].startswith("skid")]
    m = m.moved(wreckfn)
    return m


# --- rotors ------------------------------------------------------------
R_MAIN, R_TAIL = 10.5, 1.8


def blade(m, lv, droop=0.):
    """Blade along +Z; rotation is clockwise from above - leading edge toward +X."""
    st = {0: [1.15, 1.45, 4.2, 7.3, 9.6, 10.5], 1: [1.15, 1.45, 5.8, 10.5], 2: [1.15, 5.8, 10.5], 3: [0, 1.45, 10.5]}[lv]
    n = {0: [(-.36, 0), (0, .028), (.12, .032), (.17, 0), (.12, -.026), (0, -.022)], 1: [(-.36, 0), (.08, .032), (.17, 0), (.08, -.026)], 2: [(-.36, 0), (.08, .032), (.17, 0), (.08, -.026)], 3: [(-.36, 0), (.17, 0)]}[lv]
    n = n + n[:1]; G = []
    for r in st:
        k = 1 if r > 1.2 else .35; tw = np.radians(4 - 5 * r / 10.5); y0 = -droop * (r / 10.5) ** 2
        G.append([(x * k * np.cos(tw) + y * np.sin(tw), y0 - -x * k * np.sin(tw) + y, r) for x, y in n])
    grid(m, G, "blade", (9.4, 1.15), dens=.52, mat="blade", s=[max(0, r - 1.15) / 9.35 for r in st], t=np.linspace(0, 1, len(n)), crease=40, flip=False)
    if lv < 3: q = np.array(G[-1][:-1]); disc(m, q, q.mean(0), "bladetip", (.1, .3), mat="bladetip", flip=True)
    if lv < 3:
        q = np.array(G[0][:-1]); disc(m, q, q.mean(0), "bladeroot", (.1, .2), mat="metal", flip=False)


def turned(m, n, ax):
    o = Mesh(m.c)
    for k in range(n):
        R = rot(ax, 360 / n * k); o.g += m.moved(lambda P: P @ R.T).g
    return o


def mainrotor(c, lv, blur=False):
    m = Mesh(c); b = Mesh(c)
    if not blur: blade(b, lv, .42)
    if lv < 3:
        sg = {0: 10, 1: 6, 2: 4}[lv]
        if lv < 2:
            # arm from the hub axis to the blade root without gaps, ends closed
            tube(b, [(0, .02, .05), (0, .02, .40)], .095, sg, "grip", cap=True); tube(b, [(0, .02, .36), (0, .015, .92)], [.082, .074], sg, "grip2", cap=True); tube(b, [(0, .015, .88), (0, -.005, 1.30)], [.060, .042], sg, "grip3", cap=True)
            box(b, (0, .02, .40), (.25, .17, .19), "hinge")
            if lv == 0:       # dampers with round covers, as in the photo
                lathe(b, [(-.03, .10), (.0, .135), (.05, .14), (.075, .11), (.085, 0)], 14, "dcap", (0, 1, 0), (0, .10, .42)); lathe(b, [(-.02, .085), (.05, .085), (.06, 0)], 10, "dcap2", (0, -1, 0), (0, -.05, .42))
                for z in (.58, .92): lathe(b, [(-.035, .06), (-.026, .094), (.026, .094), (.035, .06)], 10, "gcol", (0, 0, 1), (0, .015, z))
                box(b, (.12, .0, .74), (.18, .045, .07), "horn"); tube(b, [(.185, -.37, .30), (.185, .0, .74)], .013, 5, "rod2", cap=True); tube(b, [(.17, -.375, .10), (.185, -.37, .30)], .016, 5, "rod3", cap=True); tube(b, [(-.13, .075, .42), (-.08, .06, .10)], .032, 7, "damp", cap=True)
        else: tube(b, [(0, 0, .05), (0, 0, 1.25)], .06, 4, "grip2", cap=True)
    m.g += turned(b, 4, "y").g
    if lv < 2:
        sg = 14 if lv == 0 else 6
        lathe(m, [(-.44, 0), (-.43, .075), (-.17, .085), (-.15, .19), (.11, .19), (.14, .15), (.17, .145), (.175, 0)], sg, "hub", (0, 1, 0), (0, 0, 0))
        lathe(m, [(.165, .128), (.19, .128), (.20, .108), (.27, .112), (.33, .104), (.385, .080), (.425, .045), (.44, 0)] if lv == 0 else [(.165, .12), (.30, .11), (.40, .065), (.44, 0)], sg, "hubcap", (0, 1, 0), (0, 0, 0), mat="hubcap", dens=1.2)
        if lv == 0: lathe(m, [(-.41, .06), (-.40, .21), (-.35, .21), (-.34, .06)], sg, "swash", (0, 1, 0), (0, 0, 0))
    else: box(m, (0, -.1, 0), (.3, .5, .3), "hubfar")
    if lv == 2: lathe(m, [(.15, .11), (.32, .10), (.43, 0)], 5, "hubcap", (0, 1, 0), (0, 0, 0), mat="hubcap", dens=1.2)
    if blur: disk(m, R_MAIN, "y", 0, 16 if lv < 2 else 8, .28)
    return m


def disk(m, R, ax, half, n, cone):
    """Blurred rotor disc, both sides; the picture is half of mil_the_mi4_rotor_c."""
    a = np.arange(n) / n * 2 * np.pi; c, s = np.cos(a), np.sin(a); k = R * 1.01
    P = np.stack([k * s, np.full(n, cone), k * c], 1) if ax == "y" else np.stack([np.full(n, cone), k * s, k * c], 1)
    P = np.concatenate([P, [[0, 0, 0]] if ax == "y" else [[cone, 0, 0]]])
    ST = np.concatenate([np.stack([(half + .5 + .496 * s) / 2, .5 + .496 * c], 1), [[(half + .5) / 2, .5]]])
    F = [[i, (i + 1) % n, n] for i in range(n)]
    m.add(P, ST, F, "_disk", "disk", 0, 80); m.add(P, ST, F, "_disk", "disk", 0, 80, True)


def tailrotor(c, lv, blur=False):
    m = Mesh(c); b = Mesh(c)
    if not blur:
        st = [.16, .42, 1.15, 1.8] if lv == 0 else [.16, .5, 1.8] if lv == 1 else [0, .5, 1.8]; w = {0: .05, .16: .05, .42: .13, .5: .14, 1.15: .165, 1.8: .13}
        n = [(-.45, 0), (.1, .22), (.55, 0), (.1, -.22)] if lv < 2 else [(-.45, 0), (.55, 0)]; n = n + n[:1]
        G = [[(y * .16 * (1.2 - .5 * r / 1.8) + x * w[r] * 2 * .22, r, x * w[r] * 2) for x, y in n] for r in st]
        grid(b, G, "tblade", (1.66, .62), mat="tblade", s=[max(0, r - .16) / 1.64 for r in st], t=np.linspace(0, 1, len(n)), crease=40)
    if not blur and lv < 2: q = np.array(G[0][:-1]); disc(b, q, q.mean(0), "troot", (.05, .1), flip=False); q = np.array(G[-1][:-1]); disc(b, q, q.mean(0), "ttip", (.05, .1), flip=True)
    if lv < 2: tube(b, [(0, .02, 0), (0, .26, 0)], .045, 8 if lv == 0 else 4, "tgrip", cap=True)
    m.g += turned(b, 3, "x").g
    if lv < 2: lathe(m, [(-.10, 0), (-.09, .06), (-.08, .10), (.05, .10), (.08, .06), (.12, .0)], 10 if lv == 0 else 5, "thub", (1, 0, 0), (0, 0, 0))
    if blur: disk(m, R_TAIL, "x", 1, 12 if lv < 2 else 8, .02)
    return m
