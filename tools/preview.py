"""Pictures and measurements from the FINISHED files (.bundledmesh + .dds on disk). This is not an in-game view."""
import os, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from bf2map import staticmesh as S, dds
import model as M, conf
from bake import OFF
from show import view

R = Path(__file__).parents[1]; D = R / "objects/vehicles/air" / conf.N; P = R / "preview"; N = conf.N
CZ = "/mnt/d/Games/Project Reality/mods/pr/content/"; GUN = tuple(M.GUN + [-.08, .03, 0])


def kind(m):
    t = m.maps[0].lower()
    if t.endswith(b"_rotor_c.dds"): return "disk"
    if t.endswith(b"_glass_c.dds"): return "glass"
    return "gun" if b"pkm" in t else "pit" if b"_pit_" in t else "int" if b"cockpit" in t else "ext"


def soup(m, g, l, off={}, at=(0, 0, 0)):
    V = m.vertices.reshape(-1, m.stride // 4); part = V[:, 6].copy().view(np.uint32) & 255 if V.dtype == np.float32 else None; o = []; I = np.asarray(m.indices)
    T = np.zeros((256, 3)); [T.__setitem__(k, v) for k, v in off.items()]
    for a in m.geoms[g][l].materials:
        i = (I[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3); o.append((kind(a), (V[:, :3] + T[part])[i] + np.array(at), V[i][..., 3:6], V[i][..., 7:9]))
    return o


def load(p): return S.parse(p.read_bytes(), bundled=True)


def scene():
    b, r, t = load(D / f"meshes/{N}.bundledmesh"), load(D / f"{N}_mainrotor/meshes/{N}_mainrotor.bundledmesh"), load(D / f"{N}_tailrotor/meshes/{N}_tailrotor.bundledmesh")
    X = D / "textures"; rd = lambda s: dds.read(X / f"{N}{s}.dds").astype(float); tex = dict(ext=(rd("_c"), rd("_b")), int=(rd("_cockpit_c"), None), pit=(rd("_pit_c"), None), disk=(rd("_rotor_c"), None), glass=(rd("_glass_c"), None)); g = []
    try:
        z = zipfile.ZipFile(CZ + "objects_weapons_client.zip"); names = {n.lower(): n for n in z.namelist()}
        pk = S.parse(z.read(names["weapons/stationary/rulmg_pkm_stationary/meshes/rulmg_pkm_stationary.bundledmesh"]), bundled=True); V = pk.vertices.reshape(-1, pk.stride // 4)
        for a in pk.geoms[min(1, len(pk.geoms) - 1)][0].materials:
            i = (np.asarray(pk.indices)[a.istart:a.istart + a.inum].astype(int) + a.vstart).reshape(-1, 3); f = lambda q: np.stack([-q[..., 2], q[..., 1], q[..., 0]], -1); g.append(("gun", f(V[i][..., :3]) + np.array(GUN), f(V[i][..., 3:6]), V[i][..., 7:9]))
            n = a.maps[0].decode().lower().replace("\\", "/").lstrip("/").removeprefix("objects/")
            if n in names and "gun" not in tex: q = R.parent / f"work/pkm_{os.getpid()}.dds"; q.write_bytes(z.read(names[n])); tex["gun"] = (dds.read(q).astype(float), None); q.unlink()
    except Exception as e: print("ПКМ для картинки не прочитан:", repr(e))
    return b, r, t, tex, g


def shot(a):
    name, geo, lod, blur, dark, eye, at, w, h, kw = a; b, r, t, tex, g = SC; s = soup(b, geo, lod, OFF)
    if dark: tex = dict(ext=(tex["ext"][0] * [.45, .43, .42, 1], tex["ext"][1]), int=(tex["int"][0] * [.4, .4, .4, 1], None))
    else:
        if geo == 1: s += soup(r, blur, min(lod, 3), at=M.HUB) + soup(t, blur, min(lod, 2), at=M.TAIL)
        if lod < 2: s += g
    return name, view(s, eye, at, w, h, tex=tex, **kw)


E = conf.EYE; px = lambda i: (conf.PAX[i][0], conf.PAXY + .1, conf.PAX[i][1])
J = [("main", 1, 0, 0, 0, (-7.5, 1.6, 9.5), (0, .3, -1.2), 1600, 950, dict(fov=42)), ("fly", 1, 0, 1, 0, (-10, 4, -13), (0, .6, -3.5), 900, 560, {}), ("right", 1, 0, 0, 0, (9, 2.5, 7), (0, .4, -2), 900, 560, {}),
     ("side", 1, 0, 0, 0, (-30, .7, -4.5), (0, .7, -4.5), 1800, 480, dict(ortho=5.6)), ("door", 1, 0, 0, 0, (-4.6, .8, -3.6), (0, .1, -1.2), 900, 460, {}), ("nose", 1, 0, 0, 0, (1.2, 2.6, 8.2), (0, .7, 1.5), 900, 460, {}),
     ("pilot", 0, conf.PIT, 0, 0, E, (E[0], E[1] - .12, 3), 900, 550, dict(fov=63)), ("back", 0, conf.PIT, 0, 0, E, (E[0] + .3, E[1] + .1, E[2] - 1), 900, 550, dict(fov=63)), ("under", 1, 0, 0, 0, (-3, -1.2, 4.6), (-.4, -1.1, 1.5), 900, 550, {}), ("copilot", 0, conf.PIT, 0, 0, (.47, 1.69, 1.07), (.2, 1.4, 3), 900, 550, dict(fov=63)), ("paxL", 0, conf.CABIN, 0, 0, px(0), (.7, 0, -1.6), 900, 550, dict(fov=63)), ("paxR", 0, conf.CABIN, 0, 0, px(4), (-.9, 0, -1.7), 900, 550, dict(fov=63)),
     ("gunner", 0, conf.CABIN, 0, 0, tuple(M.GUN + [.72, .165, .05]), tuple(M.GUN + [-3, -.3, .05]), 900, 550, dict(fov=63)), ("ear", 1, 0, 0, 0, (4.2, .7, 3.6), (.9, .5, 1.4), 900, 550, {}), ("wreck", 2, 0, 0, 1, (-9, 2.5, 8), (0, -.6, -2.5), 900, 500, {})]
J += [(f"lod{i}", 1, i, 0, 0, (-9, 3, 11), (0, .4, -1.8), 600, 400, {}) for i in range(1, 5)]


def measure(b, r, t):
    for n, m in (("корпус", b), ("несущий", r), ("хвостовой", t)):
        for gi, g in enumerate(m.geoms):
            q = []
            for li in range(len(g)):
                s = soup(m, gi, li, OFF if m is b else {}); F = np.concatenate([x[1] for x in s]); n_ = np.concatenate([x[2] for x in s]); c = np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]); ok = (np.einsum("ij,ij->i", c, n_.mean(1)) > 0).mean()
                q.append(f"{len(F)}тр/{len(g[li].materials)}мат y{F[..., 1].min():.2f}..{F[..., 1].max():.2f} норм{ok * 100:.0f}% uv{min(x[3].min() for x in s):.2f}..{max(x[3].max() for x in s):.2f}")
            print(n, gi, " | ".join(q))
    z = lambda g, l: np.concatenate([x[1] for x in soup(b, g, l, OFF)])[..., 2]      # all parts present: length of the wreck and distant LODs against the intact machine
    L0 = np.ptp(z(1, 0)); print("длина:", [f"{g}/{l} {np.ptp(z(g, l)):.1f}" for g in (1, 2) for l in range(len(b.geoms[g]))], "ОШИБКА: у LOD нет хвоста" if min(np.ptp(z(g, l)) for g in (1, 2) for l in range(len(b.geoms[g]))) < .85 * L0 else "все LOD полной длины")


if __name__ == "__main__":
    SC = scene(); measure(*SC[:3]); P.mkdir(exist_ok=True)
    with ProcessPoolExecutor(4) as ex: I = dict(ex.map(shot, J))
    def sheet(f, W, H, L):
        im = Image.new("RGB", (W, H)); [im.paste(I[n], xy) for n, xy in L]; im.save(P / f)
    I["main"].save(P / "1_general.png"); sheet("2_views.png", 1800, 1500, [("right", (0, 0)), ("fly", (900, 0)), ("side", (0, 560)), ("door", (0, 1040)), ("nose", (900, 1040))])
    sheet("3_seats.png", 1800, 2200, [("pilot", (0, 0)), ("copilot", (900, 0)), ("paxL", (0, 550)), ("paxR", (900, 550)), ("gunner", (0, 1100)), ("back", (900, 1100)), ("under", (0, 1650)), ("ear", (900, 1650))]); sheet("4_wreck_lods.png", 1800, 900, [("wreck", (0, 0)), ("lod1", (1050, 50)), ("lod2", (0, 500)), ("lod3", (600, 500)), ("lod4", (1200, 500))])
