# mil_the_mi4: militia and Vietnamese Mi-4 for Project Reality

Transport helicopter: 2 pilots, a gunner in the belly gondola with a machine gun, and 10 passengers. The door on the left is open and has no gun. It carries **only the light supply crate** (`helilight` group, like the UH-1). There is no large crate as on the Mi-8.

The crate comes from the shared PR device `supply_drop_helilight_gb`. A militia version, `supply_drop_helilight_mil`, is in `objects/weapons`, but the release archives pack only `vehicles/air`, so the helicopter does not use it yet.

## Table of contents

1. **Start here**
   - [Versions](#versions): all nine helicopters with pictures, current status
   - [Files in this repository](#files-in-this-repository): what is in each folder
   - [Install into a COPY of the game](#install-into-a-copy-of-the-game): step by step
2. **The model in numbers**
   - [Model sheet](MODEL_SHEET.md), a page of its own: everything a reviewer asks for. Triangles, polygons, textures, UV, collision, wireframes
   - [Model summary](#model-summary): triangles per LOD, textures, sizes, seats
   - [Wireframes](#wireframes): 12 views, outside and in the cockpit
   - [Compared with PR helicopters](#compared-with-pr-helicopters): next to the H-34, Mi-8 and Chinook
   - [Physics](#physics): mass, handling, shock absorbers
3. **Testing and building**
   - [What to test in game](#what-to-test-in-game): checklist
   - [Rebuild](#rebuild): requirements, one command, automatic checks
4. **Parts in detail**
   - [Shape](#shape): what was measured on photos
   - [Cockpit and UV](#cockpit-and-uv): cockpit model, UV layout, mesh clean-up
   - [Taken from PR](#taken-from-pr): sounds, animations and effects that are referenced
   - [Gondola gun](#gondola-gun): mount, sight, what the gunner sees
   - [HUD](#hud): menu files the pilot needs
   - [CAS versions (`mil_ahe_mi4`)](#cas-versions-mil_ahe_mi4): rockets, missiles, racks
   - [Vietnamese versions (`nva_the_mi4`, `nva_ahe_mi4`)](#vietnamese-versions-nva_the_mi4-nva_ahe_mi4): paint and how the files are made
5. **For Claude Code**
   - [Claude Code skills](#claude-code-skills): instructions for making models, and a script that begins a new one

## Versions
| | |
|---|---|
| [![Transport](preview/types/mil_the_mi4.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_the_mi4.jpg?v=ea8af79d) | [![S-5](preview/types/mil_ahe_mi4_s5.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_ahe_mi4_s5.jpg?v=22788648) |
| **`mil_the_mi4`**: transport, open door | **`mil_ahe_mi4_s5`**: 4 rocket pods |
| [![9M17](preview/types/mil_ahe_mi4_9m17.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_ahe_mi4_9m17.jpg?v=e25bbfc1) | [![Mixed](preview/types/mil_ahe_mi4_mixed.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_ahe_mi4_mixed.jpg?v=266fca28) |
| **`mil_ahe_mi4_9m17`**: 4 Falanga missiles | **`mil_ahe_mi4_mixed`**: 2 rocket pods and 2 Falangas |
| [![April Fools](preview/types/mil_ahe_mi4_aprilfools.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_ahe_mi4_aprilfools.jpg?v=1a48b53d) | [![Gondola](preview/types/gondola.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/gondola.jpg?v=f9306f34) |
| **`mil_ahe_mi4_aprilfools`**: 40 rocket pods | Belly gondola with its machine gun, the same on all versions |

Side views: [transport](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_the_mi4_side.jpg?v=5152096b), [S-5](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_ahe_mi4_s5_side.jpg?v=fb1b335d), [9M17](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_ahe_mi4_9m17_side.jpg?v=8bf70f66), [mixed](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/types/mil_ahe_mi4_mixed_side.jpg?v=40344222). `tools/gallery.py` draws these pictures from the finished files. They are not game screenshots: lighting and shaders in PR look different.

**Vietnamese Mi-4** (`nva_` prefix), the same helicopters in the paint of the Vietnam People's Air Force:

| | |
|---|---|
| [![Transport](preview/nva/transport.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/nva/transport.jpg?v=9bd576e3) | [![S-5](preview/nva/s5.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/nva/s5.jpg?v=7699d547) |
| **`nva_the_mi4`**: transport | **`nva_ahe_mi4_s5`**: 4 rocket pods |
| [![9M17](preview/nva/9m17.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/nva/9m17.jpg?v=5f81f84f) | [![Mixed](preview/nva/mixed.jpg)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/nva/mixed.jpg?v=612b27a5) |
| **`nva_ahe_mi4_9m17`**: 4 Falanga missiles | **`nva_ahe_mi4_mixed`**: 2 rocket pods and 2 Falangas |

**Close-ups** (`tools/closeups.py`):

| | |
|---|---|
| [![Pilots' cockpit](preview/5_cockpit.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/5_cockpit.png?v=7651aa08) Pilots' cockpit | [![Details](preview/6_details.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/6_details.png?v=e439adf6) Louvred lid and nose leg, step, wheel, leg bracket, shut CAS door, windshield |

**Status (30 December 2026, version 32):** the helicopters load in game on Test Airfield, and issues found on in-game screenshots have been fixed. Versions 30 to 32 are checked by scripts and on pictures of the finished files, but **not yet seen in game**.

New in version 32:
- the missile is the 9M17M Falanga (AT-2 Swatter), which the real Mi-4AV carried, instead of the Malyutka. PR has no Falanga, so its mesh, textures and templates are our own;
- its launch rails are rebuilt from photos: a deep sheet metal beam with a thin nose, the plug behind the missile, hoses and a junction box;
- the templates `*_9m14` are now called `*_9m17`. **A map that spawns the old names must be changed.**
- `tools/starter.py` begins a new model, and the [skills](#claude-code-skills) are sorted by task.

New in version 31:
- the belly gondola is rebuilt from photos of five combat machines: it hangs 41 cm under the belly instead of 72, and the ground clearance is 62 cm instead of 31;
- the underside of the nose is flat, as on the real helicopter, and the glass of the gondola stands in the step behind it;
- the gun is our own model of the A-12.7 and goes through a notch in a riveted plate; it turns 55° down, as the real mount does;
- the second landing light sits in a smooth fairing in the right cheek.

Version 30 brought the cockpit glazing, the outline and the main legs in line with photos, closed some twenty gaps of a few millimetres, gave every model a last LOD of less than 300 triangles, and added a [model sheet](MODEL_SHEET.md) and an [OBJ archive](source) for reviewers.

Missile guidance, the April Fools version, landing on the new shock absorbers, cargo and the wreck are not confirmed in game either.

[↑ Table of contents](#table-of-contents)

## Files in this repository
| Path | What |
|---|---|
| `objects/` | the game files: transport, CAS versions, gondola gun; `mil_` is the militia, `nva_` Vietnam |
| `menu/` | HUD files written by `tools/hud.py`: three new ones and four stock PR files with lines added |
| `.github/workflows/` | release workflow that packs `objects/` and `menu/` into archives |
| [`MODEL_SHEET.md`](MODEL_SHEET.md) | the model in numbers and pictures, for whoever reviews it |
| `preview/` | pictures drawn from the finished files, outside the game: `wireframe`, `uv` (layouts), `sheet` (for the model sheet), `types`, `cas`, `nva` |
| `source/` | the model as OBJ and the textures as PNG, for 3ds Max or Blender; the hull paint in layers |
| `tools/` | model source code, build and checks |
| `.claude/skills/` | five skills for Claude Code on making and checking PR models, and four Blender skills by EL4CTEO |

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
| Transport `mil_the_mi4` | gondola gun | 21399 | 11784 |
| `mil_ahe_mi4_s5` | 4 pods, 128 rockets | 26751 | 14108 |
| `mil_ahe_mi4_9m17` | 4 missiles | 28087 | 13480 |
| `mil_ahe_mi4_mixed` | 2 pods, 64 rockets, 2 missiles | 27897 | 13820 |
| `mil_ahe_mi4_aprilfools` | 40 pods | 42663 | 24936 |

All five carry the gondola gun. The Vietnamese versions have the same counts.

**By part:**

| Part | LOD0 | LOD1 | LOD2 | LOD3 | LOD4 |
|---|---|---|---|---|---|
| Hull, outside | 16229 | 10361 | 4475 | 1994 | 290 |
| Main rotor, standing | 3052 | 696 | 217 | 42 |  |
| Tail rotor, standing | 570 | 152 | 44 |  |  |
| Gondola gun | 1548 | 575 | 222 |  |  |
| Wreck | 8312 | 3100 | 1370 | 298 |  |
| Racks and shut door, S-5 | 3664 | 1220 | 338 | 90 |  |
| Racks and shut door, 9M17 and mixed, with the sight | 4620 | 1272 | 338 | 90 |  |
| Racks and shut door, April Fools | 4384 | 2112 | 378 | 140 |  |
| Missile 9M17M | 517 | 106 | 40 | 20 |  |
| Pilots' cockpit | 12939 |  |  |  |  |
| Cabin | 3451 |  |  |  |  |

**Textures**, 8.2 MB for the transport, 0.8 MB more for the CAS versions and 2.8 MB more for the Vietnamese paint:

| Texture | Size | Format |
|---|---|---|
| Hull, colour | 2048×2048 | DXT1 |
| Hull, normals | 1024×1024 | DXT5 |
| Pilots' cockpit | 2048×1024 | DXT5 |
| Cabin | 1024×1024 | DXT5 |
| Rotors | 512×256 | DXT5 |
| Glass | 128×128 | DXT5 |
| CAS racks, colour and normals | 512×512 each | DXT1, DXT5 |
| Missile 9M17M, colour and normals | 512×256 each | DXT1, DXT5 |
| Vietnamese hull, colour | 2048×2048 | DXT1 |
| Vietnamese racks, colour | 512×512 | DXT1 |

- Small raised parts are baked, not modelled: the louvred side lid, grille ribs, window rubber, vent frame, bolt heads. They exist as a detailed mesh of 7320 triangles (`Mesh.bake` in `tools/meshlib.py`); `tools/hipoly.py` casts 16 rays per texel at it and writes normals, colour and shade into the textures. Edges of machined parts are rounded the same way.
- The skin takes its normals from the formula of the hull, so light runs evenly past windows, lids and patches. `shade.py` checks this with a striped reflection. 5409 rivets and screws are painted, a rivet every 45 mm.
- Triangles of small parts that lie inside other parts are removed after the unwrap.
- UV charts fill 73–83 % of the three main sheets. Charts of different parts are at least 4 px apart, faces inside one part at least 3 px (PR asks for 3). Closer are only strips of one unrolled pipe, where an unseen strip was cut out between them and the paint runs on. Stretch, density and reuse of every sheet are in the [model sheet](MODEL_SHEET.md#uv).
- The hull is 16.75 m long ([the real one](https://airforcemuseum.fi/museum%20objects/mil-mi-4-hr-1/) 16.79 m), the main rotor 21.0 m across, as on the real machine. The racks are 4.5 m wide, 23.7 m on the April Fools version.
- The hull uses 3 materials on LOD0 to LOD2, and 1 from LOD3 on.
- The hull changes LOD at 30, 60, 120 and 250 m. The steps keep 64, 43, 45 and 15 % of the triangles (the median of 76 PR helicopters: 66, 53, 36 and 21 %). The outline changes by 0.8–1.6 %, at the last step by 9 % (PR's Lynx: 12.5 %).
- The last LOD has less than 300 triangles and one material, as the [PR documentation](https://realitymod.gitlab.io/public/RealityDocs/modding/objects/optimization/cull-and-lod-distances.html) asks. The median of 79 PR vehicles is 467.
- Rotors and the gun have distances of their own, so `stick.py` puts the machine together at every distance and checks that nothing floats.
- Seats: 13 on the transport (2 pilots, gunner, 10 passengers), 3 on the CAS versions.

[↑ Table of contents](#table-of-contents)

## Wireframes
Every triangle of the finished files, hidden lines removed. `python3 mil_the_mi4/tools/wire.py` draws them to `preview/wireframe`.

| | |
|---|---|
| [![General view](preview/wireframe/1_general.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/1_general.png?v=9f54fb50) General view | [![Front](preview/wireframe/3_front.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/3_front.png?v=5f6b9e6f) Front |
| [![Left](preview/wireframe/2_left.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/2_left.png?v=d3918aab) Left | [![Right](preview/wireframe/5_right.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/5_right.png?v=b5ef97c3) Right |
| [![Pilot's seat](preview/wireframe/6_cockpit_pilot.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/6_cockpit_pilot.png?v=9710d312) Cockpit from the pilot's seat | [![Co-pilot's seat](preview/wireframe/7_cockpit_copilot.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/7_cockpit_copilot.png?v=124624a3) Cockpit from the co-pilot's seat |
| [![Instrument panel](preview/wireframe/8_cockpit_panel.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/8_cockpit_panel.png?v=42efe9cd) Instrument panel | [![Top](preview/wireframe/4_top.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/4_top.png?v=6086359c) Top |
| [![Open door](preview/wireframe/10_door_open.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/10_door_open.png?v=6caba7f0) Cabin door, open on the transport | [![Shut door](preview/wireframe/11_door_shut.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/11_door_shut.png?v=514b84e8) Cabin door, shut on the CAS versions |
| [![Rear](preview/wireframe/12_rear.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/12_rear.png?v=18a458b1) Rear, left side | [![CAS](preview/wireframe/9_cas_mixed.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/wireframe/9_cas_mixed.png?v=eaa4b10d) CAS version with rockets and missiles |

[↑ Table of contents](#table-of-contents)

## Compared with PR helicopters
| | Mi-4 | H-34 | Mi-8 |
|---|---|---|---|
| Outside, triangles per LOD | 16229 / 10361 / 4475 / 1994 / 290 | 5603 / 3686 / 1783 / 603 / 88 | 6568 / 4143 / 1676 / 246 |
| Inside view | 12939 (pilots) + 3451 | 1919 + 1937 | 7369 |
| Main texture | 2048×2048 DXT1, normals 1024×1024 DXT5 | | 2048×1024 |

For reference, PR's Chinook has 11635 / 7629 / 4498 / 2166 / 467 and the MV-22 has 16959 in the first LOD, so the Mi-4 is at the upper end. `tools/audit.py` puts every number of the mesh, UV and textures next to seven PR helicopters.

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
6. The missile: the co-pilot fires it, guides it with the sight, the smoke stands behind its tail, the empty rail stays without a missile after the shot, and the missile on the rail changes its LOD without a jump.
7. The control stick moves with the mouse or joystick and the pilot's hands stay on the grip. The grip point follows the Merlin and is not verified in game: adjust `ik.position...` in `tools/conf.py`.

[↑ Table of contents](#table-of-contents)

## Rebuild
Requirements:
- Linux or WSL, Python 3.12, gcc, numpy and Pillow (in `.pydeps/`);
- [PR Portable Map Editor](https://github.com/izmash/pr_portable_map_editor) in `tools_ext/pr_portable_map_editor`;
- your own PR installation, and reference helicopters unpacked from it into `work/reference/heli`.

These folders sit next to `mil_the_mi4`, not inside it. The game path is set at the top of `check.py`, `preview.py`, `hud.py`, `audit.py`, `cas_level.py`, `install_test.py` and `installed.py`: replace it with yours.

From the folder that contains `mil_the_mi4` (about 5 minutes with all checks and pictures):
```
bash mil_the_mi4/tools/all.sh
```
This builds the archives, runs seventeen checks, draws every picture and writes the numbers of the documents. The last line says `ALL 17 CHECKS CLEAN` or names the checks that are not.

| Check | What it looks for |
|---|---|
| `check` | references, budgets, collision, cargo, painted hatches that another part covers |
| `holes`, `solid` | gaps and back faces from all around; sky that shines past the glass of the cockpit, from 74 head positions |
| `slits` | the same from close by, part after part, and from the seats inside: gaps of a few millimetres and open ends |
| `overlap` | a part sitting on a lid, grille, hatch or window |
| `touch` | a fitting that runs into another assembly, such as the foot of a handrail in a fairing |
| `stick` | parts that poke through or float; the transport and every armed version, put together at each distance where some part changes its LOD |
| `shade` | breaks of light, facets, triangles nobody sees, jumps of texture sharpness |
| `cas_check`, `ubt_check` | racks, pods and missiles: gaps, clearances, windows, the view through the sight; the gondola gun (see below) |
| `uvmatch`, `uvself` | does every triangle read the pixels that were painted for it; does a piece of the layout cover itself |
| `camo` | do small parts have the colour of the skin beside them |
| `audit` | mesh, UV and textures next to seven PR helicopters |
| `bent` | twisted quads, on which the light breaks in teeth |
| `lods`, `flicker` | change of the outline at every LOD switch; surfaces so close that they flicker from afar |
| `colfit` | how far the bullet collision is from the visible surface, and the doorway |

Pictures and documents: `preview`, `gallery`, `wire`, `closeups`, `headview`, `uvmap`, `tour` (30 close views), `sheet` (the model sheet), `export` (OBJ and PNG archive in `source/`), `readme` (the numbers in this file). By hand: `everypart.py` (every part on a picture of its own, the cockpit from the heads of the pilots), `look.py` (any place from any side), `photofit.py` and `camfit.py` (see [Shape](#shape)), `starter.py` (a script for a new model, see [Claude Code skills](#claude-code-skills)), `installed.py` (after an installation: does the game folder hold everything that the test map spawns).

`RESULT: clean` from `check` means that no problem was found. The only Russian text in the code is what is painted on the model: the labels in the cockpit (`pitpaint.py`) and the stencils on the missile (`falanga.py`).

[↑ Table of contents](#table-of-contents)

## Shape
Measured on photos, not drawn by eye.
- `tools/photofit.py` finds the camera of a side photo from six or more points and draws the outline of the model over it. This showed that the tail boom was 25–40 % too thin and the rotor stood 22 cm too high; both are corrected.
- `tools/camfit.py` solves several photos at once: the camera of each one and every point marked on at least two (`tools/canopy.json`). The corners of the cockpit glazing come from four photos and agree within 3 cm. The windows of the sliding door were then carried from two photos onto the finished door.
- The glazing: a narrow flat pane in the middle, a front pane and a corner pane on each side, a door that slides back on two rails, and a fixed window behind it. Each pane is flat to 1.4 mm. The posts are flat straps with a row of screws.
- Hull, roof and doors take their panel joints from the same lists (`zs`, `belt`, `rail` in `tools/model.py`), so a joint goes on from one sheet to the next.
- Known differences from the real machine: the grille windows on the bonnet are symmetric on purpose, the track of the main wheels is 3.76 m instead of 3.82 m, and the side under the cockpit doors is a little fuller.

[↑ Table of contents](#table-of-contents)

## Cockpit and UV
- The pilots' cockpit is `tools/pit.py` (shape) and `tools/pitpaint.py` (instruments, labels, paint), with its own texture `mil_the_mi4_pit_c.dds`, 2048×1024. From outside you see the simpler cockpit from `model.py`. Instrument labels are in Russian, as on the real aircraft.
- `tools/unwrap.py` cuts the hull like the Lynx: straight sides, belly and tops. Both round ends open like a flower: an uncut disc in the middle and 8 wide petals (`body@N` nose, `body@S` stern around the tail boom joint); the nose tip is a flat nonagon, not a point. The front ends of the sides, belly and bonnet, the tail boom tip and the domes of the air intakes open into petals. Wheels are discs plus a tread strip. Faces stretched more than 1.5 times: 2 % of the outside area (26 % before; PR's Lynx 5 %, Z-9 4 %). All LODs and the wreck share the same pieces, so every LOD must keep the cut lines: section angles -72, -63, -46, 0, 27, 54, 90 and stations 3.69, 3.27, 2.85, 2.40, 2.30, 1.64, -2.66, -3.85. The flat underside of the nose is a piece of its own (`body@C`).
- UV cuts must not show on the model: texels beside a cut repeat the nearest LOD 0 texel (`beside` in `tools/paint.py`), and rivets that a cut would split are left out.
- Skin around portholes, windows and vents is patched on the vertices already there (`earcut`, `relax` in `tools/prims.py`). `flip` then turns the inner edges to avoid long thin triangles; it adds no vertices and never moves the outline, so no cracks appear. The cabin door gets extra inner points (`inset`): a ring around its window and rows on the curve below. `tools/slivers.py` lists the uneven places that remain, mostly tubes and struts.
- `tools/cull.py` removes triangles that the pilots cannot see from their model, geom 0 LOD 0 (19621 -> 12924). Players can move the camera, so it checks 72 head positions around both seats: up to 30 cm sideways, forward and back, up to 20 cm up, full turn, at least 12 cm from the glass. The nose stays whole, so there is no ragged edge. `tools/headview.py` draws the camera points and the views from them to `preview/8_pilot_camera.png`.
- `Charts.pack` in `tools/meshlib.py` packs UV charts by their real outline. The layout is stored in `work/mi4uv` and recalculated when the shape changes. The slow loops (rasterising, pixel map, shading, noise, packing) are in `raster.c`, compiled by gcc on the first run. The packer asks for 6 px between charts (`GAP`); after rounding, the smallest gap in the finished files is 6 px outside and 4 px in the cabin (`uvmap.py` prints it). The PR guide on [texture bleeding](https://realitymod.gitlab.io/public/RealityDocs/modding/texturing/bleeding.html) asks for 3 px or more. UV pictures: `python3 mil_the_mi4/tools/uvmap.py` writes to `preview/uv`.

- The co-pilot's fan spins while somebody is in the helicopter, set up as on `ru_the_mi8amtsh`. Its blades are part 7 (`fan` in `tools/pit.py`, `aRotationFan` in `tools/conf.py`).

[↑ Table of contents](#table-of-contents)

## Taken from PR
Rocket pods and rockets, guidance, damage and sounds of the missile (`hot2_missile_tv` of the MEC Gazelle), piston engine sounds (A-1H, as on the H-34), boarding animations, effects and the H-34 interface icon, since PR has no Mi-4 icon. They are referenced, not included.

[↑ Table of contents](#table-of-contents)

## Gondola gun
[![View through the sight](preview/7_gunner.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/7_gunner.png?v=f6828dfa)

Every Mi-4 has it. It looks like the 12.7 mm Afanasev A-12.7 of the real machine and fires as the 7.62 mm PKT of the PR vehicles. The mesh is ours (`tools/ubt.py`), made after a side photo of the gun; the texture and the sounds are stock. `mil_the_mi4_ubt` starts from the settings of the stock Berezin UBT and takes from the PKT on the T-72 and BTR the round (`762_54_g3`, 855 m/s), recoil, spread, overheating, 900 rounds per minute, boxes of 250 rounds and the sounds. Every version has one box in the gun and five spare; the CAS versions use the same setup under their own name, `mil_ahe_mi4_ubt`. The bullet leaves the muzzle (`fire.projectileStartPosition`), 15 cm under the sight, and the gun is raised by 0.18° in the mount, so the sight is zeroed at 200 m (`ZERO` in `tools/conf.py`). Calculated: 12 cm low at 10 m, within 7 cm from 50 to 200 m, about 40 cm low at 300 m.
- It turns 30° to each side and 55° down, the limits of the real mount, and 4° up. The pivot sits 2 cm in front of the plate, so a small notch is enough for all angles, and nothing of the hull turns with the gunner. The gunner's eye swings around the pivot 42 cm behind it and must stay inside the gondola, because the game does not draw faces seen from behind. `tools/ubt_check.py` turns the finished gun through 169 directions, tests every edge of it against every triangle of the helicopter, measures the view and draws it to `preview/ubt`.
- The gondola is measured on eight photos of five combat machines, solved together (`tools/camfit.py`): 0.79 m wide, 2.37 m long, 41 cm deep. In front of it the underside of the nose is cut flat and lies 25 cm above the belly. The glass stands in this step: a flat front pane and two corner panes cut off slantwise by the cheeks of the hull. Under it hangs a shallow riveted tub with solid sides, whose bottom rises towards the rear.
- The ring sight stands on the feed cover, 15 cm above the barrel, so the gunner looks through the front pane, over the rail. Its glass leans 30° and is stretched so that the rings look round. The camera sits exactly behind the centre of the sight; `ubt_check.py` measures this and how far below the aiming point the gunner can see.
- On the real aircraft the flight technician fired it, kneeling behind the gun, with a K-10T collimator sight.
- The gunner is hidden, like a tank gunner: a soldier does not fit in the gondola. The stock camera `gpmg_camera_geom1_lod0` shows him the outside model.

[↑ Table of contents](#table-of-contents)

## HUD
The pilot has the small transport HUD (horizon, TRQ, SPD, ALT) in the colour of the Mi-8 and Mi-17 HUDs. Its number is **62604**, and stock PR does not have it: **without the menu files below the pilot sees no HUD at all.** `tools/hud.py` packs them into `mil_the_mi4_menu_server.zip`:
- our file `menu/hud/hudsetup/vehicles/air/hudelementssoviettrans.con`;
- our files for the CAS versions, `hudelementssovietcas.con` and `hudelementsmi4falanga.con`;
- the stock `hudsetupvehicles.con`, `hudelementsammobackground.con`, `minimapguiindex.tweak` and `fullscreenhudguiindexesair.tweak` with lines added.

For a test, mount the archive in `serverarchives.con` **before** `menu_server.zip`: `fileManager.mountArchive content/mil_the_mi4_menu_server.zip Menu`. To include the helicopter in PR, add the files and the lines to the menu itself. The releases contain this archive as `_menu_server`. The four stock files are copies from the installed PR: after a PR update run `tools/hud.py` again.

[↑ Table of contents](#table-of-contents)

## CAS versions (`mil_ahe_mi4`)
Four armed versions share one folder, `objects/vehicles/air/mil_ahe_mi4`. `tools/cas.py` makes them from the finished transport, which it only reads: hull, collision, rotors, engine and wings are shared by name, as the Ka-29 CAS versions share `ka29t_*`. So **the CAS archives need the transport archives**.

| Template | Weapon | Who fires |
|---|---|---|
| `mil_ahe_mi4_s5` | 4 stock `ru_ub32_57mm` pods, 128 `rocket_s5`, 900 rounds per minute | pilot, main fire button |
| `mil_ahe_mi4_9m17` | 4 Falanga missiles | co-pilot, weapon 2 |
| `mil_ahe_mi4_mixed` | 2 pods (64 `rocket_s5`) under the frame and 2 Falangas on top of it, the layout of the Mi-4AV | pilot fires rockets, co-pilot missiles |
| `mil_ahe_mi4_aprilfools` (own subfolder) | 40 pods, 20 a side in one row, 2 loads of 640 rockets, 1800 rounds per minute | pilot, main fire button |

- No passengers and no supply crate; the gondola gunner stays. **The cabin door is shut on all four**; only the transport flies with it open. The door is part of the `*_racks` mesh.
- **Missile:** the 9M17M Falanga of the K-4V system (AT-2 Swatter), as on the real Mi-4AV. PR has no such model, so mesh, textures and templates are our own: `tools/falanga.py` writes them to `mil_ahe_mi4/ru_at_9m17m`. The missile is 1.16 m long with a span of 0.68 m, has four LODs and one pair of 512×256 textures. Sizes come from a US Army drawing and a factory scheme, details and colours from photos of the missile on the Mi-4AV, Mi-8TV and Mi-24.
- **How it flies:** `ru_at_9m17m_tv` is the stock `hot2_missile_tv`, which the MEC Gazelle (`mec_ahe_sa341h`) fires, with our mesh. Guidance, damage and sound are unchanged. Three numbers differ: the speed is 230 m/s instead of 240, the flight lasts 18 s instead of 15, which gives the 4 km of the real missile, and the smoke starts behind the longer tail. The missile on the rail (`ru_at_9m17m_dummy`) disappears with the shot.
- **Sight:** the co-pilot looks out from behind the windshield, 60° to each side, 10° up and 20° down, and the visor stands on a bracket of his instrument panel. On the real Mi-4AV the navigator aimed through a visor inside the cockpit too.
- The April Fools wing is 23 m across, wider than the rotor (21 m). The pods hang 1 m above the ground. Crew exits are moved forward, clear of the pods.
- **One rack for S-5, 9M17 and mixed.** Everything on it stays in place whatever hangs there: two missile rails a side on top of the frame, two pod holders a side under it. So a side carries 2 Falangas, 2 pods, or one of each. The frame follows photos of the Mi-4AV: two beams, and on each side two thick tubes in a V from one bracket between the portholes. No tube ends on a window.
- **Launch rails** (`rail` in `tools/cas.py`), measured on a straightened photo of a Mi-8TV: 1.76 m long and 16 cm deep, open guides on top in which the shoes of the missile run, a thin nose with a row of holes. The plug and the hoses stay on the rail after the shot.
- Bolted plates follow the curve of the hull, and the tubes meet them at an angle in hinge joints: two cheeks, a pin and a sleeve.
- Each pod hangs on two hooks under a carrier that joins both frame bars, and both hooks enter the straight part of the pod; side stops press on it (`hanger`). `cas_check.py` fails if a pod is not held at both ends.
- The April Fools version has its own long row with 20 pods a side and two more pairs of tubes from the same bracket.
- The co-pilot's missile sight (`visor` in `tools/cas.py`) has a body with a prism head, an eyepiece with a lens, a hood, aiming drums, a hinged post and a cable.
- New models are the racks (`*_racks`, one 512 texture) with the door and the visor, and the missile. Pods and rockets are stock.
- HUD numbers: 59710 rockets, 60502 missile sight. Both are in `mil_the_mi4_menu_server.zip`.
- 40 barrels on one weapon is more than anything in stock PR (32 at most), so test the April Fools version separately from the others. The magazine is 640 because the largest stock one is 1000.
- `tools/cas_check.py` measures clearances, checks that no rack touches a porthole, and draws `preview/cas`. `tools/cas_level.py` prepares test_airfield in `test_install/cas`.

[↑ Table of contents](#table-of-contents)

## Vietnamese versions (`nva_the_mi4`, `nva_ahe_mi4`)
Transport, S-5, 9M17 and mixed, in folders of their own beside the `mil_` ones. The missile is shared with the militia version. There is no Vietnamese April Fools version. They fly and shoot exactly like the militia ones; only the paint differs.

- The paint follows photos of No. 151D in the Vietnam People's Air Force museum ([museum walkaround](https://www.madaxeman.com/main/Vietnamese_Air_Force_Museum_2018_3.php), [helicopter photos](https://www.richard-seaman.com/Aircraft/Museums/VietnameseAirForce/Helicopters/index.html)). From it come the dark green of the top, the national flag and the number. The real machine also has light blue sides, a white line and a black nose; ours is dark green all over, with a white number.
- `tools/nva.py` makes the folders from the finished `mil_` files: it renames the templates and points the meshes to the new paint. All other textures (cockpit, cabin, rotors, glass, normals) stay in the `mil_` archives, the way `nva_the_mi17` is done in PR. **Do not edit the `nva_` files by hand: the next build overwrites them.**
- Both hull paints are baked in one run from one UV layout (`bake` in `tools/bake.py`). Baked apart, the layout may differ and the paint lands in the wrong places. `tools/uvmatch.py` checks this in the finished files, for the racks too.

[↑ Table of contents](#table-of-contents)

## Claude Code skills
Instructions in `.claude/skills`. Claude Code picks them up when you open this repository, and they read as ordinary documents too.

| Skill | What it covers |
|---|---|
| [`pr-models`](.claude/skills/pr-models/SKILL.md) | start here: a vehicle, weapon or prop from scratch. Order of work, budgets, LODs, file formats, physics, seats, test in game. [`shape.md`](.claude/skills/pr-models/shape.md) is about building the shape, [`mistakes.md`](.claude/skills/pr-models/mistakes.md) is a table: what you see, why, what to do |
| [`pr-refs`](.claude/skills/pr-refs/SKILL.md) | where to find photos and sizes, which variant to build, how to measure on a photo |
| [`pr-weapons`](.claude/skills/pr-weapons/SKILL.md) | guns, rocket pods, guided missiles with a model of their own, racks, sights, HUD |
| [`pr-textures`](.claude/skills/pr-textures/SKILL.md) | texture formats, UV, paint, rivets; [`lessons.md`](.claude/skills/pr-textures/lessons.md) collects the mistakes made on this helicopter |
| [`pr-model-review`](.claude/skills/pr-model-review/SKILL.md) | checking a finished model: what a professional modeller looks at, PR norms, the questions of a reviewer, the model sheet |

**To begin a new model**, run this in the folder that contains `mil_the_mi4` (requirements as under [Rebuild](#rebuild)):
```
python3 mil_the_mi4/tools/starter.py mil_fuel_drum work/new/mil_fuel_drum
python3 work/new/mil_fuel_drum/mil_fuel_drum.py
```
The first command writes a script under the name you give. The second runs it and in two seconds makes a finished example, a 200-litre fuel drum: mesh with four LODs, two textures, collision, settings, two archives and a picture, tested by 19 checks. Change `shape()`, `collision()` and `colour()` step by step to turn it into your own object. `tools/falanga.py`, the missile, is a larger example of the same kind.

The four `blender-*` skills (`blender-hardsurface-modeling`, `blender-retopology-uv`, `blender-texture-baking`, `blender-asset-qa`) come from [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills), copyright (c) 2026 EL4CTEO, MIT licence; the licence text is in each folder. Their text is unchanged apart from a note at the top. Their Blender scripts are not included. Many of the rules in the `pr-*` skills on edges, UV, baking and checking are based on them.

[↑ Table of contents](#table-of-contents)
