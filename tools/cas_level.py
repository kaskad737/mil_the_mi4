"""Adds the CAS versions next to the Mi-4 on test_airfield. Reads the level from the game, writes only to mil_the_mi4/test_install/cas. Copying to the game is a separate step."""
import re, shutil, zipfile
from pathlib import Path
import numpy as np
import cas

G = Path("/mnt/d/Games/Project Reality/mods/pr"); W = Path(__file__).parents[1] / "test_install/cas"; ORIG = W / "original"; SRC = ORIG / "server.zip"          # the files as they were before the CAS versions were added; the game may already hold ours
STEP = {"red": -28, "blue": 27}; NVA = ('nva_the_mi4', *('nva' + k[3:] for k in cas.ALL if k != cas.AF)); KS = (*cas.ALL, *NVA)          # metres between spots; the rotor is 21 m across


def add(t):
    pos = []
    for side in ("red", "blue"):
        full = re.search(rf"Object\.create (\S*{side}_main_mil_mi4)\n", t)[1]
        a = re.search(rf"rem \[ObjectSpawnerTemplate: {full}\]\n(?:.+\n)+", t)[0]; b = re.search(rf" *rem \[ObjectSpawner: {full}\]\n(?:.+\n)+", t)[0]; x, y, z = map(float, re.search(r"absolutePosition (\S+)", b)[1].split("/")); A = B = ""
        for i, k in enumerate(KS, 1):
            n = full.replace('_mil_', f'_{k[:3]}_') + k[len(cas.A):]; assert n not in t, "already added: " + n; q = z + STEP[side] * (len(cas.ALL) - 1 - i if side == 'red' and k in NVA else i);          # at the red base the Vietnamese ones stand on the other side of the transport: supplies and jets are in the way
            pos.append((n, x, y, q))
            A += "\n" + re.sub(rf"(setObjectTemplate \d) mil_the_mi4\b", rf"\1 {k}", a.replace(full, n)); B += "\n" + re.sub(r"absolutePosition \S+", f"absolutePosition {x:.3f}/{y:.3f}/{q:.3f}", b.replace(full, n))
        t = t.replace(a, a + A).replace(b, b + B)
    return t, pos


z = zipfile.ZipFile(SRC); (W / "modified").mkdir(exist_ok=True); done = 0
hm = next(n for n in z.namelist() if n.lower().endswith("heightmapprimary.raw")); H = np.frombuffer(z.read(hm), "<u2"); S = int(len(H) ** .5); H = H.reshape(S, S); con = next(z.read(n).decode("latin1") for n in z.namelist() if n.lower().endswith("heightdata.con")); sc = [float(q) for q in re.search(r"(?i)setScale (\S+)", con)[1].split("/")]; print("карта высот", S, "масштаб", sc)
st = "".join(z.read(n).decode("latin1") for n in z.namelist() if n.lower().endswith(("staticobjects.con", "overgrowthcollision.con"))).replace("\r", ""); stat = [(m[1], *map(float, m[2].split("/"))) for m in re.finditer(r"(?m)^Object\.create (\S+)\n(?:.+\n)*?Object\.absolutePosition (\S+)", st)]
with zipfile.ZipFile(W / "modified/server.zip", "w", zipfile.ZIP_DEFLATED) as o:
    for e in z.infolist():
        d = z.read(e)
        if re.search(r"gpm_(cq/32|coop/64)/gameplayobjects\.con$", e.filename, re.I):
            t = d.decode("latin1").replace("\r\n", "\n"); others = [(m[1], *map(float, m[2].split("/"))) for m in re.finditer(r"(?m)^\s*Object\.create (\S+)\n(?:.+\n)*?\s*Object\.absolutePosition (\S+)", t)]; t, pos = add(t); d = t.replace("\n", "\r\n").encode("latin1"); done += 1; print("##", e.filename)
            for n, x, y, q in pos:
                c, r = [int(v / sc[0] + S // 2) for v in (x, q)]; k = int(13 / sc[0]); h = H[r - k:r + k + 1, c - k:c + k + 1] * sc[1]
                near = sorted((np.hypot(u - x, w - q), m) for m, u, _, w in others + [(m, a, b, g) for m, a, b, g in pos if m != n])[:2]; sn = sorted((np.hypot(u - x, w - q), m) for m, u, _, w in stat)[:2]
                print(f"  {n}: {x:.0f}/{y:.2f}/{q:.0f}, земля {h.min():.2f}..{h.max():.2f}; ближайшая техника {near[0][0]:.0f} м {near[0][1]}; предмет {sn[0][0]:.0f} м {sn[0][1]}" if sn else (n, near))
        o.writestr(e, d, compress_type=e.compress_type)
assert done == 2
for s in ("server", "client"):
    f = f"{s}archives.con"; b = (ORIG / f).read_bytes(); assert b"mil_ahe_mi4" not in b; t = b.rstrip() + f"\r\nfileManager.mountArchive content/mil_ahe_mi4_{s}.zip Objects\r\n".encode() + b"".join(f"fileManager.mountArchive content/{n}_{s}.zip Objects\r\n".encode() for n in ("nva_the_mi4", "nva_ahe_mi4"))
    if s == "server": k = t.lower().index(b"filemanager.mountarchive content/menu_server.zip"); t = t[:k] + b"fileManager.mountArchive content/mil_the_mi4_menu_server.zip Menu\r\n" + t[k:]
    (W / "modified" / f).write_bytes(t)
