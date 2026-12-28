# mil_the_mi4: militia Mi-4 for Project Reality

Transport helicopter: 2 pilots, a gunner at the left door (PKM) and 10 passengers. It carries **only the light supply crate** (`helilight` group, like the UH-1). There is no large crate as on the Mi-8.

The crate comes from the shared PR device `supply_drop_helilight_gb`. A militia version, `supply_drop_helilight_mil`, is in `objects/weapons`, but the release archives pack only `vehicles/air/mil_the_mi4`, so the helicopter does not use it yet.

![Mi-4](preview/1_general.png)

**Status (28 December 2026):** the helicopter loads in game on Test Airfield, and issues found on in-game screenshots have been fixed. The current build is verified by scripts but not yet seen in game: new UV cuts, the stock PKM with the cabin moved to geom 0 LOD 0, the co-pilot's spinning fan, handrails and steps on both sides, nose gear and exhaust redone from photos, and a lighter pilots' model. Cargo and wreck are not confirmed in game.

## Contents
| Path | What |
|---|---|
| `objects/` | the game files: helicopter and light supply drop |
| `.github/workflows/` | release workflow that packs `objects/` into archives |
| `preview/` | pictures drawn from the finished files, outside the game |
| `tools/` | model source code, build and checks |
| `.claude/skills/` | `pr-models` and `pr-textures` skills for Claude Code |

## Install into a COPY of the game
Leave your working game folder alone: changed mod files may keep you off regular servers.

1. Copy the game to a separate folder.
2. Download the server and client archives from [Releases](https://github.com/kaskad737/mil_the_mi4/releases) and rename them to `mil_the_mi4_server.zip` and `mil_the_mi4_client.zip`, or pack them yourself from `objects/`:
   ```
   cd objects
   find . -type f \( -name '*.con' -o -name '*.tweak' -o -name '*.collisionmesh' \) | zip ../mil_the_mi4_server.zip -@
   find . -type f \( -name '*.bundledmesh' -o -name '*.dds' \) | zip ../mil_the_mi4_client.zip -@
   ```
   Put both into `mods/pr/content/` of the copy.
3. Add this as a separate last line of `mods/pr/serverarchives.con`:
   `fileManager.mountArchive content/mil_the_mi4_server.zip Objects`
4. Add this as a separate last line of `mods/pr/clientarchives.con`:
   `fileManager.mountArchive content/mil_the_mi4_client.zip Objects`

   The existing last line may have no line break. Press Enter first, otherwise the two commands merge.
5. Use the template `mil_the_mi4` in a vehicle spawner on the map.

## Compared with PR helicopters
| | Mi-4 | H-34 | Mi-8 |
|---|---|---|---|
| Outside, triangles per LOD | 14654 / 4196 / 930 / 546 / 284 | 5603 / 3686 / 1783 / 603 / 88 | 6568 / 4143 / 1676 / 246 |
| Inside view | 12669 (pilots) + 3261 | 1919 + 1937 | 7369 |
| Main texture | 2048×2048 DXT1, normals 512×512 DXT5 | | 2048×1024 |

For reference, PR's Chinook has 11635 / 7629 / 4498 / 2166 / 467, so the Mi-4's first LOD is above it.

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

**`mil_the_mi4.con` and the `.tweak` files are generated.** A fix made only in `objects/` is lost at the next build, so make it in `tools/conf.py` too. Wheel height in game is `WHEEL_DROP` there, the supply device is `CRATE`.

## What to test in game
1. The map loads without errors; the outside, cockpit and cabin views look right.
2. Take-off, hover, turn and landing: it does not tip over and the wheels do not sink.
3. Entry and exit on all 13 seats, firing the PKM.
4. Dropping the light crate on the left by the door, and resupplying it. The gunner sees the cabin, not through the hull, also while aiming.
5. The wreck after an explosion.
6. The control stick moves with the mouse or joystick and the pilot's hands stay on the grip. The grip point follows the Merlin and is not verified in game: adjust `ik.position...` in `tools/conf.py`.

## Rebuild
Requirements:
- Linux or WSL, Python 3.12, gcc, numpy and Pillow (in `.pydeps/`);
- [PR Portable Map Editor](https://github.com/izmash/pr_portable_map_editor) in `tools_ext/pr_portable_map_editor`;
- your own PR installation, and reference helicopters unpacked from it into `work/reference/heli`.

These folders sit next to `mil_the_mi4`, not inside it. The game path is set at the top of `build.py`, `check.py`, `preview.py` and `install_test.py`: replace it with yours.

From the folder that contains `mil_the_mi4` (1–2 minutes, up to 4 when the UV layout is recalculated):
```
bash mil_the_mi4/tools/all.sh
```
This builds the archives and runs the checks: `check` (references, budgets, collision, cargo), `holes` (gaps and back faces), `stick` (parts that poke through or float), `solid` (close-ups looking for holes in parts), `preview` (pictures).

Messages printed by the scripts are in Russian. `ИТОГ: чисто` from `check` means "result: clean".

## Cockpit and UV
- The pilots' cockpit is `tools/pit.py` (shape) and `tools/pitpaint.py` (instruments, labels, paint), with its own texture `mil_the_mi4_pit_c.dds`, 2048×1024. From outside you see the simpler cockpit from `model.py`. Instrument labels are in Russian, as on the real aircraft.
- `tools/unwrap.py` cuts the hull like the Lynx: straight sides, belly and tops. Both round ends open like a flower: an uncut disc in the middle and 8 wide petals (`body@N` nose, `body@S` stern around the tail boom joint); the nose tip is a flat nonagon, not a point. The front ends of the sides, belly and bonnet, the tail boom tip and the domes of the air intakes open into petals. Wheels are discs plus a tread strip. Faces stretched more than 1.5 times: 2 % of the outside area (26 % before; PR's Lynx 5 %, Z-9 4 %). All LODs and the wreck share the same pieces, so every LOD must keep the cut lines: section angles -63, -46, 0, 27, 54, 90 and stations 3.69, 3.27, 2.85, 1.64, -2.66, -3.85.
- UV cuts must not show on the model: texels beside a cut repeat the nearest LOD 0 texel (`beside` in `tools/paint.py`), and rivets that a cut would split are left out.
- `tools/cull.py` removes triangles that the pilots cannot see from their model, geom 0 LOD 1 (18010 -> 12669). Players can move the camera, so it checks 72 head positions around both seats: up to 30 cm sideways, forward and back, up to 20 cm up, full turn, at least 12 cm from the glass. The nose stays whole, so there is no ragged edge. `tools/headview.py` draws the camera points and the views from them to `preview/8_pilot_camera.png`.
- `Charts.pack` in `tools/meshlib.py` packs UV charts by their real outline. The layout is stored in `work/mi4uv` and recalculated when the shape changes. Charts are at least 6 px apart (`GAP`); the PR guide on [texture bleeding](https://realitymod.gitlab.io/public/RealityDocs/modding/texturing/bleeding.html) asks for 3 px or more, and `uvmap.py` prints the smallest gap found in the finished files. UV pictures: `python3 mil_the_mi4/tools/uvmap.py` writes to `preview/uv`.

- The co-pilot's fan spins while somebody is in the helicopter, set up as on `ru_the_mi8amtsh`. Its blades are part 10 (`fan` in `tools/pit.py`, `aRotationFan` in `tools/conf.py`).

## Taken from PR
Piston engine sounds (A-1H, as on the H-34), boarding animations, the PKM, effects and the H-34 interface icon, since PR has no Mi-4 icon. They are referenced, not included.

The gun is the stock `insrglmg_pkm_stationary`, unchanged. In PR the camera inside the weapon decides which model the gunner sees, and in this PKM it shows geom 0 LOD 0. So here **geom 0 LOD 0 is the cabin** (passengers and gunner) and **LOD 1 is the pilots' cockpit**, the reverse of most PR helicopters. The order is set by `CABIN` and `PIT` in `tools/conf.py`.

## Claude Code skills
`.claude/skills/pr-models` covers making vehicles from scratch, `.claude/skills/pr-textures` covers texture formats, UV, paint and rivets. Claude Code picks them up when you open this repository.
