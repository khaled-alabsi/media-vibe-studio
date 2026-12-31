# Swimmer over the rows of lamps

A big, strong swimmer is alone in an old swimming hall at night and swims one lane after the other.
Round lamps on the floor of the pool and on the galleries of the hall play the song.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[cyclist from lamp to lamp](cyclist-from-lamp-to-lamp.md). This page holds what is new in it:
an equalizer under water, and an athlete whose legs are hardly ever seen.

Its effects have pages of their own, with their code: [dust and mist](effects/embers-dust-mist-and-wind.md),
[the lamps that play the song](effects/lights-that-play-the-song.md),
[the movement on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the ground](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Quit Tomorrow | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=o6Gp27mUvtw), [Short](https://www.youtube.com/watch?v=c-V6pspelz8) |

## Inspiration

- **The words of the song:** "I've said it now for eleven years" and "Not now! Not now! Can't you see?"
- **A real thing of the place:** the lamps of an old pool stand in rows under the water, and each row is a line of light.
- **The mood:** she wants to stop with every lane and swims one more.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the swimmer's portrait | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the pool, the hall and her other pictures from the portrait | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and mist | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the floor of the pool and the galleries of the hall,** with every lamp lit and no swimmer.
2. **Make the dark twin of each by a script from the lit one** (`dark_from`).
3. **Give each row on the floor a sound of its own,** and let its light run towards us, the louder the nearer.
4. **Let the galleries climb** from the deep sounds in the middle, the louder the higher.
5. **Film her from the front, from behind and under water.** Each stroke lands on the beat.
6. **Let her hang at the edge in "Not now!",** then raise her head and pull her goggles down.
7. **End in the first morning light,** when she stands in the water with both arms up.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | on the floor row by row, on the galleries from the middle outward |
| Loudness | how far the light of a row comes towards us |
| Beat | the pictures change |
| "Monday? No! Tuesday? No!" | she hangs at the edge, until "Go!" |
| Guitar solo | the lamps and the strokes, no face |
| Last chorus | the fastest changes of the film |
| End | she stands in the water in the morning light |

## What to look out for

- **A picture model gives a swimmer three or four arms.** Choose poses in which each arm has a place of its own, such as
  both arms spread to the sides, and never let a hand touch her face.
- **"Under water" comes out as a swimmer on the surface.** Say first that the camera is under water and that everything
  in the picture is under water.
- **Lines appear on a bare cap,** where the model wants to print something. Ask for bare, shiny rubber.
- **The words of the filmed scene must name the stroke of its start picture.** A butterfly picture with words for the
  front crawl gives a stroke that is neither.
- **The close view cuts a swimmer off at the lower edge,** because she lies low in the picture. Give her strokes views
  of their own that look lower (`viewList`), and look at each one in both shapes.
- **Her breath stands on her cap like two ears** in the scene under water. Use only the seconds before the bubbles
  reach her head, here the first 1.2.
- **The lamps cut the walls of the hall into blocks.** Let the light of neighbouring lamps flow into one another
  (`curtain`), and start it at the foot of the lit wall (`seats`).
- **A camera that circles her tears the hall apart** and puts letters on her cap. Leave that scene out.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/nightlanes.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- An open lake at night, with lamps on buoys in place of the rows.
