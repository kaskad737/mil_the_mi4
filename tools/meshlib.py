"""Meshes, UV layout and Refractor 2 file writing (.bundledmesh / .collisionmesh) for custom vehicles."""
import ctypes, heapq, math, os, struct, subprocess, tempfile
from pathlib import Path
import hashlib, json
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
import numpy as np
from bf2map import dds, staticmesh as S, colmesh as C

HERE = Path(__file__).parent
_so = Path(tempfile.gettempdir()) / f"mi4_raster_{os.getuid()}_{hashlib.sha1((HERE / 'raster.c').read_bytes()).hexdigest()[:12]}.so"
if not _so.exists():
    subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", str(_so), str(HERE / "raster.c"), "-lm"], check=True)
_lib = ctypes.CDLL(str(_so))
A = lambda *a: np.array(a, float)


def raster(tri, W, H):
    """tri (n,3,3) in screen points + depth -> id (-1 = empty), weights, depth."""
    v = np.ascontiguousarray(tri, np.float32)
    z = np.full(W * H, 1e30, np.float32); i = np.full(W * H, -1, np.int32); b0 = np.zeros(W * H, np.float32); b1 = b0.copy()
    p = lambda a: a.ctypes.data_as(ctypes.c_void_p)
    _lib.raster(len(v), p(v), W, H, p(z), p(i), p(b0), p(b1))
    b = np.stack([b0, b1, 1 - b0 - b1], 1).reshape(H, W, 3)
    return i.reshape(H, W), b, z.reshape(H, W)


ptr = lambda a: a.ctypes.data_as(ctypes.c_void_p)
_lib.edges.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_double, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
_lib.touch.argtypes = [ctypes.c_int, *[ctypes.c_void_p] * 2, ctypes.c_int, ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_double, ctypes.c_void_p]
_lib.noise.argtypes = [ctypes.c_int, ctypes.c_void_p, ctypes.c_double, ctypes.c_void_p, ctypes.c_void_p]
_lib.seen.argtypes = [ctypes.c_int, *[ctypes.c_void_p] * 2, ctypes.c_int, *[ctypes.c_void_p] * 2, ctypes.c_int, ctypes.c_void_p]
_lib.sky.argtypes = [ctypes.c_int, *[ctypes.c_void_p] * 2, ctypes.c_int, *[ctypes.c_void_p] * 2, ctypes.c_double, ctypes.c_int, *[ctypes.c_void_p] * 3, *[ctypes.c_double] * 2, *[ctypes.c_void_p] * 7]


def texel(uv, V, ch, P, N, K):
    """Writes point, normal and chart number into the free pixels under the triangles. uv (n,3,2) in pixels, V (n,3,6)."""
    uv, V = np.ascontiguousarray(uv, np.float32), np.ascontiguousarray(V, np.float32); H, W = K.shape; return _lib.texel(len(uv), ptr(uv), ptr(V), W, H, ch, ptr(K), ptr(P), ptr(N))


def noise(P, f, table):
    P = np.ascontiguousarray(P, np.float64); o = np.empty(len(P)); _lib.noise(len(P), ptr(P), f, ptr(table), ptr(o)); return o


def sky(P, N, T, c, R, res, dirs, reach):
    """Sums over the directions [(d, u, v, gain)] -> weight, weight of the open ones."""
    P, N, T, c = (np.ascontiguousarray(q, np.float64) for q in (P, N, T, c)); w, s = np.zeros(len(P)), np.zeros(len(P)); a = np.empty(len(T) * 9, np.float32); z, b0, b1 = (np.empty(res * res, np.float32) for _ in range(3)); i = np.empty(res * res, np.int32)
    for d, u, v, g in dirs: d, u, v = (np.ascontiguousarray(q, np.float64) for q in (d, u, v)); _lib.sky(len(P), ptr(P), ptr(N), len(T), ptr(T), ptr(c), R, res, ptr(d), ptr(u), ptr(v), g, reach or 0., ptr(a), ptr(z), ptr(i), ptr(b0), ptr(b1), ptr(w), ptr(s))
    return w, s


def warp(q, org, d, b):
    q, org, d, b = (np.ascontiguousarray(x, np.float64) for x in (q, org, d, b)); o = np.empty_like(q); _lib.warp(len(q), ptr(q), len(org), ptr(org), ptr(d), ptr(b), ptr(o)); return o


def fit(occ, m):
    """First free place for the mask, top row first -> (y, x) or None."""
    m = np.ascontiguousarray(m, np.uint8); h, w = m.shape; H, W = occ.shape
    if h > H or w > W: return None
    j = np.broadcast_to(np.arange(w, dtype=np.int32), m.shape); rs = np.ascontiguousarray(np.maximum.accumulate(np.where(m > 0, 0, j + 1), 1), np.int32); k = _lib.fit(ptr(occ), H, W, ptr(m), ptr(rs), h, w); return divmod(k, W) if k >= 0 else None


def dxt(a, alpha=False):
    """Blocks of one mip level: DXT1, or DXT5 when alpha is on. The fit is closer than that of bf2map.dds and keeps dark greys free of green and purple stains."""
    a = dds._full(np.asarray(a, np.float32)); h, w = a.shape[:2]; b = np.ascontiguousarray(a[..., :3].reshape(h // 4, 4, w // 4, 4, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 48)); o = np.empty((len(b), 8), np.uint8); n = 4096
    with ThreadPoolExecutor(6) as ex: list(ex.map(lambda i: _lib.dxt(len(b[i:i + n]), ptr(b[i:i + n]), ptr(o[i:i + n])), range(0, len(b), n)))
    return np.stack([dds._alpha(a[..., 3]), o.view("<u8")[:, 0]], 1).tobytes() if alpha else o.tobytes()


def touch(P, N, T, reach, n=96):
    """Contact shade 0..1 that the triangles T of a part throw on points of the skin closer than reach."""
    D = sphere(n); P, N, T = (np.ascontiguousarray(q, np.float64) for q in (P, N, T)); o = np.empty(len(P)); _lib.touch(len(P), ptr(P), ptr(N), len(T), ptr(T), n, ptr(D), reach, ptr(o)); return o


def sphere(n):
    """n unit vectors spread evenly all around."""
    i = np.arange(n) + .5; y = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; return np.ascontiguousarray(np.stack([np.cos(a) * np.sqrt(1 - y * y), y, np.sin(a) * np.sqrt(1 - y * y)], 1))


def seen(jobs, T, n=2000):
    """For every job (points of one face, its unit normal): is any point visible from outside past the triangles T? A closed direction needs a face turned to the viewer: the game does not draw faces from behind."""
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; c = T.mean(1); Q = np.ascontiguousarray(np.concatenate([T[:, 0], e1, e2, np.cross(e1, e2)], 1)); B = np.ascontiguousarray(np.concatenate([c, np.linalg.norm(T - c[:, None], axis=2).max(1)[:, None]], 1)); D = sphere(n)[np.random.default_rng(1).permutation(n)]
    def one(a): P, d = (np.ascontiguousarray(q, np.float64) for q in a); return bool(_lib.seen(len(P), ptr(P), ptr(d), len(Q), ptr(Q), ptr(B), n, ptr(D)))
    with ThreadPoolExecutor(8) as ex: return np.array(list(ex.map(one, jobs)), bool)


def areas(on, K):
    """Connected areas of the mask inside single UV charts: label map (-1 outside)."""
    on, K = np.ascontiguousarray(on, np.uint8), np.ascontiguousarray(K, np.int32); o = np.empty(K.shape, np.int32); _lib.areas(*K.shape, ptr(on), ptr(K), ptr(o)); return o


def weld(P, part=None, extra=None):
    """Vertex numbers of the triangles P: equal place (and part, and UV in extra) means equal number."""
    k = [np.round(P.reshape(-1, 3) * 5000)] + ([] if part is None else [np.repeat(part, 3)[:, None]]) + ([] if extra is None else [np.round(extra.reshape(-1, 2) * 20000)]); return np.unique(np.concatenate(k, 1).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1, 3)


def pieces(v):
    """Number of the connected piece of every triangle."""
    l = np.arange(v.max() + 1)
    while True:
        m = l[v].min(1); q = l.copy(); np.minimum.at(q, v.reshape(-1), np.repeat(m, 3))
        if (q == l).all(): return l[v[:, 0]]
        l = q


def pairs(v):
    """Edges of a welded mesh: number of triangles at every half-edge, and the pairs of triangles that share an edge alone: triangle, corner, triangle, corner, both run the same way."""
    a, b = v, np.roll(v, -1, 1); s = (np.minimum(a, b).astype(np.int64) * (v.max() + 1) + np.maximum(a, b)).reshape(-1); _, i, c = np.unique(s, return_inverse=True, return_counts=True); o = np.argsort(i, kind="stable"); st = np.concatenate([[0], np.cumsum(c)[:-1]])[c == 2]; p, q = o[st], o[st + 1]
    return c[i], (p // 3, p % 3, q // 3, q % 3, a.reshape(-1)[p] == a.reshape(-1)[q])


def stitch(m, tol=1.5e-4, end=.002):
    """Where a corner of one face lies inside the open edge of another, that edge gets a vertex too: otherwise single pixels flash through the joint. Returns the number of added triangles."""
    added = 0
    for _ in range(3):          # a face may be cut along several edges
        T = np.concatenate([g[0][g[2]] for g in m.g]); part = np.concatenate([np.full(len(g[2]), g[5]) for g in m.g]); own = np.concatenate([np.stack([np.full(len(g[2]), i), np.arange(len(g[2]))], 1) for i, g in enumerate(m.g)])
        cnt = pairs(weld(T, part))[0].reshape(-1, 3); t, k = np.nonzero(cnt == 1); X = T[t, k]; D = T[t, (k + 1) % 3] - X; L = np.linalg.norm(D, axis=1); w = L > 2 * end; t, k, X, D, L = t[w], k[w], X[w], D[w], L[w]; q = np.concatenate([X, X + D]); pq = np.concatenate([part[t]] * 2); done = set(); new = {}
        _, i = np.unique(np.concatenate([np.round(q * 5000), pq[:, None]], 1), axis=0, return_index=True); q, pq = q[i], pq[i]
        for i in range(len(t)):
            if t[i] in done: continue
            e = q - X[i]; s = e @ D[i] / L[i]; z = np.nonzero((np.linalg.norm(e - s[:, None] * D[i] / L[i], axis=1) < tol) & (s > end) & (s < L[i] - end) & (pq == part[t[i]]))[0]
            if len(z): done.add(t[i]); new.setdefault(own[t[i], 0], []).append((own[t[i], 1], k[i], np.sort(s[z]) / L[i]))
        if not new: break
        for i, c in new.items():
            g = m.g[i]; P, S, F, N, kill = [g[0]], [g[1]], [], [] if g[7] is None else [np.asarray(g[7], float)], []; n = len(g[0])
            for f, a, s in c:
                a, b, o = (g[2][f][(a + j) % 3] for j in range(3)); mix = lambda q: q[a] + s[:, None] * (q[b] - q[a]); P.append(mix(g[0])); S.append(mix(g[1])); N += [mix(np.asarray(g[7], float))] if N else []; r = [a, *range(n, n + len(s)), b]; n += len(s); F += [[x, y, o] for x, y in zip(r, r[1:])]; kill.append(f)
            added += len(F) - len(kill); g[0], g[1], g[2] = np.concatenate(P), np.concatenate(S), np.concatenate([np.delete(g[2], kill, 0), np.array(F, int)]); g[7] = np.concatenate(N) if N else None
    return added


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def thin(m, target, keep=()):
    """Last LOD: corners are pulled into a neighbour, always where the shape changes least (quadric error), until target triangles are left. The mesh may be coarser than the UV pieces: a corner that
    leaves its piece keeps its old place on the texture. From where this LOD is seen a pixel of the screen covers dozens of texels, so the shift does not show. keep - charts of parts that only lose what costs nothing."""
    X = np.concatenate([g[0][g[2]] for g in m.g]); G = np.concatenate([np.full(len(g[2]), i) for i, g in enumerate(m.g)]); ST = np.concatenate([np.asarray(g[1], float)[g[2]] for g in m.g]); N = np.concatenate([(np.full((len(g[2]), 3, 3), np.nan) if g[7] is None else np.asarray(g[7], float)[g[2]]) for g in m.g])
    v = weld(X); V = np.zeros((v.max() + 1, 3)); V[v.reshape(-1)] = X.reshape(-1, 3); live = (v[:, 0] != v[:, 1]) & (v[:, 1] != v[:, 2]) & (v[:, 0] != v[:, 2]); at = [set() for _ in V]; [at[a].add(t) for t in np.nonzero(live)[0] for a in v[t]]; own = np.array([g[3] in keep for g in m.g]); fast = {int(a) for t in np.nonzero(live & own[G])[0] for a in v[t]}; H = np.concatenate([V, np.ones((len(V), 1))], 1); Q = np.zeros((len(V), 4, 4)); mat = [(m.c.d.get(g[3]) or m.c.d[g[3].split("@")[0]])["mat"] for g in m.g]
    def plane(p, n, w, on): q = np.append(n, -n @ p); q = np.outer(q, q) * w; [Q.__setitem__(a, Q[a] + q) for a in on]
    for t in np.nonzero(live)[0]:
        a, b, c = V[v[t]]; n = np.cross(b - a, c - a); s = np.linalg.norm(n); plane(a, n / max(s, 1e-12), s / 2, v[t])
        for k in range(3):          # open edges and edges of the glass hold their line
            i, j = v[t][k], v[t][(k + 1) % 3]; o = [x for x in at[i] & at[j] if x != t]
            if not o or any(mat[G[x]] != mat[G[t]] for x in o): e = V[j] - V[i]; plane(V[i], norm(np.cross(e, n)), e @ e * .5, (i, j))
    def cost(a, b): return float(H[b] @ (Q[a] + Q[b]) @ H[b])
    def allowed(a, b):
        both = at[a] & at[b]; ring = lambda x: {int(y) for t in at[x] for y in v[t]} - {x}
        if len(ring(a) & ring(b)) > len(both): return False
        for t in at[a] - both:
            p = V[v[t]]; q = V[[b if x == a else x for x in v[t]]]; n, k = np.cross(p[1] - p[0], p[2] - p[0]), np.cross(q[1] - q[0], q[2] - q[0])
            if n @ k < .35 * np.linalg.norm(n) * np.linalg.norm(k) or np.linalg.norm(k) < 1e-3: return False
        return True
    heap = [(cost(a, b), int(a), int(b)) for t in np.nonzero(live)[0] for k in range(3) for a, b in ((v[t][k], v[t][(k + 1) % 3]), (v[t][(k + 1) % 3], v[t][k]))]; heapq.heapify(heap); n = int(live.sum())
    while n > target and heap:
        c, a, b = heapq.heappop(heap)
        if not at[a] or not at[a] & at[b]: continue
        now = cost(a, b)
        if now > c + 1e-12: heapq.heappush(heap, (now, a, b)); continue
        if a in fast and now > 1e-9 or not allowed(a, b): continue
        own = {}          # places of the target corner on the texture, by piece and petal
        for t in at[b]: j = list(v[t]).index(b); own.setdefault((G[t], int(ST[t, j, 1] // 2)), (ST[t, j].copy(), N[t, j].copy()))
        for t in list(at[a]):
            if t in at[b]: live[t] = False; n -= 1; [at[x].discard(t) for x in v[t]]; continue
            j = list(v[t]).index(a); v[t, j] = b; at[b].add(t); s = own.get((G[t], int(ST[t, j, 1] // 2)))
            if s: ST[t, j], N[t, j] = s
        at[a] = set(); Q[b] = Q[b] + Q[a]
        for x in {int(y) for t in at[b] for y in v[t]} - {b}: heapq.heappush(heap, (cost(x, b), x, b)); heapq.heappush(heap, (cost(b, x), b, x))
    p = V[v]; N[np.einsum("tk,tjk->tj", np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), np.nan_to_num(N)) <= 0] = np.nan          # a corner that took over a normal pointing away from its own face gets the normal of the face instead
    for i, g in enumerate(m.g):
        k = live & (G == i); z = np.concatenate([V[v[k]], ST[k], N[k]], 2).reshape(-1, 8); _, u, j = np.unique(np.nan_to_num(z.round(6), nan=9.), axis=0, return_index=True, return_inverse=True); z = z[u]; g[0], g[1], g[2] = z[:, :3], z[:, 3:5], j.reshape(-1, 3).astype(int); g[7] = None if g[7] is None else z[:, 5:]
    m.g = [g for g in m.g if len(g[2])]; return m


class Charts:
    """Registry of UV charts: name -> size in metres. The same name on different LODs means the same pixels."""
    def __init__(self):
        self.d = {}

    def add(self, name, w, h, sheet, mat, dens=1.0):
        self.d.setdefault(name, dict(w=max(w, .02), h=max(h, .02), sheet=sheet, mat=mat, dens=dens))

    def pack(self, sheet, W, H, levels, cache=None):
        """Packs charts by their real outline (small ones go into windows and cut-outs of large ones). levels: [(Mesh, LOD)]. Returns pixels per metre."""
        self.shape(levels); it = [n for n, c in self.d.items() if c["sheet"] == sheet]; T, L = {n: [] for n in it}, {n: 9 for n in it}
        for m, l in levels:
            for g in m.g:
                if g[3] in T: q = np.asarray(g[1], float)[g[2]]; q = self.bend(g[3], q); T[g[3]].append(q); L[g[3]] = min(L[g[3]], l)
        it = [n for n in it if T[n]]; T = {n: np.unique(np.concatenate(T[n]).round(4), axis=0) for n in it}
        for n in it: assert T[n].min() > -.02 and T[n].max() < 1.02, ("chart sticks out of its frame", n, T[n].min(), T[n].max())
        far = {0: 1, 1: .9, 2: .8, 3: .45, 4: .3}       # charts that exist only on distant LODs are never seen up close
        job = [(n, self.d[n]["w"] * self.d[n]["dens"] * far.get(L[n], .3), self.d[n]["h"] * self.d[n]["dens"] * far.get(L[n], .3), T[n]) for n in it]
        key = hashlib.sha1(repr((W, H, PACKV, [(n, round(w, 4), round(h, 4), t.tobytes()) for n, w, h, t in job])).encode()).hexdigest(); f = Path(cache) / (sheet + "_uv.json") if cache else None
        best = json.loads(f.read_text()) if f and f.exists() else None
        if not best or best["key"] != key:
            lo = .60 * math.sqrt(W * H / sum(w * h for _, w, h, _ in job)); hi = 2. * lo; best = None
            with ProcessPoolExecutor(6) as ex:
                for _ in range(5):       # three scales, several packing orders
                    S = [lo + (hi - lo) * (k + 1) / 4 for k in range(3)]; ok = list(ex.map(place, [(q, W, H, job, o) for q in S for o in range(ORD)])); good = [k for k in range(3) if any(ok[ORD * k:ORD * k + ORD])]
                    if good: k = good[-1]; b = next(b for b in ok[ORD * k:ORD * k + ORD] if b); best = dict(key=key, s=S[k], r=b[0], used=b[1]); lo, hi = S[k], S[k + 1] if k < 2 else hi
                    else: hi = S[0]
            assert best, "charts do not fit: " + sheet
            if f: f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(best))
        old = [n for n in it if "rect" in self.d[n] and list(self.d[n]["rect"]) != list(best["r"][n])]; assert not old, ("the layout changed after painting: pack a sheet once, or with the same meshes", sheet, old[:5])
        for n in it: self.d[n]["rect"] = best["r"][n]; self.d[n]["size"] = (W, H)
        self.used = getattr(self, "used", {}); self.used[sheet] = best["used"]; return best["s"]

    def shape(self, levels):
        """Real shape instead of a rectangle: the UV row width equals the row length on the machine (nose and tail taper, as on ch_the_z9b)."""
        for n in REAL:
            if n not in self.d or "bend" in self.d[n] or "warp" in self.d[n]: continue
            g = max((g for m, l in levels for g in m.g if g[3] == n and l == 0), key=lambda g: len(g[0]), default=None)
            if g is None: continue
            P, S, k = g[0], np.round(np.asarray(g[1], float), 5), []
            U, C = np.unique(S[:, 0], return_counts=True)
            for v in U[C >= .5 * C.max()]:      # grid rows only, without vertices around holes
                i = np.where(S[:, 0] == v)[0]; i = i[np.argsort(S[i, 1])]; w = np.ptp(S[i, 1])
                if len(i) >= 2 and w > .6: _, u = np.unique(S[i, 1], return_index=True); k.append((v, np.linalg.norm(np.diff(P[i[u]], axis=0), axis=1).sum() / w))
            if len(k) < 2: continue
            k = np.array(k); self.d[n]["bend"] = (k[:, 0], np.maximum(k[:, 1] / k[:, 1].max(), .02))

    def bend(self, name, st):
        b = self.d[name].get("bend"); w = self.d[name].get("warp"); st = np.asarray(st, float)
        if w is not None: return w(st)          # flattened chart, see unwrap.py
        return st if b is None else np.stack([st[..., 0], .5 + (st[..., 1] - .5) * np.interp(st[..., 0], *b)], -1)

    def uv(self, name, st):
        c = self.d[name]; x, y, w, h, rot = c["rect"]; W, H = c["size"]; s, t = turned_st(self.bend(name, st), rot)
        return np.stack([(x + .5 + s * (w - 1)) / W, (y + .5 + t * (h - 1)) / H], 1)


REAL = ( "boom", "fin", "gond", "roofL", "roofR", "cabin", "cfloor", "earL")
PACKV, CELL, ORD = 8, 2, 4                     # version of the packing rules; occupancy grid cell in pixels
GAP = 3                                    # margin around a chart: 6 px between charts, so 3 px are left when the game halves the texture (RealityDocs, Texture Bleeding)


def turned_st(st, r):
    s, t = st[..., 0], st[..., 1]; return [(s, t), (t, 1 - s), (1 - s, 1 - t), (1 - t, s)][r]


def place(a):
    """Place all charts at scale s. -> ({name: (x, y, w, h, rotation)}, share of filled pixels) or None."""
    s, W, H, job, order = a; Wc, Hc = W // CELL, H // CELL; occ = np.zeros((Hc, Wc), np.uint8); out, used = {}, 0; J = []
    for n, w, h, T in job: J.append((max(4, math.ceil(w * s)), max(4, math.ceil(h * s)), n, T))
    rnd = np.random.default_rng(order); key = lambda q: (max(q[0], q[1]) ** 2 + .02 * q[0] * q[1] if order % 2 else q[0] * q[1]) * (rnd.uniform(.6, 1.6) if order > 1 else 1); J.sort(key=key, reverse=True)
    if sum(q[0] * q[1] for q in J) > 1.9 * W * H: return None
    def mask(T, w, h, r):
        u, v = turned_st(T, r); w, h = (h, w) if r % 2 else (w, h); p = np.stack([.5 + u * (w - 1), .5 + v * (h - 1), 0 * u], -1); z, hh, ww = GAP, h + 2 * GAP, w + 2 * GAP; hh += -hh % CELL; ww += -ww % CELL; m = np.zeros((hh, ww), bool)
        i, *_ = raster(p + [z, z, 0], ww, hh); m |= i >= 0; e = np.concatenate([p[:, [0, 1]], p[:, [1, 2]], p[:, [2, 0]]])
        e = np.ascontiguousarray(e[..., :2], np.float64); _lib.edges(len(e), ptr(e), max(2, int(max(w, h) * 1.2)), float(z), ww, hh, ptr(m))
        px = m.sum(); d = m.copy()
        for k in range(1, GAP + 1):
            d[k:] |= m[:-k]; d[:-k] |= m[k:]
        m = d.copy()
        for k in range(1, GAP + 1): d[:, k:] |= m[:, :-k]; d[:, :-k] |= m[:, k:]
        return d.reshape(hh // CELL, CELL, ww // CELL, CELL).any((1, 3)), w, h, px
    for w, h, n, T in J:
        big = w * h > 1500; R = [mask(T, w, h, r) for r in ((0, 1, 2, 3) if big else (0, 1))]; full = R[0][0].mean() > .93 or not big; best = None
        if full: R = R[:2]
        for r, (m, a_, b_, px) in enumerate(R):
            hh, ww = m.shape; f = fit(occ, m | full)
            if f is None: continue
            y, x = f; q = (y + hh, x + ww) if W < 2 * H else (y + hh, x)
            if best is None or q < best[0]: best = (q, x, y, r, m, a_, b_, px)
        if best is None: return None
        _, x, y, r, m, a_, b_, px = best; occ[y:y + m.shape[0], x:x + m.shape[1]] = np.maximum(occ[y:y + m.shape[0], x:x + m.shape[1]], m); out[n] = (x * CELL + GAP, y * CELL + GAP, a_, b_, r); used += int(px)
    return out, used / W / H


SKIN = {}          # marker of a group (100 and up) -> (part, its origin, function of the vertices: which of them belong to the part). The rest stay on the hull, so triangles between them stretch, as on the legs of the stock Lynx


def skin(V, marker):
    """Gives vertices written in vehicle coordinates to a moving part."""
    part, at, own = SKIN[marker]; k = own(V[:, :3].astype(float)); u = V[:, 6].copy().view("<u4"); u[k] += np.uint32(part); V[:, 6] = u.view("<f4"); V[k, :3] -= np.asarray(at, np.float32)


class Mesh:
    def __init__(self, charts):
        self.c, self.g = charts, []           # groups: P, ST, F, chart, draw, part, crease
        self.hi = []                          # detail that is only baked into the textures, see hipoly.py: (triangles n*3*(point, normal), host charts, material)

    def add(self, P, ST, F, chart, draw="ext", part=0, crease=45, flip=False, smooth=None):
        P, F = np.asarray(P, float), np.asarray(F, int).reshape(-1, 3)
        if not len(F): return self
        a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
        F = F[a > 1e-8]
        if flip: F = F[:, ::-1]
        self.g.append([P, np.asarray(ST, float), F, chart, draw, part, crease, smooth])
        return self

    def bake(self, host, mat, fn):
        """fn(mesh) draws raised detail. It does not go into the game: its height, normal and material are baked into the host charts."""
        t = Mesh(Charts()); fn(t)
        for g in t.g: V, I = corner(g[0], g[1], g[2], 0, g[6]); self.hi.append((V[:, :6][I].astype(float), host, mat))

    def tris(self):
        return sum(len(g[2]) for g in self.g)

    def moved(self, fn, parts=None):
        m = Mesh(self.c)
        for g in self.g:
            m.g.append([fn(g[0]) if parts is None or g[5] in parts else g[0]] + g[1:])
        return m

    # --- assembly -----------------------------------------------------
    def build(self, draws=("ext", "int", "pit", "glass")):
        """-> {draw: (V(n,12 float32 view), I)}"""
        out, self.who = {}, {}          # who: the chart of every vertex, for uvmatch.py
        for d in draws:
            Vs, Is, W, n0 = [], [], [], 0
            for P, ST, F, chart, draw, part, crease, sm in self.g:
                if draw != d: continue
                uv = self.c.uv(chart, ST) if chart in self.c.d and "rect" in self.c.d[chart] else ST
                V, I = corner(P, uv, F, 0 if part in SKIN else part, crease); impose(V, P, sm)
                if part in SKIN: skin(V, part)
                Vs.append(V); Is.append(I + n0); n0 += len(V); W += [chart] * len(V)
            if Vs: out[d] = (np.concatenate(Vs), np.concatenate(Is)); self.who[d] = np.array(W)
        return out

    def soup(self, offs=None, draws=("ext", "int", "pit", "glass")):
        """All triangles in vehicle coordinates: positions, normals, uv, material."""
        b = self.build(draws); R = []
        for k, (V, I) in b.items():
            pos = V[:, :3].copy(); part = V[:, 6].view("<u4") & 255
            if offs is not None: pos += np.array([offs.get(int(q), (0, 0, 0)) for q in range(256)], np.float32)[part]
            R.append((k, pos[I], V[:, 3:6][I], V[:, 7:9][I]))
        return R


def impose(V, P, sm):
    """Given normals (one row per vertex, nan = compute): joins two pieces without a break in the shading."""
    if sm is None: return
    d = {tuple(k): n for k, n in zip(np.round(P * 2000).astype(int), sm) if n[0] == n[0]}
    for v, k in zip(V, np.round(V[:, :3].astype(float) * 2000).astype(int)):
        if tuple(k) in d: v[3:6] = d[tuple(k)]


def mates(F, uv):
    """For every triangle the other half of its quad, or itself. Two triangles are a quad of a grid when together they fill an upright rectangle of the texture sheet."""
    n = len(F)
    if not n: return np.arange(0)
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1); o = np.concatenate([F[:, 2], F[:, 0], F[:, 1]]); t = np.tile(np.arange(n), 3)
    _, inv, c = np.unique(e[:, 0].astype(np.int64) * (int(F.max()) + 1) + e[:, 1], return_inverse=True, return_counts=True); inv = inv.reshape(-1); i = np.argsort(inv, kind="stable"); i = i[c[inv[i]] == 2].reshape(-1, 2); m = np.arange(n)
    a, b = i.T; p, q, r, s = uv[e[a, 0]], uv[e[a, 1]], uv[o[a]], uv[o[b]]; d = np.abs(p - q); size = (d ** 2).sum(1)
    k = (d.min(1) > .02 * d.max(1)) & (((r + s - p - q) ** 2).sum(1) < 1e-6 * size) & (np.abs(((r - p) * (r - q)).sum(1)) < 1e-3 * size); m[t[a[k]]] = t[b[k]]; m[t[b[k]]] = t[a[k]]; return m


def corner(P, uv, F, part, crease):
    key = np.round(P * 5000).astype(int)
    _, w = np.unique(key, axis=0, return_inverse=True); w = w.reshape(-1)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); un = norm(fn); un = norm(fn + fn[mates(F, uv)]); fn = un * np.linalg.norm(fn, axis=1, keepdims=True)          # both halves of a quad count as one face: where it is a little twisted, its diagonal must not turn into a hard edge
    at = {}
    for fi, f in enumerate(w[F]):
        for v in f: at.setdefault(int(v), []).append(fi)
    cc = math.cos(math.radians(crease)); N = np.zeros((len(F), 3, 3))
    WF = w[F]
    for v, nb in at.items():          # faces around a point that bend less than the crease from one to the next share one normal, as with "auto smooth" in modelling programs. Judged from every face alone, a rounded corner of three small bends got three normals and the light broke on it
        near = un[nb] @ un[nb].T > cc; g = np.arange(len(nb))
        while True:
            h = np.where(near, g, len(nb)).min(1)
            if (h == g).all(): break
            g = h
        s = np.zeros((len(nb), 3)); np.add.at(s, g, fn[nb]); q, k = np.nonzero(WF[nb] == v); N[np.asarray(nb)[q], k] = s[g[q]]
    N = norm(N)
    p, u = P[F], uv[F]
    d1, d2, a, c = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0], u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]
    det = a[:, 0] * c[:, 1] - a[:, 1] * c[:, 0]; sg = np.where(det < 0, -1., 1.)
    T = norm((d1 * c[:, 1:2] - d2 * a[:, 1:2]) * sg[:, None]); B = norm((d2 * a[:, 0:1] - d1 * c[:, 0:1]) * sg[:, None])
    hand = np.sign(np.einsum("ij,ij->i", np.cross(un, T), B)); hand[hand == 0] = 1
    raw = np.zeros((len(F) * 3, 12), np.float32)
    raw[:, :3] = p.reshape(-1, 3); raw[:, 3:6] = N.reshape(-1, 3); raw[:, 7:9] = u.reshape(-1, 2)
    h3 = np.repeat(hand, 3)
    raw[:, 6] = (np.uint32(part) + np.where(h3 < 0, 0x10000, 0).astype("<u4")).astype("<u4").view("<f4")
    T3 = np.repeat(T, 3, 0)
    k = np.concatenate([np.round(raw[:, :3] * 5000), np.round(raw[:, 3:6] * 200), np.round(raw[:, 7:9] * 16384), h3[:, None]], 1).astype(int)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1)
    TT = np.zeros((len(first), 3)); np.add.at(TT, inv, T3)
    V = raw[first]; n = V[:, 3:6]
    TT = TT - n * np.einsum("ij,ij->i", TT, n)[:, None]
    bad = np.linalg.norm(TT, axis=1) < 1e-6
    TT[bad] = np.cross(n[bad], [0.31, .9, .2])
    V[:, 9:12] = norm(TT)
    return V, inv.reshape(-1, 3)


# --- .bundledmesh -----------------------------------------------------
HEAD = bytes.fromhex("000000000a00000000000000000000000000000000")
ATTR = [(0, 0, 2, 0), (0, 12, 2, 3), (0, 24, 4, 2), (0, 28, 1, 5), (0, 36, 2, 6), (255, 0, 17, 0)]
LUT = b"Common\\Textures\\SpecularLUT_pow36.dds"


def eight(v, i):
    """Transparent materials store 8 index copies: draw order from far to near for 8 view azimuths."""
    c = v[:, :3][i].mean(1)
    a = np.radians(22.5 + 45 * np.arange(8))
    return np.concatenate([i[np.argsort(c[:, 0] * math.sin(q) + c[:, 2] * math.cos(q), kind="stable")] for q in a])


def write_bundled(path, geoms, mats):
    """geoms: [[Mesh or {draw:(V,I)}, ...LODs], ...]; mats: draw -> (alpha, technique, [maps])"""
    V, I, meta, who = [], [], [], []; nv = ni = 0
    for g in geoms:
        lods = []
        for m in g:
            b = m.build(tuple(mats)) if isinstance(m, Mesh) else m
            allv = np.ascontiguousarray(np.concatenate([v for v, _ in b.values()]).astype('<f4')); ms = []
            for d, (v, i) in b.items():
                assert len(v) < 65536; who.append(m.who[d] if isinstance(m, Mesh) else np.full(len(v), ""))
                i = np.asarray(i).reshape(-1, 3); q = v[i][..., :3].astype(float); i = i[np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1) > 1e-8]          # stock parts bring triangles without area
                ms.append((mats[d], nv, ni, i.size, len(v))); V.append(v); nv += len(v)
                al = eight(v, i) if mats[d][0] == 1 else i
                I.append(al.reshape(-1)); ni += al.size
            lods.append((allv[:, :3].min(0), allv[:, :3].max(0), ms, int((allv[:, 6].copy().view("<u4") & 255).max()) + 1 if len(allv) else 1))
        meta.append(lods)
    u = lambda *a: struct.pack("<%dI" % len(a), *a); s = lambda b: u(len(b)) + b; f = lambda a: np.asarray(a, "<f4").tobytes()
    o = [HEAD, u(len(meta)), u(*[len(g) for g in meta]), u(len(ATTR))] + [struct.pack("<4H", *a) for a in ATTR]
    o += [u(4, 48, nv), np.concatenate(V).astype("<f4").tobytes(), u(ni), np.concatenate(I).astype("<u2").tobytes(), u(8)]
    o += [f(l[0]) + f(l[1]) + u(l[3]) for g in meta for l in g]
    for g in meta:
        for l in g:
            o.append(u(len(l[2])))
            for (alpha, tech, maps), vs, is_, inum, vn in l[2]:
                o += [u(alpha), s(b"BundledMesh.fx"), s(tech), u(len(maps))] + [s(x) for x in maps] + [u(vs, is_, inum, vn), b"\0" * 8]
    Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_bytes(b"".join(o)); f = Path(__file__).resolve().parents[2] / f"work/mi4uv/who/{Path(path).stem}.npz"; f.parent.mkdir(parents=True, exist_ok=True); n, ix = np.unique(np.concatenate(who), return_inverse=True); np.savez_compressed(f, names=n, ix=ix.astype(np.uint16))


# --- .collisionmesh ---------------------------------------------------
def bsp(verts, faces):
    """Tree as in PR files: 16-byte nodes, low 2 bits - axis, 4/8 - left/right leaf, up to 255 faces per leaf."""
    t = verts[faces[:, :3]].astype(float); lo, hi = t.min(1), t.max(1); nodes, order = [], []

    def split(ix, depth):
        if len(ix) <= 12 or depth > 16: return None
        best = None
        for ax in range(3):
            c = np.sort((lo[ix, ax] + hi[ix, ax]) / 2)
            e = np.sort(hi[ix, ax])
            for q in (.3, .4, .5, .6, .7):
                v = e[int(q * (len(c) - 1))]; l = ix[(lo[ix, ax] < v - 1e-5) | (hi[ix, ax] <= v + 1e-5)]; r = ix[hi[ix, ax] > v + 1e-5]
                k = len(l) + len(r) + .35 * abs(len(l) - len(r))
                if best is None or k < best[0]: best = (k, ax, v, l, r)
        return best if best and max(len(best[3]), len(best[4])) < .9 * len(ix) else None

    def rec(ix, sp, depth):
        me = len(nodes); nodes.append(None); _, ax, v, l, r = sp; fl, cn, ref = ax, [0, 0], [0, 0]
        for s, part in enumerate((l, r)):
            q = split(part, depth + 1)
            if q is None:
                assert len(part) < 256
                fl |= 4 << s; cn[s] = len(part); ref[s] = len(order); order.extend(part.tolist())
            else: ref[s] = rec(part, q, depth + 1)
        nodes[me] = struct.pack("<fBBBBII", v, fl, 0, cn[0], cn[1], *ref); return me
    ix = np.arange(len(faces)); sp = split(ix, 0)
    if sp is None:
        ax = int((hi.max(0) - lo.min(0)).argmax()); v = float(hi[:, ax].max()) + .01
        nodes.append(struct.pack("<fBBBBII", v, ax | 12, 0, len(ix), 0, 0, len(ix))); order = ix.tolist()
    else: rec(ix, sp, 0)
    return np.stack([lo.min(0), hi.max(0)]).astype("<f4"), np.frombuffer(b"".join(nodes), C.NODE).copy(), np.array(order, "<u2")


def make_col(kind, P, F, M):
    """P vertices, F faces, M material of each face."""
    P = np.asarray(P, float); F = np.asarray(F, int); M = np.asarray(M, int)
    k = np.concatenate([np.round(P[F].reshape(-1, 3) * 2000), np.repeat(M, 3)[:, None]], 1).astype(int)
    _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1, 3)
    v = P[F].reshape(-1, 3)[first].astype("<f4"); ids = np.repeat(M, 3)[first].astype("<u2")
    ok = (inv[:, 0] != inv[:, 1]) & (inv[:, 1] != inv[:, 2]) & (inv[:, 0] != inv[:, 2]); inv, M = inv[ok], M[ok]
    faces = np.concatenate([inv, M[:, None]], 1).astype("<u2")
    pk = np.round(v * 2000).astype(int); _, w = np.unique(pk, axis=0, return_inverse=True); w = w.reshape(-1)
    ed = {}
    for i, f in enumerate(w[inv]):
        for e in range(3): ed.setdefault(tuple(sorted((int(f[e]), int(f[(e + 1) % 3])))), []).append(i)
    adj = np.array([next((q for q in ed[tuple(sorted((int(f[e]), int(f[(e + 1) % 3]))))] if q != i), -1)
                    for i, f in enumerate(w[inv]) for e in range(3)], "<i4")
    return C.Col(kind, faces, v, ids, np.stack([v.min(0), v.max(0)]), bsp(v, faces), adj)


def wtex(p, a, five):
    """Writes a texture with all its smaller copies: DXT5 when five is on, otherwise DXT1. a: height x width x 4, 0..255."""
    p.parent.mkdir(parents=True, exist_ok=True); h, w = a.shape[:2]; lv = int(np.log2(max(h, w))) + 1; mips = dds.halves(a)[:lv]
    p.write_bytes(dds.head(w, h, b"DXT5" if five else b"DXT1", lv, w * h if five else w * h // 2) + b"".join(dxt(m, five) for m in mips))


def tris(m, mat=lambda chart: 0, only=None):
    """Points, faces and materials of a mesh, for make_col."""
    P, F, Q, n = [], [], [], 0
    for g in m.g:
        if only and not only(g[3]): continue
        P.append(g[0]); F.append(g[2] + n); Q += [mat(g[3])] * len(g[2]); n += len(g[0])
    return np.concatenate(P), np.concatenate(F)[:, ::-1], np.array(Q)       # PR collision meshes use reversed winding
