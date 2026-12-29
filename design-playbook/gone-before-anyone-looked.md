# Gone before anyone looked

A pub counter at night. A leather cap and mirrored sunglasses lie between a beer and a white wine; then both glasses are empty, and the cap
and the sunglasses are gone.

This design is a draft: two still pictures exist, and no video.

## Videos in this design

| Video | Length and size | Link |
| --- | --- | --- |
| none yet | | |

## Inspiration

- **The story:** the actress Cleo Rocos tells in her book of 2013 that she, Kenny Everett and Freddie Mercury took Princess Diana to a London pub in an
  army jacket, a leather cap and dark glasses, and that Diana ordered a white wine and a beer and nobody knew her. No second witness tells it, and one
  historian doubts it.
- **One sign with one meaning:** the cap and the sunglasses are somebody in hiding. When they are gone, two empty glasses are all that is left, as
  one person's word is all that is left of the evening.
- **What was left out:** people, a crown, a newspaper, the pub's name and front, and the real pub's inside. The words of the video say whose story it is.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| Blender 5 with Cycles | draws the counter | GPL, the pictures are free to use |
| Poly Haven's wine bottles, dark wood, rosewood and leather | the shelves, the counter and the cap | CC0, no credit needed |
| `scripts/last-orders/pub.py` | builds the counter, the lamps, the cap, the sunglasses and the glasses, and draws each picture | part of the program |
| `scripts/last-take/studio.py` | its shapes, surfaces and camera are used here too | part of the program |

## Steps

1. **Check that the story fits.** Somebody was somewhere unseen, and one witness or none tells of it.
2. **Fetch the models:** `SSL_CERT_FILE=$(.venv/bin/python -m certifi) .venv/bin/python scripts/last-take/fetch_assets.py <models folder> pub`.
3. **Draw a picture:** `blender -b -P scripts/last-orders/pub.py -- <models folder> <out folder> 128 there gone`, about 43 seconds each on the Mac.
4. **Compare the two pictures side by side.** One must see at once what is missing in the second.

## How it follows the sound

Not decided yet: no video exists.

## Values that worked

- The camera stands 1.10 m before the counter at a height of 1.56 m, with a lens of 46 mm; an opening of 1.8 melts the bottles into colours.
- One warm lamp each side, a red light from the left and a faint blue one from the right.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| A white rectangle hung over the shelves | the light there is hidden from the camera and from the mirror |
| Leather and brass looked dull | the other lights still show in their shine |
| The bottles drew the eye away from the counter | a wider lens opening, and a camera closer to the things |
| The sunglasses ran into the cap | the cap stands further back |
| The foam was a flat lid, and its traces in the empty glass looked like wires | a dome of many bubbles, and torn patches of small dots |
| The foot of the wine glass looked like chrome | the glass stands a hair inside the counter: air under it mirrors everything |
| One lamp switched off in the second picture looked like a mistake | both lamps are lit in both |

## Where its files are

- **The scene:** `scripts/last-orders/`, with the shared parts in `scripts/last-take/`

## Ideas for the next video in it

- A third picture: the clothes lie folded on a chair the next morning, since Rocos tells that they were sent back.
