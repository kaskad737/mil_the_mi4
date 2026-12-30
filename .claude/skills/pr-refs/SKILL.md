---
name: pr-refs
description: References for a Project Reality (BF2) model - where to find photos, drawings and sizes of the real vehicle or weapon, how to pick the right modification, how to take sizes and angles from photos, and what to copy from the files of PR itself. Use before starting any new model and before every new part, when a shape or an angle is in doubt, or when asked how something really looks.
---

# References: find, choose, measure

Every large rework of the Mi-4 began the same way: a part had been made from memory. One windshield post instead of two, a gondola twice as deep as the real one, a rotor 22 cm too high, handrails on the wrong side. No check of the mesh sees that. Half an hour with photos is cheaper.

## Order of work
1. **Write down what exactly you look for**: name, modification, year, country. A Mi-4A and a Mi-4AV differ in gondola, door and racks. The 9M17M and 9M17P look alike, the 9M14 is another missile.
2. **Find four views**: side, front, top or bottom, three-quarter. Then close-ups of the assemblies.
3. **Keep them outside the repository** with a file `sources.md`: address, what it shows, which modification, museum or service. Without the address nobody knows a month later what to believe.
4. **Take the sizes** (below) and write a table: value, source, how exact.
5. **Count the features**: panes, posts, windows, ribs, bolts, tubes, and on which side they are.
6. **Build, lay the outline over the photo, compare the assemblies from the same angle.**

## Where to look
| What you need | Where it is found | Note |
|---|---|---|
| a walkaround of the machine | scalemodels.ru, net-maquettes.com, primeportal, museum sites, photos in kit reviews of ipmsusa | the best source for assemblies; a museum machine is often repainted and has no weapons |
| history and modifications | en.wikipedia.org, aviastar.org, 16va.be | compare sizes from two places |
| missiles and launchers | missilery.info, weaponsystems.net, US Army field manuals (clean drawings with sizes) | the manuals say whether bands and fairings count in the diameter |
| a rare vehicle as a whole | Wikimedia Commons: open the page of a file instead of searching over and over | answers 429 to many requests: pause, take one at a time |
| speed, range, time of flight | War Thunder wiki, missilery.info | good for numbers; never take a shape from there, it is someone's model |
| how PR has done it | the archives of PR, see below | a model for budgets, shaders and files, not for the shape |

- Search in the language of the country: "вертолёт Ми-4 обход", "Mi-4 zblízka", "Mi-4 walkaround", "Mi-4 w muzeum".
- A site that refuses a program (403, 401, a check for humans) is not to be tricked: take another source or ask a person for a photo.
- **Do not put other people's photos into the repository or the model archive.** Link to their page. Do not copy text or drawings, take measurements of your own.

## What to believe
1. Photos of a machine in service, of the right modification.
2. A museum machine: the shape is right; paint, guns and aerials are doubtful. The Mi-4 in Vantaa has a net between the gear struts that service machines do not have.
3. A drawing from a magazine: overall sizes, but not angles and not small parts. From a drawing the rotor of the Mi-4 came out 22 cm too high.
4. A kit, a game, a painting: only a hint what to look for.

When sources disagree, write down both and tell the owner which one was chosen. The owner's word comes before a photo, but name the difference once.

**Study the left and the right side separately.** Mirrored photos are common: check the lettering, the door, the tail rotor.

## Taking a size
**One photo, one known length.** Use something measured beside the part and at the same depth: the wheel, the pitch of the portholes, the track of the gear (1.53 m at the front of the Mi-4). Pixels per metre, then the part. The error is 3-5 % when the camera is far and looks straight.

**An angle of view.** A circle seen from the side is an ellipse: the ratio of its axes gives the turn. The short axis of the ellipse shows where a lamp, a pipe or a missile points. That is how the lamp on the cheek of the Mi-4 was found to look about 15 degrees outwards.

**A flat part at an angle** (window, door, side of a rail): four corners of a known rectangle give the perspective; straighten the photo and measure it like a drawing.

**The outline of the whole machine.** `photofit.py`: six or more points that are easy to recognise, and it finds the camera and draws the outline of the model over the photo. Leave the wheels out: the struts are compressed under the weight.

**Corners of the glazing and everything that lies in space.** `camfit.py`: the same points marked on two or more photos give coordinates even when the cameras are unknown. The machine is symmetrical, which doubles the points. Four photos: an error of 1-5 cm.

**Small things** are measured in diameters of the tube beside them or in steps of the rivets, not in metres.

**The place before the part.** If a part does not fit, cuts in or floats, measure what it stands on. The gondola of the Mi-4 did not sit right for thirty versions because the flat step under the nose was missing.

## Angles and movement
- Look for the arcs of the mount, not of the gun: the A-12.7 in the gondola of the Mi-4 has 30 degrees to both sides and 55 down.
- Compare a limit in the game with the real one; more than real only when the owner asks.
- Look at a moving part on two photos in different positions: that shows what it turns around.

## References in the files of PR
- Take 2-3 similar vehicles and one of the same faction. Read triangles per LOD, texture sizes, materials, object tree, seats, cargo and physics from the files, not from memory.
- For helicopters the best references are the Z-9 and the Lynx.

## How to finish
A table at the beginning of the work on a part. Example, the 9M17M missile:

| Size | Value | Source | Exactness |
|---|---|---|---|
| length | 1160 mm | drawing in a US Army manual | exact |
| body over the bands | 148 mm | the same | exact |
| span | 680 mm | the same | exact |
| place of the canards | 0.105-0.218 m from the nose | factory scheme, straightened | 5 mm |
| tracers | on two of the four wings | photo of a Mi-4AV | counted |

In a report separate what was measured, what comes from a description and what is invented. Name the invented parts.
