# Dancer in the laser basement

A young woman with platinum blond hair dances to acid techno in a flooded concrete basement. Two banks of laser beams play
the song and cross over her head, and on each drop a sheet of laser light spreads above her like a ceiling of liquid. She
changes her clothes on the beat.

Dancing music is the style, whose steps are in [its own file](../agent-context/styles/dancing-music.md). How she is filmed,
cut out and lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md), and the lasers and the
water in [laser beams, a sheet of light and mirror water](effects/laser-beams-sheet-and-mirror-water.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Acid Basement | 2:59, 1920 x 1080, and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=5mdqww7j8e0), [Short](https://www.youtube.com/shorts/Ikj3Fyw917s) |

## Inspiration

- **The song:** acid techno from a basement, in which two basslines fight each other. Each one gets a bank of lasers.
- **Real places:** old cellars and garages with concrete columns, where the first raves were held.
- **Left out:** light tubes, which the first dancing video had, and doors.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer in three outfits, and the two photos of concrete | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances after the moves of a guide clip | MiniMax H3 Community License |
| BEN3 | cuts the guide's dancer and ours out of each clip | MIT |
| three.js and shaders of our own | build the basement, the lasers, the smoke and the water | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Choose three outfits that differ from far away:** an orange work jacket with reflective stripes, mirror silver, and an
   acid green windbreaker with violet sleeves. Look at each one for a sports brand's stripes or a known film's costume.
2. **Make six guide clips** with `scripts/song-videos/lay_guide_on_grey.py`, each of one dancer on plain grey.
3. **Film six dances,** two for each outfit, and one of them from near.
4. **Build the basement:** 20 columns, roof beams, walls in photographed concrete, and ankle-deep black water.
5. **Divide the song at its drops,** and write for each part the colours, how strong the beams are, and how high the sheet lies.
6. **Draw stills of the loudest parts first.** There everything burns at once, and the picture turns to milk most easily.

## The parts of the first video

| From | Colours | What one sees |
| --- | --- | --- |
| 0:00 | sea blue | her dark outline, and one laser line that runs up and down her body |
| 0:07 | sea blue | she comes into the light |
| 0:14 | acid green and magenta | near views and a flight round her |
| 0:20 | acid green and magenta | copies of light trail behind her |
| 0:27 | yellow and blue | one more dancer rises out of the water with every four beats |
| **0:41** | acid green and magenta | the sheet of light rises from the water over five dancers |
| 0:54 | ember | two dancers, near views, three dancers from above |
| 1:08 | acid green and magenta | other clothes on every beat, then a circle |
| **1:28** | white | time nearly stands still, and her body is made of level laser lines |
| 1:35 | ember | a line of dancers runs away into the dark |
| 2:02 | acid green and magenta | the sheet sways over seven dancers |
| 2:15 | sea blue | she wades in a sea of light that lies at her knees |
| **2:29** | acid green and magenta, then ember | a crowd fills the basement |
| 2:55 | sea blue | she is alone, and the name lies small on the water |

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | her moves begin and end on it, and her clothes change with it |
| Low sounds | the left bank of beams, and the light on the left side of the basement |
| High sounds | the right bank, and the light on the right side |
| Kick | a ring runs out over the water from her shoes, the sheet flares, and the camera comes a little closer |
| Snare | a white flash, which her reflective stripes and the silver cloth throw back |
| Drop | the sheet of light rises, and the colours change |

## Values that worked

| Setting | Value |
| --- | --- |
| Beams | 26 in each bank |
| Brightness of a beam | the third power of its loudness, measured against the loudest beam of its bank |
| Height of the sheet | 2.3 to 2.5 m above the dancers, 0.42 m in the quiet part |
| Dancers beside each other | 5 in the wide video, 3 in the tall one |
| Dancers in a circle | 9 in the wide video, 6 in the tall one |

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The loud parts were pale, as if behind milk | less light in the smoke, and only some of the beams burn at full force at a time |
| Five dancers were cut off at both sides of the tall video | rows of three and smaller circles there |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/laserflood.js`, with the moves in `MOVE_DICT` and the parts in `PART_LIST`
- **Kits for every dancing video:** `mvs-sp`, `song_visualizer/kit/dancing-dancer.js` (the dancer), `dancing-plan.js` (rows,
  circles, crowds and shots) and `dancing-stage.js` (noise, photographed surfaces and the name)
- **Scripts:** `lay_guide_on_grey.py`, `film_listed_scenes.py`, `cut_out_dancer.sh` and `pack_moving_scenes.py` in
  `scripts/song-videos/` of this repository

## Ideas for the next video in it

- The water rises with the song until she dances up to her waist in it.
- Two dancers in different clothes, one for each bank, who answer each other.
