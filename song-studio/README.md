# Song Studio

On this page you make a song and its music video from your phone.

It has three screens. **Video** is a wall of video templates, each with a moving picture. **Song** holds the
music styles, where every part of the sound and every section of the words stands in a box of its own.
**Build** puts a song and a template together.

## What you need

- The page and its server, which run on any computer that has this repository's Python environment, Node.js
  and FFmpeg.
- [mvs-sp](https://github.com/khaled-alabsi/mvs-sp), which sings the songs and draws the videos. It can run on
  another computer. Its song model, ACE Music V1 Flash, needs an NVIDIA card with about 11 GB of free memory.

## Start it

Run these in the repository's folder, with the address of your mvs-sp in the second one:

```bash
npm ci && npm run build:song-studio
.venv/bin/python song-studio/server/song_studio_server.py serve --data output/song-studio --provider http://127.0.0.1:8791
```

Open `http://<the computer's address>:8841/` on a phone in the same network. The page asks for no password,
so keep its port closed to the internet.

When mvs-sp runs on a computer that sleeps, add `--wake-card <its network card's address>`,
and Song Studio starts that computer over the network as soon as a song or a video waits.

## Make a song and its video

1. On **Song**, pick a music style or a song template and change its boxes. A box you switch off is left out of
   the song, and "What the model reads" shows the text that goes to the model.
2. Write the words, set the length and press "Generate the song". The song appears under "My songs".
3. On **Video**, open a template, change its colours or add a second effect, and press "Use this".
4. On **Build**, tick tall, wide or both. "Try 10 seconds" gives a small, quick look at the loudest part, and
   "Build the video" draws the whole song.

"Save" on the first two screens keeps your changes as a new style, song template or video template.

## Fill it with your own

- **Styles and songs you have:** `import --data <folder> --styles <file.json>` reads styles in the shape of
  `seed/styles.json`, and `import --data <folder> --library <folder>` reads a library of songs as song templates.
- **Moving pictures of the templates:** `make-loops --data <folder> --song <song file>` has the running server
  draw a short clip of every effect to that song. Your own songs and videos go first.

Everything you make is in the `--data` folder, one file per item, so a copy of that folder is a backup.

## Tests

```bash
cd song-studio && ../.venv/bin/python -m pytest -q
npm run build:song-studio && node --test song-studio/tests/song_studio_page.e2e.test.mjs
```

The first line tests the server. The second, run in the repository's folder, opens the page in Chromium and
WebKit and needs both once: `npx playwright install chromium webkit`.
