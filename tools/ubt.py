"""The gondola gun: the stock Berezin UBT with its ring sight moved from the left side to the top (asked by the user, version 22). The stock mesh cannot do that, so this is the only weapon model of our own; textures and sounds stay stock."""
import zipfile
import numpy as np
from bf2map import staticmesh as S
import conf, meshlib as L

SRC = "weapons/stationary/berezin_ubt/meshes/berezin_ubt.bundledmesh"; OLD = np.array([-.0765, .1614]); DZ = .13      # centre of the reticle on the stock model; the sight also goes forward, clear of the cocking handle
MOVE = np.array([conf.RING[0] - OLD[0], conf.RING[1] - OLD[1], DZ]); COVER = .124          # top of the receiver


def pieces(P, F):
    """Connected pieces of a triangle list, by position."""
    _, v = np.unique(P.round(4), axis=0, return_inverse=True); v = v.reshape(-1); p = np.arange(v.max() + 1)
    def f(x):
        while p[x] != x: p[x] = p[p[x]]; x = p[x]
        return x
    for a, b, c in v[F]: r = f(a); p[f(b)] = r; p[f(c)] = r
    return np.array([f(a) for a in v[F[:, 0]]])


def block(lo, hi, uv, bits):
    """Dark box between two corners."""
    lo, hi = np.array(lo), np.array(hi); V, F = [], []
    for ax in range(3):
        for s in (-1, 1):
            n = np.zeros(3); n[ax] = s; u, w = np.eye(3)[(ax + 1) % 3], np.eye(3)[(ax + 2) % 3]; b = len(V)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                r = np.zeros(12, np.float32); r[:3] = (lo + hi) / 2 + (n + i * u + j * w) * (hi - lo) / 2; r[3:6] = n; r[6] = bits; r[7:9] = uv; r[9:12] = u; V.append(r)
            F += [[b, b + 1, b + 2], [b, b + 2, b + 3]] if s > 0 else [[b, b + 2, b + 1], [b, b + 3, b + 2]]
    return np.array(V, np.float32), np.array(F)


# The sight itself is our own as well (version 29). On the stock model the pane is a lopsided polygon, its front and back outlines do not match (dark splinters and gaps along the edge),
# the holder is ragged, and the pane leans 30 degrees, so the gunner sees the rings as ovals.
TPM, LEAN = 3.372, 1 / np.cos(np.radians(30)); UP, FWD = np.array([0, np.cos(np.radians(30)), -.5]), np.array([0, .5, np.cos(np.radians(30))])       # texture units per metre; stretch that makes the rings round; axes of the pane
RET = np.array([.6396, .3118]); THICK = .005                  # reticle in the texture, thickness of the pane


def pane(n):
    """Outline of the pane in texture pixels, following the drawn one: big arc on top, straight sides, shoulders, small arc in the holder. Counterclockwise for the gunner's texture, 1.5 px inside the drawing."""
    q = 1.5; a = np.linspace(0, np.pi, n + 1); top = np.stack([656 - (83 - q) * np.cos(a), 316 + (83 - q) * np.sin(a)], 1); b = np.linspace(np.arcsin(10 / 63), np.pi - np.arcsin(10 / 63), max(n // 2, 3) + 1)
    return np.concatenate([top, [[656 + 83 - q, 250]], np.stack([655.5 + (63 - q) * np.cos(b), 260 - (63 - q) * np.sin(b)], 1), [[656 - 83 + q, 250]]]) / 1024


def sight(l, bits):
    """Housing with the lens, two ears and the pane: {gun, glass} -> (vertices, triangles)."""
    q = np.array([bits], np.float32).view(np.uint32) & ~np.uint32(0x10000); plain, mirrored = q.view(np.float32)[0], (q | np.uint32(0x10000)).view(np.float32)[0]          # mirrored UV needs its flag, as on the stock mesh
    out = dict(gun=([], []), glass=([], [])); C = np.array([conf.RING[0], conf.RING[1], conf.RINGZ]); n = (24, 12, 6)[l]
    at = lambda x, s, d: C + np.array([1., 0, 0]) * x + UP * s + FWD * d

    def face(P, uv, want, d="gun", N=None):
        """Convex polygon turned to `want`; N - normals per point for smooth edges."""
        P, uv = np.array(P, float), np.array(uv, float); f = np.cross(P[1:-1] - P[0], P[2:] - P[0]).sum(0)
        if f @ want < 0: P, uv, N = P[::-1], uv[::-1], None if N is None else np.array(N)[::-1]
        f = f / np.linalg.norm(f) * np.sign(f @ want); V, F = out[d]; b = sum(map(len, V)); A = np.linalg.lstsq(np.c_[uv, np.ones(len(uv))], P, rcond=None)[0][0]; r = np.zeros((len(P), 12), np.float32); r[:, :3] = P; r[:, 3:6] = f if N is None else N; r[:, 7:9] = uv; r[:, 9:12] = A / (np.linalg.norm(A) + 1e-9); d1, d2 = (uv[1:-1] - uv[0]).T, (uv[2:] - uv[0]).T; r[:, 6] = mirrored if (d1[0] * d2[1] - d1[1] * d2[0]).sum() < 0 else plain; V.append(r); F.append([[b, b + i, b + i + 1] for i in range(1, len(P) - 1)])

    X0, X1, Y0, Y1, Z0, Z1 = C[0] - .0252, C[0] + .0252, .1956, .2169, -.1241, -.0700; ex, ey, ez = np.eye(3)
    for x, u0, u1, w in ((X1, .504, .469, ex), (X0, .356, .391, -ex)): face([(x, Y0, Z1), (x, Y1, Z1), (x, Y1, Z0), (x, Y0, Z0)], [(u0, .104), (u1, .104), (u1, .187), (u0, .187)], w)
    for z, a, b, w in ((Z1, .026, .104, ez), (Z0, .266, .187, -ez)): face([(X1, Y0, z), (X1, Y1, z), (X0, Y1, z), (X0, Y0, z)], [(.356, a), (.391, a), (.391, b), (.356, b)], w)
    for y, w in ((Y1, ey), (Y0, -ey)): face([(X1, y, Z1), (X1, y, Z0), (X0, y, Z0), (X0, y, Z1)], [(.469, .104), (.469, .187), (.391, .187), (.391, .104)], w)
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
    V0 = m.vertices.reshape(-1, m.stride // 4); I = np.asarray(m.indices); out = {}; mats = {}
    for a in m.geoms[1][l].materials:
        d = "glass" if a.alphamode else "gun"; mats[d] = (a.alphamode, a.technique, [a.maps[0], a.maps[-1]] if a.alphamode else a.maps)          # no normal map on the pane: it made the glass look bumpy
        F = (I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3); q, F = np.unique(F, return_inverse=True); V = V0[q].copy(); F = F.reshape(-1, 3); c = pieces(V[:, :3], F); keep = np.ones(len(F), bool); dark = None
        for k in set(c):
            t = c == k; i = np.unique(F[t]); lo, hi = V[i, :3].min(0), V[i, :3].max(0)
            if hi[0] < -.05 and lo[1] > .10 and hi[2] < -.198 and lo[2] > -.262:
                dark = V[i[V[i, 1].argmin()], 7:9] if dark is None or t.sum() > 9 else dark; keep[t] = False          # the stock sight: replaced by sight()
            elif hi[0] < -.024 and lo[1] > .07 and lo[2] > -.21 and hi[2] < -.08 and hi[0] - lo[0] > .005: keep[t] = False          # bracket of the sight on the side
        F = F[keep]
        if d == "gun":
            assert dark is not None, ("sight not found", l); bits = V[0, 6]; y = .107 + MOVE[1]; z = -.2285 + DZ; X = conf.RING[0]
            for lo, hi in ([((X - .011, COVER - .004, z - .020), (X + .011, y + .006, z + .012)), ((X - .019, COVER - .004, z - .034), (X + .019, COVER + .008, z + .026))] if l == 0 else [((X - .011, COVER - .004, z - .020), (X + .011, y + .006, z + .012))]): v, f = block(lo, hi, dark, bits); F = np.concatenate([F, f + len(V)]); V = np.concatenate([V, v])
        if d == "gun": own = sight(l, V[0, 6])
        v, f = own[d]; F = np.concatenate([F, f + len(V)]); V = np.concatenate([V, v]).astype(np.float32); q, F = np.unique(F, return_inverse=True); out[d] = (V[q].astype("<f4"), F.reshape(-1).astype(int))
    return out, mats


def build(path, game):
    m = S.parse(zipfile.ZipFile(game).read(SRC), bundled=True); R = [lod(m, l) for l in range(len(m.geoms[1]))]; L.write_bundled(path, [[R[0][0]], [r[0] for r in R]], R[0][1]); return [sum(len(f) // 3 for _, f in r[0].values()) for r in R]
