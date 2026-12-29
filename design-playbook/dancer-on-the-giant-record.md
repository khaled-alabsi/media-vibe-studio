# Dancer on the giant record

A young woman with platinum blond hair, as small as a finger, dances on a record that turns in a living room of the
seventies at night. The grooves stand up round her as rings and play the song, and the silver arm shows how far the song is.

Dancing music is the style, whose steps are in [its own file](../agent-context/styles/dancing-music.md). How she is filmed,
cut out and lit stands in the effect [dancer cut out of a clip](effects/dancer-cut-out-of-a-clip.md), and the rings and the
mirrors in [standing grooves and a body of mirrors](effects/standing-grooves-and-a-body-of-mirrors.md).

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| Mirror Ball Heart | 2:55, 1920 x 1080, and a Short 1080 x 1920 | [long video](https://www.youtube.com/watch?v=c0_MWkISPes), [Short](https://www.youtube.com/shorts/d1i5twhdyk4) |

## Inspiration

- **The song:** disco with slap bass and strings, and the words "I got a mirror ball heart, it shines when it falls apart".
- **A real record:** its grooves are the sound, cut into black vinyl. Here one sees that sound stand up.
- **Rooms of the seventies:** wood panels, a mustard yellow sofa, a round orange lamp.
- **Left out:** any label, sign or record cover of a real company, and any real singer.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| MiniMax H3-Image | draws the dancer in three outfits, and the blurred room | MiniMax H3-Image Community License |
| MiniMax H3 with motion transfer | films her dances after the moves of a guide clip | MiniMax H3 Community License |
| BEN3 | cuts the guide's dancer and ours out of each clip | MIT |
| three.js and shaders of our own | build the record, the arm, the rings and the mirrors | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

## Steps

1. **Choose clothes of the time in three strong colours:** an emerald sequin jumpsuit, a raspberry satin suit, and a saffron
   blouse with burnt orange trousers.
2. **Take dances with wide legs and one arm pointing high.** One reads them as disco at once.
3. **Draw the room far away and out of focus.** The blur is what makes her look small.
4. **Light the scene from two sides:** the warm lamp on the left, the blue window on the right.
5. **Keep the label free of rings,** since she dances there, and keep the rings flat between her and the camera.
6. **Let the arm tell the time.** The needle stands at the edge as the song begins and at the label as it ends. It hangs in the
   air wherever the record stands still.
7. **Save the picture from above for the last chorus.** Only there does one see the whole record, full of dancers.

## The parts of the first video

| From | Colours | What one sees |
| --- | --- | --- |
| 0:00 | night blue | her outline on the standing record, and the arm comes down |
| 0:08 | orange | the needle touches the groove, the rings rise, and she dances |
| 0:20 | green | trails of light and a flight round her |
| 0:32 | pink | one dancer more every two beats, carried in by the record |
| **0:37** | gold | the first chorus: high rings, a row, and the light spots of a mirror ball |
| 0:57 | orange, then green | the second verse |
| 1:22 | pink | one dancer more with every four beats |
| **1:32** | gold | the second chorus: the camera rides over the grooves to her |
| **1:51** | pink | strings and bass: her solo, 14 seconds in one take, with the camera moving slowly round her |
| **2:10** | night blue | the arm goes up, the record stops, and she is made of small mirrors that come off |
| **2:13** | raspberry, then green | the camera flies up into the mirror ball and through [the world in it](effects/world-inside-a-mirror-ball.md) |
| **2:29** | gold | on the drop one is out of it again, and the whole record is full of dancers |
| 2:37 | pink | trails, a circle and a row; from 2:50 on the name lies small on the label before her feet |
| 2:53 | orange | the arm goes up, and the rings sink |

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | her moves begin and end on it |
| Low to high sounds | the height of the rings, from the label to the edge |
| Kick | the lamp of the room, the sparks at the needle, and the camera comes a little closer |
| Length of the song | the arm, from the edge to the label |

## Values that worked

| Setting | Value |
| --- | --- |
| Size of the record beside her | 9.3 m from its middle to its edge, with her 1.75 m high |
| Rings | 22, between 4.1 m and 8.7 m from the middle |
| One round of the record | 32 beats |
| Dancers on the whole record | 25: one in the middle, 8 on the label, 16 on the grooves the other way round |

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/giantrecord.js`, with the moves in `MOVE_DICT` and the parts in `PART_LIST`
- **Kits for every dancing video:** `mvs-sp`, `song_visualizer/kit/dancing-dancer.js`, `dancing-plan.js` and
  `dancing-stage.js`

## Ideas for the next video in it

- She jumps from groove to groove while the arm comes after her.
- The other side of the record: someone turns it over, and the colours of the room change with it.
