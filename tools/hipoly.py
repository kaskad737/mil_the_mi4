"""High to low poly baking. Small raised parts (louvred side lid, grille ribs, window rubber, bolt heads, vent frame) are built as a detailed mesh, Mesh.hi, that never goes into the game.
From every texel of the light model rays go to that mesh; height, normal and material of what they meet end up in the textures. bevels() rounds the sharp edges of machined parts in the same way.
Slopes are metres of height per metre along u and v of the texture, the convention of paint.exterior: the normal is (-sx, -sy, 1)."""
import ctypes
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from meshlib import _lib, ptr, raster, corner, norm

_lib.hits.argtypes = [ctypes.c_int, *[ctypes.c_void_p] * 2, ctypes.c_int, ctypes.c_void_p, ctypes.c_double, *[ctypes.c_void_p] * 3]
SS, FRONT, STEEP = 4, .060, 3.          # rays per texel side; reach outwards, metres; the steepest slope that is kept


def hits(P, N, V):
    P, N, V = (np.ascontiguousarray(q, np.float64) for q in (P, N, V)); h, o, k = np.empty(len(P)), np.empty_like(P), np.empty(len(P), np.uint8); _lib.hits(len(P), ptr(P), ptr(N), len(V), ptr(V), FRONT, ptr(h), ptr(o), ptr(k)); return h, o, k > 0


def frame(P3, K, y, x):
    """Steps of the machine point for one texel along u and v, only from texels of the same chart."""
    H, W = K.shape; o = []
    for dy, dx in ((0, 1), (1, 0)):
        s = np.zeros((len(y), 3)); n = np.zeros(len(y))
        for e in (-1, 1): a, b = np.clip(y + dy * e, 0, H - 1), np.clip(x + dx * e, 0, W - 1); ok = K[a, b] == K[y, x]; s += (P3[a, b] - P3[y, x]) * (e * ok)[:, None]; n += ok
        o.append(s / np.maximum(n, 1)[:, None])
    return o


def slope(n, N, T, B):
    k = np.maximum(np.einsum("ij,ij->i", n, N), 1 / STEEP); return np.stack([-np.einsum("ij,ij->i", n, norm(q - N * np.einsum("ij,ij->i", q, N)[:, None])) / k for q in (T, B)], 1)


def bake(hi, names, P3, N3, K):
    """hi: [(triangles n*3*6, host charts, material)] -> dict of H*W maps: cov - share of the texel covered, h - height, sx, sy - slopes, mat - number of the material + 1; mats - their names."""
    H, W = K.shape; o = dict(cov=np.zeros((H, W)), h=np.zeros((H, W)), sx=np.zeros((H, W)), sy=np.zeros((H, W)), mat=np.zeros((H, W), int)); base = np.array([n.split("@")[0] for n in names]); mats = sorted({q[2] for q in hi}); at = {}; blank, done = set(), set()
    for host in {q[1] for q in hi}: y, x = np.nonzero(np.isin(K, np.nonzero(np.isin(base, host))[0])); at[host] = y, x, P3[y, x]
    def one(q):
        V, host, mat = q; y, x, P = at[host]; c = V[..., :3].reshape(-1, 3).mean(0); r = np.linalg.norm(V[..., :3] - c, axis=2).max() + .02; lo, hi_ = V[..., :3].min((0, 1)) - FRONT, V[..., :3].max((0, 1)) + FRONT; k = ((P > lo) & (P < hi_)).all(1); y, x, P = y[k], x[k], P[k]
        if not len(y): return None
        N = N3[y, x]; T, B = frame(P3, K, y, x); f = (np.arange(SS) + .5) / SS - .5; R = [hits(P + T * a + B * b, N, V) for a in f for b in f]; cov = np.mean([r[2] for r in R], 0); k = cov > 0
        s = np.mean([slope(r[1], N, T, B) for r in R], 0); return y[k], x[k], cov[k], np.mean([r[0] for r in R], 0)[k], s[k], mat
    with ThreadPoolExecutor(8) as ex: L = list(ex.map(one, hi))
    for q, r in zip(hi, L):
        if r is None or not len(r[0]): blank.add(q[1][0]); continue
        done.add(q[1][0]); y, x, c, h, s, mat = r; o["cov"][y, x] = np.minimum(1, o["cov"][y, x] + c); o["h"][y, x] = np.maximum(o["h"][y, x], h); o["sx"][y, x] += s[:, 0]; o["sy"][y, x] += s[:, 1]; o["mat"][y, x] = mats.index(mat) + 1
    print("baked from the detailed mesh: %d parts, %d triangles, %d texels; charts without a trace of it: %s" % (len(hi), sum(len(q[0]) for q in hi), (o["cov"] > 0).sum(), sorted(blank - done) or "none")); return dict(o, mats=mats)          # a second part on the same chart leaves no trace of its own


def bevels(meshes, charts, names, P3, K, ok, r):
    """Rounded edges: within r of a convex edge the normal leans to the neighbour face and meets it half way. ok(group) - which parts. -> slopes sx, sy (H*W)."""
    H, W = K.shape; S = np.zeros((H, W, 2)); done = np.zeros((H, W), bool); ix = {n: i for i, n in enumerate(names)}
    for m, off in meshes:
        for g in m.g:
            if g[3] not in ix or not ok(g): continue
            P = g[0] + np.asarray(off.get(g[5], (0, 0, 0))); F = g[2]; T = P[F]; n = norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); q = np.round(P * 5000).astype(int); E = {}
            for t, f in enumerate(F):
                for a in range(3): u, v = sorted((tuple(q[f[a]]), tuple(q[f[(a + 1) % 3]]))); E.setdefault((u, v), []).append((t, f[a], f[(a + 1) % 3]))
            face = np.round(np.concatenate([n * 40, np.einsum("ij,ij->i", n, T[:, 0])[:, None] * 800], 1)).astype(int); _, face = np.unique(face, axis=0, return_inverse=True); face = face.reshape(-1); edges = {}
            for L in E.values():
                if len(L) != 2: continue
                (a, i, j), (b, *_) = L
                if n[a] @ n[b] > np.cos(np.radians(max(g[6], 25))) or (T[b].mean(0) - P[i]) @ n[a] > -1e-6: continue          # shaded smooth, flat or hollow
                for t, o in ((a, b), (b, a)): edges.setdefault(face[t], []).append((P[i], P[j], n[o]))
            if not edges: continue
            uv = charts.uv(g[3], g[1]) * [W, H]; lo = np.maximum(np.floor(uv.min(0)).astype(int) - 1, 0); hi = np.minimum(np.ceil(uv.max(0)).astype(int) + 1, (W, H)); w, h = hi - lo; I, _, _ = raster(np.concatenate([uv - lo, np.zeros((len(uv), 1))], 1)[F], int(w), int(h)); win = np.s_[lo[1]:hi[1], lo[0]:hi[0]]; y, x = np.nonzero((I >= 0) & (K[win] == ix[g[3]]) & ~done[win])
            if not len(y): continue
            t = I[y, x]; y, x = y + lo[1], x + lo[0]; done[y, x] = True; p = P3[y, x]; Nf = n[t]; lean = np.zeros((len(y), 3))
            for f, L in edges.items():
                k = np.nonzero(face[t] == f)[0]
                for a, b, o in L if len(k) else (): d = b - a; s = np.clip(((p[k] - a) @ d) / max(d @ d, 1e-12), 0, 1); lean[k] += np.clip(1 - np.linalg.norm(p[k] - a - s[:, None] * d, axis=1) / r, 0, 1)[:, None] * o
            k = np.any(lean, 1); A_, B_ = frame(P3, K, y[k], x[k]); S[y[k], x[k]] = slope(norm(Nf[k] + lean[k]), Nf[k], A_, B_)
    return S[..., 0], S[..., 1]
