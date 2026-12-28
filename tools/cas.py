"""CAS versions of the Mi-4 in one folder, mil_ahe_mi4: S-5 rockets, 9M14 missiles, both together, and the April Fools one with 40 pods. All have the cabin door shut. python3 mil_the_mi4/tools/cas.py (after build.py)
The transport is only read: its body, collision, rotors, engine and wings are shared by name, as ru_ahe_ka29t shares ka29t_*. Pods, rockets and missiles are the stock PR ones. Never writes to the game folder."""
import re, zipfile
from pathlib import Path
import numpy as np
from bf2map import colmesh as C
import build as B, conf, meshlib as L, model as M, paint
from meshlib import Mesh, Charts
from prims import box, tube, lathe, grid, earcut, relax

A3 = lambda *q: np.array(q, float)
GUN, MAGS = "mil_ahe_mi4_ubt", 3          # one ammunition box in the gun and two spare
ROOT = Path(__file__).parents[2]; T = conf.N; A = "mil_ahe_mi4"; AIR = ROOT / "mil_the_mi4/objects/vehicles/air"; OUT = AIR / A; CAS = ROOT / "work/reference/cas/vehicles/air"; O = "ObjectTemplate."
S5, AT, MX, AF = A + "_s5", A + "_9m14", A + "_mixed", A + "_aprilfools"; ALL = (S5, AT, MX, AF); ROCKETS, MISSILES = (S5, MX, AF), (AT, MX); POD, MIS = "ru_ub32_57mm", "Gazelle_AT3_dummy"
NAME = {S5: "Mi-4 Hound CAS S-5", AT: "Mi-4 Hound CAS 9M14", MX: "Mi-4 Hound CAS S-5/9M14", AF: "Mi-4 Hound CAS 40xS-5"}
HUD_S5, HUD_AT = 59710, 60502                                       # packed by hud.py
ZP, YP = .35, -.62; BEAM = -.24; ZB = (-.10, .80)                   # pods: centre along the machine and height; beam height; the two frames
COL = [1.50 + .53 * i for i in range(20)]       # April Fools: 20 pods a side in one line, a wing wider than the rotor
APEX = (.80, .20)                                       # y, z of the bracket: a frame between the two portholes (z .64 and -.24), above their rims
PODS = {S5: [(x, YP, ZP) for x in (2.10, 1.50)], AF: [(x, YP, ZP) for x in COL[::-1]], MX: [(1.50, YP, ZP)]}
MISS = {AT: [(x, -.425, .45) for x in (1.80, 1.35)], MX: [(2.05, BEAM + .191, .45)]}          # both together as on the Mi-4AV: rockets under the frame, missile on top of it, outside the V tubes
VISOR = A3(.60, 1.445, 1.50); EYE = (.47, 1.68, 1.84); SEAT = np.array([.47, .97, 1.18])
v = conf.v


# --- racks ------------------------------------------------------------
def door(m, lv):
    """The cabin door, shut: a panel on the curve of the skin, 1 cm proud, with a round window. The body of the transport has no door. Photos of Vantaa: hinged at the rear edge, one window, a handle in front."""
    c = m.c; c.add("door", .95, 1.60, "ext", "door", 1.); c.add("doorin", .95, 1.60, "ext", "doorin", .35); hull = M.on_hull(-1); z1, z0 = M.DOOR; y0, y1 = M.DOORY; sf = lambda d: lambda z, y: (hull(z, y)[0] - A3(d, 0, 0), (z1 - z) / .95, (y1 - y) / 1.60)
    O = []; q = M.doorline(.006, (7, 4, 3)[lv])
    for a, b in zip(q, np.roll(q, -1, 0)): n = max(1, int(np.linalg.norm(b - a) / (.16, .3, .5)[lv])); O += [a + (b - a) * i / n for i in range(n)]
    h = M.circle(M.PORT_R[2][0], M.PORT_R[2][1], (14, 8, 6)[lv]); hs = [h] if lv < 2 else []; U, F = earcut(O, hs)
    for ch, d, sg in (("door", .010, -1), ("doorin", -.030, 1))[:1 if lv == 2 else 2]:
        f = sf(d); V = [f(*u) for u in U]; P, S, G = relax(U, np.array([v[0] for v in V]), np.array([v[1:] for v in V]), F, f, (.008, .02, .05)[lv]); w = np.cross(P[G[:, 1]] - P[G[:, 0]], P[G[:, 2]] - P[G[:, 0]])[:, 0]; G = np.where((w * sg < 0)[:, None], G[:, ::-1], G); m.add(P, S, G, ch, "ext", 0, 40)
    if lv == 2: return
    loop = lambda Q, d: np.array([sf(d)(*u)[0] for u in np.concatenate([Q, Q[:1]])]); E = [loop(np.array(O), .010), loop(np.array(O), -.030)]; grid(m, E, "dedge", (.04, 4.4), mat="door", dens=.4); M.away(m, (-.98, .03, sum(M.DOOR) / 2)); grid(m, [loop(h, .010), loop(h, -.030)], "dhole", (.04, 1.2), mat="door", dens=.4); g = m.g[-1]; T_ = g[0][g[2]]; n_ = np.cross(T_[:, 1] - T_[:, 0], T_[:, 2] - T_[:, 0]); mid = A3(-1, h[:, 1].mean(), h[:, 0].mean())
    if np.einsum("ij,ij->", n_ * A3(0, 1, 1), T_.mean(1) - mid) > 0: g[2] = g[2][:, ::-1]
    R = loop(h, .012)[:-1]; C_ = R.mean(0); M.fan(m, R, C_ - A3(.050, 0, 0), (-1, 0, 0))
    if lv == 0:
        lathe(m, [(-.02, .215), (.020, .205), (.006, .176)], 14, "dring", (-1, 0, 0), C_, mat="metal"); y, z = -.06, z1 - .10; x = float(M.hull_x(y, z)); box(m, (-x - .030, y, z), (.030, .030, .13), "dhandle", mat="metal"); box(m, (-x - .016, y, z + .045), (.030, .05, .04), "dhandle2", mat="metal")
        for y in (.36, -.38): box(m, (-float(M.hull_x(y, z0)) - .020, y, z0 + .03), (.030, .05, .10), "dhin", mat="metal")


def visor(m, lv):
    """Sight of the missile operator, inside the cockpit as on the Mi-4AV: a periscope visor on a bracket of the instrument panel, to the right of his eyes. The sight camera looks out of the windshield in front of him."""
    n = (10, 6)[lv]; p = VISOR; box(m, p, (.095, .095, .16), "visor", dens=1); tube(m, [p + A3(0, -.03, .02), A3(.585, 1.372, 1.62)], .013, n, "vpost"); box(m, (.585, 1.380, 1.61), (.09, .018, .10), "vfoot", dens=1)
    lathe(m, [(0, .024), (.04, .024), (.044, .032), (.066, .035), (.066, .026), (.050, 0)], n, "vcup", (-.35, .25, -.90), p + A3(-.012, .012, -.070), mat="rubber"); lathe(m, [(0, .036), (.03, .036), (.03, .028), (.020, 0)], n, "vlens", (0, 0, 1), p + A3(0, .010, .075), mat="lens")


def racks(c, k, lv):
    """Tube and box frame bolted to the hull. lv 0..2."""
    m = Mesh(c); n = (8, 5, 3)[lv]
    for q, w in (("beam", .95), ("beam40", .95), ("post40", .95), ("rail", .9), ("stay40", .7), ("strut", .5), ("stay", .7)): c.add(q, w, .16 if q[:2] in ("st", "po") else .1, "ext", "metal", 1)          # plain paint: long bars may be squeezed on the UV
    for s in (-1, 1):
        for z in ZB:
            hx = lambda y: float(M.hull_x(y, z)) - .04
            bar = lambda y, x1, ch, h=.07: box(m, (s * (hx(y) + x1) / 2, y, z), (x1 - hx(y), h, .07), ch, dens=1)
            xs = [q[0] for q in PODS.get(k, []) or MISS[k]]; end = max([q[0] for q in PODS.get(k, []) + MISS.get(k, [])]); st = "stay40" if k == AF else "stay"; bar(BEAM, end + .14, "beam40" if k == AF else "beam")          # one standard for all three: same height, bracket, V, strut, pads and pod holders
            top = A3(s * (float(M.hull_x(*APEX)) + .03), *APEX)
            for x in ((COL[1], COL[10], COL[19]) if k == AF else (max(xs),)):          # photos of the Mi-4AV: two thick tubes in a V from ONE bracket between the portholes, above them. The long row needs two more
                out = A3(s * x, BEAM + .035, z); d = (out - top) / np.linalg.norm(out - top); tube(m, [out, top + d * .04], .030, n, st)
                if lv < 2: box(m, (out[0], BEAM + .05, z), (.10, .05, .12), "lug", dens=1)
            if lv < 2: tube(m, [(s * 1.16, BEAM - .02, z), (s * .66, -.74, z)], .026, n, "strut"); box(m, (s * (hx(BEAM) + .05), BEAM, z), (.05, .20, .20), "pad", dens=1)
            if k in (S5, MX) or (k == AF and lv < 2):
                for x in xs: box(m, (s * x, (BEAM + YP + .24) / 2 - .015, z), (.09, .12, .16), "pylon", dens=1)
        box(m, (s * (float(M.hull_x(*APEX)) + .015), *APEX), (.09, .17, .17), "apex", dens=1)          # the bracket of the V
        if k == AF:
            for i in range(3, 20, 4): box(m, (s * (COL[i] + .265), BEAM, sum(ZB) / 2), (.05, .07, ZB[1] - ZB[0]), "post40", dens=1)          # ribs between the two spars
        for x, y, z in MISS.get(k, []):
            u = 1 if y > BEAM else -1          # rails lie on the frame or hang under it
            box(m, (s * x, BEAM + u * .065, z), (.05, .07, 1.05), "rail", dens=1)
            if lv < 2: box(m, (s * x, BEAM + u * .115, z - .1), (.03, .05, .10), "shoe", dens=1)
    door(m, lv)
    if k in MISSILES and lv < 2: visor(m, lv)
    return m


def texture(c, ms, W=512):
    lv = [(m, i) for q in ms.values() for i, m in enumerate(q)]; s = c.pack("ext", W, W, lv, ROOT / "work/mi4uv/cas"); print("стойки: пикселей на метр %.0f, занято %.0f %%" % (s, 100 * c.used["ext"]))
    names, P3, N3, K = paint.texels(c, [(m, {}) for m, _ in lv], "ext", W, W); m = K >= 0; P, N, k = P3[m], N3[m], K[m]; nm = np.array(names)[k]
    f = paint.Noise(5); g = f.fbm(P, 3., 4)[:, None]; fine = f.fbm(P + 7, 16., 3)[:, None]; col = paint.GREEN * .88 * (1 + (g - .5) * .30 + (fine - .5) * .16); gl = np.full(len(P), 45.)
    bare = np.clip((fine[:, 0] - .60) * 9, 0, 1) * .55; bare[np.isin(nm, ["rail", "shoe", "lug"])] = .75; col = col * (1 - bare[:, None]) + np.array([98, 98, 94]) * (.8 + .4 * fine) * bare[:, None]; gl += 60 * bare
    q = np.isin(nm, ["vcup"]); col[q] = (26, 26, 25); gl[q] = 20; q = np.isin(nm, ["visor", "vlens"]); col[q] = A3(52, 56, 50) * (.8 + .4 * fine[q]); q = (nm == "vlens") & (np.hypot(P[:, 0] - VISOR[0], P[:, 1] - VISOR[1] - .010) < .028); col[q] = (24, 34, 44); gl[q] = 230
    q = np.isin(nm, ["door", "dedge", "dhole", "dhandle", "dhandle2", "dhin", "dring"]); col[q] = paint.leftside(P[q], N[q]); y, z = P[:, 1], P[:, 2]; ln = lambda v, w: np.exp(-(v / w) ** 2)          # the door goes on with the camouflage of the hull
    dd = paint.rounded([(M.DOOR[0], M.DOORY[0]), (M.DOOR[0], M.DOORY[1]), (M.DOOR[1], M.DOORY[1]), (M.DOOR[1], M.DOORY[0])], z, y, M.DOORR); wr = np.hypot(z - M.PORT_R[2][0], y - M.PORT_R[2][1]); q = nm == "door"; e = np.clip(ln(dd + .070, .006) * .6 + ln(dd, .012) + ln(y + .42, .006) * .6 * (dd < -.07) + ln(wr - .215, .012) * .4, 0, 1); col[q] *= (1 - .42 * e[q])[:, None]
    per = np.where(np.abs(z - sum(M.DOOR) / 2) * 1.5 > np.abs(y), y, z); hd = ln(dd + .045, .011) * ln((per / .062 - np.round(per / .062)) * .062, .011) * q; an = np.arctan2(y - M.PORT_R[2][1], z - M.PORT_R[2][0]) * .245 / .062; hd = np.maximum(hd, ln(wr - .245, .011) * ln((an - np.round(an)) * .062, .011) * q); col *= (1 + .22 * hd)[:, None]          # rivets
    w = q & (wr < .186); col[w] = (30, 36, 38); gl[w] = 190; q = nm == "doorin"; col[q] = (112, 122, 112)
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
    t = one(r"nrOfMags 1\n", 1, f"nrOfMags {2 if big else 1}\n", t); t = one(r"magSize 80", 1, f"magSize {32 * 2 * len(PODS[k])}", t); t = one(r"(?m)^(begin|end)rem\n", 2, "", t); t = one(r"itemIndex -1", 1, "itemIndex 1", t)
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
                b = one(r'hudName "[^"]*"', 1, 'hudName "9M14M MALYUTKA"', b); b = one("guiIndex 60501", 1, f"guiIndex {HUD_AT}", b); b = one("addBarrelName hot_dummy_cap", 1, "addBarrelName " + MIS, b); b = one("magSize 4", 1, f"magSize {2 * len(MISS[k])}", b)          # the missile itself and its guidance stay those of the MEC Gazelle: hot2_missile_tv
                p = "".join(f"{O}addTemplate {MIS}\n{O}setPosition {v(*(np.array([s * x, y, z]) - SEAT))}\n" for x, y, z in MISS[k] for s in (-1, 1)); b = one(r"(?:ObjectTemplate\.(?:addTemplate hot_dummy\w*|set(?:Position|Rotation) \S+)\n)+", 1, p, b)
            out.append(b)
        elif "_gunner_at3_camera" in n:
            b = fix(b)
            if "rotationrpm" not in n: b = one(r"setMinRotation \S+", 1, "setMinRotation -60/-10/0", b); b = one(r"setMaxRotation \S+", 1, "setMaxRotation 60/20/0", b); b = one(r"setPivotPosition \S+", 1, "setPivotPosition 0/0/0", b); b = b.rstrip() + f"\n{O}cockpitSubGeom 0\n{O}cockpitLod {conf.PIT}\n"
            out.append(b)
    return out


def variant(k):
    con = (AIR / T / f"{T}.con").read_text().replace("\r", ""); con = one(r"(?m)^(GeometryTemplate|CollisionManager)\.create.*\n", 2, "", con).lstrip(); con = ren(con, k).replace(f"include {T}.tweak", f"include {k}.tweak")
    t = (AIR / T / f"{T}.tweak").read_text().replace("\r", ""); bl = blocks(t); keep = [b for b in bl[1:] if head(b) == T or re.sub(r"(?i)_(Rotation|RotationRpm)$", "", re.sub(r"^s_", "", head(b))[len(T) + 1:]) in OWN]
    bl = [ren(b, k) for b in keep]; r = bl[0]; assert head(r) == k
    r = one(rf"{O}addTemplate {T}_passengers\n", 1, "", r); r = one(rf"rem light supply crate.*\n{O}addTemplate {conf.CRATE}\n.*\n", 1, "", r); hudline = f"{O}addTemplate {k}_hud\n"; r = one(hudline, 1, f"{O}addTemplate {k}_racks\n" + (f"{O}addTemplate {k}_armament\n" if k in ROCKETS else hudline), r)
    r = r.replace("menuIcon_the_medium", "menuIcon_ahe_medium").replace("mini_the_medium", "mini_ahe_medium"); r = one("pilot_v1_the_mp_ai", 1, "pilot_v1_ahe_mp_ai", r)
    r = one(r"(setSoldierExitLocation|altSoldierExitPosition) (-?)1.95/-0.8/1.1", 2, r"\1 \g<2>1.95/-0.8/3", r)          # clear of the pods and of the missiles
    bl[0] = r; i = next(i for i, b in enumerate(bl) if head(b) == k + "_copilot"); cop = [bl[i]]
    cop[0] = one(r"setSoldierExitLocation 1.48/-1.77/-0.08", 1, "setSoldierExitLocation 1.48/-1.77/1.82", cop[0]); cop[0] = one(r"altSoldierExitPosition -2.42/-1.77/-0.08", 1, "altSoldierExitPosition -2.42/-1.77/1.82", cop[0]); cop[0] = cop[0].replace("menuIcon_the_medium", "menuIcon_ahe_medium")
    j = next(j for j, b in enumerate(bl) if head(b) == k + "_gunner"); bl[j] = one(r"(setSoldierExitLocation|altSoldierExitPosition) (\S+?)/(\S+?)/\S+", 2, lambda m: f"{m[1]} {m[2]}/{m[3]}/{v(3 - conf.UBT[2])}", bl[j]).replace("menuIcon_the_medium", "menuIcon_ahe_medium")
    bl = [b.replace(f"addTemplate {conf.GUN}\n", f"addTemplate {GUN}\n") for b in bl]; assert sum(GUN in b for b in bl) == 1
    extra = gunner(k, cop) if k in MISSILES else []; bl[i] = cop[0]
    if k in MISSILES: j = next(j for j, b in enumerate(bl) if head(b) == k + "_copilot_camera"); bl[j] = one(r"(setInputToPitch PIMouseLookY\n)", 1, rf"\1{O}CameraId 1\n", bl[j])
    if k in ROCKETS: bl = [b for b in bl if head(b) != k + "_hud"]
    t = f"rem {NAME[k]}. Body, rotors, engine and wings are those of {T}, see tools/cas.py\n" + "\n".join(bl + extra); return con, t.replace('hudName "Mi-4 Hound"', f'hudName "{NAME[k]}"')


def ubt():
    """The gondola gun of the CAS versions: that of the transport with more ammunition."""
    d = AIR / T / conf.GUN; a, t = (re.sub(r"(?m)^GeometryTemplate\..*\n+", "", (d / (conf.GUN + e)).read_text().replace("\r", "")).replace(conf.GUN, GUN).replace(f"{O}geometry {GUN}\n", f"{O}geometry {conf.GUN}\n") for e in (".con", ".tweak")); return a, one(rf"nrOfMags {conf.MAGS}\n", 1, f"nrOfMags {MAGS}\n", t)


def rack_con(n):
    con = f"GeometryTemplate.create BundledMesh {n}\nCollisionManager.createTemplate {n}\n\n{O}create SimpleObject {n}\n{O}saveInSeparateFile 1\n{O}collisionMesh {n}\n{O}mapMaterial 0 metal 0\n{O}hasCollisionPhysics 1\n{O}physicsType 3\n{O}geometry {n}\n\ninclude {n}.tweak\n"
    return con, "".join(f"GeometryTemplate.setSubGeometryLodDistance 0 {i} {d}\n" for i, d in enumerate((35, 130))) + f"GeometryTemplate.compressVertexData 1\nGeometryTemplate.maxTextureRepeat 16\n{O}activeSafe SimpleObject {n}\n{O}saveInSeparateFile 1\n{O}cullRadiusScale 5\n{O}geometry {n}\n{O}setCollisionMesh {n}\n{O}mapMaterial 0 metal 3031\n{O}hasMobilePhysics 0\n{O}hasCollisionPhysics 1\n{O}physicsType Mesh\n"


def main():
    c = Charts(); ms = {k: [racks(c, k, i) for i in range(3)] for k in ALL}; X, b = texture(c, ms); tx = f"objects/vehicles/air/{A}/textures/{A}_racks"
    B.wtex(OUT / f"textures/{A}_racks_c.dds", X, False); B.wtex(OUT / f"textures/{A}_racks_b.dds", b, True); mats = dict(ext=(0, b"", [(tx + "_c.dds").encode(), (tx + "_b.dds").encode(), L.LUT]), glass=B.MATS["glass"])
    def put(rel, t): p = OUT / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(t.replace("\n", "\r\n").encode("ascii"))
    a, t = ubt(); put(f"{GUN}/{GUN}.con", a); put(f"{GUN}/{GUN}.tweak", t)
    for k in ALL:
        d = f"{k}/" if k == AF else ""; n = k + "_racks"; a, t = variant(k); put(f"{d}{k}.con", a); put(f"{d}{k}.tweak", t)
        a, t = rack_con(n); put(f"{d}{n}/{n}.con", a); put(f"{d}{n}/{n}.tweak", t); L.write_bundled(OUT / f"{d}{n}/meshes/{n}.bundledmesh", [ms[k]], mats)
        full, far = B.tris(ms[k][1]), B.tris(ms[k][2]); (OUT / f"{d}{n}/meshes/{n}.collisionmesh").write_bytes(C.dump(C.ColMesh((0, 10), [[[L.make_col(0, *full), L.make_col(1, *far), L.make_col(2, *far)]]])))
        if k in ROCKETS: n = k + "_armament"; a, t = armament(k); put(f"{d}{n}/{n}.con", a); put(f"{d}{n}/{n}.tweak", t)
        print(k, "стойки, треугольников", [m.tris() for m in ms[k]])
    for side, ext in (("server", (".con", ".tweak", ".collisionmesh")), ("client", (".bundledmesh", ".dds"))):
        with zipfile.ZipFile(ROOT / f"mil_the_mi4/{A}_{side}.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(OUT.rglob("*")):
                if p.suffix in ext: z.write(p, p.relative_to(ROOT / "mil_the_mi4/objects").as_posix())
    print("CAS OK")


if __name__ == "__main__": main()
