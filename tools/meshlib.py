"""Сетки, развёртка и запись файлов Refractor 2 (.bundledmesh / .collisionmesh) для своей техники."""
import ctypes, math, os, struct, subprocess, tempfile
from pathlib import Path
import hashlib, json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from bf2map import staticmesh as S, colmesh as C

HERE = Path(__file__).parent
_so = Path(tempfile.gettempdir()) / f"mi4_raster_{os.getuid()}_{int((HERE/'raster.c').stat().st_mtime)}.so"
if not _so.exists():
    subprocess.run(["gcc", "-O3", "-march=native", "-shared", "-fPIC", "-o", str(_so), str(HERE / "raster.c"), "-lm"], check=True)
_lib = ctypes.CDLL(str(_so))
A = lambda *a: np.array(a, float)


def raster(tri, W, H):
    """tri (n,3,3) в точках экрана + глубина -> id (-1 = пусто), веса, глубина."""
    v = np.ascontiguousarray(tri, np.float32)
    z = np.full(W * H, 1e30, np.float32); i = np.full(W * H, -1, np.int32); b0 = np.zeros(W * H, np.float32); b1 = b0.copy()
    p = lambda a: a.ctypes.data_as(ctypes.c_void_p)
    _lib.raster(len(v), p(v), W, H, p(z), p(i), p(b0), p(b1))
    b = np.stack([b0, b1, 1 - b0 - b1], 1).reshape(H, W, 3)
    return i.reshape(H, W), b, z.reshape(H, W)


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Charts:
    """Реестр кусков развёртки: имя -> размер в метрах. Одинаковое имя у разных LOD = те же пиксели."""
    def __init__(self):
        self.d = {}

    def add(self, name, w, h, sheet, mat, dens=1.0):
        self.d.setdefault(name, dict(w=max(w, .02), h=max(h, .02), sheet=sheet, mat=mat, dens=dens))

    def pack(self, sheet, W, H, levels, cache=None):
        """Упаковка по настоящему контуру кусков (мелочь ложится в окна и вырезы крупных). levels: [(Mesh, LOD)]. Возвращает пикселей на метр."""
        self.shape(levels); it = [n for n, c in self.d.items() if c["sheet"] == sheet]; T, L = {n: [] for n in it}, {n: 9 for n in it}
        for m, l in levels:
            for g in m.g:
                if g[3] in T: q = np.asarray(g[1], float)[g[2]]; q = self.bend(g[3], q); T[g[3]].append(q if g[3] != "body" or l < 2 else q[~hidden(g[0][g[2]])]); L[g[3]] = min(L[g[3]], l)
        it = [n for n in it if T[n]]; T = {n: np.unique(np.concatenate(T[n]).round(4), axis=0) for n in it}
        far = {0: 1, 1: .8, 2: .45, 3: .3, 4: .3}       # куски, которые есть только на дальних LOD, вблизи никто не видит
        job = [(n, self.d[n]["w"] * self.d[n]["dens"] * far.get(L[n], .3), self.d[n]["h"] * self.d[n]["dens"] * far.get(L[n], .3), T[n]) for n in it]
        key = hashlib.sha1(repr((W, H, PACKV, [(n, round(w, 4), round(h, 4), t.tobytes()) for n, w, h, t in job])).encode()).hexdigest(); f = Path(cache) / (sheet + "_uv.json") if cache else None
        best = json.loads(f.read_text()) if f and f.exists() else None
        if not best or best["key"] != key:
            lo = .60 * math.sqrt(W * H / sum(w * h for _, w, h, _ in job)); hi = 2.2 * lo; best = None
            with ProcessPoolExecutor(6) as ex:
                for _ in range(4):       # три масштаба, два порядка укладки
                    S = [lo + (hi - lo) * (k + 1) / 4 for k in range(3)]; ok = list(ex.map(place, [(q, W, H, job, o) for q in S for o in (0, 1)])); good = [k for k in range(3) if ok[2 * k] or ok[2 * k + 1]]
                    if good: k = good[-1]; b = ok[2 * k] or ok[2 * k + 1]; best = dict(key=key, s=S[k], r=b[0], used=b[1]); lo, hi = S[k], S[k + 1] if k < 2 else hi
                    else: hi = S[0]
            assert best, "куски не помещаются: " + sheet
            if f: f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(best))
        for n in it: self.d[n]["rect"] = best["r"][n]; self.d[n]["size"] = (W, H)
        self.used = getattr(self, "used", {}); self.used[sheet] = best["used"]; return best["s"]

    def shape(self, levels):
        """Настоящая форма вместо прямоугольника: ширина ряда по развёртке равна длине ряда на машине (нос и хвост сужаются, как у ch_the_z9b)."""
        for n in REAL:
            if n not in self.d or "bend" in self.d[n]: continue
            g = max((g for m, l in levels for g in m.g if g[3] == n and l == 0), key=lambda g: len(g[0]), default=None)
            if g is None: continue
            P, S, k = g[0], np.round(np.asarray(g[1], float), 5), []
            U, C = np.unique(S[:, 0], return_counts=True)
            for v in U[C >= .5 * C.max()]:      # только ряды сетки, без вершин вокруг отверстий
                i = np.where(S[:, 0] == v)[0]; i = i[np.argsort(S[i, 1])]; w = np.ptp(S[i, 1])
                if len(i) >= 2 and w > .6: _, u = np.unique(S[i, 1], return_index=True); k.append((v, np.linalg.norm(np.diff(P[i[u]], axis=0), axis=1).sum() / w))
            if len(k) < 2: continue
            k = np.array(k); self.d[n]["bend"] = (k[:, 0], np.maximum(k[:, 1] / k[:, 1].max(), .02))

    def bend(self, name, st):
        b = self.d[name].get("bend"); st = np.asarray(st, float)
        return st if b is None else np.stack([st[..., 0], .5 + (st[..., 1] - .5) * np.interp(st[..., 0], *b)], -1)

    def uv(self, name, st):
        c = self.d[name]; x, y, w, h, rot = c["rect"]; W, H = c["size"]; s, t = turned_st(self.bend(name, st), rot)
        return np.stack([(x + .5 + s * (w - 1)) / W, (y + .5 + t * (h - 1)) / H], 1)


REAL = ("body", "boom", "fin", "gond", "roofL", "roofR", "cabin", "cfloor", "earL")
PACKV, CELL = 5, 2                             # версия правил упаковки; клетка сетки занятости в пикселях


def turned_st(st, r):
    s, t = st[..., 0], st[..., 1]; return [(s, t), (t, 1 - s), (1 - s, 1 - t), (1 - t, s)][r]


def hidden(P):
    """Обшивка дальних LOD под фонарём кабины: её не видно, места в текстуре не занимает."""
    return ((P[..., 2] > .62) & (P[..., 2] < 1.95) & (abs(P[..., 0]) < .60) & (P[..., 1] > .7)).all(1)


def place(a):
    """Разложить все куски при масштабе s. -> ({имя: (x, y, w, h, поворот)}, доля занятых пикселей) или None."""
    s, W, H, job, order = a; Wc, Hc = W // CELL, H // CELL; occ = np.zeros((Hc, Wc), np.float32); out, used = {}, 0; J = []
    for n, w, h, T in job: J.append((max(4, math.ceil(w * s)), max(4, math.ceil(h * s)), n, T))
    J.sort(key=lambda q: -max(q[0], q[1]) ** 2 - .02 * q[0] * q[1] if order else -q[0] * q[1])
    if sum(q[0] * q[1] for q in J) > 1.9 * W * H: return None
    def mask(T, w, h, r):
        u, v = turned_st(T, r); w, h = (h, w) if r % 2 else (w, h); p = np.stack([.5 + u * (w - 1), .5 + v * (h - 1), 0 * u], -1); z, hh, ww = 2, h + 4, w + 4; hh += -hh % CELL; ww += -ww % CELL; m = np.zeros((hh, ww), bool)
        i, *_ = raster(p + [z, z, 0], ww, hh); m |= i >= 0; e = np.concatenate([p[:, [0, 1]], p[:, [1, 2]], p[:, [2, 0]]])
        for f in np.linspace(0, 1, max(2, int(max(w, h) * 1.2))): q = (e[:, 0] * (1 - f) + e[:, 1] * f)[:, :2] + z; m[np.clip(q[:, 1].astype(int), 0, hh - 1), np.clip(q[:, 0].astype(int), 0, ww - 1)] = True
        px = m.sum(); d = m.copy()
        for k in (1, 2):       # поле 2 пикселя вокруг куска
            d[k:] |= m[:-k]; d[:-k] |= m[k:]
        m = d.copy()
        for k in (1, 2): d[:, k:] |= m[:, :-k]; d[:, :-k] |= m[:, k:]
        return d.reshape(hh // CELL, CELL, ww // CELL, CELL).any((1, 3)), w, h, px
    for w, h, n, T in J:
        big = w * h > 1500; R = [mask(T, w, h, r) for r in ((0, 1, 2, 3) if big else (0, 1))]; full = R[0][0].mean() > .93 or not big; best = None
        if full: R = R[:2]; I = np.zeros((Hc + 1, Wc + 1)); I[1:, 1:] = occ.cumsum(0).cumsum(1)
        else: F = np.fft.rfft2(occ)
        for r, (m, a_, b_, px) in enumerate(R):
            hh, ww = m.shape
            if hh > Hc or ww > Wc: continue
            if full: c = I[hh:, ww:] - I[:-hh or None, ww:] - I[hh:, :-ww or None] + I[:-hh or None, :-ww or None]
            else: k = np.zeros_like(occ); k[:hh, :ww] = m; c = np.fft.irfft2(F * np.conj(np.fft.rfft2(k)), occ.shape)[:Hc - hh + 1, :Wc - ww + 1]
            f = c < .4
            if not f.any(): continue
            y = int(f.any(1).argmax()); x = int(f[y].argmax()); q = (y + hh, x + ww) if W < 2 * H else (y + hh, x)
            if best is None or q < best[0]: best = (q, x, y, r, m, a_, b_, px)
        if best is None: return None
        _, x, y, r, m, a_, b_, px = best; occ[y:y + m.shape[0], x:x + m.shape[1]] = np.maximum(occ[y:y + m.shape[0], x:x + m.shape[1]], m); out[n] = (x * CELL + 2, y * CELL + 2, a_, b_, r); used += int(px)
    return out, used / W / H


class Mesh:
    def __init__(self, charts):
        self.c, self.g = charts, []           # группы: P, ST, F, chart, draw, part, crease

    def add(self, P, ST, F, chart, draw="ext", part=0, crease=45, flip=False, smooth=None):
        P, F = np.asarray(P, float), np.asarray(F, int).reshape(-1, 3)
        if not len(F): return self
        a = np.linalg.norm(np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]), axis=1)
        F = F[a > 1e-8]
        if flip: F = F[:, ::-1]
        self.g.append([P, np.asarray(ST, float), F, chart, draw, part, crease, smooth])
        return self

    def tris(self):
        return sum(len(g[2]) for g in self.g)

    def moved(self, fn, parts=None):
        m = Mesh(self.c)
        for g in self.g:
            m.g.append([fn(g[0]) if parts is None or g[5] in parts else g[0]] + g[1:])
        return m

    # --- сборка -------------------------------------------------------
    def build(self, draws=("ext", "int", "pit", "glass")):
        """-> {draw: (V(n,12 float32 вид), I)}"""
        out = {}
        for d in draws:
            Vs, Is, n0 = [], [], 0
            for P, ST, F, chart, draw, part, crease, sm in self.g:
                if draw != d: continue
                uv = self.c.uv(chart, ST) if chart in self.c.d and "rect" in self.c.d[chart] else ST
                V, I = corner(P, uv, F, part, crease); impose(V, P, sm)
                Vs.append(V); Is.append(I + n0); n0 += len(V)
            if Vs: out[d] = (np.concatenate(Vs), np.concatenate(Is))
        return out

    def soup(self, offs=None, draws=("ext", "int", "pit", "glass")):
        """Все треугольники в координатах машины: позиции, нормали, uv, материал."""
        b = self.build(draws); R = []
        for k, (V, I) in b.items():
            pos = V[:, :3].copy(); part = V[:, 6].view("<u4") & 255
            if offs is not None: pos += np.array([offs.get(int(q), (0, 0, 0)) for q in range(256)], np.float32)[part]
            R.append((k, pos[I], V[:, 3:6][I], V[:, 7:9][I]))
        return R


def impose(V, P, sm):
    """Заданные нормали (строка на вершину, nan = считать самим): стык двух кусков без излома света."""
    if sm is None: return
    d = {tuple(k): n for k, n in zip(np.round(P * 2000).astype(int), sm) if n[0] == n[0]}
    for v, k in zip(V, np.round(V[:, :3].astype(float) * 2000).astype(int)):
        if tuple(k) in d: v[3:6] = d[tuple(k)]


def corner(P, uv, F, part, crease):
    key = np.round(P * 5000).astype(int)
    _, w = np.unique(key, axis=0, return_inverse=True); w = w.reshape(-1)
    fn = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]]); un = norm(fn)
    at = {}
    for fi, f in enumerate(w[F]):
        for v in f: at.setdefault(int(v), []).append(fi)
    cc = math.cos(math.radians(crease)); N = np.zeros((len(F), 3, 3))
    WF = w[F]
    for fi in range(len(F)):
        for k in range(3):
            nb = at[int(WF[fi, k])]; s = un[nb] @ un[fi] > cc
            N[fi, k] = fn[nb][s].sum(0)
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
    """Прозрачные материалы хранят 8 копий индексов: порядок отрисовки от дальних к ближним для 8 азимутов взгляда."""
    c = v[:, :3][i].mean(1)
    a = np.radians(22.5 + 45 * np.arange(8))
    return np.concatenate([i[np.argsort(c[:, 0] * math.sin(q) + c[:, 2] * math.cos(q), kind="stable")] for q in a])


def write_bundled(path, geoms, mats):
    """geoms: [[Mesh или {draw:(V,I)}, ...LOD], ...]; mats: draw -> (alpha, technique, [maps])"""
    V, I, meta = [], [], []; nv = ni = 0
    for g in geoms:
        lods = []
        for m in g:
            b = m.build(tuple(mats)) if isinstance(m, Mesh) else m
            allv = np.ascontiguousarray(np.concatenate([v for v, _ in b.values()]).astype('<f4')); ms = []
            for d, (v, i) in b.items():
                assert len(v) < 65536
                ms.append((mats[d], nv, ni, i.size, len(v))); V.append(v); nv += len(v)
                i = i.reshape(-1, 3); al = eight(v, i) if mats[d][0] == 1 else i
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
    Path(path).parent.mkdir(parents=True, exist_ok=True); Path(path).write_bytes(b"".join(o))


# --- .collisionmesh ---------------------------------------------------
def bsp(verts, faces):
    """Дерево как в файлах PR: 16-байтные узлы, младшие 2 бита - ось, 4/8 - левый/правый лист, до 255 граней в листе."""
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
    """P вершины, F грани, M материал каждой грани."""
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
