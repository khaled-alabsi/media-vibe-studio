# Dancer among the coloured windows

Five old coloured windows stand alone in a summer meadow, and the sun behind them throws their colours over grass, tiles, flowers and a young woman
in ivory. One pane after the other comes loose, folds into two wings and flies away as a glass butterfly, until all windows let go at once. At the
end the wings come home, and the windows are whole again.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancer is filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Glass Butterflies | 3:00, 3840 x 2160, and a Short 2160 x 3840 | [long video](https://www.youtube.com/watch?v=s6tMnwRcwgA), [Short](https://www.youtube.com/watch?v=7IoKJV9LH4s) |

## Inspiration

- **Sun through church glass:** nobody looks at the window alone, but at the red and blue patches that wander over the floor.
- **A butterfly's wing:** its dark veins hold clear coloured fields, as lead holds glass.
- **A ruin whose walls are gone:** the windows are all that is left of a building, so the meadow has become its hall.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts her out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the windows, the coloured light, the meadow, the wings and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the windows first, as pictures of light.** Each point of a window says which colour it lets through: stone and lead none, open air all.
2. **Follow the sunlight back** from every point of the grass, the tiles, the plants and the wings through the windows, and give the point the colour
   it meets there. One rule paints the whole land, and the patches lie right on everything that stands in them.
3. **Give each pane a number in a row** that says when it flies. Its place in the window lets white light through from then on, so that the coloured
   patch on the ground goes out as the butterfly leaves.
4. **Let the wing be the pane.** It keeps its colour and its dark edge, hangs still for a moment, unfolds and then beats its wings.
5. **Dress her in ivory,** which takes on every colour that falls on it, and light her with the mean colour of the light at her place.
6. **Lay rain on the tiles,** so that the windows stand in the floor a second time.
7. **Take the sun away once.** A cloud comes, all colours go out, and one single golden wing is left with her.
8. **Let all windows go at once** in the solo, and wind the wings round her as a scarf of colour.
9. **Let one whole day pass over the meadow:** a rose dawn, morning, noon, an afternoon like honey, rain, a violet sky after the storm, evening. Each
   light gives the same windows other colours.
10. **Sow wild flowers in drifts** of one or two kinds round the tiles: 5,200 small heads, each with its own size, tilt and shade, moved by the
    same wind as the grass.
11. **Set large flowers close round her** ([bed of flowers round a dancer](effects/bed-of-flowers-round-a-dancer.md)). Their colours are those of
    the windows, and the grey rain takes them away until the solo brings them back.

### The code

From `kit/windowmeadow-land.js`, the light that reaches a point:

```glsl
vec3 sunAt(vec3 world) {
  vec3 light = vec3(1.0);
  for (int number = 0; number < 5; number++) {
    vec4 one = windows[number]; vec3 face = vec3(sin(one.z), 0.0, cos(one.z));
    float away = dot(vec3(one.x, 0.0, one.y) - world, face) / dot(sunWay, face); if (away < 0.02) continue;   // the window stands behind the point
    vec3 hit = world + sunWay * away; vec2 at = vec2(dot(hit - vec3(one.x, 0.0, one.y), vec3(cos(one.z), 0.0, -sin(one.z))), hit.y);
    light *= glassAt(number, at);
  }
  return sunColour * mix(vec3(0.35), light, thrown) * (1.0 - 0.80 * clouds);
}
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 14** | the windows in the morning meadow, and the first pane that comes loose from the round one |
| 14 to 21 | she stands on the wet tiles |
| 21 to 31 | near: the colours lie on her face and her blouse; at 26 five coloured beads of felt open one eye each |
| **31 to 41** | coloured patches wander over the floor, and a pane unfolds into a wing |
| 41 to 52 | the first flight of many wings, and behind her two living plants: a bunch of beads and a head with four patterned leaves; at 47 a coloured drop |
| **52 to 63** | an ivory plant opens its five leaves round a golden eye, then columbines, which hang like lamps |
| **63 to 69** | 64 small panes on wires play the pitches |
| 69 to 75 | she dances under them |
| 75 to 86 | near: she looks after a wing |
| **86 to 96** | scabious, each in a ring of lace, and a blue plant that lifts two felt leaves like wings |
| 96 to 107 | more panes fly |
| **107 to 118** | the ginkgo, whose leaves are fans and fly too |
| 118 to 125 | grey rain, no colour, and one golden wing before her |
| 125 to 138 | all windows let go, and the long solo in a scarf of wings |
| 138 to 146 | from above: the wings lie down as one great round window, with her in its fields |
| 146 to 157 | three of her |
| **157 to 167** | hibiscus in late gold |
| 167 to 179 | the wings come home |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | every measured beat, 0.65 seconds |
| Length of one move | once and forwards, slowed down until it ends with its scene |
| Close views | nine in three minutes, 3.2 to 4 seconds each |
| Bed of flowers | seven kinds round her, from second 9 to 109 and again from the solo on |
| Share of panes gone | 6% before the first chorus, 34% before the second verse, 52% before the solo, all of them 4 seconds into it |
| Haze, for each metre | 0.0022 |
| Camera over the round window | 23 units away and 16.5 high, 46 degrees wide; from a steeper view the dancers look pressed flat |

## What to look out for

- **A bare lawn under a noon sky looks like a computer game,** and all shots look alike. The course of the day and the wild flowers cure it.
- **Wild flowers of one size that all face us look like paper.** Let their size, tilt and shade differ, and darken their hearts.
- **A pale pane looks as if it had flown.** Keep the light through glass under 0.98, and only open air at 1.
- **The sun's disc burns a white hole into the glass.** Leave the disc out of the sky behind the windows.
- **The shadow of the lead looks like cracks on a petal** once the panes are gone. Let it fade with them.
- **Haze takes the colour out of the meadow.** Use just enough to set the hills apart.
- **Arms spread wide before the round window read as a cross.** Start that dance after the spread, or leave it out.
- **Coloured light on her lips and cheeks looks like a disease of the skin.** Show the part of the clip in which the patches lie on her hair and
  forehead.
- **Wings that fly between the eye and the dancer** hide her face. Make each one small as it comes near that line.
