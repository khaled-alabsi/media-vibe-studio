# Diver and his next breath

A diver in an old brass suit sinks from a storm into the deep sea, and his breath bursts out in bubbles on the beat. A hunter with glass teeth comes for him, and a volcano throws him back up to breathe.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Last Breath | long video and Short |

## Inspiration

- **The title of the song.** Somebody has one breath left, so the whole film is a way down and a way up again.
- **Old diving suits:** brass, a round window, an air hose. The hose tears, and from then on the viewer counts every bubble.
- **The layers of the sea:** green shallows, a canyon of wrecks, a drowned city, the black floor.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the diver, the sea, the animals and the light | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Write the way down as a list of places,** each with its own water, light and one guest at most.
2. **Draw the diver first,** and give him poses that change on the beats.
3. **Build what brass and glass mirror:** light from above, dark below, two warm lamps and a cold one.
4. **Show a measure of size in each place:** a shoal that parts round him, a window of the city, a whale whose eye alone fills the picture.
5. **Put the hunter or the whirl into the first loudest part** and the volcano into the last one.
6. **Let the volcano carry him past everything he sank through,** so the way up is known and still new.
7. **End on the last word:** he breaks the surface at dawn, his window opens, and he breathes.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | his breath bursts out in bubbles, and he changes his pose |
| Low to high sounds | the windows of the drowned city |
| Loudest parts | a hunter with a lamp and glass teeth, a whirl that takes him round, or a column of lava |

## Values that worked

- **The water changes colour with the depth,** so the viewer always knows how deep he is.
- **He faces the view in the storm and at the surface,** and turns side on for his breath, which then stands against the low sun.
- **The camera in the canyon** looks in from the open side, since the wall stands round all the others.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/abyss.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/abyss-*.js` (diver, world, storm, places, life, hunter, eruption, events)

## Ideas for the next video in it

- Another way down and up with one breath: a climber in an ice cave, or a balloon that rises until the air is thin.
