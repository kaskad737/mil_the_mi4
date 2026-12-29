"""Checks the built files against the PR archives (read only): python3 mil_the_mi4/tools/check.py"""
import re, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from bf2map import staticmesh as S, colmesh as C, dds
import conf, model as M
from meshlib import Mesh, Charts

G = Path("/mnt/d/Games/Project Reality/mods"); OUT = Path(__file__).parents[1] / "objects"; N = conf.N; bad = []
def err(*a): bad.append(a); print("  !!", *a)

texts = {p.relative_to(OUT.parent).as_posix().lower(): p.read_text("latin1").replace("\r", "") for p in OUT.rglob("*") if p.suffix in (".con", ".tweak")}
allt = "\n".join(re.sub(r"(?m)^rem .*$", "", t) for t in texts.values())
DEF = re.compile(r"(?mi)^\s*(?:ObjectTemplate\.(?:create|activeSafe)\s+\S+|(?:aiTemplate|kitTemplate|weaponTemplate|aiTemplatePlugIn)\.create|CollisionManager\.createTemplate|animationSystem\.create\S*)\s+(\S+)")
own = {m.lower() for m in DEF.findall(allt)}
def scan(z):
    f, d = set(), set()
    try: Z = zipfile.ZipFile(z)
    except Exception as e: return f, d
    pre = "menu/" if "menu" in z.name.lower() else "common/" if z.name.lower().startswith("common") else "objects/" if "objects" in z.name.lower() else ""
    for n in Z.namelist():
        l = n.lower(); f.add(l); f.add(pre + l)
        if l.endswith((".con", ".tweak", ".ai", ".inc")) and "server" in z.name.lower(): d |= {m.lower() for m in DEF.findall(Z.read(n).decode("latin1").replace("\r", ""))}
    return f, d
zs = [z for m in ("pr", "bf2", "xpack") for z in (G / m).rglob("*.zip") if "levels" not in str(z).lower() and not re.search("(mil|nva)_(the|ahe)_mi4", z.name.lower())]          # our own installed copy, militia or Vietnamese, must not hide a missing template
files, defs = set(), set()
with ThreadPoolExecutor(6) as ex:
    for f, d in ex.map(scan, zs): files |= f; defs |= d
files |= {p.relative_to(OUT.parent).as_posix().lower() for p in OUT.rglob("*") if p.is_file()}
print("архивов", len(zs), "файлов", len(files), "шаблонов", len(defs))
print("имена заняты в PR:", [n for n in own if n in defs])
for n in sorted({m.lower() for m in re.findall(r"(?mi)^ObjectTemplate\.(?:addTemplate|projectileTemplate|aiTemplate|geometry|setCollisionMesh|collisionMesh)\s+(\S+)", allt)}):
    if n not in own and n not in defs: err("нет шаблона", n)
for n in sorted({m.lower() for m in re.findall(r"addArmorEffect\S*\s+\S+\s+(\S+)", allt)}):
    if n not in defs: err("нет эффекта", n)
for n in sorted({m.replace("\\", "/").lower() for m in re.findall(r"(?mi)(?:soundFilename|seatAnimationSystem)\s+\"?([^\"\n]+?)\"?\s*$", allt)}):
    if n not in files: err("нет файла", n)
for n in sorted({m.replace("\\", "/").lower() for m in re.findall(r"(?i)vehicleHud\.(?:typeIcon|miniMapIcon|vehicleIcon) (\S+)", allt)}):
    if not any(f.endswith(n) for f in files): err("нет значка", n)
for n, t in texts.items():
    for i in re.findall(r"(?mi)^include\s+(\S+)", t):
        p = (Path("/") / Path(n).parent / i); q = []
        for x in p.parts[1:]: q.pop() if x == ".." else q.append(x)
        if "/".join(q).lower() not in files: err("нет include", n, "/".join(q))
sounds = {m.lower() for m in re.findall(r"(?mi)^ObjectTemplate\.create \S+ (\S+)", allt)}
seats = len(re.findall(r"(?mi)^ObjectTemplate\.seatInformation", allt)); print("мест:", seats)
w = {re.sub(r".*common/", "", x) for x in re.findall(r'(?m)^include.*ammousage.*$', allt)}; print("груз:", w, re.findall(r"projectileTemplate (\S+)", allt), "| тяжёлые ящики:", re.findall(r"(?i)\bpr_supply_crate\S*|supply_drop_heli_\S*", allt) or "нет")

for p in OUT.rglob("*.bundledmesh"):
    m = S.load(p); print(p.name, end=" ")
    for g, geom in enumerate(m["geoms"] if isinstance(m, dict) else m.geoms): print("|", g, end=" ")
    print()
for p in OUT.rglob("*.collisionmesh"):
    b = p.read_bytes(); c = C.parse(b); print(p.name, "байт в байт", C.dump(c) == b, [[[(k.kind, len(k.faces)) for k in s] for s in g] for g in c.geoms])
    con = next(t for n, t in texts.items() if n.endswith("/" + p.stem + ".con")); mm = {int(i) for i in re.findall(r"mapMaterial (\d+)", con)}
    use = {int(i) for g in c.geoms for s in g for k in s for i in np.unique([f[3] for f in k.faces])}
    if not use <= mm: err("материал без описания", p.name, use - mm)
body = C.load(next(OUT.rglob(N + ".collisionmesh"))); parts = max(int(x) for x in re.findall(r"collisionPart (\d+)", allt)); print("частей коллизии", len(body.geoms), "в .con до", parts)
for p in OUT.rglob("*.dds"): a = dds.read(p); print(p.name, a.shape, "мин/макс", a.min(), a.max())
# every camera of the helicopter must name its inside model: the stock ones default to geom 0 lod 0
cams = {b.split("\n")[0].split()[-1]: re.findall(r"cockpitLod (\d)", b) for b in re.split(r"(?m)^(?=ObjectTemplate\.(?:create|activeSafe) )", allt) if b.startswith("ObjectTemplate.create Camera")}
print("камеры и их LOD:", {k.removeprefix(N + "_"): v for k, v in cams.items()})
for k, v in cams.items():
    if v != [str(conf.CABIN if "passenger" in k.lower() else conf.PIT)]: err("камера показывает не ту модель", k, v)
for k in [] if conf.PIT == 0 else re.findall(r"(?m)addTemplate (pov_camera_\S+)", allt): err("общая камера PR, покажет LOD 0", k)
Z = zipfile.ZipFile(OUT.parent / f"{N}_menu_server.zip"); H = [n for n in Z.namelist() if re.search(rf"GuiIndex {conf.HUD}\b", Z.read(n).decode("latin1"))]; print("HUD", conf.HUD, "в файлах:", len(H))
if len(H) != 3 or f"weaponHud.guiIndex {conf.HUD}" not in allt: err("HUD не подключён", H)
for q, need in ((59710, 4), (60502, 3)):          # HUDs of the CAS versions, see hud.py and cas.py
    n = len([f for f in Z.namelist() if re.search(rf"GuiIndex {q}\b", Z.read(f).decode("latin1"))]); print("HUD", q, "в файлах:", n)
    if n < need - 1 or f"weaponHud.guiIndex {q}" not in allt: err("HUD не подключён", q)
made = [m.lower() for m in re.findall(r"(?mi)^ObjectTemplate\.create \S+ (\S+)", allt)]; twice = {m for m in made if made.count(m) > 1}
if twice: err("создан дважды", twice)
# the step must not run through the nose gear
def cloud(m, names):
    o = []
    for g in m.g:
        if g[3].split("@")[0] in names: T = np.asarray(g[0])[g[2]]; w = np.random.default_rng(0).dirichlet((1, 1, 1), 60); o.append((w @ T).reshape(-1, 3))
    return np.concatenate(o)
a = Mesh(Charts()); M.bits(a, 0); b = Mesh(Charts()); M.gear(b, 0); a = cloud(a, ("stepr", "stepb", "stepl", "stepl2")); b = cloud(b, ("nbr", "nleg", "fork", "naxle")); d = min(np.linalg.norm(b[None] - q[:, None], axis=2).min() for q in np.array_split(a, max(1, len(a) // 200)))
print("подножка до носовой стойки: %.1f см" % (d * 100))
if d < .05: err("подножка задевает стойку")
def hatches():
    """Painted hatches must open: nothing within 35 cm in front of them, 2 cm around. Hull parts and the racks of every CAS version. -> [(hatch, part, share of the hatch covered)]"""
    import cas, paint
    out = []; c = Charts(); full = M.outside(c, 0); L = [("", full)] + [(k, cas.racks(c, k, 0)) for k in cas.ALL]
    for s, a0, a1, b0, b1 in paint.HATCH:
        for who, m in L:
            for g in m.g:
                n = g[3].split("@")[0]
                if n == "body" or not len(g[2]) or g[5]: continue
                T = np.asarray(g[0], float)[g[2]]; T = T[(T[..., 2].max(1) > a0 - .02) & (T[..., 2].min(1) < a1 + .02) & (T[..., 1].max(1) > b0 - .02) & (T[..., 1].min(1) < b1 + .02) & (T[..., 0].mean(1) * s > .3)]
                if not len(T): continue
                P = (np.random.default_rng(0).dirichlet((1, 1, 1), 1500) @ T).reshape(-1, 3); P = P[(P[:, 2] > a0 - .02) & (P[:, 2] < a1 + .02) & (P[:, 1] > b0 - .02) & (P[:, 1] < b1 + .02)]
                if len(P): d = P[:, 0] * s - np.array([M.hull_x(y, z) for y, z in P[:300, 1:]] + [0] * max(0, len(P) - 300))[:len(P)]; d = d[:300]; q = (d > .004) & (d < .35); out += [((s, a0, b0), who, n, int(q.sum()))] if q.any() else []
    return out
for q in hatches(): err("крышку загораживает деталь", q)
def geometry(files):
    """An object must name the same model in its .con and .tweak: the later line wins in game (version 22 showed the stock gun because of it)."""
    seen, out = {}, []
    for f, s in sorted(files.items()):
        o = None
        for l in s.lower().split("\n"):
            if m := re.match(r"objecttemplate\.(?:create|activesafe)\s+\S+\s+(\S+)", l): o = m[1]
            elif m := re.match(r"objecttemplate\.geometry\s+(\S+)", l):
                if seen.setdefault(o, m[1]) != m[1]: out.append((f, o, seen[o], m[1]))
    return out
for q in geometry(texts): err("две разные модели у одного объекта", q)
print("ИТОГ:", "чисто" if not bad else f"{len(bad)} замечаний")
