# Voice left on the tape

A recording room on the evening before a singer's last song and on the morning after it. The headphones that hung at the microphone lie on
the stool, and the tape has moved from the left reel to the right.

This design is accepted on two still pictures. No video in it exists yet.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| none yet | | |

## Inspiration

- **The person's story:** Freddie Mercury recorded his voice for the last time in May 1991, for "Mother Love". He died in November, and the three
  others of Queen finished the song and released it in 1995. For "The Show Must Go On" he drank a vodka and sang.
- **One sign with one meaning:** the tape on the right reel is his voice. He is gone, and it is still there.
- **What was left out:** a figure of the singer, words of a song, the name of a maker on any machine or bottle, and the look of the real studio.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| Blender 5 with Cycles | draws the room | GPL, the pictures are free to use |
| Poly Haven's wooden stool, worn wooden floor, oak veneer and rough linen | the stool, the floor, the strips on the wall and the side walls | CC0, no credit needed |
| `scripts/last-take/studio.py` | builds the microphone, the headphones, the glass, the bottle and the tape machine, and draws each picture | part of the program |

## Steps

1. **Check that the story fits.** A source must tell of the singer's last recordings, or of a recording finished without them.
2. **Fetch the models:** `SSL_CERT_FILE=$(.venv/bin/python -m certifi) .venv/bin/python scripts/last-take/fetch_assets.py <models folder>`.
3. **Draw a picture:** `blender -b -P scripts/last-take/studio.py -- <models folder> <out folder> 128 before after`.
4. **Compare the two pictures side by side.** One must see in both where the headphones are and on which reel the tape lies.

## How it follows the sound

Not decided yet: no video exists.

## Values that worked

- The camera 1.4 m before the microphone, at a height of 1.60 m, looks a little down, so that the reels, the glass and the microphone are all seen.
- 24 samples for a try, 48 for a closer look, 128 for a picture to show.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| A music stand hid the tape reels | the stand was taken out |
| Metal plates on the reels hid how much tape lay on each | the upper plates are off, as on many studio machines |
| The wound tape looked like a smooth bun | edges sharper than 35 degrees stay sharp |
| The full glass looked like the empty one | a bottle stands beside it in the evening and is gone in the morning |

## Where its files are

- **The scene:** `scripts/last-take/`

## Ideas for the next video in it

- The other musicians' instruments stand round his microphone when they finish the song.
