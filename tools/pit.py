"""Close-up cockpit: seen only by the pilots (geom 0, lod 1), own texture _pit_c. From photos of real Mi-4s (two instrument panels, overhead panel, seats with belts)."""
import numpy as np
from meshlib import A, norm
from prims import grid, tube, lathe, box, poly, disc, rot

S = "pit"
PO, _t = A(0, .930, 1.740), np.radians(12); PE = A(0, np.cos(_t), np.sin(_t)); PN = A(0, np.sin(_t), -np.cos(_t))        # instrument panel: bottom, up along the panel, toward the pilot
OO, _b = A(0, 1.930, 1.500), np.arctan(.065 / .48); OE = A(0, np.sin(_b), -np.cos(_b)); ON = A(0, -np.cos(_b), -np.sin(_b))       # overhead panel: front edge, back, down
CO = A(0, .900, 1.500); CE = norm(A(0, .075, .20)); CN = A(0, CE[2], -CE[1])                                               # console between the pilots
on = lambda o, e, n: lambda x, v, d=0.: o + A(x, 0, 0) + e * v + n * d
P, O, C = on(PO, PE, PN), on(OO, OE, ON), on(CO, CE, CN)
SLAB = [(-.605, .0), (-.008, .0), (-.008, .415), (-.43, .415), (-.605, .235)]       # left panel, the right one is mirrored
# x, v, radius, kind. Left panel; the right one has the same places with its own instruments
DL = [(-.300, .222, .060, "hor"), (-.440, .222, .043, "spd"), (-.545, .205, .036, "alt"), (-.150, .222, .045, "gyr"), (-.415, .345, .038, "vsi"), (-.300, .348, .043, "clk"), (-.055, .348, .036, "one"), (-.055, .235, .034, "one"),
      (-.548, .085, .036, "tri"), (-.440, .085, .043, "rpm"), (-.325, .085, .043, "alt"), (-.210, .085, .043, "man"), (-.080, .085, .040, "tri")]
DR = [(.300, .222, .060, "hor"), (.150, .222, .045, "spd"), (.440, .222, .043, "tri"), (.545, .205, .036, "cyl"), (.060, .348, .038, "gyr"), (.175, .348, .043, "red"), (.300, .348, .043, "red"), (.415, .345, .038, "vsi"),
      (.050, .100, .034, "knb"), (.170, .085, .040, "amp"), (.275, .085, .040, "vol"), (.390, .085, .043, "man"), (.520, .085, .043, "cyl")]
FAN = (.27, 1.81, 1.40)                    # centre of the fan blades
LAMPS = (-.180, .348, .046, .042)              # warning light panel: centre and half-sizes
SWX = [-.150 + .0428 * i for i in range(8)]; SWV = (.150, .245, .340)       # overhead panel switches


def turn(m, d):
    """Turn the last piece to face d (sum of normals)."""
    g = m.g[-1]; p, F = g[0], g[2]
    if np.cross(p[F[:, 1]] - p[F[:, 0]], p[F[:, 2]] - p[F[:, 0]]).sum(0) @ np.asarray(d, float) < 0: g[2] = F[:, ::-1]


def pad(m, c, size, r, chart, mat, dens=1., R=None, n=2, e=None):
    """Cushion: box with rounded corners and edges. size along the axes, top is y."""
    c, h, R = A(*c), np.asarray(size, float) / 2, np.eye(3) if R is None else R; e = r if e is None else e; a = np.linspace(0, np.pi / 2, n + 1)
    def ringp(y, ins):
        o = []
        for q, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
            for t in a + q * np.pi / 2: o.append((sx * (h[0] - r) + (r - ins) * np.cos(t), y, sz * (h[2] - r) + (r - ins) * np.sin(t)))
        return np.array(o + o[:1]) @ R.T + c
    G = [ringp(-h[1], e * .9), ringp(-h[1] + e, 0), ringp(h[1] - e, 0), ringp(h[1] - e * .3, e * .35), ringp(h[1], e * .9)]
    l = [0, e, 2 * h[1] - e, 2 * h[1] - e * .2, 2 * h[1] + e * .4]; grid(m, G, chart, (l[-1], 4 * (h[0] + h[2])), S, mat, dens * 1.0, s=np.array(l) / l[-1], crease=50, flip=False)
    g = m.g[-1]; p, F = g[0], g[2]
    if np.einsum("ij,ij->i", np.cross(p[F[:, 1]] - p[F[:, 0]], p[F[:, 2]] - p[F[:, 0]]), p[F].mean(1) - c).sum() < 0: g[2] = F[:, ::-1]
    for k, s in ((4, 1), (0, -1)):
        q = G[k][:-1]; u = (q - c) @ R; m.c.add(chart + "tb"[k == 0], size[0], size[2], S, mat, dens); m.add(np.concatenate([q, [q.mean(0)]]), np.concatenate([np.stack([u[:, 0] / size[0] + .5, u[:, 2] / size[2] + .5], 1), [[.5, .5]]]), [[i, (i + 1) % len(q), len(q)] for i in range(len(q))], chart + "tb"[k == 0], S, 0, 50); turn(m, R @ A(0, s, 0))


def strap(m, pts, w, side, chart="p_strap", up=(0, 1, 0)):
    """Strap through points, width w along side."""
    p, d = np.asarray(pts, float), norm(A(*side)) * w / 2; L = np.linalg.norm(np.diff(p, axis=0), axis=1).sum(); grid(m, [[a - d, a + d] for a in p], chart, (L, w), S, "ps", 1.2, crease=60); turn(m, up)


def panel(m):
    m.c.add("p_pnl", 1.24, .43, S, "pnl", 3.2)
    for s in (1, -1):
        q = [(x * s, v) for x, v in SLAB]; m.add([P(*u) for u in q], [((x + .62) / 1.24, 1 - v / .43) for x, v in q], [[0, i, i + 1] for i in range(1, 4)], "p_pnl", S, 0, 30); turn(m, PN)
        c = q + q[:1]; grid(m, [[P(*u, 0), P(*u, -.03)] for u in c], "p_pnle", (1.8, .03), S, "pk", .8, crease=30); g = m.g[-1]
        if np.einsum("ij,ij->i", np.cross(g[0][g[2][:, 1]] - g[0][g[2][:, 0]], g[0][g[2][:, 2]] - g[0][g[2][:, 0]]), g[0][g[2]].mean(1) - P(-.3 * s, .2)).sum() < 0: g[2] = g[2][:, ::-1]
    for x, v, r, k in DL + DR:
        big = k == "hor"; lathe(m, [(0, r * 1.17), (.009, r * 1.15), (.012, r * 1.06), (.003, r * .99)], 16 if big else 12, "p_bez" + "Sb"[big], PN, P(x, v), S, "pk", 1.4)
        if big or k in ("alt", "gyr"): lathe(m, [(0, .011), (.022, .010), (.024, 0)], 7, "p_knob", PN, P(x + r * .98, v - r * .80), S, "pk", 1.5)
    x, v, a, b = LAMPS; f = [(x - a, v - b), (x + a, v - b), (x + a, v + b), (x - a, v + b)]; i = [(x + (p - x) * .84, v + (q - v) * .84) for p, q in f]
    grid(m, [[P(*p, 0), P(*p, .012), P(*q, .012), P(*q, .001)] for p, q in zip(f + f[:1], i + i[:1])], "p_lampf", (.4, .04), S, "pyel", 1.2, crease=30); turn(m, PN)
    for x, v in ((-.53, .295), (-.235, .150), (.53, .295), (.235, .150), (.112, .165), (-.112, .165)): lathe(m, [(0, .012), (.012, .011), (.016, .008), (.017, 0)], 8, "p_lamp", PN, P(x, v), S, "plens", 1.5)
    for s in (-1, 1):
        for x, v in ((.028, .30), (.028, .17), (.375, .155), (.49, .155)): tube(m, [P(s * x, v), P(s * x, v + .004, .020)], [.0035, .0055], 5, "p_tog", S, "pm", 1.2, cap=True)
    # visor: an arc along the panel outline, behind it a black shelf to the glazing
    h = [(-.640, .020), (-.632, .240), (-.445, .435), (-.220, .440)]; path = h + [(0, .442)] + [(-x, v) for x, v in h[::-1]]; d = np.gradient(np.array(path), axis=0); nr = norm(np.stack([-d[:, 1], d[:, 0]], 1))
    f = lambda u, w, off, k: P(*(np.array(u) + w * off), k); ed = [(-.607, .0), (-.607, .237), (-.431, .417), (-.220, .417)]; ed = ed + [(0, .417)] + [(-x, v) for x, v in ed[::-1]]
    poly(m, [P(-.05, 0, -.012), P(.05, 0, -.012), P(.05, .417, -.012), P(-.05, .417, -.012)], "p_back2", PN, S, "pk", .5)      # behind the gap between the panels
    G = [[P(*q, -.004), f(u, w, 0, .115), f(u, w, .010, .130), f(u, w, .024, .130), f(u, w, .034, .115), f(u, w, .034, -.05)] for u, w, q in zip(path, nr, ed)]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]); grid(m, G, "p_glare", (L[-1], .36), S, "pvin", .8, s=L / L[-1], t=[0, .37, .43, .48, .54, 1], crease=50); turn(m, PN)
    sl = [(-.80, .93, 1.45), (-.80, .952, 1.62), (-.61, 1.092, 1.86), (-.42, 1.232, 2.10), (0, 1.292, 2.24)]; sl += [(-x, y, z) for x, y, z in sl[-2::-1]]
    grid(m, [[g[-1], b] for g, b in zip(G, sl)], "p_shelf", (2.2, .4), S, "pvin", .6, s=L / L[-1], crease=30); turn(m, (0, 1, 0))
    return sl


def seat(m, s):
    x = s * .47; R = rot("x", -9); mv = lambda u, v, w: A(x, .985, .915) + R @ A(u, v, w)
    pad(m, (x, .925, 1.15), (.46, .036, .46), .05, "p_pan", "pm", .7, e=.010); pad(m, (x, .975, 1.155), (.43, .072, .44), .06, "p_cush", "pl", 1.1, e=.026)
    pad(m, mv(0, .30, -.035), (.43, .54, .025), .012, "p_shell", "pm", .6, R=R, e=.008); pad(m, mv(0, .30, .015), (.40, .50, .075), .035, "p_back", "pl", 1.1, R=R, e=.03, n=2)
    pad(m, mv(0, .635, -.005), (.24, .15, .07), .03, "p_head", "pl", 1.1, R=R, e=.025); [tube(m, [mv(u, .50, -.045), mv(u, .66, -.035)], .008, 5, "p_hbar", S, "pm") for u in (-.07, .07)]
    for u in (-.20, .20):       # seat side frames and posts to the floor
        tube(m, [(x + u, .915, 1.34), (x + u, .925, .93), mv(u, .10, -.045), mv(u, .56, -.045)], .011, 5, "p_sfr", S, "pm", .8); tube(m, [(x + u, .915, 1.33), (x + u, .505, 1.42)], .013, 6, "p_sleg", S, "pm", .8)
        lathe(m, [(0, .032), (.008, .030), (.012, 0)], 8, "p_foot", (0, 1, 0), (x + u, .502, 1.42), S, "pm")
    tube(m, [(x - .20, .60, 1.40), (x + .20, .60, 1.40)], .009, 5, "p_sbar", S, "pm", .8)
    for u in (-.085, .085):      # shoulder and lap belts
        strap(m, [mv(u, .56, .035), mv(u, .535, .056), mv(u * 1.05, .30, .058), mv(u * 1.3, .07, .060), (x + u * 1.2, 1.016, 1.06), (x + u * .5, 1.017, 1.17)], .042, (1, 0, 0), up=(0, .4, 1)); q = np.sign(u)
        strap(m, [(x + q * .225, .955, 1.02), (x + q * .212, 1.000, 1.04), (x + q * .185, 1.017, 1.07), (x + q * .03, 1.019, 1.18)], .044, (0, 0, 1), "p_strap2")
        box(m, (x + u * 1.12, mv(0, .20, .062)[1], mv(0, .20, .062)[2]), (.054, .034, .010), "p_buck", S, "pm", 1.4, R=R)
    pad(m, (x, 1.022, 1.185), (.075, .018, .055), .012, "p_bucm", "pm", 1.6, e=.006)


def controls(m, s):
    x = s * .47
    for q in (-.115, .115):       # pedals with a ribbed pad and rods
        T = rot("x", -28); pad(m, (x + q, .665, 1.85), (.115, .020, .185), .02, "p_ped", "pm", 1., R=T @ rot("x", 90), e=.005)
        for i in range(4): box(m, A(x + q, .665, 1.85) + T @ A(0, -.06 + .04 * i, -.013), (.10, .007, .008), "p_pedr", S, "pk", 1., R=T)
        tube(m, [(x + q, .640, 1.87), (x + q, .56, 1.93), (x + q, .515, 2.05)], .011, 5, "p_parm", S, "pm")
    tube(m, [(x - .20, .515, 2.03), (x + .20, .515, 2.03)], .013, 6, "p_prod", S, "pm")
    c = x - .268; pad(m, (c, .925, .92), (.05, .045, .11), .02, "p_cbase", "pk", 1.); tube(m, [(c, .925, .93), (c, .985, 1.12), (c, 1.055, 1.30)], .015, 7, "p_col", S, "pk", 1.)       # collective and throttle
    d = norm(A(0, .07, .18)); g = A(c, 1.055, 1.30); lathe(m, [(-.02, .015), (-.018, .026), (.0, .026), (.004, .021), (.085, .021), (.089, .025), (.10, .025), (.104, .0)], 10, "p_twist", d, g, S, "pgrip", 1.4)
    pad(m, g + d * .128, (.045, .05, .055), .012, "p_cbox", "pk", 1.4, e=.008); lathe(m, [(0, .008), (.010, .007), (.011, 0)], 6, "p_btn", (0, 1, 0), g + d * .128 + A(0, .025, 0), S, "pr", 1.5)


def stick(m, off):
    """Control stick (part 8 or 9), origin at the hinge."""
    p = off; tube(m, [(0, 0, 0), (0, .20, .004), (0, .36, -.012), (0, .50, -.072), (0, .585, -.128)], [.017, .017, .018, .019, .019], 9, "p_cyc", S, "pk", 1., part=p)
    for y, z in ((.215, .004), (.42, -.034)): lathe(m, [(-.012, .018), (-.010, .025), (.010, .025), (.012, .018)], 9, "p_ccl", (0, 1, -.2), (0, y, z), S, "pm", 1.2, part=p)
    d = norm(A(0, .13, -.052)); g = A(0, .580, -.125); lathe(m, [(0, .019), (.004, .026), (.03, .023), (.06, .025), (.09, .022), (.125, .024), (.145, .027), (.160, .022), (.166, 0)], 10, "p_grip", d, g, S, "pgrip", 1.5, part=p)
    box(m, g + d * .135 + A(0, .006, -.026), (.022, .030, .016), "p_trg", S, "pm", 1.4, part=p); lathe(m, [(0, .008), (.012, .007), (.013, 0)], 7, "p_btn", (0, .35, -1), g + d * .148 + A(.0, .012, -.018), S, "pr", 1.5, part=p)
    tube(m, [g + d * .11 + A(.022, 0, 0), g + A(.034, -.02, .01), (.026, .47, -.05), (.022, .36, -.005), (.018, .22, .012)], .004, 4, "p_wire", S, "pk", .8, part=p)


def overhead(m):
    q = [(-.20, 0), (.20, 0), (.20, .48), (-.20, .48)]; m.c.add("p_ovh", .40, .48, S, "ovh", 3.0); m.add([O(*u) for u in q], [((x + .2) / .4, 1 - v / .48) for x, v in q], [[0, 1, 2], [0, 2, 3]], "p_ovh", S, 0, 30); turn(m, ON)
    grid(m, [[O(*u, 0), O(*u, -.075)] for u in q + q[:1]], "p_ovhe", (1.76, .075), S, "pw", .8, crease=30); g = m.g[-1]
    if np.einsum("ij,ij->i", np.cross(g[0][g[2][:, 1]] - g[0][g[2][:, 0]], g[0][g[2][:, 2]] - g[0][g[2][:, 0]]), g[0][g[2]].mean(1) - O(0, .24, -.04)).sum() < 0: g[2] = g[2][:, ::-1]
    for j, v in enumerate(SWV):
        for i, x in enumerate(SWX): t = .008 if (i * 5 + j * 3) % 7 > 2 else -.008; tube(m, [O(x, v), O(x, v + t, .022)], [.0035, .0058], 5, "p_tog", S, "pm", 1.2, cap=True)
    for x, v in ((-.12, .062), (.0, .062), (.12, .062), (-.12, .430), (.12, .430)): lathe(m, [(0, .026), (.006, .025), (.008, .018), (.022, .016), (.024, 0)], 10, "p_oknb", ON, O(x, v), S, "pk", 1.4)
    for x in (-.17, .17): tube(m, [O(x, .478, -.03), O(x * 1.02, .60, -.045), A(x * 1.02, 1.95, .60), A(x * .95, 1.80, .455), A(x * .72, 1.52, .455), A(x * .60, 1.44, .50)], .008, 5, "p_wir2", S, "pk", .6)
    # hanging compass and lamps on the posts
    c = A(0, 1.872, 1.545); lathe(m, [(-.045, 0), (-.043, .026), (-.030, .040), (.022, .042), (.030, .037), (.024, .031)], 14, "p_comp", (0, 0, -1), c, S, "pk", 1.2); m.c.add("p_compf", .066, .066, S, "cmp", 3.); a = np.arange(14) / 14 * 2 * np.pi
    m.add(np.concatenate([np.stack([.033 * np.cos(a), .033 * np.sin(a), 0 * a - .024], 1), [[0, 0, -.024]]]) + c, np.concatenate([np.stack([.5 + .5 * np.cos(a), .5 - .5 * np.sin(a)], 1), [[.5, .5]]]), [[i, (i + 1) % 14, 14] for i in range(14)], "p_compf", S, 0, 30); turn(m, (0, 0, -1))
    tube(m, [c + A(0, .035, .01), c + A(0, .075, .02)], .010, 6, "p_cbr", S, "pm")


def frame(m, HB, HR, roof_row, sl):
    """Glazing and roof frames from inside, glass heating, wall equipment."""
    f = lambda p, s: A(p[0] * (1 if s < 0 else -1), p[1], p[2])
    for s in (-1, 1):
        for k in range(1 if s > 0 else 0, 5):
            a, b = f(HB[k], s), f(HR[k], s); o = A(-s * (0 if k == 0 else .7), 0, -1. if k < 2 else 0); o = norm(o) * .016; tube(m, [a + o, b + o], .021, 6, f"p_post{k}", S, "pfr", .8, crease=30)
            if k in (1, 2, 3):
                for v in (.16, .5, .84): q = a + (b - a) * v + o * 2.2; lathe(m, [(0, .009), (.004, .007), (.005, 0)], 6, "p_rvt", o, q, S, "pm", 1.)
        tube(m, [f(HR[k], s) + A(-s * -.0, -.012, -.010) if k == 0 else f(HR[k], s) + A(-s * .018, -.014, -.008) for k in range(5)], .023, 6, "p_rail", S, "pfr", .8, crease=30)
        tube(m, [f(HB[k], s) + (A(0, .010, -.02) if k == 0 else A(-s * .020, .010, -.012)) for k in range(5)], .019, 6, "p_sill", S, "pfr", .8, crease=30)
        for k in (1, 2, 3):      # roof frames
            r = [f(p, s) - A(0, .030, 0) for p in roof_row(k)]; grid(m, [[p + A(0, .012, -.022), p + A(0, -.010, -.018), p + A(0, -.010, .018), p + A(0, .012, .022)] for p in r], "p_rib", (.75, .09), S, "pfr", .8, t=[0, .3, .7, 1], crease=30); turn(m, (0, -1, 0))
        for p0, p1 in ((1, 2), (2, 3)):   # longitudinal stringer
            for j in (3,): tube(m, [f(roof_row(p0)[j], s) - A(0, .036, 0), f(roof_row(p1)[j], s) - A(0, .036, 0)], .009, 5, "p_strg", S, "pfr", .7)
        # post lamp with a wire
        a, b = f(HB[1], s), f(HR[1], s); c = a + (b - a) * .80 + A(-s * .03, 0, -.055); pad(m, c, (.050, .095, .045), .012, "p_ufo", "pbx", 1.2, e=.008); lathe(m, [(0, .017), (.014, .016), (.016, .011), (.012, 0)], 9, "p_ufl", (-s * .2, -.4, -1), c + A(0, -.022, -.021), S, "pk", 1.4)
        tube(m, [c - A(0, .045, 0), c - A(0, .10, -.02), a + (b - a) * .45 + A(-s * .026, 0, -.034), a + (b - a) * .05 + A(-s * .026, 0, -.034)], .005, 4, "p_wir3", S, "pk", .6)
        # side: door handle, console, map pocket, piping
        w = lambda y, z, d=0.: A(s * (.795 + (y - .5) * .05 - d), y, z); pad(m, w(.80, 1.46, .035), (.07, .15, .20), .015, "p_sbox", "pbx", 1., e=.010); [lathe(m, [(0, .016), (.012, .014), (.014, 0)], 8, "p_knob2", (-s, 0, 0), w(.80 + v, 1.46 + u, .07), S, "pk", 1.4) for v, u in ((.03, -.05), (.03, .05), (-.035, 0))]
        tube(m, [A(s * .765, 1.02, 1.36), A(s * .735, 1.02, 1.36), A(s * .735, 1.02, 1.22), A(s * .765, 1.02, 1.22)], .009, 6, "p_dhnd", S, "pm", 1.)
        tube(m, [A(s * .76, .56, 1.20), A(s * .765, .56, 1.60), A(s * .62, .60, 1.98), A(s * .60, .90, 2.03)], .022, 8, "p_duct", S, "pk", .7)
        e = [A(*sl[i]) * [-s, 1, 1] + A(0, .034, 0) + o for i, o in ((1, A(-s * .05, .01, -.01)), (2, A(-s * .035, 0, -.035)), (3, A(-s * .02, 0, -.05)), (4, A(0, 0, -.055)))]; tube(m, e, .019, 7, "p_hose", S, "pk", .8)       # windshield heating
        for i in (1, 2): lathe(m, [(-.012, .024), (.012, .024)], 8, "p_clmp", e[i] - e[i - 1], (e[i] + e[i - 1]) / 2, S, "pm", 1.)
    fan(m)


def fan(m):
    """Co-pilot's fan under the windshield header. Motor, bracket and guard stand still; the blades are part 10 and spin around their own z (conf.py: aRotationFan, as on ru_the_mi8amtsh)."""
    c = A(*FAN); ring = [c + .075 * A(np.cos(a), np.sin(a), 0) for a in np.arange(17) * 2 * np.pi / 16]
    lathe(m, [(-.075, 0), (-.072, .016), (-.055, .023), (-.018, .024), (-.012, .014), (-.012, 0)], 10, "p_fanm", (0, 0, -1), c, S, "pbx", 1.); tube(m, ring, .004, 5, "p_fanr", S, "pm", .8)
    lathe(m, [(.018, .010), (.022, .009), (.024, 0)], 8, "p_fanc", (0, 0, -1), c, S, "pm", 1.)
    for a in np.arange(4) * np.pi / 2 + .4: d = A(np.cos(a), np.sin(a), 0); tube(m, [c + d * .075, c + d * .066 - A(0, 0, .014), c - A(0, 0, .020)], .0025, 4, "p_fans", S, "pm", .6); tube(m, [c + d * .075, c + d * .066 + A(0, 0, .014), c + d * .018 + A(0, 0, .040)], .0025, 4, "p_fans2", S, "pm", .6)
    tube(m, [c + A(0, .018, .050), c + A(0, .075, .090), A(c[0], 1.955, 1.537)], .008, 6, "p_fant", S, "pm")
    lathe(m, [(-.012, .011), (.010, .011), (.014, .007), (.015, 0)], 8, "p_fanh", (0, 0, -1), (0, 0, 0), S, "pk", 1., part=10)
    for a in np.arange(4) * np.pi / 2: d, t = A(np.cos(a), np.sin(a), 0), A(-np.sin(a), np.cos(a), 0); poly(m, [d * .008 - t * .007 - A(0, 0, .003), d * .064 - t * .021 - A(0, 0, .005), d * .064 + t * .021 + A(0, 0, .005), d * .008 + t * .007 + A(0, 0, .003)], "p_fanb", (0, 0, -1), S, "pk", 1., part=10, two=True)


def rear(m):
    """Rear wall: radio rack, fire extinguisher, first-aid kit, pipes; tank on the ceiling."""
    pad(m, (0, 1.20, .505), (.34, .52, .13), .025, "p_radio", "prad", 1.2, e=.015); [box(m, (0, 1.00 + .10 * i, .575), (.30, .035, .018), "p_rrib", S, "pbx", 1.) for i in range(5)]
    c = A(-.06, .915, .66); lathe(m, [(0, 0), (.0, .050), (.25, .052), (.29, .035), (.31, .018), (.34, .018), (.345, 0)], 12, "p_fire", (0, 1, 0), c, S, "pr", 1.); tube(m, [c + A(0, .33, 0), c + A(.05, .335, .02), c + A(.065, .25, .03), c + A(.058, .10, .025)], .007, 5, "p_fhos", S, "pk"); lathe(m, [(-.012, .055), (.012, .055)], 12, "p_fclp", (0, 1, 0), c + A(0, .17, 0), S, "pm")
    for s in (-1, 1):
        for x in (.62, .66): tube(m, [(s * x, .91, .452), (s * x, 1.52, .452), (s * (x - .10), 1.80, .456), (s * (x - .16), 1.93, .458)], .010, 6, "p_rpip", S, "pfr", .7)
        for y in (1.15, 1.55): box(m, (s * .64 if y < 1.5 else s * .625, y, .455), (.09, .025, .03), "p_rclp", S, "pm", .8)
    pad(m, (-.34, 1.68, .475), (.22, .16, .08), .015, "p_med", "pmed", 1.2, e=.008)
    pad(m, (.38, 1.915, .72), (.30, .085, .26), .03, "p_can", "pcan", 1., e=.025); [box(m, (.38 + u, 1.9135, .72), (.024, .094, .268), "p_cstr", S, "pk", .8) for u in (-.08, .08)]


def console(m):
    q = [(-.13, 0), (.13, 0), (.13, .235), (-.13, .235)]; m.c.add("p_csl", .26, .235, S, "csl", 2.6); m.add([C(*u) for u in q], [((x + .13) / .26, 1 - v / .235) for x, v in q], [[0, 1, 2], [0, 2, 3]], "p_csl", S, 0, 30); turn(m, CN)
    a, b = C(0, 0), C(0, .235)
    for s in (-1, 1): poly(m, [(s * .13, .505, a[2]), (s * .13, .505, b[2]), (s * .13, b[1], b[2]), (s * .13, a[1], a[2])], "p_cside", (s, 0, 0), S, "pbx", .9)
    poly(m, [(-.13, .505, a[2]), (.13, .505, a[2]), (.13, a[1], a[2]), (-.13, a[1], a[2])], "p_cfr", (0, 0, -1), S, "pbx", .9)
    for i, (x, mt, h) in enumerate(((-.085, "pr", .10), (-.045, "pyel", .115), (-.005, "pk", .10))):      # throttle, altitude corrector, clutch
        t = C(x, .15, h) + A(0, 0, .02 * (i - 1)); tube(m, [C(x, .15), t], .0055, 5, "p_lvr", S, "pm", 1.); lathe(m, [(-.016, 0), (-.012, .012), (0, .016), (.012, .012), (.016, 0)], 8, "p_ball" + str(i), t - C(x, .15), t, S, mt, 1.2)
    lathe(m, [(-.012, .02), (-.012, .078), (-.006, .085), (.006, .085), (.012, .078), (.012, .02)], 18, "p_trim", (1, 0, 0), (.150, .80, 1.60), S, "pk", 1.); lathe(m, [(-.02, .022), (.022, .020), (.024, 0)], 8, "p_trih", (1, 0, 0), (.150, .80, 1.60), S, "pm", 1.)
    for i in range(6): tube(m, [P(-.40 + .16 * i, .01, -.03), P(-.37 + .16 * i, -.05, -.035), A(-.22 + .09 * i, .80 - .02 * (i % 3), 1.80), A(-.14 + .056 * i, .62, 1.735)], .009, 5, "p_loom", S, "pk", .6)


def pilots(m, HB, HR, roof_row):
    sl = panel(m); overhead(m); frame(m, HB, HR, roof_row, sl); rear(m); console(m)
    for s in (-1, 1): seat(m, s); controls(m, s); lathe(m, [(0, .095), (.012, .090), (.022, .070), (.040, .062), (.050, .046), (.068, .040), (.080, .024), (.105, .022), (.11, 0)], 12, "p_boot", (0, 1, 0), (s * .47, .503, 1.58), S, "pvin", 1.); stick(m, 8 if s < 0 else 9)
