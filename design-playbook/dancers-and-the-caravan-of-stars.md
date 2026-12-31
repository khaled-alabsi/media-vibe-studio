# Dancers and the caravan of stars

A caravan leaves a well at dusk with 64 bells on its rope. When night falls, its camels turn into stars. A man and a woman dance on the shallow pool
of the oasis among them, until the caravan walks off the crest of a dune into the sky, and the morning leaves nothing of it but its stars.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancers are filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Caravan of Stars | 3:00, 3840 x 2160, and a Short 2160 x 3840 | in work |

## Inspiration

- **Star maps:** a few bright stars and thin lines are enough to read an animal.
- **Camels before a low sun:** from far away only the outline of the walking row is left.
- **The river of stars over a dark desert:** it is bright enough to be mirrored in still water.
- **Plants that live from little water:** many keep it in a thick foot or leaf, and some open only at night.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws both dancers and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 | films their dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts them out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the sky, the dunes, the camels, the bells, the pool and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Build the camel from thick lines with soft joints:** body, hump, a neck that hangs and rises again, head, and four legs. Work out one smooth skin
   round all of them before the video starts.
2. **Write beside each point of the skin which leg moves it, and how much.** The graphics card then swings the legs from the hip and bends the knees.
3. **Let the legs of one side go together,** as a camel walks, and tie the step to the way it has gone, so that no foot slides.
4. **Fold the legs to make it kneel.** The body sinks by as much as the folded legs are shorter, so the same numbers serve for lying, rising and standing.
5. **Scatter 1,500 small stars on the skin,** put 22 bright ones on the joints, and join those with thin lines. Keep the body as dark blue glass behind
   them, or the stars of the sky show through and nobody reads the animal.
6. **Give the load a shape of its own,** which vanishes as the camel turns into stars.
7. **Hang the rope from saddle to saddle** and share the 64 bells evenly over all bows. Each bell has one pitch of the song.
8. **Let the caravan walk along the crest of the dune before the sinking sun.** Keep the dunes behind it lower, or the camels lose their sky.
9. **Lift its way off the crest at the last chorus.** The camels turn with the slope of the way, and the river of stars grows brighter behind them.
10. **Give the long night a colour for each part:** violet when both dance first, jade for the aloes, black for the breath, rose for the second chorus,
    sapphire for the two solos. Under one sky, a hundred seconds of night look like one picture.
11. **Take the bodies away in the morning** and leave the stars and lines, which fade into the blue.

### The code

From `kit/starcaravan-camels.js`, how one leg of a walking or kneeling camel bends:

```glsl
// aWalk.x: how far the step is, aWalk.y: 1 standing, 0 kneeling; side: left or right; hind: front or hind leg
float fold = 1.0 - aWalk.y, ph = aWalk.x + side * 3.14159 + hind * 0.85;
float hip = 0.33 * sin(ph) * (1.0 - fold) + 1.22 * fold, knee = 0.62 * max(cos(ph), 0.0) * (1.0 - fold) + 2.46 * fold;
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 11** | the caravan passes close by, bell after bell, in the copper dusk |
| **11 to 22** | the row walks along the crest of a dune before the low sun |
| 22 to 33 | he dances at the well, and an old living cactus with woolly brows grows behind the pool |
| **33 to 44** | date palms against the first stars; near: a small old cactus looks up to them |
| 44 to 55 | she dances, a living blue ball with copper stars comes up, and camels of stars kneel at the pool |
| **55 to 64** | desert roses; near: small copper stars light up on a blue cushion, and it opens its eyes |
| 64 to 76 | both dance, and the four camels get up |
| **76 to 85** | the name, written in small stars over the caravan |
| 85 to 91 | near: he dances |
| **91 to 96** | aloes light up like torches |
| **96 to 101** | the breath: the bells hang still over the black pool, and one star falls into it |
| 101 to 106 | near: she dances |
| 106 to 117 | both dance |
| **117 to 122** | queens of the night open |
| 122 to 131 | her solo |
| 131 to 139 | his solo |
| 139 to 144 | from above: eight camels stand round the pool like the rays of a star |
| 144 to 158 | the caravan walks up into the air while both dance; near: two small cactus balls lean against each other |
| **158 to 166** | the caravan before the river of stars |
| 166 to 179 | both dance in the silver morning |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | every measured beat, 0.69 seconds |
| Close views | eleven in three minutes, 3.0 to 3.4 seconds each |
| Height of a camel at the pool | 9 units, where a dancer is 7.5 high |
| Camels on the crest | 13, 1.45 times as large as those at the pool |
| Distance of the crest | 88 units behind the stage |
| Pace of the caravan | 3.3 units a second |
| Cells of the skin | 3 centimetres wide |
| Seconds a camel takes to get up | 2.7 |
| Height of the way in the sky | 58 units over the crest |

## What to look out for

- **A load that is part of the skin looks like balloons once the body is glass.** Give it a shape of its own.
- **Straight from above a camel looks like a bottle.** Tilt the view from above, so that legs and necks are seen.
- **The sky's ball must lie inside the camera's reach,** 900 units here, or the sky stays black while the water still mirrors it.
- **Letters low in the sky are cut by the caravan.** Keep them above the highest hump in both shapes.
- **Flowers that look at the camera need the right turn:** test one alone, since a flower seen from behind looks like a shell.
- **In the tall shape much bare sand lies before the pool.** Let the camera look higher there.
