# Lamplight

A poor room loses its furniture piece by piece, until one lamp stands on the bare floor. Near the end the viewer lies in a child's bed at night: the lamp is
still on, a small dress is sewn, and in the morning there are two.

## Videos in this design

| Video | Kind |
| --- | --- |
| Lillian Gish: the high mark | Quotation Short |

## Inspiration

- **The furniture:** Lillian Gish's mother came home from work one day, and the dealers had taken her furniture.
- **The light:** as a child, Lillian sometimes woke at night, and her mother's light was on. She was sewing something for her girls.

## What it needs

| Tool | What it does here |
| --- | --- |
| `lamp_room` with the view `day` | the furnished room, whose cabinet, chairs and table are taken |
| `lamp_room` with the view `bed` | two eyes open, the lamp is on, the first dress hangs there, then the second in the morning |
| `transcript_quote` | the words over the full screen photo, first and last |
| `footage_mix`, `spotlight_photo`, `film_reel` | full screen photos and films between the two scenes of the room |
| `depth_photo` | the last photo, whose person comes forward before the closing question |

The room is a 3D scene made in Blender by `scripts/lamp-room/room.py`, from models and surfaces that `fetch_assets.py` downloads. Its seven pictures stand in
`assets/lamp-room/`.

## Steps

1. **Find who worked at night, and for whom,** in the child's own words. No source, no such design.
2. **Draw the same room for every picture.** Only the things that the story names change: furniture, cloth, dresses, light.
3. **Test the meaning on stills without words.** Ask somebody who knows nothing of the story what happens in the room.
4. **Keep the room for two moments.** Full screen photos and films tell the rest.

## How it follows the voice

The furniture goes at the word that says it was gone. The eyes open at the first word of the night. The first dress comes at the word that says what is sewn,
and the morning at "night after night".

## Values that worked

- **2.4 seconds** for the furniture to go, one kind after the other.
- **1.9 seconds** for the eyes to open.
- **2.4 seconds** from the night to the morning.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The clock showed one hour in every picture | Each picture has its own hour |
| Nobody knew that the view was from a bed | A blanket over two feet lies at the lower edge |
| Two dresses looked like one dress shown twice | They differ in size and cut, from the same cloth |
| The wall behind the cabinet looked untouched | A patch that the sun never faded shows where it stood |

## Where its files are

- **The design's rules:** [lamplight.md](../agent-context/tastes/quotation/lamplight.md)
- **Example:** [its scenes and tools, on the page of the examples of the design](../agent-context/styles/examples/quotation/tastes/lamplight/README.md)

## Ideas for the next video in it

- A singer whose father mended shoes at night, with shoes in place of the dresses.
