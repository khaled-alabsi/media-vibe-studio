# Dancer in the ring of fire

A young woman with platinum blond hair dances at night between old standing stones, inside a ring of flames that plays the
song: each flame stands as high as its own sound is loud. The fire changes its colour with the parts of the song, and a
ribbon of perfumed smoke winds up around her.

Dancing music is the style, whose steps are in [its own file](../agent-context/styles/dancing-music.md). How she is filmed,
cut out and lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md), and the fire and the
smoke in [ring of fire and ribbon of smoke](effects/ring-of-fire-and-ribbon-of-smoke.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Perfume of Fire | 2:59, 1920 x 1080, and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=J5cfjVz7nz4), [Short](https://www.youtube.com/watch?v=MECGBQsvyoM) |

## Inspiration

- **The song:** hypnotic techno with a winding lute melody and the words "Perfume of fire, stay on my skin". The fire is the
  beat, and the smoke is the perfume.
- **A real experiment:** Rubens' tube, a pipe with holes in which burning gas shows sound as a row of flames.
- **Real chemistry:** metal salts colour a flame. Copper burns green, potassium violet, lithium red and sodium yellow.
- **Left out:** any holy place, sign or costume of a real people. The stones are plain rock.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer in three outfits, and the photos of basalt | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances after the moves of a guide clip | MiniMax H3 Community License |
| BEN3 | cuts the guide's dancer and ours out of each clip | MIT |
| three.js and shaders of our own | build the stones, the fire, the embers and the smoke | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Choose clothes that move:** a flame red silk dress and an ash white one, whose skirts fly with the turns, and a black
   satin suit with gold for the hard steps.
2. **Choose guides that wear the same kind of clothes.** The skirt of our dancer moves only as far as the guide's skirt does.
3. **Build the ring** round the dancer, and leave it open where the camera looks in.
4. **Let the ring change its width:** it closes round her in the quiet parts and opens round the crowd.
5. **Count the song's beats as the scene does** before you write the parts. The scene also counts a slow beginning in which
   no drum plays.

## The parts of the first video

| From | Fire | What one sees |
| --- | --- | --- |
| 0:00 | plain | her outline in the smoke, and the first small flames |
| 0:06 | plain | one flame after the other lights up round her |
| 0:22 | plain | one more dancer steps out of the embers with every four beats |
| **0:37** | plain | the ring bursts open round five dancers |
| 0:53 | red | a flight round her, near views, and a circle of dancers |
| 1:08 | green | other clothes with every two beats |
| 1:16 | green, low | the fire falls, and the smoke rises round her |
| **1:24** | violet | a row of dancers, near views, and a line that runs away into the dark |
| 1:39 | plain | the guitar solo: turns with trails of light |
| 1:55 | yellow | five dancers, each a quarter of a beat later than the one beside her |
| **2:03** | nearly out | time nearly stands still, and she is made of embers |
| 2:10 | red | all moves, faster and nearer |
| **2:26** | plain, as wide as the place | a crowd inside the great ring |
| 2:34 | violet, low | she is alone again |
| 2:41 | plain, as wide as the place | the crowd once more |
| 2:49 | going out | the ring goes out, flares up with the last hit, and the name lies small on the stones |

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | her moves begin and end on it |
| Low to high sounds | the flames, from behind her to both sides |
| Loudness | how high each flame stands, and how much light it throws on the ground and the stones |
| Kick | all flames jump, the ash under the ring glows, and the camera comes a little closer |
| Snare | the far fire before the stones flares up |
| Drop | the ring opens, and its colour changes |

## Values that worked

| Setting | Value |
| --- | --- |
| Flames that are heard one by one | 32 in the ring, 16 before the stones |
| Width of the ring | 2.6 to 3 m round one dancer, 3.6 to 4.6 m round a row, 8.6 m round the crowd |
| Layers of flames | 3, each 16 cm behind the other |
| Open part of the ring | about a quarter on each side of the camera |

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The flames were a low, even band | each flame is measured against the loudest one, so they stand unevenly in a loud part too |
| A small star where a ribbon of smoke turned towards the camera | the ribbon gets narrow and fades there |
| A straight seam in the sky behind her | the noise is counted from behind her, so that its seam lies behind the camera |
| Every part began six seconds early | the count of beats begins with the first drum |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/firering.js`, with the moves in `MOVE_DICT` and the parts in `PART_LIST`
- **Kits for every dancing video:** `mvs-sp`, `song_visualizer/kit/dancing-dancer.js`, `dancing-plan.js` and
  `dancing-stage.js`

## Ideas for the next video in it

- Rain begins in the quiet part, and the fire hisses and comes back.
- The ring becomes a spiral that one follows inwards.
