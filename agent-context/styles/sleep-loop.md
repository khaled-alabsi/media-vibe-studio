# Style: sleep loop

Fits: music and noise to fall asleep to, for babies and for adults: one quiet sound of about five hours over one dark, beautiful picture that
moves a little and repeats with no seam.

Playbook: `music-video` (`agent-context/playbooks/music-video.md`). Types: none yet.

This style has no template, since each video gets a picture of its own. Its example is `design-playbook/sleeping-animal-in-a-night-loop.md`: read
it to its last line before the first step.

## What the viewer sees and hears

1. **One picture for the whole video:** somebody or something asleep, or a lonely quiet place, in a wide dark night with one low light.
2. **Slow life in it:** the sleeper breathes, stars twinkle, clouds drift, rain falls, a lamp glows and fades. Where a night sky is seen, also through
   a window, something quiet travels through it: a far flying star or a small cloud. After one minute the picture is back at its start, and nobody
   can say where.
3. **A sound that never surprises:** as loud after four hours as after one minute.
4. **The video's own picture as its thumbnail,** a little brighter, with no words and no letters over it: never another picture, such as a sleeping
   baby with ZZZ.

## What to avoid

| Never | Because |
| --- | --- |
| A second louder than those just before it, a drum, a high sharp tone | it wakes the sleeper |
| A cut, a change of picture, a word that comes or goes | a new thing on the screen wakes the eye: only the small faint letters MVS stand in one place all the time |
| White or bright blue areas, flicker, fast movement | the sleeper's room gets bright |
| Three minutes of noise repeated for hours | the ear finds the repeat: make noise ten minutes long |
| A short tall version, a video on TikTok | nobody falls asleep in one minute |
| The picture or the sleeper of an earlier video | each video has a picture of its own |

## Calm sound

Every command runs from the folder of Media Vibe Studio: `.venv/bin/python scripts/song-making/make_sleep_sounds.py ...`. Its `--help` lists all.

1. Choose one kind:
   - **Noise alone:** `noise <kind> <out.wav> --seconds 600`.
   - **Two noises over each other**, such as rain and a heartbeat: `layer <noise> <noise> <out.wav> --second-below 4 --seconds 600`.
   - **A song:** `calm <song.wav> <out.wav>` takes its sharp heights off and holds its loud parts back. For adults add `--speed 0.8`, which plays it
     slower and deeper. `mix` lays a noise under it. Then join it with itself, `join <calm.wav> <calm.wav> <out.wav>`, or silence comes at each repeat.
   - **Several pieces as one long sound:** `join <pieces> <out.wav> --over 8`, each piece calmed before. Begin with the livelier pieces and end on noise.
2. Ask the music model for a song of this style without drums, without a voice in front and without sudden parts, "the same gentle loudness from
   the first second to the last".

**Go on when** the last line says `EVEN`. When it says `NOT EVEN`, make the piece again.

## Sleep pictures

1. Write one sentence for the picture: who sleeps, on what, under which sky, lit by what. An animal or a toy sleeps in a video for babies.
   Adults get a wide, lonely, quiet place, such as a cabin on a moon.
2. Ask the picture model for a wide picture, seen from far, dark, with one low warm light and a large calm part (sky, sea, clouds). Name what
   shall not be there. When rain shall fall, ask for clear air: the loop brings the rain.
3. Look at it at full size: face, paws, closed eyes, no letters, nothing that belongs to no part of the picture.
4. Look at it 320 pixels wide, since it is the thumbnail too: the sleeper or the main thing must be seen at once. When it is lost in the night, ask
   for it larger or with a clearer light.

**Go on when** the picture would hang on a bedroom wall and is understood at 320 pixels.

## Picture loop

1. Write the look of the picture into a JSON file. `scripts/song-videos/picture_loop_page.html` says what a look can hold: `breath`, `lights`, `stars`,
   `flow` (clouds of the picture that drift), `mist`, `water`, `rain`, `motes`, `push` (the eye's own small way), `travel`, `dark` and `mark`. Places run from
   0 to 1. `mark` is the place of the letters MVS: a fifth of the picture away from its edges, never on the sleeper or on a light.
2. Let everything move by whole turns within the minute: 12 to 16 breaths for a sleeper, about 3 turns for a cloud that drifts 2 hundredths of the
   picture. A longer way shows each cloud twice.
3. Give every picture with a clear night sky a `travel`: one star with a faint tail, or one cloud, that crosses the open sky once in the minute and is
   out of sight at the loop's start and end. Its `boxes` hold the open sky alone, one box for each pane of a window, never a tree or a curtain. In a sky
   without stars, such as one full of rain, the rain is the movement.
4. Draw four moments and look at them at full size:
   `node scripts/song-videos/draw_picture_loop.mjs <mvs-sp folder> <looks.json> <name> <out.jpg> --at=0,0.3,0.55,0.75`.
5. Look for a light in the shape of a box, rain that falls inside a room, an edge seen twice, a star or a cloud in front of a thing that is nearer, and
   a sleeper whose face is pulled along.

**Go on when** the four moments show the same quiet picture and none of these faults, and what travels stands at another place of the sky in the second,
third and fourth.

## Sleep video

1. Make everything with one command: `bash scripts/song-videos/make_sleep_video.sh <looks.json> <name> <sound.wav> <mvs-sp folder>`. It draws the loop, checks
   every picture of it for a line, a jump and a seam, refuses a starry sky through which nothing travels, takes the thumbnail from the loop, makes one
   minute with sound, and joins the five hours.
2. Look at the thumbnail. For another moment of the loop: `.venv/bin/python scripts/song-videos/draw_sleep_thumbnail.py <loop.mp4> <out.jpg> --at <second>`.
3. Watch the whole minute with sound, and look at one picture from the first, the third and the last hour of the finished file.
4. Name in the title the piece, the length, what one hears and its use: "Warm White Noise: 5 Hours of Even, Dark Noise for Baby Sleep". The
   description says what one hears, what the picture shows, and that the sound fades out at the end. For babies it also asks to set the sound low
   and far from the crib. Promise no effect on health.
5. Upload the long video only, into the playlist of its kind. Declare a video for babies as made for kids (`YT_MADE_FOR_KIDS=yes`).

**Go on when** the minute shows no fault and the finished file has its full length.
