# Hare on the burning bridge

A large hare of ash and embers runs over a bridge that never ends, one bound to every beat. Where it has stepped, the bridge burns and falls. Behind it stands the
night, before it the morning, and at the end it is a living hare in a green meadow.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Brennt die Brücke | 3:00, 1920 x 1080, and a Short 1080 x 1920 | not public yet |

## Inspiration

- **The words of the song:** the bridge is burning, let it burn, "I have learnt to run forwards", smoke behind me and the land before me. So the fire is no enemy.
  It follows the hare and never catches it.
- **A hare,** since no other animal reads so clearly as running away and enjoying it.
- **Two lights in every picture:** warm night behind, cool morning ahead. The viewer sees at once which way is better.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js and shaders of our own | the hare, the bridges, the fire and the land, all worked out by code | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

It needs no picture model and no moving scenes.

## Steps

1. **Build the hare standing,** seen close: long ears with black tips, long hind legs, a deep chest.
2. **Build one bound** and look at twelve stills of it. A pose is a small set of numbers (the spine, the head, the ears and where each paw is), and the legs then
   bend to reach their paws. Go on only when the run is right.
3. **Work out the whole way first:** how fast the hare is at each moment, where each paw comes down, and when the fire gets there.
4. **Let the fire live by that way.** Each board knows how long ago the fire passed it, and so it glows, chars, breaks off and falls.
5. **Build six bridges** of rope, stone, iron, houses, glass and marble, and give each its own land.
6. **Choose the views for each bridge.** Walls and houses hide the hare from the side, so a stone bridge is seen from ahead, from above and over the ears.
7. **Add the three great moments:** the bridge is gone and sparks become a board under each paw, the river burns while all bridges fall in one wave, and the smoke
   rises as a hare as large as the sky.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | one bound |
| Louder or quieter | the hare runs faster or slower |
| A new part of the song | another bridge and another land |
| The loud parts | the three great moments |
| The quiet breath after the middle | it stands with both ears up and does not look back |
| The last ten seconds | the embers go out from the paws up, and the hare is brown and alive |

## Values that worked

- **The paw on the ground:** a paw that stands moves back exactly as fast as the hare moves on, so it never slides.
- **The coat:** dark ash at the tips of the hairs and embers at the roots. The glow then shows where the coat opens over a working muscle.
- **Every spark has a fixed place in the world,** so any moment can be drawn alone.

## What to watch for

- **Looking along the bridge:** all flames stand behind each other there and melt into one white spot. Make them weaker in such a view.
- **The ears:** they belong to the picture, also when the hare stands up. Without them it is some small animal.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/firehare.js`
- **Kit:** `mvs-sp`, `song_visualizer/kit/firehare-body.js`, `-coat.js`, `-moves.js`, `-way.js`, `-bridge.js`, `-fire.js`, `-land.js`, `-meadow.js`, `-events.js`
  and `-guests.js`

## Ideas for the next video in it

- Another way that ends behind the runner: ice that breaks, a road that rolls up, a field that turns to autumn.
- A second runner who comes from the other side.
