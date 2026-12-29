---
name: pr-models
description: New vehicles and objects for Project Reality (BF2) from scratch to PR standards - geometry, LODs, wreck, collision, seats, cargo, physics, checks and test installation. Use to create or fix a vehicle or object, add polygons, fix glass, gaps, floating parts, seat views or flight physics, or put your model on a map for testing. For paint, UV and texture formats see pr-textures.
---

# New model for Project Reality

Working example: a militia Mi-4 helicopter, `mil_the_mi4/tools/`. No Blender: shape is Python code, verified with its own renderer. The principles apply to a Blender or 3ds Max workflow too.

## Rules
- Only read the game folder. Install a test build only with the owner's permission and a backup of `mods\pr`. Never touch the backup.
- Do not pass off someone else's mesh or texture as yours. Sounds, effects, animations and weapons may be referenced from PR: list them in the model README.
- In reports separate: calculated from files, own render, tested in game.

## Workflow
1. **References in the mod.** Find 2–3 similar PR vehicles and one of the same faction. Read triangles per LOD, texture sizes, materials, object tree, seats, cargo and physics from the files, not from memory.
2. **Photos of the real machine** from several sides (Wikimedia Commons, scale-modeller walkarounds) and a three-view drawing. Write down dimensions and a list of visible details. Do not invent a detail that no photo shows. Study left and right sides separately and do not mix photos of different airframes. **Count the face of the machine on a photo from the front**: panes, posts, wipers, doors and their rails. Solve the corners of the glazing and its windows from several photos at once with `camfit.py`.
3. **Shape**: smooth body sections, then openings, glass, landing gear, small parts, cabin, wreck.
4. **LODs, UV, textures, collision.**
5. **`.con` and `.tweak`** from the reference vehicle, physics.
6. **Build and check**: `bash mil_the_mi4/tools/all.sh` (about 5 minutes together with the checks, the pictures, the model sheet and the OBJ export).
7. **Look at the pictures** next to the photos, from outside and from every seat, including backward and down. Automatic checks miss what is ugly or wrong.
8. **Acceptance by [`audit.md`](audit.md)** before anybody else sees the model: numbers next to PR, 30 close views, outline over a photo, flicker, collision, and the model sheet with everything a reviewer asks for. The file also lists PR norms and mistakes that ordinary checks missed.
9. **Test in game**, collect remarks, fix, back to step 6.

## Names and folders
- `<faction>_<class>_<name>`: `mil_the_mi4`, `ru_the_mi8`, `us_the_uh60`. `the` transport helicopter, `ahe` attack helicopter, `jep` light vehicle, `trk` truck, `apc`, `ifv`, `tnk`. Lower case, no spaces. Compare with the closest PR vehicle.
- The name must not occur in PR archives: `check.py` verifies. If your own archive is already installed, it reports your own names as taken; that is not an error.
- `objects/vehicles/<air|land|sea>/<name>/`: `<name>.con`, `<name>.tweak`, `meshes/`, `textures/`; rotors and passengers in subfolders.
- Two archives: server (`.con`, `.tweak`, `.collisionmesh`) and client (`.bundledmesh`, `.dds`).

## Budgets (triangles, measured in PR files)
| Vehicle | Outside LOD0 / 1 / 2 / 3 / 4 | Inside |
|---|---|---|
| Chinook | 11635 / 7629 / 4498 / 2166 / 467 | 4915 |
| Mi-8AMTSh | 9056 / 6270 / 2598 / 665 | 8600 + 7838 |
| Mi-8 | 6568 / 4143 / 1676 / 246 | 7369 |
| UH-60 | 6056 / 3494 / 1288 / 188 | 5985 |
| Lynx | 5976 / 3954 / 1721 / 440 / 100 | 4777 |
| Lynx AH-9A | 9426 / 6123 / 2414 / 607 / 130 | 6875 |
| Z-9B | 7654 / 5625 / 3109 / 1131 / 172 | 9703 |
| Z-9WA | 9649 / 6916 / 3456 / 1361 / 172 | 7539 |
| **Mi-4 example** | 16129 / 10223 / 4387 / 1887 / 289 | 12871 (pilots) + 3411 |

- Best references to compare with: Z-9 (`ch_the_z9b`, `ch_ahe_z9wa`) and Lynx (`gb_the_lynx`, `gb_the_lynx_ah9a`), for shape, UV and LODs.
- A usual helicopter has 5.5–9 thousand, the top end is 11–12 thousand (MV-22 at 16959 is an exception). Our example is above that by its owner's choice. Spend polygons where the silhouette shows: body curves, glass, gear, rotor hub. Keep distant LODs cheap.
- **LOD steps.** Each LOD keeps about half of the previous one: the medians of 76 PR helicopters are 66, 53, 36 and 21 %. Our Mi-4 kept 27 and 23 % and the switch was easy to notice; now it keeps 63, 43, 43 and 15 % and the outline changes by 0.8–1.6 %, 8 % at the last switch (Lynx: 12.5 %). No PR vehicle has more than five LODs. **The last LOD has less than 300 triangles and one material**: the [PR documentation](https://realitymod.gitlab.io/public/RealityDocs/modding/objects/optimization/cull-and-lod-distances.html) asks for it, `thin()` in `meshlib.py` does it. Make an in-between LOD from its neighbour: drop the small parts (`middle`), or take the coarse level with rounder sections (`FAR` in `model.py`).
- **Rotors and guns have LOD distances of their own**, so put the whole machine together at every distance. Checking parts one by one missed a tail rotor 11 cm off the fin from 40 m and a main rotor 68 cm above its shaft from 200 m.
- The pilots' model is the easiest place to save: drop every triangle that cannot be seen from either pilot seat. Players move the camera, so test many head positions (ours: 72, up to 30 cm sideways, forward and back, 20 cm up, full turn, at least 12 cm from the glass). Keep the nose whole, or a ragged edge shows when leaning. `cull.py`: 18893 -> 12871.
- The wreck has its own LODs; Chinook has 6910 in the first, our Mi-4 8235 / 3015 / 1266 / 298.
- Collision of the hull in PR (48 helicopters, medians): bullets 4143, vehicles 92, soldiers 180. On weapon racks the layers for vehicles and soldiers are plain boxes.
- Make a feature real geometry when it casts depth at close range (grilles, louvres, hatches with a lip). Rivets and panel lines stay in the texture.

## Hard surfaces and acceptance
Adapted from [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (MIT; hardsurface-modeling, retopology-uv, texture-baking, asset-qa) to our scripts. Blender is not needed. The originals are next to this skill: `blender-hardsurface-modeling`, `blender-retopology-uv`, `blender-texture-baking`, `blender-asset-qa`. For UV and baking see `pr-textures`.

**Before details.** Settle the main shapes from the front, the side and three-quarter at game distance, one known dimension and the contact points. Panels and fasteners come after that.

**Light**
- A flat panel with a gradient: look at vertex normals, hard edges and the diagonal of the quad. Split a non-planar polygon by hand.
- A patch around a window takes the normals of the skin, not its own, or the shadow breaks at the cut-out.
- Check with a striped reflection: `python3 mil_the_mi4/tools/shade.py <folder>` draws `zebra.png`. Stripes run smoothly on smooth skin and jump at a break. A normal picture with one sun does not show this.
- Give skin that is put together from pieces with cut-outs its normals from the formula of the hull (`hull_normals` in `model.py`), not from the triangles. Light then runs past windows, lids and coarse LODs as on one whole panel.
- Where separately made sheets meet, put one normal on the shared points (`weld`). Leave real edges alone: the limit is about 30° off the mean.
- The stripes do not show the sign of a normal: one that points inward looks the same. Compare normals with the side of the triangle separately.
- Remove triangles covered by other parts (`buried`) after the UV unwrap: before it a piece loses part of its shape and sticks out of its frame. Then run `holes.py`, `solid.py` and `ubt_check.py` again: some removed faces are visible from inside.

**Silhouette**
- A polygon falls short of its circle by `r × (1 − cos(π/n))`. Turn that into pixels at the viewing distance and choose `n` from it. If an outline is off by more than 1 pixel at 6 m, add a side.
- Save triangles where nobody can see them: `shade.py` counts these. Make sure first that they do not show through glass.
- **Rims on a curved skin follow the skin point by point.** A flat ring on the side axis stood off the curved door and the sky showed through. Build every row from the surface function (`porthole` in `model.py`) and share it between all windows.
- **Nothing sits on a lid, grille, hatch, vent or window.** `overlap.py` compares the footprint of every part with every outline, frame and rivets included. It found the nose leg fairing and the exhaust pipe on the louvred lid.
- A cut in a tapering hull has different heights at its two ends: take both from the skin, or the corner patch leaves a wedge open (`doortop`).
- **Bake relief that does not change the outline** (`hipoly.py`): lids, ribs, bolts, rubber beads. Draw them with `m.bake(host charts, material, fn)`; slope the walls, because a ray along the normal never meets a vertical one. Look at the coverage map: half of the triangles were missing once because of a sign in the ray test, and the total alone looked fine.
- **Look at transparent parts as transparent.** The preview drew the sight glass solid, so nobody saw that the stock outline was lopsided and splintered. Mark your own faces with mirrored UV with `0x10000`, or the relief is lit the wrong way round. Stretch a leaning reticle by 1/cos of the lean (`sight()` in `ubt.py`).
- Choose faces for a check by their bounding box, not by vertices in the frame: a large face with no vertex in the frame gets lost.

**Details**
- A control sits on a base, an opening has a rim and a recessed inside, and parts made the same way share one edge radius.
- **A cover must be able to open.** Nothing may stand in front of a painted hatch: `hatches()` in `check.py` asks for 35 cm in front and 2 cm around. On the Mi-4 the air intake covered one hatch and a rack mount covered another.

**Acceptance: what a finding really means**
| Finding | Check before editing |
|---|---|
| Nearly coplanar faces with the same direction | they flicker if visible and different in colour: move them apart or delete the lower one |
| Faces back to back | often just two parts touching. Delete only if no hole opens |
| Floating part | where it is attached; look from several sides and at every LOD distance |
| Open edge | an intended sheet or a hole. On a distant LOD the gondola stern stopped short of the belly and one could see through it from behind: run the last section into the neighbouring part on EVERY LOD |
| Normals pointing inward | parts on wheels and levers use their own coordinates: move them into place before measuring |

In a report give the place, the size in centimetres or triangles, and what the check cannot see.

## `.bundledmesh`
- geom 0 inside view, geom 1 outside, geom 2 wreck. Each camera picks the inside LOD with `cockpitSubGeom` and `cockpitLod`. Keep the PR order: lod0 pilots' cockpit, lod1 cabin. Do not swap them: the shared views on F (`pov_camera_*`) always show lod0.
- Use weapons that already exist in PR, do not make a private copy, and pick one whose camera is `gpmg_camera_geom0_lod1`: `rummg_pkp_stationary_nofreeview` (Mi-8AMTSh), M240D, M60D, L7A2, C6, MG3. Both PKMs in PR show lod0 and do not suit a helicopter door.
- Gun in a place where a soldier does not fit (belly gondola, ball turret): use a camera on the outside model, `gpmg_camera_geom1_lod0`, and hide the gunner like a tank gunner (`seatInformation` with zero offsets, no animation). A stock gun model can be used through your own small setup file. Example: `mil_the_mi4_ubt`, the stock `berezin_ubt` with a stock projectile.
- 48-byte vertex: position, normal, u32 (low byte = part number, `0x10000` mirrored tangent), uv, tangent. Parts use their own coordinates. On distant LODs bake wheels into part 0.
- Winding: the cross product points outward. Normal-map green: plus goes down along v.
- A transparent material (alphamode 1) stores 8 sorted index copies, while `inum` holds the size of ONE.
- Materials: see `pr-textures`. LUT is `Common\Textures\SpecularLUT_pow36.dds`. Texture paths start with `objects/vehicles/...`.

- UV may differ between vehicles that look alike, and may be shared by many: `mec_the_mi17`, `ru_the_mi8`, `ch_the_mi17` and `saf_the_mi8` have identical vertices, UV and indices, only the paint differs. Compare files before treating them as separate references.

## Collision
- Per part: sub 0 empty, 1 intact, 2 wreck; for rotors 0 is still, 1 spinning. Kinds: 0 projectiles, 1 vehicles, 2 soldiers.
- Winding goes INWARD, opposite to the mesh. A BSP tree is required (`meshlib.bsp`).
- Wheel: kind 0 plus one triangle of kind 1 at the lowest point.
- The collision mesh needs at least as many parts as the `geometryPart` numbers in the `.con`.

## `.con`, seats, cargo, physics
- Take the structure of a PR vehicle with the same role and replace names, points and cameras. Verify sound, effect and weapon references against the archives (`check.py`).
- Every seat has a position, pose, camera and exit. Verify the camera with a picture from it.
- Moving stick: `RotationalBundle` with its own `geometryPart` in `.con`; in `.tweak` `setMin/MaxRotation 0/±7/±7`, `setInputToPitch PIPitch`, `setInputToRoll PIRoll`, `setAutomaticReset 1`. Examples: `us_the_mh6`, `us_ahe_kiowa`. Hands use the `Ik` component, example `gb_the_merlin`. Each new part needs an empty entry in `.collisionmesh`.
- Cockpit fan: `RotationalBundle` with its own `geometryPart`; in `.tweak` `setMaxSpeed 0/0/1400`, `setAcceleration 0/0/1000`, `startAutoRotateOnEnter 1`. It spins by itself around its local z while the vehicle is occupied. Example `ru_the_mi8amtsh_aRotationFan`. Model only the blades in that part, with the origin on the axis; motor and guard stay in part 0. The full circle must be clear, not just the pose in the picture.
- Wheels sit lower in the `.con` than in the model, because the springs sag under the vehicle's weight. For the Mi-4 `WHEEL_DROP` in `conf.py`: 11 cm (main) and 7 cm (nose) were tuned in game at strength 50.
- To move one piece of a stock model (a sight from the side to the top) you need your own copy of the mesh: `ubt.py` reads the stock file, finds connected pieces by place, moves them and writes a new `.bundledmesh`; textures stay stock. Do it only when asked. `GeometryTemplate.create` goes into one `.con`, the others refer to it by name. `ObjectTemplate.geometry` stands both in the `.con` and in the `.tweak`, and the last one wins: change both, or the game keeps showing the stock model (`check.py` catches it).
- To change the calibre, take everything from one stock gun of that calibre, not only `projectileTemplate`: `velocity`, recoil, deviation, overheating, rounds per minute, box size, reload time, `hudName` and all sounds (firing 1p and 3p, reload 1p and 3p). Otherwise a 7.62 mm gun still sounds like a .50 cal. The PKT is in `weapons/armament/coaxial_mgs/t72_coax_g.tweak`: `762_54_g3`, 855 m/s, 900 rpm, boxes of 250. The mesh does not change with it. Example: `ubt()` in `conf.py`; settings only, so `build.py texts` and `cas.py` are enough, and only the server archives change.
- Suspension: the wheel is a `Spring` with its own `geometryPart` (`setStrength`, `setDamping`; Lynx AH9A has 40/4 on the main gear and 50/8 on the nose). A wheel that moves alone looks broken. Give the wheel part the piston, fork and axle too, and skin the braces: in one triangle some vertices belong to part 0 and the others to the wheel part, as on the Lynx. Sag goes as 1/strength, so change `WHEEL_DROP` together with the strength.
- Do not skin the hull to a gun that sits in a child seat unless it is proven in game. On the Mi-4 a canvas cover joined the hull to parts turned by the gunner's `RotationalBundle`s (`geometryPart` set in the `.tweak`), and in game the cloth stretched away to a far point, though our pictures looked right: they turn the parts themselves. The cause was not found. A fixed stand under the barrel needs no moving part at all. Wheels and struts skinned to `Spring` parts from the `.con` look right on in-game screenshots.
- Flight sticks and wheels work without `setNetworkableInfo`.
- Warning sounds should match the vehicle's origin for every seat: a block copied from an American helicopter gave the co-pilot the American `HUD_ALR67_RWR_Lock_Warning` instead of `HUD_SPO15_RWR_Lock_Warning`.
- Cargo depends on the group: `helilight` gives the small crate, otherwise the large one. Small: use the shared device `supply_drop_helilight_<faction>` instead of a private copy. If your faction has none, add one in `objects/weapons/armament/supply/helilight/` and make sure your archives contain it.
- Blending physics of two vehicles: first convert to independent quantities (mass, response, turn rate, thrust reserve), average those, then compute coefficients back. Never average raw coefficients. Both must use the same scheme (both have `gravityModifier`), otherwise take a relative. Example `physics.py`.

## Armed versions of a finished helicopter
- Pattern: `ru_ahe_ka29t*`. All versions sit in one folder. Hull, collision, rotors, engine and wings of the base are shared by name; each version has its own root, seats, cameras, wheels, sticks and weapons. The rotor is tied to the engine through `engineName`: rename both or neither.
- Use stock pods and missiles. A rocket barrel is a separate `Bundle` with `e_muzz_rocketpod` behind the pod. To hide a missile after launch: `useDummyProjectiles 1` and `addBarrelName` with the missile's own model.
- A gunner's weapon position is counted from the seat, not from the root. Move the exits clear of the pods.
- Stock PR has at most 32 barrels on one weapon and a magazine of at most 1000. More than that is untested: say so.
- **Racks are carried by the structure.** Find how the real one is attached on enlarged photos BEFORE modelling: which points of the hull, how many tubes, what they pass in front of. Mi-4AV: two beams on pads and two thick tubes in a V from one bracket between the portholes, above them. Stock Sokol and Mi-8AMTSh also go to brackets above the windows. A tube may pass in front of a window with a gap, but never end on glass, a rim or a door.
- All versions use the same height, bracket, beams, holders and struts. A joke version follows the same standard and only gets longer.
- **A store is held at two points on its straight part.** Measure its outline along the length first: a holder over a narrowing nose hangs in the air. A carrier under the frame, two hooks that enter the body, side stops (`hanger()` in `cas.py`). Check each end on its own: "touches somewhere" passes even when one end floats.
- **Copy the launcher whole.** A guided missile is the launcher, projectile, spin and sight together. Take all of them from ONE stock vehicle and change only name, HUD number, barrels and magazine. `Gazelle_AT3_tv` exists in the archives, but no vehicle fires it; the MEC Gazelle fires `hot2_missile_tv`. Check which projectile is really used (`projectileTemplate` in the `.tweak` files), not which one has a matching name.
- A sight has to be mounted on something: put it where the real operator had it (Mi-4AV: a visor inside the cockpit) and the camera at the glass in front of him.
- A hole that only one version needs (open cabin door) is closed in the others by a panel in their own mesh (`door()` in `cas.py`), so the shared body stays as it is. Paint it with the camouflage function of the body so the pattern goes on.
- Example `cas.py`; `cas_check.py` measures gaps to hull, gear, ground, rotor and exits, and that racks stay clear of the portholes. On a test map compare the wing span with the distance to neighbouring vehicles.

## Tools in `mil_the_mi4/tools/`
| File | Does | For a new model |
|---|---|---|
| `meshlib.py`, `raster.c`, `prims.py` | mesh, UV, file writing, raster, tubes, boxes, lathes | as is |
| `bake.py`, `build.py` | baking and archives | change name and part list |
| `model.py` | Mi-4 shape | rewrite, use as a pattern book |
| `paint.py`, `rivets.py` | paint, seams, dirt, glass, rivets | see `pr-textures` |
| `unwrap.py` | low-stretch UV cuts, petals on the round ends | change cut lines and charts |
| `cull.py`, `headview.py` | removes what pilots cannot see; pictures from the tested head positions | change seats |
| `pit.py`, `pitpaint.py` | detailed cockpit for the pilots only | reuse the helpers, place by photo |
| `conf.py`, `physics.py` | texts and physics | change references and points |
| `check.py` | references, budgets, collision, cargo | change the name |
| `holes.py` | see-through gaps and back faces from seats and outside, and behind the pilots' glass from every head position | change eye points and the judged zone |
| `stick.py` | what pokes through the skin, what floats | change points |
| `hipoly.py`, `overlap.py` | baking relief from a detailed mesh; does a part sit on a grille, hatch or window | change `features` |
| `solid.py` | holes in parts: close-ups from all sides | change `SPOTS` |
| `uvmap.py` | UV over textures, fill ratio, smallest gap between charts | as is |
| `preview.py`, `show.py` | pictures from the FINISHED files | change views |
| `wire.py` | wireframes: outside from all sides, cockpit from both seats | change `J` |
| `shade.py` | breaks of light, facets on the outline, triangles nobody sees, jumps of sharpness, striped picture | as is |
| `slivers.py` | thin triangles and crowded vertices per part | as is |
| `nva.py` | the same vehicle for another faction, made from the finished files | change names and paint |
| `hud.py` | HUD files and the menu archive | change numbers and texts |
| `cas.py`, `cas_check.py` | armed versions, their clearances and pictures | change racks, weapons, points |
| `gallery.py`, `closeups.py`, `wire.py` | pictures for the README; a picture without a script goes stale unnoticed | change the list |
| `ubt_check.py` | gun stays inside its walls, never hits its own vehicle, gunner's view | change the gun and limits |
| `install_test.py`, `cas_level.py` | files for a test on a map | change name and places |
| `audit.py` | every number of the model next to seven PR helicopters; empty and double triangles in every mesh | change names |
| `tour.py`, `look.py` | 30 close views with textures; a magnifier, which with `--back` paints back faces red and names the part | change `VIEWS` |
| `photofit.py` | finds the camera of a photo from 6 or more points and draws the outline of the model over it | as is |
| `camfit.py`, `canopy.json` | points of the real machine from several photos at once with unknown cameras; pixels of a photo to metres on a pane or door | your own file of points |
| `lods.py` | triangle tables for the README and the jump of the outline at every LOD switch | as is |
| `flicker.py` | nearly coincident surfaces that flicker at their distance | as is |
| `colfit.py` | does the collision match the visible shape, is the doorway open for bullets | change the doorway |
| `sheet.py` | the model sheet: `MODEL_SHEET.md` with all numbers and the pictures in `preview/sheet` | change names and views |
| `export.py` | OBJ and PNG archive for other programs, paint in layers | change names |
| `uvmatch.py` | does every triangle of the finished files read the pixels painted for it | change the names of the sheets |
| `bent.py` | twisted quads: teeth, wedges and folds that no other check sees | change the list of meshes |
| `uvself.py` | a piece of the UV that covers itself: paint torn into wedges | change the names of the sheets |
| `slits.py` | walks around every part from close by and marks pixels where a back face comes first: gaps of millimetres, open ends | change the list `HARMLESS` |
| `touch.py` | parts of different assemblies that cut each other: the foot of a handrail in a fairing | change the lists of assemblies `SETS` |
| `camo.py` | small parts against the colour of the skin beside them: a rail of the wrong colour on a patch | change the names of the parts |
| `everypart.py` | every part on a picture of its own; `--cas`, `--fools`, `--pit`, `--cabin`, `--only=` | as is |

From the project root: `export PYTHONPATH=.pydeps:tools_ext/pr_portable_map_editor:mil_the_mi4/tools`. Copy `tools/` into the new model's folder.

## Mistakes already made
| What was seen | Cause | Do this |
|---|---|---|
| Ragged ends of exhaust and struts | tube without a cap | close ends, dark mouth for exhausts |
| Gap behind the pilot, rotor visible | wall did not reach the roof | `holes.py` plus a picture looking back |
| Wipers, handrails, steps float | points set by eye | seat them on the surface function, check with `stick.py` |
| Gaps at windshield corners | patch did not share vertices with the body | stitch on the same vertices |
| Smooth triangle of another tone | different normals at a joint | set the neighbour's normal on the seam |
| Part of a wall invisible | reversed winding | back faces in `holes.py` must be 0 from seats |
| Double frame on a grille | detail in both mesh and paint | what is modelled is not painted again |
| Rotor arm detached from the hub | 2 cm gap, open ends | run parts into each other, close ends, `solid.py` close-ups |
| Portholes opaque | dark disc instead of glass | cut skin and cabin wall, add a reveal, `AlphaEnvMap` glass, separate inward glass for the cabin |
| Sky instead of roof through cockpit glass | outside model has no inner side | add roof lining to outside LOD0 and LOD1 |
| Pilot stick does not move | it was part of the body | own `geometryPart`, origin at the hinge |
| Gunner sees through the body although the seat has the right `cockpitLod` | while aiming, the view comes from the camera inside the weapon; `insrglmg_pkm_stationary` has `gpmg_camera_geom0_lod0` | take another stock weapon with `gpmg_camera_geom0_lod1`; do not reorder the vehicle's LODs for a weapon |
| On F (look up, down, aside) the cockpit vanishes and bits of the cabin show | the shared `pov_camera_*` show geom 0 lod 0, and the cabin was there | keep the pilots' cockpit in lod 0; `check.py` compares the `cockpitLod` of every camera |
| Step tubes run through the nose gear brace | the parts were built separately and never compared | `check.py` measures the distance from the step to the nose gear, under 5 cm is an error |
| A HUD of another colour or layout is needed | `weaponHud.guiIndex` picks the HUD, the menu files (`menu_server.zip`) draw it | take a free number, add your file in `hud/hudsetup/vehicles/air/` and one line each in `hudsetupvehicles.con`, `hudelementsammobackground.con`, `minimapguiindex.tweak` (`hud.py`). Mount the archive before `menu_server.zip`. Soviet colour `1 0 0 1`, western `0 1 0 1` |
| Black corner in a frame made of tube, faceted tubes | ends of the closed tube did not meet; hard shading on 5–8 sides | join it into a ring, smooth shading (`crease` 130) |
| Fan ring cut by a post and glass | placed by eye | measure the clearance of the whole swept circle to frames and glass; keep it out of the forward view and over 33 cm from the face |
| Handrails identical on both sides, one sits on a hatch and rivets | mirrored without looking | check photos of each side separately. Mi-4: three rails and a step on the left, where the crew climbs in, two rails over the portholes and no step on the right. Keep painted hatches and louvres clear of rails and seams |
| Bullets miss the reticle | camera placed by eye | find the centre of the reticle in the texture, convert it to a point on the sight glass, put the camera straight behind it; let a script measure the angle to the bore |
| Dark blotches on the hull | painted streaks, oil and soot | in game this reads as dirt: keep the hull paint clean |
| Struts and pipes in the wrong place | placed from memory or one drawing | enlarge the area on photos from two sides, write down the order front to back, compare your picture from the same angle |
| Rack tubes end on porthole rims | ends placed by eye, no photo of the rack | find photos of the armed version, see "Armed versions" |
| A box floats under the nose, gondola has windows on its sides | invented, no photo was looked at | one photo of the exact area before every new part; take the scale from a known distance on it (nose legs of the Mi-4: 1.53 m) |
| Gun sticks out of the glass | placed for a good view | on the Mi-4 the barrel lies at the sill, between the glass and the recess below. Its sight is only 6 cm above the barrel, so a lower gun lets the sill hide the target. Nothing may stand above the barrel, and the pivot sits close to the glass; measure the free view below the aiming point at every angle |
| Doorway with square corners and a rail that never existed | taken from the grid of the hull | round the corners with patches on both walls and a curved reveal (`doorcorners`); see how the real door is hung |
| Parts of the own machine vanish when the gun is turned to its limit | the gunner's eye sits behind the pivot and swings in an arc: down it goes through the belly, sideways through a wall, and the game does not draw back faces | limit the angles (`YAW`, `PITCH` in `conf.py`); `through` in `ubt_check.py` counts back faces on a wide screen with the near plane at 5 and 10 cm |
| Gun belt pokes through the glass when turned | checked only looking straight ahead | test all corners of the turn against the real sloping wall (`ubt_check.py`) |
| Bullets land under the reticle | the game starts the bullet at the zero point of the gun, not at the muzzle, and a sight above the barrel is not zeroed by itself; parallel bore and sight never meet | `ObjectTemplate.fire.projectileStartPosition x/y/z` = the muzzle in the axes of the gun; raise the gun in the mount with `setRotation 0/-angle/0`, angle = (sight height + bullet drop) / distance (`ZERO`, `drop`, `TILT` in `conf.py`, 200 m); keep the eye level with the reticle; `ubt_check.py` prints the miss at 10-300 m |
| Gap at the windshield frame seen from the pilots' seats | the skin stands above the frame and the step between them has only an outer side; the check took glass for a wall | give the step an inner side; `holes.py` looks through the glass from every head position |
| A pod holder hangs above the pod without touching | placed over the narrowing nose | measure the top of the pod along its length, put the hooks on the straight part, check both ends and not just any contact |
| A second paint lands in patches, bits of the flag all over | it was baked in a separate run and the UV layout came out different from the mesh | bake all paints in one run from one layout (`bake` in `bake.py`), then look at a render with the new paint |
| Racks differ between versions with different weapons | the frame was built for each weapon | one static rack: every holder is always there, only the load changes |
| Tube fitting on the hull looks like a cube | the tube ends in a straight box | a bolted plate that follows the hull and a hinge at the angle of the tube: two cheeks, pin, sleeve (`plate`, `joint` in `cas.py`) |
| See-through spot in a ball mount | lathe profile open at the back | end the profile at radius 0 |
| Distant LOD of a rack heavier than the hull's | small holders kept on every LOD | drop them on the last LOD |
| A check runs for many minutes | every point compared with every point | coarse cells first, exact distance only for the closest; run independent checks in parallel |
| The build runs for many minutes | big arrays copied in Python loops; a cache that never hits because charts were listed from a set, in a new order every run | profile first, move only the inner loops to `raster.c`, compare with the old result; sort everything that goes into a cache key |
| A teammate's fix vanished after a build | it was made in a generated `.con`/`.tweak` | port it to the generator, see below |
| Rim of a window in curved skin shows its back | long patch triangles cut deeper than the rim | split inner edges along the surface (`relax()`), leave the border |
| Long thin triangles fan out from one corner around a window or on a door | a hole was triangulated from its outline only | turn inner edges to the best smallest angle (`flip()`), it is free and leaves the outline alone; on a large panel add a ring of points around the hole and rows on the curve (`inset()`). Find such places with `slivers.py`, look at `wire.py` pictures, then compare all checks with the previous build |
| Gaps on LOD1 | two parts built from different section lists | take sections from the same list as that LOD's shell |
| Bench vanished, gap at the door sill | open strip, plate facing down | build thin parts as closed boxes, add them to `SPOTS` |
| The top of a cushion is a bright patch, bezels and knobs show facets | normals were made for every face on its own; the flat end and the rounding do not know each other | smooth along the chain (`corner()`), common normals by area for the end and the rounding (`pad()`) |
| A landing leg enters its fairing in a ragged line | a round dome on a sloping side | put the fairing on the axis of the leg, with a flat lower face below the line where the leg leaves the hull |
| A belt or the end of a pipe vanishes when seen from behind | a single sheet, an open end | a closed section (`band()`), `cap=True`; the look from the seats in `slits.py` |
| After a change of the roof pipes and straps end in mid-air | what hung from the ceiling stayed at the old height | go through everything fixed to the part that moved |
| One post in the middle of the face where the real machine has two; slivers and gaps at its foot | the glazing was made from memory and side photos, nobody counted the panes from the front | count them on a front photo, solve the corners with `camfit.py`; build a part on the axis in one piece |
| Screws on a narrow strap run together into stripes | one screw is as wide as the strap on the sheet | give a strap with screws twice the density (`dens=2` in `strap`) |
| One version has a black, striped or foreign-coloured part, another version is right | the sheet was laid out again after painting, because a LOD or a part was added | lay out once, then paint, then write the meshes; `uvmatch.py` |
| Sharp teeth, a wedge of light or a fold on a smooth part | a twisted quad: the ends of a strip are turned against each other, or columns of the grid cross | straighten the ends; `bent.py` |
| A black needle sticks out of the floor or a wall | a tube runs along a slanting wall, half sunk in it | keep it off by its radius or let it enter at a steep angle |
| A light strip or a dotted line runs along a post, a sill or the edge of a pane | the sheet beside it does not start on the same edge, or the two sheets of a wall were moved apart | the same points for neighbours, both sheets in one plane; `slits.py` |
| Paint tears into wedges around a window or a corner | a piece of the UV covers itself along a fold line | send each corner of a face to its own side of the fold; `uvself.py` |
| Faces of a small part lie across each other on the UV | the unwrapper flattened faces together that do not touch | build the part from flat faces (`solid()`); `flat()` flattens connected pieces only; `uvself.py` |
| A ball or a rounding looks cut like a gem | its profile is wider than a true ball, the bend passes the smoothing limit | radii of the profile from the sine |
| A coloured dot or strokes in the middle of a cap, a foreign tip on a narrow face | the tip of the piece holds no pixel of its own, or the piece beside it took its margin | `rims()` and `beside()` in `paint.py` |
| White stripes on the side of a console or a box | a pattern of two coordinates fell on a face where one of them is constant | paint it on the front face only (a condition on the normal) |
| Teeth, cut ends and half caps at a joint of pipes | several pipes end at one axis, each with its own cut | a knuckle or an eye thicker than the pipes, their ends inside it |
| A strip of the sill shows through a shut door | versions with an open and with a shut doorway share one hull | sill flush with the skin; the line `through the shut door` of `cas_check.py` |
| The wall of an inset window has another colour than the skin around it | a paint rule looks at the normal of the face | paint it like the skin beside it; `camo.py` |
| A pipe is flat at its bend | the ring is turned along the chord towards the longer neighbour | the ring lies in the plane that halves the angle and is stretched (`tube()`) |
| A white dotted line along a post of the glazing | the inner sheet of the frame is shifted as a whole and leaves a slit of less than a millimetre | shift only the rims of the windows (`panel()`) |
| Seams and rivets do not match across a joint | the fairing was a separate shell with its own seams | make it part of the skin on shared vertices; neighbouring parts share one list of joints (`zs`, `belt`, `rail`, `lids`), a seam ends only at another seam |
| A tube enters its bracket crookedly, its flat end shows | the axes of tube and socket were worked out separately | one axis for both, the end of the tube inside; a bracket with a foot and a neck instead of a box (`strutfoot`) |
| Steps or a slit where the boom meets the hull | two rings with a different number of corners | the first ring of the neighbour is the points of the hull itself (`boom` in `model.py`) |
| Bullets do not pass an open door | the collision was built from a closed side | bullet collision with a doorway, shut for soldiers, as in PR; compare with `colfit.py` |
| The rotor stands too high, the boom is too thin | sizes taken from a drawing by eye | outline of the model over a side photo, `photofit.py` |
| Key error in `unwrap.split` | the same point rounds differently in float32 and float64 | bring both sides to float32 |
| Half the wreck missing | an edit cut off a line | after a build compare triangle counts and length of every LOD |
| Wreck in the ground | height without landing gear not considered | match the wreck's bottom with the ground |

## The same vehicle for another faction
- Example in PR: `nva_the_mi17`. A folder with the faction prefix, its own template names and paint; the other textures stay in the archive of the original, which is therefore required.
- Generate it by script from the finished files (`mil_the_mi4/tools/nva.py`) and never edit it by hand: the build overwrites it. Check for leftover names and paint references.
- Take the paint from photos of that country's real machine, not from another PR model. Note whether it is a museum or a service machine.

## Working with others
- `git fetch` before copying a build into the repository, and read what changed in `objects/`. Never overwrite it blindly.
- `.con` and `.tweak` come from `conf.py`. Port a hand-made fix there, then compare the generated file with a three-way merge (`git merge-file`): they must be identical.
- A push to `master` that touches `objects/` publishes a release. Its archives contain all of `vehicles/air` and `menu/` (the HUD): do not reference files elsewhere in `objects/` until the workflow in `.github/workflows` packs them.

## Test in game
1. Get permission to write to `mods\pr`; confirm that the backup exists.
2. Make sure the game is closed.
3. Copy both archives into `content/`, append `fileManager.mountArchive content/<name>_server.zip Objects` to `serverarchives.con` and the `_client.zip` line to `clientarchives.con`. The last existing line may lack a line break: add one or the commands merge.
4. Map spawner: an `ObjectSpawner` template and an instance inside `if v_arg1 == host`, `setControlPointId` and layer like the neighbouring spawner.
5. Compare the copies byte by byte. For later fixes replace only the two archives and restart the game.
6. Tell the tester: map, mode, layer, where it stands, what to verify: loading, outside view, every seat, take-off, hover, landing, entry and exit, weapon, crate, wreck, distant view. Restore the original mod before playing on servers.

## Not covered
Proven on one helicopter. Ground vehicles, suspension, tracks, turrets and statics were not made with these tools: study the files of a similar PR vehicle first. Inclusion in PR itself needs the team's agreement and review.
