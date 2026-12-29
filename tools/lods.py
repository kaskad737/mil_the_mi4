"""Levels of detail: the triangle tables of the README, and how far the outline jumps when the game swaps a level.
python3 mil_the_mi4/tools/lods.py [name of a PR helicopter ...]          finished files, distances from the .tweak files"""
import re, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import cas, cas_check as CC, preview as V
from bake import OFF
from bf2map import staticmesh as SM
from meshlib import raster, norm, A

TURN, LIFT, LINES, FOV = range(0, 360, 30), (-.15, .1, .5), 1080, 54          # 36 views round the machine, as large as on a screen of 1080 lines
SWITCH = r"(?i)setSubGeometryLodDistance 1 \d (\d+)"; LIMIT = 9.          # per cent of the outline, mean of the views; Lynx, Z-9B, Mi-8AMTSh: 0.3-12.5


def count(m, g): return [sum(q.inum for q in l.materials) // 3 for l in m.geoms[g]]


def tris(m, l, off):
    """Triangles of one outside level. Parts on wheels have coordinates of their own: ours go to their place, those of other machines are left out."""
    v = m.vertices.reshape(-1, m.stride // 4); p = v[:, 6].copy().view(np.uint32) & 255; O = np.zeros((256, 3)); [O.__setitem__(k, x) for k, x in off.items()]; P = v[:, :3] + O[p]; F = np.concatenate([m.indices[q.istart:q.istart + q.inum].astype(int).reshape(-1, 3) + q.vstart for q in m.geoms[1][l].materials])
    return P[F] if off else P[F][(p[F] == 0).all(1)]


def outline(T, c, d, a, h):
    e = c + d * A(np.sin(a) * np.cos(h), np.sin(h), np.cos(a) * np.cos(h)); f = norm(c - e); r = norm(np.cross(A(0, 1, 0), f)); u = np.cross(f, r); q = T - e; k = q @ f; s = LINES / 2 / np.tan(np.radians(FOV / 2)); W = int(24 * s / d) + 8; return raster(np.stack([W / 2 + s * (q @ r) / k, W / 2 - s * (q @ u) / k, -1 / k], 2), W, W)[0] >= 0


def jump(n):
    if n == V.N: m = V.load(V.D / f"meshes/{n}.bundledmesh"); t = (V.D / f"{n}.tweak").read_text(); off = OFF
    else: z, s = zipfile.ZipFile(V.CZ + "objects_vehicles_air_client.zip"), zipfile.ZipFile(V.CZ + "objects_vehicles_server.zip"); f = lambda z, e: z.read(next(x for x in z.namelist() if x.lower().endswith(f"/{n}{e}"))); m = SM.parse(f(z, ".bundledmesh"), bundled=True); t = f(s, ".tweak").decode("latin1"); off = {}
    D = [int(x) for x in re.findall(SWITCH, t)]; T = [tris(m, l, off) for l in range(len(m.geoms[1]))]; c = (T[0].reshape(-1, 3).min(0) + T[0].reshape(-1, 3).max(0)) / 2; o = []
    for l, d in enumerate(D[:len(T) - 1]):
        v = []
        for a in np.radians(TURN):
            for h in LIFT: x, y = outline(T[l], c, d, a, h), outline(T[l + 1], c, d, a, h); v.append((x ^ y).sum() / max(1, x.sum()) * 100)
        o.append((l, d, float(np.mean(v)), float(max(v))))
    return n, count(m, 1), o


if __name__ == "__main__":
    CC.setup(); b, r, t, *_ = CC.SC; gun = V.load(V.D / f"{V.N}_ubt/meshes/{V.N}_ubt.bundledmesh"); rk = {k: V.load(cas.OUT / (k if k == cas.AF else "") / f"{k}_racks/meshes/{k}_racks.bundledmesh") for k in cas.ALL}; base = [count(b, 1), count(r, 0), count(t, 0), count(gun, 1)]; at = lambda v, l: v[min(l, len(v) - 1)]; whole = [sum(at(v, l) for v in base) for l in (0, 1)]; bad = 0
    print("WHOLE AIRCRAFT, LOD0 and LOD1"); print("  transport", *whole)
    for k in cas.ALL: print(" ", k, *[whole[l] + at(count(rk[k], 0), l) + sum(at(count(CC.SM[n], 0), l) * len(p) for n, p in CC.items(k)) for l in (0, 1)])
    print("BY PART"); [print(" ", n, *v) for n, v in (("hull", base[0]), ("main rotor", base[1]), ("tail rotor", base[2]), ("gun", base[3]), ("wreck", count(b, 2)), *((f"{k} racks", count(m, 0)) for k, m in rk.items()), ("inside: pilots, cabin", count(b, 0)))]
    with ProcessPoolExecutor(8) as ex:
        for n, v, o in ex.map(jump, [V.N, *sys.argv[1:]]):
            print(f"{n}: {' / '.join(map(str, v))}, each level keeps {' / '.join(f'{y / x:.0%}' for x, y in zip(v, v[1:]))}"); bad += n == V.N and any(m > LIMIT for _, _, m, _ in o)
            for l, d, m, w in o: print(f"  LOD{l} to {l + 1} at {d} m: the outline changes by {m:.1f} % (worst view {w:.1f})")
    print("RESULT LODS:", "clean" if not bad else "the outline jumps")
