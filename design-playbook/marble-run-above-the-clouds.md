# Marble run above the clouds

Glass marbles race down a white track high above a sea of clouds. They land on a drum with every kick, roll through a ring of light with every snare, and in the loudest parts a giant marble chases them.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Dead or Free | long video and Short |

## Inspiration

- **Marble runs that play music:** one knows what will sound, since one sees the marble coming.
- **The title of the song:** there is only the way ahead, and something large behind.
- **Glass in a low sun:** each marble throws a coloured spot of light onto the track.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the track, the marbles, the clouds and the light | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Work out how far the first marble has rolled at each beat,** and build the track so that something stands exactly there.
2. **Lay a coloured pad for every beat.** The viewer sees it long before the marble lands on it.
3. **Set the rings on the second and the fourth beat of each bar,** where most songs have their snare.
4. **Let the marbles jump from beat to beat** and come down on another lane.
5. **Build bends, spirals, loops and jumps,** and change the view every eight beats.
6. **Bring a storm in the loudest parts:** hundreds of marbles flood the track, and a giant one falls from the sky and chases them.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Kick | a marble lands on a drum, and a ring runs out from it |
| Snare | the marbles roll through a ring of light |
| High sounds | bars at the edge that they touch as they pass |
| Low to high sounds | towers that stand in the clouds beside the track |
| Loudest parts | the flood of marbles, the giant one, lightning |

## Values that worked

- **The giant marble lands far back and comes closer in waves,** so the chase never settles.
- **The light through each marble** is wide and weak while it flies, and small and bright where it lands. This tells the viewer how high it is.
- **The view that sees the giant burst** stays until it is over.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/marblerun.js`

## Ideas for the next video in it

- Another run in which one sees the next note coming, such as drops on leaves, dominoes through a house, or skiers through gates.
