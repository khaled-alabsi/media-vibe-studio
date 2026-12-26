# Endless fractal dive

One flight that never ends and is never cut, into a world of folded forms in which the same world opens again and again. The forms, the colours and the light
move with the song.

## Videos in this design

Each song has a fractal of its own, so that no two videos look alike. These two show the range:

| Video | What one falls through |
| --- | --- |
| Endless Door | a shaft of folded stone, coloured and eerie, with a mouth in its wall behind which the same shaft waits |
| Velvet Breath | a rose of velvet with the next rose in its heart, and rings of golden threads |

## Inspiration

- **A formula one can zoom into for ever:** the Mandelbrot family, whose forms come again inside themselves.
- **Psychedelic techno:** a beat that goes on without a break asks for a picture that goes on without a break.
- **Things nobody can name:** skin, bone and shells of no known creature. A viewer keeps watching because he wants to know what comes next.

## What it needs

| Tool or model | What it does here | Licence |
| --- | --- | --- |
| three.js, one fragment shader of our own | draws the whole world from a distance function | MIT |
| the song visualizer of `mvs-sp` | reads the song and draws the video frame by frame | in its repository |

No picture model and no video model takes part.

## Steps

1. **Choose the formula.** Take another kind of fold for each song, and never one an earlier video used.
2. **Find the point one falls to.** Round it the world must be the same again after a turn and a shrink. It lies deep inside its part of each fold, never on a
   mirror, or things appear out of nothing.
3. **Hand over without a seam:** start the drawing a few steps behind the eye. When the eye is one step deeper, all numbers jump back by one step, and the picture
   stays the same. Compare two stills 0.04 seconds apart at three hand-overs.
4. **Give it material and light:** deep shadow, coloured mist, light from inside the forms, one strong light from one side.
5. **Tie the formula to the sound:** angle, size and offset of the folds follow bass, middle and high, slowly enough that one form grows into the next.
6. **Lay the equalizer into the forms:** rings, threads, teeth or lamps, 64 of them, each with its own sound.
7. **Add two or three great moments** that happen on the way, while the flight goes on.
8. **Check** single stills at full size for sand and flicker, then three stills 0.2 seconds apart at every change.

## How it follows the sound

| Sound | What moves |
| --- | --- |
| Kick | pushes the flight on, forms jump open |
| Bass, middle, high | the folds' angle, size and offset |
| 64 bands | rings, threads or lamps in the forms |
| Loudest parts | the world changes its matter: petals turn to metal, walls draw back, a body turns inside out |

## Values that worked

- **The eye turns at most about 0.35 to a side,** slowly. All camera numbers come from smooth functions of the time.
- **A form takes 24 beats** to grow into the next one.
- **Under 90 milliseconds a picture** at 1920 x 1080 on the RTX 3060, since four moments are drawn for each picture of the video.
- **The name stands once,** small, in the last seconds.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The camera switched between views, and the dive broke off | one unbroken dive from the first to the last second |
| The artist's name came several times and distracted | it comes once, at the end |
| Fine sand that flickers | the detail ends at the size of a pixel |
| Far forms became brown mud | glowing veins on forms too small for their pattern |
| Two forms read as a cross | no fourfold symmetry seen straight from the front |

## Where its files are

- **Endless Door:** `mvs-sp`, `song_visualizer/scenes/fractal.js`, `kit/fractal-forms.js`, `kit/fractal-render.js`
- **Velvet Breath:** `mvs-sp`, `song_visualizer/scenes/velvetrose.js`, `kit/velvetrose-render.js`

## Ideas for the next video in it

- Stranger surfaces: colours that slide as on oil, living things that turn towards the eye.
- One thing of known size that is met again and again, so one feels how large the world is.
