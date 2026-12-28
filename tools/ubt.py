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


def lod(m, l):
    V0 = m.vertices.reshape(-1, m.stride // 4); I = np.asarray(m.indices); out = {}; mats = {}
    for a in m.geoms[1][l].materials:
        d = "glass" if a.alphamode else "gun"; mats[d] = (a.alphamode, a.technique, a.maps); F = (I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3); q, F = np.unique(F, return_inverse=True); V = V0[q].copy(); F = F.reshape(-1, 3); c = pieces(V[:, :3], F); keep = np.ones(len(F), bool); dark = None
        for k in set(c):
            t = c == k; i = np.unique(F[t]); lo, hi = V[i, :3].min(0), V[i, :3].max(0)
            if hi[0] < -.05 and lo[1] > .10 and hi[2] < -.198 and lo[2] > -.262:
                V[i, :3] += MOVE.astype(np.float32); dark = V[i[V[i, 1].argmin()], 7:9] if dark is None or t.sum() > 9 else dark
            elif hi[0] < -.024 and lo[1] > .07 and lo[2] > -.21 and hi[2] < -.08 and hi[0] - lo[0] > .005: keep[t] = False          # bracket of the sight on the side
        F = F[keep]
        if d == "gun":
            assert dark is not None, ("sight not found", l); bits = V[0, 6]; y = .107 + MOVE[1]; z = -.2285 + DZ; X = conf.RING[0]
            for lo, hi in ([((X - .011, COVER - .004, z - .020), (X + .011, y + .006, z + .012)), ((X - .019, COVER - .004, z - .034), (X + .019, COVER + .008, z + .026))] if l == 0 else [((X - .011, COVER - .004, z - .020), (X + .011, y + .006, z + .012))]): v, f = block(lo, hi, dark, bits); F = np.concatenate([F, f + len(V)]); V = np.concatenate([V, v])
        q, F = np.unique(F, return_inverse=True); out[d] = (V[q].astype("<f4"), F.reshape(-1).astype(int))
    return out, mats


def build(path, game):
    m = S.parse(zipfile.ZipFile(game).read(SRC), bundled=True); R = [lod(m, l) for l in range(len(m.geoms[1]))]; L.write_bundled(path, [[R[0][0]], [r[0] for r in R]], R[0][1]); return [sum(len(f) // 3 for _, f in r[0].values()) for r in R]
