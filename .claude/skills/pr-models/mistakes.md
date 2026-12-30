# Mistakes already made

Every row is a real defect that somebody saw on a picture or in the game. Search by the first column: what you see. Add a new mistake on the day it is found.

Sections: [Shape and photos](#shape-and-photos), [Joints, gaps, floating parts](#joints-gaps-floating-parts), [Light and mesh](#light-and-mesh), [UV and paint](#uv-and-paint), [Cockpit, glass, cameras](#cockpit-glass-cameras), [Weapons and HUD](#weapons-and-hud), [LODs, collision, wreck, scripts](#lods-collision-wreck-scripts).

## Shape and photos
| What was seen | Cause | Do this |
|---|---|---|
| Handrails identical on both sides, one sits on a hatch and rivets | mirrored without looking | check photos of each side separately. Mi-4: three rails and a step on the left, where the crew climbs in, two rails over the portholes and no step on the right. Keep painted hatches and louvres clear of rails and seams |
| Struts and pipes in the wrong place | placed from memory or one drawing | enlarge the area on photos from two sides, write down the order front to back, compare your picture from the same angle |
| A box floats under the nose, gondola has windows on its sides | invented, no photo was looked at | one photo of the exact area before every new part; take the scale from a known distance on it (nose legs of the Mi-4: 1.53 m) |
| Doorway with square corners and a rail that never existed | taken from the grid of the hull | round the corners with patches on both walls and a curved reveal (`doorcorners`); see how the real door is hung |
| Gondola hangs twice as deep as the real one, 31 cm above the ground instead of half a metre | it was hung under a round hull, but the real machine has a flat step under the nose 25 cm higher than the belly, and the glass stands in it | if a part does not fit, first measure the shape of the place where it stands: solve the cameras of several photos at once and carry the points over to the model |
| One post in the middle of the face where the real machine has two; slivers and gaps at its foot | the glazing was made from memory and side photos, nobody counted the panes from the front | count them on a front photo, solve the corners with `camfit.py`; build a part on the axis in one piece |
| The rotor stands too high, the boom is too thin | sizes taken from a drawing by eye | outline of the model over a side photo, `photofit.py` |

## Joints, gaps, floating parts
| What was seen | Cause | Do this |
|---|---|---|
| Ragged ends of exhaust and struts | tube without a cap | close ends, dark mouth for exhausts |
| Gap behind the pilot, rotor visible | wall did not reach the roof | `holes.py` plus a picture looking back |
| Wipers, handrails, steps float | points set by eye | seat them on the surface function, check with `stick.py` |
| Gaps at windshield corners | patch did not share vertices with the body | stitch on the same vertices |
| Part of a wall invisible | reversed winding | back faces in `holes.py` must be 0 from seats |
| Rotor arm detached from the hub | 2 cm gap, open ends | run parts into each other, close ends, `solid.py` close-ups |
| Step tubes run through the nose gear brace | the parts were built separately and never compared | `check.py` measures the distance from the step to the nose gear, under 5 cm is an error |
| Black corner in a frame made of tube, faceted tubes | ends of the closed tube did not meet; hard shading on 5–8 sides | join it into a ring, smooth shading (`crease` 130) |
| Gap at the windshield frame seen from the pilots' seats | the skin stands above the frame and the step between them has only an outer side; the check took glass for a wall | give the step an inner side; `holes.py` looks through the glass from every head position |
| Tube fitting on the hull looks like a cube | the tube ends in a straight box | a bolted plate that follows the hull and a hinge at the angle of the tube: two cheeks, pin, sleeve (`plate`, `joint` in `cas.py`) |
| See-through spot in a ball mount | lathe profile open at the back | end the profile at radius 0 |
| Rim of a window in curved skin shows its back | long patch triangles cut deeper than the rim | split inner edges along the surface (`relax()`), leave the border |
| Gaps on LOD1 | two parts built from different section lists | take sections from the same list as that LOD's shell |
| Bench vanished, gap at the door sill | open strip, plate facing down | build thin parts as closed boxes, add them to `SPOTS` |
| A landing leg enters its fairing in a ragged line | a round dome on a sloping side | put the fairing on the axis of the leg, with a flat lower face below the line where the leg leaves the hull |
| A belt or the end of a pipe vanishes when seen from behind | a single sheet, an open end | a closed section (`band()`), `cap=True`; the look from the seats in `slits.py` |
| After a change of the roof pipes and straps end in mid-air | what hung from the ceiling stayed at the old height | go through everything fixed to the part that moved |
| A black needle sticks out of the floor or a wall | a tube runs along a slanting wall, half sunk in it | keep it off by its radius or let it enter at a steep angle |
| A light strip or a dotted line runs along a post, a sill or the edge of a pane | the sheet beside it does not start on the same edge, or the two sheets of a wall were moved apart | the same points for neighbours, both sheets in one plane; `slits.py` |
| Teeth, cut ends and half caps at a joint of pipes | several pipes end at one axis, each with its own cut | a knuckle or an eye thicker than the pipes, their ends inside it |
| A strip of the sill shows through a shut door | versions with an open and with a shut doorway share one hull | sill flush with the skin; the line `through the shut door` of `cas_check.py` |
| A pipe is flat at its bend | the ring is turned along the chord towards the longer neighbour | the ring lies in the plane that halves the angle and is stretched (`tube()`) |
| A white dotted line along a post of the glazing | the inner sheet of the frame is shifted as a whole and leaves a slit of less than a millimetre | shift only the rims of the windows (`panel()`) |
| A tube enters its bracket crookedly, its flat end shows | the axes of tube and socket were worked out separately | one axis for both, the end of the tube inside; a bracket with a foot and a neck instead of a box (`strutfoot`) |
| Steps or a slit where the boom meets the hull | two rings with a different number of corners | the first ring of the neighbour is the points of the hull itself (`boom` in `model.py`) |
| The skin cuts the lens of a lamp or its rim | a round part stands at an angle, and the edge of the circle went under the bulging cheek | keep the whole rim at least 2 cm clear of the skin: test every point of the circle, not its centre. Bring the fairing down to the skin as a part of its own |
| Coloured slivers between rim and lens | rim and lens were built in different axes, so the corners of the polygons do not meet | the same axes and the same number of sides; take the axes `lathe()` uses |
| A hair-thin slit in the corner between wall and floor | two neighbouring sheets took their height from different sections, 0.7 mm apart | compute the height of the shared edge with one function in both sheets |
| A cross bar of a rack hangs beyond the end of its beam | the beam was shortened, the bar stayed; `stick.py` did not look at racks | count the place of a bar from the ends of the beam; put every armed version, at every distance, into the check for floating parts |
| A new part stands in front of a painted hatch | the hatches were checked against an old list of parts | add a new part to `hatches()` and `overlap.py` at once; if the photo fixes its place, move the hatch |
| A box is empty when seen from the other side | faces were left out because "nobody sees them" | boxes have all six faces; drop only what `shade.py` names |

## Light and mesh
| What was seen | Cause | Do this |
|---|---|---|
| Smooth triangle of another tone | different normals at a joint | set the neighbour's normal on the seam |
| Long thin triangles fan out from one corner around a window or on a door | a hole was triangulated from its outline only | turn inner edges to the best smallest angle (`flip()`), it is free and leaves the outline alone; on a large panel add a ring of points around the hole and rows on the curve (`inset()`). Find such places with `slivers.py`, look at `wire.py` pictures, then compare all checks with the previous build |
| The top of a cushion is a bright patch, bezels and knobs show facets | normals were made for every face on its own; the flat end and the rounding do not know each other | smooth along the chain (`corner()`), common normals by area for the end and the rounding (`pad()`) |
| Sharp teeth, a wedge of light or a fold on a smooth part | a twisted quad: the ends of a strip are turned against each other, or columns of the grid cross | straighten the ends; `bent.py` |
| A ball or a rounding looks cut like a gem | its profile is wider than a true ball, the bend passes the smoothing limit | radii of the profile from the sine |
| A lid is inside out, but the test of the volume is content | the volume is summed over the whole body, and the wall outweighs the lid | also count edges where neighbouring faces look to opposite sides: `turned()` in `starter.py` |

## UV and paint
| What was seen | Cause | Do this |
|---|---|---|
| Double frame on a grille | detail in both mesh and paint | what is modelled is not painted again |
| Dark blotches on the hull | painted streaks, oil and soot | in game this reads as dirt: keep the hull paint clean |
| A second paint lands in patches, bits of the flag all over | it was baked in a separate run and the UV layout came out different from the mesh | bake all paints in one run from one layout (`bake` in `bake.py`), then look at a render with the new paint |
| Screws on a narrow strap run together into stripes | one screw is as wide as the strap on the sheet | give a strap with screws twice the density (`dens=2` in `strap`) |
| One version has a black, striped or foreign-coloured part, another version is right | the sheet was laid out again after painting, because a LOD or a part was added | lay out once, then paint, then write the meshes; `uvmatch.py` |
| Paint tears into wedges around a window or a corner | a piece of the UV covers itself along a fold line | send each corner of a face to its own side of the fold; `uvself.py` |
| Faces of a small part lie across each other on the UV | the unwrapper flattened faces together that do not touch | build the part from flat faces (`solid()`); `flat()` flattens connected pieces only; `uvself.py` |
| A coloured dot or strokes in the middle of a cap, a foreign tip on a narrow face | the tip of the piece holds no pixel of its own, or the piece beside it took its margin | `rims()` and `beside()` in `paint.py` |
| White stripes on the side of a console or a box | a pattern of two coordinates fell on a face where one of them is constant | paint it on the front face only (a condition on the normal) |
| The wall of an inset window has another colour than the skin around it | a paint rule looks at the normal of the face | paint it like the skin beside it; `camo.py` |
| Seams and rivets do not match across a joint | the fairing was a separate shell with its own seams | make it part of the skin on shared vertices; neighbouring parts share one list of joints (`zs`, `belt`, `rail`, `lids`), a seam ends only at another seam |
| A dirty strip on the edge of a wing or plate | two edges that touch each other lie on one strip of the UV and share one shade | give neighbouring edges different places on the strip |
| The rounding of a narrow edge turned into a dotted line | its radius is under a pixel and a half | a radius of at least `1.5 / (pixels per metre)` |

## Cockpit, glass, cameras
| What was seen | Cause | Do this |
|---|---|---|
| Portholes opaque | dark disc instead of glass | cut skin and cabin wall, add a reveal, `AlphaEnvMap` glass, separate inward glass for the cabin |
| Sky instead of roof through cockpit glass | outside model has no inner side | add roof lining to outside LOD0 and LOD1 |
| Pilot stick does not move | it was part of the body | own `geometryPart`, origin at the hinge |
| Gunner sees through the body although the seat has the right `cockpitLod` | while aiming, the view comes from the camera inside the weapon; `insrglmg_pkm_stationary` has `gpmg_camera_geom0_lod0` | take another stock weapon with `gpmg_camera_geom0_lod1`; do not reorder the vehicle's LODs for a weapon |
| On F (look up, down, aside) the cockpit vanishes and bits of the cabin show | the shared `pov_camera_*` show geom 0 lod 0, and the cabin was there | keep the pilots' cockpit in lod 0; `check.py` compares the `cockpitLod` of every camera |
| Fan ring cut by a post and glass | placed by eye | measure the clearance of the whole swept circle to frames and glass; keep it out of the forward view and over 33 cm from the face |

## Weapons and HUD
| What was seen | Cause | Do this |
|---|---|---|
| A HUD of another colour or layout is needed | `weaponHud.guiIndex` picks the HUD, the menu files (`menu_server.zip`) draw it | take a free number, add your file in `hud/hudsetup/vehicles/air/` and one line each in `hudsetupvehicles.con`, `hudelementsammobackground.con`, `minimapguiindex.tweak` (`hud.py`). Mount the archive before `menu_server.zip`. Soviet colour `1 0 0 1`, western `0 1 0 1` |
| Bullets miss the reticle | camera placed by eye | find the centre of the reticle in the texture, convert it to a point on the sight glass, put the camera straight behind it; let a script measure the angle to the bore |
| Rack tubes end on porthole rims | ends placed by eye, no photo of the rack | find photos of the armed version, see "Armed versions" |
| Gun sticks out of the glass | placed for a good view | on the Mi-4 the barrel lies at the sill, between the glass and the recess below. Its sight is only 6 cm above the barrel, so a lower gun lets the sill hide the target. Nothing may stand above the barrel, and the pivot sits close to the glass; measure the free view below the aiming point at every angle |
| Parts of the own machine vanish when the gun is turned to its limit | the gunner's eye sits behind the pivot and swings in an arc: down it goes through the belly, sideways through a wall, and the game does not draw back faces | limit the angles (`YAW`, `PITCH` in `conf.py`); `through` in `ubt_check.py` counts back faces on a wide screen with the near plane at 5 and 10 cm |
| Gun belt pokes through the glass when turned | checked only looking straight ahead | test all angles of the turn against the real mesh (`clash()` in `ubt_check.py`) |
| Bullets land under the reticle | the game starts the bullet at the zero point of the gun, not at the muzzle, and a sight above the barrel is not zeroed by itself; parallel bore and sight never meet | `ObjectTemplate.fire.projectileStartPosition x/y/z` = the muzzle in the axes of the gun; raise the gun in the mount with `setRotation 0/-angle/0`, angle = (sight height + bullet drop) / distance (`ZERO`, `drop`, `TILT` in `conf.py`, 200 m); keep the eye level with the reticle; `ubt_check.py` prints the miss at 10-300 m |
| A pod holder hangs above the pod without touching | placed over the narrowing nose | measure the top of the pod along its length, put the hooks on the straight part, check both ends and not just any contact |
| Racks differ between versions with different weapons | the frame was built for each weapon | one static rack: every holder is always there, only the load changes |

## LODs, collision, wreck, scripts
| What was seen | Cause | Do this |
|---|---|---|
| Distant LOD of a rack heavier than the hull's | small holders kept on every LOD | drop them on the last LOD |
| A check runs for many minutes | every point compared with every point | coarse cells first, exact distance only for the closest; run independent checks in parallel |
| The build runs for many minutes | big arrays copied in Python loops; a cache that never hits because charts were listed from a set, in a new order every run | profile first, move only the inner loops to `raster.c`, compare with the old result; sort everything that goes into a cache key |
| A teammate's fix vanished after a build | it was made in a generated `.con`/`.tweak` | port it to the generator, see below |
| Bullets do not pass an open door | the collision was built from a closed side | bullet collision with a doorway, shut for soldiers, as in PR; compare with `colfit.py` |
| Key error in `unwrap.split` | the same point rounds differently in float32 and float64 | bring both sides to float32 |
| Half the wreck missing | an edit cut off a line | after a build compare triangle counts and length of every LOD |
| Wreck in the ground | height without landing gear not considered | match the wreck's bottom with the ground |
| A lamp vanishes with a jump at 60 m | the next level has no such part, and on the screen it is still ten pixels large | whatever is larger than 3 pixels at the switch gets a coarse copy on the next level |
| The tail rotor stands off its fin from 250 m | the last level is thinned automatically, and the check for gaps did not look at it | check thinned levels too; a gap under one pixel at that distance does not count |
| Numbers in the README come from an older build | they were copied by hand | `readme.py` writes them from the reports of the build and stops when a line is not found |
| Nobody reads a find of a check any more | it prints the same "known" lines in every version | find the cause and mend it, or put it on the list of exceptions with a reason: a clean report is empty |
| The check of open edges is silent about a floating part | the part was compared with itself | measure the distance only to OTHER connected pieces (`edges()` in `starter.py`) |
