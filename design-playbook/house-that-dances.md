# House that dances

An old block of flats at night stands open like a cupboard, and everything in its twenty rooms plays in the band. The broom knocks the beat on the ceiling, the
cups clap their handles, the washing machine walks, and in the end the whole house jumps.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Lauter | 2:59, 1920 x 1080, and a Short 1080 x 1920 | not public yet |

## Inspiration

- **The words of the song:** the neighbour knocks with the broom in time, the cups in the cupboard dance along, the dog sings second voice and the moon holds
  the note. Every line names a thing, so every thing gets its part.
- **The joke of the song:** it whispers twice before it breaks out. So the house freezes twice and goes on tiptoe.
- **Nobody is seen, and everybody is at home.** The things carry the party alone.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js and shaders of our own | the house, its rooms and things, the street and the town, all worked out by code | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

It needs no picture model and no moving scenes.

## Steps

1. **Build one kitchen first,** close, with its cupboard of cups, and look at it on the beat and between two beats. Go on when it reads as a kitchen somebody
   lives in, and no doll's house.
2. **Build every room as a box of its own,** four beside each other and five above each other. The rooms can then slide out like drawers.
3. **Give each thing one part of the band** and keep it, so the viewer sees who plays what.
4. **Let the party spread.** It starts in one room with a stack of loudspeakers at the window, and room after room joins in the first 43 seconds.
5. **Build what stands outside:** the roof, two strips of the front with 64 windows, the street, the town up the hill and the moon on its thread.
6. **Add the three great moments:** the house jumps one number further, the rooms come loose and form a wheel, a tower and a ship, and the sound runs down the
   hill as rings of colour and wakes the town.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Kick | the broom, the lids, the loudspeakers and the whole house, which dips on the beat |
| Hi-hats | the cups hop, one half after the other, and clap their handles |
| Bass | the washing machine hops higher |
| Low to high sounds | the 64 windows of the front light up, and the jars in the cellar |
| The two whispers | everything stands still where it was: slippers on tiptoe, one drop at the tap, the broom looks round the corner |
| The loud parts | the three great moments |

## Values that worked

- **Warm rooms against a blue night:** each room has its own lamp and its own colour, so twenty small pictures stay apart.
- **Slow time in the air:** when the house jumps, everything inside floats for a moment before it lands.
- **All at once after the whisper:** the second whisper ends on the view of the whole front.
- **The end:** morning, and the house sleeps crooked.

## What to watch for

- **The tall picture:** a chair can stand in front of the broom. Raise the camera until the broom is free.
- **Rooms seen from the street:** they need more light from their lamps than the same rooms seen from close by.
- **The great moments in a tall picture:** let the camera stand low in the street and look up, since the house is wider than the picture.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/houseparty.js`
- **Kit:** `mvs-sp`, `song_visualizer/kit/houseparty-house.js`, `-kitchen.js`, `-lower.js`, `-upper.js`, `-furniture.js`, `-outside.js`, `-events.js`,
  `-creatures.js`, `-materials.js` and `-shapes.js`

## Ideas for the next video in it

- Another building seen cut open: a ship, a school, a theatre behind its stage.
- A house in which each floor lives in another time.
