"""UV layout over the textures, from the finished files -> mil_the_mi4/preview/uv. From the project root: python3 mil_the_mi4/tools/uvmap.py"""
import numpy as np
from PIL import Image, ImageDraw
import preview as V
from bf2map import dds

O = V.P / "uv"; O.mkdir(parents=True, exist_ok=True); sh = {}
for p in sorted(V.D.rglob("*.bundledmesh")):
    m = V.load(p); X = m.vertices.reshape(-1, m.stride // 4); I = np.asarray(m.indices)
    for G in m.geoms:
        for l, L in enumerate(G):
            for a in L.materials: sh.setdefault(a.maps[0].decode().split("/")[-1], []).append((l, X[(I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3)][..., 7:9]))
for t, L in sh.items():
    if t.endswith(("_rotor_c.dds", "_glass_c.dds")): continue
    c = dds.read(V.D / "textures" / t)[..., :3]; h, w = c.shape[:2]; k = max(1, 2048 // w); W, H = w * k, h * k; wire, fill = Image.new("L", (W, H), 0), Image.new("L", (w, h), 0); d, e = ImageDraw.Draw(wire), ImageDraw.Draw(fill)
    for l, uv in L:
        for q in np.unique((uv * [W, H]).round().astype(int).reshape(-1, 6), axis=0):
            z = [tuple(map(int, q[i:i + 2])) for i in (0, 2, 4)]; e.polygon([(a / k, b / k) for a, b in z], fill=255)
            if l == 0: d.line(z + [z[0]], fill=255)
    im = Image.fromarray(np.clip(c * 1.35, 0, 255).astype(np.uint8)).resize((W, H)); im.paste((255, 60, 200), mask=wire.point(lambda v: int(v * .75))); im.save(O / (t[:-4] + "_uv.png")); print(t, w, h, "под деталями %.0f %%" % (100 * (np.asarray(fill) > 0).mean()))
