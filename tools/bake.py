"""UV layout + textures -> .npz cache read by build.py"""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
import hashlib, pickle
import numpy as np
import paint, pitpaint, unwrap, cull, model as M
import pit
from meshlib import Mesh, Charts, stitch, thin

OFF = {1: M.MAIN * [-1, 1, 1], 2: M.MAIN, 3: M.NOSE * [-1, 1, 1], 4: M.NOSE, 5: M.STICK * [-1, 1, 1], 6: M.STICK, 7: np.array(pit.FAN)}
EXT, INT, PIT = (2048, 2048), (1024, 1024), (2048, 1024)


KEY = ("model.py", "prims.py", "pit.py", "unwrap.py", "meshlib.py", "cull.py", "conf.py", "raster.c", "bake.py"); CACHE = Path(__file__).parents[2] / "work/mi4uv"


def names(g):
    """One number per triangle of a group, the same before and after the group is cut into UV pieces."""
    return np.ascontiguousarray(np.concatenate([np.round(g[0][g[2]].reshape(-1, 9) * 20000).astype(np.int32), np.full((len(g[2]), 1), g[5], np.int32)], 1)).view("V40")[:, 0]


def make(a):
    """One mesh in its own process: (mesh, its charts, triangles that the pilots can see)."""
    f, i, *b = a; c = Charts(); m = f(c, i, *b); seen = None
    if f is M.inside and i == 0: g = list(m.g); cull.cull(m, OFF); seen = np.concatenate([names(q) for q in m.g]); m.g = g
    return m, c.d, seen


def meshes():
    """All meshes with their UV layout. The result is kept in work/mi4uv/meshes.pkl until one of the scripts in KEY changes, so a new paint does not wait for the geometry."""
    key = hashlib.sha1(b"".join((Path(__file__).parent / n).read_bytes() for n in KEY)).hexdigest(); f = CACHE / "meshes.pkl"
    if f.exists():
        k, r = pickle.loads(f.read_bytes())
        if k == key: print(r[3]); return r[:3]
    c = Charts(); plan = dict(out=[(M.outside, i) for i in M.LEVELS], ins=[(M.inside, i) for i in range(2)], wreck=[(M.wreck, i) for i in M.WLEVELS],
        main=[(M.mainrotor, i) for i in range(4)], mainb=[(M.mainrotor, i, True) for i in range(4)], tail=[(M.tailrotor, i) for i in range(3)], tailb=[(M.tailrotor, i, True) for i in range(3)]); d = {}
    with ProcessPoolExecutor(8, mp_context=get_context("fork")) as ex: R = {k: [ex.submit(make, a) for a in q] for k, q in plan.items()}; R = {k: [r.result() for r in q] for k, q in R.items()}
    for k, q in R.items():
        d[k] = [r[0] for r in q]
        for m, charts, *_ in q:
            m.c = c
            for n, v in charts.items(): c.d.setdefault(n, v)
    unwrap.rechart(c, d); note = ["triangles hidden by other parts, removed: %d" % M.buried(d["out"][0])]; d["pits"] = M.Mesh(c); d["pits"].g = list(d["ins"][0].g); n = d["ins"][0].tris()          # the whole nose stays for shading only
    d["ins"][0].g = [q for q in ([*g[:2], g[2][np.isin(names(g), R["ins"][0][2])], *g[3:]] for g in d["ins"][0].g) if len(q[2])]; note.append("pilots' cockpit: %d triangles, %d visible" % (n, d["ins"][0].tris())); assert d["ins"][0].tris() == len(R["ins"][0][2])
    note.append("loose corners inside edges stitched, triangles added: %d" % sum(stitch(m) for k in ("out", "ins", "wreck") for m in d[k])); [thin(d[k][-1], n, M.LEGS) for k, n in zip(("out", "wreck"), M.FEW)]
    lv = [(m, i) for k in ("out", "wreck", "main", "mainb", "tail", "tailb") for i, m in enumerate(d[k])] + [(m, 0) for m in d["ins"]]
    sc = tuple(c.pack(n, *z, lv, CACHE) for n, z in (("ext", EXT), ("int", INT), ("pit", PIT))); note.append("UV sheets filled: " + ", ".join(f"{n} {v:.0%}" for n, v in c.used.items())); note = "\n".join(note)
    f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(pickle.dumps((key, (c, d, sc, note)))); print(note); return c, d, sc


def job(k):
    """One texture sheet; runs in a forked process and finds the meshes in JOB."""
    c, lst, tr = JOB; paint.SCHEME = "nva" if k == "nva" else "mil"
    if k == "int": return paint.interior(c, lst, tr["int"], *INT)
    if k == "pit": return pitpaint.pit(c, lst, tr["pit"], *PIT)
    return paint.exterior(c, lst, tr["base"], *EXT)


def bake():
    """All sheets at once. The Vietnamese paint must be made here, in the same run: another run may lay out the UV differently."""
    global JOB
    c, d, sc = meshes(); print("pixels per metre: outside %.0f, inside %.0f, pilots' cockpit %.0f" % sc)
    ident = {}; one = M.Mesh(c); M.blade(one, 0); tb = M.tailrotor(c, 0)
    lst = [(m, OFF) for m in d["out"] + d["ins"]] + [(one, ident)] + [(m, ident) for m in d["main"] + [tb] + d["tail"]]
    tri = lambda m, dr: np.concatenate([(g[0] + np.asarray(OFF.get(g[5], (0, 0, 0))))[g[2]] for g in m.g if g[4] in dr])
    JOB = c, lst, dict(ext=tri(d["out"][0], ("ext",)), int=np.concatenate([tri(d["pits"], ("ext", "int")), tri(d["ins"][1], ("ext", "int"))]), pit=tri(d["pits"], ("ext", "int", "pit")))
    JOB[2]["base"] = paint.ground(c, lst, JOB[2]["ext"], *EXT)
    with ProcessPoolExecutor(4, mp_context=get_context("fork")) as ex: (C, B, m1), (V, _, _), (I, m2), (J, m3) = ex.map(job, ("ext", "nva", "int", "pit"))
    print("texture filled: outside %.0f %%, inside %.0f %%, pilots' cockpit %.0f %%" % (100 * m1.mean(), 100 * m2.mean(), 100 * m3.mean()))
    return c, d, dict(c=C, b=B, nva=V, i=I, p=J, r=paint.rotor_disc(), g=paint.glass())
