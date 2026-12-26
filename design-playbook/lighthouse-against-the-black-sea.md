# Lighthouse against the black sea

The last lighthouse stands on a rock in a sea of black liquid that rises in thousands of needles. The whole song is their duel: the sea climbs the tower, and the
beam of the lamp beats it back.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Black Water | long video and Short |

## Inspiration

- **The song's words:** deep, cold, black, a water that swallows and a storm that is a breath.
- **Iron liquid over a magnet:** it swells, grows sharp needles and melts back into one smooth skin. It looks alive, and it answers a sound at once.
- **A long, quiet intro:** it asks for a picture as strong as the loud parts, so it shows a black mirror under stars and a drowned town below it.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with shaders of our own | draws sea, tower, beam and sky | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Build the liquid first,** alone and close. Magnets travel under it, meet and join. Each draws up a thick swelling, and the needles grow out of the swelling.
2. **Keep it black.** Its colour comes only from the mirrored sky and a thin film of oil on the rims.
3. **Build the tower** with stone, windows and a lamp room, and let black scars stay on it after each part, so that one sees who is winning.
4. **Make the beam a weapon:** a cone with dust and rain in it, a pool of light on the water, steam and a bare lane where it hits.
5. **Plan the views of the loud parts.** At most every third one shows the tower whole in the middle.
6. **Build the three great moments** for the loudest parts, then the clear morning at the end.
7. **Check** the liquid at full size in four states: still, swelling, needles, melting.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Bass | the liquid stands up in needles |
| Beat | the needles rise, and melt back until the next beat |
| Bar | the beam turns once |
| 64 bands | a ring of tall black spikes round the rock, each with a rim of light |
| Three loudest parts | the sea opens as a whirl with the drowned town on its wall, a wave as high as a mountain rises behind the tower, the sea closes over the tower and bursts with light |

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The liquid read as a field of cones on a floor | first a swelling, then many close needles that lean outwards from a broad wet foot |
| The beam was a pale strip that ended in the air | a cone to the horizon that makes the liquid recoil |
| The loud parts were as calm as the intro | black hills of water, waves on the tower, a camera that is thrown about |
| The clouds looked like marbled paint | soft layers, lit from below by the lamp and from inside by lightning |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/lighthouse.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/lighthouse-*.js` (sea, beam, tower, forms, events)

## Ideas for the next video in it

- The same liquid in another place, such as a cave or a glass vessel.
