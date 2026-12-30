# Mi-4: model sheet

Numbers and pictures for whoever reviews the model. All of it is counted in the finished game files by [`tools/sheet.py`](tools/sheet.py), so it matches what is in `objects/`. Nothing here is a game screenshot. How the helicopter is built, installed and tested is in [README.md](README.md).

## At a glance

|  |  |
|---|---|
| Triangles, hull outside, LOD0 to LOD4 | **16 229 / 10 361 / 4 475 / 1 994 / 290** |
| Whole transport with rotors and gun, LOD0 | 21 399 |
| Pilots' cockpit, a mesh of its own | 12 939 |
| Polygons, hull LOD0 (quads and triangles) | 11 449 |
| Vertices in the file, hull LOD0 | 15 363 |
| Textures of the hull | 2048×2048 colour (DXT1), 1024×1024 normals with gloss in alpha (DXT5) |
| Texture memory, transport | 8.2 MB with mipmaps, everything included |
| Texture density outside | 184 pixels per metre (median) |
| UV of the hull | one sheet, 544 pieces, at least 6 px apart |
| Draw calls, hull | 3 / 3 / 3 / 1 / 1, LOD0 to LOD4 |
| Wreck | 8 312 / 3 100 / 1 370 / 298 |
| Collision: bullets / vehicles / soldiers | 2 104 / 149 / 419 triangles |
| Baked from a detailed mesh | 7 320 triangles: louvres, window rubber, grille ribs, bolt heads |
| Skinned characters, animation files | none |

## What PR asks for and where it is

From the [Guidelines for Community Assets](https://realitymod.gitlab.io/public/RealityDocs/guidelines/community-assets.html) and the [LOD guidelines](https://realitymod.gitlab.io/public/RealityDocs/modding/objects/optimization/cull-and-lod-distances.html).

| PR asks for | Here |
|---|---|
| Wireframe, edged faces and plain views from the side, top and front | [wireframe](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/3_wireframe.png?v=65da1c8f), [edged faces](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/2_edged.png?v=fc454ed5), [plain](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/1_plain.png?v=a1e922eb) |
| Triangle count beside every picture | written in the pictures |
| UV of every object | [outside](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_c_lines.png?v=5ce20565), [cockpit](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_pit_c_lines.png?v=9893a48a), [cabin](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_cockpit_c_lines.png?v=f21ddc17), [racks](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_ahe_mi4_racks_c_lines.png?v=463d17cb), [missile](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/ru_at_9m17m_c_lines.png?v=4990d725) |
| Few texture sheets, UV space used | the hull has one 2048 sheet |
| At least 3 px between UV pieces | 4 px or more between parts, 3 px or more between the faces of one part |
| Last LOD under 300 triangles, with one material | hull 290, wreck 298 |
| Simple collision for vehicles and soldiers | 149 and 419 triangles |
| The shape of the real machine | drawn from about 60 photos of preserved machines; [sizes below](#size) |
| Layered source of the textures (`.psd`) | no `.psd`; paint, shade and relief are separate PNG layers in [`source`](source) |
| Source file of 3ds Max | none, the model is a Python script; every mesh is in [`source`](source) as OBJ |

## Pictures

Every picture carries its own triangle count. Plain faces show smoothing errors, edged faces and the wireframe show mesh errors.

| | |
|---|---|
| [![Plain](preview/sheet/1_plain.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/1_plain.png?v=a1e922eb) Plain, the normals of the model | [![Edged faces](preview/sheet/2_edged.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/2_edged.png?v=fc454ed5) Edged faces |
| [![Wireframe](preview/sheet/3_wireframe.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/3_wireframe.png?v=65da1c8f) Wireframe | [![LODs](preview/sheet/4_lods.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/4_lods.png?v=8c7d8dcd) All LODs, and their real size on the screen |
| [![Wreck](preview/sheet/5_wreck.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/5_wreck.png?v=046132e1) Wreck | [![Collision](preview/sheet/6_collision.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/6_collision.png?v=84b65161) Collision meshes |
| [![Checker](preview/sheet/7_checker.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/7_checker.png?v=96fefc84) Checker: stretch and direction of the UV | [![Density](preview/sheet/8_density.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/8_density.png?v=041d5ee3) Texture density |
| [![Seams](preview/sheet/9_seams.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/9_seams.png?v=be9a1f21) Where the UV is cut | [![Moving parts](preview/sheet/10_parts.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/10_parts.png?v=25aba435) Moving parts |
| [![Bake](preview/sheet/11_bake.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/11_bake.png?v=bfda2f4e) Detailed mesh and what is baked from it | [![Textures](preview/sheet/12_textures.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/12_textures.png?v=175b873e) Texture sheets |
| [![Missile](preview/sheet/13_missile.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/sheet/13_missile.png?v=1ad28440) The missile, all its LODs | |

More: [wireframes in large size](preview/wireframe), [UV layouts](preview/uv), [all versions](preview/types), [cockpit](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/5_cockpit.png?v=7651aa08), [details](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/6_details.png?v=e439adf6).

## Triangles

| Part | LOD0 | LOD1 | LOD2 | LOD3 | LOD4 |
|---|---:|---:|---:|---:|---:|
| Hull, outside | 16 229 | 10 361 | 4 475 | 1 994 | 290 |
| Main rotor, standing | 3 052 | 696 | 217 | 42 |  |
| Main rotor, spinning | 2 748 | 488 | 105 | 26 |  |
| Tail rotor, standing | 570 | 152 | 44 |  |  |
| Tail rotor, spinning | 474 | 104 | 36 |  |  |
| Gondola gun | 1 548 | 575 | 222 |  |  |
| Racks and shut door, S-5 | 3 664 | 1 220 | 338 | 90 |  |
| Racks and shut door, 9M17 and mixed, with the sight | 4 620 | 1 272 | 338 | 90 |  |
| Racks and shut door, April Fools | 4 384 | 2 112 | 378 | 140 |  |
| Missile 9M17M | 517 | 106 | 40 | 20 |  |
| Pilots' cockpit | 12 939 |  |  |  |  |
| Cabin, from the passenger seats | 3 451 |  |  |  |  |
| Wreck | 8 312 | 3 100 | 1 370 | 298 |  |

Metres from which each LOD is shown:

| Part | LOD0 | LOD1 | LOD2 | LOD3 | LOD4 |
|---|---:|---:|---:|---:|---:|
| Hull | 0 | 30 | 60 | 120 | 250 |
| Main rotor | 0 | 25 | 50 | 200 |  |
| Tail rotor | 0 | 15 | 40 |  |  |
| Gondola gun | 0 | 20 | 45 |  |  |
| CAS racks | 0 | 35 | 130 | 250 |  |
| Missile 9M17M | 0 | 25 | 60 | 130 |  |
| Wreck | 0 | 50 | 100 | 200 |  |

Whole aircraft, with rotors, gun, racks and weapons. The Vietnamese versions have the same counts.

| Version | Armament | LOD0 | LOD1 |
|---|---|---:|---:|
| `mil_the_mi4` | transport | 21 399 | 11 784 |
| `mil_ahe_mi4_s5` | 4 rocket pods | 26 751 | 14 108 |
| `mil_ahe_mi4_9m17` | 4 missiles | 28 087 | 13 480 |
| `mil_ahe_mi4_mixed` | 2 pods, 2 missiles | 27 897 | 13 820 |
| `mil_ahe_mi4_aprilfools` | 40 pods | 42 663 | 24 936 |

Closest LOD of each part, as other programs count it:

| Part | Triangles | Polygons | Vertices | Draw calls |
|---|---:|---:|---:|---:|
| Hull, outside | 16 229 | 11 449 | 15 363 | 3 |
| Main rotor, standing | 3 052 | 1 990 | 3 564 | 1 |
| Main rotor, spinning | 2 748 | 1 758 | 3 194 | 2 |
| Tail rotor, standing | 570 | 399 | 568 | 1 |
| Tail rotor, spinning | 474 | 306 | 468 | 2 |
| Gondola gun | 1 548 | 979 | 2 818 | 2 |
| Racks and shut door, S-5 | 3 664 | 2 580 | 5 713 | 2 |
| Racks and shut door, 9M17 and mixed, with the sight | 4 620 | 3 243 | 7 083 | 2 |
| Racks and shut door, April Fools | 4 384 | 2 756 | 7 717 | 2 |
| Missile 9M17M | 517 | 320 | 578 | 1 |
| Pilots' cockpit | 12 939 | 8 971 | 13 121 | 4 |
| Cabin, from the passenger seats | 3 451 | 2 487 | 3 135 | 3 |
| Wreck | 8 312 | 8 044 | 7 528 | 2 |

A polygon is a quad or a single triangle: two triangles in one plane with a common longest side count as one quad. Vertices are those in the file, where UV cuts and hard edges double them.

## Textures

| File | Holds | Size | Format | Mipmaps | KB |
|---|---|---:|---:|---:|---:|
| `mil_ahe_mi4_racks_b.dds` | CAS racks: normals, gloss in alpha | 512×512 | DXT5 | 10 | 341 |
| `mil_ahe_mi4_racks_c.dds` | CAS racks, sight and shut door: colour | 512×512 | DXT1 | 10 | 170 |
| `mil_the_mi4_b.dds` | hull: normals in RGB, gloss in alpha | 1024×1024 | DXT5 | 11 | 1365 |
| `mil_the_mi4_c.dds` | hull, rotors, legs: colour with baked shade | 2048×2048 | DXT1 | 12 | 2730 |
| `mil_the_mi4_cockpit_c.dds` | cabin and what is seen of the cockpit from outside: colour, gloss in alpha | 1024×1024 | DXT5 | 11 | 1365 |
| `mil_the_mi4_glass_c.dds` | glass: opacity in alpha | 128×128 | DXT5 | 8 | 21 |
| `mil_the_mi4_pit_c.dds` | pilots' cockpit: colour, gloss in alpha | 2048×1024 | DXT5 | 12 | 2730 |
| `mil_the_mi4_rotor_c.dds` | discs of the spinning rotors: opacity in alpha | 512×256 | DXT5 | 10 | 170 |
| `nva_ahe_mi4_racks_c.dds` | Vietnamese paint of the racks, same UV | 512×512 | DXT1 | 10 | 170 |
| `nva_the_mi4_c.dds` | Vietnamese paint of the hull, same UV | 2048×2048 | DXT1 | 12 | 2730 |
| `ru_at_9m17m_b.dds` | missile: normals, gloss in alpha | 512×256 | DXT5 | 10 | 170 |
| `ru_at_9m17m_c.dds` | missile: colour | 512×256 | DXT1 | 10 | 85 |

The transport uses 8.2 MB, the CAS versions add 0.8 MB, the Vietnamese paint 2.8 MB. The gun uses the stock `berezin` textures of PR. All sheets are powers of two with full mipmaps. There is no thermal texture: no hull of a PR helicopter has one either.

## UV

| Sheet | Pieces | Filled | Used twice | Mirrored | Stretched over 1.5× | px per metre: lowest 5 % | median | highest 5 % |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Outside | 544 | 70 % | 16 % | 14 % | 1.9 % | 110 | 184 | 234 |
| Pilots' cockpit | 539 | 82 % | 18 % | 43 % | 3.5 % | 168 | 269 | 510 |
| Cabin | 82 | 52 % | 1 % | 44 % | 0.3 % | 85 | 127 | 129 |
| CAS racks | 725 | 53 % | 59 % | 48 % | 4.0 % | 64 | 170 | 213 |
| Missile | 36 | 69 % | 41 % | 30 % | 2.9 % | 359 | 366 | 393 |

- One UV channel. Pieces of different parts are at least 6 px apart outside, 6 in the pilots' cockpit, 4 in the cabin, 6 on the racks and 6 on the missile; faces of one part at least 3 px. Closer are only strips of one unrolled pipe or strap, where a strip that nobody sees was cut out between them: the paint runs on there, so nothing can bleed. PR asks for 3 ([Texture Bleeding](https://realitymod.gitlab.io/public/RealityDocs/modding/texturing/bleeding.html)). `tools/uvmap.py` measures it in the finished files.
- "Filled" counts the closest LOD only. The rest of the outside sheet belongs to the rotors, distant LODs and the wreck.
- "Used twice" are small parts that come in pairs (wheels, struts, bolts). The two sides of the hull have UV of their own, so numbers and wear can differ.
- All LODs and the wreck share one layout.

| | |
|---|---|
| [![Outside](preview/uv/mil_the_mi4_c_lines.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_c_lines.png?v=5ce20565) Outside | [![Racks](preview/uv/mil_ahe_mi4_racks_c_lines.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_ahe_mi4_racks_c_lines.png?v=463d17cb) CAS racks and door |
| [![Cockpit](preview/uv/mil_the_mi4_pit_c_lines.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_pit_c_lines.png?v=9893a48a) Pilots' cockpit | [![Cabin](preview/uv/mil_the_mi4_cockpit_c_lines.png)](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_cockpit_c_lines.png?v=f21ddc17) Cabin |

The same over the textures: [outside](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_c_uv.png?v=f6fa8259), [cockpit](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_pit_c_uv.png?v=f11bf348), [cabin](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_the_mi4_cockpit_c_uv.png?v=a1dead02), [racks](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/mil_ahe_mi4_racks_c_uv.png?v=afbfdca6), [missile](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/ru_at_9m17m_c_uv.png?v=219e2c76). The layout of the missile: [lines](https://raw.githubusercontent.com/kaskad737/mil_the_mi4/master/preview/uv/ru_at_9m17m_c_lines.png?v=4990d725).

## Materials

| Mesh | Materials |
|---|---|
| Hull, LOD0 to LOD2 | `mil_the_mi4_c` (default), `mil_the_mi4_cockpit_c` (ColormapGlossNoHemiLight), `mil_the_mi4_glass_c` (AlphaEnvMap, blended) |
| Hull, LOD3 and LOD4 | `mil_the_mi4_c` (default) |
| Pilots' cockpit | `mil_the_mi4_c` (default), `mil_the_mi4_cockpit_c` (ColormapGlossNoHemiLight), `mil_the_mi4_pit_c` (ColormapGlossNoHemiLight), `mil_the_mi4_glass_c` (AlphaEnvMap, blended) |
| Cabin | `mil_the_mi4_c` (default), `mil_the_mi4_cockpit_c` (ColormapGlossNoHemiLight), `mil_the_mi4_glass_c` (AlphaEnvMap, blended) |
| Wreck, LOD0 | `mil_the_mi4_c` (default), `mil_the_mi4_cockpit_c` (default), with the stock `prwreck_w` |

All use `BundledMesh.fx`.

## Collision

| Mesh | Bullets (col0) | Vehicles (col1) | Soldiers (col2) |
|---|---:|---:|---:|
| Hull | 2 104 | 149 | 419 |
| Each wheel | 80 | 1 | 0 |
| Main rotor | 152 | 0 | 152 |
| Racks, S-5, 9M17 and mixed | 338 | 24 | 24 |
| Racks, April Fools | 378 | 24 | 24 |
| Wreck | 1 960 | 149 | 419 |

Materials: 0 `col_heli_normal`, 1 `col_heli_engine`, 2 `col_heli_flaps`, 3 `col_heli_glass`, 4 `col_heli_rubber`, 5 `col_wreck`. The doorway of the transport is open for bullets and shut for soldiers. PR helicopters have a median of 4 143 / 92 / 180. Each wheel touches the ground with one small triangle (col1), like the wheels and skids of PR helicopters (Chinook: 224 / 1).

## Size

|  | Model | Real Mi-4 |
|---|---:|---:|
| Length with turning rotors | 25.00 m | 25.02 m |
| Main rotor | 21.0 m | 21.0 m |
| Tail rotor | 3.6 m | 3.6 m |
| Fuselage | 16.75 m | 16.79 m |
| Track of the main wheels | 3.76 m | 3.82 m |

One unit is one metre. Y points up, Z forward, the origin lies on the axis of the main rotor.

## Moving parts

| Part of the mesh | What | How it moves | Pivot x / y / z |
|---|---|---|---|
| 0 | Hull | fixed | 0 / 0 / 0 |
| 1 | Left main wheel, piston, axle | spring | -1.88 / -1.54 / -1.31 |
| 2 | Right main wheel, piston, axle | spring | 1.88 / -1.54 / -1.31 |
| 3 | Left nose wheel, fork | spring, turns with the rudder | -0.77 / -1.66 / 2.70 |
| 4 | Right nose wheel, fork | spring, turns with the rudder | 0.77 / -1.66 / 2.70 |
| 5 | Captain's stick | moves with the controls | -0.47 / 0.51 / 1.58 |
| 6 | Co-pilot's stick | moves with the controls | 0.47 / 0.51 / 1.58 |
| 7 | Blades of the co-pilot's fan | spin | 0.27 / 1.79 / 1.59 |

The braces and the hose of each leg are skinned between the hull and the wheel, so they stretch when the leg moves. Both rotors are objects of their own.

## Source

The model is written in Python: [`tools/model.py`](tools/model.py) (shape), [`tools/pit.py`](tools/pit.py) (cockpit), [`tools/paint.py`](tools/paint.py) (textures). There is no `.max` or layered `.psd` file. For a look in 3ds Max or Blender, [`source/mil_the_mi4_obj.zip`](source) has every LOD, the cockpit, wreck, collision meshes and the detailed mesh as OBJ, with the textures as PNG. The colour of the hull is also there in layers (paint, shade, relief), so it can be repainted in Photoshop or GIMP. [`tools/export.py`](tools/export.py) makes the archive and compares it with the game files.
