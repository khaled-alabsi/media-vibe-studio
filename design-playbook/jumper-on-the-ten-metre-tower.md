# Jumper on the ten metre tower

A tall, thin man of about fifty with a big moustache climbs a diving tower with knocking knees and jumps all the same.
Lamps in the floor of the pool and on a stone grandstand play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
a view straight down, and fear as the story of the film.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the lamps that play the song](effects/lights-that-play-the-song.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ground](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Scared and Doing It | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=SKmyWPLCKmA), [Short](https://www.youtube.com/watch?v=lJj_vct82eQ) |

## Inspiration

- **The words of the song:** "Ten metres up and the pool looks small" and "I asked the brave how they feel inside, they
  said, my dear, we are terrified".
- **A real thing of the place:** from a high tower the lit pool looks like a small bright stage.
- **The mood:** he is afraid each time and jumps each time.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the man's portrait | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the pool, the grandstand and his other pictures | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and mist | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the pool** and the stone grandstand from the front, with every lamp lit, then their dark twins.
2. **Find the lamps:** `find_lamps.py` counts 93 in the pool and 34 on the grandstand. Each one burns whole with its own
   sound, the deep sounds in the middle, and the water and the stone round it glow with it.
3. **Let the grandstand climb** from step to step, the louder the higher.
4. **Tell the way up in pieces:** the ladder, the knees, the edge.
5. **Put the jump on the word "Jump!".** He swings his arms and is gone behind the edge, and the water answers.
6. **Fly the camera from his back to his face** while he stands at the edge, so the depth in front of him is seen.
7. **End in the pool,** where he stands with both arms up.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | in the pool and on the grandstand from the middle outward |
| Loudness | how far the light spreads |
| Beat | the pictures change |
| "One toe over, two toes over" | the camera round him at the edge, his shaking knees and his shout, with one guitar and the voice |
| "Jump!" | he is gone, and the whole band comes in |
| Guitar solo | the lamps, no face |
| End | he stands in the pool with both arms up |

## What to look out for

- **FLUX.2 klein copies the background of the portrait into every picture,** so the pool stands behind him on the
  ladder. Give it only his head, cut out on plain grey.
- **He stands on a low block beside the water** when the look shared by all pictures names the pool and the tower. Give
  the pictures high in the air a look that names only the sky and the treetops far below.
- **His toes from straight above fill the picture as two giant feet that point at each other.** Leave such a shot out. The
  film shows him whole at the edge instead.
- **Straight stripes of light cut the lamps in the water in half.** Give the pool and the grandstand their `lamps`.
- **The dark twin of the steps gets a new handrail.** Lay both pictures side by side and paint the rail out.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/tentower.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- A cliff over the sea at night, with boats whose lamps play the song.
