# Lifter in the thunderstorm

An old weightlifter trains alone in a brick factory hall while a thunderstorm stands behind its windows. The barbell crashes to the floor on the beat, and the storm
lights as many window panes as the sound reaches.

It is built as the [sport film of photos](sport-film-of-photos.md), with moving scenes as in the [player in the empty arena](player-in-the-empty-arena.md). This page
holds what is new in it: weights that hit the beat, windows that play the song, and a tall frame with a portrait of its own.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Chalk and Thunder | 2:59, 1920 x 1080, and a Short 1080 x 1920 | in work |

## Inspiration

- **The title of the song:** chalk is what a lifter claps from his hands, thunder is the bar on the floor. So both are seen: white dust against black, lightning behind
  glass.
- **The word "Lift":** he lifts when it is sung.
- **An athlete of fifty,** with a shaved head and a white beard. Strength that has taken a life to grow says more than a young body.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| FLUX.2 klein 4B | draws the lifter and the hall | Apache 2.0 |
| Wan 2.2 TI2V 5B with the FastWan LoRA | makes the moving scenes from these pictures | Apache 2.0 |
| BEN3, on the model server | cuts the lifter out of his pictures | see the model server's record |
| 4xNomos8kDAT | enlarges the pictures for full HD | CC BY 4.0, credit "Photos enlarged with 4xNomos8kDAT by Philip Hofmann" |
| three.js and shaders of our own | moves pictures, light, rain and windows | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Find the song's turns.** This one has eight drops, and six of them come after eight quieter beats. In these he sets himself, on the drop he lifts.
2. **Draw the athlete and his moves:** grip, pull, bar overhead, seen from behind, sitting beside the bar, shout, and only his hands in a cloud of chalk.
3. **Draw the hall empty,** then once more with every pane of its windows burning. The film shows the second picture as far as the sound reaches.
4. **Film six moving scenes:** the chalk clap, the lift, the falling bar, the portrait, his back before a lightning, and the wait in the rain.
5. **Read the hits off each scene** and lay them on the beat (next part).
6. **Check the tall frame by itself.** It cuts the sides off a wide picture, so look at every shot once more in 1080 x 1920.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | the bar goes up or down, chalk bursts from his hands |
| Second beat of a shot | the falling bar hits the floor, dust rolls towards us |
| Low to high sounds | the window panes, row by row from the lowest up |
| Eight quieter beats before a drop | he grips the bar, or raises his bowed head and stares |
| Drop | lightning blows out the picture for a moment |
| Quiet part | he sits beside the bar in the rain |
| Last drops | the whole wall of windows burns |

## Values that worked

- **Beats of the falling bar:** the film plays second 0.45 to 1.3 in the first beat, which is faster than it was made. So the bar hangs, then crashes.
- **Beats of the lift:** he rips the bar up in the first beat, holds it on his shoulders on the third, and the scene ends before the frame cuts his head.
- **One portrait serves both frames:** a face filmed very near is cut at its sides in a tall frame. A portrait from the chest up fits both, and the wide frame goes nearer to it.
- **Colours:** cold blue from the storm, one warm lamp on the brick.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| Marks grew on his shirt while the bar fell | "one piece of plain black cloth" in the prompt, and the spot painted out of every frame |
| He looked frightened when the bar hit the floor | "eyebrows low, furious and proud" in the prompt, and another seed |
| His face was cut at both sides in the tall video | a portrait from the chest up instead of the very near face |
| The bar left the picture at the end of the lift | the scene stops a tenth of a second earlier |
| The chalk between his hands looked like blue energy | a new picture with "dull white powder that gives no light", from the hips up, so one sees who claps |
| He sat still for eight seconds in the quiet part | a moving scene in which he breathes in the rain and closes his fists, shown in two parts |
| His near face ended its rage with shut eyes | the portrait scene, in which he raises his bowed head and stares |
| A lightning stood still in the window for two seconds | painted out of every frame (`clean_streak`), or covered by the mirror image of the window's other half (`mirror`) |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/chalkhall.js`
- **Pictures and moving scenes:** `mvs-sp`, `song_visualizer/assets/chalkhall-*.webp`
- **Kit for every sport film:** `mvs-sp`, `song_visualizer/kit/sportfilm-*.js`
- **Scripts:** `make_moving_scenes.sh`, `pack_moving_scenes.py`, `pack_sport_pictures.py` and `enlarge_sport_pictures.sh` in `scripts/song-videos/` of this repository

## Ideas for the next video in it

- A bar that bends and springs, seen close, as the bass of the song.
- Another place that burns row by row, such as the steps of a long stairway.
