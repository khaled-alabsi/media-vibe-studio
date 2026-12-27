# Rope waves in the hall of light

A woman beats two heavy ropes into waves in a huge concrete hall. Frames of white light stand one behind the other, and each turns red while its own sound is loud.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the [player in the empty arena](player-in-the-empty-arena.md). This page
holds what is new in it: light that beats like a heart, for a song that is nearly without words.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Heartbeat One Eighty, long video | 3:01, 1920 x 1080 | https://www.youtube.com/watch?v=Mfvyt11bEtU |
| Heartbeat One Eighty, Short | 3:00, 1080 x 1920 | https://www.youtube.com/watch?v=O-VIMv1N9i0 |

## Inspiration

- **The title of the song:** a heart that beats 180 times a minute. The lights turn from white to red with each beat, as a heart fills. No heart is shown.
- **Few words:** "Let it go" and "Alive, alive". So one exercise carries the film, and she sits down by the wall once and goes on.
- **Heavy ropes:** an exercise whose movement is a wave, as a sound is.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| Z-Image Turbo | draws the athlete, with pores and sweat on her skin | Apache 2.0 |
| FLUX.2 klein 4B | draws the hall and the tunnel of light, once white and once red | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License, credit "Powered by MiniMax H3" |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures and light | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the tunnel of light frames from its middle,** so that they get smaller towards one point. Draw it once white and once red.
2. **Tell the kit where the frames begin and end and how fast they get smaller** (`depth`), so that each frame gets a sound of its own.
3. **Draw the hall with tubes on its walls** the same way. There the red climbs up the tubes.
4. **Draw the athlete and her moments:** portrait, the ropes from the front, the ropes from the side, a sprint, sitting by the wall, a shout.
5. **Film the ropes with both of her hands on them the whole time,** and look at every fourth frame: a rope must run from her hand to the floor in each of them.
6. **Lay the quiet part out as one breath:** she sits by the wall with closed eyes, opens them, closes both fists, and runs.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | the ropes hit the floor |
| Low to high sounds | the frames of light, from the near ones to the far ones, and the tubes on the walls |
| Drop | the light blows out the picture, and all lamps burn red for a second |
| "Alive, alive" | she sits by the wall and breathes, then her eyes open |

## Values that worked

- **The ropes from the front:** the whole swing of both arms lasts 2.08 seconds of the clip and fills four beats, `[[0, 0.87], [4, 2.95]]`.
- **The ropes from the side:** her far arm pulls every 0.42 seconds of the clip, once on each beat, `[[0, 1.7], [6, 4.2]]`.
- **Shots:** every four beats in the loud parts, every eight in the low ones, and every two at the very end.
- **Red light:** all lamps burn red for about a second after the first beat of each great moment, then go back to white.

## What to do differently next time

- Show the shout inside a training scene. Here it is a scene of its own.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/heartropes.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Another exercise that is a wave by itself, such as a skipping rope, swimming, or a sheet of water that a runner splashes up.
