"""The pilots' model with the camera points marked, and views from the moved head. python3 mil_the_mi4/tools/headview.py -> preview/8_pilot_camera.png"""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import conf, cull, preview as V
from meshlib import A
from show import view

E1, E2 = (A(*e) for e in cull.EYES); COL = dict(seat=(255, 30, 30), move=(255, 210, 0))


def cube(p, r):
    c = np.array([[x, y, z] for x in (-r, r) for y in (-r, r) for z in (-r, r)]) + p; Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    T = np.array([[c[q[a]] for a in t] for q in Q for t in ((0, 1, 2), (0, 2, 3))]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); T = np.where(((n * (T.mean(1) - p)).sum(1) < 0)[:, None, None], T[:, ::-1], T); return T


def job(a):
    name, eye, at, fov, mark, W, H, ortho = a; b, _, _, tex, _ = V.scene(); s = V.soup(b, 0, conf.PIT, V.OFF); tex = dict(tex)
    if mark:
        for k, P, r in (("move", cull.heads(), .012), ("seat", (E1, E2), .035)):
            T = np.concatenate([cube(A(*p), r) for p in P]); s.append((k, T, np.repeat(np.tile(A(0, .3, 0), (len(T), 1))[:, None] + A(.4, .6, .3), 3, 1), np.full((len(T), 3, 2), .5))); tex[k] = (np.tile(np.array([[(*COL[k], 0)]], float), (4, 4, 1)), None)
    return np.asarray(view(s, tuple(eye), tuple(at), W, H, fov=fov, tex=tex, ortho=ortho))


def main():
    W, H = 900, 600; d = lambda e, x, y, z: tuple(A(*e) + A(x, y, z))
    J = [("Red: the pilots' eyes, yellow: where the head moves", (-2.6, 3.0, -1.3), (0, 1.25, 1.25), 42, True, W, H, None), ("From the side", (-7, 1.2, 2.2), (0, .85, 2.2), 28, True, W, H, None),
         ("From the red point of the left seat, ahead", E1, d(E1, .1, -.30, 1), 80, False, W, H, None), ("Same point, looking left and down", E1, d(E1, -1, -.45, .5), 80, False, W, H, None),
         ("Head 20 cm up, 30 cm forward", E1 + A(0, .18, .3), d(E1 + A(0, .18, .3), .1, -.6, 1), 80, False, W, H, None), ("Head 30 cm right and back, looking back", E1 + A(.3, 0, -.3), d(E1 + A(.3, 0, -.3), .5, -.4, -1), 80, False, W, H, None)]
    with ProcessPoolExecutor(6) as ex: R = [Image.fromarray(x) for x in ex.map(job, J)]
    F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 20); o = Image.new("RGB", (2 * W, 3 * (H + 32)), (24, 26, 30)); D = ImageDraw.Draw(o)
    for i, (im, j) in enumerate(zip(R, J)): x, y = i % 2 * W, i // 2 * (H + 32); D.text((x + 8, y + 4), j[0], fill=(240, 240, 240), font=F); o.paste(im, (x, y + 32))
    p = V.R / "preview/8_pilot_camera.png"; o.save(p); print(p)


if __name__ == "__main__": main()
