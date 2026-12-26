# Room that plays by itself

A small white room with one crooked chair, in which the instruments play with nobody there. Every new sound of the song lays a turning ring round the chair, until the
room is a clockwork of music that tears off its house and flies.

## Videos in this design

| Video | Length and size |
| --- | --- |
| One Room Orchestra | long video and Short |

## Inspiration

- **How the song is made:** one person records a sound, plays it again and again, and lays the next one over it. The rings are those loops.
- **Its words:** "Four white walls and a crooked chair", "Rain keeps time in a coffee cup" and "Lifting off the floor" give the room, the cup and the flight.
- **A doll's house:** the room is cut open on one side, and you look in from outside.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the room, the rings and the world outside | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Draw the empty room** in the light of one lamp, and compare it with a photo of a real old room. Go on when plaster, wood and glass look real.
2. **Draw one ring** that turns and flares up in time, then the others. All of them turn once in the same four bars.
3. **Let the instruments play:** the guitar floats where hands would hold it, the strings move with the notes, and the chair rocks on the beat.
4. **Build the view outside** for each part of the song: a grey courtyard, the roofs of a night city, a sea of cloud, a sky of coloured oil, a field of stars.
5. **Build three great moments** and place them in the loudest parts.
6. **Bring it to rest:** the rings stop one after the other, and the room sinks back into its house.
7. **Check a strip of 12 stills over one bar.** Each ring's sound must flare where the ring passes its reading head.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | the chair rocks |
| A new layer of the song | a new ring is laid round the chair |
| 64 bands from low to high | the teeth on the rings, the low ones inside and the high ones outside |
| Loud parts | the walls unfold into a flower of a thousand rooms, a spark sets the rings alight with paint, or all rooms stand inside a giant guitar |

## Values that worked

- **Light:** cold rain light and one warm lamp at the start. Each ring then brings a colour of its own, such as copper, sea green, violet or gold.
- **The eye:** slow and close at the start, and between the turning rings in the solo.

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/oneroom.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/oneroom-*.js` (room, rings, outside, events)

## Ideas for the next video in it

- Another place where one person makes everything alone, such as a kitchen or a night train's compartment.
