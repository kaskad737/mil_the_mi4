"""Gaps and open ends in the finished files: where you can see through or see back faces. python3 mil_the_mi4/tools/holes.py"""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image
import conf, cull, model as M, preview as V
from meshlib import raster, norm, A
from show import near


def look(soup, eye, at, W=600, H=450, fov=75, inside=False):
    """0 - background, 1 - front face, 2 - back face (as in game: a back face is invisible and shows what is behind it)."""
    eye, at = A(*eye), A(*at); f = norm(at - eye); r = norm(np.cross(A(0, 1, 0), f)) if abs(f[1]) < .99 else A(1, 0, 0); u = np.cross(f, r); s = H / 2 / np.tan(np.radians(fov / 2))
    Z = np.full((2, H, W), 1e30)
    for k, P, N, UV in soup:
        P, _, _ = near(P, N, UV, eye, f)
        if not len(P): continue
        d = P - eye; fr = (np.einsum("ij,ij->i", np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), -d[:, 0]) > 0) | (k == "glass")
        c = np.maximum(d @ f, .01); sc = np.stack([W / 2 + s * (d @ r) / c, H / 2 - s * (d @ u) / c, -1 / c], 2)
        for j, q in ((0, fr), (1, ~fr)):
            if q.any(): i, _, z = raster(sc[q], W, H); Z[j] = np.where((i >= 0) & (z < Z[j]), z, Z[j])
    o = np.where(Z[0] < 1e29, 1, 0); back = (Z[1] < 1e29) & (1 / -Z[1] < 1 / -np.where(Z[0] < 1e29, Z[0], -1e-9) - .012); o[back & (Z[0] > 1e29) if inside else back] = 2; return o


def pilot(a):
    """From one head position: pixels where the first thing behind or beside the glass is a back face, a gap in game. Only the glazing frame and the instrument panel are judged. -> (pixels, worst triangle centres, sky: pixels where the sky shows and not through the glass, all around, and the direction of one of them)"""
    soup, eye = a; G = np.concatenate([x[1] for x in soup if x[0] == "glass"]); sky = []; P = np.concatenate([x[1] for x in soup if x[0] != "glass"]); N = np.zeros_like(P); I = np.repeat(np.arange(len(P), dtype=float)[:, None, None], 3, 1).repeat(2, 2); eye = A(*eye); o = []
    fr = np.einsum("ij,ij->i", np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), eye - P[:, 0]) > 0; c = P.mean(1); zone = np.where((c[:, 2] > 1.5) & (np.abs(c[:, 0]) < .86) & (c[:, 1] > .9))[0]
    for n, f in enumerate(((0, -.35, 1), (.9, -.35, .5), (-.9, -.35, .5), (1, -.3, -.4), (-1, -.3, -.4), (0, 0, -1), (0, 1, .3), (0, -1, .3))):
        f = norm(A(*f)); r = norm(np.cross(A(0, 1, 0), f)); u = np.cross(f, r); W, H = 900, 700; s = H / 2 / np.tan(np.radians(35)); Z = []
        for q in (fr, ~fr):
            T, _, k = near(P[q], N[q], I[q], eye, f); d = T - eye; c = np.maximum(d @ f, .01); i, _, z = raster(np.stack([W / 2 + s * (d @ r) / c, H / 2 - s * (d @ u) / c, -1 / c], 2), W, H); Z.append((np.where(i >= 0, -1 / z, 1e9), np.round(k[:, 0, 0]).astype(int)[np.maximum(i, 0)]))
        T, _, _ = near(G, np.zeros_like(G), np.zeros_like(G)[..., :2], eye, f); d = T - eye; c = np.maximum(d @ f, .01); i = raster(np.stack([W / 2 + s * (d @ r) / c, H / 2 - s * (d @ u) / c, -1 / c], 2), W, H)[0] if len(T) else np.full((H, W), -1); y, x = np.nonzero((Z[0][0] > 1e8) & (i < 0)); sky.append((len(x), [round(float(q), 2) for q in norm(f + r * (x[0] - W / 2) / s - u * (y[0] - H / 2) / s)] if len(x) else None))
        if n > 4: continue
        # a gap: the back face is nearest and what shows instead of it is the open air or something far behind
        g = (Z[1][0] < 1e8) & (Z[0][0] - Z[1][0] > .10) & np.isin(Z[1][1], zone); o.append(Z[1][1][g])
    o = np.concatenate(o); i, n = np.unique(o, return_counts=True); return len(o), [(int(n[j]), np.round(P[i[j]].mean(0), 2).tolist()) for j in np.argsort(-n)[:6]], (sum(q[0] for q in sky), max(sky, key=lambda q: q[0])[1])


def job(a): return a[0], look(*a[1:], inside=not a[0].startswith('outside'))


if __name__ == "__main__":
    b, r, t, *_ = V.scene(); g1 = {l: V.soup(b, 1, l, V.OFF) for l in (0, 1, 2)}; hub = V.soup(r, 0, 0, at=M.HUB) + V.soup(t, 0, 0, at=M.TAIL); J = []
    q = [(-1.25, -1.6, -.4), (-1.25, 1.2, -.4), (-1.25, 1.2, -9.), (-1.25, -1.6, -9.)]; w = [(-1.25, -1.6, -.4), (-1.25, -1.6, -9.), (-.7, -1.6, -9.), (-.7, -1.6, -.4)]     # plate behind the open door: the door is not a gap
    door = [("glass", np.array([[p[0], p[1], p[2]] for p in (q, w)] + [[p[0], p[2], p[3]] for p in (q, w)], float), np.zeros((4, 3, 3)), np.zeros((4, 3, 2)))]
    for n, geo, e, cab in (("pilot", 0, conf.EYE, 0), ("co-pilot", 0, (.47, 1.69, 1.07), 0), ("passenger L", 1, V.px(1), 1), ("passenger R", 1, V.px(6), 1), ("at the door", 1, V.DOOR, 1)):
        s = V.soup(b, 0, conf.PIT, V.OFF) if geo == 0 else V.soup(b, 0, conf.CABIN, V.OFF) + door
        for y in range(0, 360, 45):
            for p in (-50, 0, 50): a, q = np.radians(y), np.radians(p); J.append((f"{n} {y} {p}", s, e, tuple(A(*e) + [np.sin(a) * np.cos(q), np.sin(q), np.cos(a) * np.cos(q)])))
    for l in (0, 1, 2):
        for y in range(0, 360, 30):
            for h in (-1.6, 0.55, 5): a = np.radians(y); J.append((f"outside{l} {y} {h}", g1[l] + hub, (8.5 * np.sin(a), h, 8.5 * np.cos(a) - 1), (0, 0, -.6)))
    out = {}
    with ProcessPoolExecutor(6) as ex:
        for n, o in ex.map(job, J, chunksize=4): out[n] = o
    for grp in ("pilot", "co-pilot", "passenger L", "passenger R", "at the door", "outside0", "outside1", "outside2"):
        q = {n: ((o != 1).sum() if not n.startswith("outside") else 0, (o == 2).sum() if n.startswith("outside") else 0) for n, o in out.items() if n.startswith(grp)}
        print(grp, "| see-through:", sum(v[0] for v in q.values()), "| back faces:", sum(v[1] for v in q.values()), "| worst:", sorted(((int(sum(v)), n) for n, v in q.items()), reverse=True)[:3])
    s = V.soup(b, 0, conf.PIT, V.OFF); hd = [tuple(e) for e in cull.EYES] + [tuple(p) for p in cull.heads()]
    with ProcessPoolExecutor(8) as ex: w = list(ex.map(pilot, [(s, e) for e in hd]))
    k = max(range(len(w)), key=lambda i: w[i][0]); print("frame and panel, back faces behind the glass | from the seats:", [x[0] for x in w[:2]], "| head positions:", len(hd), "| worst:", w[k][0], np.round(hd[k], 2).tolist(), w[k][1][:3])
    k = max(range(len(w)), key=lambda i: w[i][2][0]); print("sky past the glass, all around | from the seats:", [x[2][0] for x in w[:2]], "| head positions with a slit:", sum(x[2][0] > 0 for x in w), "| worst:", w[k][2][0], np.round(hd[k], 2).tolist(), "towards", w[k][2][1])
    np.savez_compressed(V.R.parent / "work/holes.npz", **{n.replace(" ", "_"): o.astype(np.uint8) for n, o in out.items()})
