---
name: pr-weapons
description: Weapons on Project Reality (BF2) vehicles - a gun in a port or gondola, rocket pods, guided missiles with a mesh of their own, launch rails, racks and how they are held, sights, zeroing, HUD, change of calibre. Use to make an armed version of a vehicle, swap a missile or gun, add a weapon PR does not have, or fix a sight, a rack, firing arcs or weapon icons on the screen.
---

# Weapons

Working example: the armed Mi-4s in `mil_the_mi4/tools/`: `cas.py` (racks and settings), `falanga.py` (a missile of our own), `ubt.py` (a gun mesh of our own), `hud.py`. The hull is covered by `pr-models`, the paint by `pr-textures`.

## What to borrow and what to make
| Case | Do this |
|---|---|
| the weapon exists in PR | use the stock one by name, no private copy |
| the projectile exists, its look does not fit | your own `GeometryTemplate`, the behaviour stays with the stock template |
| PR does not have the weapon | your own mesh; guidance and damage from the closest stock weapon of the same role, and say which one |
| only another calibre is wanted | settings only, the mesh stays |

Replace a stock mesh by your own only when the owner asks for it. The Mi-4 has two such cases: the A-12.7 gun in the gondola and the 9M17M Falanga missile.

## An armed version of a finished vehicle
- Pattern in PR: `ru_ahe_ka29t*`. All versions sit in one folder; hull, collision, rotors and engine are shared by name. Each version has its own root, seats, cameras, wheels, sticks and weapons. The rotor is tied to the engine through `engineName`: rename both or neither.
- **All versions share one rack: same height, brackets, beams and holders.** Only the load changes, and empty places stay empty.
- A hole that only one version needs (open cabin door) is closed in the others by a panel in their own mesh (`door()`), so the shared hull stays as it is. Paint it with the camouflage function of the hull so the pattern goes on.
- Move the exits clear of the load. On a map compare the span with the distance to the neighbours.

## Racks
- **They are carried by the structure.** Before modelling find enlarged photos: which points of the hull, how many tubes, what they pass in front of. Mi-4AV: two beams on pads and two thick tubes in a V from ONE bracket between the portholes, above them. Stock Sokol and Mi-8AMTSh also go to brackets above the windows.
- A tube may pass in front of a window with a gap, but never ends on glass, a rim or a door.
- **A bracket is not a cube**: a plate that follows the skin, with bolts, two cheeks, a pin, a socket at the angle of the tube (`plate`, `joint`).
- **A load is held at two points on its straight part.** A holder over a narrowing nose hangs in the air. Measure the outline of the load along its length first, and check each end on its own.
- **Nothing stands in front of a painted hatch**: `hatches()` in `check.py` asks for 35 cm. A new rail covered two hatches at once and they had to move. Run this check first after every change of the load.
- **Boxes and plugs have all six faces.** "Nobody sees that side" is wrong: somebody looks from below, from behind, or at the next LOD.
- **A rib ends on its spar, not beside it.** The last cross bar of the April Fools wing hung 10 cm beyond the end of the beams, and nobody saw it until `stick.py` was taught to look at the racks.
- Lay long bars in rows on the UV. Every part has its own place, and edges that touch each other do not share a strip of the texture.
- Collision of a rack for vehicles and soldiers: one box a side.
- Four LODs of its own (35, 130 and 250 m), the last one with about 100 triangles.

## Rocket pods
- A stock pod (`ru_ub32_57mm`); the barrel is a separate `Bundle` with `e_muzz_rocketpod` behind the pod.
- Stock PR has at most 32 barrels on one weapon and a magazine of at most 1000. More than that is untested: say so.
- A carrier under the frame, two hooks that enter the body, side stops (`hanger()`).

## Guided missiles
**Copy the launcher whole from ONE stock vehicle**: launcher, projectile, spin and sight. Change only the name, the HUD number, the barrels and the magazine. Look at `projectileTemplate` in the `.tweak`, not at a name that fits: `Gazelle_AT3_tv` exists in the archives, but nothing fires it; the MEC Gazelle fires `hot2_missile_tv`.

A missile of your own is two templates with one mesh:
1. `<name>_dummy`, a `SimpleObject`, lies on the rail. In the launcher `fire.useDummyProjectiles 1` and `fire.addBarrelName <name>_dummy` make it vanish after the launch.
2. `<name>_tv`, a `GenericProjectile`, flies. Take the text of the stock projectile and replace `geometry`, `maxSpeed`, `timeToLive` (range divided by speed) and the place of the smoke, `setPosition`, behind the tail. Guidance (`SeekClosestTargetComp`, `DefaultFollowComp`), damage and sound stay.

The mesh, step by step (the whole path is in `falanga.py`, 140 lines):
1. Sizes from a drawing: length, diameter over the bands, span, places of the canards and tracers.
2. The origin in the middle, nose along +z. A turned body, wings as plates with a blunt rear edge.
3. Four LODs: 517, 106, 40, 20 triangles at 25, 60 and 130 m. Draw a coarse ring a little larger, or the body gets thinner with the distance.
4. A sheet of 512 x 256: colour DXT1, normals with gloss DXT5. Stencils along the body, joints and screws in the paint and the relief.
5. The missile lies on its rail on its bands, the tail level with the end of the rail; the plug and the hose behind it stay after the launch.

Check the path of the missile. On ours the upper wing of the inner missile passes through the line of a rack tube. A projectile flies as a point, so the launch is not disturbed, but name it in the report.

## Guns
- **Gunner in a door who sees the cabin:** only weapons with the camera `gpmg_camera_geom0_lod1`: `rummg_pkp_stationary_nofreeview`, M240D, M60D, L7A2, C6, MG3. Both PKMs in PR show lod0, and their gunner sees through the hull.
- **Gunner in a gondola or turret where a soldier does not fit:** a camera on the outside model, `gpmg_camera_geom1_lod0`, and a hidden gunner (`seatInformation` with zeros, no animation).
- Take the setup from a stock gun through your own small file: `mil_the_mi4_ubt` begins with `berezin_ubt`.
- **In a port of a wall the pivot lies almost in the plane of the plate** (2 cm in front of it on the Mi-4). Then a notch of 14 x 13 cm is enough for 30 degrees to both sides and 55 down. Keep everything wider than the barrel 7-12 cm behind the pivot.
- **No part of the hull turns with the gunner.** A cover that joined the hull to the moving parts stretched away to a far point in game, though it looked right on our pictures.
- Test with the real mesh: every edge of the gun against every triangle of the machine in all 169 directions (`clash()` in `ubt_check.py`).
- **The arcs are limited by the gunner's eye**: it stands behind the pivot and swings round it. Looking down it leaves through the floor, looking aside through the wall, and parts of the own machine vanish (`through` in `ubt_check.py`).
- A gun mesh of your own: `ubt.py` builds one after a side photo from tubes and boxes between sections. Every face takes a piece of the stock texture, so there are no new textures. `GeometryTemplate.create` goes into one `.con`, the others refer to it by name. `ObjectTemplate.geometry` stands both in the `.con` and in the `.tweak`, and the last one wins: change both.
- **Look at a transparent sight as transparent.** Stretch a slanting reticle by 1/cos of its slant.

### Change of calibre
Take everything from ONE stock gun of that calibre: `projectileTemplate`, `velocity`, recoil, deviation, overheating, rate of fire, box, reload, `hudName` and all sounds, 1p and 3p. Otherwise a 7.62 sounds like a .50 cal. For the PKT see `weapons/armament/coaxial_mgs/t72_coax_g.tweak` (855 m/s, 900 rpm, boxes of 250). Example: `ubt()` in `conf.py`; settings only, so `build.py texts` and `cas.py` are enough.

### Zeroing
The game starts the bullet at the zero point of the gun, not at the muzzle, and does not zero a sight by itself.
- `ObjectTemplate.fire.projectileStartPosition x/y/z` = the muzzle in the axes of the gun.
- Raise the gun in its mount: `setRotation 0/-angle/0`, angle = (height of the sight + drop of the bullet) / distance. The Mi-4 is zeroed at 200 m (`ZERO`, `drop`, `TILT` in `conf.py`).
- The eye stands exactly behind the centre of the reticle. Take that centre from the texture, not by eye.
- `ubt_check.py` prints the miss at 10-300 m.

## The operator's sight
- It stands where the real operator had it (on the Mi-4AV a visor inside the cockpit) and is mounted on something. The camera goes to the glass in front of him.
- A gunner's weapon position is counted from his seat, not from the root.

## HUD
`weaponHud.guiIndex` picks the HUD, the files of the menu (`menu_server.zip`) draw it.
- Take a free number, a file of your own in `hud/hudsetup/vehicles/air/`, one line each in `hudsetupvehicles.con`, `hudelementsammobackground.con` and `minimapguiindex.tweak`; a full-screen sight also needs `fullscreenhudguiindexesair.tweak`. `hud.py` does it.
- Mount your archive before `menu_server.zip`.
- Colour: Soviet `1 0 0 1`, western `0 1 0 1`.
- The name of the missile on the screen is a file of its own (`hudelementsmi4falanga.con`). After a change of weapon make sure the old name is gone everywhere, also in the copies for other factions.

## Checks
| With | Sees |
|---|---|
| `cas_check.py` | gaps of the load, the frame against windows and door, the sill through a shut door |
| `stick.py` | what hangs in the air on every version at every distance |
| `check.py` | hatches, references, budgets, names already used by PR |
| `ubt_check.py` | arcs, the miss, what the gunner sees, belt and glass |
| `slits.py`, `uvself.py`, `uvmatch.py` | gaps, UV over itself, foreign paint |
| `everypart.py --cas`, `--fools` | every part of a rack large, for the eye |
| `flicker.py` | flickering of a rack at its distance |

After a change of weapon run everything, not only `cas_check.py`: a new missile touched the hatches, the UV, the gaps and the name on the HUD.

## What to try in game
Files do not show this, so say it: launch and leaving the rail, does the missile vanish from the rail, smoke behind the tail, guidance and range, number and name on the HUD, a hit on the reticle at 200 m, rearming at the base, the LOD change of the missile in flight.
