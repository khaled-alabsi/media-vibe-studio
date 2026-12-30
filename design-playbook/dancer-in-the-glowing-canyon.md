# Dancer in the glowing canyon

A young woman with platinum blond hair dances at night on the sand of a deep sandstone canyon. The grooves of the rock glow
and play the song. Her echoes step out of the dark, a beat behind her, and each larger one swallows the one before it.

Dancing music is the style, whose steps are in [its own file](../agent-context/styles/dancing-music.md). How she is filmed,
cut out and lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md), and the rock and the
sand in [glowing rock and falling sand](effects/glowing-rock-and-falling-sand.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Echo Eats Echo | 3:00, 1920 x 1080, and a Short 1080 x 1920 | [long](https://www.youtube.com/watch?v=GsxPELJXtA0), [Short](https://www.youtube.com/watch?v=t5AlrjvAaCA) |

## Inspiration

- **The song:** it begins with one clap whose echoes turn into the rhythm, and its words are "Echo eats echo, eats echo eats,
  who was the first one under the beat".
- **Real canyons:** water cuts deep, narrow gaps into sandstone and leaves thin layers in long waves. A narrow canyon is also
  where one hears an echo.
- **Left out:** any holy place, sign or costume of a real people. The canyon is plain rock and sand.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer in three outfits, and the photos of rock and sand | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances after the moves of a guide clip | MiniMax H3 Community License |
| BEN3 | cuts the guide's dancer and ours out of each clip | MIT |
| three.js and shaders of our own | build the canyon, the glow, the sand and the echoes | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Choose clothes that differ from the red rock and from each other:** a cobalt blue tracksuit, a rust red overall and wide
   chalk white linen.
2. **Take one dance with a clap high over the head.** The song begins and ends with it.
3. **Build the canyon wide where she dances** and narrow behind her, and leave a gap for the night sky.
4. **Let the echoes be heard and seen in the same way:** the echo of her dances a beat later, and so does the right wall.
5. **Let an echo swallow another:** the larger one comes from behind, gets smaller on its way, and takes the place of the one
   in front, who falls to sand.
6. **Build the last climax in rows,** each larger than the one before it, up to one dancer as tall as the walls.

## The parts of the first video

| From | Glow | What one sees |
| --- | --- | --- |
| 0:00 | amber | her outline, and one more part of the rock wakes up with every beat |
| 0:09 | blue, low | she alone, in slow steps |
| 0:15 | amber | she, then her echo a beat later |
| 0:24 | amber | one echo more with every four beats |
| **0:29** | gold | sand falls in curtains, and her echoes step through it |
| 0:44 | green blue | she on the left, her echo on the right, and they answer each other |
| **0:58** | amber | the larger echo swallows the smaller one |
| 1:12 | rose | a row, a flight round her, and the next echo that swallows |
| 1:27 | gold | the guitar solo: trails of light and a circle of dancers |
| **1:48** | blue, very low | time nearly stands still, and she is made of falling sand |
| 1:55 | amber | a row, and other clothes on every beat |
| 2:02 | blue, low | one echo more with every four beats |
| 2:09 | rose | the next echo that swallows, and trails behind her claps |
| **2:24** | amber | rows up the canyon, up to the one as tall as the walls |
| 2:38 | blue, low | she is alone again |
| 2:45 | gold | all echoes run back into her |
| 2:52 | going out | she claps, the rock goes out from the top to the foot, and the name lies small in the sand |

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | her moves begin and end on it, and a ring runs through the sand |
| Low to high sounds | the glow of the rock, from the foot to the sky |
| Kick | the light on her edges, and the camera comes a little closer |
| Drop | the colour of the glow changes, and a great moment begins |

## Values that worked

| Setting | Value |
| --- | --- |
| Width of the canyon where she dances | 9.8 m at the ground |
| Height of the walls | 15 m |
| Time between two echoes that swallow each other | 8 beats |
| Size of an echo as it appears | 2.5 times hers |
| Rows of the last climax | 5, the last dancer 6.2 times as tall as the first |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/echocanyon.js`, with the moves in `MOVE_DICT` and the parts in `PART_LIST`
- **Kits for every dancing video:** `mvs-sp`, `song_visualizer/kit/dancing-dancer.js`, `dancing-plan.js` and
  `dancing-stage.js`

## Ideas for the next video in it

- Rain fills the canyon, and the glow is mirrored in the water that rises round her feet.
- The camera flies up between the walls until the dancers are small lights at the bottom.
