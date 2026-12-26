# Sheep that jump every fence

The sheep that people count at night have had enough. A small black one with a bell goes first, and the flock jumps one fence after the other, each higher than the last.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Über den Zaun | long video and Short |

## Inspiration

- **The song's story:** two people climb over a fence at night, and "they build it high, we fly all the same".
- **Counting sheep,** the oldest joke about fences, told with full force.
- **Real sheep:** they are funny because they look real and serious, never like toys.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the flock, the fences and the lands | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Draw the black sheep alone,** close, from three sides, in moonlight. Go on when one believes the wool.
2. **Draw its jump** as a strip of 12 stills: run up, crouch, push, folded legs, landing on the front legs, a shake.
3. **Plant each hoof on one spot** for as long as it stands there, so that no hoof slides.
4. **Draw the whole flock with one call,** each sheep with its own pose and its own way to jump.
5. **Let the fence grow with the song:** planks, a garden fence, a hedge, wire, a stone wall, a row of signs, a scaffolding.
6. **Put a land behind each fence:** gardens, roofs, a railway yard, vineyards, a coast, the clouds.
7. **Build three great moments,** then a dip with the black sheep alone before a fence without an end.
8. **End without any fence,** in a meadow at sunrise.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | a sheep jumps |
| Snare | planks and posts fly up and build the fence |
| 64 bands | the 64 parts of the fence stand as high as their band |
| Bands | the windows of the houses light up |
| Quiet dip | the black sheep chews, looks up and steps back |
| Loudest parts | a tower of sheep falls over the fence, the flock flies to a fence round the moon, a wall of signs runs away |

## Values that worked

- **Wool:** a rounded fleece with thousands of small curls that stand on it.
- **Light:** a large moon, a blue meadow, warm windows and a bright rim on the white wool.
- **Words in the picture:** only NEIN on the signs, and the artist's name on the black sheep's tag.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/sheep.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/sheep-*.js` (body, moves, flock, fences, lands, events, guests)

## Ideas for the next video in it

- Another animal and the thing that is meant to stop it, such as salmon and a dam.
