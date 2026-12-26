# Music video style: 3D world

A world built in 3D for one single song: one main figure or thing, one idea taken from the words, and a place that plays the music. It
looks like the effects of an expensive film.

## When to take it

Take it for every song with an idea of its own that no photo could show: a heart of mirrors, a race of burning motorcycles, a
sketchbook that wakes up. Take the sport film for workout music, and the fractal dive for techno without a story.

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

## How it is made

Each world is a scene of its own in the song visualizer of `mvs-sp`: `song_visualizer/scenes/<name>.js` with its parts in
`song_visualizer/kit/`. It reads the song's beat, loudness and drops, and draws the video frame by frame.

1. Write the idea in one sentence out of the words of the song.
2. Build the main figure alone and go on once a stranger can name it at the size of a thumbnail.
3. Build the place, then the light of each part of the song, then the great moments.
4. Look at stills at full size, wide and tall, and at strips of 10 frames a second of everything that walks, flies or strikes.
5. Draw a draft and watch it whole.

[Burning motorcycle race](../burning-motorcycle-race.md) shows these steps for one song from the first machine to the finished video.

## Its designs

[Burning motorcycle race](../burning-motorcycle-race.md) is the example of this style. The others are in the table "3D world" of the
[playbook's index](../index.md).
