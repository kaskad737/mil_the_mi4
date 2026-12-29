# mil_the_mi4: militia and Vietnamese Mi-4 for Project Reality

Transport helicopter: 2 pilots, a gunner in the belly gondola with a 7.62 mm PKT machine gun, and 10 passengers. The door on the left is open and has no gun. It carries **only the light supply crate** (`helilight` group, like the UH-1). There is no large crate as on the Mi-8.

The crate comes from the shared PR device `supply_drop_helilight_gb`. A militia version, `supply_drop_helilight_mil`, is in `objects/weapons`, but the release archives pack only `vehicles/air`, so the helicopter does not use it yet.

## Table of contents

1. **Start here**
   - [Versions](#versions): all nine helicopters with pictures, current status
   - [Files in this repository](#files-in-this-repository): what is in each folder
   - [Install into a COPY of the game](#install-into-a-copy-of-the-game): step by step
2. **The model in numbers**
   - [Model summary](#model-summary): triangles per LOD, textures, sizes, seats
   - [Wireframes](#wireframes): 12 views, outside and in the cockpit
   - [Compared with PR helicopters](#compared-with-pr-helicopters): next to the H-34, Mi-8 and Chinook
   - [Physics](#physics): mass, handling, shock absorbers
3. **Testing and building**
   - [What to test in game](#what-to-test-in-game): checklist
   - [Rebuild](#rebuild): requirements, one command, automatic checks
4. **Parts in detail**
   - [Cockpit and UV](#cockpit-and-uv): cockpit model, UV layout, mesh clean-up
   - [Taken from PR](#taken-from-pr): sounds, animations and effects that are referenced
   - [Gondola gun](#gondola-gun): mount, sight, what the gunner sees
   - [HUD](#hud): menu files the pilot needs
   - [CAS versions (`mil_ahe_mi4`)](#cas-versions-mil_ahe_mi4): rockets, missiles, racks
   - [Vietnamese versions (`nva_the_mi4`, `nva_ahe_mi4`)](#vietnamese-versions-nva_the_mi4-nva_ahe_mi4): paint and how the files are made
5. **For Claude Code**
   - [Claude Code skills](#claude-code-skills): instructions for making vehicles and textures

## Versions
| | |
|---|---|
| ![Transport](preview/types/mil_the_mi4.jpg) | ![S-5](preview/types/mil_ahe_mi4_s5.jpg) |
| **`mil_the_mi4`**: transport, open door | **`mil_ahe_mi4_s5`**: 4 rocket pods |
| ![9M14](preview/types/mil_ahe_mi4_9m14.jpg) | ![Mixed](preview/types/mil_ahe_mi4_mixed.jpg) |
| **`mil_ahe_mi4_9m14`**: 4 Malyutka missiles | **`mil_ahe_mi4_mixed`**: 2 rocket pods and 2 Malyutkas |
| ![April Fools](preview/types/mil_ahe_mi4_aprilfools.jpg) | ![Gondola](preview/types/gondola.jpg) |
| **`mil_ahe_mi4_aprilfools`**: 40 rocket pods | Belly gondola with its machine gun, the same on all versions |

Side views: [transport](preview/types/mil_the_mi4_side.jpg), [S-5](preview/types/mil_ahe_mi4_s5_side.jpg), [9M14](preview/types/mil_ahe_mi4_9m14_side.jpg), [mixed](preview/types/mil_ahe_mi4_mixed_side.jpg). `tools/gallery.py` draws these pictures from the finished files. They are not game screenshots: lighting and shaders in PR look different.

**Vietnamese Mi-4** (`nva_` prefix), the same helicopters in the paint of the Vietnam People's Air Force:

| | |
|---|---|
| ![Transport](preview/nva/transport.jpg) | ![S-5](preview/nva/s5.jpg) |
| **`nva_the_mi4`**: transport | **`nva_ahe_mi4_s5`**: 4 rocket pods |
| ![9M14](preview/nva/9m14.jpg) | ![Mixed](preview/nva/mixed.jpg) |
| **`nva_ahe_mi4_9m14`**: 4 Malyutka missiles | **`nva_ahe_mi4_mixed`**: 2 rocket pods and 2 Malyutkas |

**Close-ups** (`tools/closeups.py`):

| | |
|---|---|
| ![Pilots' cockpit](preview/5_cockpit.png) Pilots' cockpit | ![Details](preview/6_details.png) Louvred lid and nose leg, step, wheel, leg bracket, shut CAS door, windshield |

**Status (29 December 2026):** the helicopters load in game on Test Airfield, and issues found on in-game screenshots have been fixed. The current build is verified by scripts but not yet seen in game. New in it: rotors stay on their shafts at every distance, LODs change in smaller steps, the stern of the gondola follows photos, no painted hatch is covered by another part, and the releases contain all versions and the HUD. Missile guidance, the April Fools version, landing on the new shock absorbers, cargo and wreck are not confirmed in game either.

[↑ Table of contents](#table-of-contents)

## Files in this repository
| Path | What |
|---|---|
| `objects/` | the game files: transport, CAS versions, gondola gun; `mil_` is the militia, `nva_` Vietnam |
| `menu/` | HUD files written by `tools/hud.py`: three new ones and four stock PR files with lines added |
| `.github/workflows/` | release workflow that packs `objects/` and `menu/` into archives |
| `preview/` | pictures drawn from the finished files, outside the game; wireframes in `preview/wireframe` |
| `tools/` | model source code, build and checks |
| `.claude/skills/` | `pr-models` and `pr-textures` skills for Claude Code, and four Blender skills by EL4CTEO |

[↑ Table of contents](#table-of-contents)

## Install into a COPY of the game
Leave your working game folder alone: changed mod files may keep you off regular servers.

1. Copy the game to a separate folder.
2. Download the `_server`, `_client` and `_menu_server` archives from [Releases](https://github.com/kaskad737/mil_the_mi4/releases) and rename them to `mil_the_mi4_server.zip`, `mil_the_mi4_client.zip` and `mil_the_mi4_menu_server.zip`. They hold all nine helicopters. Or pack them yourself from the repository root:
   ```
   (cd menu && zip -r ../mil_the_mi4_menu_server.zip hud)
   cd objects
   find . -type f \( -name '*.con' -o -name '*.tweak' -o -name '*.collisionmesh' \) | zip ../mil_the_mi4_server.zip -@
   find . -type f \( -name '*.bundledmesh' -o -name '*.dds' \) | zip ../mil_the_mi4_client.zip -@
   ```
   Put all three into `mods/pr/content/` of the copy.
3. In `mods/pr/serverarchives.con` add this line **before** the line with `menu_server.zip`, otherwise the pilots have no HUD:
   `fileManager.mountArchive content/mil_the_mi4_menu_server.zip Menu`

   and this one as a separate last line:
   `fileManager.mountArchive content/mil_the_mi4_server.zip Objects`
4. Add this as a separate last line of `mods/pr/clientarchives.con`:
   `fileManager.mountArchive content/mil_the_mi4_client.zip Objects`

   The existing last line may have no line break. Press Enter first, otherwise the two commands merge.
5. Use a template in a vehicle spawner on the map, for example `mil_the_mi4`. All names are under [Versions](#versions).

The local build makes separate archives for each folder instead: `mil_the_mi4`, `mil_ahe_mi4`, `nva_the_mi4` and `nva_ahe_mi4`, each `_server` and `_client`. Mount them in this order: the CAS archives need the transport, and **the Vietnamese archives need the militia ones**.

[↑ Table of contents](#table-of-contents)

## Model summary
Triangles, counted in the finished files.

**Whole aircraft**, with rotors, gondola gun, racks and weapons:

| Version | Armament | LOD0 | LOD1 |
|---|---|---|---|
| Transport `mil_the_mi4` | gondola gun | 19252 | 11686 |
| `mil_ahe_mi4_s5` | 4 pods, 128 rockets | 23506 | 13822 |
| `mil_ahe_mi4_9m14` | 4 missiles | 23234 | 13234 |
| `mil_ahe_mi4_mixed` | 2 pods, 64 rockets, 2 missiles | 23846 | 13554 |
| `mil_ahe_mi4_aprilfools` | 40 pods | 40178 | 24838 |

All five carry the gondola gun. The Vietnamese versions have the same counts.

**By part:**

| Part | LOD0 | LOD1 | LOD2 | LOD3 | LOD4 |
|---|---|---|---|---|---|
| Hull, outside | 15008 | 10347 | 4405 | 1920 | 1104 |
| Main rotor, standing | 2562 | 566 | 187 | 44 | |
| Tail rotor, standing | 272 | 160 | 24 | | |
| Gondola gun | 1410 | 613 | 355 | | |
| Wreck | 8035 | 3011 | 1326 | 656 | |
| Racks and shut door, S-5 | 2566 | 1032 | 306 | | |
| Racks and shut door, 9M14, with the sight | 3518 | 1084 | 306 | | |
| Racks and shut door, mixed, with the sight | 3518 | 1084 | 306 | | |
| Racks and shut door, April Fools | 4046 | 2112 | 378 | | |
| Pilots' cockpit | 13283 | | | | |
| Cabin | 3446 | | | | |

**Textures**, about 8.2 MB, 0.5 MB more for the CAS versions and 2.8 MB more for the Vietnamese paint:

| Texture | Size | Format |
|---|---|---|
| Hull, colour | 2048×2048 | DXT1 |
| Hull, normals | 1024×1024 | DXT5 |
| Pilots' cockpit | 2048×1024 | DXT5 |
| Cabin | 1024×1024 | DXT5 |
| Rotors | 512×256 | DXT5 |
| Glass | 128×128 | DXT5 |
| CAS racks, colour and normals | 512×512 each | DXT1, DXT5 |
| Vietnamese hull, colour | 2048×2048 | DXT1 |
| Vietnamese racks, colour | 512×512 | DXT1 |

- Small raised parts are baked, not modelled: the louvred side lid, grille ribs, window rubber, vent frame, bolt heads. They exist as a detailed mesh of about 6500 triangles (`Mesh.bake` in `tools/meshlib.py`); `tools/hipoly.py` casts 16 rays per texel at it and writes normals, colour and shade into the textures. Edges of machined parts are rounded the same way.
- The skin takes its normals from the formula of the hull, so light runs evenly past windows, lids and patches. `shade.py` checks this with a striped reflection. About 4800 rivets are painted, one every 45 mm.
- Triangles of small parts that lie inside other parts are removed after the unwrap.
- UV charts fill 72–82 % of the three main sheets and are at least 6 px apart.
- The hull is 17.0 m long, the main rotor 21.2 m across. The racks are 4.5 m wide, 23.7 m on the April Fools version.
- The hull uses 3 materials on LOD0 to LOD2, and 1 from LOD3 on.
- The hull changes LOD at 30, 60, 120 and 250 m. Each step keeps 42–62 % of the triangles (the median of 76 PR helicopters: 66, 53, 36 and 21 %), and the outline changes by 0.7–1.7 %. Rotors and the gun have distances of their own, so `stick.py` puts the machine together at every distance and checks that nothing floats.
- Seats: 13 on the transport (2 pilots, gunner, 10 passengers), 3 on the CAS versions.

[↑ Table of contents](#table-of-contents)

## Wireframes
Every triangle of the finished files, hidden lines removed. `python3 mil_the_mi4/tools/wire.py` draws them to `preview/wireframe`.

| | |
|---|---|
| ![General view](preview/wireframe/1_general.png) General view | ![Front](preview/wireframe/3_front.png) Front |
| ![Left](preview/wireframe/2_left.png) Left | ![Right](preview/wireframe/5_right.png) Right |
| ![Pilot's seat](preview/wireframe/6_cockpit_pilot.png) Cockpit from the pilot's seat | ![Co-pilot's seat](preview/wireframe/7_cockpit_copilot.png) Cockpit from the co-pilot's seat |
| ![Instrument panel](preview/wireframe/8_cockpit_panel.png) Instrument panel | ![Top](preview/wireframe/4_top.png) Top |
| ![Open door](preview/wireframe/10_door_open.png) Cabin door, open on the transport | ![Shut door](preview/wireframe/11_door_shut.png) Cabin door, shut on the CAS versions |
| ![Rear](preview/wireframe/12_rear.png) Rear, left side | ![CAS](preview/wireframe/9_cas_mixed.png) CAS version with rockets and missiles |

[↑ Table of contents](#table-of-contents)

## Compared with PR helicopters
| | Mi-4 | H-34 | Mi-8 |
|---|---|---|---|
| Outside, triangles per LOD | 15008 / 10347 / 4405 / 1920 / 1104 | 5603 / 3686 / 1783 / 603 / 88 | 6568 / 4143 / 1676 / 246 |
| Inside view | 13283 (pilots) + 3446 | 1919 + 1937 | 7369 |
| Main texture | 2048×2048 DXT1, normals 1024×1024 DXT5 | | 2048×1024 |

For reference, PR's Chinook has 11635 / 7629 / 4498 / 2166 / 467, so the Mi-4's first LOD is above it.

[↑ Table of contents](#table-of-contents)

## Physics
A blend of `ru_the_mi8` and `us_the_h-34`. Independent quantities are taken in the middle.

| | Mi-8 | H-34 | Mi-4 |
|---|---|---|---|
| Mass | 10000 | 11000 | 10500 |
| Pitch response | 2.51 | 1.88 | 2.21 |
| Roll response | 2.51 | 0.72 | 1.63 |
| Turn in hover | 4.04 | 0.82 | 2.46 |
| Thrust reserve | 0.36 | 0.30 | 0.33 |

Response and thrust reserve are calculated from the files and only make sense compared with each other. Lift of `ru_the_mi8` uses PR's old scheme without `gravityModifier` and cannot be blended with the H-34 directly. `ru_the_mi8amtsh` is used for it instead: the same Mi-8 in the new scheme.

Edit physics in `tools/physics.py`, seats and texts in `tools/conf.py`.

**Shock absorbers.** The wheels are `Spring` objects with the numbers of PR's Lynx AH9A: strength 40 and damping 4 on the main gear, 50 and 8 on the nose gear (`SPRING` in `tools/conf.py`). As on the Lynx, the legs move with them. The piston, fork and axle belong to the wheel part; the braces and the hose are skinned between the hull and the wheel, so they turn and stretch. Distant LODs (3 and further) are static.

**`mil_the_mi4.con` and the `.tweak` files are generated.** A fix made only in `objects/` is lost at the next build, so make it in `tools/conf.py` too. Wheel height in game is `WHEEL_DROP` there (a softer spring sags more, so change it together with `SPRING`), the supply device is `CRATE`.

[↑ Table of contents](#table-of-contents)

## What to test in game
1. The map loads without errors; the outside, cockpit and cabin views look right.
2. Take-off, hover, turn and landing: it does not tip over and the wheels do not sink.
3. Entry and exit on all 13 seats. The views on F show the cockpit. The gondola gun turns, fires where the ring sight points, and its gunner is not visible from outside.
4. Dropping the light crate on the left by the door, and resupplying it.
5. The wreck after an explosion.
6. The control stick moves with the mouse or joystick and the pilot's hands stay on the grip. The grip point follows the Merlin and is not verified in game: adjust `ik.position...` in `tools/conf.py`.

[↑ Table of contents](#table-of-contents)

## Rebuild
Requirements:
- Linux or WSL, Python 3.12, gcc, numpy and Pillow (in `.pydeps/`);
- [PR Portable Map Editor](https://github.com/izmash/pr_portable_map_editor) in `tools_ext/pr_portable_map_editor`;
- your own PR installation, and reference helicopters unpacked from it into `work/reference/heli`.

These folders sit next to `mil_the_mi4`, not inside it. The game path is set at the top of `build.py`, `check.py`, `preview.py` and `install_test.py`: replace it with yours.

From the folder that contains `mil_the_mi4` (about 3 minutes):
```
bash mil_the_mi4/tools/all.sh
```
This builds the archives and runs the checks: `check` (references, budgets, collision, cargo, painted hatches that another part covers), `holes` (gaps and back faces, also behind the pilots' glass from 74 head positions), `cas_check` and `ubt_check` (see below), `stick` (parts that poke through or float, the whole machine at every LOD distance), `solid` (close-ups looking for holes in parts), `shade` (breaks of light, facets, triangles nobody sees, jumps of texture sharpness), `overlap` (does a part sit on a lid, grille, hatch or window), `preview`, `gallery`, `wire`, `closeups` and `headview` (pictures).

`RESULT: clean` from `check` means that no problem was found. The only Russian text in the code is what is painted on the instruments in the cockpit (`pitpaint.py`).

[↑ Table of contents](#table-of-contents)

## Cockpit and UV
- The pilots' cockpit is `tools/pit.py` (shape) and `tools/pitpaint.py` (instruments, labels, paint), with its own texture `mil_the_mi4_pit_c.dds`, 2048×1024. From outside you see the simpler cockpit from `model.py`. Instrument labels are in Russian, as on the real aircraft.
- `tools/unwrap.py` cuts the hull like the Lynx: straight sides, belly and tops. Both round ends open like a flower: an uncut disc in the middle and 8 wide petals (`body@N` nose, `body@S` stern around the tail boom joint); the nose tip is a flat nonagon, not a point. The front ends of the sides, belly and bonnet, the tail boom tip and the domes of the air intakes open into petals. Wheels are discs plus a tread strip. Faces stretched more than 1.5 times: 2 % of the outside area (26 % before; PR's Lynx 5 %, Z-9 4 %). All LODs and the wreck share the same pieces, so every LOD must keep the cut lines: section angles -63, -46, 0, 27, 54, 90 and stations 3.69, 3.27, 2.85, 1.64, -2.66, -3.85.
- UV cuts must not show on the model: texels beside a cut repeat the nearest LOD 0 texel (`beside` in `tools/paint.py`), and rivets that a cut would split are left out.
- Skin around portholes, windows and vents is patched on the vertices already there (`earcut`, `relax` in `tools/prims.py`). `flip` then turns the inner edges to avoid long thin triangles; it adds no vertices and never moves the outline, so no cracks appear. The cabin door gets extra inner points (`inset`): a ring around its window and rows on the curve below. `tools/slivers.py` lists the uneven places that remain, mostly tubes and struts.
- `tools/cull.py` removes triangles that the pilots cannot see from their model, geom 0 LOD 0 (18355 -> 13283). Players can move the camera, so it checks 72 head positions around both seats: up to 30 cm sideways, forward and back, up to 20 cm up, full turn, at least 12 cm from the glass. The nose stays whole, so there is no ragged edge. `tools/headview.py` draws the camera points and the views from them to `preview/8_pilot_camera.png`.
- `Charts.pack` in `tools/meshlib.py` packs UV charts by their real outline. The layout is stored in `work/mi4uv` and recalculated when the shape changes. The slow loops (rasterising, pixel map, shading, noise, packing) are in `raster.c`, compiled by gcc on the first run. Charts are at least 6 px apart (`GAP`); the PR guide on [texture bleeding](https://realitymod.gitlab.io/public/RealityDocs/modding/texturing/bleeding.html) asks for 3 px or more, and `uvmap.py` prints the smallest gap found in the finished files. UV pictures: `python3 mil_the_mi4/tools/uvmap.py` writes to `preview/uv`.

- The co-pilot's fan spins while somebody is in the helicopter, set up as on `ru_the_mi8amtsh`. Its blades are part 7 (`fan` in `tools/pit.py`, `aRotationFan` in `tools/conf.py`).

[↑ Table of contents](#table-of-contents)

## Taken from PR
Piston engine sounds (A-1H, as on the H-34), boarding animations, effects and the H-34 interface icon, since PR has no Mi-4 icon. They are referenced, not included.

[↑ Table of contents](#table-of-contents)

## Gondola gun
![View through the sight](preview/7_gunner.png)

Every Mi-4 has it. It fires as the 7.62 mm PKT of the PR vehicles; the real Mi-4 had the 12.7 mm A-12.7 there. The textures and the model, apart from the place of its sight, are those of the stock Berezin UBT (`berezin_ubt`), which no PR vehicle used. `mil_the_mi4_ubt` sets it up: the round (`762_54_g3`, 855 m/s), recoil, spread, overheating, 900 rounds per minute, boxes of 250 rounds and sounds of the PKT on the T-72 and BTR. Every version has one box in the gun and five spare; the CAS versions use the same setup under their own name, `mil_ahe_mi4_ubt`. The bullet leaves the muzzle (`fire.projectileStartPosition`), 15 cm under the sight, and the gun is raised by 0.18° in the mount, so the sight is zeroed at 200 m (`ZERO` in `tools/conf.py`). Calculated: 12 cm low at 10 m, within 7 cm from 50 to 200 m, about 40 cm low at 300 m.
- It turns 30° to each side, 4° up and 50° down (the real mount: 30° and 55°). The gunner's eye swings around the pivot 40 cm behind it and must stay inside the gondola, because the game does not draw faces seen from behind. `tools/ubt_check.py` measures this, checks that the gun stays inside the walls and never hits the helicopter, and draws the gunner's view to `preview/ubt`.
- The gondola follows photos of the Mi-4A in the Vantaa museum and of the Mi-4AV: glass only in front (a wide flat pane and two narrow ones swept back) and solid riveted sides. Its lower edge is flat and the stern rounds up like a boat, ending near the second porthole. Under the glass there is an open gun port. Size is scaled from the distance between the nose legs on front photos.
- The gun stands on a small tripod, bolted to the ledge of the port. The tripod is a fixed part of the hull and the gun turns above it.
- The ring sight stands on top of the receiver, 15 cm above the barrel, so the gunner looks through the glass, over the rail. On the stock model it hangs on the left side and cannot be moved, so `tools/ubt.py` makes our own copy of the mesh without the stock sight and builds a new one on top: housing, lens, two holders and the glass. The stock glass was a lopsided polygon with splinters along its edge, and the gunner saw its rings as ovals because it leans 30°; ours has a smooth outline and is stretched so that the rings look round. Textures and sounds stay stock. The camera sits exactly behind the centre of the sight; `ubt_check.py` measures this and how far below the aiming point the gunner can see.
- On the real aircraft the flight technician fired it, kneeling behind the gun, with a K-10T collimator sight.
- The gunner is hidden, like a tank gunner: a soldier does not fit in the gondola. The stock camera `gpmg_camera_geom1_lod0` shows him the outside model.

[↑ Table of contents](#table-of-contents)

## HUD
The pilot has the small transport HUD (horizon, TRQ, SPD, ALT) in the colour of the Mi-8 and Mi-17 HUDs. Its number is **62604**, and stock PR does not have it: **without the menu files below the pilot sees no HUD at all.** `tools/hud.py` packs them into `mil_the_mi4_menu_server.zip`:
- our file `menu/hud/hudsetup/vehicles/air/hudelementssoviettrans.con`;
- our files for the CAS versions, `hudelementssovietcas.con` and `hudelementsmi4malyutka.con`;
- the stock `hudsetupvehicles.con`, `hudelementsammobackground.con`, `minimapguiindex.tweak` and `fullscreenhudguiindexesair.tweak` with lines added.

For a test, mount the archive in `serverarchives.con` **before** `menu_server.zip`: `fileManager.mountArchive content/mil_the_mi4_menu_server.zip Menu`. To include the helicopter in PR, add the files and the lines to the menu itself. The releases contain this archive as `_menu_server`. The four stock files are copies from the installed PR: after a PR update run `tools/hud.py` again.

[↑ Table of contents](#table-of-contents)

## CAS versions (`mil_ahe_mi4`)
Four armed versions share one folder, `objects/vehicles/air/mil_ahe_mi4`. `tools/cas.py` makes them from the finished transport, which it only reads: hull, collision, rotors, engine and wings are shared by name, as the Ka-29 CAS versions share `ka29t_*`. So **the CAS archives need the transport archives**.

| Template | Weapon | Who fires |
|---|---|---|
| `mil_ahe_mi4_s5` | 4 stock `ru_ub32_57mm` pods, 128 `rocket_s5`, 900 rounds per minute | pilot, main fire button |
| `mil_ahe_mi4_9m14` | 4 Malyutka missiles | co-pilot, weapon 2 |
| `mil_ahe_mi4_mixed` | 2 pods (64 `rocket_s5`) under the frame and 2 Malyutkas on top of it, the layout of the Mi-4AV | pilot fires rockets, co-pilot missiles |
| `mil_ahe_mi4_aprilfools` (own subfolder) | 40 pods, 20 a side in one row, 2 loads of 640 rockets, 1800 rounds per minute | pilot, main fire button |

- No passengers and no supply crate; the gondola gunner stays. **The cabin door is shut on all four**; only the transport flies with it open. The door is part of the `*_racks` mesh.
- **Missile:** launcher, projectile (`hot2_missile_tv`), speed and guidance are those of the MEC Gazelle (`mec_ahe_sa341h`). On the rails you see the stock Malyutka model `Gazelle_AT3_dummy`. The co-pilot looks out from behind the windshield, 60° to each side, 10° up and 20° down, and the visor stands on a bracket of his instrument panel. The real Mi-4AV carried the 9M17 Falanga, aimed by the navigator through a visor inside the cockpit; the Malyutka is our choice for the militia.
- The April Fools wing is 23 m across, wider than the rotor (21 m). The pods hang 1 m above the ground. Crew exits are moved forward, clear of the pods.
- **One rack for S-5, 9M14 and mixed.** Everything on it stays in place whatever hangs there: two missile rails a side on top of the frame, two pod holders a side under it. So a side carries 2 Malyutkas, 2 pods, or one of each. The frame follows photos of the Mi-4AV: two beams, and on each side two thick tubes in a V from one bracket between the portholes. No tube ends on a window.
- Bolted plates follow the curve of the hull, and the tubes meet them at an angle in hinge joints: two cheeks, a pin and a sleeve.
- Each pod hangs on two hooks under a carrier that joins both frame bars, and both hooks enter the straight part of the pod; side stops press on it (`hanger`). `cas_check.py` fails if a pod is not held at both ends.
- The April Fools version has its own long row with 20 pods a side and two more pairs of tubes from the same bracket.
- The co-pilot's missile sight (`visor` in `tools/cas.py`) has a body with a prism head, an eyepiece with a lens, a hood, aiming drums, a hinged post and a cable.
- Only the racks (`*_racks`, one 512 texture) with the door and the visor are new models.
- HUD numbers: 59710 rockets, 60502 missile sight. Both are in `mil_the_mi4_menu_server.zip`.
- 40 barrels on one weapon is more than anything in stock PR (32 at most), so test the April Fools version separately from the others. The magazine is 640 because the largest stock one is 1000.
- `tools/cas_check.py` measures clearances, checks that no rack touches a porthole, and draws `preview/cas`. `tools/cas_level.py` prepares test_airfield in `test_install/cas`.

[↑ Table of contents](#table-of-contents)

## Vietnamese versions (`nva_the_mi4`, `nva_ahe_mi4`)
Transport, S-5, 9M14 and mixed, in folders of their own beside the `mil_` ones. There is no Vietnamese April Fools version. They fly and shoot exactly like the militia ones; only the paint differs.

- The paint follows photos of No. 151D in the Vietnam People's Air Force museum ([museum walkaround](https://www.madaxeman.com/main/Vietnamese_Air_Force_Museum_2018_3.php), [helicopter photos](https://www.richard-seaman.com/Aircraft/Museums/VietnameseAirForce/Helicopters/index.html)). From it come the dark green of the top, the national flag and the number. The real machine also has light blue sides, a white line and a black nose; ours is dark green all over, with a white number.
- `tools/nva.py` makes the folders from the finished `mil_` files: it renames the templates and points the meshes to the new paint. All other textures (cockpit, cabin, rotors, glass, normals) stay in the `mil_` archives, the way `nva_the_mi17` is done in PR. **Do not edit the `nva_` files by hand: the next build overwrites them.**
- Both hull paints are baked in one run from one UV layout (`bake` in `tools/bake.py`). Baked apart, the layout may differ and the paint lands in the wrong places.

[↑ Table of contents](#table-of-contents)

## Claude Code skills
`.claude/skills/pr-models` covers making vehicles from scratch, `.claude/skills/pr-textures` covers texture formats, UV, paint and rivets. Claude Code picks them up when you open this repository.

The four `blender-*` skills (`blender-hardsurface-modeling`, `blender-retopology-uv`, `blender-texture-baking`, `blender-asset-qa`) come from [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills), copyright (c) 2026 EL4CTEO, MIT licence; the licence text is in each folder. Their text is unchanged apart from a note at the top. Their Blender scripts are not included. Many of the rules in `pr-models` and `pr-textures` on edges, UV, baking and checking are based on them.

[↑ Table of contents](#table-of-contents)
