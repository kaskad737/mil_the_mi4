"""UV layout over the textures, from the finished files -> mil_the_mi4/preview/uv. From the project root: python3 mil_the_mi4/tools/uvmap.py"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import preview as V
from meshlib import raster
from bf2map import dds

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
    k = "pit" if t.endswith("_pit_c.dds") else "int" if t.endswith("_cockpit_c.dds") else "ext"; return json.loads(Path(f"work/mi4uv/{k}_uv.json").read_text())["r"].values()


O = V.P / "uv"; O.mkdir(parents=True, exist_ok=True); sh = {}
for p in sorted(V.D.rglob("*.bundledmesh")):
    m = V.load(p); X = m.vertices.reshape(-1, m.stride // 4); I = np.asarray(m.indices)
    for gi, G in enumerate(m.geoms):
        for l, L in enumerate(G):
            for a in L.materials: sh.setdefault(a.maps[0].decode().split("/")[-1], []).append((0 if gi == 0 and len(m.geoms) == 3 else l, X[(I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3)][..., 7:9]))
for t, L in sh.items():
    if t.endswith(("_rotor_c.dds", "_glass_c.dds")) or not (V.D / "textures" / t).exists(): continue          # the gun uses stock textures
    c = dds.read(V.D / "textures" / t)[..., :3]; h, w = c.shape[:2]; k = max(1, 2048 // w); W, H = w * k, h * k; wire, fill = Image.new("L", (W, H), 0), Image.new("L", (w, h), 0); d, e = ImageDraw.Draw(wire), ImageDraw.Draw(fill)
    for l, uv in L:
        for q in np.unique((uv * [W, H]).round().astype(int).reshape(-1, 6), axis=0):
            z = [tuple(map(int, q[i:i + 2])) for i in (0, 2, 4)]; e.polygon([(a / k, b / k) for a, b in z], fill=255)
            if l == 0: d.line(z + [z[0]], fill=255)
    im = Image.fromarray(np.clip(c * 1.35, 0, 255).astype(np.uint8)).resize((W, H)); im.paste((255, 60, 200), mask=wire.point(lambda v: int(v * .75))); im.save(O / (t[:-4] + "_uv.png")); print(t, w, h, "под деталями %.0f %%" % (100 * (np.asarray(fill) > 0).mean()), "| кусков %d, наименьший промежуток %d пикс. (пар с ним %d)" % gap([u for _, u in L], w, h, charts(t)))
