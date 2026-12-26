# Wild horses between two lands

Two lands hang face to face, each one the other's sky. A herd of wild horses gallops over a ridge, leaps, does not come down, and lands galloping on the land above.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Gravity Is a Rumour | long video and Short |

## Inspiration

- **The words of the song:** "Gravity is a rumour / Up is where I fall" give the picture its one law, that every land has its own down.
- **Wild horses:** they are the herd because one sees at once what weight, speed and a fall do to such a body.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the horses, the lands and the light | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Draw one horse alone,** standing and in gallop, from three sides, then a strip of 12 pictures of its gallop and one of its leap. Build the lands only when it looks like a real horse.
2. **Give each gait its own legs.** The herd walks, trots and gallops, and changes between them with the song.
3. **Place every horse in the frame of the land it runs on.** The land above is the same frame turned over, and every view works on either one.
4. **Give each part of the song its own hour and weather:** gold morning, rain, storm, snow, autumn and dusk.
5. **Place three great moments** in the loudest parts, in an order chance picks.
6. **Let the end answer the start.** The lead mare stands in the wind and looks up, and the other herd looks down.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Kick | the pull changes a little, and manes, dust and grass sway to the other side |
| Low to high sounds | 64 towers of rock grow from both lands toward each other |
| "Up is where I fall" | the pull turns over completely |
| Loudest parts | everything lets go of the ground, the two lands close in on each other, or the land rolls up into a ball with the herd running round its inside |
| Quiet part | the herd drinks at a lake between both lands |

## Values that worked

- **The herd:** 40 horses with one lead mare, dark with a pale mane, whom the viewer can follow.
- **The light:** warm red land against cool green one, with a low sun between them, so that every view has two lights.
- **The name:** once, on a weathered wooden sign that is seen upside down first.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/twoskies.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/twoskies-*.js` (anatomy, gait, horses, land, props, events, noise)

## Ideas for the next video in it

- Another pair of lands, such as a sea over a snow plain or a city's roofs over a wood.
- Another herd, such as deer or running people.
