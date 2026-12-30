"""The gondola gun: the 12.7 mm Afanasev A-12.7 of the real Mi-4, our own mesh from version 31 on (side photo of the gun, close photo of the front of a Mi-4AV; 1423 mm long, 153 x 155 mm thick). Before it was the stock Berezin UBT, whose boxes
under the barrel did not leave room for a shallow gondola. Textures and sounds stay stock: every face takes a piece of the Berezin texture. Built in metres from the pivot: the barrel runs along +z through the zero point."""
import zipfile
import numpy as np
from bf2map import staticmesh as S
import conf, meshlib as L

SRC = "weapons/stationary/berezin_ubt/meshes/berezin_ubt.bundledmesh"          # only its materials are taken from here
OFF = np.array([conf.BORE[0], -conf.BORE[1], conf.SET]); PX = 1024.
# pieces of the stock texture, pixels: left, top, right, bottom. The grain runs down
STEEL, STEEL2, WORN, GREY, DARK, PALE, PLATE, KNURL, WOOD, BELT = (88, 634, 152, 804), (16, 668, 76, 822), (16, 853, 76, 999), (848, 132, 903, 388), (178, 592, 232, 738), (968, 802, 1018, 1018), (884, 706, 958, 850), (111, 392, 137, 522), (176, 390, 231, 446), (567, 474, 710, 904)
MUZZLE, DOME = (805, 115, 30), (615, 50, 41)          # round ones: centre and radius


def shaper(bits):
    """Collector of faces: {gun, glass} -> lists of vertices and triangles, and the function that adds a face."""
    q = np.array([bits], np.float32).view(np.uint32) & ~np.uint32(0x10000); plain, mirrored = q.view(np.float32)[0], (q | np.uint32(0x10000)).view(np.float32)[0]          # mirrored UV needs its flag, as on the stock mesh
    out = dict(gun=([], []), glass=([], []))
    def face(P, uv, want, d="gun", N=None):
        """Convex polygon turned to `want`; N - normals per point for smooth edges."""
        P, uv = np.array(P, float), np.array(uv, float); f = np.cross(P[1:-1] - P[0], P[2:] - P[0]).sum(0)
        if f @ want < 0: P, uv, N = P[::-1], uv[::-1], None if N is None else np.array(N)[::-1]
        f = f / np.linalg.norm(f) * np.sign(f @ want); V, F = out[d]; b = sum(map(len, V)); A = np.linalg.lstsq(np.c_[uv, np.ones(len(uv))], P, rcond=None)[0][0]; r = np.zeros((len(P), 12), np.float32); r[:, :3] = P; r[:, 3:6] = f if N is None else N; r[:, 7:9] = uv; r[:, 9:12] = A / (np.linalg.norm(A) + 1e-9); d1, d2 = (uv[1:-1] - uv[0]).T, (uv[2:] - uv[0]).T; r[:, 6] = mirrored if (d1[0] * d2[1] - d1[1] * d2[0]).sum() < 0 else plain; V.append(r); F.append([[b, b + i, b + i + 1] for i in range(1, len(P) - 1)])
    return out, face


def pipe(face, prof, n, reg, c=(0, 0), ends=(None, None), v=(0, 1), path=None):
    """Round part. prof - (z, radius) from the front to the rear, about the line x, y = c. Its texture is folded: half of the round, then the same back. ends - round pieces of the texture that close the ends. path - points of a bent pipe instead of a straight one."""
    a = (np.arange(n) + .5) * 2 * np.pi / n; u0, v0, u1, v1 = reg; v0, v1 = v0 + (v1 - v0) * v[0], v0 + (v1 - v0) * v[1]; R = []
    if path is None: C = [np.array([*c, z]) for z, _ in prof]; E = [(np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.]))] * len(prof); rad = [q for _, q in prof]
    else:
        C = [np.array(p, float) for p in path]; rad = [prof] * len(C); E = []
        for i in range(len(C)): d = C[max(i - 1, 0)] - C[min(i + 1, len(C) - 1)]; d /= np.linalg.norm(d); x = np.cross([.2, 1, .1], d); x /= np.linalg.norm(x); E.append((x, np.cross(d, x), d))
    for p, q, (x, y, _) in zip(C, rad, E): R.append(p + q * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y))
    l = np.concatenate([[0], np.cumsum([np.hypot(np.linalg.norm(p - q), s - w) for p, q, s, w in zip(C, C[1:], rad, rad[1:])])]); fold = lambda j: u0 + (u1 - u0) * abs(((j / n * 2) + 1) % 2 - 1)
    for i in range(len(R) - 1):
        g = np.linalg.norm(C[i] - C[i + 1]); k = (rad[i + 1] - rad[i]) / max(g, 1e-6)
        for j in range(n):
            m = (j + 1) % n; e = [np.cos(a[q]) * E[i][0] + np.sin(a[q]) * E[i][1] + min(max(k, -3), 3) * E[i][2] for q in (j, m)]; e = [q / np.linalg.norm(q) for q in e]; w = [(fold(q), v0 + (v1 - v0) * l[b] / l[-1]) for q, b in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))]
            face([R[i][j], R[i + 1][j], R[i + 1][m], R[i][m]], np.array(w) / PX, e[0] + e[1], N=[e[0], e[0], e[1], e[1]])
    for i, s, t_ in ((0, 1, ends[0]), (-1, -1, ends[1])):
        if t_ and rad[i] > 0: face(R[i], np.stack([t_[0] + t_[2] * np.cos(a), t_[1] - t_[2] * np.sin(a)], 1) / PX, s * E[i][2])


def slab(face, secs, regs, caps=(GREY, GREY), k=1000.):
    """Body between sections: [(z, [(x, y) ...])] from the front to the rear, all with the same number of corners. regs - a piece of the texture for every side (one for all, if single); k - pixels per metre, less where the piece is too small."""
    regs = regs if isinstance(regs, list) else [regs]; n = len(secs[0][1]); P = [np.array([(x, y, z) for x, y in q]) for z, q in secs]; mid = np.concatenate(P).mean(0)
    def lay(Q, reg, a, b):
        q = np.stack([(Q - Q[0]) @ a, (Q - Q[0]) @ b], 1); q -= q.min(0); s = np.array([reg[2] - reg[0], reg[3] - reg[1]], float); return (np.array(reg[:2]) + q * min(k, *(s / np.maximum(q.max(0), 1e-6)))) / PX
    for A, B in zip(P, P[1:]):
        for j in range(n):
            m = (j + 1) % n; Q = np.array([A[j], B[j], B[m], A[m]]); a = A[m] - A[j]; f = np.cross(B[j] - A[j], A[m] - A[j])
            if np.linalg.norm(a) < 1e-5 or np.linalg.norm(f) < 1e-9: continue
            f *= np.sign(f @ (Q.mean(0) - mid)) or 1; b = np.cross(f, a); face(Q, lay(Q, regs[j % len(regs)], a / np.linalg.norm(a), b / np.linalg.norm(b)), f)
    for Q, s, c in ((P[0], 1, caps[0]), (P[-1], -1, caps[1])):
        if c: face(Q, lay(Q, c, np.array([1., 0, 0]), np.array([0, -1., 0])), np.array([0, 0, float(s)]))


def cut(x, y0, y1, c, d=None):
    """Rectangle with cut corners as a section: half width, bottom, top, size of the cut on top and at the bottom."""
    d = c if d is None else d; return [(x, y0 + d), (x, y1 - c), (x - c, y1), (-x + c, y1), (-x, y1 - c), (-x, y0 + d), (-x + d, y0), (x - d, y0)]


def gun(l, face):
    """The gun from the muzzle to the grips. l - level: 0 whole, 1 without small parts, 2 only the big ones."""
    n = (14, 8, 5)[l]; rect = lambda x, y0, y1: [(x, y0), (x, y1), (-x, y1), (-x, y0)]; sec = (lambda x, y0, y1, c, d=None: cut(x, y0, y1, c, d)) if l < 2 else (lambda x, y0, y1, c, d=None: rect(x, y0, y1))
    pipe(face, [(.900, .0175), (.864, .0175), (.860, .0134), (.352, .0170)] if l < 2 else [(.900, .0165), (.300, .0170)], n, STEEL, ends=(MUZZLE, None))
    pipe(face, [(.302, .0182), (.124, .0182)] if l < 2 else [(.300, .0182), (-.060, .0190)], n, STEEL2, v=(0, .5))
    if l < 2: pipe(face, [(.063, .0205), (-.056, .0205)], n, STEEL2, v=(.5, .9)); pipe(face, [(.063, .0115), (-.056, .0115)], (8, 5)[l], WORN, c=(0, -.034), v=(0, .4))
    # gas block and the gas cylinder under the barrel
    ring = {0: [(.0225, -.004), (.0205, .012), (.010, .0235), (-.010, .0235), (-.0205, .012), (-.0225, -.004), (-.0195, -.034), (-.013, -.0505), (.013, -.0505), (.0195, -.034)], 1: [(.0225, 0), (.012, .023), (-.012, .023), (-.0225, 0), (-.015, -.050), (.015, -.050)], 2: rect(.021, -.050, .022)}[l]
    slab(face, [(.352, ring), (.300, ring)], DARK)
    if l == 0: pipe(face, [(.368, .0125), (.352, .0148)], 10, STEEL2, c=(0, -.034), ends=(DOME, None), v=(0, .1))
    pipe(face, {0: [(.300, .0150), (.252, .0150), (.245, .0195), (.186, .0195), (.179, .0150), (.124, .0150)], 1: [(.300, .0165), (.124, .0165)], 2: [(.300, .0165), (-.060, .0165)]}[l], (10, 6, 4)[l], WORN, c=(0, -.034))
    if l < 2: slab(face, [(.125, sec(.034, -.052, .028, .009)), (.062, sec(.034, -.052, .028, .009))], GREY)          # front trunnion, just before the plate of the port
    if l == 0:
        for s in (-1, 1):          # its pins
            a = np.arange(8) * np.pi / 4 + .39; p = lambda x, w: [np.array([s * x, -.008 + w * np.sin(q), .094 + w * np.cos(q)]) for q in a]; A_, B_ = p(.0335, .0120), p(.0400, .0105); face(B_, np.stack([DOME[0] + 30 * np.cos(a), DOME[1] + 30 * np.sin(a)], 1) / PX, np.array([float(s), 0, 0]))
            for j in range(8): m = (j + 1) % 8; face([A_[j], B_[j], B_[m], A_[m]], np.array([(852, 140), (860, 140), (860, 150), (852, 150)]) / PX, A_[j] + A_[m] - 2 * np.array([s * .0335, -.008, .094]))
    # receiver: a narrow front that passes behind the plate, the main body, the feed cover on top
    side = [GREY, DARK, GREY, DARK, GREY, DARK, PLATE, DARK] if l < 2 else [DARK]
    if l < 2: slab(face, [(-.055, sec(.029, -.050, .021, .008)), (-.088, sec(.040, -.056, .031, .009)), (-.160, sec(.040, -.056, .031, .009))], side, caps=(DARK, None))          # its front is narrower: at 55 degrees down and 30 to the side it swings past the notch and the bar under the glass
    slab(face, [(-.160 if l < 2 else -.060, sec(.046, -.064, .046, .011)), (-.500, sec(.046, -.064, .046, .011))], [PLATE, DARK, GREY, DARK, PLATE, DARK, DARK, DARK] if l < 2 else [DARK], k=700.)
    slab(face, [(-.160, sec(.060, .026, .064, .012, .006)), (-.186, sec(.074, .018, .080, .016, .008)), (-.355, sec(.074, .018, .080, .016, .008))] if l < 2 else [(-.160, rect(.072, .018, .078)), (-.355, rect(.072, .018, .078))], [GREY, DARK, PLATE, DARK, GREY, DARK, DARK, DARK] if l < 2 else [GREY])
    # belt: from a box that hangs on the cradle up into the left side of the cover
    X = [(-.072, .058), (-.094, .055), (-.108, .038), (-.112, .012), (-.112, -.010)] if l == 0 else [(-.072, .056), (-.104, .044), (-.112, -.010)] if l == 1 else []; z0, z1 = -.196, -.326
    w = np.concatenate([[0], np.cumsum([np.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(X, X[1:])])]) if X else []
    for i in range(len(X) - 1):
        (xa, ya), (xb, yb) = X[i:i + 2]; o = np.array([yb - ya, xa - xb, 0.]); o /= np.linalg.norm(o); o *= np.sign(o @ [-1, .4, 0]); va, vb = (BELT[1] + 40 + w[i + q] * 1100 for q in (0, 1)); t_ = o * .012
        A_ = [np.array([xa, ya, z0]), np.array([xb, yb, z0]), np.array([xb, yb, z1]), np.array([xa, ya, z1])]; uv = np.array([(BELT[0], va), (BELT[0], vb), (BELT[2], vb), (BELT[2], va)]) / PX; face(A_, uv, o); face([p - t_ for p in A_], uv, -o)
        for z, s in ((z0, 1), (z1, -1)): a, b = np.array([xa, ya, z]), np.array([xb, yb, z]); face([a, b, b - t_, a - t_], np.array([(BELT[0] + 4, va), (BELT[0] + 4, vb), (BELT[0] + 14, vb), (BELT[0] + 14, va)]) / PX, np.array([0, 0, float(s)]))
    if l < 2: slab(face, [(-.186, [(-.056, -.088), (-.056, -.008), (-.120, -.008), (-.120, -.088)]), (-.336, [(-.056, -.088), (-.056, -.008), (-.120, -.008), (-.120, -.088)])], [DARK, GREY, PLATE, DARK], caps=(PLATE, PLATE))
    # right side: the charging cylinder with its clamp; behind: the buffer
    if l < 2:
        pipe(face, [(-.124, .0110), (-.132, .0165), (-.425, .0165), (-.436, .0110)], (9, 5)[l], STEEL2, c=(.0625, -.016), ends=(DOME, DOME))
        if l == 0: pipe(face, [(-.224, .0165), (-.225, .0205), (-.262, .0205), (-.263, .0165)], 9, PALE, c=(.0625, -.016), v=(0, .3)); pipe(face, .0065, 5, KNURL, path=[(.0625, -.018, -.436), (.070, -.030, -.470), (.064, -.050, -.505), (.040, -.056, -.545), (.014, -.046, -.572), (.004, -.030, -.590)])
    pipe(face, [(-.498, .0310), (-.584, .0310), (-.596, .0240)] if l == 0 else [(-.498, .0300), (-.592, .0290)], (12, 7, 5)[l], STEEL2, c=(0, -.008), ends=(None, DOME))
    # cradle under the receiver, its cheeks with the bolts, and the two grips
    if l < 2: slab(face, [(-.068, rect(.030, -.090, -.062)), (-.300, rect(.030, -.090, -.062))], [GREY, DARK, GREY, PLATE])
    if l == 0:
        for s in (-1, 1):
            q = [(s * .047, -.086), (s * .047, .012), (s * .054, .012), (s * .054, -.086)]; slab(face, [(-.108, q), (-.166, q)], GREY, caps=(DARK, DARK))
            a = np.arange(8) * np.pi / 4; p = lambda x, w: [np.array([s * x, -.030 + w * np.sin(q), -.137 + w * np.cos(q)]) for q in a]; A_, B_ = p(.0535, .0150), p(.0590, .0130); face(B_, np.stack([DOME[0] + 30 * np.cos(a), DOME[1] + 30 * np.sin(a)], 1) / PX, np.array([float(s), 0, 0]))
            for j in range(8): m = (j + 1) % 8; face([A_[j], B_[j], B_[m], A_[m]], np.array([(970, 810), (976, 810), (976, 820), (970, 820)]) / PX, A_[j] + A_[m] - 2 * np.array([s * .0535, -.030, -.137]))
            pipe(face, .0065, 5, WORN, path=[(s * .044, -.020, -.470), (s * .078, -.020, -.496), (s * .086, -.020, -.505)], v=(0, .3)); pipe(face, .0125, 7, WOOD, path=[(s * .086, .052, -.505), (s * .086, 0, -.508), (s * .086, -.050, -.502)], ends=(DOME, DOME))


# The sight itself is our own as well (version 29). On the stock model the pane is a lopsided polygon, its front and back outlines do not match (dark splinters and gaps along the edge),
# the holder is ragged, and the pane leans 30 degrees, so the gunner sees the rings as ovals.
TPM, LEAN = 3.372, 1 / np.cos(np.radians(30)); UP, FWD = np.array([0, np.cos(np.radians(30)), -.5]), np.array([0, .5, np.cos(np.radians(30))])       # texture units per metre; stretch that makes the rings round; axes of the pane
RET = np.array([.6396, .3118]); THICK = .005                  # reticle in the texture, thickness of the pane


def pane(n):
    """Outline of the pane in texture pixels, following the drawn one: big arc on top, straight sides, shoulders, small arc in the holder. Counterclockwise for the gunner's texture, 1.5 px inside the drawing."""
    q = 1.5; a = np.linspace(0, np.pi, n + 1); top = np.stack([656 - (83 - q) * np.cos(a), 316 + (83 - q) * np.sin(a)], 1); b = np.linspace(np.arcsin(10 / 63), np.pi - np.arcsin(10 / 63), max(n // 2, 3) + 1)
    return np.concatenate([top, [[656 + 83 - q, 250]], np.stack([655.5 + (63 - q) * np.cos(b), 260 - (63 - q) * np.sin(b)], 1), [[656 - 83 + q, 250]]]) / 1024


def sight(l, bits):
    """Pedestal, housing with the lens, two ears and the pane: {gun, glass} -> (vertices, triangles). In the axes of the gun, like the stock sight."""
    out, face = shaper(bits); C = np.array([conf.RING[0], conf.RING[1], conf.RINGZ]); n = (24, 12, 6)[l]; at = lambda x, s, d: C + np.array([1., 0, 0]) * x + UP * s + FWD * d
    X0, X1, Y0, Y1, Z0, Z1 = C[0] - .0252, C[0] + .0252, .1956, .2169, -.1241, -.0700; ex, ey, ez = np.eye(3)
    for x, u0, u1, w in ((X1, .504, .469, ex), (X0, .356, .391, -ex)): face([(x, Y0, Z1), (x, Y1, Z1), (x, Y1, Z0), (x, Y0, Z0)], [(u0, .104), (u1, .104), (u1, .187), (u0, .187)], w)
    for z, a, b, w in ((Z1, .026, .104, ez), (Z0, .266, .187, -ez)): face([(X1, Y0, z), (X1, Y1, z), (X0, Y1, z), (X0, Y0, z)], [(.356, a), (.391, a), (.391, b), (.356, b)], w)
    for y, w in ((Y1, ey), (Y0, -ey)): face([(X1, y, Z1), (X1, y, Z0), (X0, y, Z0), (X0, y, Z1)], [(.469, .104), (.469, .187), (.391, .187), (.391, .104)], w)
    q_ = [(C[0] + .015, .172), (C[0] + .015, Y0 + .001), (C[0] - .015, Y0 + .001), (C[0] - .015, .172)]; slab(face, [(-.078, q_), (-.116, q_)], GREY, caps=(GREY, GREY))          # pedestal on the feed cover
    # lens: ring and a low dome
    k = (20, 10, 6)[l]; a = np.arange(k) * 2 * np.pi / k; cs = np.stack([np.cos(a), np.sin(a)], 1); ring = lambda r, y: np.stack([C[0] + r * cs[:, 0], np.full(k, y), -.1040 + r * cs[:, 1]], 1); T = lambda c, r: (np.array(c) + r * cs) / 1024; o, i, e = ring(.0185, Y1 - .001), ring(.0185, .2200), ring(.0125, .2205)
    for j in range(k):
        j2 = (j + 1) % k; rad = np.array([cs[j, 0], 0, cs[j, 1]]), np.array([cs[j2, 0], 0, cs[j2, 1]]); u = 733 / 1024, 743 / 1024
        face([o[j], i[j], i[j2], o[j2]], [(u[0], .05), (u[1], .05), (u[1], .06), (u[0], .06)], rad[0], N=[rad[0], rad[0], rad[1], rad[1]])
        R0, R1 = T((703, 50), 38), T((703, 50), 26); face([i[j], e[j], e[j2], i[j2]], [R0[j], R1[j], R1[j2], R0[j2]], ey)
        L0 = T((615, 50), 41); nn = [np.array([.45 * r[0], .89, .45 * r[2]]) for r in rad]; face([e[j], (C[0], .2225, -.1040), e[j2]], [L0[j], (615 / 1024, 50 / 1024), L0[j2]], ey, N=[nn[0], ey, nn[1]])
    # pane
    q = pane(n); sx = (RET[0] - q[:, 0]) / TPM; s = (q[:, 1] - RET[1]) / TPM * LEAN; m = len(q); mir = np.stack([2 * RET[0] - q[:, 0], q[:, 1]], 1); mid = np.array([0, s.mean()])
    c = .0008 if l == 0 else 0; k_ = 1 - c / .024; bx, bs = mid[0] + sx * k_, mid[1] + (s - mid[1]) * k_; ins = lambda uv: np.array([RET[0], RET[1] + mid[1] * TPM / LEAN]) + (uv - [RET[0], RET[1] + mid[1] * TPM / LEAN]) * k_
    hub = np.array([0., 0.])                                  # fans start at the reticle: no long splinters
    for uv, d, w in ((ins(q), 0, -FWD), (ins(mir), THICK, FWD)):
        for j in range(m): j2 = (j + 1) % m; face([at(*hub, d), at(bx[j], bs[j], d), at(bx[j2], bs[j2], d)], [RET, uv[j], uv[j2]], w, "glass")
    t = np.stack([sx, s], 1); g = np.roll(t, -1, 0) - t; g = np.stack([-g[:, 1], g[:, 0]], 1); g /= np.linalg.norm(g, axis=1)[:, None]; g *= np.sign(np.einsum("ij,ij->i", g, (t + np.roll(t, -1, 0)) / 2 - mid))[:, None]
    for j in range(m):
        j2 = (j + 1) % m; vn = []
        for a_, b_ in ((j, j - 1), (j, j2)): h = g[a_] + (g[b_] if g[a_] @ g[b_] > .8 else 0); h = h / np.linalg.norm(h); vn.append(np.array([1., 0, 0]) * h[0] + UP * h[1])
        w = np.array([1., 0, 0]) * g[j, 0] + UP * g[j, 1]; rows = [(bx, bs, 0), (sx, s, c), (sx, s, THICK - c), (bx, bs, THICK)] if c else [(sx, s, 0), (sx, s, THICK)]; v0, v1 = .05 + .1 * j / m, .05 + .1 * (j + 1) / m
        for r, (A, B) in enumerate(zip(rows, rows[1:])):
            tilt = (0 if not c else (-1, 0, 1)[r]) * FWD * .9; N = [(x + tilt) / np.linalg.norm(x + tilt) for x in (vn[0], vn[0], vn[1], vn[1])]; ua, ub = .5367 + .015 * r / len(rows), .5367 + .015 * (r + 1) / len(rows)
            face([at(A[0][j], A[1][j], A[2]), at(B[0][j], B[1][j], B[2]), at(B[0][j2], B[1][j2], B[2]), at(A[0][j2], A[1][j2], A[2])], [(ua, v0), (ub, v0), (ub, v1), (ua, v1)], w, "glass", N)
    # two ears that hold the shoulders of the pane
    H, TIP, BOT = .0252, -.0215, -.0440; k = (6, 3, 1)[l]; sc = -.0202; cut = lambda s_, f: f * np.sqrt(max(1 - ((s_ - sc) / .0207) ** 2, 0)) * .0183; S_ = np.linspace(-.0385, TIP, k + 1); D0, D1 = -.0012, THICK + .0012; ch = .003
    for sd in (-1, 1):
        E = [(cut(x, .92), x) for x in S_]; tex = [(cut(x, 1.1), x) for x in S_]; P = [(H, BOT), (.004, BOT), *E, (H - ch, TIP), (H, TIP - ch)]; Q = [(H, BOT), (.004, BOT), *tex, (H - ch, TIP), (H, TIP - ch)]
        for d, w, v in ((D0, -FWD, lambda x: .173 + .056 * (x - BOT) / (TIP - BOT)), (D1, FWD, lambda x: .102 + .067 * (x - BOT) / (TIP - BOT))):
            uv = [(RET[0] + .0014 + sd * min(x, .0238) * TPM * (-1 if d == D0 else 1), v(y)) for x, y in Q]
            for j in range(1, len(P) - 3): face([at(sd * P[0][0], P[0][1], d), at(sd * P[j][0], P[j][1], d), at(sd * P[j + 1][0], P[j + 1][1], d)], [uv[0], uv[j], uv[j + 1]], w)
            for j in (len(P) - 3, len(P) - 2): face([at(sd * P[0][0], P[0][1], d), at(sd * P[j][0], P[j][1], d), at(sd * P[j + 1][0], P[j + 1][1], d)], [uv[0], uv[j], uv[j + 1]], w)
        for j in range(1, len(P)):
            a_, b_ = P[j], P[(j + 1) % len(P)]; o_ = np.array([b_[1] - a_[1], a_[0] - b_[0]]); o_ = o_ / np.linalg.norm(o_); cen = np.array([.0215, -.030]); o_ = o_ * (1 if o_ @ (np.add(a_, b_) / 2 - cen) > 0 else -1)
            face([at(sd * a_[0], a_[1], D0), at(sd * a_[0], a_[1], D1), at(sd * b_[0], b_[1], D1), at(sd * b_[0], b_[1], D0)], [(.732, .045), (.743, .045), (.743, .06), (.732, .06)], np.array([1., 0, 0]) * sd * o_[0] + UP * o_[1])
        if l == 0:                                            # bolt head on the front of the ear
            a = np.arange(8) * np.pi / 4 + .39; bc = (sd * .0214, -.0285); p = lambda r, d: [at(bc[0] + r * np.cos(x), bc[1] + r * np.sin(x), d) for x in a]; top, base = p(.0024, D1 + .0014), p(.0029, D1 - .0002)
            face(top, [((641 + 13 * np.cos(x)) / 1024, (143 + 13 * np.sin(x)) / 1024) for x in a], FWD)
            for j in range(8): j2 = (j + 1) % 8; face([base[j], top[j], top[j2], base[j2]], [(.732, .07), (.738, .07), (.738, .08), (.732, .08)], np.add(base[j], base[j2]) / 2 - at(*bc, D1))
    return {d: (np.concatenate(V), np.concatenate(F)) for d, (V, F) in out.items()}


def lod(m, l):
    """One level of the gun: {gun, glass} -> vertices and indices, and the materials of the stock mesh."""
    V0 = m.vertices.reshape(-1, m.stride // 4); I = np.asarray(m.indices); mats = {}; bits = None
    for a in m.geoms[1][l].materials:
        d = "glass" if a.alphamode else "gun"; mats[d] = (a.alphamode, a.technique, [a.maps[0], a.maps[-1]] if a.alphamode else a.maps)          # no normal map on the pane: it made the glass look bumpy
        if d == "gun": bits = V0[I[a.istart] + a.vstart, 6]
    own, face = shaper(bits); gun(l, face); g = np.concatenate(own["gun"][0]); g[:, :3] -= OFF; s = sight(l, bits); out = {}
    for d, parts in (("gun", [(g, np.concatenate(own["gun"][1])), s["gun"]]), ("glass", [s["glass"]])):
        V = np.concatenate([v for v, _ in parts]).astype("<f4"); F = np.concatenate([f + sum(len(v) for v, _ in parts[:i]) for i, (_, f) in enumerate(parts)]); q, k, F2 = np.unique(V.round(6), axis=0, return_index=True, return_inverse=True); out[d] = (V[k], F2.reshape(-1)[F.reshape(-1)].astype(int))
    return out, mats


def build(path, game):
    m = S.parse(zipfile.ZipFile(game).read(SRC), bundled=True); R = [lod(m, l) for l in range(len(m.geoms[1]))]; L.write_bundled(path, [[R[0][0]], [r[0] for r in R]], R[0][1]); return [sum(len(f) // 3 for _, f in r[0].values()) for r in R]
