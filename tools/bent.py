"""Twisted quads: the two triangles of one quad lie in very different planes. Nobody designed that crease, it follows a diagonal, and the light breaks on it in a saw-tooth. python3 mil_the_mi4/tools/bent.py [--all]
A quad twists when the ends of a strip turn against each other: a round corner that runs into a flat one, two columns of a grid that cross. Such places look like teeth, folds or back faces of a few centimetres, and no other check sees them.
The edge between two triangles of a grid is a diagonal when it runs aslant on the texture sheet; designed edges follow the rows and columns.
--all prints every place, also the ones within the limits."""
import sys
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import model as M, cas
from bake import OFF
from meshlib import Charts

FOLD, TWIST = 120, 50          # degrees at which a quad is folded over and at which it is twisted
AREA = lambda lv: 8. if lv == 0 else 100.          # the smaller triangle of a twisted quad, cm2: the farther LODs are never seen from nearer than 30 m, there 100 cm2 are ten pixels
KNOWN = {"kside2": "wall of the footwell, a designed corner from the straight side to the slanting front", "shelf": "dark ledge between the visor and the glazing: it follows a curved line on both sides, and nothing but black can be seen of it"}


def meshes(j):
    k, lv = j; c = Charts()
    if k == "hull":
        m = M.outside(c, lv)
        if lv == 0: M.buried(m)
        return m
    return M.mainrotor(c, lv) if k == "rotor" else M.tailrotor(c, lv) if k == "tail" else M.inside(c, lv) if k == "inside" else cas.racks(c, k, lv)


def job(j):
    out = []
    for g in meshes(j).g:
        P, uv, F, n = np.asarray(g[0], float), np.asarray(g[1], float), g[2], g[3]; T = P[F]
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(N, axis=1) / 2; N = N / np.maximum(2 * a, 1e-12)[:, None]; E = defaultdict(list)
        for i, f in enumerate(F):
            for q in range(3): E[tuple(sorted((int(f[q]), int(f[(q + 1) % 3]))))].append(i)
        for (u, v), l in E.items():
            d = abs(uv[u] - uv[v])
            if len(l) != 2 or min(d) < max(1e-3, .02 * max(d)): continue
            i, k = l; w = np.degrees(np.arccos(np.clip(N[i] @ N[k], -1, 1))); A = min(a[i], a[k]) * 1e4
            if w > 25 and A > .5: out.append((w, A, n, np.round((T[i].mean(0) + T[k].mean(0)) / 2 + OFF.get(g[5] if g[5] < 100 else 0, 0), 2).tolist()))
    return j, out


J = [("hull", l) for l in M.LEVELS] + [(r, l) for r in ("rotor", "tail") for l in (0, 1, 2)] + [("inside", 0), ("inside", 1)] + [(k, l) for k in cas.ALL for l in (0, 1, 2)]

if __name__ == "__main__":
    bad = 0
    with ProcessPoolExecutor(8) as ex: R = list(ex.map(job, J))
    for (k, lv), o in R:
        b = [x for x in o if (x[0] > FOLD or x[0] > TWIST and x[1] > AREA(lv)) and x[2].removeprefix("p_") not in KNOWN]; bad += len(b)
        print(f"{k} {lv}: bent over 25 degrees {len(o)}, too much {len(b)}", dict(Counter(x[2] for x in b)) or "")
        for w, A, n, p in sorted(b if "--all" not in sys.argv else o, key=lambda x: -x[0] * x[1] ** .5)[:12]: print(f"    {w:4.0f} degrees, {A:6.1f} cm2, {n} at {p}")
    print("RESULT BENT:", "clean" if not bad else f"{bad} twisted quads")
