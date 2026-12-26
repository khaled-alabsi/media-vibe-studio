# Film set in daylight

A light video in white, black ink and one red. The roles are drawings that push each other out of the frame, and the life runs under a ruler of years.

## Videos in this design

| Video | Kind |
| --- | --- |
| Who was Chuck Norris | Actor Short |

## Inspiration

- **A film set by day instead of a dark cinema:** the viewer meets a good colleague and is glad for the late success.
- **A ruler:** it shows at one glance how long a life was and where in it one stands.
- **Paper:** at the death the photo's colour drains, and its lower part pales into paper.

## What it needs

| Tool | What it does here |
| --- | --- |
| `role_run` | six to eight drawings of the best known roles in 4 seconds without words |
| `footage_mix` | the opening photo of the actor with the name on a plain label |
| `year_ruler` | the whole life in time order, one photo for each event |
| `screen_recording` | the person's own clip on a TV in a light room |
| `memorial_fade` | the photo that pales into paper, with the name and the years |

## Steps

1. **Let the program choose the look of the drawings:** `mvs pick-drawing-look <project.json>` gives a screen print, a pencil drawing or a watercolour.
2. **Draw each role tall,** 864 x 1536 pixels, all in that one look.
3. **Choose one photo for each event,** cut tall round its subject. The subject ends in the upper three quarters, since the subtitle stands below.
4. **Tell the life in one scene** under the ruler, and never leave it before the life is told.
5. **Copy the template,** put the photos in and write the words.
6. **Look at every photo** for a camera move that goes to a part the voice does not name.

## How it follows the voice

The ruler moves to a year when the voice says it. The camera goes to a part of a photo only at the word that names that part.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| The camera went to the door of a house while the voice spoke of a person | a photo of a place rests, and the next sentence brings the next photo |
| A clapperboard stood in the opening | the actor's photo fills the frame, with the name on a plain label |

## Where its files are

- **The design's rules:** [film-set.md](../agent-context/tastes/who-is-actor/film-set.md)
- **Template:** [examples of the design](../agent-context/styles/examples/who-is-actor/tastes/film-set/README.md)

## Ideas for the next video in it

- A comedian, with the role drawings in quick pencil strokes.
