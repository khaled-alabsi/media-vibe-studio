# Graveyard that plays the song

Skeletons climb out of an old graveyard under a giant moon and become an army that jumps to the beat, while the tombstones rise and sink with the music.

## Videos in this design

| Video | Length and size |
| --- | --- |
| Rise of the Dead | long video and Short |

## Inspiration

- **The title of the song,** taken at its word and with humour: the dead come to a concert.
- **The growth of the song:** one hand out of the earth, then a few who crawl, then an army.
- **Old graveyards on a hill:** stones of many shapes, tilted, half sunk, with candles between them.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, with code of our own | draws the graveyard, the skeletons, the moon and the light | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model takes part.

## Steps

1. **Build the graveyard before the skeletons:** stones of four shapes, with other widths, heights and tilts, in groups with gaps. An even row looks like a chart.
2. **Put a heap of broken earth at the foot of each stone** that moves, so it seems to push through the ground.
3. **Show each stone against how loud its own sound gets in this song.** Then every stone moves, the high ones too.
4. **Let the dead get up in steps:** claw, crawl, walk, run, jump.
5. **Fill the near ground:** candles, open graves, hands, old bones.
6. **Place the great moments in the loudest parts:** a king who swings a church bell, riders on horses of bone, a dragon of bone before the moon.
7. **Give a calm view one guest:** ravens, a lantern, bats, a skeleton with a guitar.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Beat | the army jumps and bangs its heads |
| Low to high sounds | the tombstones, which fill with glowing signs, and the ribs of a huge half-buried skeleton |
| Loudest parts | the king, the riders or the dragon, and in the last one the king and the dragon together |

## Values that worked

- **Another light in each part of the song:** sky, fog, the ring round the moon and the colour of the glow all change.
- **No stone stands between the king and the places he is seen from.**

## Where its files are

- **Scene:** `mvs-sp`, `song_visualizer/scenes/graveyard.js`
- **Its parts:** `mvs-sp`, `song_visualizer/kit/graveyard_props.js` and `graveyard_world.js`

## Ideas for the next video in it

- Another crowd that wakes up for a concert, such as the statues of a park or the scarecrows of a whole valley.
