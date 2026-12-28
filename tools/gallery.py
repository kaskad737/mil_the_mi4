"""One picture of every version for the README, drawn from the finished files: preview/types. python3 mil_the_mi4/tools/gallery.py. Not a game screenshot."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import cas, cas_check as CC, model as M, preview as PV
from bake import OFF
from show import view

V = {"mil_the_mi4": (None, 34), **{k: (k, 34) for k in (cas.S5, cas.AT, cas.MX)}, cas.AF: (cas.AF, 38)}; W, H, S = 1200, 680, 2


def scene(k): return CC.whole(k) if k else PV.soup(CC.SC[0], 1, 0, OFF) + PV.soup(CC.SC[1], 0, 0, at=M.HUB) + PV.soup(CC.SC[2], 0, 0, at=M.TAIL) + CC.SC[4]


def shot(a):
    n, (k, fov), e, at, f = a; i = view(scene(k), e, at, W * S, H * S, tex=CC.TX, fov=f or fov, bg=(188, 200, 210)); return n, Image.fromarray(np.asarray(i).clip(0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)


if __name__ == "__main__":
    CC.setup(); D = cas.ROOT / "mil_the_mi4/preview/types"; D.mkdir(parents=True, exist_ok=True)
    J = [(n, q, (-8.6, 1.5, 10.2) if n != cas.AF else (-10., 3.6, 20.), (.1, .1, -.8), 0) for n, q in V.items()] + [(n + "_side", q, (-6.2, .5, 2.6), (-.7, -.15, .5), 46) for n, q in V.items() if n != cas.AF] + [("gondola", V["mil_the_mi4"], (-.25, -1.35, 4.9), (.02, -1.08, 2.0), 27)]
    with ProcessPoolExecutor(4) as ex:
        for n, i in ex.map(shot, J): i.save(D / f"{n}.jpg", quality=90)
    print("картинки:", len(J))
