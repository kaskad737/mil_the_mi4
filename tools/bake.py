"""UV layout + textures -> .npz cache read by build.py"""
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
import numpy as np
import paint, pitpaint, unwrap, cull, model as M
import pit
from meshlib import Mesh, Charts

OFF = {1: M.MAIN * [-1, 1, 1], 2: M.MAIN, 3: M.NOSE * [-1, 1, 1], 4: M.NOSE, 5: M.STICK * [-1, 1, 1], 6: M.STICK, 7: np.array(pit.FAN)}
EXT, INT, PIT = (2048, 2048), (1024, 1024), (2048, 1024)


def meshes():
    c = Charts(); d = dict(
        out=[M.outside(c, i) for i in M.LEVELS], ins=[M.inside(c, i) for i in range(2)], wreck=[M.wreck(c, i) for i in M.WLEVELS],
        main=[M.mainrotor(c, i) for i in range(4)], mainb=[M.mainrotor(c, i, True) for i in range(4)], tail=[M.tailrotor(c, i) for i in range(3)], tailb=[M.tailrotor(c, i, True) for i in range(3)])
    unwrap.rechart(c, d); print("triangles hidden by other parts, removed:", M.buried(d["out"][0])); d["pits"] = M.Mesh(c); d["pits"].g = list(d["ins"][0].g)          # the whole nose stays for shading only
    print("pilots' cockpit: %d triangles, %d visible" % cull.cull(d["ins"][0], OFF))
    lv = [(m, i) for k in ("out", "wreck", "main", "mainb", "tail", "tailb") for i, m in enumerate(d[k])] + [(m, 0) for m in d["ins"]]; k = Path(__file__).parents[2] / "work/mi4uv"
    sc = tuple(c.pack(n, *z, lv, k) for n, z in (("ext", EXT), ("int", INT), ("pit", PIT))); print("UV sheets filled: " + ", ".join(f"{n} {v:.0%}" for n, v in c.used.items()))
    return c, d, sc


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
    tri = lambda m, dr: np.concatenate([p for k, p, *_ in m.soup(OFF, dr)])
    JOB = c, lst, dict(ext=tri(d["out"][0], ("ext",)), int=np.concatenate([tri(d["pits"], ("ext", "int")), tri(d["ins"][1], ("ext", "int"))]), pit=tri(d["pits"], ("ext", "int", "pit")))
    JOB[2]["base"] = paint.ground(c, lst, JOB[2]["ext"], *EXT)
    with ProcessPoolExecutor(4, mp_context=get_context("fork")) as ex: (C, B, m1), (V, _, _), (I, m2), (J, m3) = ex.map(job, ("ext", "nva", "int", "pit"))
    print("texture filled: outside %.0f %%, inside %.0f %%, pilots' cockpit %.0f %%" % (100 * m1.mean(), 100 * m2.mean(), 100 * m3.mean()))
    return c, d, dict(c=C, b=B, nva=V, i=I, p=J, r=paint.rotor_disc(), g=paint.glass())
