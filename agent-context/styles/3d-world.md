# Style: 3D world

Fits: every song with an idea of its own that no photo could show, as a long video and a Short: a heart of mirrors, a race of burning
motorcycles, a sketchbook that wakes up. A world is built in 3D for this one song: one main figure or thing, one idea taken from the words,
and a place that plays the music. It looks like the effects of an expensive film. Take `sport-film` for workout music, and `fractal-dive`
for techno without a story.

Playbook: `music-video` (`agent-context/playbooks/music-video.md`). Types: none yet.

This style has no template, since each song gets a world of its own. Its example is `design-playbook/burning-motorcycle-race.md`: read it to
its last line before the first step. All worlds that exist are in `design-playbook/index.md`, "3D world".

## What the viewer sees

1. **One main figure or thing,** whole in the wide and in the tall video, which fills at least a third of the width in most views.
2. **A world no other video has.** Each song gets its own, and it is never used a second time.
3. **An equalizer that belongs to the world:** needles of a black sea, lamps of a street, flames on a kerb.
4. **A view and a light of its own for each part of the song.**
5. **Two or three great moments** in the loudest parts, each changing the whole picture for 8 seconds or longer. The strongest one starts on
   the first beat of the drop.

## What works

- Real materials: worn metal, wet stone, cloth with folds, skin and fur with light and shadow on them.
- Speed that changes with the song, for the eye as for the figure.
- Fights and blows with weight: a swing, a hit that stops both for a moment, and damage that stays.
- Machines, ships, giants, storms and creatures of the sea in loud songs, drawn figures that dance in light ones.
- Explosions and rockets in the extreme parts of battle songs.

## What to avoid

| Never | Because |
| --- | --- |
| Smooth clay figures and flat white material | they look cheap |
| An open human face as the main figure | it looks like a shop-window doll: give it a helmet or a mask, or take an animal |
| Every extra at once | one guest in each view is enough |
| Animals that glide, fly backwards or keep one steady pace | head first, feet on the ground, slow and fast |
| Things on the floor that move along with the figure | each one has its fixed spot |
| A main figure half hidden behind something | the viewer takes it for a fault |
| Rats, and doors as the main thing | they were refused |
| A flat pattern or bars alone | it is no place one can be in |

## How it is drawn

three.js, a 3D library for web pages, draws every frame in a browser without a window. No picture model and no video model takes part.

- **Your files:** `song_visualizer/scenes/<effect>.js` in `mvs-sp` for the song, the views and the events, and
  `song_visualizer/kit/<effect>-<part>.js` for each large part (figure, city, fire).
- **What you start from:** `kit/stage.js` gives light, glow and sparks, and `kit/song.js` gives the beats and the loudness.
- **Same picture at every call:** a frame depends on its second and the seed alone, never on the frame before it.

## Song idea

1. Write the idea in one sentence out of the words of the song ("three motorcycles with wheels of fire race through an empty city").
2. Look for it in `design-playbook/index.md`, "3D world". Change it when a video has it already.
3. Choose the main figure or thing: a machine, an animal, a creature, or a figure in a helmet or a mask.
4. Write down what each main thing is made of, how light falls on it, and how it moves in life.
5. Plan the views, the two or three great moments, and the thing of the world that plays the song.

**Go on when** no main thing in the plan is flat or one plain colour, and every one of them comes from the song.

## Main figure

1. Build it alone, before anything else. Give it worn metal, folds, skin or fur, with one strong light from the side.
2. Draw it from the front, the side and between both. Copy `stills.mjs` and its page from another world's folder in `temp/` of `mvs-sp`:

   ```bash
   bash scripts/song-videos/draw_stills_on_pc.sh <effect> <song> stills.mjs --features <song> --stills 1,2,3 --size 1920x1080 --card 3060
   ```

3. Lay the still beside a real photo of the same thing.

**Go on when** a stranger names the figure at the size of a thumbnail, and nothing on it looks like plastic or clay.

## Movement

1. Build every step, blow and beat of a wing as whole-body poses: wind-up, hit, follow-through.
2. Put each foot, wheel and hoof on what lies under it. Let the scene's `check(t)` give the lowest point of every foot, and run it for every
   quarter of a second of the song.
3. Turn an animal along its own way, head first, and let it stand, walk and run as the song gets louder.
4. Give a fight two sides with different moves.
5. Draw a strip of 10 frames a second of everything that walks, flies or strikes.

**Go on when** no foot slides or sinks in, nothing flies backwards, and nothing passes through a body.

## Place

1. Close the place with walls, hills or things worth looking at. A bare floor up to an empty horizon looks unfinished.
2. Give everything on the ground a fixed spot, worked out from the way and never from where the figure is now.
3. Give each part of the song its light: one strong colour from one side, a second one from the other. Sky, ground and figure never share
   one hue.
4. Set the views. In two of three the main figure fills at least a third of the width, and it is whole in the wide and in the tall video.

**Go on when** the stills of all parts of the song look like different places of one world, and no still is nearly black or washed out.

## Sound and light

1. Tie everything that moves to `song.buildPulse()`, the steady beat from the first to the last second.
2. Give kicks, snares and hi-hats a thing of their own. `song.bandsAt(t)` gives the loudness of each pitch for the equalizer.
3. Let the speed of the figure and of the eye change with the song.
4. Show one guest in each view.

**Go on when** a still just before a beat and one just after it differ at first sight.

## Great moments

1. Start each one on the first beat of a drop. `song.findLiftBeats()` names the drops, and `song.findExtremeSpans(0.9)` the loudest parts.
2. Change the shape of the place, the light, the size of things and the camera at once, for 8 seconds or longer.
3. Let the seed choose their order.
4. End each one on something strong, never on a picture its things have left.
5. Show the artist's name once, small, on a thing of the world.

**Go on when** a still from the middle of each moment stands out beside five calm stills at the size of a thumbnail.

## Song draft

- Look at strips of 10 frames a second of every loud part, wide and tall.

## Song video

- **Texts:** write the three upload texts by hand, in the shape of another world's.
- **Label:** a 3D world gets no label for AI-generated pictures, since a program draws it.
