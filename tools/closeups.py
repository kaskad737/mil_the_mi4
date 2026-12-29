"""Close-up pictures for the README: the pilots' cockpit, details of the hull, the view through the gun sight. python3 mil_the_mi4/tools/closeups.py -> preview/5_cockpit.png, preview/6_details.png, preview/7_gunner.png. From the finished files, not an in-game view."""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import cas_check as CC, cas, cull, model as M, preview as PV, ubt_check as U
from show import view

P, C = (np.array(e) for e in cull.EYES)       # eyes of the pilot and the co-pilot
COCKPIT = [("pit", P, (-.15, 1.25, 1.75), 75), ("pit", P, (.6, 1.05, 1.2), 75), ("pit", P, (-.1, 2.2, 1.55), 75), ("pit", P, (-.35, .8, 1.45), 75), ("pit", C, (-.6, 1.05, .9), 75), ("pit", (0, 1.75, .85), (0, 1.35, 1.8), 85)]
a = np.array([-(M.hull_x(.98, -.92) + .075), .98, -.92]); b = M.MAIN * [-1, 1, 1] + [.15, .06, 0]; F = a + (b - a) * .68 + [0, 0, -.125]
DETAILS = [(None, (-2.6, .1, 3.9), (-.85, -.45, 2.45), 30), (None, F + [-.55, .5, .15], F, 26), (None, (-3.4, -1.2, .6), tuple(M.MAIN * [-1, 1, 1]), 26), (None, a + [-1.3, .4, 1.2], a, 28), (cas.S5, (-2.9, .5, -2.0), (-.95, .25, -1.6), 36), (None, (-1.6, 1.9, 3.0), (-.3, 1.2, 1.8), 34)]


def shot(v):
    k, e, t, fov = v; b, r, tl, *_ = CC.SC
    if k == "pit": s = PV.soup(b, 0, 0, CC.OFF)
    elif k: s = CC.whole(k)
    else: s = PV.soup(b, 1, 0, CC.OFF) + PV.soup(r, 0, 0, at=M.HUB) + PV.soup(tl, 0, 0, at=M.TAIL) + U.gun()
    return np.asarray(view([q for q in s if q[0] != "ubt" or k != "pit"], tuple(e), tuple(t), 800, 520, fov=fov, tex=U.TX))


def gunner(v):
    y, p = v; return np.asarray(U.shot(("", None, y, p, None, None, 800, 520, dict(fov=40)))[1])


def sheet(I, n): return Image.fromarray(np.concatenate([np.concatenate(I[i:i + n], 1) for i in range(0, len(I), n)]).clip(0, 255).astype(np.uint8))


if __name__ == "__main__":
    U.setup(); D = PV.R / "preview"
    with ProcessPoolExecutor(6) as ex: A, B, G = ex.map(shot, COCKPIT), ex.map(shot, DETAILS), ex.map(gunner, [(0, 0), (20, 12)]); A, B, G = list(A), list(B), list(G)
    sheet(A, 2).save(D / "5_cockpit.png"); sheet(B, 2).save(D / "6_details.png"); sheet(G, 2).save(D / "7_gunner.png"); print("written", D)
