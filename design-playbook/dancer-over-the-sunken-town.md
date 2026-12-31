# Dancer over the sunken town

A young woman in a violet dress dances on a black lake at night. Under her feet a town wakes window by window, and in the end its lamps
rise through the water and fly.

Dream dance is the style, whose steps are in [its own file](../agent-context/styles/dream-dance.md). How the dancer is filmed, cut out and
lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Lanterns Under the Lake | 3:00, 1920 x 1080, and a Short 1080 x 1920 | in work |

## Inspiration

- **The song:** "Somebody lit the water from below" is the whole picture, and "All my light is underground" its meaning.
- **Lakes made by dams:** some of them cover whole villages, whose streets still lie on the ground.
- **Lantern nights:** paper lanterns that people let float away or fly for somebody they miss.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer and the start pictures of the close views | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances and the close views | MiniMax H3 Community License |
| BEN3 | cuts her out of each clip | MIT |
| three.js, with code of our own | draws the lake, the town and the lanterns | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Put the town on the ground of the lake:** eight paved streets that meet on a round square, with houses along them. A house is four
   walls and a roof as a set of numbers, so that many cost little.
2. **Let the water take the light.** What lies deeper loses its red first, then the rest, and everything sways a little.
3. **Wake the town from the middle outward.** Each slow beat carries the light one step further.
4. **Dive.** The camera sinks through the surface, flies over the roofs and sees her dance on the ceiling of water above.
5. **Let the lamps rise.** Every lantern has a mirror image, which parts from it when it leaves the water.
6. **Show the wheel.** From high above the lit streets are spokes, and she dances on each of them.

## The parts of the song

| Seconds of the song | What one sees |
| --- | --- |
| 0 to 25 | one light, then the first windows, and she comes over the water |
| 25 to 47 | she dances, far and near |
| **47 to 66** | the dive over the roofs |
| 66 to 71 | all lamps go out but one |
| 71 to 93 | a stone sinks and lights a window |
| **93 to 115** | the lanterns rise and fly |
| 115 to 129 | the long solo |
| 129 to 137 | three of her in different depths of the lake |
| **137 to 156** | the town as a wheel of light |
| 156 to 175 | mist of the morning, and one lantern with the artist's name |

## Values that worked

| Setting | Value |
| --- | --- |
| One beat of the song | 0.69 seconds |
| Length of one move | 12 to 15 beats, forward and back |
| Lanterns that play the pitches | 64 |
| Close views | nine in three minutes, about 3.3 seconds each |
