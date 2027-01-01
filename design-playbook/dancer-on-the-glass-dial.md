# Dancer on the glass dial

A clock tower has lain down in a meadow. Grass, flowers and an apple tree take its wheels apart, until time grows instead of ticking. Two
women dance on the tower's great glass dial, on which the rain stands, one in sky blue and later in sunflower yellow, the other in cherry red. At the end a thousand dandelion seeds fly up as minutes.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancer is filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Grass in the Clocks | 3:00, 3840 x 2160, and a Short 2160 x 3840 | in work |

## Inspiration

- **Farm machines left in a field:** after some summers one sees more grass than iron.
- **The glass dials of railway stations:** from behind one sees the wheels and the light come through the numbers.
- **A dandelion:** it is a yellow wheel in the morning, shuts, and opens again as a ball that the wind takes apart.
- **A passion flower:** its ring of threads and its three dark tips look like the face of a watch.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts her out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the sky, the downs, the tower, the wheels, the dial and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Cut each wheel out of a flat shape and give it depth.** Teeth with round shoulders, bent spokes, a rim and a hub make a shape that is pushed
   out and gets a small slanted edge. A wheel with a sharp edge catches no light.
2. **Make brass from two colours and one rule:** dark where the noise is low, golden where it is high, green in the damp places. Its shine takes the
   colour of the brass, never white.
3. **Let the clock count the song's slow beats.** A wheel stands still, then moves on by one tooth in a sixth of the beat. It must stand most of the
   time, or it reads as a machine and no longer as a clock.
4. **Give one great wheel 64 teeth, one for each pitch of the song,** and let a tooth glow when its pitch sounds. The same wheel carries the artist's
   name on the plate in its middle.
5. **Draw the glass dial in layers:** wheels that turn far below, milky glass over them, brass strokes with a dark seat, two hands, and rain on top.
   The rain mirrors the sky, the tower and the dancer.
6. **Turn both hands into stems.** In the solo they bend round her, turn from brass to green and put out leaves in turn on both sides.
7. **Let the plants arrive one after the other:** moss first, then a shoot that holds two wheels, dandelions in the fallen dials, passion flowers,
   bindweed that climbs the clock's own hands, and at last the apple tree.
8. **Lay twelve gardens round the dial, one behind each hour,** each with one colour. From high above the whole meadow is a clock of flowers.
9. **Stop everything once.** At the breath the clock ticks for the last time, the light goes, and one seed hangs in the air.
10. **Let the seeds fly at the end,** each on its own second, and follow them with the camera until the evening comes.

### The code

From `kit/clockmeadow-land.js`, how far a place on the dial lies from the middle line of a hand, shortened. With `bend` 0 the hand is straight, with 1
it grows round like a stem:

```glsl
vec2 handAt(vec2 p, float turn, float length_) {
  float r = length(p);
  float way = atan(p.x, -p.y) - turn - bend * 2.3 * pow(r / 13.0, 1.4);   // the further out, the more it has turned
  way = mod(way + 3.14159, 6.28318) - 3.14159;
  return vec2(way * r, r / length_);                                       // aside, and along the hand from 0 to 1
}
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 11** | the pendulum swings slower and stops |
| **11 to 24** | the brass wheels in the meadow |
| 24 to 35 | she dances on the glass dial, and a living flower on a stalk wound like a watch spring grows in the meadow |
| **35 to 47** | near: a velvet seed between two cogs opens its eye; a shoot grows between two wheels and holds them |
| 47 to 59 | near: she dances, and behind her a living tuft of long grass looks out from under its fringe |
| **59 to 70** | dandelions fill a fallen dial; near: in a ring of twelve felt shoots one eye after the other opens |
| 70 to 76 | she dances in the honey light |
| **76 to 87** | passion flowers, whose dark hands turn |
| **87 to 93** | the name on the great wheel |
| 93 to 105 | near: she dances; a pillow of yellow moss falls asleep |
| **105 to 111** | bindweed climbs the hands of the clock |
| **111 to 115** | the last tick, and one seed in the air |
| **115 to 124** | the apple tree grows through the great wheel |
| 124 to 137 | the long solo, while both hands bend round her |
| 137 to 147 | from above: twelve gardens round the dial |
| 147 to 158 | both women dance side by side |
| **158 to 167** | a thousand seeds fly |
| 167 to 180 | she dances alone among fireflies, and the camera rises |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | every second measured beat, 0.72 seconds |
| Length of one move | once and forwards, slowed down until it ends with its scene |
| Close views | eleven in three minutes, 3.0 to 3.6 seconds each |
| Half width of the dial | 15 units, where the dancer is 7.5 high |
| Half width of the great wheel | 11 units, its plate a little under half of that |
| Plants of one garden | up to 52 |
| Height of the view from above | 47 units, 54 in the tall shape |

## What to look out for

- **Brass with large dark and light patches looks like camouflage.** Keep both colours close together, and let the edges and the shine carry it.
- **The strokes of the dial vanish in the mirror image.** Give each one a dark seat around it.
- **Moss over a small dial hides that it is a dial.** Leave the ring with the numbers free, and let only its middle break open.
- **A field of seeds looks like open umbrellas.** Give the thin threads air between them, and let most seeds be small and far away.
- **Too many flowers on the vine make a wall of pink.** A vine of ten units needs about twenty.
- **One brown light over everything looks old.** Give each part of the song its own hour, from pale morning to blue evening.
