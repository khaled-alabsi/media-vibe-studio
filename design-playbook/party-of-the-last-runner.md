# Party of the last runner

A very tall woman full of mud comes in last, long after everybody has gone home, and has a party of her own.
The strings of party lamps over the empty street and the market square play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
strings of lamps over a street and a square, and an athlete who celebrates instead of fighting.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the lamps that play the song](effects/lights-that-play-the-song.md),
[the street that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ground](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Last Place Party | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=iCnsa1pcQ64), [Short](https://www.youtube.com/watch?v=-v_ZULWY9V4) |

## Inspiration

- **The words of the song:** "They folded the chairs, they rolled up the line" and "Who finished? I finished!"
- **A real thing of the place:** after a town's race the lamps still hang over the street when the last runner
  comes in.
- **The mood:** she is not sad about the last place, and the lamps stay on for her alone.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the woman's portrait | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the street, the square and her other pictures from the portrait | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and dust | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw two places under strings of lamps,** the main street and the market square, both empty.
2. **Make the dark twin of each by a script from the lit one** (`dark_from`), since a picture model leaves some of the
   lamps burning.
3. **Let the street run away from us.** The lamps near us burn with the deep sounds, those at its far end with the high
   ones (`depth`).
4. **Let the square's lamps climb** from the deep sounds in the middle outward and upward, the louder the higher.
5. **Open on the paper horn,** which she blows before the band starts.
6. **Let her jump in the chorus** and run in the verses, so the two parts of the song look different.
7. **End on the square** with a paper crown and both arms up.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | in the street from near to far, on the square from its middle outward |
| Loudness | how many lamps burn, and how bright |
| Beat | the pictures change |
| "Who finished? I finished!" | her face and the street, without the band |
| Guitar solo | the lamps and her jumps, no face |
| Last chorus | the fastest changes of the film |
| End | she stands with her crown under all the lamps |

## What to look out for

- **A picture model fills an empty street with people.** Write that there are no walkers and that everybody has gone
  home, and look at the far end of the street at full size.
- **A runner gets a third foot.** Ask for exactly two feet, and count them in every picture.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/lastlamps.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- The lamps go out one string after the other as she walks home.
