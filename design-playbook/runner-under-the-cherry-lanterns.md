# Runner under the cherry lanterns

A trained runner races down an avenue of blossoming cherry trees until somebody much older overtakes her.
She looks after her, laughs and runs on. Paper lanterns in the trees and over a garden play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
a bright evening in place of the night, and a rival whom only the song's words and the runner's eyes show.

Its effects have pages of their own, with their code: [petals, dust and mist](effects/embers-dust-mist-and-wind.md),
[the lanterns that play the song](effects/lights-that-play-the-song.md),
[the avenue that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ground](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Grandma Beat Me | long video 1920 x 1080 and a Short 1080 x 1920 | in work |

## Inspiration

- **The words of the song:** "I led the pack, I was feeling great, then a flowered dress went by at eight!" and
  "I caught my breath and I asked her how".
- **A real thing of the place:** paper lanterns hang along the avenues where people walk under the cherry blossom.
- **The mood:** funny and warm. The runner is strong, and she takes her defeat with a laugh.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the runner's portrait and every picture of her from it | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the avenue and the garden | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and petals | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the avenue and the garden with every lantern lit,** in the last light of the evening.
2. **Draw the dark twin with the lit picture as its model.** Under a bright evening sky this looks better than the script
   that darkens the lamps.
3. **Let the avenue run away from us,** with the deep sounds near us and the high ones far off (`depth`).
4. **Let the garden's lanterns climb** from the deep sounds in the middle, the louder the higher.
5. **Film the moment she is overtaken on her face alone.** Her eyes follow somebody from the side to the front, then she
   laughs and runs harder. The rival never comes into the picture.
6. **Let her stop once.** She hangs over her knees and breathes, then she pushes herself up.
7. **End under falling petals** with both her arms up.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | along the avenue from near to far, over the garden from the middle outward |
| Loudness | how many lanterns glow |
| Beat | the pictures change |
| "Too old? No! Too late? No!" | she catches her breath without the band, and stands up for "Go!" |
| Guitar solo | the lanterns and the run, no face |
| Last chorus | the fastest changes of the film |
| End | she stands in the falling petals |

## What to look out for

- **A song about somebody very old needs no picture of them.** Show the other person of its story, a trained one, and let
  the words tell of the old one.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/blossomrun.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- The same avenue in autumn, with red leaves in place of the petals.
