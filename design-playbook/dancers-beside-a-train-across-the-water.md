# Dancers beside a train across the water

A train of open wooden wagons with a garden on every roof rolls over rails that lie a hand's breadth under a calm sea. A man in a dark waistcoat and
a woman in a long tangerine dress dance ankle deep before it, from a rose morning through a night with a moon into the next morning, when the train
leaves the water and climbs into the sky.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancers are filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Slow Train Across the Water | 3:00, 3840 x 2160, and a Short 2160 x 3840 | in work |

## Inspiration

- **Railways that run through shallow sea water:** the wagons seem to float, and their mirror image rolls below them.
- **Garden sheds and old trams with flowers on the roof:** a machine looks kind as soon as something grows on it.
- **A train at night, seen from outside:** a row of warm lamps that glides through the dark, and a face behind each one.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws both dancers and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films their dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts them out of each clip | MIT |
| FlashVSR 1.1 | enlarges the close views for 4K | Apache 2.0 |
| three.js, with code of our own | draws the sea, the sky, the train and the plants | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Write the railway as a formula.** One function gives the place and the direction for each metre of rail, a wide round for most of the song and a
   spiral for the view from above. The same formula, turned round, tells the sea at each point how far away the rails are.
2. **Draw the rails into the sea's floor and not as things.** The floor asks the formula, and paints a bank of round stones, sleepers with weed, and
   two rails worn bright. The water above bends them.
3. **Build the sea in three layers:** the mirrored sky, the mirror images of the things, and a skin of clear water that shows the floor where one
   looks down and the mirror where one looks far.
4. **Build one wagon and draw it eight times.** The graphics card carries each copy to its place on the rails, turns it into the bend and rolls its
   wheels.
5. **Plant the roofs with the same trick.** Every flower holds the number of its wagon, and is carried along after it has been bent by the wind.
6. **Hang 64 round lamps along each side,** one for each pitch of the song. They are the notes one sees.
7. **Let the wheels part the water:** short waves run away beside the train, white foam stands at the wheels, and at night small lights wake there.
8. **Change the hour with the song:** rose morning, amber evening, violet dusk with a moon, blue night, golden morning.
9. **Put the train somewhere else between two parts.** It is out of sight at every cut, so that each part shows the piece of it that suits.
10. **Stop everything once.** In the breath the train stands, all lamps go out but one, and that one swings.
11. **End with the way that leaves the water.** The rails rise in a soft bend and go on straight, and the wagons follow them into the morning.

### The code

From `kit/seawagon-sea.js`, the spiral of rails as the train reads it, shortened:

```js
// INNER: how far the first round lies from the middle; STEP: how far each round lies outside the last one
function trackAt(s) {
  // the length of a spiral grows with the square of its angle, so the angle is a root of the length
  const way = (Math.sqrt(INNER * INNER + STEP * s / Math.PI) - INNER) * TAU / STEP;
  const r = INNER + STEP * way / TAU;
  return {x: Math.sin(way) * r, z: Math.cos(way) * r, yaw: way - Math.atan(STEP / TAU / r)};
}
```

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| **0 to 12** | the rails under the clear water, and the first far sight of the train |
| **12 to 22** | the train comes over the sea with its mirror image |
| 22 to 33 | he dances before the rolling wagons, and a living plume of teal and orange felt grows out of the water on an island of moss |
| **33 to 44** | a ride along the roofs, whose hydrangeas open |
| 44 to 55 | near: she dances in the amber evening; three buds in a row, like passengers, turn from the wind to the moon |
| **55 to 65** | sweet peas climb the posts between the lamps |
| 65 to 76 | both dance under the first moon, between the plume and a living ball of white salt lace |
| **76 to 87** | the wagon with the name glides past |
| 87 to 97 | a small orange plant waves from a roof; near: he dances |
| **97 to 108** | two mangroves at night, with the train behind them; near: a ball of salt lace looks after somebody and closes its eye |
| 108 to 118 | both dance as if they held each other |
| **118 to 122** | the train stands still, and one lamp burns |
| 122 to 133 | the long solo of both, with petals from the roofs |
| 133 to 140 | from above: the train is a spiral of lamps |
| 140 to 151 | both dance in the first morning light |
| **151 to 160** | sea lavender on a bank of sand |
| 160 to 170 | both stand and look, and the train leaves the water |
| **170 to 180** | the train climbs into the sky |

In the parts in bold letters nobody dances. How the plants are built stands in the effect [flowers and trees](effects/flowers-and-trees.md), and how
the plants with eyes are made in [living plants](effects/living-plants.md).

## Values that worked

| Setting | Value |
| --- | --- |
| Slow beat | 0.67 seconds |
| Length of one move | once and forwards, slowed down until it ends with its scene |
| Close views | eleven in three minutes, 3.0 to 3.6 seconds each |
| Length of a wagon | 20 units, where the dancers are 7.5 high |
| Height of a roof garden | 13 units |
| Speed of the train behind a dance | 3 units a second, and 9 when it arrives |
| Distance of the rails behind the dancers | 21 units |
| Haze in the first morning | half as thick as in the evening |

## What to look out for

- **The roots of a mangrove look like a cage:** give each root its own slant, length and thickness, and let most of them fork.
- **Worn paint and moss look like camouflage:** keep the worn places small, long and at the edges of the boards, and the two colours near each other.
- **Dots stand in the water at the horizon:** make the waves flatter the farther away they are, until almost nothing is left of them.
- **The disc of the sun turns green in a bright peach sky:** never let it be darker than the sky behind it.
- **The end of a rising train looks like the neck of a swan:** let the rise become a straight slope after a short bend.
- **Stones drawn from squares look like tiles:** give each stone a middle of its own, and let the nearest one win.
- **The rails break off in the view from above:** let every trace of the train fade out at its last wagon.
