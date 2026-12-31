# Strongman before the furnaces

An enormous strongman trains at night in an old foundry. A wall of furnace mouths plays the song:
each column is a sound, and its fires burn from below as high as the sound is loud.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the
[player in the empty arena](player-in-the-empty-arena.md). This page holds what is new in it:
a wall of fire as the equalizer, a lift and a hammer blow on the beat, and exercises that get faster
where the song does.

Its effects have pages of their own, with their code: [embers and mist](effects/embers-dust-mist-and-wind.md),
[the furnaces that play the song](effects/lights-that-play-the-song.md),
[the lift and the hammer on the beat](effects/filmed-scenes-on-the-beat.md) and
[the name on the floor](effects/name-painted-on-the-ground.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Iron Prayer | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=NQ8DGf9rVbE), [Short](https://www.youtube.com/watch?v=jDCiIMZrxZQ) |

## Inspiration

- **The words of the song:** "Iron, hear my prayer", "Load it, load it, load it, more".
- **The gap before the drop:** the kick is gone and the bar does not move. On the drop it comes up.
- **The breakdown:** "Pull. Hold. Rise." He kneels behind the bar and raises his head.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the strongman, the wall and the aisle | MiniMax H3-Image Community License |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and sparks | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw a wall of furnace mouths from the front,** in rows and columns, once with every fire burning
   and once with all of them dark.
2. **Draw an aisle with furnaces on both sides** that runs to one point, lit and dark too.
3. **Tell the kit where the lowest and highest fires lie** (`seats`),
   and where the nearest and farthest furnaces of the aisle stand (`depth`).
4. **Draw his moments:** the bar in his hands, the bar on the floor, his hands close by,
   the hammer behind his shoulder, kneeling, from behind, and his portrait.
5. **Film the lift from its highest point downwards** and play it backwards, so that his head stays whole.
6. **Film the lift a second time in the tall shape,** where the wheels of the bar leave the picture.
7. **Film two blows of the hammer in one scene.** One swing from blow to blow then repeats without a seam.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | the columns of the wall, and the furnaces of the aisle from the near ones to the far ones |
| Beat | the bar comes up in two beats and goes down in two, and the hammer hits the tire |
| Quiet parts | the lift and the blows run at half speed |
| Drop | every furnace burns for a second, then the song plays them again |
| "Pull. Hold. Rise." | he kneels in the dark and raises his head |

## Values that worked

- **The lift:** four beats run from second 4.1 down to 0.2 and back to 4.1.
- **The hammer:** the blow lies at second 0.81, and four beats run from second 0.4 to 3.23.
- **Two speeds:** `paces: [0.5, 1]`, half speed in the quiet parts.

## What to look out for

- **The aisle in the tall video:** its middle shows only the empty floor.
  Point the camera at one row of furnaces, once the left one and once the right one.
- **Hands close by in the tall video:** show one whole hand instead of the halves of two.
- **His head near the upper edge:** hold the top of the picture (`isTopHeld`) in every lift and blow.
- **An apron and an anvil make him a smith.** The sledgehammer on a tire keeps the hammer of the song
  and is training.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/anvilhall.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and
  `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Another wall that burns: the windows of a glass works, or the ovens of a night bakery.
