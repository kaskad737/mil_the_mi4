"""After an installation for a test: reads what lies in the game folder now and tells whether the map, the archives and the HUD fit together. Only reads.
python3 mil_the_mi4/tools/installed.py [map] [part of the names]          for example: installed.py test_airfield mi4
Finds: a vehicle that the map spawns but no archive holds (it would simply not be there), a template, mesh or HUD file that is named but missing, an archive that is mounted but not there."""
import re, sys, zipfile
from pathlib import Path

G = Path("/mnt/d/Games/Project Reality/mods/pr"); LEVEL, KEY = (sys.argv[1:] + ["test_airfield", "mi4"][len(sys.argv) - 1:])[:2]; bad = []; read = lambda z, n: z.read(n).decode("latin1").replace("\r", "")
mounted = list(dict.fromkeys(m[1] for f in ("serverarchives.con", "clientarchives.con") for m in re.finditer(r"(?im)^\s*fileManager\.mountArchive\s+content/(\S+\.zip)", (G / f).read_text("latin1")))); ours = [m for m in mounted if KEY in m.lower()]
print("our archives in the order of mounting:", *ours, sep="\n   "); have, meshes, texts, menu = {}, set(), {}, {}
for m in mounted:
    if not (G / "content" / m).exists(): print("mounted but not there:", m); bad += [m] * (m in ours); continue
    z = zipfile.ZipFile(G / "content" / m)
    for n in z.namelist():
        low = n.lower(); own = m in ours
        if low.endswith((".bundledmesh", ".skinnedmesh", ".staticmesh")): meshes.add(Path(low).stem)
        elif low.startswith("hud/"): menu.setdefault(low, read(z, n) if own and low.endswith(".con") else "")
        elif low.endswith((".con", ".tweak")):
            t = read(z, n); have.update((a.lower(), m) for a in re.findall(r"(?im)^\s*ObjectTemplate\.create\s+\S+\s+(\S+)", t))
            if own: texts[n] = t
lv = zipfile.ZipFile(G / f"levels/{LEVEL}/server.zip"); want = {}
for n in lv.namelist():
    if n.lower().endswith("gameplayobjects.con"): [want.setdefault(a, []).append("/".join(n.split("/")[-3:-1])) for a in re.findall(r"(?im)^\s*ObjectTemplate\.setObjectTemplate\s+\d\s+(\S+)", read(lv, n)) if KEY in a.lower()]
for k, v in sorted(want.items()): ok = k.lower() in have; bad += [k] * (not ok); print(f"   {k:32s} {'found' if ok else 'IN NO ARCHIVE'}, {len(v)} spawners: {', '.join(sorted(set(v)))}")
if not want: bad.append(LEVEL); print(f"{LEVEL} spawns nothing with '{KEY}' in its name")
for n, t in texts.items():
    sounds = {a.lower() for a in re.findall(r"(?im)^\s*ObjectTemplate\.activeSafe\s+Sound\s+(\S+)", t)}          # a sound is made by activeSafe itself
    for a in re.findall(r"(?im)^\s*ObjectTemplate\.(?:addTemplate|(?:\w+\.)*projectileTemplate)\s+(\S+)", t):
        if a.lower() not in have and a.lower() not in sounds: bad.append(a); print("named but in no archive:", a, "in", n)
    for a in re.findall(r"(?im)^\s*GeometryTemplate\.create\s+\S+\s+(\S+)", t):
        if a.lower() not in meshes: bad.append(a); print("mesh in no archive:", a, "in", n)
for n, t in menu.items():
    for a in re.findall(r"(?im)^\s*run\s+(\S+)", t):
        if str(Path(n).parent / a.lower()) not in menu: bad.append(a); print("HUD file in no archive:", a, "in", n)
print(len(want), "vehicles on the map,", len(texts), "settings files of ours read"); print("RESULT INSTALLED:", "clean" if not bad else f"{len(set(bad))} to fix")
