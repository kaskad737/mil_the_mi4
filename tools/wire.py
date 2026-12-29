"""Wireframe pictures of the finished files: every triangle edge over plain shading, hidden lines removed. python3 mil_the_mi4/tools/wire.py -> preview/wireframe"""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import cas, cas_check as CC, conf, cull, model as M, preview as V
from meshlib import raster, norm, A
from show import near

D = cas.ROOT / "mil_the_mi4/preview/wireframe"; SS = 2
FILL = dict(glass=(120, 170, 200), pit=(196, 200, 204), int=(205, 200, 190)); LINE = np.array([22, 40, 66.])


def wire(soup, eye, at, W, H, fov=40, ortho=None, up=(0, 1, 0)):
    W, H = W * SS, H * SS; eye, at = A(*eye), A(*at); f = norm(at - eye); r = norm(np.cross(A(*up), f)); u = np.cross(f, r); s = H / 2 / np.tan(np.radians(fov / 2)); img = np.full((H, W, 3), 246.); Z = np.full((H, W), 1e30)
    for glass in (0, 1):
        for k, P, N, UV in soup:
            if (k == "glass") != bool(glass) or k == "disk": continue
            if not ortho: P, N, UV = near(P, N, UV, eye, f)
            if not len(P): continue
            fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ok = np.einsum("ij,ij->i", fn, np.broadcast_to(-f, fn.shape) if ortho else eye - P[:, 0]) > 0
            if not ok.any(): continue
            P, fn = P[ok], norm(fn[ok]); d = P - eye; c = d @ f; q = H / ortho if ortho else s / np.maximum(c, .01)
            sc = np.stack([W / 2 + q * (d @ r), H / 2 - q * (d @ u), c if ortho else -1 / np.maximum(c, .01)], 2); i, b, z = raster(sc, W, H); m = (i >= 0) & (z < Z + 1e-7)
            if not m.any(): continue
            t, w = i[m], b[m]; p = sc[..., :2]; ar = np.abs((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0]))
            h = np.stack([ar / np.maximum(np.linalg.norm(p[:, (j + 1) % 3] - p[:, (j + 2) % 3], axis=1), 1e-6) for j in range(3)], 1)          # height over each edge, pixels
            e = np.clip(1.25 - (w * h[t]).min(1), 0, 1)[:, None] * .85; n = fn[t]; lit = .62 + .30 * np.maximum(n @ norm(A(.3, .8, .35) - f * .8), 0) + .08 * n[:, 1]
            col = np.array(FILL.get(k, (206, 208, 210)), float) * lit[:, None]
            if glass: img[m] = img[m] * .82 + col * .18; img[m] = img[m] * (1 - e * .7) + np.array([30, 110, 160.]) * e * .7
            else: img[m] = col * (1 - e) + LINE * e; Z[m] = z[m]
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((W // SS, H // SS), Image.LANCZOS)


def job(a):
    n, what, eye, at, w, h, kw = a; b, r, t, _, g = CC.SC
    s = V.soup(b, 0, conf.PIT, V.OFF) if what == "pit" else CC.whole(what) if what else V.soup(b, 1, 0, CC.OFF) + V.soup(r, 0, 0, at=M.HUB) + V.soup(t, 0, 0, at=M.TAIL) + g
    im = wire(s, eye, at, w, h, **kw); im.save(D / f"{n}.png", optimize=True); return n


E1, E2 = cull.EYES; C = (0, .75, -1.7)
J = [("1_general", None, (-7.6, 2.3, 8.2), (-.2, .25, -1.6), 2000, 1200, dict(fov=44)), ("2_left", None, (-40, .75, C[2]), C, 3000, 1000, dict(ortho=8.7)), ("3_front", None, (.001, .55, 40), (0, .55, 0), 2000, 1200, dict(ortho=5.6)), ("4_top", None, (0, 40, C[2]), C, 2000, 2400, dict(ortho=26.2, up=(0, 0, 1))), ("5_right", None, (40, .75, C[2]), C, 3000, 1000, dict(ortho=8.7)),
     ("6_cockpit_pilot", "pit", E1, (-.20, 1.08, 1.80), 2400, 1500, dict(fov=54)), ("7_cockpit_copilot", "pit", E2, (.20, 1.08, 1.80), 2400, 1500, dict(fov=54)), ("8_cockpit_panel", "pit", (0, 1.40, .95), (0, 1.09, 1.80), 2400, 1300, dict(fov=42)),
     ("9_cas_mixed", cas.MX, (-6.2, 1.2, 6.2), (-.3, .1, -.5), 2000, 1200, dict(fov=45)),
     ("10_door_open", None, (-4.3, .55, -.5), (-.9, .05, -1.62), 2000, 1400, dict(fov=36)), ("11_door_shut", cas.S5, (-4.3, .55, -2.9), (-.9, .05, -1.55), 2000, 1400, dict(fov=36)), ("12_rear", None, (-4.6, 1.3, -8.6), (0, .15, -2.9), 2000, 1200, dict(fov=36))]

if __name__ == "__main__":
    import sys; CC.setup(); D.mkdir(parents=True, exist_ok=True); J = [j for j in J if not sys.argv[1:] or j[0] in sys.argv[1:]]          # names of single pictures may be given
    with ProcessPoolExecutor(6) as ex: print("wireframes:", *ex.map(job, J))
