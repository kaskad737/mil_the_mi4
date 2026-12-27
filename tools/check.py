"""Проверка собранных файлов против архивов PR (только чтение): python3 mil_the_mi4/tools/check.py"""
import re, sys, zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from bf2map import staticmesh as S, colmesh as C, dds
import conf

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
zs = [z for m in ("pr", "bf2", "xpack") for z in (G / m).rglob("*.zip") if "levels" not in str(z).lower()]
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
print("ИТОГ:", "чисто" if not bad else f"{len(bad)} замечаний")
