"""Militia Mi-4: geometry. Metres, +Z forward, +X right, +Y up, origin under the main rotor hub.
Outline taken from the Mi-4 side silhouette (length with tail rotor 16.8 m, disc 21 m)."""
import math
import numpy as np
from meshlib import A, Mesh, Charts, norm, seen, SKIN
from prims import *
import pit

GROUND = -1.90
# z, top, bottom, half-width, height of the widest point, top/bottom exponent
T = np.array([
    [3.90, .02, .02, .001, .02, 2, 2], [3.84, .26, -.22, .24, .02, 2, 2], [3.69, .51, -.43, .47, .03, 2, 2], [3.41, .77, -.58, .67, .06, 2, 2],
    [3.13, .94, -.68, .79, .10, 2, 2.05], [2.85, 1.07, -.77, .87, .14, 2, 2.15], [2.50, 1.22, -.84, .93, .19, 2, 2.3], [2.16, 1.34, -.88, .97, .23, 2.05, 2.7],
    [1.64, 1.42, -.88, 1.0, .27, 2.1, 3.0], [.42, 1.50, -.88, 1.0, .30, 2.1, 3.0], [-1.21, 1.58, -.88, 1.0, .30, 2.1, 3.0], [-2.16, 1.62, -.88, 1.0, .30, 2.1, 3.0],
    [-2.66, 1.63, -.87, .99, .32, 2.1, 3.0], [-3.00, 1.63, -.80, .945, .37, 2.1, 2.7], [-3.29, 1.625, -.665, .875, .44, 2.05, 2.3], [-3.57, 1.62, -.485, .78, .54, 2, 2.15],
    [-3.85, 1.615, -.215, .665, .69, 2, 2.05], [-4.08, 1.61, .11, .56, .87, 2, 2], [-4.27, 1.60, .61, .49, 1.105, 2, 2]])
Z = T[:, 0]
DOOR = (-1.21, -2.16)                      # left door opening along z
CUT = 36                                   # angle above which the skin is cut for the canopy
HOOD = (2.16, .42)                         # cut-out for the cockpit canopy
PORT = [(.64, .33), (-.24, .33)]           # left side portholes (z, y); the third was in the removed door
PORT_R = [(.64, .33), (-.24, .33), (-1.69, .33)]
MAIN = A(1.88, -1.54, -1.31); NOSE = A(.765, -1.66, 2.70)
HUB = A(0, 2.52, 0); TAIL = A(.44, 2.50, -12.70)          # heights, length and the outline of the tail boom: solved from three side photos at once (104, nm02, Polish 511), the scale from the published 25.015 m overall and 3.82 m track
TYRE = [(-.07, 0), (-.09, .16), (-.075, .20), (-.11, .28), (-.07, .355), (.07, .355), (.11, .28), (.075, .20), (.09, .16), (.07, 0)]          # main wheel profile: along the axis, radius
FLOOR, CEIL = -.64, .90

MID, FAR, LAST = .5, 2.2, 2.9          # levels between the round numbers: MID - LOD0 without its smallest parts, FAR - level 2 with a rounder hull. Tests like `lv < 2` and `lv < 3` work for them as they are. LAST - FAR that is thinned out when the UV is ready (bake.py). Levels 2 to 4 are for collision meshes
ALPHA = {0: [-90, -72, -63, -54, -46, -37, -28, -19, -9, 0, 9, 18.8, 27, 36, 45, 54, 60, 66, 73, 81, 90], 1: [-90, -72, -63, -46, -28, -14, 0, 18.8, 27, 36, 45, 54, 73, 90], 2: [-90, -72, -63, -46, -28, 0, 27, 36, 54, 73, 90],
         3: [-90, -72, -63, -46, -28, 0, 27, 36, 54, 90], 4: [-90, -72, -63, -46, -28, 0, 27, 36, 54, 90]}          # every LOD has -63, -46, -28, 0, 27, 36 and 54: the UV is cut there (unwrap.py). -72 is the edge of the flat underside of the nose and of the opening above the gunner (plain)
STAT = {0: [3.9, 3.84, 3.78, 3.69, 3.61, 3.51, 3.41, 3.27, 3.13, 2.85, 2.60, 2.40, 2.30, 2.16, 1.9, 1.64, .88, .42, -.02, -.47, -.90, -1.34, -2.03, -2.42, -2.66, -2.85, -3.05, -3.25, -3.45, -3.65, -3.85, -3.98, -4.09, -4.18, -4.27], 1: [3.9, 3.84, 3.78, 3.69, 3.56, 3.41, 3.27, 3.13, 2.85, 2.40, 2.30, 2.16, 1.64, .88, .42, -.02, -.47, -.90, -1.34, -2.03, -2.66, -3.0, -3.29, -3.57, -3.85, -4.08, -4.27],
        2: [3.9, 3.69, 3.27, 2.85, 2.40, 2.30, 1.64, .42, -1.21, -2.66, -3.29, -3.85, -4.27], 3: [3.9, 3.69, 3.27, 2.85, 2.40, 2.30, 1.64, .42, -1.21, -2.66, -3.85, -4.27], 4: [3.9, 3.69, 3.27, 2.85, 2.40, 2.30, 1.64, .42, -1.21, -2.66, -3.85, -4.27]}          # 3.69, 3.27, 2.85, 2.30, 1.64, -2.66 and -3.85 are UV cuts too; 2.40 and 2.30 are the front of the gondola and the start of its corner panes; -1.34 and -2.03 are the ends of the round corners of the doorway



ALPHA[FAR] = [-90, -72, -63, -46, -28, -14, 0, 14, 27, 36, 54, 73, 90]; STAT[FAR] = [3.9, 3.84, 3.69, 3.41, 3.27, 2.85, 2.40, 2.30, 2.16, 1.64, .42, -1.21, -2.66, -3.0, -3.29, -3.57, -3.85, -4.08, -4.27]


def through(x, Y):
    """Smooth curve through the points without overshoot (Fritsch-Carlson slopes). x rises; -> function of one number."""
    x, Y = np.asarray(x, float), np.asarray(Y, float); Y = Y[:, None] if Y.ndim == 1 else Y; h = np.diff(x)[:, None]; d = np.diff(Y, axis=0) / h; m = np.zeros_like(Y); w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = d[1:] * d[:-1] > 0
    m[1:-1] = np.where(ok, (w1 + w2) / (w1 / np.where(ok, d[:-1], 1) + w2 / np.where(ok, d[1:], 1)), 0); m[0], m[-1] = d[0], d[-1]
    def f(q): q = float(np.clip(q, x[0], x[-1])); i = int(np.clip(np.searchsorted(x, q, "right") - 1, 0, len(x) - 2)); k = x[i + 1] - x[i]; t = (q - x[i]) / k; return (1 + 2 * t) * (1 - t) ** 2 * Y[i] + t * (1 - t) ** 2 * k * m[i] + t * t * (3 - 2 * t) * Y[i + 1] + t * t * (t - 1) * k * m[i + 1]
    return f


_T = through(-Z, T[:, 1:])
def sec(z): return list(_T(-z))


# --- underside of the nose ---
# Solved from eight photos of five machines at once (Krakow, 188, 228, 104, 107; two close ones of Vantaa), they agree within 1-4 cm: in front of the gondola the round hull is cut flat from below.
# The glass of the gondola stands in this step, so only a shallow tub hangs under the belly. On both sides of the glass the skin comes down from the flat to the belly like a cheek
GW, GX, GF, GS, GH = .395, .24, 2.40, 2.30, 1.64          # gondola: half width, half width of the front pane, front, start of the corner panes, rear end of the opening in the belly above the gunner
CHIN, HEAL = 3.61, .88          # where the flat underside starts, and where the section labels behind the opening are the plain angles again


def low(x, z):
    """Bottom of the round hull at the distance x from the axis."""
    _, bot, w, mid, _, nl = sec(z); return mid - (mid - bot) * max(1 - min(abs(x) / w, 1) ** nl, 0) ** (1 / nl)


def under(z):
    """Section labels -72 and -63 at z: their distances from the axis, and the height of the flat. -72: the edge of the flat, behind the glass the side wall of the gondola. -63: where the cheek meets the round hull."""
    _, bot, w, mid, _, nl = sec(z); std = lambda a, q: sec(q)[2] * math.cos(math.radians(a)) ** (2 / sec(q)[5]); flat = lambda q: float(np.interp(q, (GF, 2.85, 3.27, CHIN), (-.60, -.56, -.515, sec(CHIN)[1])))
    def edge(q): _, b, w_, m_, _, n = sec(q); return w_ * max(1 - ((m_ - flat(q)) / (m_ - b)) ** n, 0) ** (1 / n)          # here the flat cuts the round hull
    if z >= GF: return float(np.interp(z, (GF, 2.60, 2.85, 3.0, 3.13, 3.27, 3.41, CHIN), (GX, .30, .40, .44, .38, .30, .22, std(-72, CHIN)))), min(float(np.interp(z, (GF, 2.60, 2.85, 3.0, 3.1), (.42, .445, .50, .54, .60))), edge(z)) if z < 3.41 else float(np.interp(z, (3.41, CHIN), (edge(3.41), std(-63, CHIN)))), flat(z)
    return (GW if z >= GH else float(np.interp(z, (HEAL, GH), (std(-72, HEAL), GW)))), (std(-63, z) if z <= 2.16 else float(np.interp(z, (2.16, GS), (std(-63, 2.16), .47)))), None


def plain(z, al, side):
    """Section of the hull without the fairing of the rotor mast: the round hull, cut flat under the nose."""
    P = bare(z, al, side); al = np.asarray(al, float); j = al < -46
    if not HEAL < z < CHIN or not j.any(): return P
    if GS < z < GF: t = (z - GS) / (GF - GS); P[j] = plain(GS, al[j], side) * (1 - t) + plain(GF, al[j], side) * t; return P          # the step itself, inside the gondola
    c, r, y = under(z); a = al[j]; _, _, w, _, _, nl = sec(z); ang = lambda x: -math.degrees(math.acos(min(x / w, 1) ** (nl / 2))); Q = bare(z, np.interp(a, (-90, -72, -63, -46), (-90, ang(c), ang(r), -46)), 1)[:, :2]
    if y is not None: f = a < -63; Q[f] = np.stack([np.interp(a[f], (-90, -72, -63), v) for v in ((0, c, r), (max(y, low(0, z)), max(y, low(c, z)), low(r, z)))], 1)
    P[j, 0], P[j, 1] = side * Q[:, 0], Q[:, 1]; return P


def bare(z, al, side):
    """Section of the round hull."""
    top, bot, w, mid, nu, nl = sec(z); a = np.radians(np.asarray(al, float)); up = a >= 0
    n = np.where(up, nu, nl); c, s = np.abs(np.cos(a)) ** (2 / n), np.abs(np.sin(a)) ** (2 / n)
    return np.stack([side * w * c, np.where(up, mid + (top - mid) * s, mid - (mid - bot) * s), np.full(len(a), z)], 1)


# --- cockpit canopy: outline at the side and outline of the roof (left half) ---
# Its corners are solved from four photos at once (65, 104, 107 and the front view of the Mi-4AV), they agree within 1-5 cm. From the axis: half of the narrow flat pane in the middle, post, front pane, post, corner pane, door post, door, rear pane.
# Every pane is flat: the lines of its two posts lie in one plane
HB = [(0, 1.30, 2.122), (-.135, 1.30, 2.122), (-.420, 1.20, 2.090), (-.776, .93, 1.825), (-.829, .96, .905), (-.84, .99, .42), (-.80, 1.05, -.40), (-.60, 1.32, -1.15), (0, 1.56, -1.95)]
HR = [(0, 1.945, 1.781), (-.135, 1.945, 1.781), (-.403, 1.955, 1.695), (-.644, 1.95, 1.418), (-.680, 1.92, .905), (-.695, 1.915, .42), (-.61, 1.86, -.40), (-.40, 1.74, -1.15), (0, 1.60, -1.92)]
HC = [(0, 1.945, 1.781), (0, 1.945, 1.781), (0, 2.05, 1.690), (0, 2.11, 1.42), (0, 2.165, .905), (0, 2.145, .42), (0, 2.12, -.10), (0, 1.90, -1.15), (0, 1.60, -1.92)]
CK = 5          # the last corner of the canopy, its rear frame; behind it the points only bend the curves
ROOFT = (0, .17, .34, .55, .77, 1)          # points of the roof from its edge to the axis; the skin behind the canopy has its section angles ROOFA at the same places, so the two sheets share every vertex
ROOFA = (54, 60, 66, 73, 81, 90)
FRAME = .42          # rear frame of the canopy. Behind it the skin itself rises into the fairing of the rotor mast (photos 46-48: one sheet with hinged lids, no separate hump)
_crest = through([-.42, .10, .47, 1.0, 1.5, 1.9, 2.2, 2.66], [2.145, 2.125, 2.075, 1.970, 1.83, 1.725, 1.67, 1.63])          # its top line against -z, from the side photos


def _rise():
    """How far the fairing stands off the bare hull at full height, by section angle: against the frame of the canopy, and rounder further back. x outwards, y."""
    b, r, c = A(-HB[CK][0], HB[CK][1]), A(-HR[CK][0], HR[CK][1]), HC[CK][1]; at = lambda a: plain(FRAME, a, 1)[:, :2]; q = np.array([36, 45, *ROOFA], float); u = np.array(ROOFT) * np.pi / 2; g = np.linspace(36, 90, 217)
    front = np.concatenate([at([36.]), [(b + r) / 2], np.stack([r[0] * np.cos(u), r[1] + (c - r[1]) * np.sin(u) ** .8], 1)]); rear = np.concatenate([at([36.]), [(.762, 1.275), (.695, 1.545), (.635, 1.715), (.550, 1.870), (.405, 2.025), (.205, 2.122), (0, c)]])
    return g, *(np.array([through(q, k)(a) for a in g]) - at(g) for k in (front, rear))


_ra, _r0, _r1 = _rise()


def rise(z, al):
    """What the fairing adds to the bare section at z: x outwards, y."""
    k = 0 if z <= -2.66 else (float(_crest(-z)[0]) - sec(z)[0]) / (HC[CK][1] - sec(FRAME)[0]); q = np.clip((FRAME - z) / 1.4, 0, 1); q = q * q * (3 - 2 * q); d = _r0 * (1 - q) + _r1 * q; al = np.asarray(al, float); return max(k, 0) * np.stack([np.where(al > 36, np.interp(al, _ra, d[:, i]), 0) for i in (0, 1)], 1)


def _post():
    """Section angle at which the rear post of the canopy leaves the skin. With the round 36 degrees a wedge up to 17 mm wide stayed open between the post and the skin behind it."""
    b, r = HB[CK], HR[CK]; lo, hi = 28., 36.
    for _ in range(30): a = (lo + hi) / 2; p = plain(FRAME, [a], -1)[0]; lo, hi = (a, hi) if p[0] < b[0] + (r[0] - b[0]) * (p[1] - b[1]) / (r[1] - b[1]) else (lo, a)
    return (lo + hi) / 2


POST = _post()


def ring(z, al, side, rear=None):
    """Section points; side -1 left, +1 right. rear - on which side of the canopy frame the section belongs, needed only at z = FRAME itself."""
    P = plain(z, al, side)
    if (z < FRAME - 1e-6) if rear is None else rear: P[:, :2] += rise(min(z, FRAME), al) * [side, 1]
    return P


def fullring(z, al, rear=None):
    L = ring(z, al, -1, rear); return np.concatenate([L, ring(z, al, 1, rear)[::-1][1:]])


def hull_y(x, z):
    """Bottom of the skin at distance x from the axis."""
    r = ring(z, np.linspace(-90, 0, 91), 1); return float(np.interp(abs(x), r[:, 0], r[:, 1]))


def hull_n(p):
    """Normal of the upper half of the skin at its point p."""
    al = np.linspace(0, 89.5, 180); s = 1 if p[0] >= 0 else -1; i = int(np.clip(np.argmin(np.linalg.norm(ring(p[2], al, s) - p, axis=1)), 1, 178)); r = ring(p[2], al, s)
    n = np.cross(r[i + 1] - r[i - 1], ring(p[2] + .03, al, s)[i] - ring(p[2] - .03, al, s)[i]); n = n / np.linalg.norm(n); return n * (1 if n[1] > 0 else -1)


def hull_normals(P, ST, rear=None):
    """Normals of the smooth skin at vertices of the chart "body": patches around openings and coarse LODs then reflect like the whole hull. nan at both ends, where the skin closes. rear - for every vertex, whether it belongs to the skin behind the canopy."""
    o = np.full((len(P), 3), np.nan); t = np.asarray(ST, float)[:, 1]; al = np.interp(np.minimum(t, 1 - t) * 2 * _sv[-1], _sv, _al); sd = np.where(t < .5, -1, 1); C = {}
    def at(z, a, s, r):          # past -90 and 90 the section goes on along the other side
        if a > 90: a, s = 180 - a, -s
        if a < -90: a, s = -180 - a, -s
        k = (round(z, 5), round(a, 3), s, r)
        if k not in C: C[k] = ring(z, [a], s, r)[0]
        return C[k]
    for i, (p, a, s) in enumerate(zip(P, al, sd)):
        if not -4.2 < p[2] < 3.82 or a < -60 and GS - .2 < p[2] < 3.45: continue          # the edges of the flat underside stay sharp
        r = bool(p[2] < FRAME - 1e-4 if rear is None else rear[i]); lo, hi = p[2] - .02, p[2] + .02; lo, hi = (lo, min(hi, FRAME)) if r else (max(lo, FRAME), hi) if p[2] >= FRAME else (lo, hi)          # nothing is taken from the other side of the frame
        n = np.cross(at(p[2], a + 1.5, s, r) - at(p[2], a - 1.5, s, r), at(hi, a, s, r) - at(lo, a, s, r)) * s; o[i] = n / np.linalg.norm(n)
    return o


def hull_x(y, z):
    r = ring(z, np.linspace(-90, 90, 181), 1); r = r[int(np.argmin(r[:, 1])):]; return float(np.interp(y, r[:, 1], r[:, 0]))          # from the lowest point up: under the nose the flat middle lies higher than the cheeks


_za = np.linspace(3.9, -4.27, 400)
_su = np.concatenate([[0], np.cumsum(np.hypot(np.diff(_za), [abs(max(sec(a)[2] - sec(b)[2], sec(a)[0] - sec(b)[0], key=abs)) for a, b in zip(_za, _za[1:])]))])
_al = np.linspace(-90, 90, 181); _r = ring(-1., _al, -1)
_sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(_r, axis=0), axis=1))])
BODY = (_su[-1], 2 * _sv[-1])
_bl = np.array([np.linalg.norm(np.diff(ring(z, _al, -1), axis=0), axis=1).sum() for z in _za[::8]]); BEND = (_su[::8] / _su[-1], np.maximum(_bl / _bl.max(), .02)); BODY = (_su[-1], 2 * _bl.max())      # UV width along z: nose and stern taper
ub = lambda z: np.interp(-np.asarray(z), -_za, _su) / _su[-1]
vb = lambda al: np.concatenate([np.interp(al, _al, _sv) / _sv[-1] / 2, 1 - (np.interp(al, _al, _sv) / _sv[-1] / 2)[::-1][1:]])


HOLE, PN = .185, 16                        # porthole opening: radius and sides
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


def rail(z):
    """Height of the lower rail of the cockpit door (photos 104, 107, 228). The canopy and the hull are joined under it."""
    return .808 + .0375 * (np.asarray(z) - FRAME)


def belt(z):
    """Long joint along the side: in front of the rear frame of the canopy it runs under the rail of the door, behind it level on the hull, at the stern it rises to the axis of the tail boom and goes on along it."""
    z = np.asarray(z); t = np.clip((-2.66 - z) / 1.5, 0, 1); return np.where(z >= FRAME, rail(z), np.where(z > -4.258, .98 + .125 * t * t * (3 - 2 * t), np.interp(-z, [-q[0] for q in BOOM], [q[1] for q in BOOM])))


SPINE = .27          # half width of the strip along the top of the fairing, between the hinged lids of both sides


def lids(z):
    """Joints of the hinged lids on the fairing behind the canopy, heights at z: the lower one and the one between the two lids (measured on photos 46-48)."""
    q = -np.asarray(z); return np.interp(q, (-.42, 0, .5, 1., 1.5, 1.9), (1.170, 1.27, 1.39, 1.49, 1.58, 1.66)), np.interp(q, (-.42, 0, .5, 1.), (1.560, 1.60, 1.665, 1.72))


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
    return [circle(z, y, PN if lv == 0 else 8) for z, y in (PORT if s < 0 else PORT_R)] + ([vent(s)] if lv == 0 else [])


def on_hull(s):
    def f(z, y):
        R = ring(z, _al, -1); k = int(np.argmin(R[:, 1])); i = float(np.interp(y, R[k:, 1], np.arange(k, 181))); al = -90 + i; t = float(np.interp(al, _al, _sv) / _sv[-1] / 2); return A(s * hull_x(y, z), y, z), float(ub(z)), t if s < 0 else 1 - t
    return f


DOORY = (float(ring(DOOR[0], [-46.], -1)[0, 1]), float(ring(DOOR[0], [18.8], -1)[0, 1])); DOORT = float(ring(DOOR[1], [18.8], -1)[0, 1])          # the skin narrows to the tail, so the cut is higher at its rear edge than at the front one
DOORR = .13; assert abs(DOOR[0] - DOORR + 1.34) + abs(DOOR[1] + DOORR + 2.03) < 1e-9          # doorway: bottom and top of the cut in the skin, radius of the corners (photos of Vantaa: all four are rounded)


def doorline(d=0., n=6):
    """Outline of the doorway as (z, y), moved inward by d."""
    a, b = DOOR[0] - d, DOOR[1] + d; lo, hi = DOORY[0] + d, DOORY[1] - d; r = DOORR - d * .5; o = []
    for cz, cy, a0 in ((a - r, hi - r, 0), (b + r, hi - r, 90), (b + r, lo + r, 180), (a - r, lo + r, 270)): o += [(cz + r * np.cos(q), cy + r * np.sin(q)) for q in np.radians(a0 + np.linspace(0, 90, n))]
    o = np.array(o); o[:, 1] += (doortop(o[:, 0]) - DOORY[1]) * (o[:, 1] - DOORY[0]) / (DOORY[1] - DOORY[0]); return o


def doortop(z):
    """Upper edge of the doorway at z."""
    return DOORY[1] + (DOORT - DOORY[1]) * (DOOR[0] - z) / (DOOR[0] - DOOR[1])


def dooredge(lv):
    """Outline of the doorway from the lower front corner round to the lower rear one, as (z, y). It has points where the skin and the cabin wall bend."""
    n = 6 if lv == 0 else 3; a, b, c, d = np.split(doorline(0, n), 4); lo = DOORY[0]; f = lambda z: np.array([(z, lo + (q - FLOOR) / (.71 - FLOOR) * (doortop(z) - lo)) for q in ((-.41, -.30, -.05, .30, .45) if lv == 0 else (-.30, .30))]); return np.concatenate([d, f(DOOR[0]), a, b, f(DOOR[1])[::-1], c])


def doorpatch(g, G, al, st, lv):
    """Skin around the doorway, added to the group g on the vertices of its grid G: one patch that has the outline of the door for its lower edge. Every vertex is shared, so nothing opens at the round corners."""
    (a, b), c, d = doorcells(al, st), int(np.argmin(abs(al + 46))), int(np.argmin(abs(al - 27))); surf = on_hull(-1); Q = dooredge(lv); near = lambda z: int(np.argmin(abs(np.array(st) - z)))
    rim = [(i, c) for i in range(a, near(Q[0][0]) + 1)], [(i, c) for i in range(near(Q[-1][0]), b + 1)] + [(b, j) for j in range(c + 1, d + 1)] + [(i, d) for i in range(b - 1, a - 1, -1)] + [(a, j) for j in range(d - 1, c, -1)]
    V = [(G[i, j, 2], G[i, j, 1], G[i, j], (ub(st[i]), vb(al)[j])) for i, j in rim[0]] + [(*q, surf(*q)[0], surf(*q)[1:]) for q in Q[1:-1]] + [(G[i, j, 2], G[i, j, 1], G[i, j], (ub(st[i]), vb(al)[j])) for i, j in rim[1]]
    U, F = earcut([v[:2] for v in V]); P, S, F = relax(U, np.array([v[2] for v in V]), np.array([v[3] for v in V], float), F, surf); f = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])[:, 0] > 0; F = np.where(f[:, None], F[:, ::-1], F)
    g[2] = np.concatenate([g[2], F + len(g[0])]); g[0] = np.concatenate([g[0], P]); g[1] = np.concatenate([g[1], S])


def doorcells(al, st):
    """Rows of the grid just before and just behind the doorway."""
    return max(i for i, z in enumerate(st) if z > DOOR[0] + 1e-6), min(i for i, z in enumerate(st) if z < DOOR[1] - 1e-6)


def doorway(m, lv, cabin):
    """Reveal of the doorway, one closed strip from the skin to the cabin wall, and the corners of the wall, which is cut square. cabin(z, y) -> point and UV of the wall."""
    n = 6 if lv == 0 else 3; skin = on_hull(-1); lo, hi = DOORY; inner = lambda z, y: cabin(z, FLOOR + (y - lo) / (doortop(z) - lo) * (.71 - FLOOR)); A_ = np.split(doorline(0, n), 4)
    for (cz, cy), arc in zip(((DOOR[0], hi), (DOOR[1], DOORT), (DOOR[1], lo), (DOOR[0], lo)), A_):
        V = [inner(cz, cy)] + [inner(*q) for q in arc]; P = np.array([q[0] for q in V], float); F = np.array([[0, j, j + 1] for j in range(1, len(V) - 1)]); w = np.cross(P[F[:, 1]] - P[0], P[F[:, 2]] - P[0])[:, 0].sum(); m.add(P, np.array([q[1:] for q in V], float), F, "cabin", "int", 0, 40, w < 0)
    Q = dooredge(lv); Q = np.concatenate([Q, Q[:1]]); O, I = (np.array([f(*q)[0] for q in Q], float) for f in (skin, inner)); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))]); k = int(np.argmin(abs(Q[:, 0] - (DOOR[1] + DOORR)) + (Q[:, 1] < 0) * 9)); h = l[k]          # both halves of the strip lie on the same place of the texture
    grid(m, [O, I], "jamb", (.12, h), "int", "metalint", .8, t=np.where(l <= h, l / h, (l[-1] - l) / (l[-1] - h)), crease=50); away(m, (-.5, sum(DOORY) / 2, sum(DOOR) / 2)); g = m.g[-1]; g[2] = g[2][:, ::-1]


def porthole(m, surf, z, y, n, s, ring="pring"):
    """Rim and domed glass of a round window. surf(z, y) - point of the skin. Every row follows the skin, so on a curved side no gap opens between the rim, the skin and the glass."""
    a = np.arange(n + 1) / n * 2 * np.pi; at = lambda r, d: np.array([np.asarray(surf(z + r * np.cos(q), y + r * np.sin(q)), float) + A(s * d, 0, 0) for q in a])
    def out(): g = m.g[-1]; g[2] = g[2] if np.cross(g[0][g[2][:, 1]] - g[0][g[2][:, 0]], g[0][g[2][:, 2]] - g[0][g[2][:, 0]])[:, 0].sum() * s > 0 else g[2][:, ::-1]
    grid(m, [at(r, d) for d, r in ((-.02, .215), (.020, .205), (.006, .176))], ring, (.075, 1.08), mat="metal", dens=.8, crease=50); out()
    c = lambda k: np.stack([.5 + .48 * k * np.cos(a), .5 + .48 * k * np.sin(a)], 1); P = np.concatenate([at(HOLE, .012), at(HOLE * .66, .052), [np.asarray(surf(z, y), float) + A(s * .072, 0, 0)]]); k = n + 1; F = np.concatenate([[[j, k + j, k + j + 1], [j, k + j + 1, j + 1], [k + j, 2 * k, k + j + 1]] for j in range(n)]); m.add(P, np.concatenate([c(1), c(.66), [[.5, .5]]]), F, "_glass", "glass", 0, 80); out()          # one piece: from two the reflection broke along the ring between them


def ports(m, lv, wall, out=True):
    """Transparent portholes: glass, rim, reveal to the cabin wall. out=False - inside view."""
    n = PN if lv == 0 else 8
    for s in (-1, 1):
        for z, y in PORT if s < 0 else PORT_R:
            h = circle(z, y, n); O = np.array([on_hull(s)(*p)[0] for p in h]); I = np.array([[s * wall(p[1]), p[1], p[0]] for p in h]); c = lambda P: np.concatenate([P, P[:1]])
            grid(m, [c(O), c(I)], "pjamb", (.08, 1.2), "int", "metalint", .8, flip=s < 0, crease=60); o = A(s, 0, 0)
            if out and lv == 0:
                porthole(m, lambda *p: on_hull(s)(*p)[0], z, y, n, s, "pring" + "@rear" * (z < -1))          # the rear one on the right stands on a brown patch, the others on green
            else: fan(m, O, O.mean(0) + o * (.01 if out else 0), o if out else -o)


def pane(a, u, v):
    """Point of the canopy pane between the posts a and a + 1 on the left side: u back along the sill, v up."""
    q = [A(*p) for p in (HB[a], HB[a + 1], HR[a + 1], HR[a])]; return (1 - v) * ((1 - u) * q[0] + u * q[1]) + v * ((1 - u) * q[3] + u * q[2])


def outline(lv):
    """The line where the canopy comes out of the skin, left side: points under the windshield (the axis, the post beside the middle pane, two more on each pane, the next posts), and the section angles of the skin at the stations beside the door. The skin is cut exactly here, so it needs no strip between it and the glazing."""
    if lv not in _line:
        surf, L = on_top(-1), []
        for a, u in [(0, 0), (0, 1)] + [(a, u) for a in (1, 2) for u in ((.33, .66, 1) if lv == 0 or a == 1 else (1,))]:
            lo, hi = 0., .3
            for _ in range(24): v = (lo + hi) / 2; q = pane(a, u, v); lo, hi = (v, hi) if q[1] < surf(q[2], q[0])[0][1] else (lo, v)
            L.append(pane(a, u, (lo + hi) / 2))
        g = {}
        for z in STAT[lv]:
            if FRAME < z < 1.7:
                k = 3 if z > HB[4][2] else 4; n = norm(np.cross(A(*HB[k + 1]) - A(*HB[k]), A(*HR[k]) - A(*HB[k]))); n = n * -np.sign(n[0]); lo, hi = 30., 46.
                for _ in range(24): a = (lo + hi) / 2; lo, hi = (lo, a) if (plain(z, [a], -1)[0] - A(*HB[k])) @ n < 0 else (a, hi)
                g[z] = (lo + hi) / 2
        _line[lv] = np.array(L), g
    return _line[lv]


_line = {}


def feet(lv):
    """Lower edges of the five panes, left side, on the vertices of the skin: {pane: points from front to rear}. The panes end there, so nothing of them lies hidden under the skin, and the light runs on from the door to the skin."""
    L, g = outline(lv); o = {0: L[:2]}; b, d = A(*HB[4]), A(*HR[4]) - A(*HB[4]); D = [L[-1]] + [plain(z, [a], -1)[0] for z, a in sorted(g.items(), reverse=True)] + [ring(FRAME, [POST], -1, False)[0]]
    i = next(i for i, q in enumerate(D) if q[2] < b[2]); t = np.linalg.lstsq(np.stack([d, D[i - 1] - D[i]], 1), D[i - 1] - b, rcond=None)[0][1]; m = D[i - 1] + (D[i] - D[i - 1]) * t          # foot of the post behind the door: exactly on the edge of the skin, half a millimetre beside it sparkles
    o[1], o[2], o[3], o[4] = L[1:5], L[4:], np.array(D[:i] + [m]), np.array([m] + D[i:]); return o


def foot(g, G, al, st, lv):
    """Skin between the cut-out and the windshield, added to the group g of the hull on the vertices of its grid G."""
    L, _ = outline(lv); e, i0 = int(np.argmin(abs(al - CUT))), st.index(HOOD[0]); i1 = max(i for i, z in enumerate(st) if z > 1.6)
    for s in (-1, 1):
        surf = on_top(s); x = lambda j: abs(G[i0, j, 0]) if s < 0 else abs(G[i0, 2 * len(al) - 2 - j, 0]); at = lambda i, j: (i, j if s < 0 else 2 * len(al) - 2 - j); C = [q for q in L if q[2] < HOOD[0] - .01]
        j0 = max((j for j in range(e, len(al)) if x(j) <= abs(C[0][0]) + 1e-6), key=x); rim = [at(i0, j) for j in range(j0, e, -1)] + [at(i, e) for i in range(i0, i1 + 1)]; Q = [surf(q[2], abs(q[0]) * s) for q in C[::-1]]
        U, F = earcut([(G[i, j, 2], G[i, j, 0]) for i, j in rim] + [(q[0][2], q[0][0]) for q in Q]); w = 2 * len(al) - 1; n = len(rim); own = np.array([i * w + j for i, j in rim]); P = np.array([G[i, j] for i, j in rim] + [q[0] for q in Q]); S = np.concatenate([g[1][own], np.array([q[1:] for q in Q])])
        P, S, F = relax(U, P, S, F, surf); f = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])[:, 1] < 0; F = np.where(f[:, None], F[:, ::-1], F); g[2] = np.concatenate([g[2], F + len(g[0])]); g[0] = np.concatenate([g[0], P]); g[1] = np.concatenate([g[1], S])


def cheek(g):
    """Where the cheek ends at the glass its lower edge turns by 64 degrees within ten centimetres. One more point rounds it, so the turn is shared out over four edges (42 degrees each)."""
    for s in (-1, 1):
        q = np.array([ring(z, [a], s)[0] for z, a in ((GF, -72), (GF, -63), (GS, -63), (GS, -72))]); d = np.linalg.norm(g[0][:, None] - q, axis=2); n = np.where(d.min(1) < 1e-6, d.argmin(1), -1); j = np.where((n[g[2]] >= 0).all(1))[0]          # the corners are looked up through the two triangles: each half of the skin also carries unused points of the other one
        if len(j) != 2: continue
        k = [next(int(v) for v in g[2][j].ravel() if n[v] == i) for i in range(4)]
        c, uv = A(s * .41, -.79, 2.335), g[1][k]; F = np.array([[k[i], k[(i + 1) % 4], len(g[0])] for i in range(4)]); T_ = g[0][g[2][j[0]]]; o = np.cross(T_[1] - T_[0], T_[2] - T_[0]); g[0] = np.concatenate([g[0], [c]]); g[1] = np.concatenate([g[1], [[ub(c[2]), uv[0, 1] + (uv[1, 1] - uv[0, 1]) * .61]]])
        T_ = g[0][F]; N = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]).sum(0); g[2] = np.concatenate([np.delete(g[2], j, 0), F if N @ o > 0 else F[:, ::-1]])


def barrel(m, lv, door=False, hood=False, zmin=None, zmax=None, cut=False):
    m.c.add("body", *BODY, "ext", "skin", 1.); m.c.d["body"]["bend"] = BEND
    al = np.array(ALPHA[lv], float); st = [z for z in STAT[lv] if (zmin is None or z >= zmin - 1e-6) and (zmax is None or z <= zmax + 1e-6)]; k = len(al); f = st.index(FRAME); st = st[:f + 1] + st[f:] if 0 < f < len(st) - 1 else st; rear = np.arange(len(st)) > (f if f else -1)          # two rows at the frame of the canopy: the end of the front skin and the start of the fairing

    hole = doorcells(al, st) if door else None; well = lv < 2 or lv == FAR          # the belly is open above the gunner; the collision meshes stay closed
    def skip(i, j):
        zc = (st[i] + st[i + 1]) / 2
        if st[i] == st[i + 1]: return True
        left = j < k - 1; a = (al[j] + al[j + 1]) / 2 if left else (al[2 * k - 2 - j] + al[2 * k - 3 - j]) / 2
        if door and left and hole[0] <= i < hole[1] and -46 < a < 27 or well and GH < zc < GF and a < -72: return True
        if lv >= 2: return FRAME < zc < 1.64 and a > CUT          # distant skin under the canopy is never seen
        return hood and HOOD[1] < zc < HOOD[0] and a > CUT
    turn = outline(lv)[1] if hood and lv < 2 else {}; AL = [np.where(al == CUT, POST if z == FRAME and q else turn.get(z, CUT), al) for z, q in zip(st, rear)]          # beside the door the edge of the cut-out follows the sill, and behind the rear post it starts on the line of the post
    kw = dict(mat="skin", skip=skip, s=ub(st), t=np.array([vb(q) for q in AL]), crease=40 if lv < 3 else 70, flip=True); G = np.array([fullring(z, a, q) for z, a, q in zip(st, AL, rear)])
    if 0 < f < len(st) - 1:          # the front row at the frame passes through the point where the skin behind the post begins, so there is no step between the two
        c = int(np.argmin(abs(al - CUT)))
        for j, i in ((c, c - 1), (2 * k - 2 - c, 2 * k - 1 - c)): a, b = G[f, i], G[f + 1, j]; G[f, j] = a + (b - a) * (G[f, j, 1] - a[1]) / (b[1] - a[1])
    behind = lambda P: np.concatenate([np.repeat(rear, 2 * k - 1), P[len(st) * (2 * k - 1):, 2] < FRAME])
    if lv < 3 and st[-1] < -4.2: disc(m, G[-1][:-1], G[-1].mean(0), "tailcap", (.7, .7), mat="skin", dens=.3, flip=False)      # end cap at the tail boom
    if not cut:
        grid(m, G, "body", BODY, **kw); g = m.g[-1]
        if door: doorpatch(g, G, al, st, lv)
        if turn: foot(g, G, al, st, lv)
        if lv == 0: cheek(g)
        g[7] = hull_normals(g[0], g[1], behind(g[0])); return
    n = len(m.g); H = {s: openings(lv, s)[:None if cut is True else len(PORT if s < 0 else PORT_R)] for s in (-1, 1)}; half = Mesh(m.c)
    for s in (-1, 1):      # each side separately, then one group: shared normals on the axis
        c = (0, k) if s < 0 else (k - 1, 2 * k - 1); o = kw["skip"]; e = int(np.argmin(abs(al - CUT))); ar = [(int(np.argmin(abs(np.array(st) - HOODZ[1]))), int(np.argmin(abs(np.array(st) - HOODZ[0]))), *((e, k - 1) if s < 0 else (k - 1, 2 * k - 2 - e)), hoodholes(s), (2, 0), on_top(s), A(0, 1, 0))] if cut is True and lv == 0 else []
        pierced(half, G, H[s], on_hull(s), st, s, "body", BODY, cols=c, areas=ar, **{**kw, "skip": lambda i, j, s=s: (j < k - 1) != (s < 0) or skip(i, j)})
    a, b = half.g; m.g.append([np.concatenate([a[0], b[0]]), np.concatenate([a[1], b[1]]), np.concatenate([a[2], b[2] + len(a[0])]), *a[3:]]); g = m.g[-1]; q = np.concatenate([behind(a[0]), behind(b[0])])
    if door: doorpatch(g, G, al, st, lv); q = np.concatenate([q, np.ones(len(g[0]) - len(q), bool)])
    if turn: foot(g, G, al, st, lv)
    if lv == 0: cheek(g)
    g[7] = hull_normals(g[0], g[1], np.concatenate([q, np.zeros(len(g[0]) - len(q), bool)]))          # the patch under the windshield lies in front of the frame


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



# Tail boom: z, axis, half-width, half-height. A plain cone up to -10.8, then the blunt heel under the fin (photos 13, 14)
BOOM = [(-4.258, 1.105, .4885, .4935), (-7.4, 1.083, .366, .370), (-10.8, 1.060, .238, .240), (-11.35, 1.055, .208, .222), (-11.62, 1.052, .176, .186), (-11.80, 1.048, .128, .134), (-11.90, 1.045, .072, .075), (-11.93, 1.045, .001, .001)]
JOIN = -4.27           # where the boom meets the hull
BOOMX = (-4.18, 7.80)          # where the UV of the boom starts and how long it is


def boom(m, lv, rows=()):
    """rows - more sections along the boom, for the dents of the wreck."""
    n = {0: 18, 1: 12, FAR: 10, 2: 8, 3: 8, 4: 4}[lv]; b = [BOOM[i] for i in {0: range(8), 1: (0, 1, 2, 3, 5, 7), FAR: (0, 2, 4, 7), 2: (0, 2, 4, 7), 3: (0, 2, 7), 4: (0, 2, 5)}[lv]]
    if len(rows): q = np.array(BOOM)[::-1]; b = sorted(b + [(z, *(np.interp(z, q[:, 0], q[:, j]) for j in (1, 2, 3))) for z in rows], key=lambda s: -s[0])
    a = np.linspace(0, 2 * np.pi, n + 1) - np.pi / 2
    G = [np.stack([-rx * np.cos(a), y + ry * np.sin(a), np.full(n + 1, z)], 1) for z, y, rx, ry in b[1:]]
    grid(m, G, "boom", (BOOMX[1], 3.05), dens=.95, s=[(BOOMX[0] - q[0]) / BOOMX[1] for q in b[1:]], crease=60 if lv < 3 else 80, flip=True)
    # The first ring is the end of the hull itself, point for point. Two rings with different corners always left a step or a slit here, whichever of them was the larger
    e = np.concatenate([g[0] for g in m.g if g[3] == "body"]); e = e[e[:, 2] < JOIN + 1e-4]; _, y, rx, ry = b[0]; u = (np.arctan2((e[:, 1] - y) / ry, -e[:, 0] / rx) + np.pi / 2) % (2 * np.pi) / (2 * np.pi); u = np.where(u > 1 - 1e-6, 0, u); o = np.argsort(u); e, u = e[o], u[o]; k = np.concatenate([[True], np.diff(u) > 1e-5]); e, u = e[k], u[k]; assert u[0] < 1e-6, "the hull has no point at the bottom of its end"
    e, u, w = np.concatenate([e, e[:1]]), np.append(u, 1.), np.linspace(0, 1, n + 1); g = m.g[-1]; h = len(g[0]); F = []; i = j = 0
    while i < len(e) - 1 or j < n:          # triangles between the two rings, always from the side that lags behind; nothing crosses the top, where the UV is cut
        p, q = (u[i] + u[i + 1]) / 2 if i < len(e) - 1 else 9, (w[j] + w[j + 1]) / 2 if j < n else 9
        if i < len(e) - 1 and abs(w[j] - .5) < 1e-6 and u[i] < .5 - 1e-6: p = -1
        elif j < n and abs(u[i] - .5) < 1e-6 and w[j] < .5 - 1e-6: p = 9; q = -1
        if p <= q: F.append([h + i, j, h + i + 1]); i += 1
        else: F.append([h + i, j, j + 1]); j += 1
    g[0], g[1], g[2] = np.concatenate([g[0], e]), np.concatenate([g[1], np.stack([np.full(len(u), (BOOMX[0] - JOIN) / BOOMX[1]), u], 1)]), np.concatenate([np.array(F), g[2]]); t = g[0][g[2][:len(F)]]; c = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); back = (c[:, :2] * (t.mean(1)[:, :2] - [0, y])).sum(1) < 0; g[2][:len(F)][back] = g[2][:len(F)][back][:, ::-1]


def foil(c, le, te, th, n=8, ax="x"):
    """Streamlined section: c - (y), edges along z, thickness along x."""
    t = np.linspace(0, 2 * np.pi, n + 1); z = (le + te) / 2 + (le - te) / 2 * np.cos(t); x = th / 2 * np.sin(t) * (.88 + .12 * np.cos(t)) / .9
    return np.stack([x, np.full(n + 1, c), z], 1)


FIN = [(1.08, -10.62, -11.84, .29), (1.32, -10.97, -11.88, .28), (1.62, -11.33, -12.09, .265), (2.00, -11.79, -12.41, .245), (2.40, -12.30, -12.70, .230), (2.48, -12.44, -12.76, .19)]          # y, front edge, rear edge, thickness. The real one is an oval beam, not a thin fin (photos 18, 57)
STAB = ((.20, -9.30, -10.10, .085, 1.09), (1.10, -9.72, -10.08, .040, 1.09))          # stabilizer: x, front edge, rear edge, thickness, y


def dome(m, rings, c, chart, size, mat="metal", dens=1.):
    """Closed cap: rings of equal length, from the edge inwards, and the middle point; on the texture it is one round piece."""
    n = len(rings[0]); R = np.array(rings, float); l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=2).mean(1)), [0]]); l[-1] = l[-2] + np.linalg.norm(R[-1] - c, axis=1).mean(); k = 1 - l / l[-1]; a = np.arange(n) / n * 2 * np.pi; m.c.add(chart, *size, "ext", mat, dens)
    F = [f for i in range(len(R) - 1) for j in range(n) for f in ([i * n + j, i * n + (j + 1) % n, (i + 1) * n + j], [i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j])] + [[(len(R) - 1) * n + j, (len(R) - 1) * n + (j + 1) % n, len(R) * n] for j in range(n)]
    m.add(np.concatenate([R.reshape(-1, 3), [c]]), np.concatenate([np.stack([.5 + .5 * q * np.sin(a), .5 + .5 * q * np.cos(a)], 1) for q in k[:-1]] + [[[.5, .5]]]), F, chart, "ext", 0, 60)


def fin(m, lv):
    n = {0: 16, 1: 8, FAR: 8, 2: 6, 3: 4, 4: 4}[lv]; st = [FIN[i] for i in ((0, 1, 2, 3, 4, 5) if lv < 2 else (0, 2, 5) if lv < 3 else (0, 5))]
    G = np.array([foil(*s, n) for s in st]); grid(m, G, "fin", (2.4, 2.4), s=[(s[0] - 1.08) / 1.40 for s in st], flip=True, crease=50)
    top = [foil(*s, n)[:-1] for s in ((FIN[-1], (2.525, -12.525, -12.785, .172), (2.56, -12.62, -12.80, .115)) if lv == 0 else (FIN[-1],))]; dome(m, top, top[-1].mean(0) + [0, .012, 0], "fincap", (.21, .34), mat="skin", dens=1.); facing_out(m, (0, 1, 0))          # rounded into the gearbox; its front part shows beside it
    y, z = TAIL[1:]          # gearbox of the tail rotor: a rounded elbow on top of the fin and a long cone to the hub (photos 18, 58)
    if lv < 2: lathe(m, [(-.170, 0), (-.160, .062), (-.128, .112), (-.070, .143), (.050, .148), (.105, .135), (.130, .116), (.330, .066), (.375, .064), (.375, 0)] if lv == 0 else [(-.17, 0), (-.12, .115), (.05, .148), (.13, .116), (.375, .064), (.375, 0)], 14 if lv == 0 else 7, "tgear", (1, 0, 0), (0, y, z), mat="skin", crease=40)
    elif lv < 3: lathe(m, [(-.17, 0), (-.05, .14), (.12, .12), (.40, .06), (.40, 0)], 5, "tgear", (1, 0, 0), (0, y, z), mat="skin")          # carries the tail rotor
    for s in (-1, 1):
        if lv < 3:
            k = 6 if lv < 2 else 4; t = np.linspace(0, 2 * np.pi, k + 1); R = []
            for x, zl, zt, th, y in STAB: R.append(np.stack([np.full(k + 1, s * x), y + th / 2 * np.sin(t), (zl + zt) / 2 + (zl - zt) / 2 * np.cos(t)], 1))
            grid(m, R, "stabL", (.95, 1.65), flip=s < 0, crease=50)
            q = R[1][:-1]; disc(m, q, q.mean(0), "stabtip", (.05, .3), flip=s > 0)
        else: poly(m, [(s * x, q[4], z) for q in STAB for x, z in ([(q[0], q[1]), (q[0], q[2])] if q is STAB[0] else [(q[0], q[2]), (q[0], q[1])])], "stabflat", (0, 1, 0), two=True)


BAND = .044          # width of the flat riveted band along the foot of the windshield
WIN = {0: (.07, .03, .06, .03), 1: (.07, .03, .06, .03), 2: (.08, .05, .07, .03), 3: (.10, .05, .08, .06), 4: (.12, .06, .08, .06)}          # frame of a distant window: bottom, right, top, left


def curve(Q, k):
    """Point on a smooth curve through Q (Catmull-Rom), k - fractional index."""
    i = int(min(k, len(Q) - 2)); t = k - i; g = lambda j: A(*Q[min(max(j, 0), len(Q) - 1)])
    if t < 1e-9: return g(i)
    a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2); return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)


def on_panes(lv, h):
    """Points on the panes, h above the line where they meet the skin: left side, from the axis to the post before the door."""
    at = [(0, 0.), (0, 1.)] + [(a, u) for a in (1, 2) for u in ((.33, .66, 1.) if lv == 0 or a == 1 else (1.,))]; post = [norm(A(*r) - A(*b)) for b, r in zip(HB, HR)]; return [p + norm(post[a] * (1 - u) + post[a + 1] * u) * h for p, (a, u) in zip(outline(lv)[0], at)]


def roof_row(k):
    """Roof cross arc from the side to the axis: steep edge, flat middle."""
    r, c = curve(HR, k), curve(HC, k); return [np.array([r[0] * np.cos(t * np.pi / 2), r[1] + (c[1] - r[1]) * np.sin(t * np.pi / 2) ** .8, r[2] + (c[2] - r[2]) * t]) for t in ROOFT]


def roof_y(z):
    """Height of the canopy roof on the axis."""
    q = np.array([curve(HC, k) for k in np.linspace(1, CK, 81)]); return float(np.interp(-z, -q[:, 2], q[:, 1]))


def glazing(a):
    """Outline of the glass in the front pane a (0 in the middle), in fractions of the pane: 4 mm clear of the band and of the straps, the corners round, large ones at the foot of the corner pane (photos 65, 104, 107, 228)."""
    L = outline(0)[0]; p = lambda u, v: pane(a, u, v) if a else pane(0, 1, v) * A(1 - 2 * u, 1, 1) * A(-1, 1, 1); H = lambda u: np.linalg.norm(p(u, 1) - p(u, 0)); W = lambda v: np.linalg.norm(p(1, v) - p(0, v)); U = (0, .33, .66, 1); foot = [L[1][1]] * 2 if a == 0 else [q[1] for q in L[3 * a - 2:3 * a + 2]]; U = (0, 1) if a == 0 else U
    v = [(y - p(u, 0)[1]) / (p(u, 1)[1] - p(u, 0)[1]) for u, y in zip(U, foot)]; low = lambda u: float(np.interp(u, U, v)) + (BAND / np.cos(np.arctan2(abs(foot[0] - foot[-1]), W(0))) + .004) / H(u); e = lambda v: .028 / W(v); top = 1 - .032 / H(.5)
    q = [(e(0), low(e(0)))] + [(u, low(u)) for u in U[1:-1]] + [(1 - e(0), low(1 - e(0))), (1 - e(1), top), (e(1), top)]; r = [.02] + [0] * (len(U) - 2) + [.02, .02, .02]
    if a == 2: r[0], r[3] = .05, .09
    S_ = np.array([(W(0) + W(1)) / 2, H(.5)]); o = []
    for i, c in enumerate(np.array(q) * S_):
        if not r[i]: o.append(c); continue
        x, y = (norm(np.append(np.array(q[k % len(q)]) * S_ - c, 0))[:2] for k in (i - 1, i + 1)); t = r[i] * .75; n = 4 if r[i] > .06 else 3 if r[i] > .03 else 2; o += [c + (1 - k) ** 2 * x * t + k * k * y * t for k in np.linspace(0, 1, n)]
    return np.array(o) / S_


def roof_rows():
    """Rows of the finest roof, also halfway between the corners of the canopy. The window frames are straight between the corners, so the first strip of the roof is straight there too and it only becomes round further in: a round roof on a straight edge hung over the frame in the middle and sank under it at the corners."""
    kf = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5]; R = {k: np.array(roof_row(k)) for k in kf}; w = np.clip((np.array(ROOFT) - ROOFT[1]) / .6, 0, 1)[:, None]
    for k in kf:
        if k % 1: R[k] = (R[k - .5] + R[k + .5]) / 2 * (1 - w) + R[k] * w
    return kf, [R[k] for k in kf]


def nose_z(x, y):
    """Z of the nose skin at point (x, y)."""
    a, b = 2.6, 3.9
    for _ in range(30):
        z = (a + b) / 2; top, bot, w, mid, nu, nl = sec(z); q = (abs(x) / w) ** nu + (abs(y - mid) / max((top - mid) if y > mid else (mid - bot), 1e-6)) ** nu
        if q < 1: a = z
        else: b = z
    return a


DOORWIN = [[(.85, .43), (.55, .43), (.38, .455), (.255, .55), (.215, .66), (.265, .875), (.845, .875)], [(.225, .115), (.18, .18), (.25, .30), (.37, .355), (.80, .352), (.90, .33), (.87, .25)]]      # sliding door, solved from photos 104 and 107: upper window and lower wedge
REARWIN = [[(.09, .44), (.09, .895), (.74, .895), (.80, .84), (.80, .57), (.70, .52)]]      # behind the door


def strap(m, P, ea, eb, na, nb, w, chart, lip=.007, end=None):
    """Flat riveted strap over an edge between two sheets: a flat face and a narrow slope down to each of them. P - points along the edge, ea, eb - along the sheets away from it, na, nb - normals of the sheets, end - where the strap goes down behind the last point.
    The face lies 4 mm over the edge, so the sharper the edge, the higher its sides stand over the sheets."""
    P = np.asarray(P, float); row = lambda v: np.broadcast_to(np.asarray(v, float), P.shape); ea, eb, na, nb = map(row, (ea, eb, na, nb))
    half = np.arccos(np.clip((na * nb).sum(1), -1, 1)) / 2; h = ((.004 + (w - lip) * np.sin(half)) / np.cos(half))[:, None]
    if end is not None: P = np.concatenate([P, [end]]); ea, eb, na, nb = (np.concatenate([v, v[-1:]]) for v in (ea, eb, na, nb)); h = np.concatenate([h, [[-.002]]])
    G = [np.stack(q) for q in zip(P + ea * w - na * .001, P + ea * (w - lip) + na * h, P + eb * (w - lip) + nb * h, P + eb * w - nb * .001)]; grid(m, G, chart, (np.linalg.norm(np.diff(P, axis=0), axis=1).sum(), 2 * w), mat="skin", dens=2., crease=25)          # narrow and with screws, so it gets twice the usual density


over = lambda q: np.linalg.lstsq(np.array(q), np.ones(len(q)), rcond=.05)[0]          # vector that rises by one over each of the planes with these normals


def brim(m, hb, hr, rows, N, tail, w=.028, h=.011, lips=(.014, .008), dip=.003):
    """Strap over the edge between the roof and the panes, from the axis to the rear frame. At a corner its points stand on the lines where two panes and two strips of the roof meet and rise by the same height over all of them; laid along an averaged direction instead, it hung in the air on one side of a corner and sank on the other. rows - lines over the roof that start at the corners, N - normals of the panes, tail - where it goes down to the skin behind. lips - width of the slopes to the panes and to the roof: the lower one is wide, a steep face that looks down is a black line in the game."""
    def foot(q):          # point of the row at the width of the strap from the edge
        r = np.linalg.norm(q - q[0], axis=1); j = min(int(np.searchsorted(r, w)), len(q) - 1); return q[j - 1] + (q[j] - q[j - 1]) * (w - r[j - 1]) / (r[j] - r[j - 1])
    flat = A(-1, 1, 1); e = [norm(b - a) for a, b in zip(hr, hr[1:])]; up = [foot(q) for q in rows]; T = [norm(np.cross(q, (up[i] - hr[i]) + (up[i + 1] - hr[i + 1]))) for i, q in enumerate(e)]; T = [t * np.sign(t[1]) for t in T]
    near = lambda q, k: [q[0] * flat, q[0]] if k == 0 else q[max(k - 1, 0):k + 1]          # what meets at the corner k; on the axis the other half of the canopy is the mirror image
    G = []
    for k in range(len(hr)):
        a, b = near(N, k), near(T, k); row = []
        for d, q in ((hb[k] - hr[k], a), (up[k] - hr[k], b)): d = norm(d); u = np.mean([1 / np.linalg.norm(np.cross(d, v)) for v in (e[max(k - 1, 0):k + 1])]); row.append((d * u, over(q)))
        (da, na), (db, nb) = row; line = lambda c: np.stack([da * w - na * dip, da * (w - lips[0]) + na * c, over(a + b) * c, db * (w - lips[1]) + nb * c, db * w - nb * dip]); G.append(hr[k] + line(h))
    G.append(hr[-1] + tail + line(-.004)); grid(m, G, "visor", (sum(np.linalg.norm(b - a) for a, b in zip(hr, hr[1:])) + .012, 2 * w), mat="skin", dens=1.4, crease=25)


def frame(m, s):
    """Metal frame of the glazing on one side: flat riveted straps over the posts and the edge of the roof, a flat band along the foot of the windshield, the upper rail of the sliding door (photos 51, 54, 65, 104, 107, 228)."""
    M_ = A(-s, 1, 1); n = CK + 1; hb, hr = [A(*p) * M_ for p in HB[:n]], [A(*p) * M_ for p in HR[:n]]; out = A(s * .5, .6, .3)
    def sheet(a):          # normal of the pane a
        n = norm(np.cross(hb[a + 1] - hb[a], hr[a] - hb[a])); return n * np.sign(n @ (hb[a] + hb[a + 1] - A(0, 1.6, 1.6)))
    def side(p, q, d): v = p - q; v = v - d * (v @ d); return norm(v)
    L = outline(0)[0]; F = feet(0)
    post = [norm(b - a) for a, b in zip(hb, hr)]; low = [None, L[1] * M_ + post[1] * (BAND - .012), L[4] * M_ + post[2] * (BAND - .012), L[7] * M_ - post[3] * .010, F[4][0] * M_, ring(FRAME, [POST], s)[0] - A(0, .010, 0)]          # where the straps of the posts end: on the band, or in the skin
    N = [sheet(a) for a in range(CK)]; skin = [ring(-.02, [a], s)[0] - ring(FRAME, [b], s, True)[0] for a, b in ((36, POST), (54, 54))]; back = [skin[1], skin[0], skin[0]]          # behind the last post: along the skin from the frame to the next row of its grid, for the top of the strap, its foot and its end
    for k in range(1, n):
        d = post[k]; na, nb = N[k - 1], (N[k] if k < CK else norm(np.cross(back, d) * s)); ea = side(hb[k - 1], hb[k], d); eb = side(hb[k + 1], hb[k], d) if k < CK else np.array([side(q, 0, d) for q in back])
        if k == 4: P = np.array([hr[k] - d * .009, low[k]]); grid(m, [np.stack(q) for q in zip(P + ea * .045 - na * .001, P + ea * .003 + na * .010, P - nb * .002)], "baredge", (1., .048), mat="skin", dens=.9, crease=25)          # the door slides on rails outside the rear pane, so its rear edge stands off the skin
        else: strap(m, [hr[k] - d * .009, low[k] + d * .010, *([] if k < 4 else [low[k]])], ea, eb, na, nb, .024, "bar", end=low[k] if k < 4 else None)
        facing_out(m, out)
    R = roof_rows()[1]; at = lambda q, x: A(*(np.interp(x, np.abs(q[::-1, 0]), q[::-1, i]) for i in (0, 1, 2))); rows = [np.array([hr[k] * M_, at(R[1], x), at(R[2], x)]) * M_ for k, x in ((0, 0.), (1, -HR[1][0]))] + [np.array(roof_row(k)) * M_ for k in range(2, n)]          # over the middle pane the lines run straight back
    brim(m, hb, hr, rows, N, norm(skin[1]) * .012); facing_out(m, out)
    band(m, s, hb, post, N); facing_out(m, out)
    q = [hb[4] + (hr[4] - hb[4]) * .953 + N[4] * .012, hb[5] + (hr[5] - hb[5]) * .953 + N[4] * .012]; tube(m, [q[0] + (q[0] - q[1]) * .04, q[1] + (q[0] - q[1]) * .02], .015, 5, "ledgeu" + "LR"[s > 0], mat="skin", dens=.7, cap="own")          # upper rail of the door


def band(m, s, hb, post, N, h=.006, lip=.016):
    """Flat band along the foot of the windshield: up the panes, over their joint with the skin, a lip on the skin. At a post its points lie on the line of the post, so both panes share them and the corner is mitred. At the last post it ends under the strap: brought up to the line, its corner cut through the strap."""
    M_ = A(-s, 1, 1); L = outline(0)[0] * M_; at = [(0, 0.), (0, 1.)] + [(a, u) for a in (1, 2) for u in (.33, .66, 1.)]; last = len(L) - 1; G = []
    away_ = lambda i: (lambda v: v * np.sign(v[2]) / np.linalg.norm(v))(np.cross(L[i + 1] - L[i], A(0, 1, 0)))          # level direction from the canopy, square to the joint
    for i, (a, u) in enumerate(at):
        back = [(L[i - 1] - L[i]) / np.linalg.norm(L[i - 1] - L[i]) * k for k in (.020, .012)] if i == last else [0]; p, up, sk = L[i] + back[0], norm(post[a] * (1 - u) + post[a + 1] * u), hull_n(L[i]); pn = N[a:a + 2] if u == 1. and i < last else N[a:a + 1]; f = [A(0, 0, 1)] if i == 0 else [away_(k) for k in (i - 1, i) if k < last]
        t = norm(L[min(i + 1, last)] - L[max(i - 1, 0)]) if i else A(1, 0, 0); w = BAND / np.linalg.norm(np.cross(up, t)); q = p + over(f) * lip
        G.append([p + up * w - over(pn) * .001, p + up * (w - .007) + over(pn) * h, p + over(pn + [sk]) * h, on_top(s)(q[2], q[0])[0] - sk * .002])
        if i == last: d = back[1] - back[0]; G.append([G[-1][0] + d, p + d + up * (w - .007) - over(pn) * .002, p + d - over(pn + [sk]) * .002, G[-1][3] + d - sk * .002])          # the end is closed by a slope
    l = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff([g[2] for g in G], axis=0), axis=1))]); grid(m, G, "sillbar", (l[-1], BAND + lip), mat="skin", dens=1.4, s=l / l[-1], crease=25)


def facing_out(m, d):
    """Turn the last added sheet so that on the whole it looks along d."""
    g = m.g[-1]; q = g[0][g[2]]
    if np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]).sum(0) @ np.asarray(d, float) < 0: g[2] = g[2][:, ::-1]


def hood(m, lv, inner=False):
    """Canopy of the cockpit: glazing, its frame and the roof. Everything behind its rear frame is the skin itself, see rise()."""
    mi = lambda p, s: A(p[0] * (1 if s < 0 else -1), p[1], p[2])
    ks = {2: [0, 1, 2, 3, 5], PLAIN: [0, 1, 2, 3, 5], 3: [0, 1, 3, 5], 4: [0, 1, 3, 5]}.get(lv, list(range(CK + 1)))
    for s in (-1, 1):
        n = "LR"[s > 0]
        for a, b in zip(ks, ks[1:]):
            if a == 0 and s > 0: continue          # the middle pane is one piece
            q = [mi(HB[a], s), mi(HB[b], s), mi(HR[b], s), mi(HR[a], s)] if a else [mi(HB[1], 1), mi(HB[1], -1), mi(HR[1], -1), mi(HR[1], 1)]
            out = A(q[0][0] + q[1][0], .5, (q[0] + q[1])[2] - 1.) if a < 3 else A(s, .2, 0)
            if lv < 2: f = feet(lv)[a]; f = [mi(p, s) for p in f] if a else [f[1] * A(-1, 1, 1), f[1]]
            if lv < 2 and a > 2: panel(m, q, DOORWIN if a == 3 else REARWIN, f"win{a}", out, inner=inner, n=2 if lv == 0 else 1, r=.05, gasket=lv == 0, edge=() if inner else ([(.5, 1)] if lv == 0 else []) + ([(1, .5)] if a == 4 else []), foot=f)
            elif lv == 0: panel(m, q, [glazing(a)], f"win{a}", out, inner=inner, n=0, gasket=False, edge=[(.5, 1)] if a and not inner else (), foot=f)
            elif lv < 2: window(m, q, WIN[a], f"win{a}", out, inner=inner, dens=1.1, back=True)
            elif lv < PLAIN and a < (5 if lv == FAR else 4):
                mg = WIN[a if a < 3 else 4]; window(m, q, mg, f"win2_{a}", out, inner=False, glass=False, dens=.8)
                h = (np.linalg.norm(q[3] - q[0]) + np.linalg.norm(q[2] - q[1])) / 2; w = (np.linalg.norm(q[1] - q[0]) + np.linalg.norm(q[2] - q[3])) / 2
                bb = lambda u, v: (1 - v) * ((1 - u) * q[0] + u * q[1]) + v * ((1 - u) * q[3] + u * q[2])
                poly(m, [bb(mg[3] / w, mg[0] / h), bb(1 - mg[1] / w, mg[0] / h), bb(1 - mg[1] / w, 1 - mg[2] / h), bb(mg[3] / w, 1 - mg[2] / h)], "glassdark", out, mat="glassdark", dens=.3)
            elif lv >= PLAIN: poly(m, q, "glassfar", out, mat="glassfar", dens=.35)
            if not inner and lv >= 2:      # skirt under the frame on distant LODs: closes the gap to the skin
                dn = .16 if lv < 3 else .42; e = [w * A(.97, 1, 1) - A(0, dn, .05) for w in q[:2]]
                poly(m, [e[0], e[1], q[1], q[0]], f"skirt{a}", out, dens=.6)
        if lv == 0:     # rounded roof and glazing frames
            kf, R = ([1, 2, 3, 4, 5], [roof_row(k) for k in range(1, 6)]) if inner else roof_rows(); R = [[mi(p, s) for p in r] for r in R]
            if not inner: frame(m, s)
        else: R = [[mi(HR[k], s), *([mi(roof_row(k)[3], s)] if lv < 3 else []), A(*HC[k])] for k in ks[1:]]
        kr = kf if lv == 0 else ks[1:]; grid(m, R, "roof" + n, (1.42, .80), s=[(1.79 - roof_row(k)[-1][2]) / 1.38 for k in kr], flip=s < 0, crease=40)
        if lv < 2:          # lining. Its edge lies on the panes at the upper rim of the glass: hanging straight under the edge of the roof it stood 2 cm behind the glass, and from below one looked over it into the hollow roof
            U = np.array(R) - A(0, .02 if inner else .032, 0)
            if not inner:
                down = lambda k: norm(np.array([np.interp(k, range(len(HB)), [r[i] - b[i] for b, r in zip(HB, HR)]) for i in (0, 1, 2)])) * A(-s, 1, 1) * .0325
                for i, k in enumerate(kr): U[i][0] = R[i][0] - down(k)
                for j in range(1, len(R[0])): U[0][j] = R[0][j] - down(1)
            grid(m, U, "roofin", (1.3, .7), "int", "lining", .7, flip=s > 0)
    if lv < PLAIN: collar(m, lv)


def collar(m, lv):
    """Where the rotor mast comes out of the roof (photo 48): a low rim, the top of the gearbox in it, and the beacon in front."""
    g = 16 if lv == 0 else 8 if lv < 2 else 6; y = float(_crest(0)[0]) - .004
    lathe(m, [(-.06, .262), (.022, .262), (.028, .250), (.022, .238), (-.004, .235)] if lv == 0 else [(-.06, .26), (.025, .25)], g, "mastfair", (0, 1, 0), (0, y, 0), mat="skin")
    lathe(m, [(-.004, .236), (.004, .20), (.012, .14), (.030, .115), (.034, .07)] if lv == 0 else [(.025, .25), (.030, .13), (.034, 0)], g, "gearbox", (0, 1, 0), (0, y, 0))          # flat: the swash plate turns 4 cm above the roof
    if lv < 2: lathe(m, [(0, .06), (.03, .058), (.055, .046), (.075, .025), (.082, .0)] if lv == 0 else [(0, .06), (.05, .05), (.082, .0)], 12 if lv == 0 else 6, "beacon", (0, 1, 0), (0, roof_y(.75) - .010, .75), mat="beacon", crease=70)


def lipnormals(g, L):
    """Normals of a round lip from its own curve: along the section and around the mouth."""
    a = np.gradient(L, axis=0); w = np.concatenate([L[:, -2:-1], L, L[:, 1:2]], 1); b = w[:, 2:] - w[:, :-2]; n = norm(np.cross(a, b)).reshape(-1, 3); f = g[0][g[2]]; t = np.cross(f[:, 1] - f[:, 0], f[:, 2] - f[:, 0]); g[7] = n * np.sign((t * n[g[2]].mean(1)).sum())


MOUTH = [(0, .265, 0), (21, .258, .095), (42, .228, .185), (60, .178, .255), (72, .118, .297), (80, .062, .306), (86, .018, .284), (90, 0, .235)]          # upper half of the mouth of the air intake: section angle, distance from its wall, height over the middle (photos 2, 33, 209, 236: a bean with round corners)
TUCK = np.array([(72, .1786, .3026), (80, .085, .314), (86, .035, .302), (90, .005, .255)])          # the same corner where the intake grows out of the side: it goes under the skin round, as it is at the mouth. Squeezed flat it twisted the quads and the light broke on them in teeth


def ears(m, lv):
    """Air intakes: a bean-shaped mouth in front that stands off from the side, a dome at the back that runs out into it."""
    n = 8 if lv < 2 else 6 if lv == FAR else 4; zw = 1.76; Y0, H0, W0, X0 = .46, .315, .37, .985; q = np.array(MOUTH)
    for s in (-1, 1):
        a = np.radians([-90, -86, -80, -72, -60, -42, -21, 0, 21, 42, 60, 72, 80, 86, 90]) if lv == 0 else np.linspace(-np.pi / 2, np.pi / 2, n + 1); st = [(2.09, .975), (2.06, 1), (1.76, 1), (1.60, .955), (1.44, .81), (1.32, .60), (1.245, .36), (1.215, .12)] if lv == 0 else [(2.09, .975), (1.76, 1), (1.42, .78), (1.22, .15)] if lv < 2 else [(2.09, .975), (1.62, .965), (1.22, .15)]
        def section(k, z):          # the front cut has the shape of the mouth, further back it turns into half an oval that sits in the side
            u = np.clip((z - zw) / (2.09 - zw), 0, 1); u = u * u * (3 - 2 * u); g = np.degrees(abs(a)); up = np.sign(a); x = W0 * np.abs(np.cos(a)) ** .62; y = H0 * np.abs(np.sin(a)) ** .80; x, y = (np.where(g > 72, np.interp(g, TUCK[:, 0], TUCK[:, i]), q_) * k for i, q_ in ((1, x), (2, y))); x = x + .88; mx, my = X0 + np.interp(g, q[:, 0], q[:, 1]) * k, np.interp(g, q[:, 0], q[:, 2]) * k
            return np.stack([s * (x * (1 - u) + mx * u), Y0 + up * (y * (1 - u) + my * u), np.full(len(a), z)], 1)
        G = [section(k, z) for z, k in st]; grid(m, G, "earL", (.90, 1.0), flip=s < 0, crease=55, s=[(2.09 - z) / .875 for z, _ in st], t=a / np.pi + .5); wall = A(s * (X0 + .025), Y0, 2.09); O = np.concatenate([G[0], [wall]]) if lv < 2 else G[0]; C = A(s * 1.115, Y0, 0); c = lambda P: np.concatenate([P, P[:1]])
        rim = lambda d, z: c(np.stack([C[0] + (O[:, 0] - C[0]) * (1 - d / .13), C[1] + (O[:, 1] - C[1]) * (1 - d / .31), np.full(len(O), z)], 1)); L = [rim(0, 2.09), rim(-.008, 2.100), rim(.004, 2.117), rim(.020, 2.113), rim(.030, 2.085)] if lv == 0 else [rim(0, 2.09), rim(.024, 2.09)]
        grid(m, L, "earlip", (.05, 1.7), mat="earlip", flip=s > 0, crease=70); lipnormals(m.g[-1], np.array(L)); i2 = rim(.034, 1.79); grid(m, [L[-1], i2], "earin", (.30, 1.6), mat="dark", flip=s > 0); m.c.add("earback", .5, .5, "ext", "dark", .4); fan(m, i2[:-1], i2[:-1].mean(0), (0, 0, 1), "earback", "ext")
        w = [P for P, (z, _) in zip(G, st) if z >= zw - 1e-6]; w = w if len(w) > 1 else [G[0], section(1, zw)]; k = [i for i, _ in enumerate(w)]          # wall on the hull side, bent in the middle like the mouth
        if lv < 2: grid(m, [[P[-1], P[-1] * [0, .5, .5] + P[0] * [0, .5, .5] + A(P[0][0] + (wall[0] - G[0][0, 0]) * (P[0][2] - zw) / (2.09 - zw), 0, 0), P[0]] for P in w], "earwall", (.33, .60), dens=.6, crease=70); away(m, (s * 1.2, Y0, 1.95))
        else: poly(m, [P[0] for P in w] + [P[-1] for P in w[::-1]], "earwall", (-s, 0, 0), dens=.6)
        if lv == 0:
            tube(m, [(s * 1.09, Y0 - .27, 2.03), (s * 1.09, Y0 + .27, 2.03)], .012, 4, "vane", mat="dark"); lathe(m, [(-.01, .024), (.012, .022), (.028, .013), (.036, 0)], 10, "earlamp", (s, 0, 0), (s * (.88 + W0), Y0 + .02, 1.80), mat="beacon", crease=70)


# Gondola of the combat machines. Measured on eight photos of five machines at once and on two close ones of the front (work/gondola_study): 0.79 m wide, 2.4 m long, only 0.4 m deep under the belly.
# The glass stands in the step of the underside of the nose (plain): a flat front pane and two corner panes cut off slantwise by the cheeks of the hull. Under it a low riveted tub with the gun port, its sides are solid
GB, SILL, GT = -1.275, -1.06, -.60          # bottom at the front, lower edge of the glass, upper edge of the front pane: there it meets the flat underside
RAIL = (SILL - .018, SILL + .016)          # frame bar under the glass
EMB, OPEN, PLATE = .20, (-1.262, SILL - .014), 2.356          # gun port: half width, bottom and top; the riveted plate that stands back in it
SLOT = [(.068, -1.190), (.046, -1.217)]          # lower corners of the notch in the plate, right half: the gun goes through it
UBT = A(0, -1.122, 2.375)          # pivot of the gun, close to the plane of the plate: so a small notch is enough for all its angles
KEEL = [(GS, GB, GW), (GH, -1.245, GW), (1.0, -1.200, GW), (.72, -1.172, .386), (.42, -1.115, .352), (.20, -1.028, .300), (.06, -.950, .235), (-.02, -.905, .160), (-.07, -.872, .070)]          # z, bottom, half width: the bottom rises slowly from the front, the end closes like the stern of a boat
KEELS = np.cumsum([0] + [math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(KEEL, KEEL[1:])])


def keel(z):
    """Bottom of the gondola at z."""
    return float(np.interp(-z, [-k[0] for k in KEEL], [k[1] for k in KEEL]))


def away(m, c):
    """Turn the last added part so that it faces away from the point c."""
    g = m.g[-1]; T_ = g[0][g[2]]; n = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0])
    if np.einsum("ij,ij->", n, T_.mean(1) - A(*c)) < 0: g[2] = g[2][:, ::-1]


def facing(m, d):
    """Turn the last added part so that its first triangle looks along d."""
    g = m.g[-1]; a, b, c = g[0][g[2][0]]
    if np.cross(b - a, c - a) @ np.asarray(d, float) < 0: g[2] = g[2][:, ::-1]


def flatpoly(m, Q, at, chart, out, sheet="ext", mat="skin", dens=1.):
    """Flat polygon of any shape, also with notches. Q - outline on two axes, at(a, b) - its point in space, out - where it faces."""
    U, F = earcut(Q); P = np.array([at(*q) for q in U], float); lo, sz = U.min(0), np.maximum(np.ptp(U, 0), 1e-3); m.c.add(chart, *sz, sheet, mat, dens); n = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]) @ np.asarray(out, float)
    m.add(P, (U - lo) / sz, np.where((n < 0)[:, None], F[:, ::-1], F), chart, sheet, 0, 30)


def tubsec(z, b, w, n=4, d=0., top=None):
    """Half section of the gondola from the belly down to the flat of its bottom: x, y. The lower edge is a quarter of an ellipse in n steps. d - moved inwards, for the lining."""
    top = hull_y(w, z) + .012 if top is None else top; a, h = min(.12, .7 * w), min(.16, (hull_y(w, z) - b) * .75); return [(w - d, top)] + [(w - a + (a - d) * math.cos(q), b + h - (h - d) * math.sin(q)) for q in np.radians(np.linspace(0, 90, n + 1))]


def gframe(m):
    """Frames of the three panes: under each a bar along the rail, and on it a strip that goes up one post, along the top and down the other post. Neighbours are cut on one mitre line."""
    pr, d = .006, .018; n = norm(A(GF - GS, GW - GX)); T1 = hull_y(GW, GS); corner = lambda k: A(GX + k * (1 - n[1]) / n[0], GF + k); rear = lambda k: A(GW, GS) + n * k
    def strip(p, q, tp, tq, wp, wq, top, inner):
        L = float(np.linalg.norm(q - p)); a, b = (wp / L, 1 - wq / L) if inner else (0, 1); f = lambda u, y: A((p + (q - p) * u)[0], y, (p + (q - p) * u)[1]); h = lambda u: tp + (tq - tp) * u - (top if inner else 0); return [f(a, RAIL[1]), f(a, h(a)), f(b, h(b)), f(b, RAIL[1])]
    for s in (0, -1, 1):
        e = (lambda k: corner(k) * [-1, 1], corner) if not s else (corner, rear); v = (GT, GT, .024, .024, .026) if not s else (GT, T1, .022, .020, .036); side = lambda R: [[p * [s or 1, 1, 1] for p in q] for q in R]; w = A(s * n[0], 0, n[1]); ch = "gpanc" if s else "gpane"
        o = .008 if s else .003; R = side([strip(e[0](k), e[1](k), v[0] + o * (k > 0 and not i), v[1] + o * (k > 0 and not i), *v[2:], i) for k, i in ((pr, 0), (pr, 1), (-d, 1), (-d, 0))])          # the outer face goes a little into the skin above, which rises in front of the glass
        l = np.cumsum([0] + [np.linalg.norm(a - b) for a, b in zip(R[1], R[1][1:])]); grid(m, R, ch, (.076, l[-1]), t=l / l[-1], s=[0, .34, .66, 1], crease=30); facing(m, w)
        q = [(-.002, RAIL[0]), (pr, RAIL[0]), (pr, RAIL[1]), (-d, RAIL[1]), (-d, SILL)]; l = np.cumsum([0] + [math.dist(a, b) for a, b in zip(q, q[1:])]); R = side([[A(e[i](k)[0], y, e[i](k)[1]) for i in (0, 1)] for k, y in q]); grid(m, R, "grailc" if s else "grail", (l[-1], np.linalg.norm(R[1][0] - R[1][1])), s=l / l[-1], crease=30); facing(m, (0, -1, 0))
        if s: a, b = rear(pr), A(GW - .0002, GS - .0075); poly(m, [(s * a[0], RAIL[0], a[1]), (s * a[0], T1 + o, a[1]), (s * b[0], T1 + o, b[1]), (s * b[0], RAIL[0], b[1])], "gpend", (s, 0, -1))          # the frame ends on the side wall


def headlamp(m, k=1):
    """Second landing light, in the right cheek beside the glass (photos 36, 228): looks forward, down and a little outwards out of a smooth fairing that grows out of the skin. The whole ring stands clear of the skin: where the skin cuts into the ring, the fairing folds and the lens is cut.
    k = 2: every second corner and no rounding, for the next level."""
    f = norm(A(.25, -.70, .67)); u = norm(np.cross(A(0, 1, 0), f)); v = np.cross(f, u); o = A(.580, -.792, 2.474)          # the same axes as lathe() takes, so ring and lens share their corners
    Q = np.linspace(0, 2 * np.pi, 15); on = lambda q, r: o + (u * math.cos(q) + v * math.sin(q)) * r; ring = lambda r, h: [on(q, r) + f * h for q in Q]

    def deep(p):
        """How far behind p, along the axis of the lamp, the skin is."""
        lo, hi = -.05, .30
        for _ in range(24): k_ = (lo + hi) / 2; w = p - f * k_; lo, hi = (lo, k_) if w[1] > hull_y(w[0], w[2]) + .008 else (k_, hi)
        return hi

    foot = []
    for q in Q: c = on(q, .112 + (.004 + min(.046, .40 * deep(on(q, .112)))) * (.60 + .40 * math.cos(q))); foot.append(c - f * deep(c))          # the deeper the skin, the wider the foot; narrow beside the glass, where the cheek ends
    rim = ring(.112, .004); mid = [(a + b) / 2 + (norm(b - o) + f) * .010 * min(1, np.linalg.norm(a - b) / .08) for a, b in zip(foot, rim)]; G = [foot, mid, rim, ring(.112, .018), ring(.092, .022)]; l = np.cumsum([0] + [float(np.mean(np.linalg.norm(np.array(a) - np.array(b), axis=1))) for a, b in zip(G, G[1:])])
    i = [0, 1, 2, 3, 4] if k == 1 else [0, 3, 4]; grid(m, [G[j][::k] for j in i], "glamp", (l[-1], .75), s=(l / l[-1])[i], t=(Q / Q[-1])[::k], crease=40); away(m, o - f * .12)
    lathe(m, [(.022, .092), (.010, .052), (.004, 0)] if k == 1 else [(.022, .092), (.004, 0)], 14 // k, "glampl", tuple(f), o, mat="lamp")


def gondola(m, lv):
    ref = (0, -1.0, 1.4); T1 = hull_y(GW, GS); up = lambda s, p, y: A(s * p[0], y, p[1]); C0, C1 = (GW, GS), (GX, GF)
    if lv == 0:
        G = []
        for z, b, w in KEEL: h = tubsec(z, b, w); G.append([(-x, y, z) for x, y in h] + [(x, y, z) for x, y in h[::-1]])
        grid(m, G, "gond", (2.5, 1.6), s=KEELS / KEELS[-1], t=[0, .20, .23, .26, .29, .32, .68, .71, .74, .77, .80, 1], crease=40); away(m, ref)
        # tub under the glass. Columns: point under the glass, point on the edge of the bottom, height of the rounding, how far the wall swells between the two. The last column is the edge of the port, there the rounding is only a lip
        col = [(C0, (GW - .12, GS), .16, 0), ((.3175, 2.35), (.262, 2.337), .14, .010), (C1, (.225, 2.362), .10, 0), ((EMB, GF), (EMB, 2.374), OPEN[0] - GB, 0)]; n = norm(A(GF - GS, GW - GX)); P = [[], [], [], [], [], [], []]
        for s, c in [(1, c) for c in col] + [(-1, c) for c in col[::-1]]:
            p, q, h, k = np.array(c[0]), np.array(c[1]), c[2], c[3]; r = p + n * k; P[0].append(up(s, p, SILL)); P[1].append(up(s, p, OPEN[1]))
            for i, a in enumerate(np.radians((0, 22.5, 45, 67.5, 90))): P[2 + i].append(up(s, q + (r - q) * math.cos(a), GB + h * (1 - math.sin(a))))
        P = np.array(P); tt = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[2], axis=0), axis=1))]); ss = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 1:3], axis=0), axis=2).mean(1))]); grid(m, P, "gtub", (ss[-1], tt[-1]), s=ss / ss[-1], t=tt / tt[-1], skip=lambda i, j: j == 3 and i == 1, crease=35); away(m, ref)
        flatpoly(m, P[-1][:, [0, 2]], lambda x, z: (x, GB, z), "gbot", (0, -1, 0))
        # gun port: a recess with a riveted plate, and in the plate a notch for the gun, open at the top (photos: Mi-4AV, Vantaa). Nothing of it turns with the gunner
        lo, hi = OPEN; e, (sx, sy), (kx, ky) = EMB, *SLOT; back, thin_ = PLATE - .010, GF - .015; notch = [(sx, sy), (kx, ky), (-kx, ky), (-sx, sy)]
        grid(m, [[(x, y, z) for x, y in ((e, hi), (e, lo), (-e, lo), (-e, hi))] for z in (GF, PLATE)], "grim", (.045, .76), crease=30); facing(m, (-1, 0, 0)); flatpoly(m, [(-e, PLATE), (-e, GF), (e, GF), (e, PLATE), (sx, PLATE), (sx, thin_), (-sx, thin_), (-sx, PLATE)], lambda x, z: (x, hi, z), "grimt", (0, -1, 0))
        flatpoly(m, [(-e, lo), (e, lo), (e, hi), (sx, hi), *notch, (-sx, hi), (-e, hi)], lambda x, y: (x, y, PLATE), "gplate", (0, 0, 1))
        # glazing: real glass in riveted frames
        gframe(m); fan(m, [A(x, y, GF) for x, y in ((-GX, SILL), (GX, SILL), (GX, GT), (-GX, GT))], A(0, (SILL + GT) / 2, GF), (0, 0, 1))
        for s in (-1, 1):
            q = [up(s, C1, SILL), up(s, C0, SILL), up(s, C0, T1), up(s, C1, GT)]; fan(m, q, sum(q) / 4, (s * .54, 0, .84))
            tube(m, [(s * x, y, z) for x, y, z in ((.250, GT + .012, 2.420), (.262, -.655, 2.436), (.300, -.700, 2.446), (.345, -.712, 2.452), (.392, -.712, 2.456))], .009, 5, "gpipe", mat="skin", dens=.7, cap=True)          # hoses from the upper corners of the front pane into the cheeks
            lathe(m, [(-.003, .008), (.004, .012), (.016, .012), (.021, 0)], 6, "gknob", (0, -1, 0), (s * .228, GB, 2.350), mat="skin", dens=1.)          # drain plugs at both front corners
        # what is seen through the glass: the lining, the front wall with its shelf, and the well above, where the head of the gunner is
        i_ = dict(sheet="int", mat="metalint", dens=.6); n2 = norm(A(GF - GS, GW - GX)); w0, w1 = A(GW, GS) - n2 * .018, A(GX - .018 * (1 - n2[1]) / n2[0], GF - .018); (x, zf), z0, y0 = w0, 1.02, -.58; d_ = GW - x; f = keel(zf) + d_; b_ = GW - .12; I0, I1 = (x, zf), (.225, back); R = []
        for z, y in ((z0, None), (GH, y0), (zf, y0)): h = tubsec(z, keel(z), GW, 2, d_, y); R.append([(-a, b, z) for a, b in h] + [(a, b, z) for a, b in h[::-1]])
        grid(m, R, "gins", (1.27, 2.2), "int", "metalint", .6, crease=30); away(m, ref); g = m.g[-1]; g[2] = g[2][:, ::-1]; poly(m, R[0], "ginb", (0, 0, 1), **i_)
        flatpoly(m, [(b_, zf), I1, (-I1[0], back), (-b_, zf)], lambda a, z: (a, f, z), "ginf", (0, 1, 0), **i_)
        flatpoly(m, [(-I1[0], f), (I1[0], f), (I1[0], SILL), (sx, SILL), *notch, (-sx, SILL), (-I1[0], SILL)], lambda a, y: (a, y, back), "ginp", (0, 0, -1), **i_)
        grid(m, [[(a, y, z) for a, y in ((sx, SILL), *notch, (-sx, SILL))] for z in (back, PLATE)], "gnotch", (.010, .42), **i_); facing(m, (-1, 0, 0)); grid(m, [[(a, y, z) for a, z in ((sx, back), (sx, thin_), (-sx, thin_), (-sx, back))] for y in (hi, SILL)], "gnotch2", (.014, .20), **i_); facing(m, (-1, 0, 0))
        flatpoly(m, [(x, zf), C0, C1, (-GX, GF), (-GW, GS), (-x, zf), (-I1[0], back), (-sx, back), (-sx, thin_), (sx, thin_), (sx, back), I1], lambda a, z: (a, SILL, z), "gshelf", (0, 1, 0), **i_)
        h = tubsec(zf, keel(zf), GW, 2, d_, SILL)
        for s in (-1, 1):
            grid(m, [[(s * a, y, zf) for a, y in h], [(s * I1[0], y, back) for _, y in h]], "ginc", (.17, .22), **i_); facing(m, (-s, 0, -1)); poly(m, [up(s, w0, T1), up(s, w1, GT), up(s, w1, y0), up(s, w0, y0)], "gwellc", (-s, 0, -1), **i_)
        r = GH + .0005; poly(m, [(-x, hull_y(x, GH) - .004, r), (0, hull_y(0, GH) - .004, r), (x, hull_y(x, GH) - .004, r), (x, y0, r), (-x, y0, r)], "gwellb", (0, 0, 1), **i_); poly(m, [(-w1[0], GT, w1[1]), (w1[0], GT, w1[1]), (w1[0], y0, w1[1]), (-w1[0], y0, w1[1])], "gwellf", (0, 0, -1), **i_)
        flatpoly(m, [(x, r), tuple(w0), tuple(w1), (-w1[0], w1[1]), (-w0[0], w0[1]), (-x, r)], lambda a, z: (a, y0, z), "gwellt", (0, -1, 0), **i_)
        t_ = norm(A(0, keel(1.6) - keel(1.2), .4)); y_ = np.cross(t_, A(1, 0, 0)); on = dict(R=np.stack([A(1, 0, 0), y_, t_], 1), faces="xXYzZ"); at = lambda x, h, z: A(x, keel(z) + d_, z) + y_ * h
        box(m, at(.09, .030, 1.42), (.38, .06, .40), "gcush", "int", "leather", .6, **on); box(m, at(-.190, .095, 1.44), (.17, .19, .30), "gammo", "int", "metalint", .8, **on)          # seat and the ammunition box beside it, behind the reach of the gun; both stand on the sloping floor
        for y in (-.955, -1.060): tube(m, [(-x, y, 1.12), (x, y, 1.12)], .013, 5, "gbar", "int", "metalint", .5)
        k = (keel(.40) - keel(.54)) / .14; o = A(0, keel(.47), .47); lathe(m, [(-.02, .165), (.026, .160), (.038, .140), (.040, 0)], 16, "gant", (0, -1, -k), o + A(0, -.004, 0), mat="skin")          # round antenna under the tail end
        headlamp(m)
        return
    if lv < 2: headlamp(m, 2)
    six = lv < 3; half = lambda z, b, w, top: [q for i, q in enumerate(tubsec(z, b, w, 2, 0., top)) if i in ((0, 1, 3) if six else (0, 3))]; both = lambda h, z: [(-x, y, z) for x, y in h] + [(x, y, z) for x, y in h[::-1]]
    K = [KEEL[i] for i in ((0, 1, 3, 5, 6, 8) if lv < 2 else (0, 3, 5, 8))]; G = [both(half(z, b, w, None), z) for z, b, w in K]; grid(m, G, "gond", (2.5, 1.6), s=np.interp([-k[0] for k in K], [-k[0] for k in KEEL], KEELS / KEELS[-1]), t=[0, .20, .32, .68, .80, 1] if six else [0, .32, .68, 1], crease=40); away(m, ref)
    h = [(GX, GT), (GX, GB + .10), (GX - .045, GB)] if six else [(GX, GT), (GX, GB)]; F0 = both(h, GF); grid(m, [[(x, GT, GF) for x, _, _ in F0], F0, [(x, T1 if i in (0, len(F0) - 1) else y, z) for i, (x, y, z) in enumerate(G[0])]], "gfar", (.9, 1.6), crease=30); away(m, ref)          # front of the far levels: one sheet with the panes and the port laid on it
    lo, hi = OPEN; poly(m, [(-EMB, lo, GF + .004), (EMB, lo, GF + .004), (EMB, hi, GF + .004), (-EMB, hi, GF + .004)], "gport", (0, 0, 1), dens=.6)
    k = GX - .012; poly(m, [(-k, SILL, GF + .006), (k, SILL, GF + .006), (k, GT - .024, GF + .006), (-k, GT - .024, GF + .006)], "gwin", (0, 0, 1), mat="glassdark", dens=.5)
    if lv < 3:
        for s in (-1, 1): a, b = A(*C1), A(*C0); d = b - a; o = norm(A(GF - GS, GW - GX)) * .006; y = lambda q: GT + (T1 - GT) * q - .034; a, b = a + d * .08 + o, a + d * .92 + o; poly(m, [up(s, a, SILL), up(s, b, SILL), up(s, b, y(.92)), up(s, a, y(.08))], "gwin2", (s, 0, 1), mat="glassdark", dens=.5)


def bolt(m, n, o, r, h):
    """Hexagonal head on a washer, for the detailed mesh."""
    lathe(m, [(-.002, r * 1.45), (.0025, r * 1.35), (.003, 0)], 16, "washer", n, o, crease=40); lathe(m, [(.002, r * 1.08), (h * .75, r), (h, r * .72), (h, 0)], 6, "head", n, o, crease=30)


def strutfoot(m, s, p, d, lv):
    """Where the main leg meets the side (photos 47, 162, 163): a plate bolted along the skin, three round lugs on it like a comb, the head of the leg and a pin through all of them. p - pin, d - down the leg."""
    y, z = p[1], p[2]; k = (hull_x(y + .05, z) - hull_x(y - .05, z)) / .10; u = norm(A(s * k, 1, 0)); n = norm(A(s, -k, 0)); w = np.cross(n, u); R = np.stack([w, u, n], 1); o = A(s * hull_x(y, z), y, z); kw = dict(mat="metal", dens=.9)
    plate = "brkt" + "@R" * (s > 0)          # the patches of the camouflage run differently under the two plates
    if lv: cast(m, o + n * .010, (.36, .10, .05), plate, back=False, R=R, **kw); return
    cast(m, o + n * .006, (.44, .100, .036), plate, ch=.25, back=False, R=R, mat="metal", dens=2.2); h, v = float((p - o) @ n), float((p - o) @ u)
    for i in (-1, 1):
        for q in (.125, .185): m.bake(("brkt", "brkt@R"), "metal", lambda t: [bolt(t, n, o + n * .024 + w * i * q + u * j * .026, .013, .010) for j in (-1, 1)])
    cast(m, o + n * .008, (.205, .175, .042), "brktm", ch=.32, back=False, R=R, **kw)          # the middle of the plate is wider and carries the lugs
    e = w * .013; arc = lambda c, r, a0, a1, k, u, v: [c + r * (u * np.cos(a) + v * np.sin(a)) for a in np.radians(np.linspace(a0, a1, k))]
    def eye(c, f, name): solid(m, [[c + q - e for q in f], [c + q + e for q in f]] + [[c + f[i] - e, c + f[(i + 1) % len(f)] - e, c + f[(i + 1) % len(f)] + e, c + f[i] + e] for i in range(1, len(f))], name, **kw)
    for i in (-1, 1): eye(o + w * i * .066, [n * .020 - u * .048, n * .020 + u * .048] + arc(n * h + u * v, .046, 80, -80, 5, n, u), "brktl")          # two big lugs, their round ends about the pin
    e = w * .034; f = norm(n - d * (n @ d)); eye(p, [d * .118 + f * .030, d * .118 - f * .030] + arc(A(0, 0, 0), .040, 180, 0, 5, f, -d), "brkth")          # the joint between them: an eye on the pin and a neck with a second pin across, where the leg begins
    lathe(m, [(-.096, 0), (-.096, .016), (-.092, .021), (.092, .021), (.096, .016), (.096, 0)], 8, "brktp", tuple(w), tuple(p), dens=1.2, crease=50); lathe(m, [(.028, .027), (.040, .027), (.043, .021), (.043, 0)], 10, "brktq", tuple(f), tuple(p + d * .068), dens=1.2, crease=40)


def pad(m, c, d, size, chart="nfoot"):
    """Bolted foot where a brace meets the belly: lies along the skin and points where the brace goes."""
    e = .02; up = norm(A(-(hull_y(c[0] + e, c[2]) - hull_y(c[0] - e, c[2])) / (2 * e), 1, -(hull_y(c[0], c[2] + e) - hull_y(c[0], c[2] - e)) / (2 * e))); f = norm(d - up * (d @ up)); cast(m, c - up * .008, size, chart, R=np.stack([np.cross(f, up), f, -up], 1), ch=.25, back=False, mat="metal", dens=1.)


def gear(m, lv, wheels=True, merged=False, sides=None):
    sg = {0: 12, 1: 6, FAR: 4, 2: 4, LAST: 3}[lv]; ws = sides or {0: 26, 1: 12, FAR: 10, 2: 8, LAST: 4}[lv]
    for k, s in enumerate((-1, 1)):
        ax = MAIN * [s, 1, 1]
        # Legs move with the wheels, as on the stock Lynx: the lower part belongs to the wheel (marker 100 + part), tubes between the hull and the wheel stretch and turn (110 + part)
        run = lv < 2 and wheels; pm, pn = (k + 1, k + 3) if run else (0, 0); own, pull = (lambda p: 100 + p if p else 0), (lambda p: 110 + p if p else 0)
        a, b = A(s * (hull_x(.98, -.92) + (.075 if lv < 2 else .02)), .98, -.92), ax + A(-s * .15, .06, 0); at = lambda q: a + (b - a) * q; d = (b - a) / np.linalg.norm(b - a)
        if lv < LAST:
            tube(m, [at(.0375), at(.039), at(.132), at(.80)] if lv == 0 else [at(-.012), at(.132), at(.80)] if lv == 1 else [at(0), at(.80)], [.048, .051, .066, .066] if lv == 0 else [.046, .066, .066] if lv == 1 else .062, sg, "oleo", cap=True); tube(m, [at(.74), b + d * .055] if lv < 2 else [at(.74), b], [.044, .038] if lv < 2 else .044, sg, "oleo2", mat="chrome", part=pull(pm))          # sleeve on the hull: its blunt end is wider than the neck that comes out of it, and it widens down to the weld (photo 163); the bright piston goes down with the wheel and ends inside the axle
            for z in (-.42, -2.05): tube(m, [(s * .56, hull_y(.56, z) + (.03 if lv else .01), z), ax + A(-s * .13, 0, 0)], .042, sg, "varm", part=pull(pm))
            tube(m, [ax - A(s * (.10 if lv == 0 else .18), 0, 0), ax + A(s * .02, 0, 0)], .05, sg, "axle", cap=lv > 0, part=own(pm))
            if lv == 0: lathe(m, [(-.205, 0), (-.200, .046), (-.189, .060), (-.106, .060), (-.095, .050)], 12, "axlek", (s, 0, 0), ax, part=own(pm))          # forged knuckle: the leg and both braces end inside it, so no cut end of a pipe shows
        else: tube(m, [(s * .94, .98, -.92), ax], .06, 3, "oleo")
        if lv == 0:      # clamps, bracket, brake hose
            for q in (.40, .68):          # small step: a plate with a raised edge and anti-slip ribs, both baked
                p = at(q) + A(0, 0, -.125); box(m, p, (.075, .035, .13), "foot", mat="step", dens=2.6); top = p[1] + .0175
                def tread(t):
                    for z in np.linspace(-.044, .044, 6): tube(t, [p + A(-.026, .0175, z), p + A(.026, .0175, z)], .0045, 8, "rib")
                    e = [p + A(x, .0175, z) for x, z in ((-.034, -.061), (.034, -.061), (.034, .061), (-.034, .061))]; tube(t, e + e[:1], .0035, 8, "rim")
                m.bake(("foot",), "step", tread)
            lathe(m, [(-.014, .058), (-.007, .072), (.007, .072), (.014, .058)], 12, "collarb", tuple(d), at(.132))          # weld between the head and the sleeve
            for q in (.66, .795): lathe(m, [(-.03, .046), (-.025, .080), (.025, .080), (.03, .041)], 12, "collar", tuple(d), at(q))
            lathe(m, [(-.05, .036), (-.045, .062), (.03, .062), (.035, .036)], 10, "collar2", tuple(d), at(.965), part=own(pm))
            for z in (-.42, -2.05): c = A(s * .56, hull_y(.56, z), z); pad(m, c, ax + A(-s * .13, 0, 0) - c, (.115, .20, .040))
            j = at(.118) + A(0, 0, .090); k_ = A(s * (hull_x(.94, -.50) + .010), .94, -.50); q = [k_, k_ + A(s * .040, -.110, -.020), k_ + A(s * .070, -.225, -.100), j + A(s * .010, -.055, .110), j]; tube(m, [curve(q, i) for i in np.linspace(0, 4, 14)], .014, 5, "hose2", mat="black", crease=140); lathe(m, [(-.014, 0), (-.014, .022), (.045, .022), (.050, .0105)], 8, "hosef", tuple(norm(A(s * .30, -.92, -.18))), k_, dens=1.); lathe(m, [(-.055, 0), (-.055, .021), (.0, .021), (.004, .0105)], 8, "hosef2", (0, -.25, 1), j, dens=1.)          # brake hose from the skin to the leg (photos 47, 162, 163)
            q = [at(.785) + A(s * .02, .01, -.055), at(.82) + A(s * .055, 0, -.115), at(.90) + A(s * .06, 0, -.125), ax + A(-s * .15, .10, -.085), ax + A(-s * .13, .02, -.035)]; tube(m, [curve(q, i) for i in np.linspace(0, 4, 10)], .011, 5, "hose", mat="black", crease=140, part=pull(pm))
        if lv < 2: strutfoot(m, s, a, d, lv)
        # Nose leg from photos (Vantaa; the Polish machine): it goes into the skin under a round fairing behind the exhaust pipe, a sleeve with two braces going back and inward at its lower end, a short bright piston, one curved half-fork on the outer side
        nx = NOSE * [s, 1, 1]; z = NOSE[2] + .06; Q = lambda x, y, dz=0.: A(nx[0] + s * x, y, z + dz); top = A(s * .66, -.32, z); jn = Q(0, -1.12); axis = lambda y, dz=0.: jn + (top - jn) * (y - jn[1]) / (top[1] - jn[1]) + A(0, 0, dz)          # the upper end lies inside the hull
        tube(m, [top, jn if lv < 2 else Q(0, -1.29 if lv < LAST else -1.62)], .055, sg, "nleg", cap=True)
        if 2 <= lv < LAST: tube(m, [Q(0, -1.26), Q(.13, -1.42), A(nx[0] + s * .13, nx[1], nx[2]), A(nx[0] + s * .03, nx[1], nx[2])], .034, sg, "nleg2")
        if lv < 2:
            tube(m, [Q(0, -1.04), Q(0, -1.25)], .037, 10 if lv == 0 else 5, "npist", mat="chrome", part=pull(pn))
            tube(m, [Q(0, -1.225), Q(0, -1.27), Q(.018, -1.325), Q(.060, -1.365), Q(.105, -1.40), Q(.135, -1.47), A(nx[0] + s * .135, nx[1] + .004, nx[2])] if lv == 0 else [Q(0, -1.225), Q(.05, -1.355), Q(.135, -1.46), A(nx[0] + s * .135, nx[1], nx[2])], [.050, .050, .048, .048, .047, .043, .034] if lv == 0 else .044, 8 if lv == 0 else 5, "fork", cap=True, part=own(pn))
            tube(m, [nx + A(s * (.11 if lv == 0 else .175), 0, 0), nx - A(s * .02, 0, 0)], .030, 8 if lv == 0 else 5, "naxle", cap=lv > 0, part=own(pn))
            if lv == 0: lathe(m, [(.092, .028), (.097, .047), (.173, .047), (.179, .031), (.190, .027), (.192, 0)], 10, "naxlek", (s, 0, 0), nx, part=own(pn))          # eye at the end of the fork, with the nut of the axle
            for x, w in ((.68, 1.80), (.30, 2.70)):          # the front one ends on the flat underside in front of the gondola, clear of the cheek (photos 35, 36, 188, 228)
                a0, a1 = Q(-.02, -1.05), A(s * x, hull_y(x, w), w); d_ = norm(a1 - a0); tube(m, [a0, a1 + d_ * (.045 if lv == 0 else .09)], .024, 8 if lv == 0 else 5, "nbr")
                if lv == 0: pad(m, a1, d_, (.085, .15 if w < 2 else .115, .034), "nfoot2")
        if lv == 0:
            lathe(m, [(0, .045), (0, .084), (.007, .092), (.075, .092), (.135, .082), (.185, .062), (.225, .034), (.240, 0)], 14, "ndome" + "LR"[s > 0], tuple(norm(top - jn)), axis(-.585), mat="skin")          # swelling of the skin over the end of the leg (photos 188, 209), below the louvre panel. It ends in a flat edge square to the leg: the leg and the pitot pipe come out of the flat face, so their line is clean. A dome on the slope of the skin gave a ragged one. Painted as the skin, so each side has its own piece
            for y, r in ((-1.045, .068), (-1.115, .062)): lathe(m, [(-.025, .030), (-.02, r), (.02, r), (.025, .030)], 8, "ncol", tuple(norm(top - jn)), axis(y))
            tube(m, [axis(y, dz) for y, dz in ((-.47, .064), (-.855, .064), (-.925, .078), (-.965, .115), (-.978, .180), (-.980, .30), (-.980, .47))], [.016, .016, .024, .030, .024, .019, .017], 6, "pitot", cap=True)          # pitot tube: a pipe comes down the front of the leg and turns forward in a cast elbow (photos 35, 37, 38)
        if not wheels: continue
        for c, r, w, p in ((ax, .36, .11, k + 1), (nx, .24, .065, k + 3)):
            f = r / .36; g = w / .11
            pr = [(x * g, y * f) for x, y in TYRE]; kw = dict(mat="wheel", part=0 if merged else p, dens=1.3); o = c if merged else (0, 0, 0)
            if lv == LAST: h = r * (np.pi / 2) ** .5; lathe(m, [(-.09 * g, 0), (-.09 * g, h), (.09 * g, h), (.09 * g, 0)], ws, "wheelfar", (1, 0, 0), o, a0=np.pi / 4, **kw); continue          # a square block that covers as much as the round wheel
            if lv >= 2: pr = [pr[i] for i in (0, 3, 4, 5, 6, 9)]
            lathe(m, pr, ws if p < 3 else max(6, ws - (2 if lv else 6)), "wheel" if lv < 2 else "wheelfar", (1, 0, 0), o, **kw)


# Handrails (y, z, length) from photos of No. 03, No. 60, Vantaa, Khodynka and Nizhneudinsk. The two sides differ: the crew climbs in on the left (step, low rail, rail under the gutter),
# both sides have the rail over the second porthole, and the right one has one more behind the strut, where the left side has the door.
# The upper one behind the crew door starts clear of the intake fairing, over the square lid; the lower one ends below the end of the fairing (photos 137, 143, 216, 227).
HANDLES = {-1: ((-.13, 1.34, .38), (.74, 1.02, .30), (.69, -.24, .46)), 1: ((.69, -.24, .46), (.68, -1.30, .32))}


def handle(m, s, y, z, L, k):
    """Handrail: two cast feet that narrow from the skin to the round bar (photos 162, 163). They end inside the bar: wider than it, their open tops showed."""
    for j, q in enumerate((-L / 2, L / 2)):
        P = np.array([(s * hull_x(y + a * h, z + q + b * h2), y + a * h, z + q + b * h2) for a, b, h, h2 in ((1, -1, .045, .022), (1, 1, .045, .022), (-1, 1, .045, .022), (-1, -1, .045, .022))]) - A(s * .006, 0, 0); c = A(s * (hull_x(y, z + q) + .052), y + .006, z + q); T_ = np.array([c + A(0, a * .011, b * .013) for a, b in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
        solid(m, [[P[i], P[(i + 1) % 4], T_[(i + 1) % 4], T_[i]] for i in range(4)], f"hbr{k}{j}", mat="skin", dens=.9)
    tube(m, [(s * (hull_x(y, z + q) + .055), y + .006, z + q) for q in (-L / 2 - .022, L / 2 + .022)], .0135, 7, "hrail" + k, cap="own")          # the ends may lie on different colours of the camouflage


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
    o.append(o[0]); prof = ((.050, -.010), (.046, .0012), (.014, .0012), (.008, .010), (-.006, .010), (-.011, -.002))          # nearly flush, as in photos of No. 01 red, Vantaa and Khodynka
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
        tube(m, [(s * x, y, z) for x, y, z in (EXH if lv == 0 else EXH[::2])], .092, 12 if lv == 0 else 6, "exh", mat="exhaust", mouth="dark")
        tube(m, [(s * .202, .964, -10.264), (s * .004, .010, -10.842)], .019, 6 if lv == 0 else 3, "skid", cap=True)          # the upper end lies inside the boom
    tube(m, [(0, .84, -10.87), (0, .40, -10.855)], .027, 7 if lv == 0 else 3, "skid2", cap=True)          # tail skid: two tubes, a shock absorber with a bright piston, a small shoe (photo 15)
    if lv == 0: tube(m, [(0, .41, -10.855), (0, .15, -10.845)], .015, 5, "skid3", mat="chrome"); tube(m, [(0, .17, -10.846), (0, .006, -10.84)], .023, 6, "skid2", cap=True)
    else: tube(m, [(0, .40, -10.855), (0, .02, -10.84)], .017, 3, "skid2", cap=True)
    if lv == 0:
        nn = lambda x, y: norm(A(nose_z(x - .02, y) - nose_z(x + .02, y), nose_z(x, y - .02) - nose_z(x, y + .02), .04)); on = lambda x, y, d: A(x, y, nose_z(x, y)) + nn(x, y) * d
        for s in (-1, 1):      # nose grille: four slots on each side of the bridge
            X, B_, T_ = NOSEG; yy = lambda i, v: B_[i] + (T_[i] - B_[i]) * v
            grid(m, [[on(s * X[i], yy(i, v), .006) for v in np.linspace(0, 1, 6)] for i in range(5)], "ngrill", (.30, .60), mat="ngrill", dens=1.5, flip=s < 0, crease=70)
            m.bake(("ngrill",), "skin", lambda t: [tube(t, [on(s * X[i], yy(i, v), .010) for v in np.linspace(-.02, 1.02, 17)], .011, 12, "slat") for i in (1, 2, 3)])
            q = [(X[0], B_[0]), (X[4] - .03, B_[4]), (X[4], B_[4] + .03)] + [(X[4], yy(4, v)) for v in (.35, .7)] + [(X[4], T_[4] - .03), (X[4] - .03, T_[4] + .008)] + [(X[i], T_[i]) for i in (3, 2, 1)] + [(X[0] + .03, T_[0]), (X[0], T_[0] - .03)] + [(X[0], yy(0, v)) for v in (.66, .33)]
            tube(m, [on(s * x, y, .012) for x, y in q + q[:1]], .015, 5, "slatr", mat="skin", dens=.6)
            for i, h in enumerate(hoodholes(s)):      # hood window: rim and recessed mesh
                P = np.array([on_top(s)(*p)[0] for p in h]); N = np.array([hull_n(p) for p in P]); D = P - N * .028; c_ = lambda P: np.concatenate([P, P[:1]]); g0 = len(m.g); grid(m, [c_(P), c_(D)], f"hoodw{'LR'[s > 0]}{i}", (.04, 1.3), mat="skin", dens=1., crease=50); g = m.g[g0]; v = np.cross(g[0][g[2][:, 1]] - g[0][g[2][:, 0]], g[0][g[2][:, 2]] - g[0][g[2][:, 0]])
                if np.einsum("ij,ij->i", v, P.mean(0) - g[0][g[2]].mean(1)).sum() < 0: g[2] = g[2][:, ::-1]
                _, F = earcut(h); lo, sz = h.min(0), np.ptp(h, axis=0); n_ = f"net{i}"; m.c.add(n_, *sz, "ext", "net", 2.3); m.add(D, (h - lo) / sz if s < 0 else A(0, 1) + (h - lo) / sz * A(1, -1), F, n_, "ext", 0, 80, np.cross(D[F[:, 1]] - D[F[:, 0]], D[F[:, 2]] - D[F[:, 0]])[:, 1].sum() < 0)
        for s in (-1, 1): m.bake(("body",), "skin", lambda t: sidelid(t, s))
        for i, (x, y, r) in enumerate(LIGHT):
            d, o = nn(x, y), on(x, y, 0); k = 16 if i == 0 else 10; e = .012 if i else .02
            lathe(m, [(-.02, r * 1.10), (e, r * 1.07), (e + .003, r * .97), (e - .012, r * .93)], k, f"lring{i}", tuple(d), o, mat="skin", dens=.8); lathe(m, [(e - .008, r * .95), (e - .006, r * .5), (e - .005, 0)], k, "landl" if i == 0 else "lands", tuple(d), o, mat="landl" if i == 0 else "landl2", dens=3.)
            if i == 0: w = m.g[-1][0][:k]; fan(m, w + d * .004, o + d * (e + .022), d)
        for s in (-1, 1):
            for i, (y, z, l_) in enumerate(HANDLES[s]): handle(m, s, y, z, l_, "LR"[s > 0] + str(i))          # own place on the texture for each: the paint must match the skin behind it
            L = [(s * (hull_x(y, z) + .010), y, z) for z in np.linspace(1.86, .42, 5) for y in [float(rail(z))]]; tube(m, L, .017, 5, "ledge" + "LR"[s > 0], mat="skin", dens=.7, cap="own")      # lower rail of the cockpit door
            V = vent(s); O = np.array([on_hull(s)(*p)[0] for p in V]); B = O * A(1, 1, 1) - A(s * .20, 0, 0); c_ = lambda P: np.concatenate([P, P[:1]])          # vent opening: frame, duct, flap
            rm = np.array([[p[0] + s * .012, *(p[1:] + norm(p[1:] - O[:, 1:].mean(0)) * .022)] for p in O]); m.bake(("body",), "skin", lambda t: grid(t, [c_(rm + (rm - O) * A(0, .12, .12) - A(s * .02, 0, 0)), c_(rm), c_(O + A(s * .006, 0, 0)), c_(O - A(s * .02, 0, 0) - (rm - O) * A(0, .2, .2))], "ventr", (.05, 1.4), flip=s > 0, crease=40))
            grid(m, [c_(O), c_(B)], "ventb", (.20, 1.4), mat="dark", dens=.5, flip=s > 0); m.c.add("ventk", .4, .4, "ext", "dark", .4); fan(m, B, B.mean(0), (s, 0, 0), "ventk", "ext"); zc, yc = V.mean(0); h_ = np.ptp(V[:, 1]) * .47
            [grid(m, [[(s * (hull_x(y, zc) - d), y, zc - e) for y in np.linspace(yc - h_, yc + h_, 5)] for d, e in ((.02, .06), (.06, .02), (.17, -.02))], "ventv", (.2, .6), mat="metal", dens=.6, flip=fl) for fl in (False, True)]
            q = [np.array(p) * [-s, 1, 1] for p in (HB[1], HB[2], HR[2], HR[1])]; nn = norm(np.cross(q[1] - q[0], q[3] - q[0])); nn = nn * np.sign(nn[2]); on = lambda u, v, d: (1 - v) * ((1 - u) * q[0] + u * q[1]) + v * ((1 - u) * q[3] + u * q[2]) + nn * d       # point on the pane beside the middle one, d - gap
            lathe(m, [(-.007, .019), (.020, .017), (.026, .010), (.027, 0)], 7, "wiperm", tuple(nn), on(0, .50, .004), mat="black", dens=1.); tube(m, [on(0, .50, .024), on(.055, .60, .026), on(.105, .72, .016)], .006, 4, "wiper", "ext", "black", cap=True); tube(m, [on(.115, .54, .010), on(.095, .92, .010)], .007, 4, "wiperb", "ext", "black", cap=True)          # the motor sits half way up the post, the blade points up beside it (photos 65, 107, 228)
            lathe(m, [(-.01, 0), (0, .03), (.045, .03), (.068, .018), (.08, 0)], 10, "nav" + "LR"[s > 0], (s, 0, 0), (s * STAB[1][0], STAB[1][4], -9.88), mat="nav" + "LR"[s > 0], dens=1.2, crease=70)
            hx = lambda y, d: s * (hull_x(y, -1.75) + d); tube(m, [(hx(1.02, -.012), 1.02, -1.6), (hx(1.05, .045), 1.05, -1.6), (hx(1.05, .045), 1.05, -1.9), (hx(1.02, -.012), 1.02, -1.9)], .011, 4, "hold")
        lathe(m, [(-.085, 0), (-.07, .020), (-.02, .034), (.04, .032), (.075, .018), (.085, 0)], 7, "skidp", (0, -.12, 1), (0, .005, -10.84), dens=1.)
        for z in (-5.30, -7.67):          # aerials of the radio altimeter: a disc on a short post
            q = float(np.interp(-z, [-b[0] for b in BOOM], [b[1] - b[3] for b in BOOM])); tube(m, [(0, q + .02, z), (0, q - .14, z)], .009, 4, "ant"); lathe(m, [(-.008, 0), (-.004, .070), (.004, .070), (.011, .005)], 10, "antd", (0, 1, 0), (0, q - .14, z), dens=1.)
        y0, y1, z0 = float(ring(-3.45, [90], 1)[0, 1]) - .02, 2.18, -3.45; grid(m, [[(0, y, z0 + c), (.30 * c * .55, y, z0), (0, y, z0 - c), (-.30 * c * .55, y, z0), (0, y, z0 + c)] for y, c in ((y0, .040), (y1, .016))], "ant2", (.60, .20), mat="skin", dens=1., crease=20); away(m, (0, (y0 + y1) / 2, z0)); poly(m, [(0, y1, z0 + .016), (.00264, y1, z0), (0, y1, z0 - .016), (-.00264, y1, z0)], "ant2t", (0, 1, 0), mat="skin")          # tapered mast (photos 104, nm06)
        y2 = float(_crest(1.12)[0]); tube(m, [(0, y2 - .02, -1.12), (0, y2 + .12, -1.12)], .010, 4, "mast", cap=True); tube(m, [(0, y1 - .02, z0 + .01), (0, y2 + .105, -1.12)], .004, 3, "wire")
        for s in (-1,):      # tubular step, on the left only (none on the right in any photo); stays behind z 1.70, the nose gear brace ends at z 1.80
            hp = lambda y, z: (s * (hull_x(y, z) - .01), y, z); q = lambda y, z: (s * .90, y, z); tube(m, [hp(-.70, 1.66), q(-1.33, 1.68)], .013, 6, "stepr", cap=True); tube(m, [q(-1.33, 1.70), q(-1.33, 1.42)], .015, 6, "stepb", cap=True); tube(m, [q(-1.33, 1.43), hp(-.70, 1.44)], .013, 6, "stepr", cap=True)
            tube(m, [q(-1.33, 1.43), q(-1.20, 1.13), q(-1.08, 1.12), q(-1.062, 1.415), q(-1.042, 1.436), hp(-.72, 1.36)], .011, 5, "stepl", cap=True)          # one bent pipe
        for y in (.36, -.38):          # the real door is hinged at its rear edge and has no rail: a strap on the skin and the eye with its pin (photo 7)
            x = hull_x(y, DOOR[1] - .07); cast(m, (-x - .002, y, DOOR[1] - .085), (.115, .042, .022), "dhinge", R=np.stack([A(0, 0, -1), A(0, 1, 0), A(-1, 0, 0)], 1), ch=.3, back=False, mat="skin", dens=1.); lathe(m, [(-.034, 0), (-.034, .014), (.034, .014), (.034, 0)], 7, "dhingep", (0, 1, 0), (-hull_x(y, DOOR[1] - .018) - .012, y, DOOR[1] - .018), mat="skin", dens=1.)


# --- inside ----------------------------------------------------------
CS = [(-.76, FLOOR), (-.925, -.30), (-.955, .30), (-.875, .71), (-.70, CEIL)]


def wallx(y): return float(np.interp(y, [q for _, q in CS], [-x for x, _ in CS]))


def cabin(m, lv, lvo=None):
    lvo = lv if lvo is None else lvo      # skin LOD around the door
    cabin_(m, lv, lvo)


def cabin_(m, lv, lvo):
    st = [1.15, .88, .42, -.02, -.47, -1.21, -1.34, -2.03, -2.16, -2.62, -3.35]; R = []
    for z in st:
        k = 1 if z > -3 else .66; l = [(x * k, (y if z > -3 or y > .35 else .35 - (.35 - y) * .55 / (.35 - FLOOR)), z) for x, y in CS]          # the rear floor is higher: the wall is squeezed evenly, a cut at one height left a ledge that flickered
        R.append(l + [(-x, y, z) for x, y, z in l[::-1]])
    ln = lambda i, j: DOOR[1] < (st[i] + st[i + 1]) / 2 < DOOR[0] and j < 3
    al = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.array(R[0]), axis=0), axis=1))])
    if lv: st_ = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10]; R = [R[i] for i in st_]; st = [st[i] for i in st_]
    half = Mesh(m.c); t = al / al[-1]; k = len(CS); L = [y for _, y in CS]
    for s in (-1, 1):
        sf = lambda z, y, s=s: (A(s * wallx(y), y, z), (1.15 - z) / 4.7, (lambda q: q if s < 0 else 1 - q)(float(np.interp(y, L, t[:k]))))
        pierced(half, R, [circle(z, y, PN if lv == 0 else 8) for z, y in (PORT if s < 0 else PORT_R)], sf, st, -s, "cabin", (4.7, al[-1]), cols=(0, k) if s < 0 else (k, 2 * k), sheet="int", mat="cabin", dens=.9, s=[(1.15 - z) / 4.7 for z in st], t=t, crease=35, skip=lambda i, j, s=s: (j > k - 1 if s < 0 else j < k) or ln(i, j))
    a, b = half.g; m.g.append([np.concatenate([a[0], b[0]]), np.concatenate([a[1], b[1]]), np.concatenate([a[2], b[2] + len(a[0])]), *a[3:]])
    F = [[(-r[0][0] * -1, r[0][1], r[0][2]), (-r[0][0], r[0][1], r[0][2])] for r in R]
    grid(m, F, "cfloor", (4.7, 1.55), "int", "floor", .9, s=[(1.15 - z) / 4.7 for z in st], flip=True, crease=25)
    poly(m, R[0], "cfront", (0, 0, -1), "int", "bulk", .8); poly(m, R[-1], "crear", (0, 0, 1), "int", "bulk", .6)
    doorway(m, lvo, lambda z, y: (A(-wallx(y), y, z), (1.15 - z) / 4.7, float(np.interp(y, L, t[:k]))))
    tl = lambda x, y: [A(x, y, sum(DOOR) / 2 + e * ((DOOR[0] - DOOR[1]) / 2 - DOORR + .03 + (x + .700) * .75)) for e in (-1, 1)]          # the tread plate on the sill. Its outer corners are cut off and its front stays within the skin: the shut door of the CAS versions lies only 1 cm outside of it
    r = [tl(-.700, FLOOR + .010), tl(-.793, FLOOR + .010), tl(-.770, FLOOR - .014), tl(-.700, FLOOR - .014)]; solid(m, [[*p, *q[::-1]] for p, q in zip(r, r[1:] + r[:1])] + [[q[e] for q in r] for e in (0, 1)], "tread", "int", "metalint", .8)
    for s, z0, z1, n in ((-1, 1.05, -1.02, 4), (1, 1.05, -2.15, 6)):
        n_ = "LR"[s > 0]; box(m, (s * .70, -.232, (z0 + z1) / 2), (.38, .046, z0 - z1), "bench" + n_, "int", "canvas", .7); box(m, (s * .905, -.061, (z0 + z1) / 2), (.030, .342, z0 - z1), "back" + n_, "int", "canvas", .6)      # closed boxes: visible from the end and from behind. The back reaches down to the middle of the seat board: no slit between them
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
    rw = [(.8415, .990, .43)] + [(-p[0] + .0015 * (n == 0), p[1] - .006, .43) for n, p in enumerate(roof_row(CK)[:-1] if lv == 0 else [roof_row(CK)[0], roof_row(CK)[3] - A(0, .012, 0)])]          # up to the roof, and 1 mm into the canopy sides, under the strap there: 5 mm short of them the sky showed in between
    poly(m, [(-.82, d, .43), (.82, d, .43)] + rw + [(0, HC[CK][1] - .006, .43)] + [(-a, b, q) for a, b, q in rw[::-1]], pre + "rear", (0, 0, 1), sh, r, .8)
    poly(m, [(-.70, y, 2.10), (.70, y, 2.10), *(((.40, 1.235, 2.045), (-.40, 1.235, 2.045)) if pre == "k" else ((.42, 1.24, 2.045), (-.42, 1.24, 2.045)))], pre + "front", (0, 0, -1), sh, l, .5, two=pre == "k")
    for s in (-1, 1):
        t = (STEP - HB[4][2]) / (HB[3][2] - HB[4][2]); q = W(s, 4) + (W(s, 3) - W(s, 4)) * t
        poly(m, [(s * .82, d, .42), (s * .82, d, STEP), q, W(s, 4), W(s, 5)], pre + "side3", (-s, 0, 0), sh, k, .8); poly(m, [(s * .80, y, STEP), (s * .76, y, 1.62), W(s, 3), q, (s * .82, d, STEP)], pre + "side", (-s, 0, 0), sh, k, .8)
        poly(m, [(s * .76, y, 1.62), (s * .55, y, 2.10)] + [W(s, k_) for k_ in (2, 3)], pre + "side2", (-s, 0, -.5), sh, l, .5)


def cockpit(m, lv=0):
    """Cockpit as seen from outside through the glass. The cockpit for the pilots themselves: pit.py."""
    shell(m, lv)
    for s in (-1, 1):
        x = s * .47; box(m, (x, .940, 1.15), (.44, .07, .46), "seatp", "int", "leather", .9); box(m, (x, 1.22, .87), (.43, .56, .09), "seatk", "int", "leather", .9, R=rot("x", -8))
        box(m, (x, .705, 1.30), (.36, .40, .05), "seatb", "int", "metalint", .6)
    R = rot("x", 12); BRD = ((.58, -.21), (.58, .03), (.47, .20), (-.47, .20), (-.58, .03), (-.58, -.21)); poly(m, [A(0, 1.13, 1.78) + R @ A(x, y, -.03) for x, y in BRD[::-1]], "panel", (0, 0, -1), "int", "panel", 1.7); poly(m, [A(0, 1.13, 1.78) + R @ A(x, y, -.03) for x, y in BRD], "panelb", (0, 0, 1), "int", "black", .3)          # the back of the board can be seen from outside, through the windshield
    grid(m, [[(k * .44, 1.343, 1.93), (k * .60, 1.343, 1.66), (k * .60, 1.378, 1.66), (k * .44, 1.378, 1.93), (k * .44, 1.343, 1.93)] for k in (-1, 1)], "glare", (1.42, .55), "int", "black", .7, t=[0, .44, .5, .94, 1], crease=30, flip=True)
    F = on_panes(lv, .010); c = 1 + (3 if lv < 2 else 1); mir = A(-1, 1, 1); a, q = A(-.44, 1.378, 1.93), A(-.60, 1.378, 1.66)          # black shelf from the visor of the panel to the foot of the glazing. It starts on the edge of the visor and ends on the panes, under the band of the frame: short of either, a light line showed in between
    poly(m, [a, F[1], F[0], F[1] * mir, a * mir], "shelf", (0, 1, 0), "int", "black", .5, two=True)
    for w in (A(1, 1, 1), mir): poly(m, [p * w for p in (a, *F[1:c + 1])], "shelf3", (0, 1, 0), "int", "black", .5, two=True); poly(m, [p * w for p in (A(-.600, 1.274, 1.745), a, *F[c:], q, a)], "shelf2", (w[0] * -.3, 1, 0), "int", "black", .5, two=True); poly(m, [p * w - A(0, y, 0) for p, y in ((a, 0), (q, 0), (q, .035), (a, .035))], "glaree", (w[0] * -1, 0, .6), "int", "black", .5)          # the second one goes through the place where the sight of the missile version stands, the last one closes the end of the visor
    box(m, (0, .78, 1.66), (.26, .56, .26), "console", "int", "console", 1.4, faces="xXzY")
    box(m, (0, 2.045, 1.05), (.34, .144, .46), "over", "int", "over", 1.4, faces="xXyzZ")


# --- LOD --------------------------------------------------------------
LEVELS, WLEVELS, FEW = (0, MID, 1, FAR, LAST), (0, 1, FAR, LAST), (290, 299)          # what the LODs of the hull and of the wreck are built from: each step drops about half of the triangles. PR has no vehicle with more than five and asks for less than 300 triangles in the last one (RealityDocs, Setting Cull and LOD Distances)
PLAIN = 2.5          # canopy for the collision of the soldiers: flat panes under the roof of level 2, whose edge fits the skin behind it
LEGS = ("wheelfar", "oleo", "nleg")          # not thinned in the last LOD: wheels and legs are so small against the hull that they would go first
SMALL = ("gask", "lidw", "hoodw", "net", "slat", "lring", "land", "vent", "gpipe", "gknob", "wiper_cap", "wiperb", "earlamp", "brktl", "brktp", "brktq", "hose2", "hosef", "dhingep", "antd", "mast", "wire", "gant", "hold")          # left out at MID: too small to see from 30 m, or the texture shows the same place


def middle(c):
    """LOD1: outline, windows, cabin and gondola of LOD0. No hood windows and vents cut into the skin (painted there anyway), no parts of a few centimetres, simple wheels."""
    m = Mesh(c); b = Mesh(c); drum(m, 0, door=True, hood=True, cut="ports"); boom(m, 0); fin(m, 0); hood(m, 0); ears(m, 0); cabin(m, 0); ports(m, 0, wallx); cockpit(m, 0); gondola(m, 0); gear(m, 1)
    bits(b, 0); m.g += [g for g in b.g if g[3] != "body" and g[4] != "glass"]; m.g = [g for g in m.g if not g[3].startswith(SMALL)]; return m


CULL = ("bleg", "ndome", "exh", "stepr", "stepb", "stepl", "nleg_cap", "nbr", "sillbar", "pitot", "ledge", "wiper", "collar", "ncol", "nfoot", "slatr", "brkt", "ant", "lring", "gearbox", "mastfair", "skid", "dhinge", "hbr", "hrail", "hose", "oleo_cap", "axle", "naxle", "fork_cap", "varm", "tgear", "fincap", "earlamp", "beacon", "tread", "gant", "glamp", "gpipe", "gknob", "stabL", "cycg_cap", "hold", "tailcap")          # parts, by the start of their name, whose hidden triangles are dropped.


def buried(m):
    """Drop triangles of small parts that lie inside other parts. A point counts as hidden only if in every direction a face turned to the viewer stands in front of it: the game does not draw faces from behind."""
    st = [g for g in m.g if not np.any(g[5]) and g[4] != "glass"]; G = [g for g in st if g[3].startswith(CULL) and len(g[2])]; W = {}; J = []; cut = 0
    for k in range(1, 25): W[k] = np.array([(1 / 3, 1 / 3, 1 / 3), (.8, .1, .1), (.1, .8, .1), (.1, .1, .8)] + [((i + .15) / (k + .45), (j + .15) / (k + .45), (k - i - j + .15) / (k + .45)) for i in range(k + 1) for j in range(k + 1 - i) if k > 1])
    for g in G:          # test points; a long triangle gets one every centimetre: a pin crosses its lugs and shows only between them
        for q in g[0][g[2]]: n = norm(np.cross(q[1] - q[0], q[2] - q[0])); J.append((W[int(np.clip(np.linalg.norm(q - np.roll(q, 1, 0), axis=1).max() / .01, 1, 24))] @ q + n * .0015, n))
    keep = seen(J, np.concatenate([g[0][g[2]] for g in st])); i = 0
    for g in G: k = keep[i:i + len(g[2])]; i += len(k); cut += int((~k).sum()); g[2] = g[2][k]
    m.g = [g for g in m.g if len(g[2])]; return cut


def weld(m, names=("roofL", "roofR", "win", "fin"), lim=32, round_=("roof",), wide=75):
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
    m = Mesh(c); w, lv = lv, min(lv, FAR)          # the last LOD starts from the shape of the one before it, with simple legs and wheels
    drum(m, lv, door=lv < 2, hood=lv < 2, cut=lv < 2); boom(m, lv); fin(m, lv); hood(m, lv); ears(m, lv)
    if lv < 2: bits(m, lv); cabin(m, lv); ports(m, lv, wallx); cockpit(m, lv)
    if w == FAR: bits(m, 1)
    if lv == 0: sticks(m, 1)
    gondola(m, lv); gear(m, w, merged=w >= 2); return m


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
    y, zz = P[:, 1] - 1.10, d
    o[:, 1] = 1.10 + y * np.cos(a) + zz * np.sin(a); z1 = zz * np.cos(a)
    o[:, 0] = P[:, 0] + z1 * np.sin(b); o[:, 2] = -5. + z1 * np.cos(b)
    sag = np.clip(P[:, 1] - 1.2, 0, 1) * np.clip((z + 4.1) / 1.8, 0, 1)          # roof sagged, less and less toward the tail boom
    o[:, 1] -= .35 * sag; r = np.radians(7.); x, y = o[:, 0].copy(), o[:, 1].copy()
    o[:, 0] = x * np.cos(r) - y * np.sin(r); o[:, 1] = x * np.sin(r) + y * np.cos(r) - .54
    return o


def wreck(c, lv):
    m = Mesh(c); L = lv = min(lv, FAR)
    drum(m, L, door=lv < 2, hood=lv < 2, cut="ports" if lv < 2 else False); boom(m, L, {0: (-4.7, -5.15, -5.6, -6.1, -6.7, -8.2, -9.0, -9.9), 1: (-5.0, -5.6, -8.8)}.get(lv, ())); fin(m, L); hood(m, L); gondola(m, L)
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
    """Blade along +Z; rotation is clockwise from above - leading edge toward +X. It begins as the bare steel spar, a flat box with bolts, and the trailing part starts with a slanting cut (photos 42, 62)."""
    box_ = [(-.012, 0), (-.012, .034), (.112, .034), (.112, 0), (.112, -.034), (-.012, -.034)]; full = [(-.36, 0), (0, .028), (.12, .032), (.17, 0), (.12, -.026), (0, -.022)]; nose = [(-.03, 0)] + full[1:]; thin = [(-.36, 0), (.08, .032), (.17, 0), (.08, -.026)]
    st = {0: [(1.0, box_), (1.56, box_), (1.57, nose), (1.82, full), (4.4, full), (7.5, full), (10.5, full)], 1: [(1.0, box_), (1.56, box_), (1.80, full), (5.8, full), (10.5, full)], 2: [(1.0, [(0, 0), (.055, .034), (.11, 0), (.055, -.034)]), (1.7, thin), (5.8, thin), (10.5, thin)], 3: [(0, [(-.06, 0), (.11, 0)]), (1.7, [(-.36, 0), (.17, 0)]), (10.5, [(-.36, 0), (.17, 0)])]}[lv]; G = []
    for q, n in st:
        tw = np.radians(4 - 5 * q / 10.5); y0 = -droop * (q / 10.5) ** 2; G.append([(x * np.cos(tw) + y * np.sin(tw), y0 + x * np.sin(tw) + y, q) for x, y in n + n[:1]])
    k = 1 if lv < 2 else 0; t = np.linspace(0, 1, len(G[0]))
    if k: grid(m, G[:2], "spar", (.56, .31), dens=1., mat="blade", t=t, crease=40, flip=False)
    grid(m, G[k:], "blade", (8.95, 1.15), dens=.52, mat="blade", s=[max(0, q - 1.56) / 8.94 for q, _ in st[k:]], t=t, crease=40, flip=False)
    if lv < 3: q = np.array(G[-1][:-1]); disc(m, q, q.mean(0), "bladetip", (.1, .3), mat="bladetip", flip=True); q = np.array(G[0][:-1]); disc(m, q, q.mean(0), "bladeroot", (.1, .2), flip=False)


def turned(m, n, ax):
    o = Mesh(m.c)
    for k in range(n):
        R = rot(ax, 360 / n * k); o.g += m.moved(lambda P: P @ R.T).g
    return o


def mainrotor(c, lv, blur=False):
    """Hub from photos 43, 56 and 62. One arm along +Z: forged beam, vertical hinge with its flat drum, drum of the pitch hinge, comb joint with two pins, then the spar of the blade."""
    m = Mesh(c); b = Mesh(c); Y, X_ = (0, 1, 0), (1, 0, 0)
    if not blur: blade(b, lv, .42)
    if lv == 0:
        cast(b, (0, .01, .25), (.15, .13, .32), "arm", ch=.22, back=False, dens=.9)
        lathe(b, [(-.115, 0), (-.110, .055), (-.085, .082), (.075, .086)], 12, "dcap2", Y, (0, .01, .43)); lathe(b, [(.072, .084), (.070, .112), (.085, .138), (.140, .142), (.160, .122), (.168, 0)], 14, "dcap", Y, (0, .01, .43))
        lathe(b, [(0, .060), (.012, .084), (.10, .084), (.108, .099), (.335, .099), (.345, .088), (.428, .088), (.432, 0)], 12, "grip", (0, 0, 1), (0, .01, .49)); cast(b, (.0145, .01, .960), (.207, .190, .125), "comb", ch=.10, dens=1.)          # on the axis of the sleeve and as high as it (photo 43), wide enough for the spar
        for y in (-.060, .060): lathe(b, [(-.124, 0), (-.124, .017), (.124, .017), (.124, 0)], 6, "pin", X_, (.0145, .01 + y, .968), dens=1.)
        cast(b, (.165, -.005, .655), (.052, .056, .36), "horn", ch=.25, R=rot("y", -20), dens=.9); tube(b, [(.2195, -.010, .516), (.225, -.318, .384)], .014, 6, "rod2"); lathe(b, [(-.034, 0), (-.030, .034), (.030, .034), (.034, 0)], 8, "eye", X_, (.225, -.325, .381), dens=1.); d = norm(A(.157, -.055, .242)); x = norm(np.cross(Y, d)); cast(b, (.1468, -.3069, .2651), (.05, .036, .288), "swarm", ch=.25, R=np.stack([x, np.cross(d, x), d], 1), dens=.9)          # from the turning ring of the swash plate down to the eye of the rod
        tube(b, [(-.112, .103, .425), (-.095, .105, .26), (-.06, .16, .12)], .013, 5, "damp", mat="black")
    elif lv == 1:
        tube(b, [(0, .01, .05), (0, .01, .92)], .088, 6, "grip", cap=True); lathe(b, [(-.11, 0), (-.10, .085), (.075, .11), (.14, .142), (.168, 0)], 8, "dcap", Y, (0, .01, .43)); box(b, (.0145, .01, .965), (.207, .190, .115), "comb")
    elif lv == 2: tube(b, [(0, 0, .05), (.03, 0, 1.03)], .06, 4, "grip", cap=True)
    m.g += turned(b, 4, "y").g
    if lv < 2:
        g = 14 if lv == 0 else 6
        lathe(m, [(-.44, .080), (-.16, .080), (-.145, .175), (.115, .175), (.135, .145), (.172, .140), (.175, 0)], g, "hub", Y, (0, 0, 0))
        lathe(m, [(.165, .128), (.19, .128), (.20, .108), (.27, .112), (.33, .104), (.385, .080), (.425, .045), (.44, 0)] if lv == 0 else [(.165, .12), (.30, .11), (.40, .065), (.44, 0)], g, "hubcap", Y, (0, 0, 0), mat="hubcap", dens=1.2)
        lathe(m, [(-.355, .10), (-.35, .205), (-.295, .212), (-.285, .150), (-.230, .125), (-.215, .080)] if lv == 0 else [(-.35, .20), (-.29, .20), (-.22, .08)], g, "swash", Y, (0, 0, 0))
    else: box(m, (0, -.2, 0), (.3, .7, .3), "hubfar", faces="xXzZY")          # goes down into the roof: the farthest hull has no gearbox there
    if lv == 2: lathe(m, [(.15, .11), (.32, .10), (.43, 0)], 5, "hubcap", Y, (0, 0, 0), mat="hubcap", dens=1.2)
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
    """Three broad wooden blades, each held by a bolted steel plate in the fork of its grip (photos 19, 20, 58)."""
    m = Mesh(c); b = Mesh(c)
    if not blur:          # distance from the axis, front edge, rear edge, half thickness
        st = [(.286, .030, -.030, .014), (.33, .115, -.085, .020), (.46, .150, -.135, .019), (1.25, .140, -.130, .012), (1.80, .115, -.095, .006)] if lv == 0 else [(.27, .06, -.06, .020), (.46, .150, -.135, .019), (1.80, .115, -.095, .006)] if lv == 1 else [(0, .05, -.05, 0), (.46, .150, -.135, 0), (1.80, .115, -.095, 0)]
        G = [[(h * y + .22 * (f + (e - f) * x), q, f + (e - f) * x) for x, y in (((0, 0), (.32, 1), (1, 0), (.32, -1), (0, 0)) if lv < 2 else ((0, 0), (1, 0), (0, 0)))] for q, f, e, h in st]
        grid(b, G, "tblade", (1.60, .62), mat="tblade", s=[max(0, q[0] - .25) / 1.55 for q in st], t=np.linspace(0, 1, len(G[0])), crease=40, flip=True)
    if not blur and lv < 2: q = np.array(G[0][:-1]); disc(b, q, q.mean(0), "troot", (.05, .1), flip=True); q = np.array(G[-1][:-1]); disc(b, q, q.mean(0), "ttip", (.05, .1), flip=False)
    if lv == 0: lathe(b, [(.02, .040), (.10, .040), (.105, .058), (.19, .058), (.205, .046), (.290, .042), (.294, 0)], 10, "tgrip", (0, 1, 0), (0, 0, 0))
    elif lv == 1: tube(b, [(0, .02, 0), (0, .29, 0)], .045, 5, "tgrip", cap=True)
    m.g += turned(b, 3, "x").g
    if lv < 2: lathe(m, [(-.08, 0), (-.075, .055), (-.055, .078), (.045, .078), (.062, .055), (.092, .040), (.098, 0)] if lv == 0 else [(-.08, 0), (-.05, .08), (.05, .08), (.095, 0)], 12 if lv == 0 else 5, "thub", (1, 0, 0), (0, 0, 0))
    else: lathe(m, [(-TAIL[0], .045), (-.06, .075), (.06, .075), (.09, 0)], 4, "thub", (1, 0, 0), (0, 0, 0))          # its shaft reaches the middle of the fin: the farthest hull has no gearbox, and its fin is a single sheet
    if blur: disk(m, R_TAIL, "x", 1, 12 if lv < 2 else 8, .02)
    return m
