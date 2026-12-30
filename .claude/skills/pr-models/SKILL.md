---
name: pr-models
description: New vehicles and objects for Project Reality (BF2) from scratch to PR standards - where to begin, order of work, shape, LODs, wreck, collision, files and formats, seats, cargo, physics, the same vehicle for another faction, test installation. Use to create or fix a vehicle or object, add polygons, fix glass, gaps, floating parts or flight physics, or put your model on a map for testing. Paint and UV are in pr-textures, weapons in pr-weapons, the final check in pr-model-review.
---

# New model for Project Reality

Working example: a militia Mi-4 helicopter, `mil_the_mi4/tools/`. No Blender: the shape is Python code, verified with its own renderer. The principles apply to a Blender or 3ds Max workflow too.

## Which text to read when
| What I am doing | Where it is written |
|---|---|
| finding out how a part looks and how large it is | `pr-refs` |
| shape, joints, glass, landing gear, distant LODs, collision | [`shape.md`](shape.md) |
| UV, paint, rivets, glass | `pr-textures` and its `lessons.md` |
| gun, missiles, racks, sight, HUD | `pr-weapons` |
| checking a finished model, looking for weak places, getting ready to show it | `pr-model-review` |
| something looks wrong on a picture | [`mistakes.md`](mistakes.md): find the row by what you see |

## Rules
- Only read the game folder. Install a test build only with the owner's permission and a backup of `mods\pr`. Never touch the backup.
- Do not pass off someone else's mesh or texture as yours. Sounds, effects, animations and weapons may be referenced from PR: list them in the model README.
- In reports separate: calculated from files, own render, tested in game.
- Write down every decision of the model's owner. The next session does not remember it and would put things back.

## Quick start
**A small object, a missile, a crate, a barrel.** One command makes a finished example that builds and passes its checks:
```
python3 mil_the_mi4/tools/starter.py mil_fuel_drum work/new/mil_fuel_drum      # name and folder
python3 work/new/mil_fuel_drum/mil_fuel_drum.py                                # mesh with LODs, UV, paint, relief, collision, .con, archives, picture
```
The build and its 19 checks take two seconds. Then change three functions, `shape()` (what it is), `collision()` (what stops bullets and soldiers) and `colour()` (how it is painted), one thing at a time, and run it after every step. The rest is already connected. A larger living example of the same path is `falanga.py`.

**A vehicle or helicopter.** Copy `mil_the_mi4/tools/` into the folder of the new model and go in this order, building and looking at every step:
1. `conf.py`: name, reference vehicles in PR, points of the seats and cameras. `check.py` tells whether the name is free.
2. `model.py`: first the functions of the surface (`hull_x`, `hull_y`), because everything else sits on them. Then the bare hull from its sections.
3. The outline over a photo (`photofit.py`) while the hull is still bare. Changing the lines later is expensive: every part moves with them.
4. Openings and glass, landing gear, large parts. Then LODs, wreck, collision: `solid.py`, `lods.py`, `colfit.py`.
5. UV and paint. First the checker and the density (`uvmap.py`), then camouflage, seams, rivets.
6. Small things: handles, clamps, cables, cockpit.
7. `.con` and `.tweak`, physics, seats. Armed versions after the hull is finished.
8. `pr-model-review`, showing it, test in game.

Throw out what belongs to the Mi-4 only: `cas*.py`, `ubt*.py`, `falanga.py`, `nva.py`, `hud.py`, unless the new machine has the same. Keep the checks in `all.sh` from the first day: mending one find at a time is easier than two hundred at the end.

## Order of work
1. **References in the mod.** Find 2–3 similar PR vehicles and one of the same faction. Read triangles per LOD, texture sizes, materials, object tree, seats, cargo and physics from the files, not from memory.
2. **Photos of the real machine** from several sides and a drawing: the whole procedure is in `pr-refs`. Do not invent a detail that no photo shows. Study left and right sides separately. **Count the face of the machine on a photo from the front**: panes, posts, wipers, doors and their rails. Solve the corners of the glazing and its windows from several photos at once with `camfit.py`.
3. **Shape** ([`shape.md`](shape.md)): smooth body sections, then openings, glass, landing gear, small parts, cabin, wreck.
4. **LODs, UV, textures, collision.**
5. **`.con` and `.tweak`** from the reference vehicle, physics.
6. **Build and check**: `bash mil_the_mi4/tools/all.sh` (about 4.5 minutes together with the checks, the pictures, the model sheet and the OBJ export). It ends with `ALL 17 CHECKS CLEAN` or with the list of those that are not.
7. **Look at the pictures** next to the photos, from outside and from every seat, including backward and down. Automatic checks miss what is ugly or wrong.
8. **Acceptance by `pr-model-review`** before anybody else sees the model: numbers next to PR, close views, every part on its own, the outline over a photo, the model sheet.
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
| **Mi-4 example** | 16229 / 10361 / 4475 / 1994 / 290 | 12939 (pilots) + 3451 |

| Small things | LOD0 / 1 / 2 / 3 |
|---|---|
| large supply crate of PR | 3347 / 2849 / 1190 / 212 / 12 |
| small supply crate of PR | 1451 / 621 / 204 / 12 |
| barrel of BF2 (`barrel_blue`) | 158, one level |
| missile 9M17M | 517 / 106 / 40 / 20 |
| drum of `starter.py` | 768 / 288 / 32 / 20 |

- Best references to compare with: Z-9 (`ch_the_z9b`, `ch_ahe_z9wa`) and Lynx (`gb_the_lynx`, `gb_the_lynx_ah9a`), for shape, UV and LODs.
- A usual helicopter has 5.5–9 thousand, the top end is 11–12 thousand (MV-22 at 16959 is an exception). Our example is above that by its owner's choice. Spend polygons where the silhouette shows: body curves, glass, gear, rotor hub. Keep distant LODs cheap.
- **LOD steps.** Each LOD keeps about half of the previous one: the medians of 76 PR helicopters are 66, 53, 36 and 21 %. Our Mi-4 kept 27 and 23 % and the switch was easy to notice; now it keeps 64, 43, 45 and 15 % and the outline changes by 0.8–1.6 %, 9 % at the last switch (Lynx: 12.5 %). No PR vehicle has more than five LODs. **The last LOD has less than 300 triangles and one material**: the [PR documentation](https://realitymod.gitlab.io/public/RealityDocs/modding/objects/optimization/cull-and-lod-distances.html) asks for it, `thin()` in `meshlib.py` does it. Make an in-between LOD from its neighbour: drop the small parts (`middle`), or take the coarse level with rounder sections (`FAR` in `model.py`).
- **Rotors and guns have LOD distances of their own**, so put the whole machine together at every distance. Checking parts one by one missed a tail rotor 11 cm off the fin from 40 m and a main rotor 68 cm above its shaft from 200 m.
- The pilots' model is the easiest place to save: drop every triangle that cannot be seen from either pilot seat. Players move the camera, so test many head positions (ours: 72, up to 30 cm sideways, forward and back, 20 cm up, full turn, at least 12 cm from the glass). Keep the nose whole, or a ragged edge shows when leaning. `cull.py`: 19621 -> 12924.
- The wreck has its own LODs; Chinook has 6910 in the first, our Mi-4 8312 / 3100 / 1370 / 298.
- Collision of the hull in PR (48 helicopters, medians): bullets 4143, vehicles 92, soldiers 180. On weapon racks the layers for vehicles and soldiers are plain boxes.
- Make a feature real geometry when it casts depth at close range (grilles, louvres, hatches with a lip). Rivets and panel lines stay in the texture.

## `.bundledmesh`
- geom 0 inside view, geom 1 outside, geom 2 wreck. Each camera picks the inside LOD with `cockpitSubGeom` and `cockpitLod`. Keep the PR order: lod0 pilots' cockpit, lod1 cabin. Do not swap them: the shared views on F (`pov_camera_*`) always show lod0.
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
- Suspension: the wheel is a `Spring` with its own `geometryPart` (`setStrength`, `setDamping`; Lynx AH9A has 40/4 on the main gear and 50/8 on the nose). A wheel that moves alone looks broken. Give the wheel part the piston, fork and axle too, and skin the braces: in one triangle some vertices belong to part 0 and the others to the wheel part, as on the Lynx. Sag goes as 1/strength, so change `WHEEL_DROP` together with the strength.
- Do not skin the hull to a gun that sits in a child seat unless it is proven in game. On the Mi-4 a canvas cover joined the hull to parts turned by the gunner's `RotationalBundle`s (`geometryPart` set in the `.tweak`), and in game the cloth stretched away to a far point, though our pictures looked right: they turn the parts themselves. The cause was not found. A fixed stand under the barrel needs no moving part at all. Wheels and struts skinned to `Spring` parts from the `.con` look right on in-game screenshots.
- Flight sticks and wheels work without `setNetworkableInfo`.
- Warning sounds should match the vehicle's origin for every seat: a block copied from an American helicopter gave the co-pilot the American `HUD_ALR67_RWR_Lock_Warning` instead of `HUD_SPO15_RWR_Lock_Warning`.
- Cargo depends on the group: `helilight` gives the small crate, otherwise the large one. Small: use the shared device `supply_drop_helilight_<faction>` instead of a private copy. If your faction has none, add one in `objects/weapons/armament/supply/helilight/` and make sure your archives contain it.
- Blending physics of two vehicles: first convert to independent quantities (mass, response, turn rate, thrust reserve), average those, then compute coefficients back. Never average raw coefficients. Both must use the same scheme (both have `gravityModifier`), otherwise take a relative. Example `physics.py`.

## The same vehicle for another faction
- Example in PR: `nva_the_mi17`. A folder with the faction prefix, its own template names and paint; the other textures stay in the archive of the original, which is therefore required.
- Generate it by script from the finished files (`mil_the_mi4/tools/nva.py`) and never edit it by hand: the build overwrites it. Check for leftover names and paint references.
- Take the paint from photos of that country's real machine, not from another PR model. Note whether it is a museum or a service machine.

## Tools in `mil_the_mi4/tools/`
| File | Does | For a new model |
|---|---|---|
| `starter.py` | begins a new model: a finished drum with LODs, UV, paint, collision, `.con` and checks of its own | run it with a name and a folder |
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
| `stick.py` | what pokes through the skin, what floats on every version at every LOD distance | change points and the list of versions |
| `hipoly.py`, `overlap.py` | baking relief from a detailed mesh; does a part sit on a grille, hatch or window | change `features` |
| `solid.py` | holes in parts: close-ups from all sides | change `SPOTS` |
| `uvmap.py` | UV over textures, fill ratio, smallest gap between charts | as is |
| `preview.py`, `show.py` | pictures from the FINISHED files | change views |
| `wire.py` | wireframes: outside from all sides, cockpit from both seats | change `J` |
| `shade.py` | breaks of light, facets on the outline, triangles nobody sees, jumps of sharpness, striped picture | as is |
| `slivers.py` | thin triangles and crowded vertices per part | as is |
| `nva.py` | the same vehicle for another faction, made from the finished files | change names and paint |
| `hud.py` | HUD files and the menu archive | change numbers and texts |
| `cas.py`, `cas_check.py`, `falanga.py`, `ubt.py`, `ubt_check.py` | weapons, see `pr-weapons` | take the methods, the places are your own |
| `gallery.py`, `closeups.py`, `wire.py` | pictures for the README; a picture without a script goes stale unnoticed | change the list |
| `readme.py` | writes the numbers of the last build into the README and stops when a line is not found | change the list of lines |
| `install_test.py`, `cas_level.py` | files for a test on a map | change name and places |
| `installed.py` | reads the game folder after the installation: is everything there that the map spawns and the files name | map and part of the name as arguments |
| `audit.py` | every number of the model next to seven PR helicopters; empty and double triangles in every mesh | change names |
| `tour.py`, `look.py` | 30 close views with textures; a magnifier: `--back` paints back faces red, `--split` takes the paint apart into layers, `--who` names the part under a pixel | change `VIEWS` |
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

## Test in game
1. Get permission to write to `mods\pr`; confirm that the backup exists.
2. Make sure the game is closed.
3. Copy both archives into `content/`, append `fileManager.mountArchive content/<name>_server.zip Objects` to `serverarchives.con` and the `_client.zip` line to `clientarchives.con`. The last existing line may lack a line break: add one or the commands merge.
4. Map spawner: an `ObjectSpawner` template and an instance inside `if v_arg1 == host`, `setControlPointId` and layer like the neighbouring spawner.
5. Compare the copies byte by byte, then run `python3 mil_the_mi4/tools/installed.py <map> <part of the name>`: it reads the game folder and tells whether the archives hold everything that the map spawns and the files name. **A renamed template needs a new `server.zip` of the map**, otherwise the vehicle is simply not there, without a message. For later fixes replace only the two archives and restart the game.
6. Tell the tester: map, mode, layer, where it stands, what to verify: loading, outside view, every seat, take-off, hover, landing, entry and exit, weapon, crate, wreck, distant view. Restore the original mod before playing on servers.

## Working with others
- `git fetch` before copying a build into the repository, and read what changed in `objects/`. Never overwrite it blindly.
- `.con` and `.tweak` come from `conf.py`. Port a hand-made fix there, then compare the generated file with a three-way merge (`git merge-file`): they must be identical.
- A push to `master` that touches `objects/` publishes a release. Its archives contain all of `vehicles/air` and `menu/` (the HUD): do not reference files elsewhere in `objects/` until the workflow in `.github/workflows` packs them.

## Not covered
Proven on one helicopter. Ground vehicles, suspension, tracks, turrets and statics were not made with these tools: study the files of a similar PR vehicle first. Inclusion in PR itself needs the team's agreement and review. Small objects made with `starter.py` were checked by their files only, none has been in the game yet.
