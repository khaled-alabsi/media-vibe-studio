# Cyclist between fires

A round, strong woman rides a heavy old bicycle up a vineyard hill before sunrise and will not give in.
Hundreds of small fires burn between the vines to keep the frost away, and they play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
an equalizer of open fires in two pictures, and an athlete who gets off and pushes.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the fires that play the song](effects/lights-that-play-the-song.md),
[the road that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the road](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| One More Stupid Hill | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=5_3v--SWivw), [Short](https://www.youtube.com/watch?v=nWF51HaTMt0) |

## Inspiration

- **The words of the song:** "There's a mountain here in a hill's disguise" and "Push! Push! Don't look up!"
- **A real thing of the place:** growers burn fires in tins between their vines on nights with frost, which puts
  long, even rows of lights on a dark hill.
- **The colours:** the blue hour before sunrise, orange fire, a tomato red jersey and a mint green bicycle.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the woman, alone, on her bicycle and beside it | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the hill and the road with their fires, and her shout | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and smoke | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw two places with fires,** the whole hill seen from across the valley in clear air, covered with hundreds of small
   points of fire, and the road that climbs between the vines. Take the fires out of the hill's picture by a script
   (`fires_out`), and draw the road a second time with a black lid on every tin.
2. **Let the hill climb with the song.** Its rows of fires burn upward from the deep sounds in the middle, the louder
   the higher. The rows fan out over the round hill, so give the shot the point where they would meet (`fan`), or
   upright strips of light cut through them.
3. **Let the road run away from us.** The pairs of fires beside it burn with the deep sounds near us and the high ones
   at the far end (`depth`).
4. **Film the climb from the front, from behind and close at the legs,** standing on the pedals.
   Measure one turn of the pedals in each clip and lay one stroke on each beat. The song has 103 beats a minute, and a
   turn takes 1.46 seconds from the front, 1.88 from behind and 2.83 close at the legs, so the legs get a stroke on every
   second beat in the quiet parts.
5. **Film her beside the bicycle for "Push! Push!".** Her head hangs down first, then she raises it and stares at us.
6. **Give the top to her alone:** both arms up in the first sun, over a sea of mist.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | on the hill from its middle outward, on the road from near to far |
| Loudness | how high the fires climb on the hill |
| Beat | the pictures change |
| "Push! Push!" | she pushes the bicycle, then stares at us |
| Guitar solo | only the fires and the ride, no face |
| Loud parts | she pedals twice as fast |
| Last chorus | the fastest changes of the film |
| End | she stands on the top in the first sun, then the name lies on the road |

## What to look out for

- **A picture model seats her on the bicycle she pushes.** Say on which side of the picture the bicycle is, that its
  saddle is empty, and that both her feet are on the asphalt.
- **A cyclist from behind gets both feet at one height,** which no pedals allow. Draw that picture with MiniMax H3-Image
  and look at the pedals at full size.
- **The sleeves grow from picture to picture.** Name their length each time, or give the finished picture back and ask
  for short sleeves only.
- **A camera that comes closer cuts off the helmet** when her head is near the picture's top. Hold the top edge still
  (`isTopHeld`) and let only the lower part leave the picture.
- **The name on the road never shows** when the film's last scene ends with the sound. End that scene about three
  seconds before the song is over, and paint the name no wider than the road.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/firehill.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Runners who carry the fire from one tin to the next.
