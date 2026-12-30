---
name: pr-textures
description: Textures for Project Reality (BF2) vehicles to PR team guidelines - sizes and DDS formats, materials and techniques, glass, UV layout and texel density, camouflage schemes, rivets and panel lines, weathering. Use when painting or repainting a vehicle, choosing texture sizes, improving UV use, adding rivets, or when glass, shine or paint looks wrong in game.
---

# Vehicle textures

Rules, sizes and formats are here. The defects that were seen on the Mi-4 and how each was cured are in [`lessons.md`](lessons.md): read it before laying out or painting a sheet.

## PR guideline, unless specified otherwise
| Map | Size | Format | Content |
|---|---|---|---|
| `<name>_c.dds` | 2048×2048 | DXT1 | outside colour of opaque parts, no alpha |
| `<name>_b.dds` | 1024×1024 (512 for small parts) | DXT5 | normals in RGB, **specular in alpha** |
| glass `_c.dds` | small, separate | DXT5 | colour, opacity in alpha |

- Leave the material technique **empty** for opaque parts: the game then reads specular from the `_b` alpha. With `ColorMapGloss` it reads it from the `_c` alpha instead, and `_c` must then be DXT5. Do not mix the two schemes.
- The eye notices detail in colour more than in normals, so a small `_b` saves memory. 1024×1024 is the usual size among PR aircraft (53 files, against 19 at 512). Take it when relief is baked from a detailed mesh, see `hipoly.py`.
- Powers of two only, always with mipmaps.
- **DXT1 turns dark greys green and pink.** An ordinary encoder takes the two end colours from the brightest and darkest pixel of a block. One that searches for the best pair removes the stains without a larger format: `dxt()` in `meshlib.py`.
- A white specular alpha makes the vehicle a mirror. Keep paint low, chrome and glass high.
- Material order of maps: `_c`, `_b`, `Common\Textures\SpecularLUT_pow36.dds`; the wreck adds `prwreck_w.dds`.
- Our example's cockpit uses `ColormapGlossNoHemiLight` with one DXT5 `_c`, like `mec_the_mi17`.

## Transparency
- `Alpha`: smooth opacity from the `_c` alpha. `AlphaEnvMap`: the same plus reflections, for windows. `Alpha_Test`: fully visible or fully invisible, for mesh and netting.
- Keep glass on its own small texture, or the whole main sheet pays for an alpha channel.
- PR glass sheets are atlases: map to your own glass texture, not to the whole atlas.
- Details: https://realitymod.gitlab.io/public/RealityDocs/modding/texturing/transparency.html and https://realitymod.gitlab.io/public/RealityDocs/modding/texturing/texture-formats.html

## UV layout
- Study good PR sheets first. Draw the UV of LOD 0 over the texture straight from the archive. The best examples are the Lynx and the Z-9:
  - `gb_the_lynx`: straight sides, separate belly and top, little stretch;
  - `ch_the_z9b`: about 90 % of the sheet is used and little is stretched (4 % of the area);
  - `ru_the_mi8amtsh`: both sides are large silhouettes with their own paint, small parts fill the space between; same formats as recommended above;
  - `mec_the_mi17`: one side on the sheet, which saves space but repeats side markings.
- Cut a hull into straight sides, belly and top. Never run one chart to a pointed end: it collapses into needles. Open every round or tapering end like a flower: an uncut disc and about 8 wide petals, the very tip a polygon.
- Keep the cut lines in every LOD and the wreck, since all of them use the same charts.
- **Lay a sheet out once, then paint, then write the meshes.** In version 30 a coarse LOD added after painting changed the packing, and the armed versions were written with the new layout over the old picture: the door window got a black and white rim, half of each hinge was black. Seven checks passed. Now `pack()` refuses to move charts that are already painted, and `uvmatch.py` looks every triangle of the finished files up on the texture: the painter stores for each pixel the point of the machine it was painted for.
- **A chart holds the whole part.** The outer rim of a window or hood opening easily falls outside its frame and is then painted with the neighbour's colour.
- **Long bars lie in rows, one face under another.** Forced into square charts, 47 % of the area of our weapon racks was stretched; in rows it is 3 %.
- Leave the same gap between the faces of ONE part as between charts (`FREE` in `prims.py`): a box unfolded edge to edge bleeds its light top into its dark side.
- Parts with screws and thin straps need two to three times the density of the skin, or the screws run together into stripes.
- Two parts of different shape never share a chart, not even under one name.
- Measure stretch, on every sheet and not only on the hull. Aim for under 5 % of the area stretched more than 1.5 times: Lynx 5 %, Z-9 4 %, our example 26 % before recutting and 2 % after (`unwrap.py`).
- Make each row of a chart as wide as it is on the machine, so nose and tail taper and the texture does not stretch (`bend` in `meshlib.py`).
- Left and right twins that lie on each other on purpose are not "too close": leave them out when you measure gaps.
- Leave at least 3 px between charts on the finished texture, better more, because the game shrinks textures: https://realitymod.gitlab.io/public/RealityDocs/modding/texturing/bleeding.html . We ask for 6 px at 2048 (`GAP`); `uvmap.py` measures what came out: 5 px outside, 4 px in the cabin, 6 px in the cockpit and on the racks. Put the measured number into documents, not the one you asked for.
- Continue the paint past chart edges (`dilate`). Weld charts of the same material; do not weld different ones, such as glass and metal.
- Pack by real outline, putting small parts into window cut-outs. Our example fills 81 % with 6 px gaps and petals; tighter packing is possible, but costs gap or adds stretch.
- Mirrored parts may share a chart, but then both sides get the same paint. Keep hull sides unique if camouflage is asymmetric.
- Parts seen only on distant LODs get low density.
- An added raised part can reuse the UV of the skin below: paint lines up and costs no space. Its steep walls and end faces collapse to a line there and show wood-like streaks: give them their own small chart with plain dark paint.
- Example density outside: 185 px per metre. Check with `uvmap.py`.
- A good average hides a collapsed chart: look at the lowest 5 % of the area and at edges where the two sides differ more than 1.6 times in sharpness. `shade.py` prints both.

## Hiding the cuts
- Dashed lines along cuts came from texels of distant LODs lying inside the hull next to the edge: texture filtering mixed them in. Beside a cut, repeat the nearest LOD 0 texel (`beside` in `paint.py`).
- Shade the gaps between petals with the nearest LOD's lighting, or dark lines appear.
- Leave out rivets that a cut would split.
- **Level the shade across a cut** (`cuts()` finds the pixel pairs, `level()` pulls both sides to one value). Ambient shade is blurred inside each chart, so at its edge the mean comes from one side only and leaves a step.
- Fields of the paint (masks, joints, fades) go on past the edge of a chart. A field that stops at the edge leaves a light or dark hairline.
- Shade under a covering part comes from the nearest open pixel (`uncover()`). Left black, a sliver of it shows as a dotted line along the part.
- Compare the colour on both sides of each cut.

## Colour scheme
Collect photos of several real machines before painting. A photo of one airframe can mislead; the system shared by many is what looks right.
- Camouflage goes on the skin: hull, boom, fin, intakes.
- The pale underside colour goes only on the lower hull, belly pod, lower boom and lower stabiliser. Keep it muted: a saturated blue looked wrong in game.
- Blades, hub, tail rotor and front struts are mechanical parts: greys, light or dark. Do not paint them in camouflage or belly colour.
- Camouflage edges are broken and irregular, with a different pattern per side and separate small patches. Even parallel bands look artificial.
- Where a shared chart meets unique skin, lead the pattern of the second side into the shared one, or a colour step shows at the seam.
- Leave out national emblems and numbers that do not belong to the faction.
- The fitting at the end of a hose or cable has the colour of the part it enters, not of the hose.
- A soft border between two colours needs the same width everywhere: divide the field by its slope on the skin. Otherwise the edge is sharp on the side and smeared on the belly.

### A second paint for the same mesh
- Bake every paint in ONE run from one UV layout (`bake` in `tools/bake.py`). A separate run may pack the charts differently, and the paint lands in patches.
- Keep one normal map and share the cockpit, cabin, rotor and glass textures; only the colour sheets differ.
- Repaint everything that carries the hull colour: gondola, landing gear, air intakes, racks, the closed door. Look at every version, not only the transport.
- Check markings against the new base colour: red and black are lost on dark green, white stays readable.

## Rivets, seams, wear
- Rivets are texture, not polygons, as on PR's UH-1: a light dot with a shadow in `_c` and a bump in `_b`.
- Rows only along panel joints, frames, hatches, windows and the door, about 60 mm apart. Extra rows between joints looked overdone.
- **A joint runs along a real edge of the geometry and ends only at another joint.** Hull, roof and door take their joints from ONE list (`zs`, `belt()`, `rail()`), or the lines miss each other by a few centimetres exactly where two parts meet. This is what the eye catches first.
- **Distances are measured along the skin.** On a steep stern a seam 7 mm wide along z becomes a smear, and rivets crowd.
- Straps over the posts of the glazing carry one row of screws along their middle (`screws()`). Windows in rubber seals have no rivets around them.
- `rivets.py`: a row is the zero line of a field on the skin; dots are spaced evenly in metres, never fall into openings and do not clump.
- At 512×512, seams and rivets nearly vanish from `_b`. Bake fine relief into colour too: lighter top edges, darker lower ones.
- Vary panel tone by a few percent, then add seams, streaks, mud below, soot behind the exhaust, and a few chips. Keep chips and mud small: tiny light chips spread evenly read as noise, not as wear. In the cockpit do not chip walls, frames or padding down to yellow primer: at close range it looks like dirt.
- Do not calculate hull shadow on parts with their own coordinates (rotors): the hub turns black.
- **Small parts throw a short shade on the skin** (`contact()`, reach 8 cm). The wide ambient shade does not see anything smaller than 5 cm, and brackets, handles and steps look glued on. Sheets that go on into one another throw none.
- A thin lip that looks down bakes to black and reads as a gap. Give it the shade of the sheet beside it, or make it wide and low.
- Louvres and grilles are painted in the direction they have on the photo, with the light from above: dark under each blade, light on its edge.

## Baking
From [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (MIT), kept to what applies without Blender. Originals: `blender-retopology-uv`, `blender-texture-baking`.
- Pair up the source of the relief with its own surface only. In tight assemblies rays hit the neighbour: bake one part at a time.
- All dents look raised: check the green channel first, then the geometry.
- Look at the baked images themselves, at flat areas and at edges. A file that is not empty can still be a blank bake.
- Clean up close but seams from afar: too little padding for the smaller mip levels.
- Try a small part at low resolution before the full bake.

## For the reviewer
- Give the paint in layers as well, so a new scheme can be made without our scripts: paint × shade × relief as three PNG files (`layers()` in `paint.py`, packed by `export.py`). PR asks for `.psd`; three layers replace it.
- Pictures of every sheet: the texture, the unfolded net over it, the net alone with places marked where parts share pixels, a checker on the model and a map of pixels per metre (`uvmap.py`, `sheet.py`). See `pr-model-review`.

## Check
- `uvmatch.py`: do the finished meshes read the pixels painted for them? Run it after every build.
- `uvself.py`: does a piece of the layout cover itself? A face pulled across a fold line, or loose faces that were flattened together, tear the paint into wedges. Flatten connected faces only (`parts()` in `unwrap.py`).
- `camo.py`: do small parts have the colour of the skin beside them? Parts of one name share the paint of the first one, so a rail or a window rim on another patch needs a chart of its own (`cap="own"` for the ends of a pipe). A fitting that stands right on the border of two patches is better moved a few centimetres.
- `audit.py`: fill, stretch, gaps and density next to the best PR helicopters, by one ruler.
- Build the preview from the finished `.dds` files, with real alpha and bilinear normals. A preview with flat colours hides broken glass and wrong UV.
- Look from below too: that is how a flying helicopter is seen.
- Compare with the photos from the same angles, then judge brightness in game. A software render is not the engine.
