# Runner up the moon stairs

A hooded woman runs up one endless stone stairway at night, towards a giant full moon. A line of amber light burns on every step, as long as its sound is loud. On the
top step she turns round and does it all again.

It is built as the [sport film of photos](sport-film-of-photos.md), with moving scenes as in the [player in the empty arena](player-in-the-empty-arena.md). This page
holds what is new in it: a stairway that plays the song, and feet that land on every second beat.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Wolf on the Stairs | 3:00, 1920 x 1080, and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=AupbMhpHTFQ), [Short](https://www.youtube.com/watch?v=0cOoMVNNEgs) |

## Inspiration

- **The words of the song:** "Ninety-nine steps and the moon on top", "Hood pulled low and my teeth on show / Up is the only way I know". The place, the hood and the
  direction all stand there.
- **The breakdown:** "Top step / Turn around / Again". The film stops with her on the last step, she turns her head to us, and it starts once more.
- **The wolf is only in her.** No animal is seen. The moon, the hood and her bared teeth say it.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| FLUX.2 klein 4B | draws the runner, the stairway and the platform | Apache 2.0 |
| Wan 2.2 TI2V 5B with the FastWan LoRA | makes the moving scenes from these pictures | Apache 2.0 |
| BEN3, on the model server | cuts the runner out of her pictures | see the model server's record |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light, dust and steps | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the stairway straight from the front,** with its steps level from side to side. Draw it once dark and once with a line of light on every step.
2. **Draw the runner and her moments:** from behind on the way up, from the front, her shoes, her face in the hood, the top step, the look over her shoulder, the shout.
3. **Film six moving scenes** from these pictures.
4. **Read off where each foot lands** and lay every landing on the second beat after the last one.
5. **Tell the kit where the steps lie:** the lowest and the highest lit step, and half the width of each (`seats` and `stairs` of the shot). It then gives every step a sound
   of its own.
6. **Look at the tall frame.** It shows only the middle of the stairway, so the light must run out from the middle, never in from the sides.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Every second beat | a foot lands |
| Low to high sounds | the steps from the lowest to the highest, each with a line of light that runs out from its middle as far as its sound is loud |
| Quieter beats before a drop | the way down behind her, then her eyes come up |
| Drop | the moon blows out the picture for a moment |
| "Top step", "Turn around", "Again" | she stands before the moon, turns her head to us, stares |
| Last drop | every step burns from side to side |

## Values that worked

- **Turning round:** the film shows her turn away. Played backwards, she turns to us, and it ends on her face.
- **The stare:** she lowers her forehead for a moment, then her eyes come up. It is pressed into the length of the shot, so it ends on the drop.
- **Colours:** green black night, silver moon, amber on the steps. Her grey clothes stay calm between them.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| Only the sides of the stairway glowed, and none of it in the tall frame | each step is one sound, and its light runs out from the middle |
| The hood vanished while she ran, and her hair stood up | "stays pulled up over her head the whole time and covers all of her head" in the prompt, and another seed |
| A thin line of light round her legs and braids, as round a sticker | less than half the light on her edges (`edgeColour`), and the filmed shout in place of the cut-out one |
| Her legs alone, cut out of a still picture, stood on the steps without climbing | that view is gone: a close view of feet is always a filmed one |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/moonstairs.js`
- **Pictures and moving scenes:** `mvs-sp`, `song_visualizer/assets/moonstairs-*.webp`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Anything with level lines from side to side can play a song this way: the ropes of a boxing ring, the rungs of a ladder, the boards of a pier.
- The moon grows with every drop, until it fills the picture.
