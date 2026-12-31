# Cyclist from lamp to lamp

A woman climbs a mountain pass on her bicycle at night, from one yellow lamp to the next.
The lamps play the song twice, along the road and on the whole mountain seen from far away.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[runner through the rain tunnel](runner-through-the-rain-tunnel.md). This page holds what is new in it:
a mountain whose road is an equalizer, and pedal strokes on the beat.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the lamps that play the song](effects/lights-that-play-the-song.md),
[the road that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the strokes on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the road](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Lamp to Lamp | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=vAp_kLnSpVc), [Short](https://www.youtube.com/watch?v=bBEX0kRVDJM) |

## Inspiration

- **The words of the song:** "Just give me one light at the next bend" and "I count the yellow, I don't need to speak".
- **The turn of the song:** "The lights went out." "And?" "I knew the way." Every lamp is dark there, and she
  stands alone under the stars.
- **The colours:** deep blue night, yellow lamps, and one plum purple, her jersey.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the woman, the road and the mountain | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws more moments of her from her portrait, and the places with their lamps off | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and dust | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the road twice with the same camera,** once with every lamp burning and once after a power cut.
   The lamps stand in pairs that get smaller to one point, and each pair burns for one sound.
2. **Draw the mountain twice from far away,** its road in long flat bends with many lamps from the foot to the top.
   Tell the kit where the lamps begin and end (`seats`), and they burn from the foot upwards as high as the sound is loud.
3. **Draw a cyclist from behind with MiniMax H3-Image.** FLUX.2 klein hangs both feet at the same height.
4. **Film the ride from the front, from behind and close on the legs.** The camera keeps her at the same size.
5. **Measure the pedal strokes.** Look at the pictures one after the other for the moment a foot is lowest, and lay
   one stroke on each beat.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | on the road the pairs of lamps, the deep sounds near us and the high ones far off |
| Loudness of each sound | on the mountain the lamps, from the foot upwards |
| Beat | a pedal goes down |
| Quiet parts | a pedal goes down on every second beat |
| "The lights went out" | every lamp is dark, and the camera flies round her while she waits |
| Last chorus | she stands on the top at first light and throws both arms up |

## Values that worked

- **The climb toward us:** eight strokes from second 0.19 to 3.98 of the clip.
- **The ride away from us:** eight strokes, a foot down at second 0.15, 1.54 and 4.63.
- **Her legs:** three slow strokes, a foot down at second 0.2, 1.58, 2.92 and 4.17, each laid on two beats.
- **The shout:** ten strokes from second 1.08 to 4.63.
- **The flight round her in the dark:** the clip from her face to her back, played backwards from second 4.7 to 0.1.
- **The summit:** she lowers her arms in the clip, and played backwards from second 2.9 to 0.1 she throws them up. A tall
  video has a tall clip of its own there, since the middle of the wide one leaves out both fists.
- **Two speeds:** `paces: [0.5, 1]`. The song has 138 beats a minute.
- **One night for both roads:** `"same_night": {"road-dark": "road-lights"}`, since the dark road was teal and the lit one
  indigo.

## What to look out for

- **A lamp that passes her changes the colour of her clothes.** In the ride away from us the purple turns pink after
  second 3, so its shots end before.
- **A clip that shows a face near starts from a picture in which the face is large.** Otherwise the face becomes
  somebody else's once it comes near.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/passlamps.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- A skier who comes down a slope at night between two rows of torches.
