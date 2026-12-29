"""One picture of every version for the README, drawn from the finished files: preview/types, the Vietnamese ones in preview/nva. python3 mil_the_mi4/tools/gallery.py. Not a game screenshot."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import cas, cas_check as CC, model as M, preview as PV
from bake import OFF
from bf2map import dds
from show import view

V = {"mil_the_mi4": (None, 34), **{k: (k, 34) for k in (cas.S5, cas.AT, cas.MX)}, cas.AF: (cas.AF, 38)}; W, H, S = 1200, 680, 2
NVA = [("transport", None, (-8.5, 1.8, 9), (0, .2, -2.2), dict(fov=48)), ("right", None, (8.5, 1., 8), (0, .2, -2.5), dict(fov=50)), ("side", None, (-30, .4, -3.6), (0, .4, -3.6), dict(ortho=11)), ("s5", cas.S5, (-8.5, 1.8, 9), (0, .2, -1.8), dict(fov=44)), ("9m14", cas.AT, (-5, .6, -5.5), (-.6, .3, -1.2), dict(fov=50)), ("mixed", cas.MX, (5.5, .6, 3.5), (1, 0, 0), dict(fov=50))]


def scene(k): return CC.whole(k) if k else PV.soup(CC.SC[0], 1, 0, OFF) + PV.soup(CC.SC[1], 0, 0, at=M.HUB) + PV.soup(CC.SC[2], 0, 0, at=M.TAIL) + CC.SC[4]


def shot(a):
    n, (k, fov), e, at, f = a; i = view(scene(k), e, at, W * S, H * S, ss=1, tex=CC.TX, fov=f or fov, bg=(188, 200, 210)); return n, Image.fromarray(np.asarray(i).clip(0, 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)


def nva(a):
    n, k, e, at, q = a; return n, view(scene(k), e, at, 900, 600, tex=CC.TX, **q)


if __name__ == "__main__":
    CC.setup(); D = cas.ROOT / "mil_the_mi4/preview/types"; D.mkdir(parents=True, exist_ok=True)
    J = [(n, q, (-8.6, 1.5, 10.2) if n != cas.AF else (-10., 3.6, 20.), (.1, .1, -.8), 0) for n, q in V.items()] + [(n + "_side", q, (-6.2, .5, 2.6), (-.7, -.15, .5), 46) for n, q in V.items() if n != cas.AF] + [("gondola", V["mil_the_mi4"], (-.25, -1.35, 4.9), (.02, -1.08, 2.0), 27)]
    with ProcessPoolExecutor(4) as ex:
        for n, i in ex.map(shot, J): i.save(D / f"{n}.jpg", quality=90)
    rd = lambda q: dds.read(cas.AIR / q).astype(float); CC.TX["ext"] = (rd("nva_the_mi4/textures/nva_the_mi4_c.dds"), CC.TX["ext"][1]); CC.TX["rack"] = (rd("nva_ahe_mi4/textures/nva_ahe_mi4_racks_c.dds"), CC.TX["rack"][1]); D = cas.ROOT / "mil_the_mi4/preview/nva"; D.mkdir(exist_ok=True)          # the same machine in the other paint
    with ProcessPoolExecutor(4) as ex:
        for n, i in ex.map(nva, NVA): i.save(D / f"{n}.jpg", quality=88)
    print("pictures:", len(J) + len(NVA))
