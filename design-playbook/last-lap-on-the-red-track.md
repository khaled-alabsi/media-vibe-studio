# Last lap on the red track

A sprinter with a long red braid runs the last lap of a race at dusk. Each of her steps lands on a beat, and the white lines of the lanes light up as far down the
track as the sound reaches.

It is built as the [sport film of photos](sport-film-of-photos.md), with moving scenes as in the [player in the empty arena](player-in-the-empty-arena.md). This page
holds what is new in it: a race with a beginning and an end, running steps that hit the beat, and lines that play the song.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Last Lap | 2:54, 1920 x 1080, and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=s6pBiqtHLys), [Short](https://www.youtube.com/watch?v=w3uVXaP4RDk) |

## Inspiration

- **The words of the song:** "They are ahead but I hear their fear / I saved my fire and the fire is here". So there are three rivals in front of her, and the bell of
  the last lap.
- **A race tells its story by itself.** The start, the rivals, the bell, the ribbon and the end on the ground need no word of explanation.
- **The lanes of a track** all run to one point, as rays of light do.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| Z-Image Turbo | draws the sprinter and her rivals, with pores and sweat on their skin | Apache 2.0 |
| MiniMax H3-Image | draws the runners again on straight lanes, from a picture we laid together | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the bell and the empty stadium | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| BEN3, on the model server | cuts the runners out, to lay them on the lanes | see the model server's record |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light, dust and lanes | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Write the race as a row of moments** and lay them on the song: she waits on the line, leaps on the first drop, chases the three, hears the bell where it is
   sung and once more before the solo, tears the ribbon on the last drop, and lies on the track when it is over.
2. **Draw the sprinter and each moment,** and the empty stadium twice, once with every lane line burning.
3. **Film nine moving scenes:** the sprint from the side, from the front and from behind, the same sprint with a shout, the start, the three rivals, the bell, the ribbon and her face.
4. **Read the steps off each scene.** Lay the feet of every third frame side by side, and write down the second in which a foot lands.
5. **Lay the landings on the beats** and let the scene run evenly between them.
6. **Check the tall frame by itself,** since a runner seen from the side soon leaves it.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | a foot of hers lands, in the quiet parts on every second one |
| Low to high sounds | each lane line is a sound of its own, and its light shoots towards us as far as the sound is loud |
| The last beats before the first drop | she waits on the line, then leaps up and over the lens |
| Quiet part | her face, with her eyes on the lens |
| "The bell is ringing, one lap to go", and the breath before the solo | a brass bell swings up in two beats and falls back in two |
| Last drop | the ribbon tears, and every line burns |

## Values that worked

- **A step per beat:** find the frame that looks most like an earlier one, which is two steps later. Loop over whole pairs of steps from a frame in which a foot lands.
- **Two speeds:** `paces: [0.5, 1]`, at 176 beats a minute.
- **The longest shot of each run in the fast parts:** 6 beats from the side and from behind, 8 with the shout, 10 from the front. The [clip would start again](effects/filmed-scenes-on-the-beat.md) after that.
- **A lane's width:** about 70% of the runner's height, measured where her foot stands.
- **White clothes:** turn the whole picture's light down to 0.86 and the lamps' beat to 0.25, or her shirt loses its folds.
- **The start:** eleven beats of stillness against three beats of leap.
- **Colours:** red ground, violet sky, white floodlight, and white and pink in the lines.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| She and her rivals ran across the track into the grass, since the picture model ends the lanes a few steps ahead | the runners are cut out and laid over an empty track whose lanes run to one far point, one runner in the middle of each lane, and the model draws that picture again |
| A photo of her stood still in the middle of the race | the photo is gone, and every picture of her moves |
| The same steps came twice in one shot | the picture changes before the clip starts again |
| Marks grew on her shirt at the ribbon | "one piece of plain white cloth, blank" in the prompt, and another seed |
| Boards with letters behind the start and the ribbon | darkened in every frame (`darken`) |
| Water dripped from the bell | a new picture and a new scene of a dry bell |
| Her mouth opened while she stared | "lips closed and pressed tightly together the whole time, no teeth" in the prompt |
| A strip along the lower edge looked pulled long in a near view | the camera now stays inside a moving scene (`keepInside`) |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/redtrack.js`
- **Pictures and moving scenes:** `mvs-sp`, `song_visualizer/assets/redtrack-*.webp`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- One rival who falls back with each chorus, until nobody is in front of her.
- Another race with a line to follow: a swimmer's lane, a row of rowing boats, a mountain road.
