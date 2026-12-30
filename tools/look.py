"""Magnifier, any number of places at once:
python3 look.py out.png 'eye x,y,z;target x,y,z;field of view' ...                         finished files with textures, transport
python3 look.py --cas mil_ahe_mi4_mixed out.png 'eye;target;field of view' ...             the same for an armed version, with its racks and weapons
python3 look.py --pit out.png 'eye;target;field of view' ...                               the pilots' own cockpit
python3 look.py --split out.png 'eye;target;field of view' ...                             every place four times: whole, colour alone, relief alone, corner normals alone. A stain is in one of the three, and this shows in which
python3 look.py --back out.png LEVEL 'centre x,y,z;half size;view direction x,y,z' ...     clay straight from model.py: back faces (holes in game) are red, and the names of the parts that show them are printed
python3 look.py --who hull 'eye;target;field of view' x,y [x,y ...]                        names: which parts lie under these pixels of such a picture, nearest first, with the distance and whether the front or the back is seen. Instead of hull: s5, at, mx, af (with these racks), pit, cabin
A dark dashed line at a joint is nearly always a real gap or step. Look at it with --back before calling it a rendering artefact."""
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw

num = lambda s: [float(x) for x in s.split(",")]


def parts(level):
    """The machine as the build makes it, group by group: (material, name of the part, triangles)."""
    import model as M
    from bake import OFF
    from meshlib import Charts, stitch, thin
    m = M.outside(Charts(), level)
    if level == 0: M.buried(m)
    stitch(m)
    if level == M.LAST: thin(m, M.FEW[0], M.LEGS)
    o = [(g[4], g[3], (g[0] + np.asarray(OFF.get(g[5] if g[5] < 100 else 0, (0, 0, 0)), float))[g[2]]) for g in m.g]
    return o + [(g[4], g[3], (g[0] + at)[g[2]]) for f, at in ((M.mainrotor, M.HUB), (M.tailrotor, M.TAIL)) for g in f(Charts(), min(int(round(level)), 2)).g]


def back(a):
    from meshlib import raster, norm, A
    c, size, d = a; W = 520; d = norm(A(*d)); r = norm(np.cross(A(0, 1, 0), d)) if abs(d[1]) < .9999 else A(1, 0, 0); u = np.cross(d, r); c = A(*c); Z = np.full((2, W, W), 1e30); I = np.zeros((W, W, 3)); K = np.full((W, W), -1)
    for i, (mat, name, T) in enumerate(PARTS):
        if mat == "glass": continue
        q = T - c; x, y, z = q @ r, q @ u, q @ d; b = (x.min(1) < size) & (x.max(1) > -size) & (y.min(1) < size) & (y.max(1) > -size); T, x, y, z = T[b], x[b], y[b], z[b]
        if not len(T): continue
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); f = n @ -d > 0; sc = np.stack([W / 2 + x * W / size, W / 2 - y * W / size, z], 2); sh = np.clip(norm(n) @ norm(-d + .5 * u + .3 * r), 0, 1)
        for j, w in ((0, f), (1, ~f)):
            if not w.any(): continue
            t, _, zz = raster(sc[w], W, W); g = (t >= 0) & (zz < Z[j]); Z[j] = np.where(g, zz, Z[j])
            if j == 0: I[g] = (70 + 170 * sh[w][t[g]])[:, None]
            else: K[g] = i
    bad = (Z[1] < 1e29) & (Z[1] < Z[0] - .006); I[bad] = (255, 40, 40); return I.astype(np.uint8), Counter(PARTS[k][1] for k in K[bad]).most_common(4)


def split(a):
    """One place, and what of it comes from the colour, from the normal map and from the normals of the corners."""
    import cas_check as CC, show, tour
    e, t, f = a; col, nm = CC.TX["ext"]; grey = np.full_like(col, 150); grey[..., 3] = col[..., 3]; I = []
    for n, x in (("whole", (col, nm)), ("colour", (col, None)), ("relief", (grey, nm)), ("corner normals", (grey, None))): show.MIPS.clear(); im = show.view(tour.scene(), tuple(num(e)), tuple(num(t)), 900, 640, fov=float(f), tex={**CC.TX, "ext": x}); ImageDraw.Draw(im).text((8, 6), n, fill="yellow"); I.append(np.asarray(im))
    return np.concatenate(I, 1)


def armed(a):
    import cas_check as CC, show
    k, i, (e, t, f) = a; im = show.view(CC.whole(k), tuple(num(e)), tuple(num(t)), 900, 640, fov=float(f), tex=CC.TX); ImageDraw.Draw(im).text((8, 6), str(i), fill="yellow"); return np.asarray(im)


def inside(a):
    import headview
    i, (e, t, f) = a; im = Image.fromarray(headview.job(("", num(e), num(t), float(f), False, 900, 640, None))); ImageDraw.Draw(im).text((8, 6), str(i), fill="yellow"); return np.asarray(im)



def who(kind, eye, at, fov, px, W=900, H=640):
    """The parts on the line of sight through a pixel, nearest first: (metres, name, front or back)."""
    import cas, model as M
    from bake import OFF
    from meshlib import Charts, norm, A
    G = parts(0) if kind not in ("pit", "cabin") else [(g[4], g[3], (g[0] + np.asarray(OFF.get(g[5], (0, 0, 0)), float))[g[2]]) for g in M.inside(Charts(), int(kind == "cabin")).g]
    if kind in ("s5", "at", "mx", "af"): G += [(g[4], g[3], g[0][g[2]]) for g in cas.racks(Charts(), {"s5": cas.S5, "at": cas.AT, "mx": cas.MX, "af": cas.AF}[kind], 0).g]
    T = np.concatenate([t for _, _, t in G]); I = np.concatenate([np.full(len(t), i) for i, (_, _, t) in enumerate(G)]); eye, at = A(*eye), A(*at); f = norm(at - eye); r = norm(np.cross(A(0, 1, 0), f)); u = np.cross(f, r); s = H / 2 / np.tan(np.radians(fov / 2)); a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; o = []
    for x, y in px:
        d = norm(f + r * (x + .5 - W / 2) / s - u * (y + .5 - H / 2) / s); p = np.cross(d, b); e = np.einsum("ij,ij->i", a, p); e = np.where(abs(e) < 1e-14, 1e-14, e); q = eye - T[:, 0]; h = np.einsum("ij,ij->i", q, p) / e; c = np.cross(q, a); v = c @ d / e; t = np.einsum("ij,ij->i", b, c) / e; k = np.nonzero((h >= 0) & (v >= 0) & (h + v <= 1) & (t > 1e-4))[0]; k = k[np.argsort(t[k])]
        o.append([(float(t[j]), G[I[j]][1], "front" if np.cross(a[j], b[j]) @ d < 0 else "back") for j in k])
    return o


if __name__ == "__main__":
    import tour
    if sys.argv[1] == "--who":
        e, t, f = sys.argv[3].split(";"); px = [num(q) for q in sys.argv[4:]]
        for q, h in zip(px, who(sys.argv[2], num(e), num(t), float(f), px)): print("%d,%d:" % tuple(q), ", ".join("%s %.3f %s" % (n, d, b) for d, n, b in h[:9]) or "sky")
        sys.exit()
    a = sys.argv[1:]; mode = a.pop(0)[2:] if a[0].startswith("--") else ""; key = a.pop(0) if mode == "cas" else None; out = a.pop(0); l = float(a.pop(0)) if mode == "back" else 0; Q = [q.split(";") for q in a]; pool = lambda n: ProcessPoolExecutor(n, mp_context=get_context("fork"))
    if mode == "back":
        PARTS = parts(int(l) if l == int(l) else l); J = [(num(c), float(s), num(d)) for c, s, d in Q]
        with pool(8) as ex: R = list(ex.map(back, J))
        for q, (_, n) in zip(a, R): print(q, "| back faces of", n or "none")
        im = tour.sheet([r[0] for r in R], min(4, len(R)))
    elif mode == "pit":
        with pool(6) as ex: im = tour.sheet(ex.map(inside, enumerate(Q)))
    elif mode in ("cas", "split"):
        import cas_check as CC, ubt_check as U
        U.setup(); CC.setup(); CC.TX.update({k: U.TX[k] for k in ("ubt", "sight")})
        with pool(6) as ex: im = tour.sheet(ex.map(split, Q), 1) if mode == "split" else tour.sheet(ex.map(armed, [(key, i, q) for i, q in enumerate(Q)]))
    else: im = tour.sheet(tour.shots([(num(e), num(t), str(i), float(f)) for i, (e, t, f) in enumerate(Q)]))
    im.save(out)
