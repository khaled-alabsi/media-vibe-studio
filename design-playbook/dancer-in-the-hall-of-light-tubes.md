# Dancer in the hall of light tubes

A young woman with platinum blond hair dances to techno in a black hall whose light tubes play the song. Each part of the
song shows more of her: her outline, then one dancer, a row, a body of sparks, a circle, and at the end a whole crowd.

Dancing music is the style, whose steps are in [its own file](../agent-context/styles/dancing-music.md). How she is filmed,
cut out and lit stands with its code in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Ten Thousand Hands | 2:55, 1920 x 1080, and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=FgJF_VvTlOg), [Short](https://www.youtube.com/watch?v=rn0zPeZ9sdI) |

## Inspiration

- **The song:** techno without singing, about ten thousand hands. One dancer therefore becomes many.
- **A real place:** a dark club hall with a wet floor, lamps under the roof and light tubes along the wall.
- **Left out:** gates and frames of light, which look like doors.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer's standing photo | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances after the moves of a guide clip | MiniMax H3 Community License |
| BEN3 | cuts her out of each clip | MIT |
| three.js and shaders of our own | build the hall, the light, the copies and the sparks | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

Only the moves come from the guide clips. Their pictures and their sound never stand in the video.

## Steps

1. **Film five dances of about five seconds** that differ at first sight: wide arms, kicks, steps, hips, and one from near
   that shows her from the hair to the shins.
2. **Cut her out of each clip and find the moves.** Every move becomes a loop of 2, 4 or 8 beats.
3. **Build the hall.** 74 tubes stand in three half circles behind her, ten lamps hang under the roof, and the floor is
   black and wet with the mirror image of all of it.
4. **Divide the song at its drops,** and write for each part the colours, the shots, the move, and how many dancers one sees.
5. **Draw stills of each part** in both shapes, and look at them at full size.
6. **Draw the whole film small with the song,** and look at two frames of every second.

## The parts of the first video

| From | Colours | What one sees |
| --- | --- | --- |
| 0:00 | ice blue | her dark outline sways |
| 0:07 | ice blue | the light finds her, and she takes small steps |
| 0:15 | green and violet | she comes near, with wide arms |
| 0:22 | green and violet | copies of light trail behind her |
| **0:30** | pink and blue | five dancers, each one beat later than the one beside her |
| 0:44 | white | time nearly stands still, and she is made of sparks |
| 0:59 | green and violet | two mirrored dancers, then a row of seven |
| 1:15 | pink and blue | a circle of dancers turns, and a giant of light dances behind it |
| 1:29 | ice blue | she is alone again, dark and slow |
| 1:43 | fire | a tail of fire-coloured copies follows her |
| 1:58 | white | one more dancer steps in with every four beats |
| **2:13** | fire, then pink | a crowd of 46 dances as one body |
| 2:49 | ice blue | she is alone, the tubes go out, and the name lies small on the floor |

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | her moves begin and end on it, and the pictures change every eight or four beats |
| Low to high sounds | the tubes, from the middle to both ends |
| Loudness | how high and how bright each tube burns |
| Kick | a ring of light runs over the floor, she gets brighter, and the camera comes a little closer |
| Snare | the lamps under the roof flash |
| Drop | the colours and the number of dancers change on its first beat |

## Values that worked

| Setting | Value |
| --- | --- |
| Length of a shot | 8 beats, and 4 for the near ones in the loud parts |
| Dancers at once | 1, 2, 3, 5, 7, 8, 12, 16 and at most 46 |
| Copies in a trail of light | 5 to 10, each 0.13 to 0.35 beats late |
| Slow time | a quarter or half of the song's pace |
| Colours | five sets, and never the same one in two parts next to each other after the first 30 seconds |

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| Her face was smeared in the near pictures | a clip of its own for them, filmed from nearer, with open eyes and a small smile |
| The dance seemed slow in the loud parts | shots of four beats there |
| The giant lost her head or hid behind a dancer | she only stands in views from far away and slightly above |
| Hands were cut off at the edge of the clip | a guide clip with free space round the dancer |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/clapcrowd.js`, with the moves in `MOVE_DICT` and the parts in `PART_LIST`
- **Kit for every dancing video:** `mvs-sp`, `song_visualizer/kit/dancing-dancer.js`
- **Scripts:** `film_listed_scenes.py`, `cut_out_dancer.sh` and `pack_moving_scenes.py` in `scripts/song-videos/` of this
  repository

## Ideas for the next video in it

- Another stage for another song, with the same dancer: a roof in the rain, or a desert at night.
- Two groups of her that answer each other when the song has two voices.
