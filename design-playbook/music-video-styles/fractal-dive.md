# Music video style: fractal dive

One flight that never stops and is never cut, into a world in which the same form opens again and again inside itself. Light, colour and
form move with the song.

## When to take it

Take it for techno and psychedelic techno: a beat that never breaks off asks for a picture that never breaks off. Leave it for songs whose
words tell a story, since a fractal shows no people and no events of a life.

## What the viewer sees

1. **One unbroken dive** from the first to the last second.
2. **A place nobody can name:** skin, bone, shells or glass of no known creature, mostly in deep shadow and coloured mist.
3. **Something half seen ahead,** which the dive then reaches and which is new when it comes.
4. **Colours that slide into each other** as on oil or on the wing of a beetle.
5. **Two or three great moments on the way:** the world changes its matter, while the flight goes on.
6. **The artist's name once,** small, in the last seconds.

## What works

- The eye turns little and slowly, at most about 0.35 to a side, so the viewer can sink in and discover.
- A form takes 24 beats to grow into the next one.
- Light comes from inside the forms, and pulses of it run through them on the beat.
- One thing of known size is met again and again, so one feels how large the world is.

## What to avoid

| Never | Because |
| --- | --- |
| A cut, a jump to another view, a stop or a look back | the viewer is torn out of the dive |
| The artist's name during the dive, or more than once | it distracts |
| Things of home: a flower, a rope, a jewel | the world shall stay alien |
| The same view for three minutes | nobody waits for what comes next |
| Fine sand, flicker or brown mud far away | the detail must end at the size of a pixel, and far forms get glowing veins |
| Fourfold forms seen straight from the front | they read as a cross |
| A fractal an earlier video used | each song has a kind of its own |

## How it is made

Follow the [workflow of the fractal dive](fractal-dive-workflow.md) from the song to the upload. It is drawn by one shader of our own in the
song visualizer of `mvs-sp`; no picture model and no video model takes part, so the video needs no label for AI-generated pictures.

| Work | Tool |
| --- | --- |
| A fractal with a formula of its own | `song_visualizer/kit/fractal-forms.js` and `fractal-render.js` as the pattern to follow |
| A fractal out of the shared kit | `song_visualizer/kit/foldworld-*.js`, whose worlds `song_visualizer/search/fold-search.mjs` finds |

Before the video goes out, look at single stills at full size for sand, and at three stills 0.2 seconds apart at every change: they
show one movement.

## Its designs

| Design | Songs |
| --- | --- |
| [Endless fractal dive](../endless-fractal-dive.md), the example of this style | Endless Door, Velvet Breath and every other techno song with a fractal |
