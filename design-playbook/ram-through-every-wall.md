# Ram through every wall

A mountain ram with great horns looks at a wall, takes a run and goes through it. Behind each wall lies another land, and in it stands the next wall.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Kopf durch die Wand | long video and Short |

## Inspiration

- **The song's title,** a German saying for somebody who goes headfirst through the wall.
- **A real ram:** he looks, scrapes, goes back a few steps, runs, hits, shakes off the dust and walks on.
- **The song's line "first comes the crack":** a crack runs up the wall before each great hit.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the ram, the walls and the lands | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Draw the ram alone,** close, from three sides, in one sun.
2. **Draw one hit on field stone** as a strip of 12 stills: wind up, stop, crack, flying stones.
3. **Work out his way through a scene once.** Each hoof is put down where his hip will be over it and stays there, so that no hoof slides.
4. **Let each block know its own flight:** where it is at any second after the hit, and where it stays.
5. **Give each wall its own way to break:** stone tumbles, ice cracks, books fly, gingerbread crumbles.
6. **Put two lands into each scene,** one before the wall and one behind it. The second is seen only through what is broken.
7. **Build three great moments,** and a quiet one with his forehead on the stone and one light push.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | his steps, and the hit on the first beat of a chorus |
| 64 bands | the blocks of the wall push out and in before it breaks |
| Snares before the hit | the crack branches |
| Quiet part | his breath steams on the stone |
| Loudest parts | a row of walls that keep his shape as a hole, a wall as high as the clouds, the whole herd |

## Values that worked

- **Coat:** thousands of locks in cream and rust, and one drawing call for a whole herd.
- **Light:** a low sun, hard shadows and dust. Each land has its own colours.
- **Damage stays:** what is broken lies where it fell.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/ram.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/ram-*.js` (body, moves, walls, land, light, events)

## Ideas for the next video in it

- Another animal with one strong habit, such as a beaver that builds or a mole that digs.
