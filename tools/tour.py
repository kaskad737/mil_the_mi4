"""Walk around the finished helicopter at arm's length, 30 textured views on five sheets. Numbers do not show an ugly place; look at every sheet before a release.
python3 mil_the_mi4/tools/tour.py [folder, default work/mi4_tour]"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import cas_check as CC, model as M, preview as V, ubt_check as U
from show import view

Z = (2.9, 1.5, .1, -1.3, -2.7)
VIEWS = [((s * 3., 1., z), (s * .9, .95, z), f"{'left' if s < 0 else 'right'} side, z {z}") for s in (-1, 1) for z in Z] + [((s * 1.6, 3.4, z + .3), (s * .35, 1.7, z), f"{'left' if s < 0 else 'right'} from above, z {z}") for s, q in ((-1, Z), (1, Z[1:4])) for z in q]
VIEWS += [((-1.2, .5, 5.8), (0, .3, 3.2), "nose"), ((1.4, 1.8, 5.), (.1, .9, 2.9), "nose from above"), ((-1.7, -2., 4.3), (-.2, -.9, 2.3), "nose from below"), ((-2.3, -.2, 4.1), (-.75, -.75, 2.75), "root of the nose leg"), ((1.7, -2.2, 1.), (.2, -.9, 0), "belly"), ((-1.6, -2.3, -1.5), (-.2, -.9, -2.4), "belly, rear"),
          ((-2.6, .6, -4.6), (-.3, .9, -4.4), "root of the boom"), ((-2.4, 1.6, -7), (-.2, 1.2, -7.2), "boom"), ((-2.6, 2., -10.), (0, 1.9, -10.9), "fin, left"), ((2.6, 2.2, -10.2), (0, 1.9, -10.9), "fin, right"), ((-1.6, .4, -11.2), (0, .8, -10.4), "tail skid"), ((-1.7, 3.4, 1.2), (0, 2.6, -.1), "rotor hub")]


def scene():
    b, r, t, _, g = CC.SC; return V.soup(b, 1, 0, CC.OFF) + V.soup(r, 0, 0, at=M.HUB) + V.soup(t, 0, 0, at=M.TAIL) + [q for q in g if q[0] != "glassx"]


def shot(a): eye, at, name, fov = a; im = view(scene(), tuple(eye), tuple(at), 900, 640, fov=fov, tex=CC.TX); ImageDraw.Draw(im).text((8, 6), name, fill="yellow"); return np.asarray(im)


def shots(J):
    U.setup(); CC.TX.update({k: U.TX[k] for k in ("ubt", "sight")})
    with ProcessPoolExecutor(8) as ex: return list(ex.map(shot, J))


def sheet(I, cols=2):
    I = list(I); I += [np.zeros_like(I[0])] * (-len(I) % cols); return Image.fromarray(np.concatenate([np.concatenate(I[i:i + cols], 1) for i in range(0, len(I), cols)]))


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "work/mi4_tour"); out.mkdir(parents=True, exist_ok=True); I = shots([(*v, 48) for v in VIEWS])
    for k in range(0, len(I), 6): sheet(I[k:k + 6]).save(out / f"{k // 6}.png"); print(out / f"{k // 6}.png", ", ".join(v[2] for v in VIEWS[k:k + 6]))
