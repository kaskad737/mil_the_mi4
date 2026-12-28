"""The gondola gun: does it stay inside the walls, what does it hit, what does the gunner see. python3 mil_the_mi4/tools/ubt_check.py. From the finished files, not an in-game view."""
import zipfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
from bf2map import staticmesh as S, dds
import cas, cas_check as CC, conf, model as M, preview as PV
from prims import rot
from show import view

Y0, P0, P1 = conf.YAW, *conf.PITCH; U = np.array(M.UBT); OFF = np.array([conf.BORE[0], -conf.BORE[1], conf.SET]); EYE = np.array([conf.RING[0] + conf.BORE[0], conf.RING[1] - conf.BORE[1], conf.BACK + conf.SET]); L = "weapons/stationary/berezin_ubt/"


def setup():
    global GUN, TX
    CC.setup(); W = CC.W; m = S.parse(W.read(L + "meshes/berezin_ubt.bundledmesh"), bundled=True); GUN = [PV.soup(m, 1, l) for l in range(3)]; d = cas.ROOT / "work/castex"; T = []
    for n in ("berezin_c.dds", "berezin_b.dds"): f = d / n; f.write_bytes(W.read(L + "textures/" + n)) if not f.exists() else None; T.append(dds.read(f).astype(float))
    TX = dict(CC.TX); TX["ubt"] = tuple(T)


def R(yaw, pit): return rot("y", yaw) @ rot("x", pit)


def gun(yaw=0, pit=0, l=0): r = R(yaw, pit); return [("ubt", (P + OFF) @ r.T + U, N @ r.T, uv) for _, P, N, uv in GUN[l]]


def hit(T, o, f):
    """Distance along the ray to the first triangle, front faces only when looking (cull)."""
    a = T[:, 0]; e1, e2 = T[:, 1] - a, T[:, 2] - a; h = np.cross(f, e2); det = np.einsum("ij,ij->i", e1, h); det = np.where(abs(det) < 1e-12, 1e-12, det); t0 = o - a; q = np.cross(t0, e1); u = np.einsum("ij,ij->i", t0, h) / det; w = q @ f / det; t = np.einsum("ij,ij->i", e2, q) / det; ok = (u >= 0) & (w >= 0) & (u + w <= 1) & (t > .02); return t[ok].min() if ok.any() else 99


def aim(yaw, pit): r = R(yaw, pit); f = r @ [0, 0, 1]; return U + f * (.53 + conf.SET), f


def fire(a):
    k, y, p = a; s = CC.whole(k) if k else PV.soup(CC.SC[0], 1, 0, CC.OFF); T = np.concatenate([q[1] for q in s if q[0] != "ubt"]); o, f = aim(y, p); n = np.cross(f, [0, 1, 0]); n /= np.linalg.norm(n); m = np.cross(n, f)
    return k, y, p, min(hit(T, o + n * a_ + m * b_, f) for a_, b_ in ((0, 0), (.03, 0), (-.03, 0), (0, .03), (0, -.03)))


def inside():
    """Gun points that come out through the gondola walls behind the front pane."""
    st = np.array([(2.24, -.84, .30), (2.20, -1.02, .32), (2.12, -1.20, .335), (2.00, -1.295, .345), (1.80, -1.315, .355), (1.10, -1.30, .365)])[::-1]; G = np.concatenate([q[1] for q in GUN[0]]).reshape(-1, 3); worst = (0, 0, 0)
    for y in range(-Y0, Y0 + 1, 5):
        for p in range(P0, P1 + 1, 5):
            Q = (G + OFF) @ R(y, p).T + U; Q = Q[(G[:, 2] < .02) & (Q[:, 1] < -.80)]; b, w = np.interp(Q[:, 2], st[:, 0], st[:, 1]), np.interp(Q[:, 2], st[:, 0], st[:, 2]); o = np.maximum(np.maximum(b - Q[:, 1], abs(Q[:, 0]) - w), Q[:, 2] - np.interp(Q[:, 1], (-1.295, -1.20, -1.02, -.84), (2.00, 2.12, 2.20, 2.24))); worst = max(worst, (round(float(o.max()), 3), y, p)) if len(o) else worst
    return worst


def shot(a):
    n, k, y, p, eye, at, w, h, kw = a; s = ([q for q in CC.whole(k) if q[0] != "ubt"] if k else PV.soup(CC.SC[0], 1, 0, CC.OFF) + PV.soup(CC.SC[1], 0, 0, at=M.HUB)) + gun(y, p)
    if eye is None: r = R(y, p); eye = U + r @ EYE; at = eye + r @ [0, 0, 1]
    return n, view(s, tuple(eye), tuple(at), w, h, tex=TX, **kw)


g = dict(fov=63)
J = [("1_side", None, 0, 0, (-3.2, -.9, 4.6), (-.1, -.95, 1.7), 800, 480, {}), ("2_low", None, 25, 30, (1.6, -1.6, 4.6), (0, -.95, 1.9), 800, 480, {}), ("3_front", None, -20, 15, (-1.1, -1.0, 4.2), (0, -.95, 1.9), 800, 480, {}), ("4_all", None, 0, 10, (-7.5, .6, 8.5), (0, .2, -.6), 800, 480, dict(fov=40)),
     ("5_eye0", None, 0, 0, None, None, 800, 480, g), ("6_eyedown", None, -20, 25, None, None, 800, 480, g), ("7_eyeright", None, 30, 5, None, None, 800, 480, g), ("8_eye9m14", cas.AT, 0, -4, None, None, 800, 480, g)]

if __name__ == "__main__":
    setup(); bad = []; w = inside(); print("пулемёт выходит за стенки гондолы, м:", w); bad += ["стенки"] if w[0] > .02 else []; D = cas.ROOT / "mil_the_mi4/preview/ubt"; D.mkdir(parents=True, exist_ok=True)
    Q = [(k, y, p) for k in (None, cas.AT) for y in range(-Y0, Y0 + 1, 5) for p in [P0] + list(range(0, P1 + 1, 5))] + [(cas.AF, y, p) for y in (-Y0, 0, Y0) for p in (P0, 0, 25, P1)]
    with ProcessPoolExecutor(6) as ex:
        F = ex.map(fire, Q, chunksize=8); I = ex.map(shot, J); own = [(k, y, p, round(float(d), 2)) for k, y, p, d in F if d < 50]; print("направлений", len(Q), "попадает в себя:", len(own), own[:30]); im = [i for _, i in I]
    im = [np.asarray(i).clip(0, 255).astype(np.uint8) for i in im]; Image.fromarray(np.concatenate([np.concatenate(im[i:i + 2], 1) for i in range(0, 8, 2)])).save(D / "ubt.png"); print("ИТОГ УБТ:", bad + (["стреляет в себя"] if own else []) or "чисто")
