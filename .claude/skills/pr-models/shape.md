# Shape, joints, distant LODs, collision

Read this when a mesh is built or mended. Where sizes come from is written in `pr-refs`, painting in `pr-textures`, what has broken before in [`mistakes.md`](mistakes.md).

## Surface, silhouette, details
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

## Shape and joints: lessons of the Mi-4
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
- **Compare the clearance and the depth of everything under the belly with two side photos.** The gondola of the Mi-4 was twice too deep for thirty versions and no check saw it: they look for faults of the mesh, not of the shape.
- **Make a flat cut on a round hull with new section angles, not with a boolean** (`under()`, `plain()` in `model.py`): grid, UV cuts and all LODs stay shared. On the UV the cut is a piece of its own (`body@C`) and its edges are sharp.
- **Build the fairing of a lamp that grows out of the skin from points of the skin itself to the rim** (`headlamp()`) and paint it like the skin around it. A lathed body pushed into the skin sticks out like a cup.
- **A strip along a curved wall follows its curve.** A straight strip under the gondola glass sank halfway into the skin and left bits of rivets.
- **A strap along the edge of a roof stands on the real lines of its corners** (`brim()`). Laid along an averaged direction it sank 26 mm in one place and hung 17 mm above in another. Next to the panes the roof is made of flat facets and it is round further in: keep the first row of its grid straight between the corners. Let the ends of the strap dip 3 mm into the skin.
- **A steep face that looks down is black in game** and reads as a gap. Make the lower slope of a strap wide and low: 14 mm wide at a height of 8 mm.
- **Nearly coincident surfaces** look like a torn edge and flicker from afar: push one deeper or move them apart. The depth buffer steps by about 1 mm at 30 m and 4 mm at 60 m; inside a cockpit it does not matter (`flicker.py`).
- Compare a shut door that is a mesh of its own with the hull at every LOD: a coarse hull pokes through it.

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
- **Do not drop a part that is still visible.** The lamp vanished at 60 m although it was ten pixels large there. A coarse copy (seven sides instead of twenty, no rounding) costs 60 triangles and takes the jump away.
- **Draw a coarse circle larger.** A heptagon with the same radius loses 13 % of the area, and a tube gets thinner with the distance. Multiply the radius by `sqrt(2π/n / sin(2π/n))`: the area stays the same.
- **Change the level where the shift is under 2-4 pixels.** On a screen of 1080 lines a pixel is `distance x 0.9 / 1080`. `starter.py` prints the number for every switch.

## Collision
- After every change of the shape run `colfit.py`: 95 % of the bullet collision lies within 5 cm of the visible surface.
- An open door is open for bullets too, but shut for soldiers, as on PR's UH-60, UH-1N and Mi-8AMTSh. Ours had an invisible wall in the doorway until version 30. On the armed versions the collision of their own door panel closes it.
- The layers for vehicles and soldiers are simple: one box a side for the weapon racks (24 triangles instead of 1000–2000), `thin(c1, 150)` for the hull.
- **Build neighbouring collision parts with the same edge, stitch them (`stitch()`), then thin them.** Without the stitches a corner slides along a foreign edge while the layer is thinned: ours had a slit of 386 cm² beside the canopy. The picture `6_collision.png` showed it, twice; now `colfit.py` looks for inner sides that can be seen from outside, from 60 directions.
