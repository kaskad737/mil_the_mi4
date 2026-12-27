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
2. **Photos of the real machine** from several sides (Wikimedia Commons, scale-modeller walkarounds) and a three-view drawing. Write down dimensions and a list of visible details. Do not invent a detail that no photo shows. Study left and right sides separately and do not mix photos of different airframes.
3. **Shape**: smooth body sections, then openings, glass, landing gear, small parts, cabin, wreck.
4. **LODs, UV, textures, collision.**
5. **`.con` and `.tweak`** from the reference vehicle, physics.
6. **Build and check**: `bash mil_the_mi4/tools/all.sh` (1–2 minutes; checks run in parallel).
7. **Look at the pictures** next to the photos, from outside and from every seat, including backward and down. Automatic checks miss what is ugly or wrong.
8. **Test in game**, collect remarks, fix, back to step 6.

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
| UH-60 | 6056 | |
| H-34 | 5603 / 3686 / 1783 / 603 / 88 | 1919 + 1937 |
| **Mi-4 example** | 13978 / 4084 / 884 / 392 / 78 | 17746 (cockpit and cabin) + 3227 |

- A usual helicopter has 5.5–9 thousand, the top end is 11–12 thousand (MV-22 at 16959 is an exception). Our example is above that by its owner's choice. Spend polygons where the silhouette shows: body curves, glass, gear, rotor hub. Keep distant LODs cheap.
- The wreck has its own LODs; Chinook has 6910 in the first.
- Make a feature real geometry when it casts depth at close range (grilles, louvres, hatches with a lip). Rivets and panel lines stay in the texture.

## `.bundledmesh`
- geom 0 inside view (lod0 pilot, lod1 passengers), geom 1 outside, geom 2 wreck.
- 48-byte vertex: position, normal, u32 (low byte = part number, `0x10000` mirrored tangent), uv, tangent. Parts use their own coordinates. On distant LODs bake wheels into part 0.
- Winding: the cross product points outward. Normal-map green: plus goes down along v.
- A transparent material (alphamode 1) stores 8 sorted index copies, while `inum` holds the size of ONE.
- Materials: see `pr-textures`. LUT is `Common\Textures\SpecularLUT_pow36.dds`. Texture paths start with `objects/vehicles/...`.

## Collision
- Per part: sub 0 empty, 1 intact, 2 wreck; for rotors 0 is still, 1 spinning. Kinds: 0 projectiles, 1 vehicles, 2 soldiers.
- Winding goes INWARD, opposite to the mesh. A BSP tree is required (`meshlib.bsp`).
- Wheel: kind 0 plus one triangle of kind 1 at the lowest point.
- The collision mesh needs at least as many parts as the `geometryPart` numbers in the `.con`.

## `.con`, seats, cargo, physics
- Take the structure of a PR vehicle with the same role and replace names, points and cameras. Verify sound, effect and weapon references against the archives (`check.py`).
- Every seat has a position, pose, camera and exit. Verify the camera with a picture from it.
- Moving stick: `RotationalBundle` with its own `geometryPart` in `.con`; in `.tweak` `setMin/MaxRotation 0/±7/±7`, `setInputToPitch PIPitch`, `setInputToRoll PIRoll`, `setAutomaticReset 1`. Examples: `us_the_mh6`, `us_ahe_kiowa`. Hands use the `Ik` component, example `gb_the_merlin`. Each new part needs an empty entry in `.collisionmesh`.
- Cargo depends on the group: `helilight` gives the small crate, otherwise the large one. Small: own device based on `supply_drop_helilight_ru` with your faction's crate and `include ../../../weapons/common/ammousage.con "supply" "helilight"`.
- Blending physics of two vehicles: first convert to independent quantities (mass, response, turn rate, thrust reserve), average those, then compute coefficients back. Never average raw coefficients. Both must use the same scheme (both have `gravityModifier`), otherwise take a relative. Example `physics.py`.

## Tools in `mil_the_mi4/tools/`
| File | Does | For a new model |
|---|---|---|
| `meshlib.py`, `raster.c`, `prims.py` | mesh, UV, file writing, raster, tubes, boxes, lathes | as is |
| `bake.py`, `build.py` | baking and archives | change name and part list |
| `model.py` | Mi-4 shape | rewrite, use as a pattern book |
| `paint.py`, `rivets.py` | paint, seams, dirt, glass, rivets | see `pr-textures` |
| `pit.py`, `pitpaint.py` | detailed cockpit for the pilots only | reuse the helpers, place by photo |
| `conf.py`, `physics.py` | texts and physics | change references and points |
| `check.py` | references, budgets, collision, cargo | change the name |
| `holes.py` | see-through gaps and back faces from seats and outside | change eye points |
| `stick.py` | what pokes through the skin, what floats | change points |
| `solid.py` | holes in parts: close-ups from all sides | change `SPOTS` |
| `uvmap.py` | UV over textures and fill ratio | as is |
| `preview.py`, `show.py` | pictures from the FINISHED files | change views |
| `install_test.py` | files for a test on a map | change name and places |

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
| Gunner sees through the body | the game showed the pilots' geometry and ignored `cockpitLod` for that seat | `cockpitSubGeom 1` as on `mec_the_mi17`: gunner sees the outside model |
| Rim of a window in curved skin shows its back | long patch triangles cut deeper than the rim | split inner edges along the surface (`relax()`), leave the border |
| Gaps on LOD1 | two parts built from different section lists | take sections from the same list as that LOD's shell |
| Bench vanished, gap at the door sill | open strip, plate facing down | build thin parts as closed boxes, add them to `SPOTS` |
| Half the wreck missing | an edit cut off a line | after a build compare triangle counts and length of every LOD |
| Wreck in the ground | height without landing gear not considered | match the wreck's bottom with the ground |

## Test in game
1. Get permission to write to `mods\pr`; confirm that the backup exists.
2. Make sure the game is closed.
3. Copy both archives into `content/`, append `fileManager.mountArchive content/<name>_server.zip Objects` to `serverarchives.con` and the `_client.zip` line to `clientarchives.con`. The last existing line may lack a line break: add one or the commands merge.
4. Map spawner: an `ObjectSpawner` template and an instance inside `if v_arg1 == host`, `setControlPointId` and layer like the neighbouring spawner.
5. Compare the copies byte by byte. For later fixes replace only the two archives and restart the game.
6. Tell the tester: map, mode, layer, where it stands, what to verify: loading, outside view, every seat, take-off, hover, landing, entry and exit, weapon, crate, wreck, distant view. Restore the original mod before playing on servers.

## Not covered
Proven on one helicopter. Ground vehicles, suspension, tracks, turrets and statics were not made with these tools: study the files of a similar PR vehicle first. Inclusion in PR itself needs the team's agreement and review.
