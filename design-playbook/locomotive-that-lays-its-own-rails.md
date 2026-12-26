# Locomotive that lays its own rails

A black steam locomotive throws down its own rails as it runs, always only just in time, and the way behind it falls off into nothing.

## Videos in this design

| Video | Length and size |
| --- | --- |
| No Way Back | long video and Short |

## Inspiration

- **The title of the song:** "No way back". So there is nothing yet in front of the train and nothing any more behind it.
- **"Engine's hot and the road is black", "Steel and bone / Smoke and pride":** black steel, brass, glowing coal and thick smoke.
- **Real steam engines:** wheels, rods, valves and pistons that move as they do in truth. The machine itself is of our own design.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the engine, the rails, the lands and the smoke | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Build the engine** with rods and wheels that belong together. The wheels turn as fast as the train really goes.
2. **Keep the train in the middle of the world and let the world run past it.** Then every second can be drawn alone.
3. **Work out from the beat how far the train has driven at each moment,** faster in the loud parts.
4. **Throw rails and sleepers down before the wheels** and strike the nails on the snare.
5. **Let the way behind it fall,** and show it in every second view.
6. **Change the land with the song:** night rain, a red canyon, a red night, the sea.
7. **Place three great moments** in the loud parts, in an order picked at random.
8. **Go into the empty cab for the calm part:** the fire box, shaking dials, and four jumps of speed on the four words.
9. **Stop on a beach at the first sun,** where the land stops too.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Kick | the rods push, and the camera shakes |
| Snare | the hammers strike the nails, sparks fly |
| Low to high sounds | the wires of the telegraph poles and the row of exhaust pipes along the engine's back |
| Loudest parts | the engine breaks through a mountain, leaps over a canyon, or outruns a falling bridge |

## Values that worked

- **Light:** orange fire against cold rain, and always a rim of light on the engine, so black never stands on black.
- **Near views from the side** keep everything tall out of the way between the lens and the engine.
- **In the tall picture** the eye stands more to the front, where the engine is narrow.
- **The name:** once, on the brass plate at the side of the boiler.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/locomotive.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/locomotive-*.js` (engine, cab, world, fx, events)

## Ideas for the next video in it

- Another traveller who makes the way under itself, such as a ship that brings its own river along.
