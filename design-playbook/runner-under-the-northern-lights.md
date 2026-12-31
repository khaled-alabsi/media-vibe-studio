# Runner under the northern lights

A man runs alone at night over a frozen lake that is black as glass. The northern lights play the song:
each part of the sky burns green and violet as high as its own sound is loud. On every drop the whole sky
lights up, and his fist splits the ice.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[runner through the rain tunnel](runner-through-the-rain-tunnel.md). This page holds what is new in it:
a sky as the equalizer, a camera that flies from far behind him to his face, and how his face stays his own.

Its effects have pages of their own, with their code: [snow dust and mist](effects/embers-dust-mist-and-wind.md),
[the sky that plays the song](effects/lights-that-play-the-song.md),
[the ice that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the steps on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ice](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Cold Lungs | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=zM4fg0nYvVU), [Short](https://www.youtube.com/watch?v=4Ocjsgz6i3Y) |

## Inspiration

- **The words of the song:** "Breathe in ice, breathe out fire" and "Minus eleven, the lake is glass".
- **The bridge:** "Aren't you cold?" "I was. Then I started." The sky goes dark, and he stands alone under the stars.
- **The colours:** black ice, green and violet sky, and one warm orange light for his breath.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the runner | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the lake, and changes his clothes or his pose from an accepted picture | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and dust | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the lake twice with the same camera,** once under a sky full of northern lights and once under a dark one.
2. **Tell the kit where the sky begins** (`horizon`). It lights the sky from the hills upwards, one part for each sound.
3. **Draw his portrait,** then every moment from it: running toward us, running away, breathing, striking the ice.
4. **Draw the shout and the waiting man with his face large in the picture,** since these two clips show him near.
5. **Film the waiting scene the other way round.** The camera starts at his face and ends far behind his back,
   and the film plays the clip backwards.
6. **Measure the steps of each run** and lay one step on each beat, one on every second beat where the song is quiet.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | the parts of the sky, each as high as its sound is loud |
| Beat | a foot lands |
| Quiet parts | he takes one step on every second beat |
| Drop | the whole sky burns for a second, then the song plays it again |
| "Breathe in ice, breathe out fire" | his breath rolls out in orange light |
| "Aren't you cold?" | the sky is dark, and the camera flies from far behind him to his face |

## Values that worked

- **The run toward us:** six steps from second 0.083 to 4.083 of the clip.
- **The run away from us:** four steps from second 0.5 to 4.0.
- **Two speeds:** `paces: [0.5, 1]`. The song has 140 beats a minute.
- **The blow:** his fist hits the ice at second 1.75 of its clip, laid on the second beat of the shot.
- **The camera's flight round his slow run, from his face to his back:** second 0.1 to 4.7. A flight that started
  behind him came round to another man in other clothes.
- **The shout:** eight steps from second 0.54 to 4.54.
- **The sky:** `curtain: 0.3`, so that it fades out upwards as real northern lights do.
- **His white top:** `glowFrom: 0.92`, `lamp: 0` and `light: 0.86`, so that it stays cloth in the loud parts.
- **The flight from his back to his face:** second 4.7 back to 0.1.

## What to look out for

- **A face that is small or unseen in the first picture becomes somebody else's** once it comes near. Start the clip
  from a picture in which the face is large, and lay its last near face beside the portrait.
- **A changed picture keeps its faults.** FLUX.2 klein copied a dark spot on his shirt through two corrections.
  Draw the moment anew from the portrait instead, with his fists away from his chest.
- **His long sleeves get lost** when a picture is changed twice. Name them each time: "the white cloth covers both arms
  in one piece from the shoulders down to the wrists".

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/northlake.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Another sky that plays: lightning over a plain, or the beams of a lighthouse in fog.
