"""HUDs of all Mi-4 versions. Transport pilot: the layout of the generic transport HUD (GuiIndex 62601) in the colour of the Soviet helicopters.
Packs mil_the_mi4_menu_server.zip: our three new files and four stock files with lines added. Mount it BEFORE menu_server.zip. Only reads the game folder."""
import re, zipfile
from pathlib import Path
import conf

ROOT = Path(__file__).parents[1]; SRC = "/mnt/d/Games/Project Reality/mods/pr/content/menu_server.zip"
COLOR = "1 0 0 1"          # the same value as in the HUDs of the Mi-8, Mi-17, Mi-24 and Havoc
CAS, AT = 59710, 60502     # mil_ahe_mi4: rockets (pilot) and 9M14 (co-pilot), see cas.py
D = "hud/hudsetup/vehicles/"; NEWC, NEWA = D + "air/hudelementssovietcas.con", D + "air/hudelementsmi4malyutka.con"; NEW = D + "air/hudelementssoviettrans.con"


def main():
    z = zipfile.ZipFile(SRC); names = {n.lower(): n for n in z.namelist()}; rd = lambda n: z.read(names[n]).decode("latin1").replace("\r", "")
    assert not any(re.search(rf"\b({conf.HUD}|{CAS}|{AT})\b", rd(n)) for n in names if n.endswith((".con", ".tweak", ".txt"))), "number taken"
    t = rd(D + "air/hudelementsgenerictrans.con"); t = t[:t.index("rem -------------------------------------- Flares")].rstrip() + "\n"          # no flares on the Mi-4
    head = "hudBuilder.createSplitNode \t\tVehicleHuds SovietTransHud\nhudBuilder.setNodeLogicShowVariable \tEQUAL GuiIndex %d\n\n" % conf.HUD
    t = head + t[t.index("rem ------ HorizonBar"):].replace("GenericTrans", "SovietTrans"); t, n = re.subn(r"(setNodeColor\s+)0 1 0 1", rf"\g<1>{COLOR}", t); assert n == t.count("setNodeColor") == 7, n
    s = rd(D + "air/hudelementsmi8cas.con"); cross = s[s.index("rem ------ Crosshair"):s.index("rem ------ Hover")].replace("Mi8Cas", "SovietCas").rstrip()          # the same crosshair as on the Mi-8 CAS
    def text(n, x, w, al, kind, val): return f"hudBuilder.createTextNode\t\tSovietCasHud SovietCas{n} {x} 526 {w} 10\nhudBuilder.setTextNodeStyle\t\tFonts/vehicleHudFont_6.dif {al}\nhudBuilder.setTextNodeString{kind}\t{val}\nhudBuilder.setNodeColor\t\t \t{COLOR}\n"
    cas = t.replace("SovietTrans", "SovietCas").replace(f"GuiIndex {conf.HUD}", f"GuiIndex {CAS}") + f"\n{cross}\n\nrem ------ Rockets ------\n" + text("AmmoName", 345, 40, 0, "", '"S-5"') + "\n" + text("AmmoCount", 378, 40, 1, "Variable", "PrimaryAmmoString")
    at = rd(D + "air/hudelementssa341.con").replace("SA341", "Mi4AT").replace("60501", str(AT)).replace('"HOT-2"', '"9M14M"').replace(r"Attack\Mi4AT", r"Attack\SA341"); assert '"9M14M"' in at and at.count(str(AT)) >= 4
    out = {NEW: t, NEWC: cas, NEWA: at}
    for f, a, b in ((D + "hudsetupvehicles.con", "run air/HudElementsGenericTrans.con\n", "run air/HudElementsSovietTrans.con\nrun air/HudElementsSovietCas.con\nrun air/HudElementsMi4Malyutka.con\n"),
                    (D + "hudelementsammobackground.con", "hudBuilder.setNodeLogicShowVariable \tOR GuiIndex 62602\n", None), ("hud/hudsetup/spawninterface/minimapguiindex.tweak", "hudBuilder.setNodeLogicShowVariable \tOR GuiIndex 62603\n", None)):
        s = rd(f); assert s.count(a) == 1, f; out[f] = s.replace(a, a + (b or "".join(re.sub(r"\d+", str(q), a) for q in (conf.HUD, CAS))))
    a = "hudBuilder.setNodeLogicShowVariable \tOR GuiIndex 60501\n"
    for f in ("hud/hudsetup/fullscreenhudguiindexesair.tweak", "hud/hudsetup/spawninterface/minimapguiindex.tweak"): s = out.get(f) or rd(f); assert s.count(a) == 1, f; out[f] = s.replace(a, a + a.replace("60501", str(AT)))          # the sight fills the screen, as on the Gazelle
    for f in (NEW, NEWC, NEWA): p = ROOT / "menu" / f; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(out[f].replace("\n", "\r\n").encode("latin1"))
    with zipfile.ZipFile(ROOT / f"{conf.N}_menu_server.zip", "w", zipfile.ZIP_DEFLATED) as o:
        for f, s in out.items(): o.writestr(names.get(f, f), s.replace("\n", "\r\n").encode("latin1"))
    print("HUD OK", conf.HUD, list(out))


if __name__ == "__main__": main()
