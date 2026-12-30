"""The model for 3ds Max, Blender and other programs, read back from the finished game files -> mil_the_mi4/source/mil_the_mi4_obj.zip.
OBJ with one material file, textures as PNG, and the layers the outside sheet is made of. X is turned over, because the game is left-handed and these programs are not.
python3 mil_the_mi4/tools/export.py          the archive is read again and compared with the game files"""
import io, re, zipfile
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path
import numpy as np
from PIL import Image
import audit, cas, cas_check as CC, conf, falanga as F_, model as M, preview as V
from bake import OFF
from bf2map import colmesh as C, dds
from meshlib import Charts, Mesh, norm, pairs, weld

N = conf.N; ROOT = cas.ROOT / "mil_the_mi4"; OUT = ROOT / "source"; ZIP = OUT / f"{N}_obj.zip"; LAYERS = cas.ROOT / "work/mi4uv/layers.npz"
NAMES = {0: "hull", 1: "main_wheel_left", 2: "main_wheel_right", 3: "nose_wheel_left", 4: "nose_wheel_right", 5: "stick_captain", 6: "stick_copilot", 7: "fan"}
WHAT = [("hull", 1, range(5), OFF), ("cockpit_pilots", 0, [conf.PIT], OFF), ("cabin", 0, [conf.CABIN], OFF), ("wreck", 2, range(4), OFF)]
RACKS = ((cas.S5, "racks_s5"), (cas.AT, "racks_9m17_and_mixed"), (cas.AF, "racks_april_fools"))


def quads(P, N_, UV, part):
    """Faces as corner numbers: two triangles in one plane with a common longest side become one quad, if neither the UV nor the normals change across it."""
    i, a, j, b, same = pairs(weld(P, part, UV))[1]; n = norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); E = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); ok = ~same & ((n[i] * n[j]).sum(1) > np.cos(np.radians(1))) & (E[i, a] > .999 * E[i].max(1)) & (E[j, b] > .999 * E[j].max(1))
    ok &= (np.abs(N_[i, a] - N_[j, (b + 1) % 3]).max(1) < 2e-3) & (np.abs(N_[i, (a + 1) % 3] - N_[j, b]).max(1) < 2e-3); used = np.zeros(len(P), bool); F = []
    for x, y, p, q in zip(i[ok], a[ok], j[ok], b[ok]):
        if not used[x] and not used[p]: used[x] = used[p] = True; F.append((x * 3 + y, p * 3 + (q + 2) % 3, x * 3 + (y + 1) % 3, x * 3 + (y + 2) % 3))
    return F + [(t * 3, t * 3 + 1, t * 3 + 2) for t in np.nonzero(~used)[0]]


def obj(name, P, N_, UV, part, mats, M_, at=(0, 0, 0)):
    """Text of one file. Corners share points, so the mesh opens in one piece; hard edges live in the normals. Numbers of texture and normal are left out where there are none."""
    F = quads(P, N_, UV if UV is not None else np.zeros((len(P), 3, 2)), part); idx = lambda X, d: np.unique(np.round(X.reshape(-1, X.shape[-1]), d) + 0., axis=0, return_inverse=True)
    v, iv = idx((P + np.asarray(at)) * [-1, 1, 1], 6); n, in_ = idx(N_ * [-1, 1, 1], 4); L = [f"# Mi-4 for Project Reality: {name}", "mtllib mi4.mtl"] + ["v %.8g %.8g %.8g" % tuple(q) for q in v]          # to a thousandth of a millimetre: rounded more, the corners of needle-thin triangles fall together
    if UV is not None: t, it = idx(UV * [1, -1] + [0, 1], 6); L += ["vt %.6g %.6g" % tuple(q) for q in t]
    L += ["vn %.4g %.4g %.4g" % tuple(q) for q in n]; f = (lambda c: f"{iv[c] + 1}/{it[c] + 1}/{in_[c] + 1}") if UV is not None else (lambda c: f"{iv[c] + 1}//{in_[c] + 1}"); order = {}
    for q in F: order.setdefault((int(part[q[0] // 3]), int(M_[q[0] // 3])), []).append(q)
    for (p, m), fs in sorted(order.items()): L += [f"g {NAMES.get(p, 'part%d' % p) if name.startswith(('hull', 'cockpit', 'cabin')) else name}", f"usemtl {mats[m]}"] + ["f " + " ".join(f(c) for c in reversed(q)) for q in fs]
    return "\n".join(L) + "\n", len(P), len(F)


def from_mesh(a):
    name, m, g, l, off, at = a; X = audit.triangles(m, g, l, off); return name + ".obj", *obj(name, *X[:4], [q.maps[0].decode().split("/")[-1][:-4] for q in m.geoms[g][l].materials], X[4], at)


def from_col(name, k, q, mats, parts=((0, (0, 0, 0)),), cm=None, g=1):
    P, part, M_ = [], [], []
    for i, at in parts:
        for c in (cm.geoms[i][g] if q is None else [q]):
            if c.kind == k: P.append(c.verts[c.faces[:, :3]].astype(float)[:, ::-1] + at); part.append(np.full(len(c.faces), i)); M_.append(c.faces[:, 3].astype(int))
    P, part, M_ = map(np.concatenate, (P, part, M_)); n = np.repeat(norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]))[:, None], 3, 1); return name + ".obj", *obj(name, P, n, None, part, mats, M_)


def files():
    """(name, text, triangles, faces) of every OBJ."""
    b, r, t, *_ = CC.SC; J = [(f"{n}_lod{l}" if len(ls) > 1 else n, b, g, l, off, (0, 0, 0)) for n, g, ls, off in WHAT for l in ls] + [(f"{n}{s}_lod{l}", m, g, l, None, at) for n, m, at in (("main_rotor", r, M.HUB), ("tail_rotor", t, M.TAIL)) for g, s in ((0, ""), (1, "_spinning")) for l in range(len(m.geoms[g]))]
    for k, n in RACKS: m = V.load(cas.OUT / (k if k == cas.AF else "") / f"{k}_racks/meshes/{k}_racks.bundledmesh"); J += [(f"{n}_lod{l}", m, 0, l, None, (0, 0, 0)) for l in range(len(m.geoms[0]))]
    J += [(f"missile_9m17m_lod{l}", CC.SM[cas.MIS], 0, l, None, (0, 0, 0)) for l in range(len(CC.SM[cas.MIS].geoms[0]))]
    with ProcessPoolExecutor(8, mp_context=get_context("fork")) as ex: o = list(ex.map(from_mesh, J, chunksize=2))
    cm = C.parse((V.D / f"meshes/{N}.collisionmesh").read_bytes()); names = {int(i): n for i, n in re.findall(r"mapMaterial (\d+) (\S+)", (V.D / f"{N}.tweak").read_text())}; use = {0: "bullets", 1: "vehicles", 2: "soldiers"}
    for k, n in use.items(): o.append(from_col(f"collision_{n}", k, None, names, [(i, OFF[i] if i else (0, 0, 0)) for i in range(5)], cm)); o.append(from_col(f"collision_wreck_{n}", k, None, names, cm=cm, g=2))
    for q, n in RACKS[::2]:
        c = C.parse((cas.OUT / (q if q == cas.AF else "") / f"{q}_racks/meshes/{q}_racks.collisionmesh").read_bytes()); o += [from_col(f"collision_{n}_{u}", k, None, names, cm=c, g=0) for k, u in use.items()]
    m = M.outside(Charts(), 0); P = np.concatenate([q[0][..., :3] for q in m.hi]).astype(float); H = np.concatenate([q[0][..., 3:6] for q in m.hi]).astype(float); o.append(("detailed_mesh_for_the_bake.obj", *obj("detailed_mesh_for_the_bake", P, H, None, np.zeros(len(P), int), ["detail"], np.zeros(len(P), int)))); return o


def pictures():
    """(name, picture) of the textures and the layers of the outside sheet; and the text of the material file."""
    X = V.D / "textures"; R = cas.OUT / "textures"; o, mtl = [], ["# Mi-4 for Project Reality"]; rgb = lambda a: Image.fromarray(np.clip(np.round(a), 0, 255).astype(np.uint8))
    for p, normal, alpha in ((X / f"{N}_c.dds", f"{N}_b", None), (X / f"{N}_b.dds", None, "gloss"), (X / f"{N}_pit_c.dds", None, "gloss"), (X / f"{N}_cockpit_c.dds", None, "gloss"), (X / f"{N}_glass_c.dds", None, "opacity"), (X / f"{N}_rotor_c.dds", None, "opacity"), (R / f"{cas.A}_racks_c.dds", f"{cas.A}_racks_b", None), (R / f"{cas.A}_racks_b.dds", None, "gloss"), (F_.OUT / f"textures/{F_.N}_c.dds", f"{F_.N}_b", None), (F_.OUT / f"textures/{F_.N}_b.dds", None, "gloss")):
        a = dds.read(p); s = p.stem; o.append((f"textures/{s}.png", rgb(a[..., :3])))
        if alpha: o.append((f"textures/{s}_{alpha}.png", rgb(a[..., 3])))
        if s.endswith("_b"): continue
        mtl += ["", f"newmtl {s}", "Ka 0 0 0", "Kd 1 1 1", "Ks .1 .1 .1", "Ns 20", f"map_Kd textures/{s}.png"] + ([f"map_Bump textures/{normal}.png"] if normal else []) + ([f"map_d textures/{s}_opacity.png"] if alpha == "opacity" else [])
    for n, c in {"detail": (.75, .72, .62), "col_heli_normal": (.69, .72, .76), "col_heli_engine": (.96, .45, .19), "col_heli_flaps": (0, .72, .58), "col_heli_glass": (.15, .49, .88), "col_heli_rubber": (.95, .65, 0)}.items(): mtl += ["", f"newmtl {n}", "Kd %g %g %g" % c]
    if LAYERS.exists(): z = np.load(LAYERS); o += [(f"layers/{i + 1}_{n}.png", rgb(z[n])) for i, n in enumerate(("paint", "shade", "relief"))] + [("layers/uv_wireframe.png", wires())]
    return o, "\n".join(mtl) + "\n"


def wires(W=2048):
    """UV of the outside sheet as thin lines, all LODs of it that use the closest layout: a template for a new paint."""
    from PIL import ImageDraw
    X = audit.triangles(CC.SC[0], 1, 0, OFF); w = X[4] == [q.maps[0].decode().endswith(f"/{N}_c.dds") for q in CC.SC[0].geoms[1][0].materials].index(True); im = Image.new("L", (W * 2, W * 2), 0); d = ImageDraw.Draw(im)
    for t in (X[2][w] * W * 2): d.line([tuple(q) for q in t] + [tuple(t[0])], fill=255, width=2)
    return im.resize((W, W), Image.LANCZOS)


READ = """Mi-4 for Project Reality: the model for 3ds Max, Blender and other programs
===========================================================================

Everything here is read back from the finished game files, so it is what the game draws. The model itself is
written in Python (tools/ of the repository); there is no .max file.

Units: metres. Y is up, the nose looks to +Z, the left side of the helicopter is at +X.
In Blender import with "Forward: -Z, Up: Y". The origin lies on the axis of the main rotor.
All files fit together without moving anything.

hull_lod0 ... hull_lod4          outside, five LODs
cockpit_pilots, cabin            the two inner meshes
wreck_lod0 ... wreck_lod3        wreck
main_rotor_*, tail_rotor_*       standing and spinning rotors (spinning: hub and a disc)
racks_*                          CAS racks with the shut cabin door
missile_9m17m_lod0 ... lod3      the Falanga around its own middle; its places are in tools/cas.py (MISS)
collision_*                      bullets (col0), vehicles (col1), soldiers (col2); colours are materials
detailed_mesh_for_the_bake       lies on the hull, only for the normal map, never in the game

Groups are the moving parts. Triangles in one plane are joined to quads. Hard edges are in the normals:
keep custom normals when importing.

textures/   the sheets as PNG. The normal map is DirectX style (green points down the sheet):
            invert green for Blender. Gloss and opacity are separate grey pictures.
layers/     what the colour of the hull is made of: paint x shade x relief (multiply; relief 128 = no change).
            Paint something new on 1_paint.png, lay 2 and 3 over it, and seams, rivets and shade stay.

The gondola gun is left out: its mesh is ours, but its texture is the stock Berezin sheet of Project Reality.
The Vietnamese paint uses the same UV: objects/vehicles/air/nva_the_mi4/textures.
"""


def check(o):
    """Reads the archive again and compares it with what went in."""
    z = zipfile.ZipFile(ZIP); bad = []
    for name, _, tri, faces in o:
        v, n, F = [], [], []
        for s in z.read(name).decode().splitlines():
            if s.startswith("v "): v.append([float(x) for x in s.split()[1:]])
            elif s.startswith("vn"): n.append([float(x) for x in s.split()[1:]])
            elif s.startswith("f "): F.append([[int(x or 0) for x in q.split("/")] for q in s.split()[1:]])
        v, n = np.array(v), np.array(n); T = np.array([[q[0], q[i], q[i + 1]] for q in F for i in range(1, len(q) - 1)]) - 1; P = v[T[..., 0]]; f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); a = np.linalg.norm(f, axis=1) / 2; back = ((f * n[T[..., 2]].sum(1)).sum(1) < 0) & (a > 1e-7)
        if len(T) != tri or len(F) != faces or a[back].sum() > .001 * a.sum(): bad.append((name, len(T), tri, len(F), faces, float(a[back].sum() / a.sum())))
    print("read again: %d files, %s triangles | %s" % (len(o), f"{sum(q[2] for q in o):,}".replace(",", " "), "RESULT: clean" if not bad else f"RESULT: PROBLEMS {bad}")); return bad


if __name__ == "__main__":
    CC.setup(); OUT.mkdir(exist_ok=True); o = files(); pics, mtl = pictures()
    with zipfile.ZipFile(ZIP, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("README.txt", READ.replace("\n", "\r\n")); z.writestr("mi4.mtl", mtl); [z.writestr(n, t) for n, t, *_ in o]
        for n, im in pics: b = io.BytesIO(); im.save(b, "png", optimize=True); z.writestr(zipfile.ZipInfo(n, (2020, 1, 1, 0, 0, 0)), b.getvalue(), zipfile.ZIP_STORED)
    print("archive:", ZIP.relative_to(cas.ROOT), "%.1f MB" % (ZIP.stat().st_size / 1e6), "|", ", ".join(f"{n[:-4]} {t} ({f} faces)" for n, _, t, f in o[:7])); raise SystemExit(bool(check(o)))
