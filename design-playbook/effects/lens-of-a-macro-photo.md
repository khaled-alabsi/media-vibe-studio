# Lens of a macro photo

One flower of a drawn meadow is sharp down to the fibres of its petals, and everything before and behind it melts into soft discs of light.

## Which program makes it

- **Shader:** `song_visualizer/kit/soft-focus.js` of `mvs-sp` blurs the finished picture by how far each point lies from the sharp layer.
- **Shader:** `VELVET` in `song_visualizer/kit/plant-sheets.js` gives petals seen from near their fibres and a bright down on their edges.
- **three.js:** `findLens` in `song_visualizer/kit/dream-stage.js` says for each shot where the sharp layer lies.

## How it is made

1. **Draw the scene once** and keep the distance of every point from the camera.
2. **Work out the size of the disc** for each point. It is nothing in the sharp layer, and it grows before and behind it.
3. **Collect light from 90 places** in that disc, so that a far lamp becomes a soft round spot.
4. **Blur once more, a fifth as wide,** from 14 places. This takes away the grain that the first pass leaves.
5. **Smooth the edge between sharp and soft:** where a sharp point lies beside a blurred one, mix it with its eight neighbours.
6. **Place the sharp layer for each shot** on the flower that the viewer shall look at, and let it go with the camera.
7. **Turn the lens down while a filmed close view covers the picture,** since such a film has a blur of its own. Let it be gone before the close
   view is solid (at six tenths of its way in): the lens measures the world behind, and else draws a hard line through the close view, where the
   dancer behind it begins.

## The code

The size of the disc, from `kit/soft-focus.js`:

```glsl
float discAt(float away) { return min(abs(away - focus) / away * much, most); }
```

Three shots of a scene. `isAimSharp` puts the sharp layer where the camera looks, `focus` moves it nearer by so many units, and a near dance
without `focus` is sharp where the dancer stands:

```js
{from: AT.bee, eye: [[10.5, 3.6, 18.6], [12.4, 3.3, 16.6]], aim: [[17.0, 2.5, 9.6], [17.4, 2.7, 9.4]], fov: 40, isAimSharp: true, focus: [-3.8, -4.2], much: 0.026},
{from: AT.chorus1, near: [-0.26, -0.02], much: 0.020},
{from: AT.lilies, eye: [[7.0, 2.0, 7.5], [8.8, 2.4, 5.4]], aim: [[16.5, 2.2, -1.5], [16.5, 2.0, -1.0]], fov: 44, focus: [8.6, 5.0], much: 0.030},
```

Right before the picture is drawn:

```js
stage.setFocus(findLens(shot, soft, eye, facts.films, isTall, aim));
stage.render(t);
```

## How it follows the sound

| Sound | What changes |
| --- | --- |
| a line that speaks of a flower | the camera goes near, and only that flower is sharp |
| the chorus with the whole dancer | the lens is off, and the whole world is sharp |

## Values that worked

| Setting | Value | What it does |
| --- | --- | --- |
| `much` for plants | 0.026 to 0.030 | how large a far light becomes, as a share of the picture's height |
| `much` for a near dance | 0.020 | the world behind her is soft, and one still knows it |
| `much` for a tree in a meadow | 0.014 | more hides the flowers before the tree |
| `focus` with `isAimSharp` | 2 to 6 units nearer | the largest flower stands before the place at which the camera looks |

## What to look out for

- **The largest flower is blurred:** bring the sharp layer nearer until its fibres show. Look at the end of each way too: the camera has come closer
  there, and another flower stands in front. A bright, blurred plant of another kind before the main one leaves the picture: turn the camera
  or move that plant.
- **White blots flicker on petals:** at the rim of a thin sheet the graphics card reads a place far outside of it, and `exp` makes a giant value of
  it, which the lens spreads. Keep the place inside the sheet before you work out a colour, `clamp(vAt.x, 0.0, 1.0)`.
- **The tall picture shows other flowers of the row:** give the shot `focusTall`, and `aimTall` when the sharp flower stands at the edge.
- **Living plants beside the dancer become blurred:** they write no distance, so take the lens off every shot that shows them beside her.
- **A chequered pattern lies on sharp things in 4K:** a point of the sharp layer must send no light to its neighbours. Let its share begin only
  above a very small disc, `smoothstep(0.0006, 0.0020, wide)`.
- **Single points stay like a chequer on petals that are only a little soft:** their disc is so small that hardly one of the 90 places lies in it.
  Give each such point the middle of two rings of neighbours, 1.6 and 3.1 points away from it.
- **Hair before the soft wood has a toothed edge:** step 5 is missing, or it runs before the last blur.
- **A hard dark bar lies on a petal:** the shadow of a wall or a post looks like a fault from near. Let the open sky fill it.

## Where it is used

- [Dancer in the wood of green lamps](../dancer-in-the-wood-of-green-lamps.md), [Dancer in the orchard of paper moons](../dancer-in-the-orchard-of-paper-moons.md),
  [Dancer before the frozen waterfall](../dancer-before-the-frozen-waterfall.md) and the ten dream dances after them.
