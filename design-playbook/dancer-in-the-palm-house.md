# Dancer in the palm house

A short, round man with a yellow sweatband trains alone at night in an old glass palm house,
sees that nobody is watching, and dances as badly as he likes. The lamps on the iron ribs play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
a warm hall with plants, and an athlete who dances.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the lamps that play the song](effects/lights-that-play-the-song.md),
[the floor that rushes under us](effects/rushing-ground-and-camera-punch.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ground](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Nobody Is Watching | long video 1920 x 1080 and a Short 1080 x 1920 | in work |

## Inspiration

- **The words of the song:** "First day here and I hold it wrong" and "Do it bad, do it loud, do it bad, do it proud".
- **A real thing of the place:** the ribs of an old palm house repeat into the distance, and a lamp on each one makes
  long, even rows of light.
- **The colours:** warm gold, green leaves, dark blue glass, a coral red shirt.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the man's portrait | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the aisle, the dome and his other pictures from the portrait | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and dust | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the long aisle and the glass dome from below,** with every lamp lit.
2. **Make the dark twin of each by a script from the lit one** (`dark_from`).
3. **Let the aisle run away from us,** with the deep sounds near us and the high ones far off (`depth`).
4. **Let the rings of the dome spread** from the deep sounds in the middle.
5. **Let him look around first,** and dance only when he has seen that he is alone.
6. **Film the wobble on one leg.** He tips to one side, tips to the other and stands.
7. **End in the first sunlight** with both his arms up.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | in the aisle from near to far, in the dome from the middle outward |
| Loudness | how many lamps burn, and how bright |
| Beat | the pictures change, and he hops |
| "Do it bad, do it loud" | he wobbles on one leg, with drums and voice |
| Guitar solo | the lamps and the dance, no face |
| Last chorus | the fastest changes of the film |
| End | he stands in the morning sun |

## What to look out for

- **Small maker's marks appear on the shorts and the shirt.** Look at each picture at full size and paint out only the
  mark's own pixels.
- **A funny dance is easily laughed at.** Keep his face happy and sure of himself, and film him from the height of his
  chest, never from above.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/palmhall.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- An empty station hall at night, with one lamp over each platform.
