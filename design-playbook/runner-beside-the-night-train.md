# Runner beside the night train

A man of about fifty-five in a dark wool coat has let the last train go and runs home beside the tracks. The lamps along the rails burn while their sound is loud, and the windows of a passing train light up as high as each sound reaches.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the [player in the empty arena](player-in-the-empty-arena.md). This page
holds what is new in it: two things of the place that play the song, and runs whose every step lands on a beat.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Last Train Gone | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=M3cNwf0ozcI), [Short](https://www.youtube.com/watch?v=vf37hpqQsR0) |

## Inspiration

- **The words of the song:** "Tail lights fade at the end of the track", "Tie my laces, zip up my coat", "They said take a taxi, I said I'm fast".
- **The breakdown:** "Did you miss it?" "No" "I let it go". He looks at us, then after the train that is gone.
- **The way home as a race.** Nobody else runs, since he only runs against the train that has left.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| Z-Image Turbo | draws the runner, with pores and sweat on his skin | Apache 2.0 |
| FLUX.2 klein 4B | draws the empty track and the train, each once dark and once lit | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and mist | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the track from the middle between the rails,** with lamp posts on both sides that run to one point. Draw it once with every lamp burning and once with all of them dark.
2. **Draw the side of a train from close by,** so that only its wall with rows of windows is seen. Its windows are once dark and once golden, with nobody behind them.
3. **Tell the kit where the lamps begin and end** (`depth`) and where the lowest and highest windows lie (`seats`).
4. **Keep him off the rails.** He runs on a road or a path beside the track, behind a fence, since nobody should copy a run between the rails.
5. **Draw his moments:** portrait, a stride, a race beside the train, from behind, the zip of his coat, a look back, a shout.
6. **Film the runs with the camera at his speed.** Measure one stride in each scene, then repeat whole strides so that a foot lands on every beat.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Low to high sounds | the lamps along the track, from the near ones to the far ones, and the windows of the train from below upwards |
| "Zip up my coat" | he closes his coat up to the neck |
| "Did you miss it?" "No" | he looks at us, then after the train |
| Drop | every lamp and every window burns for a second, then the song plays them again |
| Last drop | he races the train |

## Values that worked

- **From the front:** eight beats run from second 0.71 to 4.29.
- **From behind:** six beats run from second 0.25 to 4.25.
- **Beside the train:** six beats run from second 0.1 to 4.14.
- **The zip:** the scene shows the coat being opened, and it runs backwards from second 2.9 to 0.

## What to do differently next time

- **Dress the runner for running.** A coat makes him look like somebody on the way to the office, and the film is about sport.
- **Let him run faster where the song gets faster.** Give the scene two speeds (`paces`), one for the quiet parts and one for the loud ones, and leave the song as it is.
- **Show his portrait as a filmed scene.** As a photo it stood still for up to six seconds.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/railnight.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Another way home on foot: over a long bridge while ferries pass, or through a valley beside a chain of trucks.
