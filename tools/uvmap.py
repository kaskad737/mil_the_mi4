"""UV layout from the finished files -> mil_the_mi4/preview/uv: over the texture (_uv) and plain (_lines). Measures the smallest gap between pieces.
From the project root: python3 mil_the_mi4/tools/uvmap.py"""
import json
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cas, falanga as F, preview as V
from meshlib import raster
from bf2map import dds

O = V.P / "uv"; BACK, ONCE, TWICE, LINE, INK = (40, 46, 54), (92, 103, 117), (52, 118, 184), (236, 239, 243), (214, 219, 226)
THIN = 9          # the last level of a mesh with more than three: thin() collapses its edges on the finished UV, so its triangles may run from piece to piece. It shows from 200 m on, where dozens of texels fall into one pixel of the screen; gaps are not measured there


def gap(L, W, H, charts=(), far=12):
    """Smallest distance in pixels between separate UV pieces of the finished files. Pieces are found by shared UV points; the same piece in other LODs counts as one.
    Two strips that together fill one chart are one piece too: the hidden strip between them was culled, its paint is still there."""
    up = []; img = []; find = lambda a: a if up[a] == a else find(up[a])
    for uv in L:
        q = np.unique((uv.reshape(-1, 2) * 16384).round().astype(int), axis=0, return_inverse=True)[1].reshape(-1, 3); lab = np.arange(q.max() + 1)
        while True:
            m = lab[q].min(1); n = lab.copy(); np.minimum.at(n, q.reshape(-1), np.repeat(m, 3)); n = n[n]
            if (n == lab).all(): break
            lab = n
        ids = np.unique(lab[q[:, 0]], return_inverse=True)[1].reshape(-1) + len(up); up += range(len(up), ids.max() + 1); i, *_ = raster(np.concatenate([uv * [W, H], np.zeros((*uv.shape[:2], 1))], 2), W, H); img.append(np.where(i >= 0, ids[np.maximum(i, 0)], -1))
    for a in range(len(img)):
        for b in range(a):
            k = (img[a] >= 0) & (img[b] >= 0)
            for x, y in np.unique(np.stack([img[a][k], img[b][k]], 1), axis=0):
                x, y = find(x), find(y); up[max(x, y)] = min(x, y)
    root = np.array([find(a) for a in range(len(up))] + [-1]); K = np.full((H, W), -1)
    for i in img: K = np.where((K < 0) & (i >= 0), root[i], K)
    near = []; box = lambda ids: (lambda y, x: np.array([x.min(), y.min(), x.max(), y.max()]))(*np.nonzero(np.isin(K, ids))); R = np.array([(x, y, x + w - 1, y + h - 1) for x, y, w, h, *_ in charts]).reshape(-1, 4)
    def own(i):          # the smallest chart that holds the piece: after hidden triangles are dropped one chart may fall into several pieces
        b = box([i]); k = np.where((R[:, 0] <= b[0] + 2) & (R[:, 1] <= b[1] + 2) & (R[:, 2] >= b[2] - 2) & (R[:, 3] >= b[3] - 2))[0]; return int(k[np.argmin(np.prod(R[k, 2:] - R[k, :2] + 1, axis=1))]) if len(k) else -1
    for r in range(1, far + 1):
        for dy in range(0, r + 1):
            for dx in range(-r, r + 1):
                if max(abs(dx), dy) != r: continue
                a = K[:H - dy, max(0, -dx):W - max(0, dx)]; b = K[dy:, max(0, dx):W - max(0, -dx)]; k = (a >= 0) & (b >= 0) & (a != b)
                if k.any(): near += [(r - 1, *sorted(p)) for p in np.unique(np.stack([a[k], b[k]], 1), axis=0)]
        near = [q for q in set(near) if not (abs(R - box(q[1:])).max(1) <= 2).any() and (own(q[1]) < 0 or own(q[1]) != own(q[2]))]
        if near: break
    return len(set(root[:-1])), (near[0][0] if near else far), len(set(near))


def charts(t):
    k = "cas/ext" if "_racks_" in t else "falanga/ext" if t.startswith(F.N) else "pit" if t.endswith("_pit_c.dds") else "int" if t.endswith("_cockpit_c.dds") else "ext"; return json.loads(Path(f"work/mi4uv/{k}_uv.json").read_text())["r"].values()


def sheets():
    """texture -> [(LOD, UV of the triangles, whether the plain picture shows it)] over all meshes that use it. Both inner meshes count as close ones; the wreck repeats the hull, so it is not shown."""
    sh = {}
    for p in sorted(V.D.rglob("*.bundledmesh")) + sorted(cas.OUT.rglob("*_racks.bundledmesh")) + [F.OUT / f"meshes/{F.GEO}.bundledmesh"]:
        m = V.load(p); X = m.vertices.reshape(-1, m.stride // 4); I = np.asarray(m.indices); hull = len(m.geoms) == 3
        for gi, G in enumerate(m.geoms):
            for l, L in enumerate(G):
                for a in L.materials: t = a.maps[0].decode().split("/")[-1]; n = 0 if gi == 0 and hull else THIN if l == len(G) - 1 > 2 else l; sh.setdefault(t, []).append((n, X[(I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3)][..., 7:9], n == 0 and not (hull and (gi == 2 or gi == 0 and t.endswith("mi4_c.dds")))))
    return sh


def cover(uv, W, H):
    """How many parts of one mesh use every pixel: pieces that overlap, and triangles laid on exactly the same place."""
    k = np.sort(np.round(uv * 16384).astype(np.int64) @ [1 << 20, 1], axis=1); _, i, c = np.unique(k, axis=0, return_index=True, return_counts=True); twin = uv[i[c > 1]]; uv = uv[i]; q = np.unique((uv.reshape(-1, 2) * 16384).round().astype(int), axis=0, return_inverse=True)[1].reshape(-1, 3); lab = np.arange(q.max() + 1); n = np.zeros((H, W), np.int16)
    while True:
        m = lab[q].min(1); k = lab.copy(); np.minimum.at(k, q.reshape(-1), np.repeat(m, 3)); k = k[k]
        if (k == lab).all(): break
        lab = k
    own = lab[q[:, 0]]
    for i in np.unique(own):
        T = uv[own == i] * [W, H]; lo = np.maximum(np.floor(T.min((0, 1))).astype(int), 0); hi = np.minimum(np.ceil(T.max((0, 1))).astype(int) + 1, [W, H]); w, h = hi - lo
        if w > 0 and h > 0: n[lo[1]:hi[1], lo[0]:hi[0]] += raster(np.concatenate([T - lo, np.zeros((len(T), 3, 1))], 2), int(w), int(h))[0] >= 0
    if len(twin): n = np.maximum(n, 2 * (raster(np.concatenate([twin * [W, H], np.zeros((len(twin), 3, 1))], 2), W, H)[0] >= 0))
    return n


def plain(t, near, w, h, note):
    """The unwrap as a modelling program shows it: pieces and edges of the closest LOD, without the texture."""
    k = 4096 // w; W, H = w * k, h * k; n = np.max([cover(u, w, h) for u in near], 0).repeat(k, 0).repeat(k, 1); near = np.concatenate(near); a = np.full((H, W, 3), BACK, np.uint8); a[n == 1] = ONCE; a[n > 1] = TWICE; im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for z in np.unique((near * [W, H]).round().astype(int).reshape(-1, 6), axis=0): p = [(int(z[i]), int(z[i + 1])) for i in (0, 2, 4)]; d.line(p + [p[0]], fill=LINE)
    im = im.resize((W // 2, H // 2), Image.LANCZOS); o = Image.new("RGB", (im.width, im.height + 56), BACK); o.paste(im, (0, 0)); d = ImageDraw.Draw(o); f = ImageFont.load_default(size=24); y = im.height + 14; x = 20
    for c, s in ((ONCE, "used once"), (TWICE, "used by two or more parts"), (None, note)):
        if c: d.rectangle((x, y + 4, x + 22, y + 26), fill=c); x += 32
        d.text((x, y), s, font=f, fill=INK); x += int(d.textlength(s, font=f)) + 48
    o.save(O / f"{t[:-4]}_lines.png", optimize=True)


def job(a):
    t, L = a; f = next(d / "textures" / t for d in (V.D, cas.OUT, F.OUT) if (d / "textures" / t).exists()); c = dds.read(f)[..., :3]; h, w = c.shape[:2]; k = max(1, 2048 // w); W, H = w * k, h * k; wire, fill = Image.new("L", (W, H), 0), Image.new("L", (w, h), 0); d, e = ImageDraw.Draw(wire), ImageDraw.Draw(fill)
    for l, uv, _ in L:
        for q in np.unique((uv * [W, H]).round().astype(int).reshape(-1, 6), axis=0):
            z = [tuple(map(int, q[i:i + 2])) for i in (0, 2, 4)]; e.polygon([(a / k, b / k) for a, b in z], fill=255)
            if l == 0: d.line(z + [z[0]], fill=255)
    im = Image.fromarray(np.clip(c * 1.35, 0, 255).astype(np.uint8)).resize((W, H)); im.paste((255, 60, 200), mask=wire.point(lambda v: int(v * .75))); im.save(O / (t[:-4] + "_uv.png")); g = gap([u for n, u, _ in L if n != THIN], w, h, charts(t)); full = 100 * (np.asarray(fill) > 0).mean()
    plain(t, [u for _, u, on in L if on], w, h, f"{w} x {h}, at least {g[1]} px between pieces"); return f"{t} {w} {h} under parts {full:.0f} % | {g[0]} charts, smallest gap {g[1]} px (pairs with it {g[2]})"


if __name__ == "__main__":
    O.mkdir(parents=True, exist_ok=True); J = [(t, L) for t, L in sheets().items() if not t.endswith(("_rotor_c.dds", "_glass_c.dds")) and any((d / "textures" / t).exists() for d in (V.D, cas.OUT, F.OUT))]          # the gun uses stock textures
    with ProcessPoolExecutor(4, mp_context=get_context("fork")) as ex: print("\n".join(ex.map(job, J)))
