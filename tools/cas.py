"""CAS versions of the Mi-4 in one folder, mil_ahe_mi4: S-5 rockets, 9M17M Falanga missiles, both together, and the April Fools one with 40 pods. All have the cabin door shut. python3 mil_the_mi4/tools/cas.py (after build.py)
The transport is only read: its body, collision, rotors, engine and wings are shared by name, as ru_ahe_ka29t shares ka29t_*. Pods and rockets are the stock PR ones, the missile is our own, see falanga.py. Never writes to the game folder."""
import re, zipfile
from pathlib import Path
import numpy as np
from bf2map import colmesh as C
import build as B, conf, falanga as F, hipoly, meshlib as L, model as M, paint
from meshlib import Mesh, Charts, thin
from prims import box, tube, lathe, grid, earcut, inset, relax, solid, cast, norm

A3 = lambda *q: np.array(q, float)
GUN = "mil_ahe_mi4_ubt"
ROOT = Path(__file__).parents[2]; T = conf.N; A = "mil_ahe_mi4"; AIR = ROOT / "mil_the_mi4/objects/vehicles/air"; OUT = AIR / A; CAS = ROOT / "work/reference/cas/vehicles/air"; O = "ObjectTemplate."
S5, AT, MX, AF = A + "_s5", A + "_9m17", A + "_mixed", A + "_aprilfools"; ALL = (S5, AT, MX, AF); ROCKETS, MISSILES = (S5, MX, AF), (AT, MX); POD, MIS = "ru_ub32_57mm", F.GEO
NAME = {S5: "Mi-4 Hound CAS S-5", AT: "Mi-4 Hound CAS 9M17", MX: "Mi-4 Hound CAS S-5/9M17", AF: "Mi-4 Hound CAS 40xS-5"}
HUD_S5, HUD_AT = 59710, 60502                                       # packed by hud.py
ZP, YP = .35, -.62; BEAM = -.24; ZB = (-.10, .80)                   # pods: centre along the machine and height; beam height; the two frames
COL = [1.50 + .53 * i for i in range(20)]       # April Fools: 20 pods a side in one line, a wing wider than the rotor
HOOKS = (.08, .56)                                      # z of the two hooks of a pod, both over its straight part
APEX = (.80, .20)                                       # y, z of the bracket: a frame between the two portholes (z .64 and -.24), above their rims
XP, XM, XV = (2.10, 1.50), (2.08, 1.36), 1.78          # one frame for all three (asked by the user): places of the pods under it, of the missiles on top of it (as on the Mi-4AV) and of the V tubes. Empty places stay empty
PODS = {S5: [(x, YP, ZP) for x in XP], AF: [(x, YP, ZP) for x in COL[::-1]], MX: [(XP[1], YP, ZP)]}
ZR, YR, WR = -.61, -.02, .0375                          # launch rails: rear end, top of the guides, half width; measured on a straightened photo of the Mi-8TV, 1.758 m long
UNDER = ([(0, .048), (.200, .060), (.360, .155), (1.104, .155), (1.330, .078), (1.624, .065), (1.758, .030)], [(0, .048), (.360, .155), (1.104, .155), (1.330, .078), (1.758, .034)], [(0, .048), (.360, .155), (1.104, .155), (1.758, .045)])          # lower edge by level: distance from the rear end, depth below the guides
AXIS, TAIL = YR + .075, ZR + .012                       # the missile lies on the guides with the bands of its body, its tail level with the end of the rail
MISS = {AT: [(x, AXIS, TAIL + F.MID) for x in XM], MX: [(XM[0], AXIS, TAIL + F.MID)]}
VISOR = A3(.60, 1.445, 1.50); EYE = (.47, 1.68, 1.84); SEAT = np.array([.47, .97, 1.18])
v = conf.v


# --- racks ------------------------------------------------------------
def door(m, lv):
    """The cabin door, shut: a panel on the curve of the skin, 1 cm proud, with a round window. The body of the transport has no door. Photos of Vantaa: hinged at the rear edge, one window, a handle in front."""
    c = m.c; c.add("door", .974, 1.46, "ext", "door", 1.); c.add("doorin", .974, 1.46, "ext", "doorin", .35); hull = M.on_hull(-1); z1, z0 = M.DOOR; y0, y1 = M.DOORY; sf = lambda d: lambda z, y: (hull(z, y)[0] - A3(d, 0, 0), (z1 + .012 - z) / .974, (y1 + .026 - y) / 1.46)          # the panel is 12 mm larger than the doorway all round
    O = []; q = M.doorline(-.012, (6, 4, 3)[lv])          # the edge lies on the skin around the doorway: a door cut to fit left cracks in the corners
    for a, b in zip(q, np.roll(q, -1, 0)): n = max(1, int(np.linalg.norm(b - a) / (.22, .3, .5)[lv])); O += [a + (b - a) * i / n for i in range(n)]
    h = M.circle(M.PORT_R[2][0], M.PORT_R[2][1], (M.PN, 8, 6)[lv]); hs = [h] if lv < 2 else []; U, F = earcut(O, hs)
    if lv == 0:          # even mesh: a ring of points around the window and rows on the curve below it
        wz, wy = M.PORT_R[2]; low = wy - .32; n = 4; U, F = inset(U, F, [*M.circle(wz, wy, 7, .285)] + [(z0 + (z1 - z0) * a, y0 + (low - y0) * (i + 1) / (n + .6)) for i in range(n) for a in ((.33, .67) if i % 2 else (.2, .5, .8))])
    for ch, d, sg in (("door", .010 if lv < 2 else .032, -1), ("doorin", -.030, 1))[:1 if lv == 2 else 2]:          # the far door stands clear of the coarse hulls of LOD 3 and 4, which bulge up to 18 mm through it
        f = sf(d); V = [f(*u) for u in U]; P, S, G = relax(U, np.array([v[0] for v in V]), np.array([v[1:] for v in V]), F, f, (.008, .02, .05)[lv]); w = np.cross(P[G[:, 1]] - P[G[:, 0]], P[G[:, 2]] - P[G[:, 0]])[:, 0]; G = np.where((w * sg < 0)[:, None], G[:, ::-1], G); m.add(P, S, G, ch, "ext", 0, 40)
    if lv == 2: return
    loop = lambda Q, d: np.array([sf(d)(*u)[0] for u in np.concatenate([Q, Q[:1]])]); E = [loop(np.array(O), .010), loop(np.array(O), -.030)]; grid(m, E, "dedge", (.04, 4.4), mat="door", dens=.4); M.away(m, (-.98, .03, sum(M.DOOR) / 2)); grid(m, [loop(h, .010), loop(h, -.030)], "dhole", (.04, 1.2), mat="door", dens=.4); g = m.g[-1]; T_ = g[0][g[2]]; n_ = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]); mid = A3(-1, h[:, 1].mean(), h[:, 0].mean())
    if np.einsum("ij,ij->", n_ * A3(0, 1, 1), T_.mean(1) - mid) > 0: g[2] = g[2][:, ::-1]
    if lv: R = loop(h, .012)[:-1]; M.fan(m, R, R.mean(0) - A3(.010, 0, 0), (-1, 0, 0))
    else:
        M.porthole(m, lambda *q: sf(.010)(*q)[0], *M.PORT_R[2], M.PN, -1, "dring"); y, z = -.06, z1 - .10; x = float(M.hull_x(y, z)); box(m, (-x - .030, y, z), (.030, .030, .13), "dhandle", mat="metal"); box(m, (-x - .016, y, z + .040), (.030, .05, .04), "dhandle2", mat="metal")
        for y in (.36, -.38): box(m, (-float(M.hull_x(y, z0)) - .020, y, z0 + .03), (.030, .05, .10), "dhin", mat="metal")


def visor(m, lv):
    """Sight of the missile operator, inside the cockpit as on the Mi-4AV: a periscope on a bracket of the instrument panel, to the right of his eyes. Built of blocks like the gunner's sight of the PR Mi-24. The sight camera looks out of the windshield in front of him."""
    p = VISOR; b = lambda *q: p + A3(*q); foot = A3(.600, 1.272, 1.745); N_ = norm(A3(.70, .71, 0)); RF = np.stack([norm(np.cross(N_, (0, 0, 1))), A3(0, 0, 1), N_], 1); RF[:, 0] *= np.sign(np.linalg.det(RF)); ax = norm(A3(-.30, .30, -.90)); e = b(-.004, .004, -.070)          # the panel slopes at 45 degrees there
    if lv:
        box(m, p, (.080, .090, .15), "vbody1", dens=1); lathe(m, [(0, .026), (.050, .026), (.075, .035), (.066, 0)], 6, "vcup1", ax, e, mat="rubber"); tube(m, [b(0, -.04, .05), foot], .013, 5, "vpost"); return
    n = 12; D = 2.2
    cast(m, p, (.080, .078, .150), "vbody", ch=.16, bevel=.007, dens=D); cast(m, b(0, .050, .022), (.058, .040, .092), "vhead", ch=.18, bevel=.006, dens=D); cast(m, b(0, -.046, .018), (.050, .022, .080), "vbase", ch=.15, bevel=.004, dens=D)          # body, prism housing on top, mounting block
    lathe(m, [(0, .034), (.010, .034), (.010, .026), (.022, .026), (.022, .030), (.036, .030), (.036, .025), (.048, .025)], n, "vtube", ax, e, dens=D, crease=30)          # flange, tube, focusing ring
    lathe(m, [(.044, .0245), (.050, .031), (.066, .037), (.074, .0385), (.076, .035), (.066, .030), (.052, .023)], n, "vcup", ax, e, mat="rubber", dens=D, crease=60); lathe(m, [(.052, .0235), (.055, .014), (.056, 0)], n, "veye", ax, e, mat="lens", dens=D, crease=80)          # hollow eyecup, the lens at its bottom
    lathe(m, [(0, .029), (.030, .029), (.033, .026), (.024, .023), (.010, .022)], n, "vhood", (0, 0, 1), b(0, .004, .072), dens=D, crease=30); lathe(m, [(0, .0225), (.003, 0)], n, "vlens", (0, 0, 1), b(0, .004, .083), mat="lens", dens=D)
    for s in (-1, 1): lathe(m, [(0, .019), (.006, .019), (.006, .016), (.020, .016), (.022, 0)], 9, "vknob", (s, 0, 0), b(s * .039, -.002, .020), dens=D, crease=30)          # aiming drums on both sides
    lathe(m, [(0, .010), (.012, .010), (.014, 0)], 8, "vcap", (0, 1, 0), b(.012, .069, .040), dens=D, crease=30)
    cast(m, foot + N_ * .004, (.085, .080, .014), "vfoot", R=RF, ch=.18, bevel=.003, back=False, dens=D)
    for i in (-1, 1):
        for j in (-1, 1): m.bake(("vfoot",), "bolt", lambda t: M.bolt(t, N_, foot + N_ * .011 + RF[:, 0] * .030 * i + RF[:, 1] * .028 * j, .0065, .005))
    k = b(0, -.075, .070); tube(m, [foot + N_ * .006, foot + N_ * .030 + A3(0, .012, -.030), k], .014, 9, "vpost", dens=D); lathe(m, [(-.026, 0), (-.026, .018), (.026, .018), (.026, 0)], 9, "vpivot", (1, 0, 0), k, dens=D, crease=30)          # post with a hinge under the mounting block
    for s in (-1, 1): solid(m, [[b(s * x, *q) for q in ((-.050, -.005), (-.050, .055), (-.084, .080), (-.084, .060))] for x in (.024, .033)] + [[b(s * x, *q) for x, q in ((.024, u), (.033, u), (.033, w), (.024, w))] for u, w in (((-.050, -.005), (-.084, .060)), ((-.084, .060), (-.084, .080)), ((-.084, .080), (-.050, .055)), ((-.050, .055), (-.050, -.005)))], "vcheek", dens=D)          # two cheeks of the hinge
    tube(m, [b(.026, -.026, .034), b(.046, -.085, .075), b(.040, -.130, .150), foot + A3(.040, -.040, .015) - N_ * .03], .0055, 6, "vcable", mat="rubber", dens=D)


def frame(s, y, z):
    """Point of the skin and axes of a plate lying on it: across (up the side), along the machine, outwards."""
    x = float(M.hull_x(y, z)); d = (float(M.hull_x(y + .05, z)) - float(M.hull_x(y - .05, z))) / .10; u = norm(A3(s * d, 1, 0)); n = norm(A3(s, -d, 0)); w = np.cross(n, u); return A3(s * x, y, z), np.stack([u, w, n], 1)


def plate(m, s, y, z, size, ch, lv, bolts=True):
    """Fixing plate on the skin: follows its slope, cut corners, bolts."""
    o, R = frame(s, y, z); h = .016
    if lv: cast(m, o - R[:, 2] * .006, (*size, .044), ch, R=R, ch=.22, back=False); return o + R[:, 2] * h, R
    cast(m, o - R[:, 2] * .004, (*size, .040), ch, R=R, ch=.22, back=False)
    for i in (-1, 1) if bolts else ():
        for j in (-1, 1): m.bake((ch,), "bolt", lambda t: M.bolt(t, R[:, 2], o + R[:, 2] * h + R[:, 0] * i * (size[0] / 2 - .030) + R[:, 1] * j * (size[1] / 2 - .030), .013, .010))
    return o + R[:, 2] * h, R


def joint(m, p, d, n, h, ch, lv, r=.036, w=.030):
    """Hinge at p: a pin between two cheeks that stand on a base h below (n - normal of the base), and a sleeve on the tube leaving along d."""
    d, n = norm(d), norm(n); a = norm(np.cross(d, n)); n = np.cross(a, d) if abs(n @ a) > .99 else norm(n - a * (n @ a)); t = np.cross(n, a); lathe(m, [(-.018, 0)] * (lv == 0) + [(0, r), (.13, r), (.13, .026)], 7 if lv == 0 else 5, ch + "s", d, p, dens=1, crease=40)          # its end behind the pin is closed
    if lv: return
    lathe(m, [(-w - .016, 0), (-w - .016, r * .62), (w + .016, r * .62), (w + .016, 0)], 6, ch + "p", a, p, dens=1, crease=30)
    for s in (-1, 1):
        q = lambda x: [p - n * (h + .006) - t * r * 2.0 + a * x, p - n * (h + .006) + t * r * 2.0 + a * x, p + (t * .75 + n * .75) * r + a * x, p + (-t * .75 + n * .75) * r + a * x]; A_, B_ = q(s * w), q(s * (w + .010)); solid(m, [A_, B_] + [[A_[i], A_[(i + 1) % 4], B_[(i + 1) % 4], B_[i]] for i in ((0, 1, 2, 3) if ch == "lug" else (1, 2, 3))], ch + "c")          # on the bars the cheeks stand out over the edges and are seen from below too


def bar(m, c, size, ch, dens=.55):
    """Long square bar: its four sides lie under one another on the UV, so nothing is squeezed."""
    c, (x, y, z) = A3(*c), A3(*size) / 2; solid(m, [[c + (a * x, b * y, d * z) for a, b, d in q] for q in (((s, -1, -1), (s, 1, -1), (s, 1, 1), (s, -1, 1)) for s in (-1, 1))] + [[c + (a * x, b * y, d * z) for a, b, d in q] for q in (((-1, s, -1), (1, s, -1), (1, s, 1), (-1, s, 1)) for s in (-1, 1))] + [[c + (a * x, b * y, d * z) for a, b, d in q] for q in (((-1, -1, s), (1, -1, s), (1, 1, s), (-1, 1, s)) for s in (-1, 1))], ch, dens=dens)


def hanger(m, x, lv, many=False):
    """Holder of one pod: a carrier under both frame bars and two hooks that enter the straight part of the pod. The nose of the pod narrows under the front bar, so a holder there would hang in the air."""
    top, pod = BEAM - .033, YP + .24
    if lv == 2: bar(m, (x, (top + pod) / 2 - .004, .30), (.07, top - pod + .008, 1.0), "carrier"); return
    bar(m, (x, top - .028, sum(ZB) / 2), (.07, .056, ZB[1] - ZB[0] + .14), "carrier"); y0 = top - .054
    for z in HOOKS if not (many and lv) else (sum(HOOKS) / 2,):
        box(m, (x, (y0 + pod - .012) / 2, z), (.046, y0 - pod + .012, .11), "hook", dens=1)
        if lv or many: continue
        for q in (-1, 1):          # side stops press on the pod
            a = np.radians(30) * q; n_ = A3(np.sin(a), np.cos(a), 0); e = A3(x, YP, z) + n_ * .243; tube(m, [A3(x + q * .030, top - .040, z), e - n_ * .002], .011, 5, "stop"); lathe(m, [(-.010, 0), (-.010, .026), (.010, .024), (.014, 0)], 6, "stopp", n_, e, crease=30)


def sheet(m, Q, at, chart, size, out, dens=1.):
    """Flat face with any outline Q (metres on the sheet), at(a, b) gives the points."""
    U, G = earcut(Q); m.c.add(chart, *size, "ext", "metal", dens); m.add([at(*u) for u in U], U / size, G, chart, "ext", 0, 30); F.outward(m, out)


def curve(P, n):
    """Smooth line through the points, n[i] steps between two of them."""
    P = np.array(P, float); Q = np.concatenate([2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); o = []
    for i, k in enumerate(n): a, b, c, d = Q[i:i + 4]; o += [b + .5 * t * (c - a + t * (2 * a - 5 * b + 4 * c - d + t * (3 * (b - c) + d - a))) for t in np.arange(k) / k]
    return o + [P[-1]]


def rail(m, s, x, lv):
    """Launch rail of the Falanga: a deep sheet metal beam that runs out into a thin nose, a guide on each upper edge, the plug behind the missile with its hoses, the junction box on the outer side."""
    q = UNDER[lv]; E = q[-1][0]; x = s * x; g = .016; zt = TAIL
    for e in (-1, 1): sheet(m, [(0, 0), *q, (E, 0)], lambda u, d: (x + e * WR, YR - d, ZR + u), "rside", (E, .156), (e, 0, 0), 1.15)
    grid(m, [[(x + e * WR, YR - d, ZR + u) for e in (-1, 1)] for u, d in q], "rbot", (1.82, .076), mat="metal", crease=20, s=np.interp([u for u, _ in q], (0, E), (0, 1))); F.outward(m, (0, -1, 0))
    top = [(-WR, 0), (-WR + g, 0), (-WR + g, .012), (WR - g, .012), (WR - g, 0), (WR, 0)] if lv == 0 else [(-WR, 0), (WR, 0)]; w = np.concatenate([[0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(top, top[1:])])]); grid(m, [[(x + a, YR - d, ZR + u) for a, d in top] for u in (0, E)], "rtop", (E, .099), mat="metal", crease=20, t=w / w[-1]); F.outward(m, (0, 1, 0))
    for u, d in (q[0], q[-1]): sheet(m, [(a + WR, b) for a, b in top] + [(2 * WR, d), (0, d)], lambda a, b: (x + a - WR, YR - b, ZR + u), "rend", (.076, .050), (0, 0, 1 if u else -1))
    if lv == 2: return
    lathe(m, [(-.056, 0), (-.056, .060), (.010, .066), (.010, .050), (-.022, 0)] if lv == 0 else [(-.056, 0), (-.056, .064), (.010, .066)], (8, 5)[lv], "plug", (0, 0, 1), (x, AXIS, zt), dens=1, crease=50 if lv == 0 else 80)          # it stays behind when the missile leaves
    box(m, (x + s * (WR + .024), YR - .166, ZR + .765), (.048, .086, .125), "rbox", dens=1)          # it hangs lower than the rail, so its inner side is seen from below
    for z, d in ((ZB[0], .120), (ZB[1], .045)):          # two cheeks on every bar of the frame hold the rail
        for e in (-1, 1) if lv == 0 else (s,): y0, y1 = BEAM + .035, YR - d; box(m, (x + e * (WR + .004), (y0 + y1) / 2, z), (.008, y1 - y0, .070), "clamp" + "ab"[z > 0], dens=1, faces="xXYzZ")
    if lv: return
    box(m, (x, (YR - .060 + AXIS - .060) / 2, ZR - .012), (.034, AXIS - YR, .024), "plugb", dens=1)
    p = lambda a, y, z: (x + s * a, y, z); H = curve([p(.026, AXIS + .004, zt - .050), p(.036, AXIS - .004, zt - .095), p(.050, YR - .085, zt - .135), p(.056, YR - .200, zt - .085), p(.060, YR - .185, zt + .020), p(.058, YR - .095, zt + .100), p(.053, YR - .070, zt + .190), p(.052, YR - .135, ZR + .390), p(.055, YR - .150, ZR + .710)], (1, 2, 2, 2, 2, 2, 2, 1))
    for i, Q in enumerate((H, [p(.055, YR - .180, ZR + .710), p(.056, YR - .176, ZR + .590), p(.056, YR - .200, ZR + .520)], [p(.055, YR - .165, ZR + .820), p(.060, YR - .183, ZR + 1.060), p(.040, YR - .216, ZB[1] - .030)])): tube(m, Q, .0085, 3, "hose" + "abc"[i], mat="hose", dens=.8)          # hoses in a metal braid: a loop to the plug, one into each bar of the frame


def racks(c, k, lv):
    """Tube and box frame bolted to the hull. lv 0..2."""
    m = Mesh(c); n = (8, 5, 3)[lv]
    c.add("beam40", .95, .22, "ext", "metal", 1); c.add("stay40", .75, .11, "ext", "metal", 1)          # up to 11 m long, in plain paint: only these are squeezed on the UV
    for s in (-1, 1):
        ap, RA = plate(m, s, *APEX, (.17, .27), "apex", lv)          # the bracket of the V
        for z in ZB:
            hx = lambda y: float(M.hull_x(y, z)) - .04
            xs = COL if k == AF else XP; end = max(xs); st = "stay40" if k == AF else "stay"; x0 = hx(BEAM); bar(m, (s * (x0 + end + .14) / 2, BEAM, z), (end + .14 - x0, .07, .07), "beam40" if k == AF else "beam")
            for x in ((COL[1], COL[10], COL[19]) if k == AF else (XV,)):          # photos of the Mi-4AV: two thick tubes in a V from ONE bracket between the portholes, above them. The long row needs two more
                sz = 1 if z > APEX[1] else -1; top = ap + RA[:, 2] * .050 + RA[:, 1] * (.062 * sz * np.sign(RA[2, 1])); out = A3(s * x, BEAM + .085, z); d = norm(out - top); own = x == (COL[1] if k == AF else XV); tube(m, [out, top + d * .05], .030, n, st, dens=.6, cap=not own and lv == 0)          # only one of the tubes has a sleeve on the pin, the others end beside it
                if own: joint(m, top, d, RA[:, 2], .050, "apexj", lv)
                if lv < 2: joint(m, out, -d, A3(0, 1, 0), .050, "lug", lv)
            if lv < 2:
                o, R = plate(m, s, BEAM, z, (.24, .17), "pad", lv)
                for u in (-1, 1):          # corner plates above and below the bar carry it at an angle
                    q = lambda c_: [A3(o[0] - s * .012, BEAM + u * .034, z + c_), A3(s * (abs(o[0]) + .15), BEAM + u * .034, z + c_), A3(s * (abs(o[0]) + .15), BEAM + u * .046, z + c_), A3(o[0] - s * .012, BEAM + u * .105, z + c_)]; A_, B_ = q(-.007), q(.007); solid(m, [A_, B_, [A_[1], A_[2], B_[2], B_[1]], [A_[2], A_[3], B_[3], B_[2]]], "gusset" + "ab"[z > 0])
                f, R = plate(m, s, -.690, z, (.15, .13), "sole", lv, bolts=False); f = f + R[:, 2] * .042; d = norm(A3(s * 1.17, BEAM - .02, z) - f); tube(m, [A3(s * 1.17, BEAM - .02, z), f + d * .05], .026, n, "strut", dens=.8); joint(m, f, d, R[:, 2], .042, "footj", lv, r=.031, w=.026)
        if k != AF or lv < 2:
            for x in COL if k == AF else XP: hanger(m, s * x, lv, k == AF)
        if k == AF:
            for x in [COL[i] + .265 for i in range(3, 19, 4)] + [end + .114]: bar(m, (s * x, BEAM, sum(ZB) / 2), (.05, .07, ZB[1] - ZB[0]), "post40")          # ribs between the two spars, the last one closes their ends
        for x in XM if k != AF else ():          # missile rails on top of the frame
            rail(m, s, x, lv)
    door(m, lv)
    if k in MISSILES and lv < 2: visor(m, lv)
    return m


def texture(c, ms, W=512):
    lv = [(m, i) for q in ms.values() for i, m in enumerate(q)]; s = c.pack("ext", W, W, lv, ROOT / "work/mi4uv/cas"); print("racks: %.0f pixels per metre, %.0f %% filled" % (s, 100 * c.used["ext"]))
    names, P3, N3, K = paint.texels(c, [(m, {}) for m, _ in lv], "ext", W, W); paint.remember("racks", P3, K, names); m = K >= 0; P, N, k = P3[m], N3[m], K[m]; nm = np.array(names)[k]
    f = paint.Noise(5); g = f.fbm(P, 3., 4)[:, None]; fine = f.fbm(P + 7, 16., 3)[:, None]; col = (paint.GREEN * .88 if paint.SCHEME == "mil" else paint.VGREEN * .92) * (1 + (g - .5) * .16 + (fine - .5) * .06); gl = np.full(len(P), 45.)
    rz, rd = P[:, 2] - ZR, YR - P[:, 1]; sm, ln = paint.sm, lambda q, w: np.exp(-(q / w) ** 2); side, top = nm == "rside", nm == "rtop"; bare = np.where(top & (rd < .010), .8, 0.); col[np.char.startswith(nm.astype(str), "r")] *= 1.06; col = col * (1 - bare[:, None]) + np.array([98, 98, 94]) * (.92 + .16 * fine) * bare[:, None]; gl += 60 * bare
    vis = np.char.startswith(nm.astype(str), "v"); w_ = (f.fbm(P + 3, 60., 3)[:, None] - .5); col[vis] = (A3(50, 56, 50) * (1 + w_ * .30))[vis]; gl[vis] = 55; is_ = lambda *a: np.isin(nm, a)
    q = is_("vhead", "vhood", "vtube", "vknob", "vcap"); col[q] = (A3(34, 35, 34) * (1 + w_ * .35))[q]; q = is_("vcup", "vcup1", "vcable"); col[q] = (A3(22, 22, 21) * (1 + w_ * .3))[q]; gl[q] = 16; q = is_("vpivot", "vbolt", "vpost"); col[q] = (A3(92, 94, 90) * (1 + w_ * .4))[q]; gl[q] = 95
    d = P - VISOR; r_ = lambda v, c0, w: np.abs(v - c0) < w          # screws, a data plate and marks on the aiming drums, as on the instruments of the cockpit
    for y, z in ((.027, .058), (.027, -.058), (-.027, .058), (-.027, -.058)): h = np.hypot(d[:, 1] - y, d[:, 2] - z); q = is_("vbody") & (h < .0050); col[q] = (118, 120, 114); q = is_("vbody") & (h >= .0050) & (h < .0068); col[q] = (24, 26, 24)
    q = is_("vbody") & (N[:, 0] < -.8) & r_(d[:, 1], .012, .010) & r_(d[:, 2], -.030, .019); col[q] = (150, 148, 132); q &= (np.abs(((d[:, 1] - .012) / .0065) % 1 - .5) < .22) & r_(d[:, 2], -.030, .015); col[q] = (40, 40, 38)
    q = is_("vknob") & (np.abs(N[:, 0]) < .5) & (np.sin(np.arctan2(d[:, 1] + .002, d[:, 2] - .020) * 20) > .55); col[q] = (120, 121, 114)
    E = d - A3(-.004, .004, -.070); q = is_("vtube") & (np.abs(E @ norm(A3(-.30, .30, -.90)) - .029) < .0062); col[q] = (A3(20, 20, 20) * 1.0); q &= np.sin(np.arctan2(E[:, 1], E[:, 0]) * 24) > .2; col[q] = (66, 67, 64)
    q = is_("veye", "vlens"); rr = np.where(nm == "vlens", np.hypot(d[:, 0], d[:, 1] - .004), np.linalg.norm(E - np.outer(E @ norm(A3(-.30, .30, -.90)), norm(A3(-.30, .30, -.90))), axis=1)); col[q] = (A3(16, 24, 34) + A3(22, 30, 34) * np.exp(-((rr[:, None] - .012) / .005) ** 2))[q]; gl[q] = 235
    q = is_("apexjp", "lugp", "footjp"); col[q] = (A3(104, 105, 99) * (.85 + .3 * fine))[q]; gl[q] = 110
    rv, hole, seam = (np.zeros(len(P)) for _ in range(3))          # launch rails: rivets along both edges, lightening holes in the nose and in the low rear part, the joint of the guides
    for d0, u0, u1, st in ((.038, .385, 1.32, .102), (.025, .436, 1.34, .102), (.140, .405, 1.09, .114)): e = (rz - u0) / st; rv = np.maximum(rv, ln(np.hypot((e - np.round(e)) * st, rd - d0), .0046) * (side & (rz > u0 - .01) & (rz < u1)))
    for u0, d0, r0 in [(1.372 + .050 * i, .031, .0125) for i in range(6)] + [(.070, .030, .011), (.128, .033, .011), (.186, .036, .011)]: e = np.hypot(rz - u0, rd - d0); hole = np.maximum(hole, side * (1 - sm(r0 - .002, r0 + .002, e))); seam = np.maximum(seam, side * ln(e - r0 - .003, .002) * .5)
    seam = np.maximum(seam, side * ln(rd - .0125, .0017)); col *= (1 + .34 * rv - .30 * seam)[:, None]; col = col * (1 - hole[:, None]) + A3(15, 16, 14) * hole[:, None]; q = top & (rd >= .010); col[q] *= .62; gl[top & ~q] = 105
    q = is_("rbox"); e = np.maximum(np.abs(P[:, 2] - ZR - .765) - .052, np.abs(P[:, 1] - YR + .166) - .033); col[q] *= (1.10 - .35 * ln(e, .0022))[q][:, None]; q = is_("plug"); col[q] = (A3(33, 34, 32) * (1 + w_ * .35))[q]; gl[q] = 40; col[q & (np.hypot(np.abs(P[:, 0]) - XM[0], P[:, 1] - AXIS) < .049) & (P[:, 2] > TAIL - .03)] *= .55
    q = is_("hosea", "hoseb", "hosec"); col[q] = (A3(126, 124, 115) * (1 + (f.fbm(P + 5, 130., 2)[:, None] - .5) * .55))[q]; gl[q] = 80; q = is_("plugb"); col[q] = (A3(96, 97, 92) * (.85 + .3 * fine))[q]; gl[q] = 95
    q = np.isin(nm, ["door", "dedge", "dhole", "dhandle", "dhandle2", "dhin", "dring"]); col[q] = paint.leftside(P[q], N[q]); y, z = P[:, 1], P[:, 2]; ln = lambda v, w: np.exp(-(v / w) ** 2)          # the door goes on with the camouflage of the hull
    dd = paint.rounded([(M.DOOR[0], M.DOORY[0]), (M.DOOR[0], M.DOORY[1]), (M.DOOR[1], M.DOORT), (M.DOOR[1], M.DOORY[0])], z, y, M.DOORR); wr = np.hypot(z - M.PORT_R[2][0], y - M.PORT_R[2][1]); q = nm == "door"; e_ = np.clip(ln(dd + .070, .006) * .6 + ln(dd, .012) + ln(y + .42, .006) * .6 * (dd < -.07) + ln(wr - .215, .012) * .4, 0, 1); col[q] *= (1 - .42 * e_[q])[:, None]
    per = np.where(np.abs(z - sum(M.DOOR) / 2) * 1.5 > np.abs(y), y, z); hd = ln(dd + .045, .011) * ln((per / .062 - np.round(per / .062)) * .062, .011) * q; an = np.arctan2(y - M.PORT_R[2][1], z - M.PORT_R[2][0]) * .245 / .062; hd = np.maximum(hd, ln(wr - .245, .011) * ln((an - np.round(an)) * .062, .011) * q); col *= (1 + .22 * hd)[:, None]          # rivets
    w = q & (wr < .186); col[w] = (30, 36, 38); gl[w] = 190; q = nm == "doorin"; col[q] = (112, 122, 112)
    tri = np.concatenate([p for q in ms.values() for _, p, *_ in q[0].soup()]); col *= (.62 + .38 * paint.ao(P, N, tri, 48, 512, reach=.35))[:, None]
    hi = [q for v_ in ms.values() for q in v_[0].hi]; D = hipoly.bake(hi, names, P3, N3, K); cv = D["cov"][m][:, None]; col = col * (1 - cv) + A3(104, 105, 99) * (.85 + .3 * fine) * cv; gl = gl * (1 - cv[:, 0]) + 110 * cv[:, 0]; col *= (1 - .5 * paint.crevice(D["h"], K)[m])[:, None]
    H3 = np.zeros((W, W)); H3[m] = np.where(nm == "door", .0026 * hd - .0035 * e_, .0024 * rv - .0035 * hole - .0015 * seam); H3, _ = paint.dilate(H3[..., None], m, 3); gx, gy, same = paint.slopes(H3[..., 0], m, K, paint.density(c, names, K)); bx, by = hipoly.bevels([(q[0], {}) for q in ms.values()], c, names, P3, K, lambda g: g[3] not in ("doorin", "_glass"), .008); gx += D["sx"] + bx; gy += D["sy"] + by; col *= (1 + paint.lit(P3, gx, gy, same)[m])[:, None]
    X = np.zeros((W, W, 4)); X[..., :3] = paint.GREEN * .8; X[..., 3] = 40; X[m, :3] = np.clip(col, 0, 255); X[m, 3] = gl; X, _ = paint.dilate(X, m, 6); b = np.zeros((W, W, 4)); b[..., :3] = np.round(paint.normals(gx, gy) * 127 + 128); b[..., :3][~m] = (128, 128, 255); b[..., :3], _ = paint.dilate(b[..., :3], m, 6); b[..., 3] = X[..., 3]
    return np.clip(X, 0, 255).astype(np.uint8), b.astype(np.uint8)


# --- text -------------------------------------------------------------
PARTS = ("LMainWheel", "RMainWheel", "LNoseWheel", "RNoseWheel", "aStick_Pilot", "aStick_CoPilot", "aRotationFan", "copilot", "CoPilot_Camera", "pilot_cameraMount", "Camera_pilot", "supplydrop_ammocounter", "Gunner", "Gunner_Cupola", "Gunner_Gunmount", "Gunner_Ambient", "Gunner_AmbientDamaged", "Ambient", "AmbientDamaged", "copilot_Ambient", "copilot_AmbientDamaged")
OWN = {p.lower() for p in PARTS}


def ren(t, k):
    """Own names for everything tied to a seat or a moving part; the rest stays the transport's."""
    def f(m):
        s = m[2] or ""; base = re.sub(r"(?i)_(Rotation|RotationRpm)$", "", s[1:]); return (m[1] or "") + k + s if base.lower() in OWN else m[0]
    t = re.sub(rf"(?i)\b(S_)?{T}((?:_\w+)?)\b", f, t); return re.sub(rf"(?m)^(ObjectTemplate\.(?:create|activeSafe) \S+|{O}seatInformation) {T}\b", rf"\1 {k}", t).replace("_supplydrop_ammocounter", "_hud")


def blocks(t): return [b.rstrip() + "\n" for b in re.split(r"(?m)^(?=ObjectTemplate\.(?:create|activeSafe) )", t)]


def head(b): return b.split("\n")[0].split()[-1].lower()


def one(p, a, b, t):
    t, n = re.subn(p, b if callable(b) else lambda m: m.expand(b), t); assert n == a, (p, n); return t


def armament(k):
    """Rocket launcher after ru_ahe_ka29t_s8kom_armament; the pilot selects it and fires with the main button."""
    src = "ru_ahe_ka29t_s8kom_armament"; t = (CAS / f"ru_ahe_ka29t/{src}/{src}.tweak").read_text("latin1").replace("\r", ""); n = k + "_armament"; big = k == AF
    t = re.sub(rf"(?m)^(rem \*\*\*|{O}(creator|modifiedByUser)).*\n", "", t).replace(src, n); t = one(r'hudName "S-8KOM"', 1, 'hudName "S-5"', t); t = one(r"guiIndex -1", 1, f"guiIndex {HUD_S5}", t)
    t = one(r"roundsPerMinute 1800", 1, f"roundsPerMinute {1800 if big else 900}", t); t = one(r"addFireRate 1\nObjectTemplate.fire.burstSize 8", 1, "addFireRate 2", t); t = one(r"addBarrelName ru_b8v20a", 1, f"addBarrelName {k}_barrel", t)
    t = one(r"nrOfMags 1\n", 1, f"nrOfMags {2 if big else 1}\n", t); t = one(r"magSize 80", 1, f"magSize {32 * 2 * len(PODS[k])}", t); t = one(r"(?m)^(begin|end)rem\n", 2, "", t); t = one(r"itemIndex -1", 1, "itemIndex 1", t)
    t = one(r"ahe_light_rockets_1800rpm_ai", 1, "ahe_light_rockets_1800rpm_ai" if big else "ahe_rockets_900rpm_ai", t); t = one("rocket_s8", 1, "rocket_s5", t)
    p = "".join(f"{O}addTemplate {q}\n{O}setPosition {v(s * x, y, z)}\n" for x, y, z in PODS[k] for s in (-1, 1) for q in (POD, k + "_barrel"))
    t = one(r"rem outer to inner pylons fire order\n(?:ObjectTemplate\.(?:addTemplate ru_b8v20a|setPosition \S+)\n)+", 1, "rem outer to inner pylons fire order\n" + p, t)
    return f"{O}create Bundle {n}\n\ninclude {n}.tweak\n", t.rstrip() + f"\n\n{O}create Bundle {k}_barrel\n{O}createdInEditor 1\n{O}floaterMod 0\n{O}hasMobilePhysics 0\nrem -------------------------------------\n{O}addTemplate e_muzz_rocketpod\n{O}setPosition 0/0/-1.6\nrem -------------------------------------\n"


def gunner(k, cop):
    """The co-pilot becomes the missile operator: seat of the transport, weapons and sight of the Gazelle."""
    g = "saf_ahe_sa341l"; D = {head(b): b for b in blocks((CAS / f"{g}/{g}.tweak").read_text("latin1").replace("\r", ""))}; out = []
    fix = lambda b: re.sub(rf"(?m)^{O}modifiedByUser.*\n", "", re.sub(g, k, b, flags=re.I)).replace("_AT3_launcher_wire", "_9M17_launcher").replace("_gunner_AT3_Camera", "_gunner_Sight")
    add = "".join(f"{O}addTemplate {k}_{w}\n" for w in ("gunner_Standard", "9M17_launcher", "gunner_Sight")) + f"{O}setPosition {v(*(np.array(EYE) - SEAT))}\n"
    cop[0] = one(rf"(?m)^({O}addTemplate {k}_CoPilot_Camera)$", 1, add.replace("\\", "") + r"\1", cop[0]); cop[0] = one("unarmed_copilot_v5_the_mp_ai", 1, "gunner_v4_ahe_mp_ai", cop[0]); cop[0] = one(rf"{O}vehicleHud.guiIndex 45030\n", 1, "", cop[0])
    for n, b in D.items():
        if "_gunner_standard" in n: out.append(fix(b))
        elif "_at3_launcher_wire" in n:
            b = fix(b)
            if n == g + "_at3_launcher_wire":
                b = one(r'hudName "[^"]*"', 1, 'hudName "9M17M FALANGA"', b); b = one("guiIndex 60501", 1, f"guiIndex {HUD_AT}", b); b = one("addBarrelName hot_dummy_cap", 1, "addBarrelName " + MIS, b); b = one("magSize 4", 1, f"magSize {2 * len(MISS[k])}", b); b = one("projectileTemplate hot2_missile_tv", 1, "projectileTemplate " + F.FLY, b)          # launcher and sight of the MEC Gazelle
                p = "".join(f"{O}addTemplate {MIS}\n{O}setPosition {v(*(np.array([s * x, y, z]) - SEAT))}\n" for x, y, z in MISS[k] for s in (-1, 1)); b = one(r"(?:ObjectTemplate\.(?:addTemplate hot_dummy\w*|set(?:Position|Rotation) \S+)\n)+", 1, p, b)
            out.append(b)
        elif "_gunner_at3_camera" in n:
            b = fix(b)
            if "rotationrpm" not in n: b = one(r"setMinRotation \S+", 1, "setMinRotation -60/-10/0", b); b = one(r"setMaxRotation \S+", 1, "setMaxRotation 60/20/0", b); b = one(r"setPivotPosition \S+", 1, "setPivotPosition 0/0/0", b); b = b.rstrip() + f"\n{O}cockpitSubGeom 0\n{O}cockpitLod {conf.PIT}\n"
            out.append(b)
    return out


def variant(k):
    con = (AIR / T / f"{T}.con").read_text().replace("\r", ""); con = one(r"(?m)^(GeometryTemplate|CollisionManager)\.create.*\n", 2, "", con).lstrip(); con = ren(con, k).replace(f"include {T}.tweak", f"include {k}.tweak")
    t = (AIR / T / f"{T}.tweak").read_text().replace("\r", ""); bl = blocks(t); keep = [b for b in bl[1:] if head(b) == T or re.sub(r"(?i)_(Rotation|RotationRpm)$", "", re.sub(r"^s_", "", head(b))[len(T) + 1:]) in OWN]
    bl = [ren(b, k) for b in keep]; r = bl[0]; assert head(r) == k
    r = one(rf"{O}addTemplate {T}_passengers\n", 1, "", r); r = one(rf"rem light supply crate.*\n{O}addTemplate {conf.CRATE}\n.*\n", 1, "", r); hudline = f"{O}addTemplate {k}_hud\n"; r = one(hudline, 1, f"{O}addTemplate {k}_racks\n" + (f"{O}addTemplate {k}_armament\n" if k in ROCKETS else hudline), r)
    r = r.replace("menuIcon_the_medium", "menuIcon_ahe_medium").replace("mini_the_medium", "mini_ahe_medium"); r = one("pilot_v1_the_mp_ai", 1, "pilot_v1_ahe_mp_ai", r)
    r = one(r"(setSoldierExitLocation|altSoldierExitPosition) (-?)1.95/-0.8/1.1", 2, r"\1 \g<2>1.95/-0.8/3", r)          # clear of the pods and of the missiles
    bl[0] = r; i = next(i for i, b in enumerate(bl) if head(b) == k + "_copilot"); cop = [bl[i]]
    cop[0] = one(r"setSoldierExitLocation 1.48/-1.77/-0.08", 1, "setSoldierExitLocation 1.48/-1.77/1.82", cop[0]); cop[0] = one(r"altSoldierExitPosition -2.42/-1.77/-0.08", 1, "altSoldierExitPosition -2.42/-1.77/1.82", cop[0]); cop[0] = cop[0].replace("menuIcon_the_medium", "menuIcon_ahe_medium")
    j = next(j for j, b in enumerate(bl) if head(b) == k + "_gunner"); bl[j] = one(r"(setSoldierExitLocation|altSoldierExitPosition) (\S+?)/(\S+?)/\S+", 2, lambda m: f"{m[1]} {m[2]}/{m[3]}/{v(3 - conf.UBT[2])}", bl[j]).replace("menuIcon_the_medium", "menuIcon_ahe_medium")
    bl = [b.replace(f"addTemplate {conf.GUN}\n", f"addTemplate {GUN}\n") for b in bl]; assert sum(GUN in b for b in bl) == 1
    extra = gunner(k, cop) if k in MISSILES else []; bl[i] = cop[0]
    if k in MISSILES: j = next(j for j, b in enumerate(bl) if head(b) == k + "_copilot_camera"); bl[j] = one(r"(setInputToPitch PIMouseLookY\n)", 1, rf"\1{O}CameraId 1\n", bl[j])
    if k in ROCKETS: bl = [b for b in bl if head(b) != k + "_hud"]
    t = f"rem {NAME[k]}. Body, rotors, engine and wings are those of {T}, see tools/cas.py\n" + "\n".join(bl + extra); return con, t.replace('hudName "Mi-4 Hound"', f'hudName "{NAME[k]}"')


def ubt():
    """The gondola gun of the CAS versions: that of the transport under its own name."""
    d = AIR / T / conf.GUN; a, t = (re.sub(r"(?m)^GeometryTemplate\..*\n+", "", (d / (conf.GUN + e)).read_text().replace("\r", "")).replace(conf.GUN, GUN).replace(f"{O}geometry {GUN}\n", f"{O}geometry {conf.GUN}\n") for e in (".con", ".tweak")); return a, t


def bulk(k):
    """What vehicles and soldiers bump into: one box a side round the frame, as on the racks of PR (10-28 triangles). Bullets meet the frame itself."""
    m = Mesh(Charts()); x0, x1 = .93, (max(COL) + .27 if k == AF else 2.24); y0, y1, z0, z1 = (-.28, -.14, -.14, .98) if k == AF else (-.28, YR, ZR, ZR + UNDER[0][-1][0]); [box(m, (s * (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), "bulk") for s in (-1, 1)]; return m


def rack_con(n):
    con = f"GeometryTemplate.create BundledMesh {n}\nCollisionManager.createTemplate {n}\n\n{O}create SimpleObject {n}\n{O}saveInSeparateFile 1\n{O}collisionMesh {n}\n{O}mapMaterial 0 metal 0\n{O}hasCollisionPhysics 1\n{O}physicsType 3\n{O}geometry {n}\n\ninclude {n}.tweak\n"
    return con, "".join(f"GeometryTemplate.setSubGeometryLodDistance 0 {i} {d}\n" for i, d in enumerate((35, 130, 250))) + f"GeometryTemplate.compressVertexData 1\nGeometryTemplate.maxTextureRepeat 16\n{O}activeSafe SimpleObject {n}\n{O}saveInSeparateFile 1\n{O}cullRadiusScale 5\n{O}geometry {n}\n{O}setCollisionMesh {n}\n{O}mapMaterial 0 metal 3031\n{O}hasMobilePhysics 0\n{O}hasCollisionPhysics 1\n{O}physicsType Mesh\n"


def main():
    F.main(); c = Charts(); ms = {k: [racks(c, k, i) for i in range(3)] for k in ALL}; X, b = texture(c, ms); tx = f"objects/vehicles/air/{A}/textures/{A}_racks"
    paint.SCHEME = "nva"; V, _ = texture(c, ms); paint.SCHEME = "mil"; [ms[k].append(thin(racks(c, k, 2), 140 if k == AF else 90)) for k in ALL]          # the last level after both paints: its triangles would change the layout
    B.wtex(AIR / "nva_ahe_mi4/textures/nva_ahe_mi4_racks_c.dds", V, False)
    B.wtex(OUT / f"textures/{A}_racks_c.dds", X, False); B.wtex(OUT / f"textures/{A}_racks_b.dds", b, True); mats = dict(ext=(0, b"", [(tx + "_c.dds").encode(), (tx + "_b.dds").encode(), L.LUT]), glass=B.MATS["glass"])
    def put(rel, t): p = OUT / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t.replace("\n", "\r\n").encode("ascii"))
    a, t = ubt(); put(f"{GUN}/{GUN}.con", a); put(f"{GUN}/{GUN}.tweak", t)
    for k in ALL:
        d = f"{k}/" if k == AF else ""; n = k + "_racks"; a, t = variant(k); put(f"{d}{k}.con", a); put(f"{d}{k}.tweak", t)
        a, t = rack_con(n); put(f"{d}{n}/{n}.con", a); put(f"{d}{n}/{n}.tweak", t); L.write_bundled(OUT / f"{d}{n}/meshes/{n}.bundledmesh", [ms[k]], mats)
        far, near = B.tris(ms[k][2]), B.tris(bulk(k)); (OUT / f"{d}{n}/meshes/{n}.collisionmesh").write_bytes(C.dump(C.ColMesh((0, 10), [[[L.make_col(0, *far), L.make_col(1, *near), L.make_col(2, *near)]]])))
        if k in ROCKETS: n = k + "_armament"; a, t = armament(k); put(f"{d}{n}/{n}.con", a); put(f"{d}{n}/{n}.tweak", t)
        print(k, "racks, triangles", [m.tris() for m in ms[k]])
    for side, ext in (("server", (".con", ".tweak", ".collisionmesh")), ("client", (".bundledmesh", ".dds"))):
        with zipfile.ZipFile(ROOT / f"mil_the_mi4/{A}_{side}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(OUT.rglob("*")):
                if p.suffix in ext: z.write(p, p.relative_to(ROOT / "mil_the_mi4/objects").as_posix())
    print("CAS OK")


if __name__ == "__main__": main()
