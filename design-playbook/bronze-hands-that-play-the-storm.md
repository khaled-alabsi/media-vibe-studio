# Bronze hands that play the storm

Two giant hands of old bronze burst out of a frozen plain and hold a thunderstorm between them. They squeeze it, pull it, and pluck lightning like the strings of
a guitar, while thousands of small lamps in the valley go up with the chorus.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Thunder in My Hands | 3:00, and a Short 1080 x 1920 | not public yet |

## Inspiration

- **The words of the song:** "Thunder, thunder in my hands / Thunder, everybody stands". So only hands are seen, never a body or a face, and the people are lamps
  that all go up at once.
- **"I came up slow from the cold hard ground":** the first thing that happens is a hand that breaks through the ice.
- **Colossal statues:** old bronze, dark and green in the lines, bright where the fingers rub.
- **A guitar solo:** one hand walks along the strings while the other one strikes them. Here the strings are lightning between the fingertips.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js and shaders of our own | carve the hands, build the storm, the land and the lamps | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model is used. Everything is made of numbers.

## Steps

1. **Carve one hand** out of a field of bones, flesh, tendons and creases, once. Mirror it for the other hand.
2. **Give it the bones of a real hand:** a forearm, a palm, and three joints in each finger and in the thumb. Draw it alone in grey light in eight poses, from the back and
   from the palm. Go on only when it reads as the work of a sculptor.
3. **Write the moves as key poses:** where the wrist is, where the fingers point, where the palm looks, how far they curl and spread. Lay each move out as twelve stills and
   look for a finger that bends wrongly or passes through another.
4. **Hang the storm between them:** a cloud made of slices lit from inside, ribbons of lightning, rain that falls out of it.
5. **Build what makes them huge:** mountains, woods, villages with lit windows, a stag on a ridge, a train, cranes, a balloon.
6. **Plan the great moments** into the loudest parts, then fill the rest of the song with views.
7. **Look at each pose as a stranger does.** The hands must never pray, beg, salute or make a rude sign.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Every beat | the hands arrive at their next pose |
| Strong snare in a loud part | lightning strikes |
| Strong beat | a string is plucked far, the ice jumps, the lamps go out and come back |
| Low to high sounds | the ridges of the mountains behind the valley, and the rings on the lake round the wrists |
| Chorus | all lamps of the valley go up at once |
| The quiet part | the hands lie open like a bowl and catch warm rain |
| The loudest parts | one of three great moments each: they clap and blow the sky clear to the Milky Way, they drum until the mountains jump and land as a new range, or they pull the sky open onto golden light |
| The last strike | night turns into clear morning |

## Values that worked

- **Two close views, then one of the whole.** Large fingers show the bronze, the whole shows the size.
- **A new view every eight beats** in loud parts, every twelve in calm ones.
- **Eight lights for the parts:** ice blue, violet, electric blue, green, storm, a calm evening, gold, morning. Each has one strong light and one against it.
- **A soft warm light beside the camera,** so that the side of the bronze we look at is never lost in the dark.
- **What the bronze mirrors is greyer than the sky,** so it stays bronze under a green or violet one.

## Faults to look for

| What one could see | What prevents it |
| --- | --- |
| A finger cut off by the edge of the picture | the camera measures by the fingertips and moves back until all are in |
| Two flat hands that hide each other when they clap | the camera looks from high in front, so both fans of fingers are seen |
| A view of the strings where there are none yet | that view comes only after the storm has risen |
| Every view full of small guests | at most one guest in a view, and some views have none |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/thunder.js`
- **Hand, poses, storm, land and scale:** `mvs-sp`, `song_visualizer/kit/thunder-*.js`

## Ideas for the next video in it

- The same carved hand can hold something else: a sea, a city, a fire.
- One hand alone for a quiet song, in one long view.
