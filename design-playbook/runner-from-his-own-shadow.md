# Runner from his own shadow

A big heavy man gets up at night, ties his shoes and runs from his own black shadow under a long bridge.
The lamps on the bridge's pillars play the song, and at first light the shadow lies small beside him.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[runner through the rain tunnel](runner-through-the-rain-tunnel.md). This page holds what is new in it:
a shadow as the second character, and a dark thing of the words that is never shown as what it is called.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the lamps that play the song](effects/lights-that-play-the-song.md),
[the road that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the steps on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the road](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Black Dog | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=wt9waBBpzvg), [Short](https://www.youtube.com/watch?v=Eo235LIPxl8) |

## Inspiration

- **The words of the song:** "He sat on my chest for a year and a day" and "Tonight I got up and I put on my shoes".
- **The black dog:** the words mean a dark mood. No dog is seen, because the mood is his own: it is his shadow.
- **The bridge of the song:** "Is he still behind you?" "No. He's walking beside me now."
- **The colours:** black, white and grey, and one red, his old sweatshirt.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the man and the bridge | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws more moments of him from his portrait, and takes a fault out of an accepted picture | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and dust | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the bridge twice with the same camera,** once with an upright lamp burning on every pillar and once with
   all lamps off. Tell the kit where the row of lamps begins and ends (`depth`), and each pair burns for one sound.
2. **Draw his portrait,** then every moment from it. Put one hard white light behind or beside him in each picture,
   because this light gives him the long black shadow.
3. **Draw the giant on the wall as his shadow.** The words "his own shadow, sharp, deep black and gigantic" and the
   same stance as his give one man and one shadow, never two men.
4. **Film the wall with a camera that stands still.** He raises both fists, and the shadow raises them with him.
5. **Film him on his bed the other way round.** He looks at us and lets his head sink. The film plays the clip
   backwards, and he raises his head.
6. **Measure the steps of each run** and lay one step on each beat, one on every second beat where the song is quiet.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | the pairs of lamps, the deep sounds near us, the high ones far off |
| Beat | a foot lands |
| Quiet parts | he takes one step on every second beat |
| Drop | the whole bridge is lit at once, then the song plays its lamps again |
| "He sat on my chest" | he sits bent on his bed, and the shadow stands over him |
| "I put on my shoes" | he pulls the laces tight on the second beat of the shot |
| "He's walking beside me now" | he walks in the morning light, his shadow small and soft beside him |

## Values that worked

- **The run toward us:** twelve steps from second 0.1 to 4.45 of the clip.
- **The run away from us:** eight steps from second 0.4 to 4.61.
- **Two speeds:** `paces: [0.5, 1]`. The song has 143 beats a minute.
- **The giant raises its fists:** second 1.1 to 3.6.
- **The laces:** they are tight at second 1.25 of the clip.
- **The shout:** fourteen steps from second 0.17 to 4.33.
- **The flight back from the wall:** it starts near his chest and ends on the whole man, second 0.1 to 4.7.
- **His face:** it moves only a little, so a shot plays 3 seconds or more of its clip, or it looks like a photo.

## What to look out for

- **White spots on dark cloth,** here on the bed, are easy to miss in a small picture. Look at the clip in full size
  and name their place in `clean`, and the packer paints them out.
- **A mark that moves while the camera flies,** here a small sign on his trousers, needs its place at several
  seconds. Name them in `clean_moving`, and the packer paints it out along this path. Look at every fourth picture
  afterwards, because a place read two pictures too early leaves the mark standing.
- **A clip that shows a face near starts from a picture in which the face is large.** Otherwise the face becomes
  somebody else's once it comes near.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/shadowbridge.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- A boxer whose shadow hits back, or a dancer whose shadow is a beat ahead of her.
