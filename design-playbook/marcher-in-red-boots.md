# Marcher in red boots

A trained man of twenty-eight marches in loud red boots down the street of a fishing village,
a little farther each day, until he reaches the sea. The lamps over the doors and the buoys on the bay play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
an athlete who walks, and boots that are the drums of the film.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the lamps that play the song](effects/lights-that-play-the-song.md),
[the street that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ground](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Small Steps Loud Shoes | long video 1920 x 1080 and a Short 1080 x 1920 | in work |

## Inspiration

- **The words of the song:** "On Monday morning I reached the gate, on Tuesday morning I reached house eight!" and
  "Stomp! Stomp! Hear me come!"
- **A real thing of the place:** in a village street each house has its lamp, so the lamps count how far he has come.
- **The colours:** white walls, a violet sky before sunrise, a violet running top and the red of the boots.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the man's portrait and every other picture of him from it | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the street and the bay | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and mist | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the street and the bay with every light on,** then the dark twin of each from the lit picture.
2. **Let the lamps over the doors run away from us,** with the deep sounds near us and the high ones far off (`depth`).
3. **Let the buoys climb over the bay** from the deep sounds in the middle, the louder the farther out.
4. **Film the boots close.** Their steps open the song and come back at each "Stomp!".
5. **Let him stop once.** He hangs over his knees and breathes, then he pushes himself up.
6. **Give the beach to the end alone,** with the sun behind him and both his arms up.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | in the street from near to far, on the bay from the middle outward |
| Loudness | how many lamps and buoys burn |
| Beat | the pictures change, and a boot hits the ground |
| "To the gate! To the tree! To the sea?" | the boots, without the band |
| Guitar solo | the lamps and the march, no face |
| Last chorus | the fastest changes of the film |
| End | he stands at the sea at sunrise |

## What to look out for

- **A third boot lies on the street** when the words speak of a lifted sole. Look at the whole ground, and copy a clean
  piece of the street over it.
- **A small maker's mark appears on trousers and shirts.** Look at the clothes at full size, and paint out only the
  mark's own pixels, since a box that reaches past the cloth spoils its edge.
- **The athlete does not make one want to train.** The first draft had a heavy woman of about sixty-two here, after five
  films with broad women. Lay the portrait beside those of the films before and after it before you draw anything else.
- **A camera that circles the marcher smears the houses into streaks** in every take, since the straight walls close by
  have to turn. Show the march from the front and from behind instead.
- **The beach shows the village street** when both share one look. Give the beach words of its own.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/seasteps.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- A neighbour joins him at each house, until the whole street marches.
