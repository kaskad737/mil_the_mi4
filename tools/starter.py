"""A small finished model to begin a new one from: a 200-litre fuel drum with everything PR asks for, built and checked by one command.

    python3 mil_the_mi4/tools/starter.py mil_fuel_drum work/new/mil_fuel_drum

writes work/new/mil_fuel_drum/mil_fuel_drum.py. That file makes the mesh with four levels of detail, the UV layout, two textures with painted relief,
the collision, the settings and two archives, checks them and draws a picture. Then change shape(), collision() and colour() step by step and run it
after every step; the rest may stay as it is. Never writes to the game folder."""
import sys, zipfile
from pathlib import Path
for d in Path(__file__).resolve().parents:          # finds the tools by itself, wherever inside the project the new folder lies
    if (d / "mil_the_mi4/tools/meshlib.py").exists(): sys.path[:0] = [str(d / q) for q in (".pydeps", "tools_ext/pr_portable_map_editor", "mil_the_mi4/tools")]; break
import numpy as np
from PIL import Image
import hipoly, meshlib as L, paint, show
from bf2map import colmesh as C, dds, staticmesh as S
from meshlib import Charts, Mesh, norm
from prims import grid

NAME = "starter"                                    # template and file name: small letters, no spaces, the prefix of the side first (mil_, ru_, us_ ...)
HOME = f"common/dynamicobjects/{NAME}"              # folder inside objects/; weapons and vehicles go to their own ones
HERE = Path(__file__).resolve().parent; OUT = HERE / "objects" / HOME
SHEET = (512, 256)                                  # size of the textures, powers of two
FAR = (12, 30, 70)                                  # metres at which the next level of detail takes over
LIMIT = 4.                                          # pixels the outline may move at that moment, on a screen of 1080 lines
MATERIAL = ("metal_thin", 20)                       # what bullets hit; name and number from the .tweak of a similar object of PR


# ---------------------------------------------------------------- what it is: change this
HEIGHT, BODY, HOOP, RIM, SUNK = .880, .286, .297, .293, .016          # metres
SIDES = (20, 12, 8, 5)                              # corners of the circle on every level
SIDE = ([(0, RIM), (.016, RIM), (.026, BODY), (.270, BODY), (.284, HOOP), (.304, HOOP), (.318, BODY), (.562, BODY), (.576, HOOP), (.596, HOOP), (.610, BODY), (.854, BODY), (.864, RIM), (HEIGHT, RIM)],
        [(0, RIM), (.024, BODY), (.272, BODY), (.294, HOOP), (.316, BODY), (.564, BODY), (.586, HOOP), (.608, BODY), (.856, BODY), (HEIGHT, RIM)],
        [(0, RIM), (HEIGHT, RIM)], [(0, RIM), (HEIGHT, RIM)])                                      # rings of the wall: height, radius
END = ([(0, RIM), (0, .283), (-SUNK, .283), (-SUNK, 0)], [(0, RIM), (-SUNK, .280), (-SUNK, 0)], [(0, RIM), (0, 0)], [(0, RIM), (0, 0)])          # rings of a lid, from its edge to the middle: height over the edge, radius


def cap(m, chart, rings, foot, sides, up=1, fat=1.):
    """A round part seen from above. Its rings lie on the texture as circles, spaced by the way along the metal, so the small upright walls get their share of pixels too."""
    a = np.linspace(0, 2 * np.pi, sides + 1); q = np.array(rings, float); way = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]); size = 2 * way[-1]
    P = [np.stack([foot[0] + fat * r * np.cos(a), np.full(len(a), foot[1] + up * h), foot[2] + fat * r * np.sin(a)], 1) for h, r in q]; at = .5 + .5 * (1 - way / way[-1])[:, None, None] * np.stack([np.cos(a), np.sin(a)], 1)
    grid(m, P, chart, (size, size), s=at[..., 0], t=at[..., 1], crease=40, flip=up < 0)


def shape(c, level):
    """The model on one level of detail, 0 is the closest. Metres; y is up, z is the front, the origin is the point that stands on the ground.
    A chart is a piece of the UV: a name and the real size of the piece. The same name on every level is the same place on the texture, so all levels share one picture."""
    m = Mesh(c); n = SIDES[level]; a = np.linspace(0, 2 * np.pi, n + 1); fat = np.sqrt(2 * np.pi / n / np.sin(2 * np.pi / n))          # a coarse circle is drawn larger: same area, the drum does not get thinner with the distance
    grid(m, [np.stack([fat * r * np.cos(a), np.full(len(a), float(y)), fat * r * np.sin(a)], 1) for y, r in SIDE[level]], "side", (HEIGHT, 2 * np.pi * BODY), s=np.array(SIDE[level])[:, 0] / HEIGHT, crease=40)
    cap(m, "top", END[level], (0, HEIGHT, 0), n, 1, fat); cap(m, "bottom", END[level], (0, 0, 0), n, -1, fat)
    if level == 0:          # small parts only where they can be seen; they stand on the lid, one millimetre deep in it
        for chart, x, r in (("bung", .205, .036), ("small_bung", -.205, .021)): cap(m, chart, [(0, r), (.013, r), (.013, 0)], (x, HEIGHT - SUNK - .001, 0), 8)
    return m


def collision(c):
    """Closed bodies without small parts: 0 - what bullets hit, 1 - vehicles, 2 - soldiers, 3 - AI. The order is that of the stock barrel."""
    return C.ColMesh((0, 10), [[[], [L.make_col(kind, *L.tris(shape(c, level))) for kind, level in ((0, 1), (1, 2), (2, 2), (3, 3))]]])


def colour(P, part):
    """The paint. For every pixel of the texture: P - its place on the model, part - the name of its chart. -> colour 0..255, shine 0..255, height of the painted relief in metres."""
    noise = paint.Noise(7); broad, fine = noise.fbm(P, 3., 3) - .5, noise.fbm(P + 5, 45., 3) - .5; mix = lambda a, b, k: a + (b - a) * (k if np.ndim(a) == 1 else k[:, None]); line = lambda d, w: np.exp(-(d / w) ** 2)
    side = part == "side"; r = np.hypot(P[:, 0], P[:, 2]); a = np.arctan2(P[:, 2], P[:, 0]); way = a * BODY          # way: metres round the drum
    rgb = np.array([92., 104., 80.]) * (1 + .22 * broad + .10 * fine)[:, None]; shine = np.full(len(P), 62.); relief = np.zeros(len(P))
    seam = line(way, .003) * side; relief += .0012 * seam; rgb = mix(rgb, rgb * .72, line(np.abs(way) - .006, .003) * side)          # welded seam, on the edge of the chart
    worn = paint.sm(.985, 1., r / r[side].max()) * side * paint.sm(-.02, .10, fine + broad * .3); rgb = mix(rgb, np.array([124., 118., 108.]), worn * .75); shine = mix(shine, 105., worn)          # paint knocked off the hoops
    for q in (-np.pi / 2, np.pi / 2): ink = paint.letters("ДТ", np.arctan2(np.sin(a - q), np.cos(a - q)) * BODY, P[:, 1] - .44, .11) * side * (.75 + .25 * paint.sm(-.2, 0, fine)); rgb = mix(rgb, np.array([196., 192., 178.]), ink)          # letters: to the right, up, height
    return rgb, shine, relief


# ---------------------------------------------------------------- how it is made: may stay as it is
def textures(c, levels):
    """-> colour and normals with the shine in the fourth channel, height x width x 4."""
    W, H = SHEET; d = c.pack("ext", W, H, [(m, i) for i, m in enumerate(levels)]); names, P3, N3, K = paint.texels(c, [(m, {}) for m in levels], "ext", W, H); on = K >= 0; P, N = P3[on], N3[on]          # K: number of the chart of every pixel, -1 is free
    rgb, shine, relief = colour(P, np.array(names)[K[on]]); body = np.concatenate([t for _, t, *_ in levels[0].soup()]); rgb = rgb * (.55 + .45 * paint.ao(P, N, body, 64, 512, reach=.4))[:, None]          # corners that little light reaches
    h = np.zeros((H, W)); h[on] = relief; h = paint.dilate(h[..., None], on, 3)[0][..., 0]; gx, gy, same = paint.slopes(h, on, K, paint.density(c, names, K)); bx, by = hipoly.bevels([(levels[0], {})], c, names, P3, K, lambda g: True, max(.004, 1.5 / d)); gx, gy = gx + bx, gy + by; rgb = rgb * (1 + paint.lit(P3, gx, gy, same)[on])[:, None]          # relief and rounded edges; an edge narrower than a pixel and a half would come out as a dotted line
    X, B = np.zeros((H, W, 4)), np.zeros((H, W, 4)); X[on, :3], X[on, 3] = rgb, shine; X[~on, :3] = rgb.mean(0); B[..., :3] = np.round(paint.normals(gx, gy) * 127 + 128); B[~on, :3] = 128, 128, 255
    X = paint.dilate(X, on, 6)[0]; B[..., :3] = paint.dilate(B[..., :3], on, 6)[0]; B[..., 3] = X[..., 3]; return np.clip(X, 0, 255).astype(np.uint8), B.astype(np.uint8), K, names          # the colour runs six pixels over the edge of every piece


def settings():
    """The .con and .tweak of a barrel that lies in PR (barrel_blue), with our name, material and distances."""
    o, g, (m, k) = "ObjectTemplate.", "GeometryTemplate.", MATERIAL
    con = f"{g}create BundledMesh {NAME}\nCollisionManager.createTemplate {NAME}\n\n{o}create SimpleObject {NAME}\n{o}saveInSeparateFile 1\n{o}collisionMesh {NAME}\n{o}mapMaterial 0 {m} 0\n{o}hasCollisionPhysics 1\n{o}physicsType 3\n{o}geometry {NAME}\n\ninclude {NAME}.tweak\n"
    tweak = "".join(f"{g}setSubGeometryLodDistance 0 {i} {d}\n" for i, d in enumerate(FAR)) + f"{g}compressVertexData 1\n{g}maxTextureRepeat 16\n{o}activeSafe SimpleObject {NAME}\n{o}setNetworkableInfo BasicInfo\n{o}saveInSeparateFile 1\n{o}geometry {NAME}\n{o}setCollisionMesh {NAME}\n{o}mapMaterial 0 {m} {k}\n{o}mass 100\n{o}hasMobilePhysics 1\n{o}hasCollisionPhysics 1\n{o}physicsType Mesh\n{o}isSleeping 1\n"
    return {".con": con, ".tweak": tweak}


def write(levels, X, B, col):
    (OUT / "meshes").mkdir(parents=True, exist_ok=True); t = [f"objects/{HOME}/textures/{NAME}_{k}.dds" for k in "cb"]; L.wtex(OUT / f"textures/{NAME}_c.dds", X, False); L.wtex(OUT / f"textures/{NAME}_b.dds", B, True)
    L.write_bundled(OUT / f"meshes/{NAME}.bundledmesh", [levels], dict(ext=(0, b"", [t[0].encode(), t[1].encode(), L.LUT]))); (OUT / f"meshes/{NAME}.collisionmesh").write_bytes(C.dump(col))
    for e, s in settings().items(): (OUT / (NAME + e)).write_bytes(s.replace("\n", "\r\n").encode("ascii"))
    for side, ends in (("server", (".con", ".tweak", ".collisionmesh")), ("client", (".bundledmesh", ".dds"))):          # as in the archives of PR; inside, the paths begin after objects/
        with zipfile.ZipFile(HERE / f"{NAME}_{side}.zip", "w", zipfile.ZIP_DEFLATED) as z: [z.write(p, p.relative_to(HERE / "objects").as_posix()) for p in sorted(OUT.rglob("*")) if p.suffix in ends]


def away(P, T):
    """Distance of every point from the nearest triangle."""
    a, e, f = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; n = norm(np.cross(e, f)); d = P[:, None] - a; u = np.einsum("pti,ti->pt", d, np.cross(f, n)) / np.einsum("ti,ti->t", e, np.cross(f, n)); v = np.einsum("pti,ti->pt", d, np.cross(n, e)) / np.einsum("ti,ti->t", f, np.cross(n, e)); best = np.where((u >= 0) & (v >= 0) & (u + v <= 1), np.abs(np.einsum("pti,ti->pt", d, n)), 1e9)
    for i in range(3): p, s = T[:, i], T[:, (i + 1) % 3] - T[:, i]; w = P[:, None] - p; k = np.clip(np.einsum("pti,ti->pt", w, s) / np.einsum("ti,ti->t", s, s), 0, 1); best = np.minimum(best, np.linalg.norm(w - k[..., None] * s, axis=2))
    return best.min(1)


def edges(t):
    """Open edges of a mesh: how many, how far the worst of them is from every other part (it may only end inside one), and the middle of the part it belongs to."""
    v = L.weld(t); part = L.pieces(v); lone = L.pairs(v)[0].reshape(-1, 3) != 2; worst = 0, None
    for p in np.unique(part[lone.any(1)]):
        ends = np.concatenate([t[lone[:, k] & (part == p)][:, [k, (k + 1) % 3]].reshape(-1, 3) for k in range(3)]); rest = t[part != p]; worst = max(worst, (away(ends, rest).max() if len(rest) else 1e4, t[part == p].reshape(-1, 3).mean(0).round(2).tolist()), key=lambda q: q[0])
    return lone.sum(), *worst


def turned(t):
    """Does the body look outwards as a whole, and at how many edges do two neighbours look to opposite sides? A lid alone the wrong way round changes only the second number."""
    return bool(np.einsum("ij,ij->", t[:, 0], np.cross(t[:, 1], t[:, 2])) > 0), int(L.pairs(L.weld(t))[1][4].sum())


def check(levels, K, names):
    """Reads the finished files again and looks for what a reviewer would find first."""
    bad = []; say = lambda ok, good, wrong="": (print("  ok    " if ok else "  WRONG ", good if ok else wrong or good), ok or bad.append(1)); m = S.parse((OUT / f"meshes/{NAME}.bundledmesh").read_bytes(), bundled=True); at = {a.usage: a.offset // 4 for a in m.attribs if a.flag != 255}; V = m.vertices.reshape(-1, m.stride // 4); W, H = SHEET
    I = [np.concatenate([m.indices[q.istart:q.istart + q.inum].astype(int).reshape(-1, 3) + q.vstart for q in l.materials]) for l in m.geoms[0]]; T = [V[i][..., :3].astype(float) for i in I]; n = [len(t) for t in T]
    say(all(b < .65 * a for a, b in zip(n, n[1:])) and n[-1] < 300, f"triangles {' / '.join(map(str, n))}: every level under 65 % of the one before, the last one under 300")
    for i, t in enumerate(T):
        (n, gap, where), (out, against) = edges(t), turned(t)
        say(gap < .0015, f"level {i}: " + (f"{n} open edges, pressed into another part" if n else "closed"), f"level {i}: an open edge{'' if gap > 1e3 else f' {gap * 1000:.0f} mm away from any other part'}, in the part around {where}")
        say(out and not against, f"level {i}: the faces look outwards", f"level {i}: " + (f"{against} edges where a face looks out and its neighbour looks in, change flip= of that part" if against else "the whole body is inside out"))
    for i, d in enumerate(FAR): e = max(away(T[i + 1].reshape(-1, 3), T[i]).max(), away(T[i].reshape(-1, 3), T[i + 1]).max()); px = e * 1080 / .9 / d; say(px < LIMIT, f"change to level {i + 1} at {d} m: the surface moves by up to {e * 1000:.0f} mm, {px:.1f} pixels")
    uv = V[I[0]][..., at[5]:at[5] + 2].astype(float) * [W, H]; c = uv.mean(1, keepdims=True); q = c + (uv - c) * .98; z = np.arange(len(q))[:, None, None] + np.zeros((1, 3, 1)); a, b = (L.raster(np.concatenate([q, s * z], 2), W, H)[0] for s in (1, -1)); say((a != b).sum() == 0, f"no two faces share a pixel of the texture ({(a != b).sum()} shared)")
    near = min((np.hypot(dx, dy) for dx in range(-4, 5) for dy in range(-4, 5) if (dx or dy) and ((np.roll(K, (dy, dx), (0, 1)) != K) & (K >= 0) & (np.roll(K, (dy, dx), (0, 1)) >= 0)).any()), default=5); say(near >= 3, f"pieces of the UV lie {'at least 4' if near > 4 else '%.1f' % near} pixels apart (PR asks for 3)")
    f = np.cross(T[0][:, 1] - T[0][:, 0], T[0][:, 2] - T[0][:, 0]); area = np.linalg.norm(f, axis=1) / 2; g1, g2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; d = np.sqrt(np.abs(g1[:, 0] * g2[:, 1] - g1[:, 1] * g2[:, 0]) / 2 / area); mid = np.sort(d)[np.searchsorted(np.cumsum(area[np.argsort(d)]), area.sum() / 2)]; off = area[(d > 1.5 * mid) | (d < mid / 1.5)].sum() / area.sum(); say(off < .05, f"{mid:.0f} pixels per metre, {off:.1%} of the surface is off by more than half; {(K >= 0).mean():.0%} of the sheet is used")
    for k in C.parse((OUT / f"meshes/{NAME}.collisionmesh").read_bytes()).geoms[0][-1]: t = k.verts[k.faces[:, :3]].astype(float); say((L.pairs(L.weld(t))[0] == 2).all() and turned(t) == (False, 0), f"collision {k.kind}: closed, {len(t)} triangles", f"collision {k.kind}: open or inside out")
    print(f"{NAME}:", "ALL CLEAN" if not bad else f"{len(bad)} THINGS TO MEND"); return not bad


def picture(levels):
    """All levels, the lid and both textures on one picture. Simple light, not the shaders of the game."""
    X, B = (dds.read(OUT / f"textures/{NAME}_{k}.dds") for k in "cb"); tex = dict(ext=(np.asarray(X, float), np.asarray(B, float))); p = np.concatenate([g[0] for g in levels[0].g]); mid = (p.min(0) + p.max(0)) / 2; r = np.linalg.norm(p - mid, axis=1).max(); o = Image.new("RGB", (1760, 820), (236, 238, 241))
    for i, m in enumerate(levels): o.paste(show.view(m.soup(), mid + norm(np.array([.45, .28, .85])) * r * 3.6, mid, 440, 500, ss=2, fov=36, tex=tex), (440 * i, 0))
    o.paste(show.view(levels[0].soup(), mid + norm(np.array([.35, .85, .45])) * r * 3.1, mid, 560, 320, ss=2, fov=36, tex=tex), (0, 500)); w = 580; [o.paste(Image.fromarray(np.asarray(q)[..., :3].astype(np.uint8)).resize((w, w * SHEET[1] // SHEET[0]), Image.LANCZOS), (570 + j * (w + 10), 510)) for j, q in enumerate((X, B))]; o.save(HERE / f"{NAME}.png"); print("picture:", HERE / f"{NAME}.png")


def main():
    c = Charts(); levels = [shape(c, i) for i in range(len(FAR) + 1)]; X, B, K, names = textures(c, levels); write(levels, X, B, collision(c)); ok = check(levels, K, names); picture(levels); return ok


# ---------------------------------------------------------------- the lines below only make the copy
def new(name, folder):
    """Copies this file under a new name."""
    f = Path(folder) / f"{name}.py"; assert name == name.lower() and name.replace("_", "").isalnum(), "small letters, digits and _ only"; assert not f.exists(), f"{f} is already there"
    t = Path(__file__).read_text(); t = t[t.index("import sys"):t.index("# ---------------------------------------------------------------- the lines below")].replace('NAME = "starter" ', f'NAME = "{name}"').rstrip()
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(f'"""{name} for Project Reality. Builds the model, checks it and draws a picture: python3 {f}\nBegun from mil_the_mi4/tools/starter.py. Change shape(), collision() and colour(). Never writes to the game folder."""\n{t}\n\n\nif __name__ == "__main__": raise SystemExit(not main())\n'); print(f"written: {f}\nnow run: python3 {f}")


if __name__ == "__main__": new(*sys.argv[1:3]) if len(sys.argv) == 3 else print(__doc__)
