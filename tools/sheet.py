"""Model sheet: what a reviewer of a model asks for, counted in the finished files -> mil_the_mi4/MODEL_SHEET.md and preview/sheet.
Project Reality wants wireframe, edged faces and plain shots from the top, side and front, each with its triangle count, and the UV of everything (RealityDocs, Guidelines for Community Assets).
python3 mil_the_mi4/tools/sheet.py [numbers | names of pictures ...]          without names: the document and all pictures"""
import re, sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import audit, cas, cas_check as CC, conf, falanga as F, hipoly, model as M, preview as V, wire as W
from bake import OFF
from bf2map import colmesh as C, dds
from meshlib import Charts, Mesh, raster, norm, weld, pairs, corner, A
from lods import count

DOCS = "https://realitymod.gitlab.io/public/RealityDocs/"; N = conf.N; ROOT = cas.ROOT / "mil_the_mi4"; D = ROOT / "preview/sheet"; DOC = ROOT / "MODEL_SHEET.md"; RK = {k: cas.OUT / (k if k == cas.AF else "") / f"{k}_racks" for k in cas.ALL}
INK, SOFT, PAPER = (28, 30, 34), (92, 97, 104), (246, 246, 246); font = lambda s: ImageFont.load_default(size=s)
RAMP = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in ("cce3fd", "b6d5f8", "9dc8f7", "84b9f3", "6aabf1", "519ced", "338ced", "257de0", "2370cd", "1b64be", "1757ac", "0f4a96", "0e3d7e")], float)          # one hue, light to dark: more pixels, darker
LOW, HIGH = 50., 800.          # ends of the density scale, px per metre
GAP = [int(x) for x in re.findall(r"smallest gap (\d+) px", (cas.ROOT / "work/mi4log/uvmap.txt").read_text())]; assert len(GAP) == 5, "run uvmap.py into work/mi4log/uvmap.txt first, all.sh does it"          # free pixels between UV pieces, measured: outside, cabin, cockpit, racks, missile
big = lambda n: f"{n:,}".replace(",", " ")


# ---- numbers ----------------------------------------------------------------------------------------------------------------------------------
def polygons(P, N_, UV, part, M_):
    """Faces as a modelling program counts them: two triangles in one plane with a common longest side are one quad."""
    v = weld(P, part, UV); (i, a, j, b, same) = pairs(v)[1]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n = norm(n); E = np.linalg.norm(np.roll(P, -1, 1) - P, axis=2); ok = ~same & ((n[i] * n[j]).sum(1) > np.cos(np.radians(1))) & (E[i, a] > .999 * E[i].max(1)) & (E[j, b] > .999 * E[j].max(1)); used = np.zeros(len(P), bool); k = 0
    for x, y in zip(i[ok], j[ok]):
        if not used[x] and not used[y]: used[x] = used[y] = True; k += 1
    return len(P) - k


def level(m, g, l, off=None):
    q = m.geoms[g][l].materials; return dict(tris=sum(x.inum for x in q) // 3, vertices=sum(x.vnum for x in q), calls=len(q), polys=polygons(*audit.triangles(m, g, l, off)))


def meshes():
    """[(name, key of its distances, levels)] in the order of the document."""
    b, r, t, *_ = CC.SC; gun = V.load(V.D / f"{N}_ubt/meshes/{N}_ubt.bundledmesh"); rk = [(n, "racks", V.load(RK[k] / f"meshes/{k}_racks.bundledmesh"), 0, range(4)) for k, n in ((cas.S5, "Racks and shut door, S-5"), (cas.AT, "Racks and shut door, 9M17 and mixed, with the sight"), (cas.AF, "Racks and shut door, April Fools"))] + [("Missile 9M17M", "missile", CC.SM[cas.MIS], 0, range(4))]
    return [("Hull, outside", "hull", b, 1, range(5)), ("Main rotor, standing", "main", r, 0, range(4)), ("Main rotor, spinning", "main", r, 1, range(4)), ("Tail rotor, standing", "tail", t, 0, range(3)), ("Tail rotor, spinning", "tail", t, 1, range(3)), ("Gondola gun", "gun", gun, 1, range(3)), *rk, ("Pilots' cockpit", None, b, 0, [conf.PIT]), ("Cabin, from the passenger seats", None, b, 0, [conf.CABIN]), ("Wreck", "wreck", b, 2, range(4))]


def distances():
    read = lambda p: p.read_text(); f = lambda t, g: [0, *map(int, re.findall(rf"(?i)setSubGeometryLodDistance {g} \d (\d+)", t))]; hull = read(V.D / f"{N}.tweak")
    return dict(hull=f(hull, 1), wreck=f(hull, 2), main=f(read(V.D / f"{N}_mainrotor/{N}_mainrotor.tweak"), 0), tail=f(read(V.D / f"{N}_tailrotor/{N}_tailrotor.tweak"), 0), gun=f(read(V.D / f"{conf.GUN}/{conf.GUN}.tweak"), 1), racks=f(read(RK[cas.S5] / f"{cas.S5}_racks.tweak"), 0), missile=f(read(F.OUT / f"{F.GEO}.tweak"), 0))


SHEETS = [("Outside", f"{N}_c.dds", 1, 0, OFF), ("Pilots' cockpit", f"{N}_pit_c.dds", 0, conf.PIT, OFF), ("Cabin", f"{N}_cockpit_c.dds", 0, conf.CABIN, OFF), ("CAS racks", f"{cas.A}_racks_c.dds", None, 0, None), ("Missile", f"{F.N}_c.dds", None, 0, None)]


def unfold(i):
    """UV of one sheet: triangles of its closest LOD that use it, and the usual measures."""
    n, t, g, l, off = SHEETS[i]; m = CC.SC[0] if g is not None else CC.SM[cas.MIS] if t.startswith(F.N) else V.load(RK[cas.AT] / f"meshes/{cas.AT}_racks.bundledmesh"); g = g or 0; X = audit.triangles(m, g, l, off); w = X[4] == [q.maps[0].decode().endswith("/" + t) for q in m.geoms[g][l].materials].index(True); P, N_, UV, part, _ = (x[w] for x in X)
    b = next(ROOT.rglob("objects/**/" + t)).read_bytes(); h = audit.dds(b); o, den = audit.layout(P, UV, part, h["w"], h["h"]); return n, t, h, o, (P, N_, UV, den)


HOLDS = {f"{N}_c.dds": "hull, rotors, legs: colour with baked shade", f"{N}_b.dds": "hull: normals in RGB, gloss in alpha", f"{N}_pit_c.dds": "pilots' cockpit: colour, gloss in alpha", f"{N}_cockpit_c.dds": "cabin and what is seen of the cockpit from outside: colour, gloss in alpha", f"{N}_rotor_c.dds": "discs of the spinning rotors: opacity in alpha",
         f"{N}_glass_c.dds": "glass: opacity in alpha", f"{cas.A}_racks_c.dds": "CAS racks, sight and shut door: colour", f"{cas.A}_racks_b.dds": "CAS racks: normals, gloss in alpha", f"{F.N}_c.dds": "missile: colour", f"{F.N}_b.dds": "missile: normals, gloss in alpha", "nva_the_mi4_c.dds": "Vietnamese paint of the hull, same UV", "nva_ahe_mi4_racks_c.dds": "Vietnamese paint of the racks, same UV"}
PARTS = [(0, "Hull", "fixed"), (1, "Left main wheel, piston, axle", "spring"), (2, "Right main wheel, piston, axle", "spring"), (3, "Left nose wheel, fork", "spring, turns with the rudder"), (4, "Right nose wheel, fork", "spring, turns with the rudder"), (5, "Captain's stick", "moves with the controls"), (6, "Co-pilot's stick", "moves with the controls"), (7, "Blades of the co-pilot's fan", "spin")]


def table(head, rows, right=1): return "\n".join(["| " + " | ".join(head) + " |", "|" + "|".join("---" if i < right else "---:" for i in range(len(head))) + "|", *("| " + " | ".join(str(x) for x in r) + " |" for r in rows)])


def numbers():
    """The document."""
    ms = meshes(); dist = distances(); b, r, t, *_ = CC.SC
    with ProcessPoolExecutor(8, mp_context=get_context("fork")) as ex: L = list(ex.map(one_level, [(i, l) for i, q in enumerate(ms) for l in q[4]])); U = list(ex.map(unfold, range(len(SHEETS))))
    lv = {}; [lv.setdefault(i, []).append(x) for (i, _), x in L]; tri = {n: [x["tris"] for x in lv[i]] for i, (n, *_) in enumerate(ms)}; hull = tri["Hull, outside"]; P = V.soup(b, 1, 0, OFF); X = np.concatenate([q[1] for q in P]).reshape(-1, 3); size = np.ptp(X, axis=0)
    gun = tri["Gondola gun"]; at = lambda v, l: v[min(l, len(v) - 1)]; base = [sum(at(tri[n], l) for n in ("Hull, outside", "Main rotor, standing", "Tail rotor, standing", "Gondola gun")) for l in (0, 1)]; rk = {cas.S5: "Racks and shut door, S-5", cas.AT: "Racks and shut door, 9M17 and mixed, with the sight", cas.MX: "Racks and shut door, 9M17 and mixed, with the sight", cas.AF: "Racks and shut door, April Fools"}
    whole = [("`mil_the_mi4`", "transport", *base)] + [(f"`{k}`", w, *[base[l] + at(tri[rk[k]], l) + sum(at(count(CC.SM[n], 0), l) * len(p) for n, p in CC.items(k)) for l in (0, 1)]) for k, w in ((cas.S5, "4 rocket pods"), (cas.AT, "4 missiles"), (cas.MX, "2 pods, 2 missiles"), (cas.AF, "40 pods"))]
    tex = sorted((p.name, audit.dds(p.read_bytes())) for p in (ROOT / "objects").rglob("*.dds")); mb = lambda *k: sum(p.stat().st_size for p in (ROOT / "objects").rglob("*.dds") if p.name.startswith(k)) / 2 ** 20; cm = C.parse((V.D / f"meshes/{N}.collisionmesh").read_bytes()); faces = lambda q, k: next((len(c.faces) for c in q if c.kind == k), 0); body = cm.geoms[0]; names = dict(re.findall(r"mapMaterial (\d+) (\S+)", (V.D / f"{N}.tweak").read_text()))
    hp = sum(len(q[0]) for q in M.outside(Charts(), 0).hi); mats = lambda g, l: ", ".join(f"`{q.maps[0].decode().split('/')[-1][:-4]}` ({q.technique.decode() or 'default'}{', blended' if q.alphamode else ''})" for q in b.geoms[g][l].materials); o0 = U[0][3]; hy = lambda y: f"{y:.2f}"
    rcol = lambda p: C.parse(p.read_bytes()).geoms[0][0]; rs, ra = (rcol(RK[k] / f"meshes/{k}_racks.collisionmesh") for k in (cas.S5, cas.AF)); mr = rcol(V.D / f"{N}_mainrotor/meshes/{N}_mainrotor.collisionmesh")
    doc = f"""# Mi-4: model sheet

Numbers and pictures for whoever reviews the model. All of it is counted in the finished game files by [`tools/sheet.py`](tools/sheet.py), so it matches what is in `objects/`. Nothing here is a game screenshot. How the helicopter is built, installed and tested is in [README.md](README.md).

## At a glance

{table(("", ""), [
    ("Triangles, hull outside, LOD0 to LOD4", f"**{' / '.join(big(x) for x in hull)}**"), ("Whole transport with rotors and gun, LOD0", big(base[0])), ("Pilots' cockpit, a mesh of its own", big(tri["Pilots' cockpit"][0])), ("Polygons, hull LOD0 (quads and triangles)", big(lv[0][0]["polys"])), ("Vertices in the file, hull LOD0", big(lv[0][0]["vertices"])),
    ("Textures of the hull", "2048×2048 colour (DXT1), 1024×1024 normals with gloss in alpha (DXT5)"), ("Texture memory, transport", f"{mb(N):.1f} MB with mipmaps, everything included"), ("Texture density outside", f"{o0['den50']:.0f} pixels per metre (median)"), ("UV of the hull", f"one sheet, {o0['islands']} pieces, at least {GAP[0]} px apart"), ("Draw calls, hull", " / ".join(str(x["calls"]) for x in lv[0]) + ", LOD0 to LOD4"),
    ("Wreck", " / ".join(big(x) for x in tri["Wreck"])), ("Collision: bullets / vehicles / soldiers", " / ".join(big(faces(body[1], k)) for k in (0, 1, 2)) + " triangles"), ("Baked from a detailed mesh", f"{big(hp)} triangles: louvres, window rubber, grille ribs, bolt heads"), ("Skinned characters, animation files", "none")], 2)}

## What PR asks for and where it is

From the [Guidelines for Community Assets]({DOCS}guidelines/community-assets.html) and the [LOD guidelines]({DOCS}modding/objects/optimization/cull-and-lod-distances.html).

{table(("PR asks for", "Here"), [
    ("Wireframe, edged faces and plain views from the side, top and front", "[wireframe](preview/sheet/3_wireframe.png), [edged faces](preview/sheet/2_edged.png), [plain](preview/sheet/1_plain.png)"), ("Triangle count beside every picture", "written in the pictures"), ("UV of every object", "[outside](preview/uv/mil_the_mi4_c_lines.png), [cockpit](preview/uv/mil_the_mi4_pit_c_lines.png), [cabin](preview/uv/mil_the_mi4_cockpit_c_lines.png), [racks](preview/uv/mil_ahe_mi4_racks_c_lines.png), [missile](preview/uv/ru_at_9m17m_c_lines.png)"),
    ("Few texture sheets, UV space used", "the hull has one 2048 sheet"), ("At least 3 px between UV pieces", f"{min(GAP)} px or more between parts, 3 px or more between the faces of one part"), ("Last LOD under 300 triangles, with one material", f"hull {tri['Hull, outside'][-1]}, wreck {tri['Wreck'][-1]}"), ("Simple collision for vehicles and soldiers", f"{faces(body[1], 1)} and {faces(body[1], 2)} triangles"),
    ("The shape of the real machine", "drawn from about 60 photos of preserved machines; [sizes below](#size)"), ("Layered source of the textures (`.psd`)", "no `.psd`; paint, shade and relief are separate PNG layers in [`source`](source)"), ("Source file of 3ds Max", "none, the model is a Python script; every mesh is in [`source`](source) as OBJ")], 2)}

## Pictures

Every picture carries its own triangle count. Plain faces show smoothing errors, edged faces and the wireframe show mesh errors.

| | |
|---|---|
| ![Plain](preview/sheet/1_plain.png) Plain, the normals of the model | ![Edged faces](preview/sheet/2_edged.png) Edged faces |
| ![Wireframe](preview/sheet/3_wireframe.png) Wireframe | ![LODs](preview/sheet/4_lods.png) All LODs, and their real size on the screen |
| ![Wreck](preview/sheet/5_wreck.png) Wreck | ![Collision](preview/sheet/6_collision.png) Collision meshes |
| ![Checker](preview/sheet/7_checker.png) Checker: stretch and direction of the UV | ![Density](preview/sheet/8_density.png) Texture density |
| ![Seams](preview/sheet/9_seams.png) Where the UV is cut | ![Moving parts](preview/sheet/10_parts.png) Moving parts |
| ![Bake](preview/sheet/11_bake.png) Detailed mesh and what is baked from it | ![Textures](preview/sheet/12_textures.png) Texture sheets |
| ![Missile](preview/sheet/13_missile.png) The missile, all its LODs | |

More: [wireframes in large size](preview/wireframe), [UV layouts](preview/uv), [all versions](preview/types), [cockpit](preview/5_cockpit.png), [details](preview/6_details.png).

## Triangles

{table(("Part", "LOD0", "LOD1", "LOD2", "LOD3", "LOD4"), [(n, *(big(x) for x in tri[n]), *[""] * (5 - len(tri[n]))) for n, *_ in ms])}

Metres from which each LOD is shown:

{table(("Part", "LOD0", "LOD1", "LOD2", "LOD3", "LOD4"), [(n, *dist[k], *[""] * (5 - len(dist[k]))) for n, k in (("Hull", "hull"), ("Main rotor", "main"), ("Tail rotor", "tail"), ("Gondola gun", "gun"), ("CAS racks", "racks"), ("Missile 9M17M", "missile"), ("Wreck", "wreck"))])}

Whole aircraft, with rotors, gun, racks and weapons. The Vietnamese versions have the same counts.

{table(("Version", "Armament", "LOD0", "LOD1"), [(a, w, big(x), big(y)) for a, w, x, y in whole], 2)}

Closest LOD of each part, as other programs count it:

{table(("Part", "Triangles", "Polygons", "Vertices", "Draw calls"), [(n, big(x["tris"]), big(x["polys"]), big(x["vertices"]), x["calls"]) for i, (n, *_) in enumerate(ms) for x in lv[i][:1]])}

A polygon is a quad or a single triangle: two triangles in one plane with a common longest side count as one quad. Vertices are those in the file, where UV cuts and hard edges double them.

## Textures

{table(("File", "Holds", "Size", "Format", "Mipmaps", "KB"), [(f"`{n}`", HOLDS.get(n, ""), f"{h['w']}×{h['h']}", h["fmt"], h["mips"], h["kb"]) for n, h in tex], 2)}

The transport uses {mb(N):.1f} MB, the CAS versions add {mb(cas.A, F.N):.1f} MB, the Vietnamese paint {mb("nva_"):.1f} MB. The gun uses the stock `berezin` textures of PR. All sheets are powers of two with full mipmaps. There is no thermal texture: no hull of a PR helicopter has one either.

## UV

{table(("Sheet", "Pieces", "Filled", "Used twice", "Mirrored", "Stretched over 1.5×", "px per metre: lowest 5 %", "median", "highest 5 %"), [(n, o["islands"], f"{o['fill']:.0f} %", f"{o['shared']:.0f} %", f"{o['mirrored']:.0f} %", f"{o['stretch']:.1f} %", f"{o['den5']:.0f}", f"{o['den50']:.0f}", f"{o['den95']:.0f}") for n, _, _, o, _ in U])}

- One UV channel. Pieces of different parts are at least {GAP[0]} px apart outside, {GAP[2]} in the pilots' cockpit, {GAP[1]} in the cabin, {GAP[3]} on the racks and {GAP[4]} on the missile; faces of one part at least 3 px. Closer are only strips of one unrolled pipe or strap, where a strip that nobody sees was cut out between them: the paint runs on there, so nothing can bleed. PR asks for 3 ([Texture Bleeding]({DOCS}modding/texturing/bleeding.html)). `tools/uvmap.py` measures it in the finished files.
- "Filled" counts the closest LOD only. The rest of the outside sheet belongs to the rotors, distant LODs and the wreck.
- "Used twice" are small parts that come in pairs (wheels, struts, bolts). The two sides of the hull have UV of their own, so numbers and wear can differ.
- All LODs and the wreck share one layout.

| | |
|---|---|
| ![Outside](preview/uv/mil_the_mi4_c_lines.png) Outside | ![Racks](preview/uv/mil_ahe_mi4_racks_c_lines.png) CAS racks and door |
| ![Cockpit](preview/uv/mil_the_mi4_pit_c_lines.png) Pilots' cockpit | ![Cabin](preview/uv/mil_the_mi4_cockpit_c_lines.png) Cabin |

The same over the textures: [outside](preview/uv/mil_the_mi4_c_uv.png), [cockpit](preview/uv/mil_the_mi4_pit_c_uv.png), [cabin](preview/uv/mil_the_mi4_cockpit_c_uv.png), [racks](preview/uv/mil_ahe_mi4_racks_c_uv.png), [missile](preview/uv/ru_at_9m17m_c_uv.png). The layout of the missile: [lines](preview/uv/ru_at_9m17m_c_lines.png).

## Materials

{table(("Mesh", "Materials"), [("Hull, LOD0 to LOD2", mats(1, 0)), ("Hull, LOD3 and LOD4", mats(1, 4)), ("Pilots' cockpit", mats(0, conf.PIT)), ("Cabin", mats(0, conf.CABIN)), ("Wreck, LOD0", mats(2, 0) + ", with the stock `prwreck_w`")], 2)}

All use `BundledMesh.fx`.

## Collision

{table(("Mesh", "Bullets (col0)", "Vehicles (col1)", "Soldiers (col2)"), [("Hull", *(big(faces(body[1], k)) for k in (0, 1, 2))), ("Each wheel", *(faces(cm.geoms[1][1], k) for k in (0, 1, 2))), ("Main rotor", *(faces(mr, k) for k in (0, 1, 2))), ("Racks, S-5, 9M17 and mixed", *(faces(rs, k) for k in (0, 1, 2))), ("Racks, April Fools", *(faces(ra, k) for k in (0, 1, 2))), ("Wreck", *(big(faces(body[2], k)) for k in (0, 1, 2)))])}

Materials: {", ".join(f"{i} `{n}`" for i, n in sorted(names.items()))}. The doorway of the transport is open for bullets and shut for soldiers. PR helicopters have a median of 4 143 / 92 / 180. Each wheel touches the ground with one small triangle (col1), like the wheels and skids of PR helicopters (Chinook: 224 / 1).

## Size

{table(("", "Model", "Real Mi-4"), [("Length with turning rotors", f"{M.R_MAIN - M.TAIL[2] + M.R_TAIL:.2f} m", "25.02 m"), ("Main rotor", f"{2 * M.R_MAIN:.1f} m", "21.0 m"), ("Tail rotor", f"{2 * M.R_TAIL:.1f} m", "3.6 m"), ("Fuselage", f"{size[2]:.2f} m", "16.79 m"), ("Track of the main wheels", f"{2 * M.MAIN[0]:.2f} m", "3.82 m")])}

One unit is one metre. Y points up, Z forward, the origin lies on the axis of the main rotor.

## Moving parts

{table(("Part of the mesh", "What", "How it moves", "Pivot x / y / z"), [(i, n, h, "0 / 0 / 0" if not i else " / ".join(hy(x) for x in OFF[i])) for i, n, h in PARTS], 4)}

The braces and the hose of each leg are skinned between the hull and the wheel, so they stretch when the leg moves. Both rotors are objects of their own.

## Source

The model is written in Python: [`tools/model.py`](tools/model.py) (shape), [`tools/pit.py`](tools/pit.py) (cockpit), [`tools/paint.py`](tools/paint.py) (textures). There is no `.max` or layered `.psd` file. For a look in 3ds Max or Blender, [`source/mil_the_mi4_obj.zip`](source) has every LOD, the cockpit, wreck, collision meshes and the detailed mesh as OBJ, with the textures as PNG. The colour of the hull is also there in layers (paint, shade, relief), so it can be repainted in Photoshop or GIMP. [`tools/export.py`](tools/export.py) makes the archive and compares it with the game files.
"""
    DOC.write_text(doc, encoding="utf-8"); print("document:", DOC.relative_to(cas.ROOT)); return tri


def one_level(a): i, l = a; n, _, m, g, _ = meshes()[i]; return (i, l), level(m, g, l, OFF if m is CC.SC[0] else None)


# ---- pictures ---------------------------------------------------------------------------------------------------------------------------------
C0, H0 = (0, .55, -4.05), 6.2          # middle and height of the hull with wheels and fin
ANGLES = dict(left=((-40, *C0[1:]), C0, dict(ortho=H0)), top=((0, 40, C0[2]), (0, 0, C0[2]), dict(ortho=5.4, up=(1, 0, 0))), front=((.001, .55, 40), (0, .55, 0), dict(ortho=H0)), quarter=((-8.2, 2.6, 9.4), (.1, .15, -2.2), dict(fov=40)))


def label(im, title, sub="", h=66):
    o = Image.new("RGB", (im.width, im.height + h), PAPER); o.paste(im, (0, h)); d = ImageDraw.Draw(o); d.text((18, 8), title, font=font(26), fill=INK); d.text((18, 39), sub, font=font(18), fill=SOFT); return o


def board(cells, cols, gap=14, back=(222, 225, 229)):
    """Pictures of one size in a grid."""
    w, h = max(c.width for c in cells), max(c.height for c in cells); n = -(-len(cells) // cols); o = Image.new("RGB", (cols * w + (cols + 1) * gap, n * h + (n + 1) * gap), back); [o.paste(c, (gap + (i % cols) * (w + gap), gap + i // cols * (h + gap))) for i, c in enumerate(cells)]; return o


def hull(l=0, g=1): return V.soup(CC.SC[0], g, l, OFF)
def ship(l=0): b, r, t, _, gun = CC.SC; return hull(l) + V.soup(r, 0, min(l, 3), at=M.HUB) + V.soup(t, 0, min(l, 2), at=M.TAIL) + (gun if l < 2 else [])
size_ = lambda s: sum(len(q[1]) for q in s if q[0] != "disk")


def mesh_views(style, title):
    s, w = hull(), ship(); q = "Hull, LOD0: %s triangles" % big(size_(s)); f = lambda n, S_, W_, H_: label(W.wire(S_, *ANGLES[n][:2], W_, H_, style=style, **ANGLES[n][2]), {"left": "Left", "top": "Top", "front": "Front", "quarter": "Whole transport"}[n], q if n != "quarter" else "With rotors and gun: %s triangles" % big(size_(w))); g = 14
    a, t, c, d = f("left", s, 2000, 700), f("top", s, 2000, 610), f("front", s, 760, 760), f("quarter", w, 1226, 760); o = Image.new("RGB", (2000 + 2 * g, a.height + t.height + c.height + 4 * g), (222, 225, 229)); o.paste(a, (g, g)); o.paste(t, (g, a.height + 2 * g)); y = a.height + t.height + 3 * g; o.paste(c, (g, y)); o.paste(d, (g + 760 + g, y)); return o


def lods():
    """Every LOD with its edges, and below it the size it has on a screen of 1080 lines where it appears."""
    dist = distances()["hull"]; c = []
    for l in range(5):
        s = ship(l); im = W.wire(s, (-8.2, 2.6, 9.4), (.1, .15, -2.2), 760, 470, fov=42); t = np.array([.1, .15, -4.]); e = norm(A(-.6, .16, .7)); far = max(dist[l], 18); small = V.view(s, t + e * far, t, 760, 420, fov=float(np.degrees(2 * np.arctan(np.tan(np.radians(27)) * 420 / 1080))), tex=CC.TX, bg=(196, 205, 212))
        o = Image.new("RGB", (760, 470 + 420 + 34), PAPER); o.paste(im, (0, 0)); o.paste(small, (0, 504)); ImageDraw.Draw(o).text((18, 477), f"on the screen at {far} m", font=font(18), fill=SOFT); c.append(label(o, f"LOD{l}" + (f", from {dist[l]} m" if l else ", up to 30 m"), "hull %s triangles, with rotors and gun %s" % (big(count(CC.SC[0], 1)[l]), big(size_(s)))))
    return board(c, 5)


def wreck():
    d = distances()["wreck"]; dark = dict(ext=(CC.TX["ext"][0] * [.45, .43, .42, 1], CC.TX["ext"][1]), int=(CC.TX["int"][0] * [.4, .4, .4, 1], None)); n = count(CC.SC[0], 2); e, t = (-9, 2.5, 8), (0, -.6, -2.5)
    c = [label(V.view(hull(0, 2), e, t, 980, 560, fov=40, tex=dark), "Wreck, LOD0", big(n[0]) + " triangles, stock prwreck_w texture not shown"), label(V.view(hull(0, 2), (8.5, 2.2, -9), t, 980, 560, fov=40, tex=dark), "Wreck, LOD0", "from the other side")] + [label(W.wire(hull(l, 2), e, t, 980, 560, fov=40), f"Wreck, LOD{l}" + (f", from {d[l]} m" if l else ""), big(n[l]) + " triangles") for l in range(4)]; return board(c, 3)


KIND = {0: "Bullets (col0)", 1: "Vehicles (col1)", 2: "Soldiers (col2)"}; MCOL = {"col_heli_normal": (176, 184, 194), "col_heli_engine": (244, 114, 48), "col_heli_flaps": (0, 184, 148), "col_heli_glass": (37, 125, 224), "col_heli_rubber": (242, 166, 0)}


def collision():
    cm = C.parse((V.D / f"meshes/{N}.collisionmesh").read_bytes()); names = dict(re.findall(r"mapMaterial (\d+) (\S+)", (V.D / f"{N}.tweak").read_text())); c = []
    for k in range(3):
        s, n, used = [], 0, set()
        for part, g in enumerate(cm.geoms):
            for q in (g[1] if len(g) > 1 else []):
                if q.kind != k: continue
                T = q.verts[q.faces[:, :3]].astype(float)[:, ::-1] + (OFF[part] if part else 0); n += len(T); f = norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]))[:, None].repeat(3, 1)
                for x in np.unique(q.faces[:, 3]): j = q.faces[:, 3] == x; s.append((names[str(x)], T[j], f[j], np.zeros((j.sum(), 3, 2)))); used.add(names[str(x)])
        im = W.wire(s, (-8.2, 2.6, 9.4), (.1, .15, -2.2), 980, 620, fov=40, paint={x: (lambda uv, v=MCOL[x]: np.broadcast_to(np.array(v, float), (len(uv), 3))) for x in used}); d = ImageDraw.Draw(im); y = 14
        for x in sorted(used): d.rectangle((16, y + 3, 34, y + 21), fill=MCOL[x]); d.text((44, y), x, font=font(18), fill=INK); y += 28
        c.append(label(im, KIND[k], f"{big(n)} triangles with wheels" if k < 2 else f"{big(n)} triangles, doorway shut"))
    return board(c, 3)


def squares(w, h, step=64):
    """Checker with a letter-free direction mark: one corner of every other square is cut, so mirrored and turned pieces show."""
    def f(uv):
        x, y = uv[:, 0] % 1 * w / step, uv[:, 1] % 1 * h / step; a = (np.floor(x) + np.floor(y)) % 2; c = np.where(a[:, None] > 0, A(236, 238, 240)[None], A(120, 128, 138)[None]); m = (a > 0) & (x % 1 < .45) & (y % 1 < .45); c[m] = (226, 90, 60); return c
    return f


def eyes(): return [(-7.4, 2.0, 7.6), (-.1, .05, -1.4), dict(fov=40)], [(7.0, -.6, -8.6), (.1, .1, -3.2), dict(fov=44)], [(-.45, 1.75, .62), (.12, 1.02, 1.9), dict(fov=70)]


def checker():
    a, b, c = eyes(); K = dict(ext=squares(2048, 2048), int=squares(1024, 1024), pit=squares(2048, 1024), rack=squares(512, 512), **{cas.MIS: squares(512, 256)}); f = lambda s, e, t, k: W.wire(s, e, t, 980, 620, paint=K, width=0, **k); cab = V.soup(CC.SC[0], 0, conf.CABIN, OFF)
    return board([label(f(hull(), *a), "Outside, left", "one square = 64 px, 35 cm on the skin"), label(f(hull(), *b), "Outside, right and rear", "red corner: top left of the square on the texture"), label(f(V.soup(CC.SC[0], 0, conf.PIT, OFF), *c), "Pilots' cockpit", "one square = 64 px"), label(f(cab, (-.30, .285, -1.63), (.5, -.1, .9), dict(fov=70)), "Cabin", "one square = 64 px"), label(f(CC.whole(cas.MX), (-6.2, 1.2, 6.2), (-1.2, .1, .4), dict(fov=30)), "CAS racks, 9M17 and S-5", "one square = 64 px; the pod is a stock PR mesh"), label(f(CC.whole(cas.MX), (-3.6, .75, 1.9), (-1.65, -.2, .30), dict(fov=36)), "CAS racks, closer", "one square = 64 px")], 3)


def heat(uv): q = np.clip(np.log(np.maximum(uv[:, 0], 1) / LOW) / np.log(HIGH / LOW), 0, 1) * (len(RAMP) - 1); i = np.minimum(q.astype(int), len(RAMP) - 2); return RAMP[i] + (RAMP[i + 1] - RAMP[i]) * (q - i)[:, None]


def scaled(g, l, m=None, off=OFF):
    """Parts of a level with the density in the place of the UV."""
    o = []
    for q in (m or CC.SC[0]).geoms[g][l].materials:
        t = q.maps[0].decode().split("/")[-1]; k = V.kind(q)
        if k in ("glass", "disk"): continue
        h = audit.dds(next(ROOT.rglob("objects/**/" + t)).read_bytes()); P, N_, UV, _, M_ = audit.triangles(m or CC.SC[0], g, l, off); w = M_ == (m or CC.SC[0]).geoms[g][l].materials.index(q); P, N_, UV = P[w], N_[w], UV[w] * [h["w"], h["h"]]
        e = lambda X: X[:, 1] - X[:, 0]; f = lambda X: X[:, 2] - X[:, 0]; a3 = np.linalg.norm(np.cross(e(P), f(P)), axis=1); a2 = np.abs(e(UV)[:, 0] * f(UV)[:, 1] - e(UV)[:, 1] * f(UV)[:, 0]); d = np.sqrt(a2 / np.maximum(a3, 1e-12)); o.append((k, P, N_, np.repeat(np.stack([d, 0 * d], 1)[:, None], 3, 1)))
    return o


def density():
    a, b, c = eyes(); K = dict(ext=heat, int=heat, pit=heat); f = lambda s, e, t, k: W.wire(s, e, t, 980, 620, paint=K, width=0, **k); o = board([label(f(scaled(1, 0), *a), "Outside, left", "pixels of the texture per metre"), label(f(scaled(1, 0), *b), "Outside, right and rear", "pixels of the texture per metre"), label(f(scaled(0, conf.PIT), *c), "Pilots' cockpit", "pixels of the texture per metre")], 3)
    s = Image.new("RGB", (o.width, 96), PAPER); d = ImageDraw.Draw(s); x0, w = 34, 900; [d.line((x0 + i, 20, x0 + i, 46), fill=tuple(int(v) for v in heat(np.array([[LOW * (HIGH / LOW) ** (i / w), 0]]))[0])) for i in range(w + 1)]
    for v in (50, 100, 200, 400, 800): x = x0 + w * np.log(v / LOW) / np.log(HIGH / LOW); d.line((x, 46, x, 52), fill=SOFT); d.text((x, 55), str(v), font=font(18), fill=INK, anchor="ma")
    d.text((x0 + w + 40, 22), "px per metre, darker is sharper. PR helicopters: median 81 to 158 outside, 63 to 344 in the cockpit", font=font(20), fill=INK); r = Image.new("RGB", (o.width, o.height + 96), PAPER); r.paste(o, (0, 0)); r.paste(s, (0, o.height)); return r


def cuts(g, l):
    """Edges of one level where the UV is cut, metres."""
    P, N_, UV, part, M_ = audit.triangles(CC.SC[0], g, l, OFF); keep = np.array([not q.alphamode for q in CC.SC[0].geoms[g][l].materials])[M_]; P, UV, part, M_ = P[keep], UV[keep], part[keep], M_[keep]; i, a, j, b, same = pairs(weld(P, part))[1]; G = lambda T, x: T[j, np.where(same, (b + x) % 3, (b + 1 - x) % 3)]
    k = (np.abs(UV[i, a] - G(UV, 0)).max(1) > 2e-4) | (np.abs(UV[i, (a + 1) % 3] - G(UV, 1)).max(1) > 2e-4) | (M_[i] != M_[j]); return np.stack([P[i, a], P[i, (a + 1) % 3]], 1)[k]


def seams():
    a, b, c = eyes(); f = lambda s, e, t, k, g, l: W.wire(s, e, t, 980, 620, style="shaded", lines=[(cuts(g, l), (222, 70, 40))], **k); pit = V.soup(CC.SC[0], 0, conf.PIT, OFF); return board([label(f(hull(), *a, 1, 0), "Outside, left", "red: the UV is cut here"), label(f(hull(), *b, 1, 0), "Outside, right and rear", "red: the UV is cut here"), label(f(pit, *c, 0, conf.PIT), "Pilots' cockpit", "red: the UV is cut here")], 3)


def parts():
    P, N_, UV, part, M_ = audit.triangles(CC.SC[0], 1, 0, OFF); col = {0: (190, 195, 200), 1: (37, 125, 224), 2: (37, 125, 224), 3: (0, 184, 148), 4: (0, 184, 148)}; gl = np.array([q.alphamode > 0 for q in CC.SC[0].geoms[1][0].materials])[M_]; s = [(f"p{k}", *(x[(part == k) & ~gl] for x in (P, N_, UV))) for k in np.unique(part)] + [("glass", P[gl], N_[gl], UV[gl])]; paint = {f"p{k}": (lambda uv, v=col.get(k, (244, 114, 48)): np.broadcast_to(np.array(v, float), (len(uv), 3))) for k in np.unique(part)}; b, r, t, *_ = CC.SC
    for n, m, at, v in (("main", r, M.HUB, (244, 114, 48)), ("tail", t, M.TAIL, (244, 114, 48))): s += [(n, *q[1:]) for q in V.soup(m, 0, 0, at=at)]; paint[n] = lambda uv, v=v: np.broadcast_to(np.array(v, float), (len(uv), 3))
    pit = audit.triangles(b, 0, conf.PIT, OFF); gp = np.array([q.alphamode > 0 for q in b.geoms[0][conf.PIT].materials])[pit[4]]; q = [(f"p{k}", *(x[(pit[3] == k) & ~gp] for x in pit[:3])) for k in np.unique(pit[3])] + [("glass", *(x[gp] for x in pit[:3]))]; keep = {5: (242, 166, 0), 6: (242, 166, 0), 7: (238, 127, 172), 0: (190, 195, 200)}; pp = {f"p{k}": (lambda uv, v=keep.get(k, (190, 195, 200)): np.broadcast_to(np.array(v, float), (len(uv), 3))) for k in np.unique(pit[3])}
    return board([label(W.wire(s, (-8.2, 2.6, 9.4), (.1, .15, -2.2), 1200, 760, fov=40, style="shaded", paint=paint), "Outside", "orange: rotors, blue: main wheels (parts 1, 2), green: nose wheels (3, 4), grey: hull (0)"), label(W.wire(q, (-.15, 1.62, .55), (.10, 1.25, 1.75), 1200, 760, fov=86, style="shaded", paint=pp), "Pilots' cockpit", "yellow: sticks (parts 5, 6), pink: fan (7)")], 2)


def bake():
    """The louvred panel of the engine cowling: detailed mesh, the mesh of the game, and the game mesh with the baked normals."""
    m = M.outside(Charts(), 0); hi = [("ext", q[0][..., :3], q[0][..., 3:6], np.zeros((*q[0].shape[:2], 2))) for q in m.hi]; g = [q for q in hull() if q[0] != "glass"]; flat = np.zeros((4, 4, 4)); flat[..., :3] = 150; flat[..., 3] = 60; n = CC.TX["ext"][1]; tex = dict(ext=(flat, n), int=(flat * [.6, .6, .6, 1], None)); W_, H_ = 980, 620
    z, y = sum(M.LID[:2]) / 2, sum(M.LID[2:]) / 2; e, t = (-3.0, y + .35, z + 1.05), (-float(M.hull_x(y, z)), y, z); k = dict(fov=24); c = [label(W.wire(g + hi, e, t, W_, H_, **k), "Detailed mesh over the game mesh", "%s triangles on the whole helicopter, never in the game" % big(sum(len(q[0]) for q in m.hi))), label(W.wire(g, e, t, W_, H_, **k), "Mesh of the game, LOD0", "the louvres are flat here"), label(V.view(g, e, t, W_, H_, tex=tex, sun=(-.42, .42, .80), **k), "Mesh of the game with the baked normals", "plain grey instead of the colour map, light from the front")]; return board(c, 3)


def textures():
    """Colour, normals and gloss of every sheet, and the plain files in a size to look at."""
    c = []; o = D / "textures"; o.mkdir(parents=True, exist_ok=True); fit = lambda a: (lambda i: (i.thumbnail((640, 640)), i)[1])(Image.fromarray(a.astype(np.uint8)))
    def add(p, title, a, h, save=None):
        i = Image.new("RGB", (640, 640), (222, 225, 229)); q = fit(a); i.paste(q, ((640 - q.width) // 2, (640 - q.height) // 2)); c.append(label(i, title, f"{h['w']} x {h['h']} {h['fmt']}, {p.name}")); Image.fromarray(a.astype(np.uint8)).save(o / f"{save or p.stem}.jpg", quality=92)
    X = V.D / "textures"; R = cas.OUT / "textures"
    for p, title, gloss in ((X / f"{N}_c.dds", "Outside, colour", 0), (X / f"{N}_b.dds", "Outside, normals", "Outside, gloss"), (X / f"{N}_pit_c.dds", "Pilots' cockpit, colour", "Pilots' cockpit, gloss"), (X / f"{N}_cockpit_c.dds", "Cabin, colour", "Cabin, gloss"), (R / f"{cas.A}_racks_c.dds", "CAS racks, colour", 0), (R / f"{cas.A}_racks_b.dds", "CAS racks, normals", "CAS racks, gloss"), (F.OUT / f"textures/{F.N}_c.dds", "Missile 9M17M, colour", 0), (F.OUT / f"textures/{F.N}_b.dds", "Missile 9M17M, normals", "Missile 9M17M, gloss"), (ROOT / "objects/vehicles/air/nva_the_mi4/textures/nva_the_mi4_c.dds", "Vietnamese paint", 0)):
        a, h = dds.read(p), audit.dds(p.read_bytes()); add(p, title, a[..., :3], h)
        if gloss: add(p, gloss, np.repeat(a[..., 3:4], 3, 2), h, p.stem + "_alpha")
    return board(c, 4)


def missile():
    """The Falanga: paint, edges of every level, and its size on the screen where the next level takes over."""
    m = CC.SM[cas.MIS]; s = lambda l: [(cas.MIS, *q[1:]) for q in V.soup(m, 0, l)]; e, t = (-1.9, .62, .95), (0, 0, 0); n = count(m, 0); d = distances()["missile"]; k = dict(fov=30)
    c = [label(V.view(s(0), e, t, 980, 560, tex=CC.TX, **k), "Missile 9M17M Falanga", "own mesh and textures, 512 x 256"), label(V.view(s(0), (1.5, .75, -1.5), t, 980, 560, tex=CC.TX, **k), "From the other side", "canards and tracers sit on one pair of wings, cable ducts on the other"), label(W.wire(s(0), e, t, 980, 560, style="edged", **k), "LOD0", f"{big(n[0])} triangles")]
    return board(c + [label(W.wire(s(l), e, t, 980, 560, style="edged", **k), f"LOD{l}, from {d[l]} m", f"{big(n[l])} triangles, {1.16 / d[l] / 2 / np.tan(np.radians(27)) * 1080:.0f} px long on a screen of 1080 lines") for l in (1, 2, 3)], 3)


JOBS = {"1_plain": lambda: mesh_views("shaded", "Plain"), "2_edged": lambda: mesh_views("edged", "Edged faces"), "3_wireframe": lambda: mesh_views("lines", "Wireframe"), "4_lods": lods, "5_wreck": wreck, "6_collision": collision, "7_checker": checker, "8_density": density, "9_seams": seams, "10_parts": parts, "11_bake": bake, "12_textures": textures, "13_missile": missile}


def draw(n): JOBS[n]().save(D / f"{n}.png", optimize=True); return n


if __name__ == "__main__":
    CC.setup(); D.mkdir(parents=True, exist_ok=True); a = sys.argv[1:]
    if not a or "numbers" in a: numbers()
    n = [k for k in JOBS if not a or k in a]
    if n:
        with ProcessPoolExecutor(6, mp_context=get_context("fork")) as ex: print("pictures:", *ex.map(draw, n))
