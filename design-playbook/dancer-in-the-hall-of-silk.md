# Dancer in the hall of silk

A young woman with platinum blond hair dances in a high white hall full of morning sun, between long hanging lengths of silk.
The song breathes into the silk: each length leans in the wind as far as its own sound is loud.

Dancing music is the style, whose steps are in [its own file](../agent-context/styles/dancing-music.md). How she is filmed,
cut out and lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md), and the silk in
[silk that leans with the sound](effects/silk-that-leans-with-the-sound.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Velvet Breath | 3:00, 1920 x 1080, and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=gtZzli5CHDg), [Short](https://www.youtube.com/watch?v=cpq5Hh3UdZk) |

## Inspiration

- **The song:** its rhythm is made of short breaths, so the picture had to be something that breath can move.
- **Large cloths in the wind:** they show air one cannot see, and they stay calm while they move.
- **The other dancing videos:** all of them play at night. This one is bright.
- **Left out:** a closed row of cloth. It looked like a theatre curtain, and it hid the hall and the sun.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer in three outfits, the hall and the stone floor | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances after the moves of a guide clip | MiniMax H3 Community License |
| BEN3 | cuts the guide's dancer and ours out of each clip | MIT |
| three.js and shaders of our own | build the silk, the sunbeams, the dust and the floor | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Take flowing dances in a long skirt,** with slow spins and arms round the head. They fit a slow song.
2. **Choose dark or strong clothes:** midnight blue, plum violet, turquoise. Pale clothes get lost before pale silk.
3. **Hang 20 narrow lengths in four rows** with gaps between them, so that one sees the windows and the depth of the hall.
4. **Let the wind come from the windows,** from the side. Cloth that is blown towards the camera hardly seems to move.
5. **Save the strongest wind for the first drop.** Just before it all silk hangs still.
6. **Change the time of day with the parts:** dawn, gold, white noon, rose evening, blue storm.
7. **Tear the silk loose only once,** at the last climax. It flies in a tilted ring that rises towards the camera, so nothing
   passes before the dancers.

## The parts of the first video

| From | Light | What one sees |
| --- | --- | --- |
| 0:00 | dawn | her outline in the first sun, and silk that hardly moves |
| 0:06 | gold | she dances, and the silk begins to breathe |
| 0:18 | gold | copies of light trail behind her |
| 0:36 | rose | one more dancer with every four beats, then all silk hangs still |
| **0:45** | gold | the first drop: every length is blown out at once |
| 1:03 | white noon | a flight round three dancers, then two rows |
| 1:21 | rose | a circle, and other clothes on every beat |
| **1:39** | blue, low | time nearly stands still, and she is made of silk threads that the wind carries off |
| 1:57 | white noon | the wah guitar runs through the silk as a wave |
| 2:15 | gold | a row, and one more dancer with every four beats |
| **2:33** | rose | the silk tears loose and flies in a ring round a whole crowd |
| 2:52 | dawn | she is alone, the silk sinks, and the name lies small on the stone |

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | her moves begin and end on it |
| Low to high sounds | how far each length leans, from the middle of the hall to its sides |
| Four beats | the whole hall breathes in and out once |
| Kick | the sun in the beams, and the camera comes a little closer |

## Values that worked

| Setting | Value |
| --- | --- |
| Lengths of silk | 20, each 1.15 m wide below and about 9 m long |
| Farthest lean | a little over 3 m at the hem |
| Rows of silk | 2.6 m to 9.2 m behind the dancer |
| Dancers in the last climax | 35 in the wide video, 25 in the tall one |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/silkhall.js`, with the moves in `MOVE_DICT` and the parts in `PART_LIST`
- **Kits for every dancing video:** `mvs-sp`, `song_visualizer/kit/dancing-dancer.js`, `dancing-plan.js` and
  `dancing-stage.js`

## Ideas for the next video in it

- Two dancers whose silks have two colours and get tangled in the solo.
- Rain on the windows, and the silk gets heavy and dark from below.
