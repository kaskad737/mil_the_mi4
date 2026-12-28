"""UV layout + textures -> .npz cache read by build.py"""
from pathlib import Path
import numpy as np
import paint, pitpaint, unwrap, cull, model as M
import pit
from meshlib import Mesh, Charts

OFF = {1: M.MAIN * [-1, 1, 1], 2: M.MAIN, 3: M.NOSE * [-1, 1, 1], 4: M.NOSE, 5: M.GUN, 6: M.GUN, 7: M.GUN, 8: M.STICK * [-1, 1, 1], 9: M.STICK, 10: np.array(pit.FAN)}
EXT, INT, PIT = (2048, 2048), (1024, 1024), (2048, 1024)


def meshes():
    c = Charts(); d = dict(
        out=[M.outside(c, i) for i in range(5)], ins=[M.inside(c, i) for i in range(2)], wreck=[M.wreck(c, i) for i in range(4)],
        main=[M.mainrotor(c, i) for i in range(4)], mainb=[M.mainrotor(c, i, True) for i in range(4)], tail=[M.tailrotor(c, i) for i in range(3)], tailb=[M.tailrotor(c, i, True) for i in range(3)])
    unwrap.rechart(c, d); d["pits"] = M.Mesh(c); d["pits"].g = list(d["ins"][0].g)          # the whole nose stays for shading only
    print("кабина пилотов: треугольников %d, видно %d" % cull.cull(d["ins"][0], OFF))
    lv = [(m, i) for k in ("out", "wreck", "main", "mainb", "tail", "tailb") for i, m in enumerate(d[k])] + [(m, 0) for m in d["ins"]]; k = Path(__file__).parents[2] / "work/mi4uv"
    sc = tuple(c.pack(n, *z, lv, k) for n, z in (("ext", EXT), ("int", INT), ("pit", PIT))); print("развёртка занята: " + ", ".join(f"{n} {v:.0%}" for n, v in c.used.items()))
    return c, d, sc


def bake():
    c, d, sc = meshes(); print("пикселей на метр: снаружи %.0f, внутри %.0f, кабина пилотов %.0f" % sc)
    ident = {}; one = M.Mesh(c); M.blade(one, 0); tb = M.tailrotor(c, 0)
    lst = [(m, OFF) for m in d["out"] + d["ins"]] + [(one, ident)] + [(m, ident) for m in d["main"] + [tb] + d["tail"]]
    tri = lambda m, dr: np.concatenate([p for k, p, *_ in m.soup(OFF, dr)])
    C, B, m1 = paint.exterior(c, lst, tri(d["out"][0], ("ext",)), *EXT)
    I, m2 = paint.interior(c, lst, np.concatenate([tri(d["pits"], ("ext", "int")), tri(d["ins"][1], ("ext", "int"))]), *INT)
    J, m3 = pitpaint.pit(c, lst, tri(d["pits"], ("ext", "int", "pit")), *PIT); print("кабина пилотов занято %.0f %%" % (100 * m3.mean()))
    print("занято развёрткой: снаружи %.0f %%, внутри %.0f %%" % (100 * m1.mean(), 100 * m2.mean()))
    return c, d, dict(c=C, b=B, i=I, p=J, r=paint.rotor_disc(), g=paint.glass())
