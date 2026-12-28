# Mushroom under the stone

In an old paved yard the edge of a heavy stone stirs, and something pale shows under it. Later a mushroom lifts the stone and opens in the sun, and in the end
mushrooms of every age stand in a meadow round the old stone.

## Videos in this design

| Video | Kind |
| --- | --- |
| Beatrix Potter: younger at thirty | Quotation Short |

## Inspiration

- **The mushroom:** Beatrix Potter looked for fungi and painted them for about ten years.
- **The stone:** she lived in her parents' house until she was past forty, and her paper on fungi and her first book were not wanted. A soft mushroom can lift a
  paving stone, slowly and unseen.
- **The meadow:** the farms she bought in the Lake District.

## What it needs

| Tool | What it does here | Licence |
| --- | --- | --- |
| `mushroom_stone` starting `closed` | the flat stone, whose edge stirs | our own |
| `mushroom_stone` starting `stirred` | the mushroom lifts the stone, opens, and the meadow follows | our own |
| Blender with Cycles | draws the 21 heights of the mushroom and the meadow | GPL, the pictures are ours |
| Poly Haven models, surfaces and skies | stone, soil, moss, grass, the yard and the hill behind | CC0 |
| `transcript_quote`, `depth_photo` | the words, first and last, and the photo before the closing question | our own |

## Steps

1. **Find the weight, and the work that went on under it,** in the sources. Find the person's own picture of a mushroom or a plant too.
2. **Fetch the free models:** `.venv/bin/python scripts/mushroom-stone/fetch_assets.py <models folder>`.
3. **Draw the pictures:** `blender -b -P scripts/mushroom-stone/scene.py -- <models folder> <out folder> 100 yard-000 yard-005 ... meadow`. One takes about 90
   seconds and 6 GB of memory. With 24 in place of 100 it draws a small test in 11 seconds.
4. **Make them 1080 x 1920** and put them into `assets/mushroom-stone/`.
5. **Test the meaning without words:** show somebody four stills, and ask what kind of person the film is about.
6. **Show the person's own mushroom painting on the full screen before the stone is lifted.** It says why this is a mushroom.

## How it follows the voice

Each step starts at the word that tells of it: something begins unseen, the person acts, it works, something grew from it. Between the steps nothing moves but
the slow camera.

## Values that worked

- **21 pictures**, one for every 5 percent of the growth. Two neighbours lie over each other, so the growth has no jumps.
- **2.6 to 3.4 seconds** for each step.
- **At most 49 degrees** for the lifted stone.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The stone floated beside the open mushroom | Its slope is worked out from the cap, so it lies on it at every height |
| The stone stood upright behind the mushroom like a gravestone | The mushroom stands further forward and leans back, so the slope stays under 49 degrees |
| The caps looked like printed marble | Fine threads run from the middle of the cap to its edge, and the middle is darker |
| The meadow held copies of one mushroom | Buttons and open caps of many sizes, none touching another |
| Nobody saw what the meadow has to do with the yard | The old stone lies in the grass between the mushrooms |
| Black cards stood round the moss | The black ground of the leaf pictures is made see-through |

## Where its files are

- **The design's rules:** [mushroom-stone.md](../agent-context/tastes/quotation/mushroom-stone.md)
- **How the growth is made:** [Something that grows slowly](effects/something-that-grows-slowly.md)
- **Example:** [its scenes and tools, on the page of the examples of the design](../agent-context/styles/examples/quotation/tastes/mushroom-stone/README.md)

## Ideas for the next video in it

- A gardener whose seed splits a wall, with the wall in place of the stone.
