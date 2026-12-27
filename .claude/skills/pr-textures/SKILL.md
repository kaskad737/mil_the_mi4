---
name: pr-textures
description: Textures for Project Reality (BF2) vehicles to PR team guidelines - sizes and DDS formats, materials and techniques, glass, UV layout and texel density, camouflage schemes, rivets and panel lines, weathering. Use when painting or repainting a vehicle, choosing texture sizes, improving UV use, adding rivets, or when glass, shine or paint looks wrong in game.
---

# Vehicle textures

## PR guideline, unless specified otherwise
| Map | Size | Format | Content |
|---|---|---|---|
| `<name>_c.dds` | 2048×2048 | DXT1 | outside colour of opaque parts, no alpha |
| `<name>_b.dds` | 512×512 | DXT5 | normals in RGB, **specular in alpha** |
| glass `_c.dds` | small, separate | DXT5 | colour, opacity in alpha |

- Leave the material technique **empty** for opaque parts: the game then reads specular from the `_b` alpha. With `ColorMapGloss` it reads it from the `_c` alpha instead, and `_c` must then be DXT5. Do not mix the two schemes.
- The eye notices detail in colour more than in normals, so a small `_b` saves memory. Many PR vehicles use 1024×1024 for `_b`.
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
- Study a good PR sheet first (we used the Z-9).
- Make each row of a chart as wide as it is on the machine, so nose and tail taper and the texture does not stretch (`bend` in `meshlib.py`).
- Pack by real outline, putting small parts into window cut-outs. Aim for 85 % fill or more; our example has 90 %.
- Mirrored parts may share a chart, but then both sides get the same paint. Keep hull sides unique if camouflage is asymmetric.
- Parts seen only on distant LODs get low density.
- An added raised part can reuse the UV of the skin below: paint lines up and costs no space. Its steep walls and end faces collapse to a line there and show wood-like streaks: give them their own small chart with plain dark paint.
- Example density outside: 195 px per metre. Check with `uvmap.py`.

## Colour scheme
Collect photos of several real machines before painting. A photo of one airframe can mislead; the system shared by many is what looks right.
- Camouflage goes on the skin: hull, boom, fin, intakes.
- The pale underside colour goes only on the lower hull, belly pod, lower boom and lower stabiliser. Keep it muted: a saturated blue looked wrong in game.
- Blades, hub, tail rotor and front struts are mechanical parts: greys, light or dark. Do not paint them in camouflage or belly colour.
- Camouflage edges are broken and irregular, with a different pattern per side and separate small patches. Even parallel bands look artificial.
- Where a shared chart meets unique skin, lead the pattern of the second side into the shared one, or a colour step shows at the seam.
- Leave out national emblems and numbers that do not belong to the faction.

## Rivets, seams, wear
- Rivets are texture, not polygons, as on PR's UH-1: a light dot with a shadow in `_c` and a bump in `_b`.
- Rows only along panel joints, frames, hatches, windows and the door, about 60 mm apart. Extra rows between joints looked overdone.
- `rivets.py`: a row is the zero line of a field on the skin; dots are spaced evenly in metres, never fall into openings and do not clump.
- At 512×512, seams and rivets nearly vanish from `_b`. Bake fine relief into colour too: lighter top edges, darker lower ones.
- Vary panel tone by a few percent, then add seams, streaks, mud below, soot behind the exhaust, and a few chips. Keep chips and mud small.
- Do not calculate hull shadow on parts with their own coordinates (rotors): the hub turns black.

## Check
- Build the preview from the finished `.dds` files, with real alpha and bilinear normals. A preview with flat colours hides broken glass and wrong UV.
- Look from below too: that is how a flying helicopter is seen.
- Compare with the photos from the same angles, then judge brightness in game. A software render is not the engine.
