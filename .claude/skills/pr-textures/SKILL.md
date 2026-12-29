---
name: pr-textures
description: Textures for Project Reality (BF2) vehicles to PR team guidelines - sizes and DDS formats, materials and techniques, glass, UV layout and texel density, camouflage schemes, rivets and panel lines, weathering. Use when painting or repainting a vehicle, choosing texture sizes, improving UV use, adding rivets, or when glass, shine or paint looks wrong in game.
---

# Vehicle textures

## PR guideline, unless specified otherwise
| Map | Size | Format | Content |
|---|---|---|---|
| `<name>_c.dds` | 2048×2048 | DXT1 | outside colour of opaque parts, no alpha |
| `<name>_b.dds` | 1024×1024 (512 for small parts) | DXT5 | normals in RGB, **specular in alpha** |
| glass `_c.dds` | small, separate | DXT5 | colour, opacity in alpha |

- Leave the material technique **empty** for opaque parts: the game then reads specular from the `_b` alpha. With `ColorMapGloss` it reads it from the `_c` alpha instead, and `_c` must then be DXT5. Do not mix the two schemes.
- The eye notices detail in colour more than in normals, so a small `_b` saves memory. 1024×1024 is the usual size among PR aircraft (53 files, against 19 at 512). Take it when relief is baked from a detailed mesh, see `hipoly.py`.
- Powers of two only, always with mipmaps.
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
- Measure stretch. Aim for under 5 % of the area stretched more than 1.5 times: Lynx 5 %, Z-9 4 %, our example 26 % before recutting and 2 % after (`unwrap.py`).
- Make each row of a chart as wide as it is on the machine, so nose and tail taper and the texture does not stretch (`bend` in `meshlib.py`).
- Leave at least 3 px between charts on the finished texture, better more, because the game shrinks textures: https://realitymod.gitlab.io/public/RealityDocs/modding/texturing/bleeding.html . We use 6 px at 2048 (`GAP`), and `uvmap.py` measures the smallest gap.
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
- Compare the colour on both sides of each cut.

## Colour scheme
Collect photos of several real machines before painting. A photo of one airframe can mislead; the system shared by many is what looks right.
- Camouflage goes on the skin: hull, boom, fin, intakes.
- The pale underside colour goes only on the lower hull, belly pod, lower boom and lower stabiliser. Keep it muted: a saturated blue looked wrong in game.
- Blades, hub, tail rotor and front struts are mechanical parts: greys, light or dark. Do not paint them in camouflage or belly colour.
- Camouflage edges are broken and irregular, with a different pattern per side and separate small patches. Even parallel bands look artificial.
- Where a shared chart meets unique skin, lead the pattern of the second side into the shared one, or a colour step shows at the seam.
- Leave out national emblems and numbers that do not belong to the faction.

### A second paint for the same mesh
- Bake every paint in ONE run from one UV layout (`bake` in `tools/bake.py`). A separate run may pack the charts differently, and the paint lands in patches.
- Keep one normal map and share the cockpit, cabin, rotor and glass textures; only the colour sheets differ.
- Repaint everything that carries the hull colour: gondola, landing gear, air intakes, racks, the closed door. Look at every version, not only the transport.
- Check markings against the new base colour: red and black are lost on dark green, white stays readable.

## Rivets, seams, wear
- Rivets are texture, not polygons, as on PR's UH-1: a light dot with a shadow in `_c` and a bump in `_b`.
- Rows only along panel joints, frames, hatches, windows and the door, about 60 mm apart. Extra rows between joints looked overdone.
- `rivets.py`: a row is the zero line of a field on the skin; dots are spaced evenly in metres, never fall into openings and do not clump.
- At 512×512, seams and rivets nearly vanish from `_b`. Bake fine relief into colour too: lighter top edges, darker lower ones.
- Vary panel tone by a few percent, then add seams, streaks, mud below, soot behind the exhaust, and a few chips. Keep chips and mud small. In the cockpit do not chip walls, frames or padding down to yellow primer: at close range it looks like dirt.
- Do not calculate hull shadow on parts with their own coordinates (rotors): the hub turns black.

## Baking
From [EL4CTEO/blender-skills](https://github.com/EL4CTEO/blender-skills) (MIT), kept to what applies without Blender. Originals: `blender-retopology-uv`, `blender-texture-baking`.
- Pair up the source of the relief with its own surface only. In tight assemblies rays hit the neighbour: bake one part at a time.
- All dents look raised: check the green channel first, then the geometry.
- Look at the baked images themselves, at flat areas and at edges. A file that is not empty can still be a blank bake.
- Clean up close but seams from afar: too little padding for the smaller mip levels.
- Try a small part at low resolution before the full bake.

## Check
- Build the preview from the finished `.dds` files, with real alpha and bilinear normals. A preview with flat colours hides broken glass and wrong UV.
- Look from below too: that is how a flying helicopter is seen.
- Compare with the photos from the same angles, then judge brightness in game. A software render is not the engine.
