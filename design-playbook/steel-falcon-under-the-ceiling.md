# Steel falcon under the ceiling

A falcon built of blades lives under a sky of stone, below seated giants with blank faces. When the song is loud it flies, and when the song goes silent it folds its
wings and falls.

## Videos in this design

| Video | Length and size |
| --- | --- |
| No Gods | long video and Short |

## Inspiration

- **How the song is built:** it switches between loud blocks and near silence like a lamp. Flying and falling show that switch, so one could follow the song with the
  sound off.
- **The song's words:** no kings, my life, my wings.
- **Real falcons:** the proportions of the body, the dive and the folded wings come from the bird. The rest is a war machine of plates and pistons.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with shaders of our own | draws bird, giants, ruins and sky | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Mark the silences of the song.** Each one becomes a fall in slow motion, and the first beat after it snaps the wings open.
2. **Build the bird** until anybody says "a war machine that is a falcon" at the size of a thumbnail.
3. **Build the giants** so that one sees a seated figure at once: knees, arms on a throne, hands, shoulders. They belong to no religion and no country.
4. **Break the stone like stone,** with slanted, rough edges and no cubes.
5. **Give each loud block its own light:** a strong one from one side and a second colour from the other. The stone itself stays grey.
6. **Build three great moments** for the three loudest blocks.
7. **Make every fall deeper and every rise higher** than the one before.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | a stroke of the wings |
| Silence | the wings fold, the colour goes, and the bird falls |
| First beat after a silence | the wings snap open with a shock wave |
| Low to high sounds | the blades of the wings slide out and glow, one group for each |
| Three loudest blocks | the bird cuts the largest giant and the row falls, it breaks through the ceiling into the open sky, every broken chain rises as a bird |

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The bird looked like a pet parrot | a long flat skull of steel plates, a deep brow over a burning eye, wings like scythes |
| The ruins were made of boxes | arches, stairs, broken domes and gorges |
| The giants read as towers | knees, hands and shoulders, lit from the side against a bright sky |
| Each loud part was one colour poured over everything | grey stone, and colour only in the light |
| The bird hung small in the middle | near things rush past, and the camera shakes and lags behind it |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/wings.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/wings-*.js` (bird, stone, world, air, events)

## Ideas for the next video in it

- Any song that switches between loud and silent can use the flying and falling, with another creature and another world.
