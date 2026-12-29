# Acceptance: the model as a professional modeller sees it

Read this when the model is built and seems finished: before showing it to the PR team, before a release, after the shape was reworked, or when asked to "check everything once more". All of it comes from version 30 of our Mi-4. Before that version every check was clean, and yet a screenshot showed at a glance seams that did not meet and a tube stuck crookedly into its fitting.

## Order of work
1. Keep a copy of `tools/` and `objects/` in `work/before_vNN` and write down the numbers of the last version.
2. `audit.py`: every number of the model next to the best PR helicopters, measured by one ruler. Worse than the worst of them is a finding.
3. `tour.py`: 30 views at arm's length. Look at every sheet. Enlarge a doubtful place with `look.py`.
   Then `everypart.py` (and once more with `--cas`): every part on a picture of its own from two sides, about 270 pictures in half a minute. After clean checks and a clean walk around it still found some fifteen faults: a gap around a lamp, pipe ends in mid-air, a coloured dot in the middle of the caps, a rail of the wrong colour. On a general view each of them is a few pixels. The cockpit and the cabin (`--pit`, `--cabin`) are photographed only from places where a head can be: from all sides one sees what no player will. That found lamps set into the knobs of the instruments, a collar on a bend of the control stick and a slit between the seat and the back of a bench.
4. Photos: the outline (`photofit.py`), the number of panes and posts from the front, the corners of the glazing and its windows (`camfit.py`), then single parts next to a photo taken from the same angle.
5. `lods.py`, `flicker.py`, `colfit.py`, `stick.py`, `touch.py`, `uvmatch.py`, `uvself.py`, `bent.py`, `camo.py`, `slits.py`: LOD switches, flicker, hits, floating parts, does a fitting run into another assembly, does every part wear its own paint, is it the colour of the skin beside it, and are there thin slits close up. Then look closely at EVERY version, not only the transport: door, hinges, racks.
6. Fix, rebuild, run all checks (`all.sh`) and look at `tour.py` again. A fix in one place spoils its neighbour.
7. Model sheet and OBJ export: `sheet.py`, `export.py`, `uvmap.py`. Look at every picture: the sheet showed a slit in the collision and a squeezed UV that nobody had seen.
8. Report: what was fixed; what remains, how visible it is and what you propose. Keep apart what was calculated from files, rendered by our tools and seen in game.

## What a reviewer asks for: the model sheet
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

## Shape and joints
- **Cockpit glazing: first count the panes and posts on a photo from the front.** For 29 versions our Mi-4 had one post in the middle of its face. The real one has a narrow flat pane there with a post on each side, the glazing is 15° steeper and the roof 11 cm higher. The owner noticed it, and only because the joint at the foot of that post looked crooked. This is the face of the machine, it is checked first.
- **Solve the corners of the glazing from several photos at once** (`camfit.py`): the cameras are unknown, the machine is symmetric, the same point is marked on two photos or more. Four photos gave 1–5 cm. Then go the other way: outlines of windows are carried from the photo onto the finished planes. That showed that the door slides on rails and that its windows were 10 cm off.
- **Every pane is flat.** Both of its posts must lie in one plane; check it as a number, ours is within 1.4 mm.
- **Posts are flat straps with a row of screws**, not tubes. `strap()` lays one over the edge between two sheets, and its sides go down to each of them.
- **On the axis of symmetry both halves meet in one line.** Two halves of a tube, each built for its own side, leave a gap and a crooked corner. Build a part that crosses the axis in one piece.
- **A sheet ends on the vertices of the next sheet** (`feet()`) and does not run on under it. Then no strip of UV is wasted on hidden metal, and the light crosses the joint without a break.
- **Lay the outline over a photo before any small detail.** Neither the drawing nor the eye showed that the rotor stood 22 cm too high and the boom was 25–40 % too thin. The outline of the model over a side photo did: `photofit.py` finds the camera from six or more points. Do not use the wheels as points, because the legs of a parked machine are compressed.
- **A fairing that runs smoothly into the side is part of the skin**, one mesh on shared vertices. With a separate shell on top, seams, rivets and light do not match across the joint.
- **A window, door or grille is a patch on the vertices of the skin**, not a plate laid on it.
- **A tube goes INTO its part.** No flat cut faces outward, and the axis of the tube is the axis of the socket. Work out the entry point for both edges of the tube, not for its axis.
- **At a bend the ring of a pipe lies in the plane that halves the angle, and is stretched in it**, like a mitre joint. A ring turned along the chord towards its longer neighbour squeezes the pipe on the other side: grab handles kept 17 % of their thickness at a bend of 90°. Carry the section from ring to straight pipe to the next ring: carried straight from ring to ring it collapses into a line where two square bends follow each other.
- **One bent pipe, not two that meet.** Two pieces that end in one point leave a ragged open corner (the step). Round the corner with two points.
- **Every end of a pipe sits in another part or is closed.** Check both ends as numbers: a drain pipe of the gondola ended 1.5 cm below the belly, and the cable of the sight ended on a surface.
- **A strip that runs up to a post ends under the strap of the post**, 1–2 cm before its line, and is closed by a slope. Brought up to the line, its corner cuts through the strap.
- **A collar sits on a straight piece, along the axis of the pipe**, and its inner radius is smaller than the pipe. On a bend it stands askew and is open on one side.
- **A pipe enters a wall at a steep angle.** At a flat angle the wall cuts it into a long spike: turn the last piece into the wall.
- **Pipes meet inside a joint that is bigger than each of them.** Where three pipes end at one axis, their cuts stick out of each other as teeth and half caps. That happened at the wheel axle, the nose fork and the pitch link of the blade. Put a knuckle or an eye there that is thicker than the pipes, let their ends run into it, and do not spend caps on them.
- **The end of a sleeve is blunt and wider than what comes out of it.** A cone that crosses the flat faces of a bracket neck shows teeth all around. The weld beside it is a thin bead, not a thick collar.
- **Sleeve and block share one axis and one height.** At the root of the blade the block sat lower than the sleeve and the joint looked broken. Its shape now comes from a photo of the hub.
- **Check the sill of a doorway with the door shut.** The transport and the armed versions share one hull, but the armed ones shut the doorway. The sill plate stood 17–38 mm out of the skin and came through the shut door. `cas_check.py` looks for it now.
- **What crosses the axis of the machine is built in one piece.** Two halves of the heating hose met in the middle and left a notch right in front of the pilots.
- **Both sheets of a thin wall lie in one plane.** Each is seen from its own side only, so there is nothing to flicker. Moved 4 mm apart "to be safe", they left a slit along the posts and around every pane, and the sky shone through it as a white dotted line.
- **Whatever stands behind the glass ends on the glass itself, under the strap of the frame.** The black shelf, the rear wall and the lining of the roof ended 5 to 17 mm short of the frame. From inside nobody sees that; from outside a light line ran along the whole windscreen.
- **A sheet that is seen from both sides gets two sides, a hollow end gets closed.** The shelf is seen from below through the side window, the lug on the bar from below, the top of the aerial from above. Start a sleeve on a pin with a cone and not with an open ring: that is cheaper than a cap.
- **An instrument panel is a layout too.** Check bezels, knobs, lamps, switches and labels by calculation (`clear()` in `pitpaint.py`, runs with the build). Two lamps sat inside knobs and twenty labels ran 1–5 mm under the bezels, and no general picture showed it.
- **The glass of a lamp cuts into the wall of its ring** and does not stand 1–2 mm off, or the sky shows around it. The same goes for a disc on a rod: its hole is smaller than the rod.
- **A leg comes out of its fairing through a flat face.** A round dome laid on the sloping side cut the nose leg in a ragged line, and the joint looked like a mitten. The fairing stands on the axis of the leg, and its lower face is flat and lies where the leg is already clear of the hull. The pipe beside it comes out of the same face.
- **After raising a roof or moving a wall, check everything fixed to it.** The cockpit roof went up by 11 cm, and the pipes on the rear wall ended 15 cm below the ceiling, the straps of the tank 2 cm. A search for floating parts says nothing: their other end is held.
- **A cable enters a lid upright and through a gland, a loom ends inside the console, a belt goes behind the seat back.** The cut end of a pipe set against a surface shows at once.
- **A belt or strap has a closed section** (`band()` in `pit.py`) and follows what it holds. A single sheet vanishes when the pilot turns his head.
- **Smooth along the chain, like auto smooth in a modelling program.** When every face picked its own neighbours by angle, a rounded corner of three small bends got three different normals and the light broke. The cockpit had 1153 such edges and has 18 now, the outside had 541 and has 244: edges of straps, plates and frames that are meant to show. The rule is in `corner()`.
- **Take the profile of a ball or a rounding from the sine.** The balls on the levers were only 0.7 mm wider than a true ball; their bends passed the smoothing limit, and the ball looked like a cut gem.
- **A flat end and the rounding round it share their normals, weighted by area.** Otherwise the top of a cushion lies there as a bright patch with a sharp rim. Domed glass is one piece too: made of a ring and a middle, it broke the reflection along the ring.
- **A bracket is not a box.** Its foot lies along the normal of the skin, its neck follows the tube. Put clamps on the real axis: after the tube was tilted, the old offset formula put them beside it.
- **Measure bulges and caps on a photo in widths of the tube next to them.** The cap of our nose leg was three times too large and covered a grille.
- **Measure a known flaw before it goes into the report.** The foot of a handrail sat inside the intake fairing, and it was about to be listed as a trifle. Three photos showed that the rail stood 20 cm out of place, and the lower one 23. The correction took two minutes. Check the place of every fitting against its neighbours on a photo: a lid, the edge of a fairing, a porthole. The other checks were silent: no back face, no covered lid, nothing in the air. `touch.py` now looks for parts of different assemblies that cut each other. After moving a part run every check again: in its new place the front foot stood on the border of two camouflage patches, which `camo.py` caught.
- **A hose is a smooth curve** of 10–14 points. Its end fitting has the colour of the part it enters.
- **A dark dashed line along a joint is nearly always a real step**, not a rendering artefact: look with `look.py --back`. Rings with a different number of corners do not share their sides, and a larger radius does not cure it. Build the first ring of the neighbour on THE SAME vertices as the last ring of the hull (`JOIN` at the boom).
- **A tube either stays off a wall by its own radius or enters it at a steep angle.** Laid along a slanting wall it dips in and peeps out: the heating duct in the cockpit left two black needles. The same goes for a board on a door sill: cut its corners off and let it stand out 3 cm, not 5.
- **A strip along a curved wall follows its curve.** A straight strip under the gondola glass sank halfway into the skin and left bits of rivets.
- **A strap along the edge of a roof stands on the real lines of its corners** (`brim()`). Laid along an averaged direction it sank 26 mm in one place and hung 17 mm above in another. Next to the panes the roof is made of flat facets and it is round further in: keep the first row of its grid straight between the corners. Let the ends of the strap dip 3 mm into the skin.
- **A steep face that looks down is black in game** and reads as a gap. Make the lower slope of a strap wide and low: 14 mm wide at a height of 8 mm.
- **Nearly coincident surfaces** look like a torn edge and flicker from afar: push one deeper or move them apart. The depth buffer steps by about 1 mm at 30 m and 4 mm at 60 m; inside a cockpit it does not matter (`flicker.py`).
- Compare a shut door that is a mesh of its own with the hull at every LOD: a coarse hull pokes through it.

## UV and paint
- **Lay a sheet out once: layout, paint, then the meshes.** A far LOD added after painting changed the packing, and on the armed versions the ring of the door window turned black and white and the hinges half black. Seven checks did not see it, and the Vietnamese version was right. Now `pack()` refuses to move painted charts, and `uvmatch.py` looks every triangle of the finished files up on the texture: for each pixel the painter stores the point of the machine it was painted for.
- **A UV piece must hold the whole part.** The edge of a piece cut off the frame of a window, and one rim of the hood was missing. Continue masks and fields beyond the edge of the piece.
- **Paint every pixel that a triangle touches**, not only those whose middle it covers (`rims()` in `paint.py`). A sharp corner of a UV piece may hold no middle at all; the paint of the next part flows in, and a coloured dot appears in the middle of a cap or a foreign tip on a narrow triangle. The reverse holds too: the margin of a piece (`beside()`) must not take pixels that lie closer to another piece, or the hull runs into the tips of small parts and leaves strokes in the middle of a cap.
- **Split a face that crosses a fold line of the UV corner by corner**: each corner goes to its own side (`split()`). A face sent to one side as a whole drags its far corner off the sheet, the piece covers itself, and the paint tears into wedges around the hood windows. `uvself.py` finds it. `uvmatch.py` cannot, because every triangle by itself reads its own paint.
- **On a camouflaged machine equal parts are not always equal.** A rail, the rim of a window, a handrail, even the two ends of one bar stand on different patches. A shared UV piece gives them all the colour of the first one. Give each its own piece (`cap="own"` for the ends); `camo.py` compares small parts with the skin beside them.
- **A paint rule that looks at the normal of a face must leave inset walls alone.** "Faces that look forward are green" painted the rear wall of the hood windows green in the middle of a brown patch. Such a wall takes the colour of the skin around it.
- **Put a pattern that is built from coordinates on the front face only.** The switches of the console were dots in x and y. On its side x does not change, so the dots ran out into white stripes with red spots, and they could be seen from outside through the side window.
- **Measure the picture of a lamp in the plane of the lamp.** Distances in x and y turn it into an ellipse beside the middle when the lamp looks aside.
- **Measure the gap between UV pieces inside one part too.** `uvmap.py` compares parts with each other and showed 6 pixels, while the faces of boxes in the cockpit lay edge to edge. `audit.py` shows it in the line about pieces nearer than 3 pixels. The gap is set in `prims.py` (`FREE`) for every sheet, and the density did not drop. Strips of one unrolled pipe with the unseen strip between them cut out are no fault: the picture runs on between them.
- **Flatten (ARAP) one connected piece only.** Faces that do not touch have no place relative to each other and land on one spot. Six faces of the sill plate ended up lying across each other once the faces of a box got a gap between them; before, their common points had protected them. `flat()` in `unwrap.py` counts connected pieces first now, and the plate is made of flat faces in their true shape (`solid()`).
- **A plate or a label has a sharp edge and lines of text.** The soft brush (`line()`) suits seams; it turned the label of the fire extinguisher into a blurred stain.
- **Chipped paint only where there is paint.** Rubber, cloth and cables have no white chips (`SOFT` in `pitpaint.py`).
- **Lay long bars in rows, do not squeeze them.** On the weapon racks 47 % of the area was stretched, because bars a metre long had been put into square pieces. In rows it is 3 %.
- **Parts of different shape do not share a piece**, even if they have the same name. Equal left and right parts may.
- **Neighbouring parts share one list of joints** (`zs`, `belt()`, `rail()`) for hull, roof and door. A joint ends only at another joint, and only where the geometry has one. The tone of the sheets changes at the same places.
- **Measure distances along the skin**, not along an axis: on the steep stern a seam becomes a smear otherwise.
- **No black under a cover strip.** The shade right under a neighbouring part is almost black, and its rim shows as a dotted line: `uncover()` takes the shade of the nearest open place.
- **Small parts throw a shade too** (`contact()`), otherwise they float. Sheets that continue one another throw none (`FLUSH`).
- **DXT1 turns dark grey** green and pink: an encoder of your own that searches for the end colours helps (`dxt()`).
- **Choose the place of a row of screws by the distance from the edge, not by the slope of the face.** The condition "the normal looks up" left screws on the brow only over the middle pane.
- Rivets and screws need 180 pixels per metre or more; on a sparse piece they are dirt.
- Paint louvres, grilles and hatches in the direction they have on the photo.

## Mesh and LODs
- **A quad must not twist.** When the two ends of a strip are turned against each other, the light breaks along the diagonal: teeth, wedges, folds. On our Mi-4 the upper corner of the air intake looked like that (67°), and under the gondola two neighbouring columns of the grid had crossed and turned four triangles inside out. No earlier check saw it. `bent.py` finds it in 3 seconds: an edge that runs aslant on the UV sheet is a diagonal. Cure the shape, not the shading: give both ends of the strip the same corner and let it go under the skin round; columns do not cross.
- **A diagonal is never a hard edge.** A small twist (25–50°) was larger than the smoothing angle, and a sharp crease ran across the strap: 74 such places on the hull, 56 in the cockpit. Count both halves of a quad as one face: `mates()` in `meshlib.py`.
- **Check every level of every mesh.** LOD0 was clean, while LOD2, the cabin and the wreck held 754 collapsed triangles each. `relax()` kept splitting edges next to a straight border. Any repeated subdivision needs a size limit.
- A neighbour's vertex in the middle of an edge (T-junction) lets light sparkle through: `stitch()` inserts it into the edge.
- **Test for hidden triangles densely and from many directions**: a point every centimetre, 2000 directions. A sparse test removed visible slivers at a collar. Run `solid.py`, `holes.py` and `ubt_check.py` after removing anything.
- Do not choose a grid row to drop by eye: calculate how far the surface moves without each row and drop the one that matters least.
- **The last LOD has less than 300 triangles and one material**: the [PR documentation](https://realitymod.gitlab.io/public/RealityDocs/modding/objects/optimization/cull-and-lod-distances.html) asks for it. The last level of our hull has 289, that of the wreck 298. `thin()` in `meshlib.py` does it: it collapses the edges with the smallest error after the unwrap, so the texture stays shared. Keep legs and wheels out of it (`keep`): next to the hull they are so small that they would go first; a bar of the same area replaces each round wheel. The outline at 250 m moved by 8 %, on the Lynx it is 12.5 %.
- Rotors must touch the body, and boxes must be closed on all sides: a hub without a top could be seen through from above.
- Everything mounted separately (weapon racks) needs a far LOD too: 90 triangles from 250 m.
- Before removing a level find out who else builds it: levels 2–4 also make the collision.
- Take the triangle counts for the README from `lods.py`, not from the old text.

## Collision
- After every change of the shape run `colfit.py`: 95 % of the bullet collision lies within 5 cm of the visible surface.
- An open door is open for bullets too, but shut for soldiers, as on PR's UH-60, UH-1N and Mi-8AMTSh. Ours had an invisible wall in the doorway until version 30. On the armed versions the collision of their own door panel closes it.
- The layers for vehicles and soldiers are simple: one box a side for the weapon racks (24 triangles instead of 1000–2000), `thin(c1, 150)` for the hull.
- **Build neighbouring collision parts with the same edge, stitch them (`stitch()`), then thin them.** Without the stitches a corner slides along a foreign edge while the layer is thinned: ours had a slit of 386 cm² beside the canopy. The picture `6_collision.png` showed it, twice; now `colfit.py` looks for inner sides that can be seen from outside, from 60 directions.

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
- **A build ends with a verdict in one line.** `uvself.py` did say "6 pieces cover themselves", but the line got lost among five hundred. `all.sh` now ends with `ALL 16 CHECKS CLEAN`, or with a list of the checks that are not clean and an error code.
- **Look from inside too, from the seats of the crew.** After its walk outside `slits.py` looks from 72 positions of the pilots' heads and 30 of the passengers' and searches for backs of faces: open ends of pipes, single sheets. The eye keeps 12 cm from any surface, or it stands inside a cushion.
- **In stretched parts every corner has its own offset.** A leg of the gear stretches between the hull and the wheel. By the first corner of a triangle the check saw legs in the middle of the cabin.
- An old log looks like a new one: check the time of the file. Never run two builds at once.
- Eight clean checks do not mean that it looks right. `tour.py` and the photos have the last word.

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
