"""Prepares files for testing the Mi-4 on the test_airfield map: writes only to the project folder, copying to the game is a separate step."""
import re, zipfile, shutil
from pathlib import Path
G = Path("/mnt/d/Games/Project Reality/mods/pr_backup"); W = Path(__file__).parents[1] / "test_install"; N = "mil_the_mi4"
src = G / "levels/test_airfield/server.zip"
PL = {"red_main_ru_heli_trans": {"cq/32": (-1780, 41.746, -396), "coop/64": (-1780, 41.746, -396)}, "blue_main_ger_heli_trans": {"cq/32": (1800, 42.782, 18), "coop/64": (1800, 42.782, 18)}}
def add(m, t):
    i = t.index("if v_arg1 == host"); A, B = "", ""
    for old, where in PL.items():
        full = re.search(r"Object\.create (\S*%s)\n" % old, t)[1]; b = re.search(r"   Object\.create %s\n(.*?)\n\n" % full, t, re.S)[1]; x, y, z = where[m]
        n = f"{'cpname_test_airfield_aas32_' if m == 'cq/32' else ''}{old[:4].rstrip('_')}_main_mil_mi4"
        A += f"rem [ObjectSpawnerTemplate: {n}]\nObjectTemplate.create ObjectSpawner {n}\nObjectTemplate.activeSafe ObjectSpawner {n}\nObjectTemplate.isNotSaveable 1\nObjectTemplate.hasMobilePhysics 0\nObjectTemplate.setObjectTemplate {1 if old[0] == 'r' else 2} {N}\nObjectTemplate.minSpawnDelay 10\nObjectTemplate.maxSpawnDelay 10\nObjectTemplate.TimeToLive 12000\nObjectTemplate.Distance 100\nObjectTemplate.maxNrOfObjectSpawned 5\nObjectTemplate.teamOnVehicle 1\n\n"
        B += f"   rem [ObjectSpawner: {n}]\n   Object.create {n}\n" + re.sub(r"absolutePosition \S+", f"absolutePosition {x:.3f}/{y:.3f}/{z:.3f}", b) + "\n\n"
    return t[:i] + A + "if v_arg1 == host\n" + B + t[i + len("if v_arg1 == host\n"):]
z = zipfile.ZipFile(src); out = W / "modified/server.zip"
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as o:
    for e in z.infolist():
        d = z.read(e); m = re.search(r"gpm_(cq/32|coop/64)/gameplayobjects\.con$", e.filename, re.I)
        if m: d = add(m[1].lower(), d.decode("latin1").replace("\r\n", "\n")).replace("\n", "\r\n").encode("latin1")
        o.writestr(e, d, compress_type=e.compress_type)
shutil.copy(src, W / "original/server.zip")
for s in ("server", "client"):
    f = f"{s}archives.con"; b = (G / f).read_bytes(); (W / "original" / f).write_bytes(b); (W / "modified" / f).write_bytes(b.rstrip() + f"\r\nfileManager.mountArchive content/{N}_{s}.zip Objects\r\n".encode())
