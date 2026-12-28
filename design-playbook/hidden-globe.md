# Hidden globe

A white closet opens on a big antique globe with a red ribbon, a present that a daughter had hidden and can no longer give. Later the globe stands on a table by a winter
window with four name flags at one home. Two of them fall, one goes over the sea, the last one falls, and nobody is left at home.

## Videos in this design

| Video | Kind |
| --- | --- |
| Mark Twain: how poor I am | Quotation Short |

## Inspiration

- **The globe in the closet:** Jean Clemens died on the morning of Christmas Eve 1909. On Christmas Day her father wrote: "And in a closet she had hidden a surprise for
  me--a thing I have often wished I owned: a noble big globe. I couldn't see it for the tears." (Mark Twain, "The Death of Jean".)
- **The four flags:** in the same pages he counts whom he has lost: Susy, his wife Livy, Clara, who "has gone away to live in Europe", and now Jean.
- **Why a globe and no other thing:** one of the four is not dead, only far away. A flag that falls and a flag that goes over the sea say the two losses without a word.
- **Left out:** a grave, a Christmas tree, snow and candles, since each of them fits any sad story.

## What it needs

| Tool | What it does here | Licence |
| --- | --- | --- |
| Blender with Cycles | draws the closet, the globe, the flags and the light | GPL, the pictures are ours |
| Poly Haven, wood veneers | the closet's shelves and the table | CC0 |
| A printed map of the world of the time (Stieler's Hand-Atlas, 1894) | the skin of the globe | public domain |
| The font La Belle Aurore | the names on the flags | OFL |

## Steps

1. **Find the count in the sources:** who belonged to the family, where their home was, who died and who moved away, in which order.
2. **Fetch the wood and the font:** `.venv/bin/python scripts/hidden-globe/fetch_assets.py <models folder>`.
3. **Lay the map round the ball:** `scripts/hidden-globe/make_globe_map.py` turns the flat map into the shape a globe needs and closes the poles.
4. **Draw the pictures:** `blender -b -P scripts/hidden-globe/scene.py -- <models folder> <out folder> 64 door-000 door-004 ... flags-000 flags-005 ...`. One picture takes about
   16 seconds, all 107 half an hour. Draw five of them small first.
5. **Test the meaning without words:** show somebody five stills, and ask what happened to the people on the flags and why it is a globe.
6. **Save the pictures as webp** (quality 82) in `assets/hidden-globe/<set>/`: 107 pictures take 11 MB.

## How it follows the voice

The door opens at the word that names the closet, and the camera goes near at the word that names the globe. Each flag leaves its home at its own name. A fall takes 1.3 seconds
and the way over the sea 2 seconds, so the voice needs a whole short sentence for each name.
When the voice then speaks of all who are gone, the camera goes down to the table in 2 seconds and passes along the fallen names, from left to right, in 3.4 seconds.

## Values that worked

- **A big globe:** it fills the frame's width once the camera is near, so the old map can be read as a map on a phone.
- **Four flags at one home,** fanned out so that no name covers another.
- **A red ribbon** on the globe in the closet and the same ribbon untied on the table: it says that the second scene shows the same present.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The ball floated over its stand | An axis with a brass arc that holds it at both poles |
| The ribbon looked like plastic | Thin cloth with folds and a soft shine |
| The room was bare and modern | A window with winter light, old books, a wooden table |
| The flags were flat as stickers | Bent paper on pins, each with its own shadow |
| Clara's flag went past the pole | A lower way over the Atlantic |
| Nothing tied the first scene to the second | The untied ribbon lies beside the globe |
| The table stood still for the whole sentence after the last flag | The camera passes along the fallen flags |

## Where its files are

- **The scene:** [scene.py](../scripts/hidden-globe/scene.py)
- **The design's rules:** [hidden-globe.md](../agent-context/tastes/quotation/hidden-globe.md)

## Ideas for the next video in it

- An emigrant's globe: the flags stay where the people stayed, and only one goes over the sea.
- A family that comes home again: the flags come back to one place.
