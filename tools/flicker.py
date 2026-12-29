"""Surfaces that lie almost on each other, face the same way, are both seen and differ in colour. In game such places flicker, because the depth buffer cannot tell which one is in front.
The buffer has 24 bits and its step grows with the square of the distance: 1 mm at 30 m, 4 mm at 60 m, nothing to speak of inside a cockpit. So every scene is judged at the farthest distance at which its level is shown.
python3 mil_the_mi4/tools/flicker.py          finished files: outside LOD0 and LOD1, the pilots' cockpit, the cabin, the weapon racks with the shut door on the hull"""
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import product
import numpy as np
import cas, conf, preview as V
from bf2map import dds
from meshlib import raster, norm, A

CELL, COLOUR, PIXELS = .2, 25, 2.          # metres, steps of 255, largest place allowed in pixels of a 1080-line screen
step = lambda d: max(d * d / (.05 * 2 ** 24), 2e-5)          # step of the depth buffer at d metres, near plane 5 cm
pixel = lambda d: (200 * d * np.tan(np.radians(27)) / 1080) ** 2          # cm2 behind one pixel


def views(outside):
    """Eyes: (place, target, focal length in pixels, picture size)."""
    if outside: return [((7 * np.sin(q), h, 7 * np.cos(q) - .3), (0, .4, .2), 1500, 2000) for q in np.radians(range(0, 360, 20)) for h in (-1.5, 1., 5.)] + [((5 * np.sin(q), 2, 5 * np.cos(q) - 9), (0, 1.4, -9), 1200, 1600) for q in np.radians(range(0, 360, 45))]
    return lambda e: [(e, tuple(np.array(e) + [np.sin(a) * np.cos(p), np.sin(p), np.cos(a) * np.cos(p)]), 700, 1400) for a in np.radians(range(0, 360, 45)) for p in (-.8, 0, .8)]


def pick(t, uv): h, w = t.shape[:2]; return t[np.clip((uv[:, 1] * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]


def run(job):
    name, g, l, far, eyes, racks = (*job, None)[:6]; NEAR = step(far); X = V.D / "textures"; TX = {k: dds.read(X / f"{V.N}{s}.dds")[..., :3].astype(float) for k, s in (("ext", "_c"), ("int", "_cockpit_c"), ("pit", "_pit_c"))}; S = [q for q in V.soup(V.load(V.D / f"meshes/{V.N}.bundledmesh"), g, l, V.OFF) if q[0] != "glass"]
    if racks: f = cas.OUT / (racks if racks == cas.AF else ""); TX["rack"] = dds.read(cas.OUT / f"textures/{cas.A}_racks_c.dds")[..., :3].astype(float); S += [("rack", *q[1:]) for q in V.soup(V.load(f / f"{racks}_racks/meshes/{racks}_racks.bundledmesh"), 0, l) if q[0] != "glass"]          # a mesh of its own that hangs on the hull: it can lie on the skin as well as on itself
    T = np.concatenate([q[1] for q in S]).astype(float); U = np.concatenate([q[3] for q in S]); K = np.concatenate([[q[0]] * len(q[1]) for q in S]); own = K == "rack" if racks else np.ones(len(T), bool); c = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ar = np.linalg.norm(c, axis=1) / 2; fn = c / np.maximum(2 * ar, 1e-12)[:, None]
    I = np.repeat(np.arange(len(T)), np.minimum(np.ceil(ar / .0004).astype(int) + 1, 150)); n = np.bincount(I, minlength=len(T)); w = np.random.default_rng(0).dirichlet((1, 1, 1), len(I)); P = np.einsum("ij,ijk->ik", w, T[I]); cell = defaultdict(list)          # points on every triangle, triangles sorted into cells
    for j, (p, q) in enumerate(zip(np.floor((T.min(1) - .004) / CELL).astype(int), np.floor((T.max(1) + .004) / CELL).astype(int))):
        for x in product(*[range(p[i], q[i] + 1) for i in range(3)]): cell[x].append(j)
    u, ix = np.unique(np.floor(P / CELL).astype(int), axis=0, return_inverse=True); ix = ix.reshape(-1); H = []
    for q, s in zip(u, np.split(np.argsort(ix), np.cumsum(np.bincount(ix))[:-1])):
        J = np.array(cell[tuple(q)], int)
        for part in np.array_split(s, len(s) // 400 + 1):
            if not len(J) or not len(part): continue
            h = ((P[part][:, None] - T[J][None, :, 0]) * fn[J][None]).sum(2); a, b = np.where((h < 0) & (h > -NEAR) & ((fn[I[part]] @ fn[J].T) > .98) & (I[part][:, None] != J[None]) & (own[I[part]][:, None] | own[J][None]))
            if not len(a): continue
            t = T[J[b]]; nn = fn[J[b]]; ins = np.ones(len(a), bool)
            for e in range(3): x, y = t[:, e], t[:, (e + 1) % 3]; d = np.cross(nn, y - x); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-12; ins &= ((P[part][a] - x) * d).sum(1) > .002
            H.append(np.stack([part[a[ins]], J[b[ins]], -h[a, b][ins] * 1e6], 1))
    if not H: return name, far, 0., []
    s, j, gap = np.concatenate(H).astype(int).T; pt = P[s] + fn[j] * (gap / 1e6)[:, None]; area = ar[I[s]] / n[I[s]] * 1e4; seen = np.zeros(len(s), bool)
    for eye, at, f, W in eyes:          # is the upper surface seen?
        eye = np.array(eye, float); F = norm(np.array(at, float) - eye); r = norm(np.cross(A(0, 1, 0), F)) if abs(F[1]) < .9999 else A(1, 0, 0); up = np.cross(F, r); d = T - eye; z = d @ F; k = (np.einsum("ij,ij->i", c, eye - T[:, 0]) > 0) & (z.min(1) > .05); d, z = d[k], z[k]; zz = raster(np.stack([W / 2 + f * (d @ r) / z, W / 2 - f * (d @ up) / z, -1 / z], 2), W, W)[2]; Z = np.where(zz < 1e29, -1 / np.where(zz < 1e29, zz, -1), 1e9)
        d = pt - eye; z = d @ F; x = (W / 2 + f * (d @ r) / np.maximum(z, .01)).astype(int); y = (W / 2 - f * (d @ up) / np.maximum(z, .01)).astype(int); q = (z > .05) & (x >= 0) & (x < W) & (y >= 0) & (y < W); seen |= q & (z < Z[np.clip(y, 0, W - 1), np.clip(x, 0, W - 1)] + .006 + NEAR) & (np.einsum("ij,ij->i", fn[j], -d) > .1 * np.linalg.norm(d, axis=1))
    ua = np.einsum("ij,ijk->ik", w[s], U[I[s]]); t = T[j]; v0, v1, v2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0], pt - t[:, 0]; d00, d01, d11, d20, d21 = [(p * q).sum(1) for p, q in ((v0, v0), (v0, v1), (v1, v1), (v2, v0), (v2, v1))]; dn = d00 * d11 - d01 ** 2; bv, bw = (d11 * d20 - d01 * d21) / dn, (d00 * d21 - d01 * d20) / dn; ub = U[j][:, 0] * (1 - bv - bw)[:, None] + U[j][:, 1] * bv[:, None] + U[j][:, 2] * bw[:, None]; ca, cb = np.zeros((2, len(s), 3))
    for k in set(K): q = K[I[s]] == k; ca[q] = pick(TX[k], ua[q]); q = K[j] == k; cb[q] = pick(TX[k], ub[q])
    dif = np.abs(ca - cb).max(1); m = np.zeros(len(s), bool); m[np.unique(s, return_index=True)[1]] = 1; b = m & seen & (dif > COLOUR); G = defaultdict(list); o = []
    for i in np.where(b)[0]: G[tuple(np.round(pt[i] / .3).astype(int))].append(i)
    for v in sorted(G.values(), key=lambda v: -area[v].sum())[:6]: o.append((float(area[v].sum()), f"{area[v].sum():.1f} cm2 ({area[v].sum() / pixel(far):.1f} px) at {pt[v].mean(0).round(2).tolist()}, {np.median(gap[v]) / 1000:.2f} mm apart, colours differ by {np.median(dif[v]):.0f}"))
    return name, far, float(area[b].sum()), o


if __name__ == "__main__":
    I = views(False); J = [("outside LOD0", 1, 0, 30, views(True)), ("outside LOD1", 1, 1, 60, views(True)), ("pilots' cockpit", 0, 0, 1.5, I(tuple(conf.EYE)) + I((-conf.EYE[0], *conf.EYE[1:]))), ("cabin", 0, 1, 3, I(V.px(1)) + I(V.px(6)) + I(V.DOOR))] + [(f"{n} LOD{l}", 1, l, 30 * (l + 1), views(True)[::2], k) for k, n in ((cas.MX, "racks and door"), (cas.AF, "April Fools racks")) for l in (0, 1)]; bad = 0
    with ProcessPoolExecutor(8) as ex:
        for n, far, a, o in ex.map(run, J):
            print(f"{n}, up to {far} m: surfaces closer than {step(far) * 1000:.2f} mm, seen and of different colour: {a:.1f} cm2")
            for q, t in o: w = q > PIXELS * pixel(far); bad += w; print("   ", t, "  <- flickers" if w else "")
    print("RESULT FLICKER:", "clean" if not bad else f"{bad} places")
