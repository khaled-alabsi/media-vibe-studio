# Silent film that sound colours

A grey silent film of a hundred years ago plays on a stage of painted boards. Each shout runs over it as a wave of colour, and where it passes, the painted things turn real.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Kill the Silence | long video and Short |

## Inspiration

- **The song's title and its singer,** who was quiet all her life and now shouts. A silent film is a world without sound, and sound breaks into it.
- **Stage builders of early films:** a moon of painted wood on a wire, waves cut from boards that slide on rails, clouds of card.
- **A gramophone's horn** as the one source of all sound.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the stage, the horns and the film's grain and scratches | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Draw the moon and the sea in grey,** then the same view in colour as real things. Go on when both are beautiful by themselves.
2. **Build every material twice:** painted wood with brush strokes and nails, and the real thing it stands for.
3. **Draw the scene once in colour** and let a last pass turn it grey, so that a wave of sound only has to leave the colours in.
4. **Check one shout** as a strip of 12 stills: the wave runs, the boards turn to water, and the grey comes back.
5. **Build a set for each part of the song:** sea, town in the rain, circus ring, winter wood, balloons and volcano.
6. **Let the horn grow** from a small one with a cloth in its mouth to a tree of horns over the stage.
7. **Build three great moments** for the loudest parts, and a white screen for the deep drop.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Shout | a wave of colour runs out from the horn |
| 64 bands, low to high | the wooden waves of the sea stand as high as their band |
| Row of bands | the foot lamps at the stage's edge |
| Snare | the film jumps a frame |
| Deep drop | all colour is gone, and one drop of it crawls over the white screen |
| Loudest parts | the film burns through to a real storm sea, the stage falls like dominoes, horns as large as towers blow it away |

## Values that worked

- **Colour over the song:** at first it fades after each beat, later it stays longer, and after the deep drop it never goes.
- **Grey:** strong light from one side, deep shadows one can still read, and silver on the edges.
- **Damage to the film:** scratches, jumps and burn marks come seldom enough that the picture can always be read.
- **Great moments:** 9 to 13 seconds each.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/silentfilm.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/silentfilm-*.js` (film, horn, stage, sets, sea, burn, events, lights, guests)

## Ideas for the next video in it

- Another old kind of picture that sound wakes, such as a wall painting or a page of a printed book.
