# Dancer on the old carousel

A carousel stands forgotten in a meadow by the sea, under ivy. Three women dance on its wet round floor, in apricot, lilac and turquoise. It begins to turn, its lamps cough and glow,
its white horse steps off the boards and walks up the night, and the roof opens like a rose.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancer is filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Old Carousel, Slow Stars | 3:00, 3840 x 2160, and a Short 2160 x 3840 | in work |

## Inspiration

- **Old fairground carousels:** carved horses in a leap, twisted brass poles, painted boards, small mirrors and a row of bulbs.
- **Paint that comes off old wood:** its edge is ragged, a pale ground shows first, and the grey grain lies under it.
- **Photos of the night sky with a long exposure:** each star draws a short bow round one point.
- **A rose from above:** two rows of petals, the outer ones fallen far outward and the inner ones half upright.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 | films her dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts her out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the sky, the meadow, the carousel, the animals and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Make the carousel so large that she dances in its middle:** a floor 66 units wide, with the horses in a ring round her. Leave out the pillar that
   a real one has there. The front horses then pass behind the camera.
2. **Let the outer ring of the floor turn with the horses** and the middle stand still, so that her feet never slide.
3. **Build each animal from thick lines with soft joints,** as one smooth skin, and its mane and tail from single locks, so that they look cut with a
   knife.
4. **Give each animal two poses and one number between them:** at 0 it hangs on its pole in a carved leap, at 1 it walks. The same horse can then come
   alive.
5. **Paint first, then take paint away.** Coat, saddle, golden straps and eyes are painted by place; a cloud of noise says where a pale ground and
   grey wood show instead. A living animal has all its paint.
6. **Lay water on the boards in pools.** Wet places mirror the horses, damp ones show the wood and a large painted rose.
7. **Make the roof of 16 sheets of cloth, each fastened at the edge.** When it opens, each folds up and outward and swells to a petal. Every second one
   stops half upright.
8. **Hang 64 bulbs along the edge,** one for each pitch. They come on one after the other and cough.
9. **Let the stars run in rings round one point,** each with a short trail that fades behind it.
10. **Let the camera ride along** for the horse, the roses and the name. The thing it looks at then stands still in the picture, and the meadow passes
    behind it.
11. **Take all lamps away for the breath** and hang one lantern beside the white horse. Its light alone shows the horse turning its head.
12. **Change the colour of the night from part to part:** blue for the white horse, violet while the roof opens, sea green for the solo, rose for the
    three dancers. The orange cloth and the lamps stay the same and shine against each of them.

### The code

From `kit/ivyhorses-carousel.js`, how one sheet of the roof lies when it is shut and when it has opened:

```glsl
// u: from the fastened edge to the tip; late: 0 shut, 1 open; odd: 1 for each second sheet
float turn = mix(0.285, mix(2.86, 2.12, odd), late), a = turn + late * mix(-0.75, 0.62, odd) * (u - 0.5) * u;
vec2 on = vec2(cos(a), sin(a)) * u * 34.6;   // inward to the middle, and up
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 9** | the carousel under ivy in a faded green evening |
| **9 to 18** | a wooden horse, whose paint flakes off |
| 18 to 31 | she dances on the wet floor, and a living stalk, twisted like a carousel pole and with a plume, grows out of the boards |
| **31 to 43** | hollyhocks open from below |
| 43 to 51 | near: she dances, and behind her a living flower like a golden bulb looks round |
| 51 to 67 | she dances while the carousel begins to turn; near: a flower like a small carousel shows one eye after the other |
| **67 to 77** | climbing roses unwind on a post; near: two striped curls tell each other a secret |
| **77 to 86** | near: a dark bud coughs and lights up; the lamps glow, and the painted board shows the name |
| **86 to 94** | the white horse turns its head |
| 94 to 102 | it steps off the boards, and she dances beside it |
| **102 to 111** | the candles of a chestnut, and the white horse walks up the night |
| 111 to 127 | she dances, and from 119 the roof opens |
| **127 to 132** | lions and horses leave their poles |
| **132 to 136** | the breath: one lantern swings, and the white horse turns its head |
| 136 to 146 | her solo, while the horses walk round her in the air |
| 146 to 154 | from above: the carousel is a rose that turns |
| 154 to 166 | all three women, each with a dance of her own |
| **166 to 173** | the herd walks over red dust under two small moons |
| 173 to 180 | she dances beside the white horse in the morning |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | every measured beat, 0.69 seconds |
| Close views | eleven in three minutes, 3.2 to 3.8 seconds each |
| Radius of the floor, and of the ring of horses | 33 and 27.4 units, where a dancer is 7.5 high |
| Height of the roof's edge | 17.4 units |
| Riders | ten horses and two lions |
| Fastest turn | one round in 33 seconds |
| Seconds the roof takes to open | 7.5 |
| Paint that is off (`flaked`, from 0 to 1) | 0.62, and 0.76 in the close part of the wooden horse |
| Cells of the skin | 2.5 centimetres wide, 2.1 for the locks |
| Height of the view from above | 104 units |

## What to look out for

- **Animals between the lamps and a bright floor turn black against the evening sky.** Give them light of the floor and of the sky from the camera's side.
- **When most of the paint is off (`flaked` at 0.92), all horses look alike and brown.** Keep it at 0.62, and give each horse its own coat.
- **Thick star trails look like snow.** Keep them thin, with few bright ones.
- **A floor that mirrors everything hides its own boards.** Let only the pools mirror strongly.
- **The meadow lies lower than the floor and must not show through it.** Leave out each of its points that the eye would see through the floor.
- **A horse that walks through the sky vanishes behind a tree.** Lead it up beside the crown in the wide shape and over it in the tall one.
