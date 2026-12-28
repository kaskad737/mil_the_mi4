# mil_the_mi4: militia Mi-4 for Project Reality

Transport helicopter: 2 pilots, a gunner at the left door (PKM) and 10 passengers. It carries **only the light supply crate** (`light_supply_crate_mil`, `helilight` group, like the UH-1). There is no large crate as on the Mi-8.

![Mi-4](preview/1_general.png)

**Status (28 December 2026):** the helicopter loads in game on Test Airfield, and issues found on in-game screenshots have been fixed. The latest changes (grey blades and struts, muted underside, 2048×2048 hull texture, louvred side panel as geometry) are verified by scripts but not yet seen in game. Cargo and wreck are not confirmed in game.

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
2. Built archives are not stored in the repository. Pack them from `objects/`:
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
| Outside, triangles per LOD | 13978 / 4084 / 884 / 392 / 78 | 5603 / 3686 / 1783 / 603 / 88 | 6568 / 4143 / 1676 / 246 |
| Inside view | 17746 + 3227 | 1919 + 1937 | 7369 |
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

## What to test in game
1. The map loads without errors; the outside, cockpit and cabin views look right.
2. Take-off, hover, turn and landing: it does not tip over and the wheels do not sink.
3. Entry and exit on all 13 seats, firing the PKM.
4. Dropping the light crate on the left by the door, and resupplying it.
5. The wreck after an explosion.
6. The control stick moves with the mouse or joystick and the pilot's hands stay on the grip. The grip point follows the Merlin and is not verified in game: adjust `ik.position...` in `tools/conf.py`.

## Rebuild
Requirements:
- Linux or WSL, Python 3.12, gcc, numpy and Pillow (in `.pydeps/`);
- [PR Portable Map Editor](https://github.com/izmash/pr_portable_map_editor) in `tools_ext/pr_portable_map_editor`;
- your own PR installation, and reference helicopters unpacked from it into `work/reference/heli`.

These folders sit next to `mil_the_mi4`, not inside it. The game path is set at the top of `build.py`, `check.py`, `preview.py` and `install_test.py`: replace it with yours.

From the folder that contains `mil_the_mi4` (1–2 minutes):
```
bash mil_the_mi4/tools/all.sh
```
This builds the archives and runs the checks: `check` (references, budgets, collision, cargo), `holes` (gaps and back faces), `stick` (parts that poke through or float), `solid` (close-ups looking for holes in parts), `preview` (pictures).

Messages printed by the scripts are in Russian. `ИТОГ: чисто` from `check` means "result: clean".

## Cockpit and UV
- The pilots' cockpit is `tools/pit.py` (shape) and `tools/pitpaint.py` (instruments, labels, paint), with its own texture `mil_the_mi4_pit_c.dds`, 2048×1024. From outside you see the simpler cockpit from `model.py`. Instrument labels are in Russian, as on the real aircraft.
- `Charts.pack` in `tools/meshlib.py` packs UV charts by their real outline. The layout is stored in `work/mi4uv` and recalculated when the shape changes. UV pictures: `python3 mil_the_mi4/tools/uvmap.py` writes to `preview/uv`.

## Taken from PR
Piston engine sounds (A-1H, as on the H-34), boarding animations, the PKM, effects and the H-34 interface icon, since PR has no Mi-4 icon. They are referenced, not included.

## Claude Code skills
`.claude/skills/pr-models` covers making vehicles from scratch, `.claude/skills/pr-textures` covers texture formats, UV, paint and rivets. Claude Code picks them up when you open this repository.
