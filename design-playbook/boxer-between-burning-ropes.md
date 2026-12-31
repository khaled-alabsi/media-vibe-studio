# Boxer between burning ropes

A boxer of about forty-five goes into the twelfth round in the ring of an old dark hall. Each rope of the ring is a sound, and it glows red from its middle outwards as far as that sound is loud.

It is built as the [sport film of photos](sport-film-of-photos.md), with filmed scenes as in the [player in the empty arena](player-in-the-empty-arena.md). This page
holds what is new in it: ropes that play the song, and blows that land on the beat.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Round Twelve | 3:00, 1920 x 1080, and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=Lsqz2M1IAv0), [Short](https://www.youtube.com/watch?v=hlYxf4hNwek) |

## Inspiration

- **The words of the song:** "Bell rings / I'm on my feet", "Blood on the tape and the lights are low", "I'm still standing here". She falls to one knee and gets up on exactly these words.
- **A fighter who is no longer young.** Her grey streak and her broken nose say how many rounds there were.
- **Nobody else in the ring.** The other one is never seen, since the fight is with herself. No blow hits anybody.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| Z-Image Turbo | draws the boxer, with pores and sweat on her skin | Apache 2.0 |
| MiniMax H3-Image | draws her from behind with one glove raised, for the tall video | MiniMax H3-Image Community License |
| FLUX.2 klein 4B | draws the empty ring and the ropes, once plain and once glowing | Apache 2.0 |
| MiniMax H3 with the 8-step add-on by LightX2V | makes the moving scenes from these pictures | MiniMax H3 Community License |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light and smoke | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw the ring and a near view of its ropes from straight ahead,** so that every rope runs level. Draw each once plain and once with every rope glowing red.
2. **Tell the kit where the lowest and the highest rope lie** (`seats`) and how far the light may run out from the middle (`stairs`).
3. **Draw the boxer and her moments:** portrait, guard, the tape on her fist, on one knee, a shout, one glove raised and seen from behind.
4. **Film her punches** as a fist that is drawn back, and play them backwards, so that the blow comes at us and lands on the beat.
5. **Draw a tall picture of the guard too.** A tall cut of the wide one loses a glove.
6. **Paint out marks** on tape, gloves and top before filming, since the video model makes them larger.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | her gloves fly out and are back before her face |
| Every second beat | the straight blow lands |
| Low to high sounds | the ropes, from the lowest to the highest, each glowing from its middle outwards |
| "Bell rings / I'm on my feet" | she gets up from her knee, then stares |
| Drop | the lamp over the ring blows out the picture for a moment |
| Last chorus | every rope burns |

## Values that worked

- **The straight blow:** the scene runs backwards from second 1.05 to 0.3 and back again in two beats.
- **The shout:** she shouts while she boxes, four blows in two beats, from second 1.08 to 2.08. The scene looks the same at both ends, so it repeats without a jump.
- **Getting up:** the scene ends at second 2.88, before the upper edge cuts her head.
- **Near views of moving scenes** hang from the upper edge (`isTopHeld`), so that no push of the camera cuts her head.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| Coloured light flickered over her gloves | "steady white lamp, all colours stay natural" in every prompt, and a new take with another seed |
| The close shout cut off her chin | a wider view |
| Every shot of three pictures was black | the pictures are packed after they are enlarged, and the drawing stops when one is missing |
| Her raised glove left the tall frame | a tall picture of its own, her arm straight up beside her head |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/lastbell.js`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Another sport with lines to light: the wall bars of a gym, the net of a tennis court, the strings of a climbing wall.
