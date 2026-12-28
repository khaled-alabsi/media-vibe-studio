# Grandmother under the cherry lanterns

A woman of eighty-two in a running dress with red poppies runs down an avenue of blossoming cherry trees
and leaves two young runners behind. Paper lanterns in the trees and over a garden play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
a bright evening in place of the night, and an athlete who wins with a wink.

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
  "Go, Gran! Go, Gran! Look at her fly!"
- **A real thing of the place:** paper lanterns hang along the avenues where people walk under the cherry blossom.
- **The mood:** funny and warm. Nobody laughs at her, and she knows how fast she is.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the woman's portrait | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the avenue, the garden and her other pictures from the portrait | Apache 2.0 |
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
5. **Film her pass.** Two young runners fall behind her, and she waves at them.
6. **Let her wink** before she lowers her forehead and stares.
7. **End under falling petals** with both her arms up.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | along the avenue from near to far, over the garden from the middle outward |
| Loudness | how many lanterns glow |
| Beat | the pictures change |
| "Too old? No! Too late? No!" | her face, without the band, until "Go!" |
| Guitar solo | the lanterns and the run, no face |
| Last chorus | the fastest changes of the film |
| End | she stands in the falling petals |

## What to look out for

- **Clothes from the song's words must still be sport clothes.** The flowered dress of the song becomes a sleeveless
  running dress with the same flowers, with black shorts under it.
- **FLUX.2 klein makes old skin smooth when it draws a portrait again.** Change the clothes in the portrait with MiniMax
  H3-Image, and let klein draw only the pictures in which she is farther away.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/blossomrun.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- The same avenue in autumn, with red leaves in place of the petals.
