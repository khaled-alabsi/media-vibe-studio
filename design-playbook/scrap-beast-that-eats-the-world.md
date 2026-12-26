# Scrap beast that eats the world

A beast of torn metal, no larger than a dog, crawls out of a junkyard at night and eats whatever stands in its way. It grows with every bite, from cans to cars to a power station, and in the end it bites into the moon.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Devour | long video and Short |

## Inspiration

- **The title and the words of the song:** "Devour", "All your power", "Moon / Breaks the chains".
- **A deep growl that keeps getting larger.** So the picture is about size, and each part of the song starts beside something whose size the viewer knows.
- **Real animals:** the shoulders of a wolf and the jaw of a crocodile. It stalks, pounces, shakes its prey and swallows.

Nobody is eaten or hurt. The cars, the train and the houses are empty.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the beast, its meals, the city and the light | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Draw the beast alone:** head, jaw, lamps for eyes, plates, claws. Then look at its walk as a strip of 12 pictures.
2. **List its meals by size:** cans, cars, a train, a power station, a harbour, a city block, a storm, the moon.
3. **Shrink the world round it instead of growing the beast.** Each part opens and ends with the same low view, so the viewer sees the change.
4. **Put a thing of known size beside it** in the first and the last view of each part: a bicycle, a car, a house, a tower.
5. **Keep what it ate on its body,** always in the same place: a car door, a crane, a piece of roof.
6. **Give each meal its own sky:** green yard lamps, orange motorway, blue white arcs, red harbour.
7. **Place three great moments** in the loudest part, the moon always last.
8. **End in the dark with its two eyes.** The last word of the song is the bite that shuts the picture.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Strong beats | the jaw shuts, sparks fly |
| Two beats | one shake of its prey from side to side and back |
| Low to high sounds | the lit floors of the city's towers |
| Loudest parts | it swallows a city block and the view falls down its throat, it breathes in a storm, or it bites the moon |

## Values that worked

- **A low lens** as soon as it is as large as a tower. Seen from above it looks like a dog on a map.
- **Clouds at its shoulders and haze at its feet,** once it is large, and slower, heavier steps.
- **Field of view:** 34 degrees.
- **A rim of light on every leg,** or black legs are lost before a dark blue sky.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| It did not seem to grow | the world shrinks beside it, with things of known size in the first and last view of each part |
| The city looked like toy blocks | towers with real fronts, floors and roofs, and streets with moving lights |
| A paw stood on the ground with no leg above it | the legs got a rim of light, and the space between their pieces is measured |
| Plain boxes flew in the storm | cars, roofs, trees, trams and boats, in one funnel that ends in its mouth |
| A small beast stood under a small moon | the moon fills half of the picture, and the jaw sinks into it |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/maw.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/maw-*.js` (beast, parts, acts, places, city, land, world, props, light, events)

## Ideas for the next video in it

- The other way round: something as large as a mountain gives a piece of itself away with each part, until a small thing is left.
