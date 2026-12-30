"""Does a fitting run into a part of another assembly? The foot of a handrail sat inside the fairing of the air intake, and every other check was clean: no back face showed, no lid was covered, nothing hung in the air.
For every pair of parts the length of the line in which they cut each other is measured. Parts of one assembly are meant to cut (a pipe in its collar), and so are the pairs in KNOWN.
python3 mil_the_mi4/tools/touch.py [--all]          closest LOD, straight from model.py; --all also prints the pairs that are meant to cut"""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import cas, model as M
from bake import OFF
from meshlib import Charts

LEAST = .004          # metres of common line that count
SKIN = ("body", "boom", "roof", "skirt", "door", "cabin", "cfloor", "bulk", "gond", "fin", "stab", "crear", "cfront", "jamb", "krear", "kside", "kfront", "kstep", "kdeck", "kfloor", "_glass", "p_")          # what the fittings stand on, the inside, and glass
# assemblies: parts of one line belong together, a part may stand in several lines
SETS = dict(main_leg=("oleo", "collar", "foot", "brk", "hose", "axle", "varm", "nfoot", "wheel"), nose_leg=("nleg", "ncol", "pitot", "nbr", "npist", "fork", "naxle", "ndome", "nfoot2", "wheel"),
            gondola=("gins", "ginb", "ginf", "ginp", "ginc", "gcush", "grim", "gplate", "gtub", "gbot", "gpane", "gpanc", "grail", "gpend", "gshelf", "gnotch", "gwell", "gammo", "gbar", "gpipe", "gknob", "gant", "gfar", "gport", "gwin"), intake=("ear", "vane"), hood=("hoodw", "net", "ngrill", "slat"), tail_skid=("skid",),
            glazing=("bar", "visor", "sillbar", "wiper", "ledgeu", "win", "frame_in", "shelf", "glare"), bench=("bench", "back", "bleg"), nose_lamps=("lring", "land"), belly_lamps=("glamp",), step=("step",), inside=("shelf", "glare", "panel", "over", "console", "cyc", "seat"), vent=("vent",), exhaust=("exh",),
            aerial=("ant", "mast", "wire"), porthole=("pring", "pjamb", "dring"), rail=("hbr", "hrail"), gutter=("ledgeL", "ledgeR"), hinge=("dhin", "door", "dedge"), rotor=("gearbox", "mastfair"), stabilizer=("nav", "stabtip"))
KNOWN = {("doorin", "tread"): "the shut door of the armed versions stands on the sill plate", ("vpost", "shelf2"): "the sight stands on the shelf", ("vfoot", "shelf2"): "the same"}          # pairs of different assemblies that are meant to cut


def parts(m, at=OFF, head=""):
    """Triangles of every part at its place on the machine; the numbers and sides in the names are kept, the UV piece behind @ is not."""
    D = {}
    for g in m.g:
        if len(g[2]): D.setdefault(head + g[3].split("@")[0], []).append((np.asarray(g[0], float) + at.get(g[5] if g[5] < 100 else 0, 0))[g[2]])
    return {n: np.concatenate(t) for n, t in D.items()}


def span(v, s):
    """Where the plane cuts a triangle; s - distances of its corners from the plane."""
    o = [v[i] + (v[j] - v[i]) * (s[i] / (s[i] - s[j])) for i, j in ((0, 1), (1, 2), (2, 0)) if (s[i] > 0) != (s[j] > 0)]; return o if len(o) == 2 else None


def cut(P, Q):
    """Length of the lines in which two sets of triangles cut each other, and the middle of them."""
    lo, hi = Q.min(1), Q.max(1); L = 0.; at = []
    for t in P:
        k = ((lo <= t.max(0)) & (hi >= t.min(0))).all(1); n = np.cross(t[1] - t[0], t[2] - t[0]); a = np.linalg.norm(n)
        if a < 1e-10 or not k.any(): continue
        for q in Q[k]:
            d = (q - t[0]) @ n / a; m = np.cross(q[1] - q[0], q[2] - q[0]); b = np.linalg.norm(m)
            if b < 1e-10 or d.min() > 0 or d.max() < 0: continue
            e = (t - q[0]) @ m / b; u = np.cross(n / a, m / b); c = np.linalg.norm(u)
            if c < 1e-4 or e.min() > 0 or e.max() < 0: continue
            x, y = span(q, d), span(t, e)
            if x is None or y is None: continue
            (a0, a1), (b0, b1) = (sorted(p @ u / c for p in w) for w in (x, y)); l = min(a1, b1) - max(a0, b0)
            if l > 0: L += l; at.append(np.mean(x, 0))
    return L, np.mean(at, 0) if at else None


def one(n):
    """All parts of the hull that this one cuts, each pair once. A part of the weapon racks is named "version:part"."""
    a = D[n]; lo, hi = a.min((0, 1)) - .001, a.max((0, 1)) + .001; o = []
    for q in NAMES if ":" in n else NAMES[NAMES.index(n) + 1:]:
        b = D[q]; k = ((b.min(1) <= hi) & (b.max(1) >= lo)).all(1)
        if k.any():
            L, at = cut(a, b[k])
            if L > LEAST: o.append((L, n, q, at.round(2).tolist()))
    return o


bare = lambda n: n.split(":")[-1]; sets = lambda n: {k for k, v in SETS.items() if bare(n).startswith(v)}


if __name__ == "__main__":
    D = parts(M.outside(Charts(), 0)); NAMES = sorted(n for n in D if not n.startswith(SKIN)); RACKS = []
    for k in (cas.S5, cas.MX, cas.AF): r = parts(cas.racks(Charts(), k, 0), {}, k.split("_")[-1] + ":"); D.update(r); RACKS += sorted(r)
    with ProcessPoolExecutor(6) as ex: R = sorted((x for o in ex.map(one, NAMES + RACKS, chunksize=2) for x in o), reverse=True)
    own = [r for r in R if r[1].split("_cap")[0] == r[2].split("_cap")[0] or sets(r[1]) & sets(r[2]) or (bare(r[1]), r[2]) in KNOWN]; bad = [r for r in R if r not in own]
    for L, a, b, at in (R if "--all" in sys.argv else bad): print(f"  {L * 100:6.1f} cm  {a} and {b}, around {at}")
    print(f"{len(NAMES)} parts of the hull, {len(RACKS)} of the weapon racks, {len(R)} pairs cut each other, of different assemblies: {len(bad)}"); print("RESULT TOUCH:", "clean" if not bad else f"{len(bad)} pairs to look at")
