"""CAS versions of the Mi-4 in one folder, mil_ahe_mi4: S-5 rockets, 9M14 missiles and the April Fools one with 40 pods. python3 mil_the_mi4/tools/cas.py (after build.py)
The transport is only read: its body, collision, rotors, engine and wings are shared by name, as ru_ahe_ka29t shares ka29t_*. Pods, rockets and missiles are the stock PR ones. Never writes to the game folder."""
import re, zipfile
from pathlib import Path
import numpy as np
from bf2map import colmesh as C
import build as B, conf, meshlib as L, model as M, paint
from meshlib import Mesh, Charts
from prims import box, tube, lathe

ROOT = Path(__file__).parents[2]; T = conf.N; A = "mil_ahe_mi4"; AIR = ROOT / "mil_the_mi4/objects/vehicles/air"; OUT = AIR / A; CAS = ROOT / "work/reference/cas/vehicles/air"; O = "ObjectTemplate."
S5, AT, AF = A + "_s5", A + "_9m14", A + "_aprilfools"; POD, MIS = "ru_ub32_57mm", "Gazelle_AT3_dummy"
NAME = {S5: "Mi-4 Hound CAS S-5", AT: "Mi-4 Hound CAS 9M14", AF: "Mi-4 Hound CAS 40xS-5"}
HUD_S5, HUD_AT = 59710, 60502                                       # packed by hud.py
ZP, YP = .35, -.62; BEAM = -.24; ZB = (-.10, .80)                   # pods: centre along the machine and height; beam height; the two frames
COL = [1.50 + .53 * i for i in range(20)]       # April Fools: 20 pods a side in one line, a wing wider than the rotor
APEX = (.80, .20)                                       # y, z of the bracket: a frame between the two portholes (z .64 and -.24), above their rims
A3 = lambda *q: np.array(q, float)
PODS = {S5: [(x, YP, ZP) for x in (2.10, 1.50)], AF: [(x, YP, ZP) for x in COL[::-1]], AT: [(x, -.425, .45) for x in (1.80, 1.35)]}
SIGHT = (0, -.72, 3.56); EYE = (0, -.72, 3.86); SEAT = np.array([.47, .97, 1.18])
v = conf.v


# --- racks ------------------------------------------------------------
def racks(c, k, lv):
    """Tube and box frame bolted to the hull. lv 0..2."""
    m = Mesh(c); n = (8, 5, 3)[lv]
    for q, w in (("beam", .95), ("beam40", .95), ("post40", .95), ("rail", .9), ("stay40", .7), ("strut", .5), ("stay", .7)): c.add(q, w, .16 if q[:2] in ("st", "po") else .1, "ext", "metal", 1)          # plain paint: long bars may be squeezed on the UV
    for s in (-1, 1):
        for z in ZB:
            hx = lambda y: float(M.hull_x(y, z)) - .04
            bar = lambda y, x1, ch, h=.07: box(m, (s * (hx(y) + x1) / 2, y, z), (x1 - hx(y), h, .07), ch, dens=1)
            xs = [q[0] for q in PODS[k]]; st = "stay40" if k == AF else "stay"; bar(BEAM, max(xs) + .14, "beam40" if k == AF else "beam")          # one standard for all three: same height, bracket, V, strut, pads and pod holders
            top = A3(s * (float(M.hull_x(*APEX)) + .03), *APEX)
            for x in ((COL[1], COL[10], COL[19]) if k == AF else (max(xs),)):          # photos of the Mi-4AV: two thick tubes in a V from ONE bracket between the portholes, above them. The long row needs two more
                out = A3(s * x, BEAM + .035, z); d = (out - top) / np.linalg.norm(out - top); tube(m, [out, top + d * .04], .030, n, st)
                if lv < 2: box(m, (out[0], BEAM + .05, z), (.10, .05, .12), "lug", dens=1)
            if lv < 2: tube(m, [(s * 1.16, BEAM - .02, z), (s * .66, -.74, z)], .026, n, "strut"); box(m, (s * (hx(BEAM) + .05), BEAM, z), (.05, .20, .20), "pad", dens=1)
            if k == S5 or (k == AF and lv < 2):
                for x in xs: box(m, (s * x, (BEAM + YP + .24) / 2 - .015, z), (.09, .12, .16), "pylon", dens=1)
        box(m, (s * (float(M.hull_x(*APEX)) + .015), *APEX), (.09, .17, .17), "apex", dens=1)          # the bracket of the V
        if k == AF:
            for i in range(3, 20, 4): box(m, (s * (COL[i] + .265), BEAM, sum(ZB) / 2), (.05, .07, ZB[1] - ZB[0]), "post40", dens=1)          # ribs between the two spars
        if k == AT:
            for x, y, z in PODS[k]:
                box(m, (s * x, BEAM - .065, z), (.05, .07, 1.05), "rail", dens=1)
                if lv < 2: box(m, (s * x, BEAM - .115, z - .1), (.03, .05, .10), "shoe", dens=1)
    if k == AT:
        box(m, SIGHT, (.20, .20, .40), "sight", dens=1)
        if lv < 2: lathe(m, [(0, .085), (.05, .085), (.05, .07), (.03, .065), (.03, 0)], (12, 8)[lv], "lens", (0, 0, 1), (SIGHT[0], SIGHT[1], SIGHT[2] + .20))
    return m


def texture(c, ms, W=512):
    lv = [(m, i) for q in ms.values() for i, m in enumerate(q)]; s = c.pack("ext", W, W, lv, ROOT / "work/mi4uv/cas"); print("стойки: пикселей на метр %.0f, занято %.0f %%" % (s, 100 * c.used["ext"]))
    names, P3, N3, K = paint.texels(c, [(m, {}) for m, _ in lv], "ext", W, W); m = K >= 0; P, N, k = P3[m], N3[m], K[m]; nm = np.array(names)[k]
    f = paint.Noise(5); g = f.fbm(P, 3., 4)[:, None]; fine = f.fbm(P + 7, 16., 3)[:, None]; col = paint.GREEN * .88 * (1 + (g - .5) * .30 + (fine - .5) * .16); gl = np.full(len(P), 45.)
    bare = np.clip((fine[:, 0] - .60) * 9, 0, 1) * .55; bare[np.isin(nm, ["rail", "shoe", "lug"])] = .75; col = col * (1 - bare[:, None]) + np.array([98, 98, 94]) * (.8 + .4 * fine) * bare[:, None]; gl += 60 * bare
    r = np.hypot(P[:, 0] - SIGHT[0], P[:, 1] - SIGHT[1]); q = (nm == "lens") & (r < .064); col[q] = (24, 34, 44); gl[q] = 230
    tri = np.concatenate([p for q in ms.values() for _, p, *_ in q[0].soup()]); col *= (.62 + .38 * paint.ao(P, N, tri, 48, 512, reach=.35))[:, None]
    X = np.zeros((W, W, 4)); X[..., :3] = paint.GREEN * .8; X[..., 3] = 40; X[m, :3] = np.clip(col, 0, 255); X[m, 3] = gl; X, _ = paint.dilate(X, m, 6); b = np.zeros((W, W, 4)); b[..., :3] = (128, 128, 255); b[..., 3] = X[..., 3]
    return np.clip(X, 0, 255).astype(np.uint8), b.astype(np.uint8)


# --- text -------------------------------------------------------------
PARTS = ("LMainWheel", "RMainWheel", "LNoseWheel", "RNoseWheel", "aStick_Pilot", "aStick_CoPilot", "aRotationFan", "copilot", "CoPilot_Camera", "pilot_cameraMount", "Camera_pilot", "supplydrop_ammocounter", "Gunner", "Gunner_Cupola", "Gunner_Gunmount", "Gunner_Ambient", "Gunner_AmbientDamaged", "Ambient", "AmbientDamaged", "copilot_Ambient", "copilot_AmbientDamaged")
OWN = {p.lower() for p in PARTS}


def ren(t, k):
    """Own names for everything tied to a seat or a moving part; the rest stays the transport's."""
    def f(m):
        s = m[2] or ""; base = re.sub(r"(?i)_(Rotation|RotationRpm)$", "", s[1:]); return (m[1] or "") + k + s if base.lower() in OWN else m[0]
    t = re.sub(rf"(?i)\b(S_)?{T}((?:_\w+)?)\b", f, t); return re.sub(rf"(?m)^(ObjectTemplate\.(?:create|activeSafe) \S+|{O}seatInformation) {T}\b", rf"\1 {k}", t).replace("_supplydrop_ammocounter", "_hud")


def blocks(t): return [b.rstrip() + "\n" for b in re.split(r"(?m)^(?=ObjectTemplate\.(?:create|activeSafe) )", t)]


def head(b): return b.split("\n")[0].split()[-1].lower()


def one(p, a, b, t):
    t, n = re.subn(p, b if callable(b) else lambda m: m.expand(b), t); assert n == a, (p, n); return t


def armament(k):
    """Rocket launcher after ru_ahe_ka29t_s8kom_armament; the pilot selects it and fires with the main button."""
    src = "ru_ahe_ka29t_s8kom_armament"; t = (CAS / f"ru_ahe_ka29t/{src}/{src}.tweak").read_text("latin1").replace("\r", ""); n = k + "_armament"; big = k == AF
    t = re.sub(rf"(?m)^(rem \*\*\*|{O}(creator|modifiedByUser)).*\n", "", t).replace(src, n); t = one(r'hudName "S-8KOM"', 1, 'hudName "S-5"', t); t = one(r"guiIndex -1", 1, f"guiIndex {HUD_S5}", t)
    t = one(r"roundsPerMinute 1800", 1, f"roundsPerMinute {1800 if big else 900}", t); t = one(r"addFireRate 1\nObjectTemplate.fire.burstSize 8", 1, "addFireRate 2", t); t = one(r"addBarrelName ru_b8v20a", 1, f"addBarrelName {k}_barrel", t)
    t = one(r"nrOfMags 1\n", 1, f"nrOfMags {2 if big else 1}\n", t); t = one(r"magSize 80", 1, f"magSize {640 if big else 128}", t); t = one(r"(?m)^(begin|end)rem\n", 2, "", t); t = one(r"itemIndex -1", 1, "itemIndex 1", t)
    t = one(r"ahe_light_rockets_1800rpm_ai", 1, "ahe_light_rockets_1800rpm_ai" if big else "ahe_rockets_900rpm_ai", t); t = one("rocket_s8", 1, "rocket_s5", t)
    p = "".join(f"{O}addTemplate {q}\n{O}setPosition {v(s * x, y, z)}\n" for x, y, z in PODS[k] for s in (-1, 1) for q in (POD, k + "_barrel"))
    t = one(r"rem outer to inner pylons fire order\n(?:ObjectTemplate\.(?:addTemplate ru_b8v20a|setPosition \S+)\n)+", 1, "rem outer to inner pylons fire order\n" + p, t)
    return f"{O}create Bundle {n}\n\ninclude {n}.tweak\n", t.rstrip() + f"\n\n{O}create Bundle {k}_barrel\n{O}createdInEditor 1\n{O}floaterMod 0\n{O}hasMobilePhysics 0\nrem -------------------------------------\n{O}addTemplate e_muzz_rocketpod\n{O}setPosition 0/0/-1.6\nrem -------------------------------------\n"


def gunner(k, cop):
    """The co-pilot becomes the missile operator: seat of the transport, weapons and sight of the Gazelle."""
    g = "saf_ahe_sa341l"; D = {head(b): b for b in blocks((CAS / f"{g}/{g}.tweak").read_text("latin1").replace("\r", ""))}; out = []
    fix = lambda b: re.sub(rf"(?m)^{O}modifiedByUser.*\n", "", re.sub(g, k, b, flags=re.I)).replace("_AT3_launcher_wire", "_9M14_launcher").replace("_gunner_AT3_Camera", "_gunner_Sight")
    add = "".join(f"{O}addTemplate {k}_{w}\n" for w in ("gunner_Standard", "9M14_launcher", "gunner_Sight")) + f"{O}setPosition {v(*(np.array(EYE) - SEAT))}\n"
    cop[0] = one(rf"(?m)^({O}addTemplate {k}_CoPilot_Camera)$", 1, add.replace("\\", "") + r"\1", cop[0]); cop[0] = one("unarmed_copilot_v5_the_mp_ai", 1, "gunner_v4_ahe_mp_ai", cop[0]); cop[0] = one(rf"{O}vehicleHud.guiIndex 45030\n", 1, "", cop[0])
    for n, b in D.items():
        if "_gunner_standard" in n: out.append(fix(b))
        elif "_at3_launcher_wire" in n:
            b = fix(b)
            if n == g + "_at3_launcher_wire":
                b = one(r'hudName "[^"]*"', 1, 'hudName "9M14M MALYUTKA"', b); b = one("guiIndex 60501", 1, f"guiIndex {HUD_AT}", b); b = one("addBarrelName hot_dummy_cap", 1, "addBarrelName " + MIS, b); b = one("projectileTemplate hot2_missile_tv", 1, "projectileTemplate Gazelle_AT3_tv", b)
                p = "".join(f"{O}addTemplate {MIS}\n{O}setPosition {v(*(np.array([s * x, y, z]) - SEAT))}\n" for x, y, z in PODS[k] for s in (-1, 1)); b = one(r"(?:ObjectTemplate\.(?:addTemplate hot_dummy\w*|set(?:Position|Rotation) \S+)\n)+", 1, p, b)
            out.append(b)
        elif "_gunner_at3_camera" in n:
            b = fix(b)
            if "rotationrpm" not in n: b = one(r"setMinRotation \S+", 1, "setMinRotation -60/-10/0", b); b = one(r"setMaxRotation \S+", 1, "setMaxRotation 60/25/0", b); b = one(r"setPivotPosition \S+", 1, "setPivotPosition 0/0/0", b); b = b.rstrip() + f"\n{O}cockpitSubGeom 0\n{O}cockpitLod {conf.PIT}\n"
            out.append(b)
    return out


def variant(k):
    con = (AIR / T / f"{T}.con").read_text().replace("\r", ""); con = one(r"(?m)^(GeometryTemplate|CollisionManager)\.create.*\n", 2, "", con).lstrip(); con = ren(con, k).replace(f"include {T}.tweak", f"include {k}.tweak")
    t = (AIR / T / f"{T}.tweak").read_text().replace("\r", ""); bl = blocks(t); keep = [b for b in bl[1:] if head(b) == T or re.sub(r"(?i)_(Rotation|RotationRpm)$", "", re.sub(r"^s_", "", head(b))[len(T) + 1:]) in OWN]
    bl = [ren(b, k) for b in keep]; r = bl[0]; assert head(r) == k
    r = one(rf"{O}addTemplate {T}_passengers\n", 1, "", r); r = one(rf"rem light supply crate.*\n{O}addTemplate {conf.CRATE}\n.*\n", 1, "", r); hudline = f"{O}addTemplate {k}_hud\n"; r = one(hudline, 1, f"{O}addTemplate {k}_racks\n" + (hudline if k == AT else f"{O}addTemplate {k}_armament\n"), r)
    r = r.replace("menuIcon_the_medium", "menuIcon_ahe_medium").replace("mini_the_medium", "mini_ahe_medium"); r = one("pilot_v1_the_mp_ai", 1, "pilot_v1_ahe_mp_ai", r)
    r = one(r"(setSoldierExitLocation|altSoldierExitPosition) (-?)1.95/-0.8/1.1", 2, r"\1 \g<2>1.95/-0.8/3", r)          # clear of the pods and of the missiles
    bl[0] = r; i = next(i for i, b in enumerate(bl) if head(b) == k + "_copilot"); cop = [bl[i]]
    cop[0] = one(r"setSoldierExitLocation 1.48/-1.77/-0.08", 1, "setSoldierExitLocation 1.48/-1.77/1.82", cop[0]); cop[0] = one(r"altSoldierExitPosition -2.42/-1.77/-0.08", 1, "altSoldierExitPosition -2.42/-1.77/1.82", cop[0]); cop[0] = cop[0].replace("menuIcon_the_medium", "menuIcon_ahe_medium")
    j = next(j for j, b in enumerate(bl) if head(b) == k + "_gunner"); bl[j] = one(r"(setSoldierExitLocation|altSoldierExitPosition) (\S+?)/(\S+?)/\S+", 2, lambda m: f"{m[1]} {m[2]}/{m[3]}/{v(3 - conf.UBT[2])}", bl[j]).replace("menuIcon_the_medium", "menuIcon_ahe_medium")
    extra = gunner(k, cop) if k == AT else []; bl[i] = cop[0]
    if k == AT: j = next(j for j, b in enumerate(bl) if head(b) == k + "_copilot_camera"); bl[j] = one(r"(setInputToPitch PIMouseLookY\n)", 1, rf"\1{O}CameraId 1\n", bl[j])
    else: bl = [b for b in bl if head(b) != k + "_hud"]
    t = f"rem {NAME[k]}. Body, rotors, engine and wings are those of {T}, see tools/cas.py\n" + "\n".join(bl + extra); return con, t.replace('hudName "Mi-4 Hound"', f'hudName "{NAME[k]}"')


def rack_con(n):
    con = f"GeometryTemplate.create BundledMesh {n}\nCollisionManager.createTemplate {n}\n\n{O}create SimpleObject {n}\n{O}saveInSeparateFile 1\n{O}collisionMesh {n}\n{O}mapMaterial 0 metal 0\n{O}hasCollisionPhysics 1\n{O}physicsType 3\n{O}geometry {n}\n\ninclude {n}.tweak\n"
    return con, "".join(f"GeometryTemplate.setSubGeometryLodDistance 0 {i} {d}\n" for i, d in enumerate((35, 130))) + f"GeometryTemplate.compressVertexData 1\nGeometryTemplate.maxTextureRepeat 16\n{O}activeSafe SimpleObject {n}\n{O}saveInSeparateFile 1\n{O}cullRadiusScale 5\n{O}geometry {n}\n{O}setCollisionMesh {n}\n{O}mapMaterial 0 metal 3031\n{O}hasMobilePhysics 0\n{O}hasCollisionPhysics 1\n{O}physicsType Mesh\n"


def main():
    c = Charts(); ms = {k: [racks(c, k, i) for i in range(3)] for k in (S5, AT, AF)}; X, b = texture(c, ms); tx = f"objects/vehicles/air/{A}/textures/{A}_racks"
    B.wtex(OUT / f"textures/{A}_racks_c.dds", X, False); B.wtex(OUT / f"textures/{A}_racks_b.dds", b, True); mats = dict(ext=(0, b"", [(tx + "_c.dds").encode(), (tx + "_b.dds").encode(), L.LUT]))
    def put(rel, t): p = OUT / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t.replace("\n", "\r\n").encode("ascii"))
    for k in (S5, AT, AF):
        d = f"{k}/" if k == AF else ""; n = k + "_racks"; a, t = variant(k); put(f"{d}{k}.con", a); put(f"{d}{k}.tweak", t)
        a, t = rack_con(n); put(f"{d}{n}/{n}.con", a); put(f"{d}{n}/{n}.tweak", t); L.write_bundled(OUT / f"{d}{n}/meshes/{n}.bundledmesh", [ms[k]], mats)
        full, far = B.tris(ms[k][1]), B.tris(ms[k][2]); (OUT / f"{d}{n}/meshes/{n}.collisionmesh").write_bytes(C.dump(C.ColMesh((0, 10), [[[L.make_col(0, *full), L.make_col(1, *far), L.make_col(2, *far)]]])))
        if k != AT: n = k + "_armament"; a, t = armament(k); put(f"{d}{n}/{n}.con", a); put(f"{d}{n}/{n}.tweak", t)
        print(k, "стойки, треугольников", [m.tris() for m in ms[k]])
    for side, ext in (("server", (".con", ".tweak", ".collisionmesh")), ("client", (".bundledmesh", ".dds"))):
        with zipfile.ZipFile(ROOT / f"mil_the_mi4/{A}_{side}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(OUT.rglob("*")):
                if p.suffix in ext: z.write(p, p.relative_to(ROOT / "mil_the_mi4/objects").as_posix())
    print("CAS OK")


if __name__ == "__main__": main()
