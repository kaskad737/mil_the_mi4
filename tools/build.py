"""Builds the helicopter: python3 mil_the_mi4/tools/build.py (from the project root). Only reads the game folder."""
import sys, zipfile
from pathlib import Path
import numpy as np
from bf2map import dds, colmesh as C
import bake as K, model as M, conf, meshlib as L, preview, ubt
from meshlib import Mesh

ROOT = Path(__file__).parents[2]; REF = ROOT / "work/reference/heli/vehicles/air"
OUT = ROOT / "mil_the_mi4/objects/vehicles/air" / conf.N; PRE = f"objects/vehicles/air/{conf.N}/textures/"
tex = lambda n: (PRE + conf.N + n + ".dds").encode()
GLASS = tex("_glass_c"); WR = b"objects/vehicles/common/textures/prwreck_w.dds"
MATS = dict(ext=(0, b"", [tex("_c"), tex("_b"), L.LUT]), int=(0, b"ColormapGlossNoHemiLight", [tex("_cockpit_c"), L.LUT]), pit=(0, b"ColormapGlossNoHemiLight", [tex("_pit_c"), L.LUT]), glass=(1, b"AlphaEnvMap", [GLASS, L.LUT]), disk=(1, b"Alpha", [tex("_rotor_c"), L.LUT]),
            wreck=(0, b"", [tex("_c"), tex("_b"), L.LUT, WR]), wreckint=(0, b"", [tex("_cockpit_c"), L.LUT, WR]))


def pick(*k): return {q: MATS[q] for q in k}


def wtex(p, a, five):
    p.parent.mkdir(parents=True, exist_ok=True); h, w = a.shape[:2]; lv = int(np.log2(max(h, w))) + 1; mips = dds.halves(a)[:lv]
    p.write_bytes(dds.head(w, h, b"DXT5" if five else b"DXT1", lv, w * h if five else w * h // 2) + b"".join(L.dxt(m, five) for m in mips))


def tris(m, mat=lambda chart: 0, only=None):
    P, F, Q, n = [], [], [], 0
    for g in m.g:
        if only and not only(g[3]): continue
        P.append(g[0]); F.append(g[2] + n); Q += [mat(g[3])] * len(g[2]); n += len(g[0])
    return np.concatenate(P), np.concatenate(F)[:, ::-1], np.array(Q)       # PR collision meshes use reversed winding


def collision(c, d):
    """0 - bullets, 1 - vehicles, 2 - soldiers. The open doorway is open for bullets, as on the PR UH-60, UH-1N and Mi-8AMTSh, and shut for soldiers; the CAS versions close it with the door panel of their own racks."""
    cm = lambda n: 3 if n.startswith(("glass", "win", "_glass")) else 2 if n in ("boom", "fin", "fincap", "stabL", "stabR", "stabtip", "tgear", "stabflat") else 0
    def engine(P, F, Q): z = P[F].mean(1); Q = Q.copy(); Q[(z[:, 2] > 2.3) & (Q == 0)] = 1; return P, F, Q
    c0 = Mesh(c); M.drum(c0, 1, door=True); M.boom(c0, 2); M.fin(c0, 2); M.hood(c0, 2); M.ears(c0, 1); M.gondola(c0, 2); M.gear(c0, 2, wheels=False)
    c1 = Mesh(c); M.drum(c1, 3); M.boom(c1, 3); M.hood(c1, 3); c2 = Mesh(c); M.drum(c2, 2); M.boom(c2, 3); M.fin(c2, 3); M.hood(c2, M.PLAIN); M.gondola(c2, 3)
    for x, n in ((c1, 150), (c2, 420)): L.stitch(x); L.thin(x, n)          # without the stitches corners slide along a foreign edge and slits open
    w0, w1, w2 = (x.moved(M.wreckfn) for x in (c0, c1, c2)); w0.g = [g for g in w0.g if g[3] not in ("oleo", "oleo2", "varm", "axle", "nleg", "nleg2")]
    mk = lambda k, t: L.make_col(k, *t); five = lambda n: 5
    geoms = [[[], [mk(0, engine(*tris(c0, cm))), mk(1, tris(c1)), mk(2, tris(c2, cm))], [mk(0, tris(w0, five)), mk(1, tris(w1, five)), mk(2, tris(w2, five))]]]
    for r, w in ((.36, .11), (.36, .11), (.24, .065), (.24, .065)):
        k = Mesh(c); f = r / .36; g = w / .11; M.lathe(k, [(-.08 * g, 0), (-.11 * g, .29 * f), (-.07 * g, .355 * f), (.07 * g, .355 * f), (.11 * g, .29 * f), (.08 * g, 0)], 10, "wheelfar", (1, 0, 0), (0, 0, 0))
        y = -.92 * r; geoms.append([[], [mk(0, tris(k, lambda n: 4)), mk(1, (np.array([[-.1, y, -.1], [.1, y, -.1], [0, y, .1]]), np.array([[0, 1, 2]]), np.array([4])))], []])
    geoms += [[[], [], []] for _ in range(3)]      # sticks 5 and 6, fan 7
    return C.ColMesh((0, 10), geoms)


def rotcol(static, hub):
    return C.ColMesh((0, 10), [[[L.make_col(0, *tris(static)), L.make_col(2, *tris(static))], [L.make_col(0, *tris(hub))]]])


def main():
    c, d, T = K.bake(); N = conf.N; me = lambda sub, n: OUT / sub / "meshes" / n
    L.write_bundled(me("", N + ".bundledmesh"), [d["ins"], d["out"], d["wreck"]], pick("ext", "int", "pit", "glass", "wreck", "wreckint"))
    for w, a, b in (("mainrotor", "main", "mainb"), ("tailrotor", "tail", "tailb")): L.write_bundled(me(f"{N}_{w}", f"{N}_{w}.bundledmesh"), [d[a], d[b]], pick("ext", "disk"))
    print("gondola gun, triangles", ubt.build(me(conf.GUN, conf.GUN + ".bundledmesh"), preview.CZ + "objects_weapons_client.zip"))
    me("", N + ".collisionmesh").write_bytes(C.dump(collision(c, d)))
    s, h = Mesh(c), Mesh(c); b = Mesh(c); M.blade(b, 2, .42); s.g += M.turned(b, 4, "y").g; M.lathe(h, [(-.42, 0), (-.40, .2), (.1, .22), (.3, 0)], 6, "hub", (0, 1, 0), (0, 0, 0)); s.g += h.g
    me(f"{N}_mainrotor", f"{N}_mainrotor.collisionmesh").write_bytes(C.dump(rotcol(s, h)))
    s = M.tailrotor(c, 2); h = Mesh(c); M.lathe(h, [(-.1, 0), (-.08, .12), (.08, .12), (.12, 0)], 5, "thub", (1, 0, 0), (0, 0, 0)); s.g += h.g
    me(f"{N}_tailrotor", f"{N}_tailrotor.collisionmesh").write_bytes(C.dump(rotcol(s, h)))
    X = OUT / "textures"; wtex(X / f"{N}_c.dds", T["c"], False); wtex(X / f"{N}_b.dds", T["b"], True); wtex(OUT.parent / "nva_the_mi4/textures/nva_the_mi4_c.dds", T["nva"], False)          # PR standard: colour DXT1 2048, normals + specular in alpha DXT5 512, empty technique
    wtex(X / f"{N}_cockpit_c.dds", T["i"], True); wtex(X / f"{N}_pit_c.dds", T["p"], True); wtex(X / f"{N}_rotor_c.dds", T["r"], True); wtex(X / f"{N}_glass_c.dds", T["g"], True)
    texts()


def texts():
    """Settings and archives only, without rebuilding the model: python3 mil_the_mi4/tools/build.py texts"""
    N = conf.N
    def put(rel, t): p = OUT / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t.replace("\r", "").replace("\n", "\r\n").encode("ascii"))
    put(N + ".con", conf.con()); put(N + ".tweak", conf.tweak(REF))
    for n, (a, b) in ((N + "_passengers", conf.passengers(REF)), (conf.GUN, conf.ubt(REF)), (N + "_mainrotor", conf.rotor("mainrotor")), (N + "_tailrotor", conf.rotor("tailrotor"))): put(f"{n}/{n}.con", a); put(f"{n}/{n}.tweak", b)
    for side, ext in (("server", (".con", ".tweak", ".collisionmesh")), ("client", (".bundledmesh", ".dds"))):     # layout as in the PR archives
        with zipfile.ZipFile(ROOT / f"mil_the_mi4/{N}_{side}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(OUT.rglob("*")):
                if p.suffix in ext: z.write(p, p.relative_to(ROOT / "mil_the_mi4/objects").as_posix())
    print("BUILD OK", sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) // 1024, "KB")


if __name__ == "__main__": texts() if sys.argv[1:] == ["texts"] else main()
