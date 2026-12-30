"""Texts of the .con/.tweak files. Sounds, boarding and service blocks come from PR references (work/reference/heli), the rest is our own."""
import math, re
import model as M
import pit
import physics

N = "mil_the_mi4"
O = "ObjectTemplate."
SPRING = {True: dict(setStrength=40, setDamping=4), False: dict(setStrength=50, setDamping=8)}      # shock absorbers of the main and the nose wheels: numbers of the stock Lynx AH9A
WHEEL_DROP = (.14, .07)      # metres, main and nose: springs sag under gravity, so in the .con wheels sit lower than in the model (tuned in game by rpoxo)
CRATE = "supply_drop_helilight_gb"      # shared PR light supply drop; supply_drop_helilight_mil is in objects/weapons but release archives do not contain it

PIT, CABIN = 0, 1             # LODs of geom 0, the usual PR order: pilots' cockpit, cabin
HUD = 62604                   # pilot's HUD: small, in the colour of the Soviet helicopters. Defined in menu/ and packed by hud.py, stock PR does not have this number


def v(*a): return "/".join(("%.4f" % float(x)).rstrip("0").rstrip(".") if abs(x) > 1e-9 else "0" for x in a)


def blocks(path):
    t = path.read_text("latin1").replace("\r", ""); t = re.sub(r"^beginrem.*?^endrem\n?", "", t, flags=re.S | re.M)
    p = re.split(r"(?m)^(?=ObjectTemplate\.(?:create|activeSafe) )", t); d = {}
    for b in p[1:]: d[b.split("\n")[0].split()[-1].lower()] = b.rstrip() + "\n"
    return d


def setl(b, **k):
    """Replace the values of ObjectTemplate.<key> lines."""
    for key, val in k.items():
        key = key.replace("__", "."); b, n = re.subn(r"(?m)^(ObjectTemplate\.%s) .*$" % re.escape(key), lambda m: f"{m[1]} {val}", b); assert n, key
    return b


def con():
    (a, b), D = WHEEL_DROP, M.A(0, 1, 0); L, R = M.MAIN * [-1, 1, 1] - D * a, M.MAIN - D * a; nl, nr = M.NOSE * [-1, 1, 1] - D * b, M.NOSE - D * b
    mats = "".join(f"{O}mapMaterial {i} {m} 0\n" for i, m in enumerate(("col_heli_normal", "col_heli_engine", "col_heli_flaps", "col_heli_glass", "col_heli_rubber", "col_wreck")))
    t = f"GeometryTemplate.create BundledMesh {N}\nCollisionManager.createTemplate {N}\n\n{O}create PlayerControlObject {N}\n{O}saveInSeparateFile 1\n{O}collisionMesh {N}\n{mats}{O}hasCollisionPhysics 1\n{O}physicsType 3\n{O}hasMobilePhysics 1\n{O}geometry {N}\n"
    for n, p in (("LMainWheel", L), ("RMainWheel", R), ("LNoseWheel", nl), ("RNoseWheel", nr), ("aStick_Pilot", M.STICK * [-1, 1, 1]), ("aStick_CoPilot", M.STICK), ("aRotationFan", pit.FAN)): t += f"{O}addTemplate {N}_{n}\n{O}setPosition {v(*p)}\n"
    for i, n in enumerate(("LMainWheel", "RMainWheel", "LNoseWheel", "RNoseWheel"), 1):
        t += f"\n{O}create Spring {N}_{n}\n{O}collisionPart {i}\n{O}hasCollisionPhysics 1\n{O}physicsType 3\n{O}hasMobilePhysics 1\n{O}geometryPart {i}\n"
    for n, i in (("aStick_Pilot", 5), ("aStick_CoPilot", 6), ("aRotationFan", 7)): t += f"\n{O}create RotationalBundle {N}_{n}\n{O}hasMobilePhysics 1\n{O}geometryPart {i}\n"
    return t + f"\ninclude {N}.tweak\n"


PILOT = (-.47, 1.67, 1.18); COP = (.47, .97, 1.18); EYE = (-.47, 1.69, 1.05)
EXIT_L, EXIT_R = (-1.95, -.80, 1.1), (1.95, -.80, 1.1)
PAX = [(-.70, z) for z in (.82, .32, -.18, -.68)] + [(.70, z) for z in (.82, .32, -.18, -.68, -1.18, -1.68)]
PAXY = .48


def tweak(ref):
    p = physics.blend(); H = blocks(ref / "us_the_h-34/us_the_h-34.tweak"); E = blocks(ref / "ru_the_mi8/ru_the_mi8.tweak")
    ren = lambda b: re.sub(r'(?m)^ObjectTemplate\.modifiedByUser.*\n', "", re.sub(r"us_the_h-34(?!/)", N, b.replace("H-34 Choctaw", "Mi-4 Hound"), flags=re.I))
    ren8 = lambda b: re.sub(r'(?m)^ObjectTemplate\.modifiedByUser.*\n', "", re.sub(r"ru_the_mi8(?!/)", N, b.replace("Mi-8MT Hip-C", "Mi-4 Hound"), flags=re.I))
    out = []; add = out.append
    lods = lambda g, d: "".join(f"GeometryTemplate.setSubGeometryLodDistance {g} {i} {x}\n" for i, x in enumerate(d))
    root = H["us_the_h-34"]; armor = re.search(r"rem ---BeginComp:Armor.*?EndComp ---\n", root, re.S)[0]
    armor = setl(armor, armor__waterLevel="-0.45", armor__deepWaterLevel="-0.25", armor__explosionDamage=v(p["expl"]), armor__hpLostWhileUpSideDown=v(p["upside"])).replace("0/2.28981/1.49678 180/60/180", "0/0.95/2.9 180/60/180").replace("0/1.4122/-1.1622", "0/0.6/-1")
    warn = E["ru_the_mi8"]; warn = re.search(r"rem ---BeginComp:WarningHud.*?EndComp ---\n", warn, re.S)[0]
    hud = re.search(r"rem ---BeginComp:VehicleHud.*?EndComp ---\n", ren(root), re.S)[0]; hud = setl(hud, vehicleHud__vehicleIconPos="58/8")
    kids = [("mainrotor", M.HUB, None), ("tailrotor", M.TAIL, None), ("HeatObject", (0, .3, 2.9), None), ("Copilot", COP, None), ("Gunner", UBT, None), ("passengers", None, None), ("Rotorhead1", (0, -p["arm"], 0), None),
            ("WingL", (-p["wingx"], p["wingy"], 0), (0, 0, -25)), ("WingR", (p["wingx"], p["wingy"], 0), (0, 0, 25)), ("Rudder", (0, 0, p["rudderz"]), (0, 0, -90)), ("BodyWing", None, (0, p["bodyrot"], -90)),
            ("TailEngine", (0, 0, p["tailz"]), (-90, 0, 0)), ("EntryPoint_Door", (-1.2, -.5, -1.68), None), ("EntryPoint_Left", (-1.2, -.7, 1.3), None), ("EntryPoint_Right", (1.2, -.7, 1.3), None)]
    t = f"rem Mi-4 (militia). Physics is a blend of ru_the_mi8 and us_the_h-34, see tools/physics.py\n" + lods(1, (30, 60, 120, 250)) + lods(2, (50, 100, 200))
    t += "GeometryTemplate.compressVertexData 1\nGeometryTemplate.maxTextureRepeat 8\n"
    t += f"{O}activeSafe PlayerControlObject {N}\n{O}setNetworkableInfo BasicInfo\n{O}saveInSeparateFile 1\n{O}castsDynamicShadow 1\n{O}cullRadiusScale 5\n" + armor
    t += f"rem ---BeginComp:Radio ---\n{O}createComponent Radio\n{O}Radio.spottedMessage heli_spotted\nrem ---EndComp ---\n" + hud + warn
    t += f"{O}geometry {N}\n{O}setCollisionMesh {N}\n" + "".join(f"{O}mapMaterial {i} {m}\n" for i, m in enumerate(("col_heli_normal 31", "col_heli_engine 31", "col_heli_flaps 31", "col_heli_glass 1018", "col_heli_rubber 102", "col_wreck 60")))
    t += f"{O}drag 0\n{O}gravityModifier {v(p['grav'])}\n{O}mass {v(p['mass'])}\n{O}inertiaModifier {v(*p['inertia'])}\n{O}floaterMod {v(p['floater'])}\n{O}hasMobilePhysics 1\n{O}hasCollisionPhysics 1\n{O}physicsType Mesh\n{O}aiTemplate pilot_v1_the_mp_ai\nrem -------------------------------------\n"
    t += f"{O}addTemplate S_{N}_Ambient\n{O}addTemplate S_{N}_AmbientDamaged\n"
    for n, pos, rot in kids:
        t += f"{O}addTemplate {n if n == 'HeatObject' else N + '_' + n}\n" + (f"{O}setPosition {v(*pos)}\n" if pos is not None else "") + (f"{O}setRotation {v(*rot)}\n" if rot else "")
    for s in (-1, 1):
        for e, r in (("e_exhaust_startup", 0), ("e_exhaust", -10)): t += f"{O}addTemplate {e}\n{O}setPosition {v(s * M.EXH[-1][0], *M.EXH[-1][1:])}\n{O}setRotation {v(s * 118, r + 35, 0)}\n"
    t += f"rem light supply crate only, as on the Huey / Lynx / Sokol class\n{O}addTemplate {CRATE}\n{O}setPosition -3/0/-1.68\n{O}addTemplate {N}_supplydrop_ammocounter\n{O}addTemplate {N}_pilot_cameraMount\n{O}setPosition {v(*EYE)}\nrem -------------------------------------\n"
    t += f"{O}setSoldierExitLocation {v(*EXIT_L)} -45/0/0\n{O}altSoldierExitPosition {v(*EXIT_R)}\n"
    keep = ("dontClearTeamOnExit", "regulate", "maxVertRegAngle", "noVertRegAngle", "seatAnimationSystem", "soundFilter", "sprintFactor", "vehicleCategory", "listenerObstruction", "damagedAmbientSoundLimit", "hasRestrictedExit")
    t += "".join(l + "\n" for l in root.split("\n") if l.startswith(tuple(O + k for k in keep))) + f"{O}seatInformation {N} {v(*PILOT)} 0/0/0\n"; add(t)
    add(ren(H["s_us_the_h-34_ambient"])); add(ren(H["s_us_the_h-34_ambientdamaged"]))
    for w in ("LMainWheel", "RMainWheel", "LNoseWheel", "RNoseWheel"):
        add(setl(ren(H["us_the_h-34_lmainwheel"]), **SPRING["Main" in w]).replace("LMainWheel", w).replace(f"{O}setNetworkableInfo SpringInfo\n", "")); add(f"{O}activeSafe Sound S_{N}_{w}_Rotation\n")
    # co-pilot
    loc = lambda T, P: v(*(a - b for a, b in zip(T, P)))
    c = ren(H["us_the_h-34_copilot"]); c = setl(c, vehicleHud__vehicleIconPos="58/18", setSoldierExitLocation=loc(EXIT_R, COP) + " 45/0/0", altSoldierExitPosition=loc(EXIT_L, COP))
    c = setl(c, setPosition="0/0.72/-0.13", WarningHud__secondWarningSound="HUD_SPO15_RWR_Lock_Warning"); add(c)      # Soviet warning tone, same as the pilot
    for k in ("s_us_the_h-34_copilot_ambient", "s_us_the_h-34_copilot_ambientdamaged"): add(ren(H[k]))
    add(ren(H["us_the_h-34_copilot_camera"]).rstrip() + f"\n{O}cockpitSubGeom 0\n{O}cockpitLod {PIT}\n"); add(f"{O}activeSafe Sound S_{N}_CoPilot_Camera_RotationRpm\n")
    for b in gunner(ref): add(b)
    # cockpit sticks: set up as on the MH-6 and Kiowa (pitch and roll from the same axes, return to centre), pilot's hands on the grip as on the Merlin
    for n in ("aStick_Pilot", "aStick_CoPilot"):
        ik = "" if n != "aStick_Pilot" else f"rem ---BeginComp:Ik ---\n{O}createComponent Ik\n{O}ik.positionLeft -0.048/0.645/-0.28\n{O}ik.rotationLeft -60/0/-80\n{O}ik.positionRight 0.066/0.63/-0.29\n{O}ik.rotationRight -120/0/100\nrem ---EndComp ---\n"
        add(f"{O}activeSafe RotationalBundle {N}_{n}\n{ik}{O}floaterMod 0\n{O}hasMobilePhysics 1\nrem -------------------------------------\n{O}addTemplate S_{N}_{n}_RotationRpm\nrem -------------------------------------\n{O}setMinRotation 0/-7/-7\n{O}setMaxRotation 0/7/7\n{O}setMaxSpeed 0/25/25\n{O}setAcceleration 0/12/-12\n{O}setInputToPitch PIPitch\n{O}setInputToRoll PIRoll\n{O}setAutomaticReset 1\n"); add(f"{O}activeSafe Sound S_{N}_{n}_RotationRpm\n")
    # cockpit fan: spins by itself while somebody is in the helicopter, same settings as ru_the_mi8amtsh_aRotationFan
    n = "aRotationFan"; add(f"{O}activeSafe RotationalBundle {N}_{n}\n{O}floaterMod 0\n{O}hasMobilePhysics 1\nrem -------------------------------------\n{O}addTemplate S_{N}_{n}_RotationRpm\nrem -------------------------------------\n{O}setMaxSpeed 0/0/1400\n{O}setAcceleration 0/0/1000\n{O}startAutoRotateOnEnter 1\n"); add(f"{O}activeSafe Sound S_{N}_{n}_RotationRpm\n")
    # controls and lift
    for h, sg in (("rotorhead1", 1), ("rotorhead2", -1)):
        b = setl(ren(H["us_the_h-34_" + h]), setMinRotation=v(0, -p["pitch"], -p["roll"]), setMaxRotation=v(0, p["pitch"], p["roll"]), setMaxSpeed=v(0, p["headspeed"], p["headspeed"]))
        b = setl(b, setPosition=v(0, p["arm"], 0) if sg == 1 else "0/0/0")
        if sg < 0: b = setl(b, setRotation="0/-90/0")
        add(b); add(f"{O}activeSafe Sound S_{N}_{'Rotorhead1' if sg == 1 else 'Rotorhead2'}_RotationRpm\n")
    b = setl(ren(H["us_the_h-34_rotor"]), setMinRotation=v(0, 0, p["minrot"]), setMaxRotation=v(0, 0, p["maxrot"]), setAcceleration=v(0, 0, p["accel"]), setTorque=v(p["torque"]), setDifferential=v(p["diff"]), setGearUp=v(p["gearup"]), setGearDown=v(1 - p["gearup"]),
             horizontalSpeedMagnifier=v(p["hsm"]), defaultAngleOfAttack=v(p["aoa"]), maxAngleOfAttack=v(p["aoamax"]), attackSpeed=v(p["attack"])); add(b)
    for k in ("rotationrpm", "idle", "rpm1", "rpm2", "load"): add(ren(H["s_us_the_h-34_rotor_" + k]))
    for w, l in (("wingl", p["wing"]), ("wingr", p["wing"]), ("rudder", p["rudder"]), ("bodywing", p["body"])): add(setl(ren(H["us_the_h-34_" + w]), setWingLift=v(l))); add(ren(H[f"s_us_the_h-34_{w}_rotationrpm"]))
    add(setl(ren(H["us_the_h-34_tailengine"]), setTorque=v(p["tailT"]), setDifferential=v(p["tailD"])))
    for k in ("rotationrpm", "idle", "rpm1", "rpm2", "load"): add(ren(H["s_us_the_h-34_tailengine_" + k]))
    for e, r in (("Door", 1.5), ("Left", 1.2), ("Right", 1.2)): add(f"{O}create EntryPoint {N}_EntryPoint_{e}\n{O}createdInEditor 1\n{O}floaterMod 0\n{O}hasMobilePhysics 0\n{O}setEntryRadius {r}\n")
    add(ren8(E["ru_the_mi8_pilot_cameramount"])); add(f"{O}activeSafe Sound S_{N}_pilot_cameraMount_RotationRpm\n")
    add(ren8(E["ru_the_mi8_camera_pilot"]).rstrip().split("\nrem ---")[0] + f"\n{O}cockpitSubGeom 0\n{O}cockpitLod {PIT}\n"); add(setl(ren(H["us_the_h-34_supplydrop_ammocounter"]), weaponHud__guiIndex=HUD))
    return "\n".join(re.sub(r"\n{2,}", "\n", x.rstrip()) + "\n" for x in out)


GUN, UBT = N + "_ubt", M.UBT; SET = -.12; BORE = (-.003, .100)           # zero point of the gun mesh against the pivot: the axes are those of the stock Berezin, whose sight, camera and sounds the gun keeps; the pivot sits on the line of the barrel, and that line lies in the middle of the gondola
RING, BACK = (.003, .25), -.30                                # centre of the reticle on its sight glass (on top of the gun, see ubt.py), and the eye exactly behind it
YAW, PITCH = (-30, 30), (-4, 55)                                  # limits of the mount as on the real one: 30 degrees to each side, 55 down (4 up here, so that level targets stay in the sight). The eye swings around the pivot and must stay inside the gondola (see through() in ubt_check.py)
MAGS = 6                                                          # ammunition boxes on every Mi-4: one in the gun and five spare
START = (RING[0], BORE[1], .900 - SET)                                   # where the bullet starts, in the axes of the gun: the muzzle. Without it the game starts it at the zero point of the gun, 10 cm under the barrel
ZERO, RINGZ = 200, -.0985                                         # the sight is zeroed at this distance, m; RINGZ - the reticle along the gun


def drop(x, v0=855, k=.0009, g=14.73):
    """Fall of the 7.62 mm bullet in metres after x metres: BF2 gravity, gravityModifier 1, speed loss set so that 1000 m take 1.9 s as for the real round. Calculated, not measured in the game."""
    return g / 2 * ((math.exp(k * x) - 1) / (k * v0)) ** 2


TILT = math.atan((RING[1] - BORE[1] + drop(ZERO)) / ZERO)         # the gun is raised by this angle against the line of sight, radians


def ubt(ref):
    """Gondola gun of all Mi-4 versions: looks like the A-12.7 of the real machine (ubt.py) and fires as the 7.62 mm PKT of the PR vehicles (T-72, BTR): its round, speed, spread, recoil, overheating, 250-round boxes and sounds, as the project owner asked. The settings start from the stock Berezin UBT."""
    t = (ref.parents[2] / "ubt/weapons/stationary/berezin_ubt/berezin_ubt.tweak").read_text("latin1").replace("\r", ""); G = "".join(l + "\n" for l in t.split("\n") if l.startswith("GeometryTemplate.") and "create" not in l and "active" not in l); t = re.sub(r"(?m)^(rem \*\*\*|GeometryTemplate|ObjectTemplate\.(?:creator|modifiedByUser|setCollisionMesh|mapMaterial)).*\n", "", t); t = re.sub(r"\bS_berezin_ubt", "S_" + GUN, t).replace("GenericFireArm berezin_ubt", "GenericFireArm " + GUN)
    def r(a, b): nonlocal t; assert t.count(a) == 1, a; t = t.replace(a, b)
    r(f"{O}geometry berezin_ubt\n", f"{O}geometry {GUN}\n"); r('"BEREZIN UBT"', '"PKT"'); r("762_51_r3", "762_54_g3"); r("velocity 850", "velocity 855"); r("magSize 150", "magSize 250"); r("reloadTime 4", "reloadTime 5"); assert t.count('"coaxial" "pkt"') == 2          # recoil and spread of the PKT are stock here
    S = "objects/weapons/armament/coaxial_mgs/sounds/"; r("objects/weapons/stationary/hmg_m2hb/sounds/m2hb_fire_1p.wav", S + "pkt_coax_1p_fire.wav"); r("objects/weapons/stationary/hmg_m2hb/sounds/m2hb_fire_3p.wav", S + "pkt_coax_3p_fire.wav"); r("objects/weapons/stationary/50cal_m2hb/sounds/m2_reload_1p.ogg", S + "coax_reload.ogg"); r("objects/weapons/stationary/50cal_m2hb/sounds/m2_reload.ogg", S + "coax_reload_3p.ogg"); r("0/1/0.9/1.1/1/1/0/0.98/1.04/", "0/1/0.9/1.1/1/1/0/0.985/1.03/"); r("0/1/0.9/1.1/1/1/0/0.975/1.04/", "0/1/0.9/1.1/1/1/0/0.97/1.03/"); r("minDistance 2\nObjectTemplate.halfVolumeDistance 10", "minDistance 3\nObjectTemplate.halfVolumeDistance 10")
    r("fireInCameraDof 1", f"fireInCameraDof 0\n{O}fire.projectileStartPosition {v(*START)}"); r("nrOfMags 5", f"nrOfMags {MAGS}")
    r("hasCollisionPhysics 1\nObjectTemplate.physicsType Mesh\n", "hasCollisionPhysics 0\n"); r('"mg" "mmg" "1" "600"', '"mg" "mmg" "1" "900"'); r("delayToUse 10", "delayToUse 5"); r("setPosition 0/0.126563/0.773858", f"setPosition {v(*START)}"); r(f"{O}addTemplate e_shellejection_556\n{O}setPosition 0.147246/0.159118/-0.30328\n", ""); t = t.replace("../../common/", "../../../../weapons/common/").replace("../../../weapons/common/overheat", "../../../../weapons/common/overheat").replace("../../../../../", "../../../../")
    return f"GeometryTemplate.create BundledMesh {GUN}\n\n{O}create GenericFireArm {GUN}\n{O}saveInSeparateFile 1\n{O}geometry {N}_ubt\n\ninclude {GUN}.tweak\n", "GeometryTemplate.setSubGeometryLodDistance 1 0 20\nGeometryTemplate.setSubGeometryLodDistance 1 1 45\n" + G + t


def gunner(ref):
    """Gunner inside the gondola: hidden, like a tank gunner, because a sitting soldier does not fit there. Mount as on the door guns of the Mi-8. The stock camera shows the outside model."""
    E = blocks(ref / "ru_the_mi8/ru_the_mi8.tweak"); g = N + "_Gunner"; out = []; loc = lambda T: v(*(a - b for a, b in zip(T, UBT)))
    ren = lambda b: re.sub(r"(?m)^ObjectTemplate\.modifiedByUser.*\n", "", b).replace("ru_the_mi8_LLavett_CupolaBase", g).replace("ru_the_mi8_LLavett", g).replace("Mi-8MT Hip-C", "Mi-4 Hound"); q = "ru_the_mi8_llavett_"
    b = setl(ren(E[q + "cupolabase"]), vehicleHud__vehicleIconPos="66/13", setSoldierExitLocation=loc(EXIT_R) + " 45/0/0", altSoldierExitPosition=loc(EXIT_L), seatInformation=f"{g} 0/0/0 0/0/0"); b = re.sub(r"(?m)^ObjectTemplate\.(seatAnimationSystem|isOpenVehicle|boundingRadiusModifierWhenOccupied).*\n", "", b)
    kid = lambda b, n, p="0/0/0": b if f"addTemplate {n}\n" in b else b.replace("rem -------------------------------------\n", f"rem -------------------------------------\n{O}addTemplate {n}\n{O}setPosition {p}\n", 1)
    act = lambda b: b.replace(f"{O}activeSafe", f"{O}create", 1); out.append(kid(act(b), g + "_Cupola"))
    for k in ("ambient", "ambientdamaged"): out.append(ren(E["s_" + q + "cupolabase_" + k]))
    c = re.sub(r"hasCollisionPhysics 1\nObjectTemplate.physicsType Mesh", f"hasCollisionPhysics 0", ren(E[q + "cupola"])); out.append(kid(act(setl(c, setMinRotation=f"{YAW[0]}/0/0", setMaxRotation=f"{YAW[1]}/0/0")), g + "_Gunmount")); out.append(f"{O}activeSafe Sound S_{g}_Cupola_RotationRpm\n")
    c = re.sub(r"hasCollisionPhysics 1\nObjectTemplate.physicsType Mesh", f"hasCollisionPhysics 0", ren(E[q + "gunmount"])).replace("chhmg_kord_nofreeview", GUN); eye = f"{RING[0] + BORE[0]:g}/{RING[1] * math.cos(TILT) + RINGZ * math.sin(TILT) - BORE[1]:.5f}/{BACK + SET:g}"          # level with the reticle of the raised gun
    c = setl(c, setMinRotation=f"0/{PITCH[0]}/0", setMaxRotation=f"0/{PITCH[1]}/0", setPosition=v(BORE[0], -BORE[1], SET) + f"\n{O}setRotation 0/{-math.degrees(TILT):.4f}/0\n{O}addTemplate gpmg_zoomgun\n{O}addTemplate gpmg_camera_geom1_lod0\n{O}setPosition {eye}\n{O}addTemplate gpmg_camera_geom1_lod0_Zoom\n{O}setPosition {eye}"); out += [act(c), f"{O}activeSafe Sound S_{g}_Gunmount_RotationRpm\n"]
    return out


def passengers(ref):
    P = blocks(ref / "us_the_h-34/the_h-34_passengers/the_h-34_passengers.tweak"); n = N + "_passengers"
    ren = lambda b: re.sub(r'(?m)^ObjectTemplate\.modifiedByUser.*\n', "", re.sub(r"the_h-34_?Passenger", N + "_Passenger", b, flags=re.I)); out = [f"{O}activeSafe Bundle {n}\n"]
    for i, (x, z) in enumerate(PAX, 1): out[0] += f"{O}addTemplate {N}_Passenger{i}\n{O}setPosition {v(x, PAXY, z)}\n{O}setRotation {-90 if x > 0 else 90}/0/0\n"
    for i, (x, z) in enumerate(PAX, 1):
        T = (-1.95 - .35 * (i % 2), -.55, -1.68 + .45 * ((i % 3) - 1)); k = i if i < 9 else i - 8
        lz, lx = (T[0] - x, z - T[2]) if x < 0 else (x - T[0], T[2] - z)
        s = "the_h-34_passenger%d" % k; b = ren(P[s]); b = re.sub(r"(?i)(_Passenger)%d(?=[_ \n])" % k, r"\g<1>%d" % i, b); b = setl(b, setSoldierExitLocation=f"{v(lx, T[1] - PAXY, lz)} 90/0/0")
        b = re.sub(r"(?m)^rem ObjectTemplate\.vehicleHud.*\n", "", b); out.append(b)
        for q in ("ambient", "ambientdamaged"): out.append(re.sub(r"(?i)(_Passenger)%d(?=_)" % k, r"\g<1>%d" % i, ren(P[f"s_{s}_{q}"])))
    for k, b in P.items():
        if "_ik" in k or "camera" in k: out.append(re.sub(r"(cockpitLod) 1", rf"\1 {CABIN}", ren(b)))
    return f"{O}create Bundle {n}\n{O}saveInSeparateFile 1\n\ninclude {n}.tweak\n", "\n".join(out)


def rotor(which):
    n = f"{N}_{which}"; main = which == "mainrotor"
    con = f"GeometryTemplate.create BundledMesh {n}\nCollisionManager.createTemplate {n}\n\n{O}create Rotor {n}\n{O}saveInSeparateFile 1\n{O}collisionMesh {n}\n{O}mapMaterial 0 col_heli_engine 0\n{O}hasCollisionPhysics 1\n{O}physicsType 3\n{O}geometry {n}\n\ninclude {n}.tweak\n"
    d = (25, 50, 200) if main else (15, 40)
    t = "".join(f"GeometryTemplate.setSubGeometryLodDistance {g} {i} {x}\n" for g in (0, 1) for i, x in enumerate(d)) + f"GeometryTemplate.compressVertexData 1\nGeometryTemplate.maxTextureRepeat 16\n{O}activeSafe Rotor {n}\n{O}setNetworkableInfo BasicInfo\n{O}saveInSeparateFile 1\n{O}castsDynamicShadow 1\n"
    t += f"{O}cullRadiusScale {'9' * 39 if main else 6}\n{O}geometry {n}\n{O}setCollisionMesh {n}\n{O}mapMaterial 0 col_heli_engine 31\n{O}floaterMod 0\n{O}hasMobilePhysics 0\n{O}hasCollisionPhysics 1\n{O}physicsType Mesh\n"
    if main: t += f"rem -------------------------------------\n{O}addTemplate ade_heliDraft\nrem -------------------------------------\n"
    q = (.16, "7.62935e-007", .45, -.035, 0, "Rotor") if main else (.3, "3.05175e-006", .45, -.1, 1, "TailEngine")
    return con, t + f"{O}changeLodAt {q[0]}\n{O}tolerance {q[1]}\n{O}rotationSpeedMod {q[2]}\n{O}rotationSpeedModBlur {q[3]}\n{O}rotationAxle {q[4]}\n{O}engineName {N}_{q[5]}\n"
