# Runner in the green wave

A man runs alone down a wide wet avenue at four in the morning. All traffic lights are red, and each row turns green while its own sound is loud.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the [player in the empty arena](player-in-the-empty-arena.md). This page
holds what is new in it: an equalizer that runs into the depth of the picture, and running filmed from the front and from behind.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Four A.M. Animal | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=5y-Qcn_Ie1Q), [Short](https://www.youtube.com/watch?v=B9HGLfp69QU) |

## Inspiration

- **The words of the song:** "Red light, green light, I don't slow down", "City's asleep and the street is mine". The avenue and its lights stand there.
- **The breakdown:** "What are you running from?" "Nothing" "It's running from me". He stands before the red lights and turns round to us.
- **The animal is only in him.** None is seen.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| Z-Image Turbo | draws the runner, with pores and sweat on his skin | Apache 2.0 |
| FLUX.2 klein 4B | draws the empty avenue, once red and once green | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and mist | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the avenue from the middle of the road,** so that the lights run to one point far off. Draw it with every light red, then the same picture with every light green.
2. **Tell the kit where the row of lights begins and ends** (`depth` of the shot). It gives the deep sounds to the near lights and the high ones to the far lights.
3. **Draw the runner in running clothes and his moments:** portrait, a stride from the front, a stride from behind, a leap over a wall, a shout and a look over his shoulder.
4. **Lay all these pictures side by side before you film them.** Each one shows deep night and an empty street. FLUX.2 klein turns a dusk picture into night
   and takes the cars out, and the man stays the same.
5. **Film the running from the front and from behind,** with the camera flying along at his speed. Write "left knee up, right knee up" and "about four quick steps every second"
   into the words.
6. **Measure his steps and lay one on each beat,** one on every second beat where the song is quiet. Change the picture before the clip starts again.
7. **Film the leap from the picture in the air:** he drops from the wall, lands, and sprints at us. The landing lies on a beat.
8. **Film the shout as a run too,** from a picture that shows him from the hips up, so that his face stays his own.
9. **Film the turn as a turning away** and play it backwards, so that it ends on his face.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | the rows of traffic lights, from the near ones to the far ones, turn from red to green |
| Drop | the whole avenue jumps to green at once |
| Quieter beats before a drop | his face, or the avenue alone |
| "It's running from me" | he turns round to us |

## Values that worked

- **A run:** 5 seconds filmed at 1248 x 704, with the camera at his speed. He makes a step every 0.5 seconds from the front, every 0.37 seconds from behind and every 0.44 seconds
  while he shouts. The song has a beat every 0.43 seconds.
- **The leap:** "within half a second both his feet hit the wet street" and "the camera flies backward in front of him" in the words keep him whole in the picture.
- **Wet asphalt** doubles every light, so the equalizer fills the lower half of the picture too.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/greenwave.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Another row that runs into the depth: lamps along a railway, rings of light in a tunnel, buoys on a dark river.
