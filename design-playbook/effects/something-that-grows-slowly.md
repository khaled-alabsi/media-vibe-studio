# Something that grows slowly

A mushroom grows, lifts a heavy stone and opens, each step at the word that tells of it.

## Which program makes it

Blender draws the thing at 21 heights (`scripts/mushroom-stone/scene.py`). The web template `mushroom_stone` lays the pictures over each other in step with the
voice (`renderer_web/kit/mushroom_stone_plan.mjs`).

## How it is made

1. One number, from 0 to 1, says how far the thing has grown. Its height, size, opening and lean are read from a short list for that number.
2. What it lifts is worked out from the thing itself: the steepest line from the stone's far edge over any point of the cap is the stone's slope.
3. The skin's pattern is tied to places on the skin and not to the room, so it grows with the thing and does not crawl over it.
4. Blender draws a picture for every 5 percent.
5. The page shows the picture of the height it has now, and lays the next one over it as far as the growth has come.

## The code

From `scripts/mushroom-stone/scene.py`:

```python
steepest = max(math.atan2(point.z, SLAB_DEEP - point.y) for point in cap_point_list)
```

From `renderer_web/templates/mushroom_stone.html`:

```js
yardList.forEach((picture, index) => { picture.style.opacity = index === now.picture ? 1 : index === now.picture + 1 ? now.next : 0; });
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| The word that says something began | The stone's edge comes up a little |
| The word that says what the person did | The mushroom lifts the stone |
| The word that says it worked | The cap opens in the sun |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `STEP` | 5 percent | with fewer pictures one sees two edges at once while it grows |
| `SECONDS` | 2.6 to 3.4 | faster looks like a jack, slower outlasts the sentence |

## What to look out for

- **The picture gets darker while it changes:** keep the lower picture whole, and only let the next one come in over it.
- **The skin crawls:** tie its pattern to the point's place on the thing, never to its place in the room.

## Where it is used

- [Mushroom under the stone](../mushroom-under-the-stone.md): the mushroom and the stone it lifts
- [Note for the fingers](../note-for-the-fingers.md): the light sinks, and raised dots grow their shadows. The dots stand on the sheet in every picture: only the height of the
  light and the depth of the dots change, so a sheet that looks empty turns out to be full.
- [Hidden globe](../hidden-globe.md): a door swings open, and name flags leave their home one after the other. One number says how many flags have gone: 1.5 means
  that the second flag is half way down. A flag that falls tips over, slides off in front of the ball and comes to rest on the table; it never passes through the
  ball. A flag that goes over the sea stays upright and flies low above the water.
