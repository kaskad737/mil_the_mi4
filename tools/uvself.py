"""Does a piece of the UV cover itself? Two triangles of one connected surface then read the same pixels for different places of the machine, and the picture tears into wedges.
Parts that share one place on purpose (wheels, handles, mirrored halves) are not counted: every connected piece is laid out by itself, and a piece with as much area turned over as not is two mirrored halves.
It found the corners of the hood windows, where faces crossed the line on which the sheet is folded. No other check saw them: each triangle by itself read its own paint.
python3 mil_the_mi4/tools/uvself.py [--all]          finished files; --all also prints what is within the limits"""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from bf2map import staticmesh as S
import cas, uvmatch as UM
from bake import OFF

LEAST = 30.          # pixels a piece may cover twice in LOD0; four times as many in every next LOD: it is seen from so far that one pixel of the screen covers them
KNOWN = {"frame_in": "all inner walls of the canopy lie on one small place of plain paint", "p_rail": "rails of both sides share one place of plain paint and meet in the middle", "p_sill": "the same"}
FAR = 3          # from this LOD on the texture may overlap: it is seen from 300 m, where dozens of texels fall into one pixel of the screen
HULL = "vehicles/air/mil_the_mi4/meshes/mil_the_mi4.bundledmesh"; ROTOR = "vehicles/air/mil_the_mi4/mil_the_mi4_{0}rotor/meshes/mil_the_mi4_{0}rotor.bundledmesh"; RACK = "vehicles/air/mil_ahe_mi4/{0}_racks/meshes/{0}_racks.bundledmesh"; FOOLS = f"vehicles/air/mil_ahe_mi4/{cas.AF}/{cas.AF}_racks/meshes/{cas.AF}_racks.bundledmesh"


def pieces(v):
    """Number of the connected piece of every triangle."""
    l = np.arange(v.max() + 1)
    while True:
        m = l[v].min(1); q = l.copy(); np.minimum.at(q, v.reshape(-1), np.repeat(m, 3))
        if (q == l).all(): return l[v[:, 0]]
        l = q


def common(p, q):
    """Exact area that two triangles share. Counting covered pixels is not good enough here: along the edges the error is larger than what is looked for."""
    a = [tuple(x) for x in p]; q = q if (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) > (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) else q[::-1]
    for (x0, y0), (x1, y1) in zip(q, q[1:] + q[:1]):
        side = [(x1 - x0) * (y - y0) - (y1 - y0) * (x - x0) for x, y in a]; o = []
        for u, v, c, d in zip(a, a[1:] + a[:1], side, side[1:] + side[:1]):
            if c >= 0: o.append(u)
            if (c > 0) != (d > 0) and c != d: t = c / (c - d); o.append((u[0] + t * (v[0] - u[0]), u[1] + t * (v[1] - u[1])))
        a = o
        if len(a) < 3: return 0.
    return abs(sum(u[0] * v[1] - v[0] * u[1] for u, v in zip(a, a[1:] + a[:1]))) / 2


def run(j):
    name, g, l = j; f = UM.OBJ / name; m = S.parse(f.read_bytes(), bundled=True); at = {a.usage: a.offset // 4 for a in m.attribs if a.flag != 255}; V = m.vertices.reshape(-1, m.stride // 4); P = V[:, :3].astype(float); part = V[:, at[2]].copy().view(np.uint32) & 255; I = np.asarray(m.indices)
    z = np.load(UM.UV / f"who/{f.stem}.npz"); who = z["names"][z["ix"]]; o = []; n = 0
    if name == HULL:
        for k, v in OFF.items(): P[part == k] += v
    for a in m.geoms[g][l].materials:
        s = UM.SHEET.get(a.maps[0].decode().split("/")[-1])
        if not s: continue
        i = (I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3); T, U, pt, own = P[i], V[i][..., at[5]:at[5] + 2].astype(float) % 1, part[i[:, 0]], who[i[:, 0]]; W = 1024 if s == "int" else 2048
        for c in np.unique(own):
            q = np.nonzero(own == c)[0]; k = np.concatenate([np.round(T[q].reshape(-1, 3) * 5000), np.repeat(pt[q], 3)[:, None]], 1).astype(np.int64); w = pieces(np.unique(k, axis=0, return_inverse=True)[1].reshape(-1, 3))          # joined by their place alone
            for t in (q[w == e] for e in np.unique(w)):
                n += 1; u = U[t] * W; d1, d2 = u[:, 1] - u[:, 0], u[:, 2] - u[:, 0]; a2 = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; sum_ = np.abs(a2).sum() / 2
                if len(t) < 2 or min(a2[a2 > 0].sum(), -a2[a2 < 0].sum()) > .5 * sum_: continue
                lo, hi = u.min(1) + .01, u.max(1) - .01; x, y = np.nonzero(np.triu(((lo[:, None] < hi[None]) & (lo[None] < hi[:, None])).all(2), 1)); L = u.tolist(); over = sum(common(L[p], L[q_]) for p, q_ in zip(x, y))
                if over > 2: o.append((over, str(c), len(t), sum_, T[t].reshape(-1, 3).mean(0).round(2).tolist()))
    return j, n, sorted(o, reverse=True)


if __name__ == "__main__":
    J = [(HULL, 1, l) for l in range(5)] + [(HULL, 2, l) for l in range(4)] + [(HULL, 0, 0), (HULL, 0, 1)] + [(ROTOR.format(r), 0, l) for r in ("main", "tail") for l in range(3)] + [(f, 0, l) for f in (RACK.format(cas.MX), FOOLS) for l in range(3)]
    with ProcessPoolExecutor(8) as ex: R = list(ex.map(run, J))
    bad = 0
    for (f, g, l), n, o in R:
        b = [q for q in o if q[0] > LEAST * 4 ** l and q[1].split("@")[0] not in KNOWN and l < FAR]; bad += len(b); print(f"{f.split('/')[-1][:-12]} geom {g} LOD {l}: {n} pieces, {len(b)} cover themselves")
        for q in (o if "--all" in sys.argv else b)[:12]: print("    %s: %.0f of %.0f pixels, %d triangles, around %s" % (q[1], q[0], q[3], q[2], q[4]))
    print("RESULT UV PIECES:", "clean" if not bad else f"{bad} pieces cover themselves"); raise SystemExit(bool(bad))
