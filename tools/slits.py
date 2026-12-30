"""Thin gaps and open ends, from close by: a walk around every part of the hull and of the racks. Where the first thing behind a pixel is a back face, the game draws nothing and the sky or the ground shows there.
holes.py looks at the whole machine from 8 m, and a gap of a few millimetres is less than a pixel there. Here every part fills the picture, and the parts on both sides of a gap are printed with the camera: give it to look.py.
Then the same from inside: what the pilots and the passengers see from their seats and wherever their heads can move.
python3 mil_the_mi4/tools/slits.py [--all] [--picture=file.png] [part,part]          --all: the harmless places too; --picture: every place that was found, close up, the gaps red"""
import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
import cas, conf, cull, look, model as M, uvmatch as UM
from bake import OFF
from bf2map import staticmesh
from everypart import DIRS, piece
from meshlib import Charts, raster, norm, A

W, H, FOV, NEAR, DEEP, FEW = 900, 700, 30, .12, .06, 40          # picture; an eye nearer than this to a surface has no place there; what shows in the gap must lie this far behind; fewer pixels are no gap, and a pixel of a thin line counts for a third
HARMLESS = {"pring": "outer ring of a porthole, seen from inside through the hole it frames", "rack dring": "the same on the shut door", "bar": "strap over a post, seen through the glass from behind", "baredge": "the same on the rear post", "sillbar": "band under the panes, seen through the glass from behind", "wiperm": "motor of the wiper, seen through the glass from behind", "roofin": "upper side of the lining, half a millimetre under the rim of the glass"}
S = H / 2 / np.tan(np.radians(FOV / 2)); FREE = ("blade", "tblade", "ttip")


def frame(f): x = norm(np.cross(A(0, 1, 0), f)); return x, np.cross(f, x)


def clip(T, k, eye, f, zn=.02):
    """Triangles in front of the eye; those that reach behind it are cut there: dropped as a whole they left holes that are not in the model. -> triangles, their numbers"""
    z = (T - eye) @ f; n = (z > zn).sum(1); o, m = [T[n == 3]], [k[n == 3]]
    for i in np.flatnonzero((n == 1) | (n == 2)):
        r = []
        for a in range(3):
            b = (a + 1) % 3
            if z[i, a] > zn: r.append(T[i, a])
            if (z[i, a] > zn) != (z[i, b] > zn): r.append(T[i, a] + (zn - z[i, a]) / (z[i, b] - z[i, a]) * (T[i, b] - T[i, a]))
        for j in range(1, len(r) - 1): o.append(np.array([r[0], r[j], r[j + 1]])[None]); m.append(k[i:i + 1])
    return np.concatenate(o), np.concatenate(m)


def cast(T, eye, f, w=W, h=H, s=S):
    """Number of the nearest triangle and its distance for every pixel."""
    x, y = frame(f); q = T - eye; z = np.maximum(q @ f, 1e-3); i, _, d = raster(np.stack([w / 2 + s * (q @ x) / z, h / 2 - s * (q @ y) / z, -1 / z], 2), w, h); return i, np.where(i >= 0, -1 / np.where(d < 0, d, -1), 1e9)


def outside(e):
    """The eye is in the open air: rays that lead away from the machine meet nothing, glass included."""
    a = norm(A(e[0], e[1] - .3, 0)); n = 0
    for d in (a, norm(a + A(0, 0, .8)), norm(a - A(0, 0, .8)), A(0, 0, 1), A(0, 0, -1)):
        p, q, r = SHELL[:, 0], SHELL[:, 1] - SHELL[:, 0], SHELL[:, 2] - SHELL[:, 0]; h = np.cross(d, r); k = np.einsum("ij,ij->i", q, h); ok = abs(k) > 1e-12; k = np.where(ok, k, 1); w = e - p; u = np.einsum("ij,ij->i", w, h) / k; g = np.cross(w, q); v = g @ d / k; t = np.einsum("ij,ij->i", r, g) / k; n += not (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).any()
    return n >= 2


def around(a):
    """All gaps seen while walking around one part: [(part whose back shows, parts beside it, pixels, camera)]"""
    name, side = a; x = TRI[..., 0].mean(1); t = TRI[(NAME == name) & ((x < .03) if side < 0 else (x > -.03))]
    if not len(t): return []
    t = piece(t); p = t.reshape(-1, 3); lo, hi = p.min(0), p.max(0); size = np.linalg.norm(hi - lo) / 2; r = np.clip(size, .07, .75); ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); m = t.mean(1); C = [(lo + hi) / 2]
    if size > .75:          # a long part: several places along it
        C = [m[ar.argmax()]]
        for _ in range(min(7, int(size / .6))): C.append(m[np.min([np.linalg.norm(m - c, axis=1) for c in C], 0).argmax()])
    o = []
    for c in C:
        V = []
        for d in DIRS: e = c + d * r * 1.15 / np.tan(np.radians(FOV / 2)); fr = np.einsum("ij,ij->i", NRM, e - TRI[:, 0]) > 0; T, k = clip(TRI[fr], np.flatnonzero(fr), e, -d); i, _ = cast(T, e, -d, 104, 80, 40 / np.tan(np.radians(FOV / 2))); V.append(((NAME[k[i[i >= 0]]] == name).sum(), tuple(e), d))
        for v, e, d in sorted(V, key=lambda v: -v[0])[:5]:
            e, f = A(*e), -d
            if v < 4 or not outside(e): continue
            fr = np.einsum("ij,ij->i", NRM, e - TRI[:, 0]) > 0; (T0, k0), (T1, k1) = (clip(TRI[q], np.flatnonzero(q), e, f) for q in (fr, ~fr)); (I0, Z0), (I1, Z1) = cast(T0, e, f), cast(T1, e, f); back = Z1 < Z0 - DEEP; beside = lambda a, b: np.roll(Z0, (a, b), (0, 1)) < Z1 + DEEP; wide = back & (sum(np.roll(back, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)) > 5); back &= wide | np.any([beside(a, b) & beside(-a, -b) for a, b in ((2, 0), (0, 2), (2, 2), (2, -2))], 0)          # an open end is an area, a slit has a near surface on both sides; single pixels along an outline are rounding
            if min(Z0.min(), Z1.min()) < NEAR or back.mean() > .02: continue          # squeezed between two parts, or inside after all
            D = defaultdict(list); x, y = frame(f)
            for j, i in zip(*np.nonzero(back)):
                w = I0[max(j - 4, 0):j + 5:2, max(i - 4, 0):i + 5:2]; z = Z0[max(j - 4, 0):j + 5:2, max(i - 4, 0):i + 5:2]; b = back[max(j - 4, 0):j + 5:2, max(i - 4, 0):i + 5:2]; D[NAME[k1[I1[j, i]]]].append((i, j, set(NAME[k0[w[(w >= 0) & ~b & (z < Z1[j, i] + .05)]]])))
            for n, L in D.items():
                if sum(1 if wide[j, i] else .33 for i, j, _ in L) >= FEW: i, j, _ = L[len(L) // 2]; g = e + norm(f * S + x * (i - W / 2) - y * (j - H / 2)); q = lambda v: ",".join(f"{a:.3f}" for a in v); o.append((n, sorted(set().union(*(l[2] for l in L)))[:4], len(L), f"{q(e)};{q(g)};5"))
    return o


def close(a):
    """Picture of one gap: parts in colours of their own, what the game does not draw in red."""
    text, cam = a; e, g, _ = cam.split(";"); e, g = (A(*map(float, q.split(","))) for q in (e, g)); f = norm(g - e); w, h = 440, 330; fr = np.einsum("ij,ij->i", NRM, e - TRI[:, 0]) > 0; (T0, k0), (T1, k1) = (clip(TRI[q], np.flatnonzero(q), e, f) for q in (fr, ~fr)); s = h / 2 / np.tan(np.radians(6)); (I0, Z0), (I1, Z1) = cast(T0, e, f, w, h, s), cast(T1, e, f, w, h, s)
    k = k0[np.maximum(I0, 0)]; q = np.unique(NAME, return_inverse=True)[1]; c = np.random.default_rng(5).uniform(.25, .85, (q.max() + 1, 3))[q[k]] * (.45 + .55 * np.abs(norm(NRM[k]) @ norm(A(.4, .8, .45))))[..., None] * 255; im = np.where((I0 >= 0)[..., None], c, A(190, 215, 245)); im[Z1 < Z0 - DEEP] = (255, 0, 0)
    im = Image.fromarray(im.clip(0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); d.ellipse([w / 2 - 16, h / 2 - 16, w / 2 + 16, h / 2 + 16], outline="yellow"); d.text((4, 2), text, fill="yellow", stroke_width=2, stroke_fill="black"); return np.asarray(im)


def scene(k):
    """Triangles, their parts and normals: the hull with its rotors, or with the racks of a weapon set, whose parts alone are looked at then."""
    P = look.parts(0); shell = np.concatenate([p[2] for p in P if not p[1].startswith(FREE)]); P = [p for p in P if p[0] != "glass"]; X = [(g[4], "rack " + g[3], np.asarray(g[0], float)[g[2]]) for g in cas.racks(Charts(), k, 0).g if g[4] != "glass"] if k else []
    T = np.concatenate([p[2] for p in P + X]); n = np.concatenate([np.full(len(p[2]), p[1].split("@")[0], object) for p in P + X]).astype(str); return T, n, np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), shell, sorted({p[1].split("@")[0] for p in X or P})


def room(lod):
    """What the crew sees inside, from the finished file: triangles, their parts, normals. lod: the pilots' cockpit or the cabin."""
    f = next(UM.OBJ.rglob("mil_the_mi4.bundledmesh")); m = staticmesh.parse(f.read_bytes(), bundled=True); v = m.vertices.reshape(-1, m.stride // 4); I = np.asarray(m.indices); z = np.load(UM.UV / f"who/{f.stem}.npz"); who = z["names"][z["ix"]].astype(str)
    i = np.concatenate([(I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3) for a in m.geoms[0][lod].materials]); n = np.array([q.split("@")[0] for q in who[i[:, 0]]]); i, n = i[n != "_glass"], n[n != "_glass"]; part = v[:, 6].copy().view(np.uint32)[i] & 255          # every corner by its own part: the tubes of the gear stretch between two
    T = v[i][..., :3].astype(float) + np.array([OFF.get(int(q), (0, 0, 0)) for q in range(256)], float)[part]; return T, n, np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])


def head(e):
    """From one position of a head all round: places where the nearest face shows its back, as in the open end of a pipe or on a belt made of a single sheet. The game does not draw it, and what lies 2 cm or more behind shows there."""
    e = A(*e); fr = np.einsum("ij,ij->i", NRM, e - TRI[:, 0]) > 0; o = []
    for p in (-50, 0, 50):
        for y in range(0, 360, 60 if p == 0 else 72):
            p_, y_ = np.radians(p), np.radians(y); f = A(np.cos(p_) * np.sin(y_), np.sin(p_), np.cos(p_) * np.cos(y_)); (T0, k0), (T1, k1) = (clip(TRI[q], np.flatnonzero(q), e, f, .05) for q in (fr, ~fr))
            if not len(T1) or not len(T0): continue
            s = H / 2 / np.tan(np.radians(35)); (I0, Z0), (I1, Z1) = cast(T0, e, f, W, H, s), cast(T1, e, f, W, H, s); back = Z1 < Z0 - .02
            if min(Z0.min(), Z1.min()) < NEAR: continue          # the head is inside a cushion or against a panel
            back &= sum(np.roll(back, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)) > 5; x, u = frame(f)
            for n in np.unique(NAME[k1[I1[back]]]):
                j, i = np.nonzero(back & (NAME[k1[np.maximum(I1, 0)]] == n)); c = len(j) // 2; g = e + norm(f * s + x * (i[c] - W / 2) - u * (j[c] - H / 2)); q = lambda v: ",".join(f"{a:.3f}" for a in v); at = e + (f + (x * (i[c] - W / 2) - u * (j[c] - H / 2)) / s) * Z1[j[c], i[c]]
                if n == "body" and any(np.hypot(at[2] - z, at[1] - y) < .26 for z, y in (M.PORT if at[0] < 0 else M.PORT_R)): continue          # a porthole: far away the outer skin has no hole there, and from inside it is not drawn
                o.append((n, len(j), f"{q(e)};{q(g)};12"))
    return o


if __name__ == "__main__":
    a = sys.argv[1:]; every = "--all" in a; file = next((q[10:] for q in a if q.startswith("--picture=")), None); I = []; only = next((q.split(",") for q in a if not q.startswith("--")), None); bad = n = 0
    for k, title in ((None, "hull and rotors"), (cas.MX, "racks with pods and missiles"), (cas.AF, "racks of the April Fools version")):
        TRI, NAME, NRM, SHELL, N = scene(k); J = [(q, s) for q in N for s in (-1, 1) if not only or q in only]; B = {}
        with ProcessPoolExecutor(11) as ex: R = [q for w in ex.map(around, J, chunksize=2) for q in w]
        for part, beside, px, cam in R:
            if px > B.get(part, (0,))[0]: B[part] = (px, beside, cam)
        L = [(v, p) for p, v in B.items() if every or p not in HARMLESS]; bad += sum(p not in HARMLESS for p in B); n += len(N); print(f"{title}: {len(N)} parts, gaps: {len(L)}")
        for (px, beside, cam), p in sorted(L, reverse=True, key=lambda q: q[0][0]): print(f"  {px} pixels: the back of {p}, beside {' + '.join(beside) or '-'} | '{cam}'" + (" | harmless: " + HARMLESS[p] if p in HARMLESS else ""))
        if file and L:
            with ProcessPoolExecutor(8) as ex: I += list(ex.map(close, [(f"{px} back of {p} | {' + '.join(b)}"[:70], cam) for (px, b, cam), p in sorted(L, reverse=True, key=lambda q: q[0][0])]))
    for lod, title, E in ((conf.PIT, "the pilots' cockpit, seen by the pilots", cull.heads()), (conf.CABIN, "cabin, seen from its seats", [(x + s, conf.PAXY + y, z) for x, z in conf.PAX for s, y in ((0, .1), (-np.sign(x) * .25, .1), (0, .35))])):
        if only: break
        TRI, NAME, NRM = room(lod); B = {}
        with ProcessPoolExecutor(11) as ex:
            for part, px, cam in (q for w in ex.map(head, E) for q in w):
                if px > max(B.get(part, (0,))[0], 11): B[part] = (px, cam)
        bad += len(B); k = len(set(NAME)); n += k; print(f"{title}: {k} parts, {len(E)} positions of the head, gaps: {len(B)}"); [print(f"  {px} pixels: the back of {p} | '{cam}'") for p, (px, cam) in sorted(B.items(), key=lambda q: -q[1][0])]
    if I: I += [np.zeros_like(I[0])] * (-len(I) % 5); Image.fromarray(np.concatenate([np.concatenate(I[i:i + 5], 1) for i in range(0, len(I), 5)])).save(file); print(file)
    print("SLITS |", n, "parts | RESULT:", f"ERRORS: {bad}" if bad else "clean")
