# Pull-ups above the waking city

A woman with cropped white hair does pull-ups on the roof of a tower at dawn. Behind her the windows of the whole city light up floor by floor, as high as each sound of
the song reaches. In the end she stands before the sun with her fist raised.

It is built as the [sport film of photos](sport-film-of-photos.md), with moving scenes as in the [player in the empty arena](player-in-the-empty-arena.md). This page
holds what is new in it: a lift that lies on the beat, and a skyline that plays the song.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| One More Rep | 3:00, 1920 x 1080, and a Short 1080 x 1920 | in work |

## Inspiration

- **The words of the song:** "One more rep / Don't you stop / One more rep / Up to the top". The exercise had to go up, so it became a pull-up and not a barbell.
- **"Up to the top" and "I am the top":** the roof is the highest place of the city, and the last picture is her fist before the sun.
- **"Eight, it hurts / Nine, it burns / Ten, get up":** she kneels, breathes, raises her head and stands up on exactly these words.
- **The city:** everybody else is still asleep. Her work wakes them, window by window.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| FLUX.2 klein 4B | draws the woman, the roof and the city | Apache 2.0 |
| Wan 2.2 TI2V 5B with the FastWan LoRA | makes the moving scenes from these pictures | Apache 2.0 |
| BEN3, on the model server | cuts the woman out of her pictures | see the model server's record |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light, dust and windows | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Draw three places twice,** once with dark windows and once with every window lit: the city from above, the roof with the bar, and the sky behind the bar.
2. **Draw her at the highest point of a pull-up,** from the front and from behind. A picture model draws a whole body that hangs from a bar badly, and the body from the
   hips up well.
3. **Film her on the way down** from these two pictures, since the video model lets a body sink far better than it lifts one.
4. **Play the way down backwards for the way up:** up in a beat and a half, held for half a beat at the top, then slowly down over two beats.
5. **Film her face, her shout and the moment she stands up,** and press each into the length of its shot, so the stare ends on the drop.
6. **Give the windows to the song:** each column of the skyline is one sound, and its windows burn from the street up to the height of that sound.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Four beats | one whole pull-up, up and down |
| Low to high sounds | the columns of the skyline, lit from the street up as high as each sound reaches |
| Rising synth before a drop | she stands up from her knee, then stares |
| Drop | the sun blows out the picture for a moment, and she pulls |
| The quiet guitar parts | she kneels and breathes, the camera goes slowly |
| "I am the top" | her fist before the sun |
| Last drop | every window of the city burns |

## Values that worked

- **The path of a pull-up,** in beats and seconds of the film: `[[0, 3.66], [1.5, 0.75], [2, 0.4], [4, 3.66]]`.
- **Colours:** orange sky, blue black city, yellow windows, one dark red shirt.
- **Edge light:** `edgeColour` at `[0.45, 0.28, 0.14]`, dim enough that a cut-out figure does not look like a sticker.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| Filmed on the way up, she barely moved | she is filmed on the way down, and it runs backwards |
| Her fist, filmed very close, grew an odd thumb | that view is gone |
| Her shout as a cut-out stood still | the filmed shout takes its place in every shot |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/dawnroof.js`
- **Pictures and moving scenes:** `mvs-sp`, `song_visualizer/assets/dawnroof-*.webp`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- Any lift can be filmed this way: a squat, a push-up, a rope climbed hand over hand.
- The day goes on with the song, from the first grey light to full sun on the last drop.
