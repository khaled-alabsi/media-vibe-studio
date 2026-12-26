# Hammer that builds a bridge

Giant hammers rise out of the mist and build an iron bridge over a deep gorge, one glowing piece with each blow. It starts with one hot bar on an anvil
before dawn and ends in the evening, when the bridge stands and the hammer leans on its rail.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Hammer and Heart | 3:00, 1920 x 1080, and a Short 1080 x 1920 | not public yet |

## Inspiration

- **The words of the song:** "That's how you build what they tear apart / Hit it again". So the video builds one thing from the first blow to the last,
  and never takes it back.
- **The stomping drums:** a drum beat is a blow, and each blow must leave something behind that one can see.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js and shaders of our own | the gorge, the iron, the hammers and the light, all worked out by code | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

It needs no picture model and no moving scenes.

## Steps

1. **Build the hot iron first.** One value, the time since its blow, takes a piece from white over orange and cherry red to blue and black.
2. **Build the hammer** and look at twelve stills of a single swing until the blow has weight.
3. **Build the gorge:** two walls of rock in layers, waterfalls, a sea of mist, pines, and five hours of the day that follow one another.
4. **Plan the bridge as a list of pieces,** each with the blow that sets it. A piece waits beside its place, glows, and is struck home.
5. **Choose the three great moments** from the loudest 22 beats of their part of the song: the arch closes with a single stroke, the bridges of the whole
   gorge come up with their lanterns, and a cathedral of iron leaves grows out of the mist.
6. **Lay the views,** never two of a kind in a row: at the anvil, under the arch, along the hangers, from high above, through the scrolls of the rail.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Every second beat | the first hammer strikes, and one more piece stands |
| Loud part | a second hammer answers the first one |
| Quiet part | only every fourth beat is a blow |
| Low to high sounds | the hangers of the bridge glow and swing, each with a sound of its own |
| The loudest beats | the three great moments |

## Values that worked

- **The swing:** the hammer is lifted slowly, stops at the top and falls in less than a fifth of the beat. The stop is what gives the blow its weight.
- **The breath:** everything holds still for one long moment before the blow that closes the arch.
- **The order of the great moments:** the arch closes first, since the deck hangs from it.
- **Colours:** red, ochre and violet rock against glowing orange iron, and never a nearly black picture, also before dawn.

## What to watch for

- **The eye and the arch:** the arch runs through the deck, so a view that follows the front can end up behind an iron rib.
- **The jerk of the front:** the bridge grows in jumps, one with each blow. Let the eye glide after it.
- **The shake:** a blow shakes the picture the more, the nearer it is.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/bridgebuild.js`
- **Kit:** `mvs-sp`, `song_visualizer/kit/bridgebuild-iron.js`, `-gorge.js`, `-bridge.js` and `-events.js`

## Ideas for the next video in it

- Something else that grows blow by blow: a ship, a tower, a bell.
- A bay of the bridge that a storm tears out, and that is built finer than before.
