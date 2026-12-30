---
name: pr-model-review
description: Full review of a finished Project Reality (BF2) model through the eyes of a professional 3D modeller - which checks to run and in which order, what to look for on the pictures, how to judge a find, what the PR team asks for (model sheet, UV, LODs, collision). Use when asked to check everything again, find weak places, review the model like a modeller, before a commit, a release or showing it to the PR team, and after any large change of the model.
---

# Reviewing a whole model

Instruments answer for the numbers, eyes for the look. On the Mi-4 each half failed alone: every check was clean while the skin cut through the lens of a lamp; the eyes missed a rotor 22 cm too high, and the outline over a photo showed it at once.

The scripts below are in `mil_the_mi4/tools/`; for another model they are copied with the folder (see `pr-models`).

## Order
| Step | With | Time on the Mi-4 |
|---|---|---|
| 1. Keep a copy of `tools/`, `objects/`, pictures "before" and the numbers of the last version | `cp`, `lods.py` | seconds |
| 2. Build and all checks, until the line `ALL 17 CHECKS CLEAN` | `all.sh` | 4.5 min |
| 3. Numbers next to the best PR helicopters | `audit.py` | 1 min |
| 4. Outline and assemblies against photos | `photofit.py`, `camfit.py`, `pr-refs` | |
| 5. A walk round: 30 views | `tour.py` | 20 s, then look at every sheet |
| 6. Every part large, from two sides | `everypart.py`, then `--cas`, `--fools`, `--pit`, `--cabin` | 2.5 min |
| 7. A suspicious place | `look.py`, `--back`, `--split`, `--who` | seconds |
| 8. Distant LODs, wreck, collision, other paints | pictures of `sheet.py`, `gallery.py` | |
| 9. Mend, then steps 2, 5 and 6 again for the changed places | | |
| 10. Model sheet, UV pictures, export | `sheet.py`, `uvmap.py`, `export.py` | part of `all.sh` |
| 11. Report: what is mended, what is left and how much it shows | | |

Never run two builds at once. Do not draw pictures from the finished files while a build writes them.

## What to look for on the pictures
There are many sheets, so look for the same things on each:
- **edge**: a ragged line, a tooth, a needle, a wedge of another tone;
- **joint**: a dotted line, a light strip, a step, the cut end of a tube;
- **support**: find what every part is held by, at both ends;
- **neighbours**: does a part cover a hatch, grille, window or frame, does the skin cut it;
- **pairs**: left side against right side, and the differences that are meant;
- **paint**: a small part in a foreign colour, blurred or squeezed rivets, mirrored letters;
- **shape**: lamps, domes and wheels are round, a rim is equally wide all the way;
- **inside**: an empty box seen from below or behind.

Enlarge every oddity first, then name the part (`look.py --who`), then decide. Half of them are no defects: a dotted line at a window post of the Mi-4 was a strip of glass half a millimetre wide that shows only from a point where no camera can be. Ask first who can stand there: nobody sees the outside model from within, and the cockpit is only seen from its seats.

## What each check sees
| Check | Sees | Does not see |
|---|---|---|
| `check` | references, budgets, names, hatches, cameras | the look |
| `overlap`, `touch` | a part on a grille or window; parts of different assemblies that cut each other | the skin cutting its OWN part: a lamp in the cheek |
| `stick` | what hangs in the air at every distance, on every armed version | a gap under 2 cm from close by |
| `solid`, `slits`, `holes` | holes in assemblies, thin gaps from close by, daylight from the seats | a gap that shows only from a point nobody tried |
| `bent`, `shade` | twisted faces, breaks of light | an ugly but smooth shape |
| `uvself`, `uvmatch`, `camo`, `uvmap` | UV over itself, foreign paint, colour of small parts, gaps | taste |
| `lods`, `flicker` | a jump of the outline, flickering | a part that vanished without changing the outline |
| `colfit` | collision against the shape, is the doorway open | behaviour in game |
| `cas_check`, `ubt_check` | racks, gun, view of the gunner | launch and guidance |
| `export` | the file can be read back with as many triangles | |

A check without a `RESULT` line has not passed. Try a new check on a build that has the defect first.

## What a finding really means
| Finding | Check before editing |
|---|---|
| Nearly coplanar faces with the same direction | they flicker if visible and different in colour: move them apart or delete the lower one |
| Faces back to back | often just two parts touching. Delete only if no hole opens |
| Floating part | where it is attached; look from several sides and at every LOD distance |
| Open edge | an intended sheet or a hole. On a distant LOD the gondola stern stopped short of the belly and one could see through it from behind: run the last section into the neighbouring part on EVERY LOD |
| Normals pointing inward | parts on wheels and levers use their own coordinates: move them into place before measuring |

In a report give the place, the size in centimetres or triangles, and what the check cannot see.

## Checks can be wrong too
Confirm a doubtful finding by hand before changing the model.
- View axes were not perpendicular for almost vertical directions: a "hole of 29 pixels" in a door that has none. Switch to the spare axis only when `abs(d.y) > 0.9999`.
- Rounding coordinates before comparing them reported six times too many T-junctions.
- Left and right parts lie on each other in the UV on purpose: do not count them as pieces that are too close.
- A limit that ignores distance complains about things nobody can see in game. Convert it to pixels at the distance where that LOD is shown.
- **A picture must read the texture as the game does**: blended between pixels, from the smaller copies far away (`sample()` in `show.py`). Reading the nearest pixel broke rivets into squares and thin lines into steps, and the owner saw faults that the game does not have.
- **Run a new check first on a build that has the fault.** The self-cover check counted pixels and missed a known fault of 200 pixels, because its own error along the edges is just as large. The exact area of the common polygon found it at once.
- **A check must include everything that hangs on the hull.** Flicker was only looked for on the hull, while two boxes of the door handle on the armed versions lay in one plane.
- **Take a stain of unknown origin apart**: `look.py --split` shows a place as a whole, colour alone, relief alone, corner normals alone.
- **Compare normals with faces after thinning.** A corner pulled into its neighbour took over the normal of the neighbour even where that looks away from its own face: 0.14 % of the area of the last wreck LOD was lit inside out. `thin()` drops such normals, `export.py` reads the archive back and compares them.
- **Look for slits with a tool from close by, not with your eyes.** `slits.py` walks around every part at arm's length and marks the pixels where a back face comes first: the game draws nothing there, and the sky or the ground shows. `holes.py` looks from 8 m, where a gap of two millimetres is less than a pixel. On a model that every check called clean it found some twenty real slits and open ends in half a minute. It prints the camera of every find for `look.py`, and `--picture` draws them all.
- **Compare what a new tool finds with the finished model.** The first "holes" were made by the tool itself: it dropped triangles that reach behind the camera as a whole. The finished model did not have them.
- **Trace a false find to its cause too.** `solid.py` kept reporting a "hole" at the windshield: the outer sheet lay 1 mm behind the inner one, which at a grazing angle is 9 mm along the line of sight. The tolerance now depends on the angle and the report is empty. `camo.py` took brown in the shade for green until it compared the difference of the colours with the brightness. As long as a report holds familiar noise, nobody notices a real find in it. After such a change try the check on a model with a hole cut on purpose.
- **Judge every piece, not the average of a name.** The rim of one porthole out of five was green on a brown patch: 88 % of its points had a foreign colour, but only 17 % of all five rims together, and the limit let it pass. `camo.py` now splits parts into connected pieces.
- **Check a suspicious line with a ray.** A light strip beside a post looked like a gap. The ray showed sky through the glass between two posts: the camera stood 8 cm away. `everypart.py` writes the camera of every picture to `cameras.txt`, ready for `look.py`.
- **Explain the number of a check first, then think about its limit.** `camo.py` reported 38 % of foreign colour on a window rim, with a limit of 35. On a picture it looked like the edge of a patch, and raising the limit was tempting. The cause was a paint rule, and after the fix the limit became stricter: 25 %.
- **Walk through `everypart.py` a second time after all checks are clean.** The second walk found six more places. No check sees them: the mesh is correct there, the joint just looks wrong.
- **A check has to take seconds, or people stop running it.** Comparing every point of the parts with every point of the hull took two minutes; looking for the nearest one cell by cell takes less than a second and gives the same answer.
- **A build ends with a verdict in one line.** `uvself.py` did say "6 pieces cover themselves", but the line got lost among five hundred. `all.sh` now ends with `ALL 17 CHECKS CLEAN`, or with a list of the checks that are not clean and an error code.
- **Look from inside too, from the seats of the crew.** After its walk outside `slits.py` looks from 72 positions of the pilots' heads and 30 of the passengers' and searches for backs of faces: open ends of pipes, single sheets. The eye keeps 12 cm from any surface, or it stands inside a cushion.
- **In stretched parts every corner has its own offset.** A leg of the gear stretches between the hull and the wheel. By the first corner of a triangle the check saw legs in the middle of the cabin.
- An old log looks like a new one: check the time of the file. Never run two builds at once.
- Eight clean checks do not mean that it looks right. `tour.py` and the photos have the last word.
- **A check that does not look at something lies with the word "clean".** `stick.py` did not put the armed versions together: two cross bars of the April Fools rack hung in the air for several releases. After every new part ask each check whether the part is on its list.
- **Measure tolerance in pixels of the distance from which it is seen.** With the racks the same check at once found 383 "floating" pieces: at 250 m a gap of 3 cm is less than a pixel. With a tolerance of one pixel three real ones were left.
- **Run every instruction of the documents literally**, command by command, in a clean shell. The two commands for `starter.py` in the README failed: the paths to the tools were set only in the shell of the author, so nobody noticed.
- **One number in two documents comes from one formula.** The README said 8.6 MB of textures and the model sheet 8.2: millions of bytes in one, 1024² in the other. A reviewer notices that before looking at the model.

## The model sheet: what the PR team asks for
The PR team asks for this with every community model ([Guidelines for Community Assets](https://realitymod.gitlab.io/public/RealityDocs/guidelines/community-assets.html)), in words like "new tri-count, texture res, unfolds, number of polygons, UVs". Have it ready and rebuild it together with the model, with one command (`all.sh`).

**Numbers** (`sheet.py numbers` → `MODEL_SHEET.md`), all read from the finished files, nothing typed by hand:
- triangles of every LOD of every part and of the whole machine with each weapon fit; LOD distances;
- polygons (two triangles in one plane that share their long side are one quad), vertices in the file, draw calls;
- textures: name, content, size, format, mipmaps, weight; total memory;
- UV: number of pieces, fill, share used twice and mirrored, stretch, pixels per metre (low, median, high), smallest gap;
- materials and shaders, collision by layer and material, dimensions next to the real ones, moving parts and pivots.

**Pictures** (`preview/sheet`, `preview/uv`), each with its triangle count:
- side, top, front and three-quarter view: without edges (shows smoothing errors), with edges, wireframe. PR wants the viewport, not a beautiful render;
- all LODs side by side, and under each one its real size on the screen;
- wreck, three collision layers in the colours of their materials, checker, texel density, UV cuts, moving parts, the detailed mesh for baking, every texture sheet;
- the UV without the texture, with the places marked where two parts lie on each other, and over the texture.

**Files** (`export.py` → `source/*_obj.zip`): every LOD, cockpit, cabin, rotors, racks, wreck, collision and the detailed mesh as OBJ with groups for the moving parts; textures as PNG; the hull colour in layers, paint × shade × relief, instead of a `.psd`. The game is left-handed, so X is mirrored together with the winding. Read the archive back and compare the triangle count and the side of the normals. Do not publish meshes that are not yours (stock PR weapons).

**The sheet is written for the PR team**: in English, first a table "what PR asks for and where it is". Say plainly what is missing ("no `.max`, there is an OBJ").

## PR norms for `audit.py`
Measured on the Z-9B, Z-9WA, Lynx, Lynx AH-9A, Mi-8AMTSh, Chinook and UH-60: outside model, LOD0. The last column is the pilots' cockpit.

| What | PR | Our limit | PR cockpit |
|---|---|---|---|
| Triangles in LOD0 | 5976–11635 | the owner decides | 4777–9703 |
| Vertices per triangle | 1.18–1.58 | 1.6 | 1.18–1.65 |
| Draw calls | 2–7 | 4 | 1–6 |
| Empty triangles | 0 | 0 | 0–1 |
| Double triangles | 2–210 | 120 | 0–88 |
| Needles, % | 3.3–11.6 | 8 | 5.2–20.9 |
| Smaller than 2 cm, % | 0–2.5 | 5 | 0–51 |
| Normals inward | 1–162 | 30 | 4–150 |
| Light breaks on flat skin, m | 9–26 | 6 | 4–12 |
| Not visible from outside, % | 2.8–11.2 | 5 | |
| UV sheet filled, % | 57–82 | | 45–90 |
| Stretched more than 1.5 times, % | 0.7–12.2 | 5 | 0.6–15.5 |
| UV pieces closer than 3 px, % | 15–70 | 0 | 25–68 |
| Pixels per metre: lowest 5 % / median | 32–92 / 81–158 | | 21–209 / 63–344 |
| Paint jumps along seams, % of their length | 0.2–18.8 | 6 | 2–40 |
| Outline at an LOD switch, % | 0.3–12.5 | 9 | |
| Last LOD, triangles | median 467 over 79 vehicles | 300 (PR asks for it) | |
| Last LOD of the wreck | median 414 | 300 | |
| Collision: bullets / vehicles / soldiers | median 4143 / 92 / 180, highest 10 % from 6321 / 267 / 741 | 4000 / 150 / 450 | |
| Collision of weapon racks | 190–1194 / 10–28 / 10–28 | 400 / 24 / 24 | |

## Speed
- Keep meshes in a cache keyed by a hash of the scripts (`KEY` in `bake.py`): a change of paint builds in 40 s instead of 75.
- Work on the shape in clay, without textures: `look.py --back` takes it straight from `model.py`.
- Run independent checks together and keep each within a minute. Move a heavy inner loop to `raster.c`: the test for hidden faces went from 8 s to 1.

## What a professional will still point out
Say it first, with numbers and a proposal:
- more triangles than PR uses, and where: collars, window frames, wheels;
- no `.max` or `.blend` source: there is an OBJ and the paint in layers in `source/`;
- hard edges without a UV cut (ours 33 %, PR 12–40 %) together with baked normals;
- shade and small relief baked into the colour (the layers are in the archive);
- rivets that are soft close up, without a crisp edge: 185 pixels per metre is 5 mm per pixel;
- a simple wreck and cabin.
