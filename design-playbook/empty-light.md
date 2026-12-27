# Empty light

A dancer from an old film dances on a dusty stage, vanishes, and leaves her steps and the light. Later a red curtain rises on a light with nobody in it.

## Videos in this design

| Video | Kind |
| --- | --- |
| Anna Pavlova: the dance that dies with her | Quotation Short |

## Inspiration

- **The empty light:** two nights after Anna Pavlova died, a theatre in London played the music of her Swan, and the curtain rose on an empty stage with a
  pool of light.
- **The steps:** she wrote that real success would be to teach somebody else, and to feel that this dancer's little feet were the feet of Pavlova.
- **The dancer:** a film of 1916 shows her dancing alone before plain black, so she herself can stand on the stage.

## What it needs

| Tool | What it does here |
| --- | --- |
| `dust_steps` with `clip` | the filmed dancer in the light, her steps in the dust, and the smaller steps that follow |
| `dust_steps` with `curtain` | the red curtain rises on the empty light |
| `transcript_quote` | the words over the full screen portrait, first and last |
| `footage_mix`, `spotlight_photo`, `year_ruler` | full screen films and photos between the scenes on the stage |
| `depth_photo` | the last photo, whose person comes forward before the closing question |

The stage is drawn in 3D. Its boards are a photographed wooden floor (CC0).

## Steps

1. **Find the film first.** The person must be alone and whole before plain black. No such film, no dance.
2. **Prepare it.** Lift the grey and cut the noise off the black: `ffmpeg -vf "format=gray,eq=gamma=2.3,lut=y='clip((val-52)*1.8\,0\,245)'"`.
3. **Write down where the standing foot is** in the clip, one line wherever its way bends. The tool holds that foot on the boards.
4. **Test the meaning on stills without words.** Ask somebody who knows nothing of the story what the light and the steps say.
5. **Keep the stage for two moments.** Full screen photos and films tell the rest.

## How it follows the voice

The dance starts with the sentence on her art, and she vanishes while its last words are spoken. The smaller steps come at the word that names the pupil. The
curtain rises with the words that say so, and the camera goes to the light at the scene's last sentence.

## Values that worked

- **1.6 seconds** for her to vanish: she fades, and nothing jumps.
- **5.2 seconds** for the curtain, as slow as the words "The curtain rose slowly".
- **0.6 of her size** for the pupil's steps, so one sees that they are somebody else's.
- **One second** of the empty light after the last word.

## Faults it had, and what mended them

| What one saw | What mended it |
| --- | --- |
| Her head vanished when she turned her back | Her dark hair goes with the black: take seconds in which she faces the viewer |
| Grey blocks swam round her | The darkest levels of the film are cut off before it is used |
| Paper-like shoe prints | Steps press into the dust and show the dark wood, with a pale rim |
| A second, brown curtain hung behind the red one | The stage behind the red curtain is plain dark, so only one curtain is seen |
| Her shadow on the boards looked like a wing | The lamp hangs nearly over her, so her shadow stays small at her feet |

## Where its files are

- **The design's rules:** [empty-light.md](../agent-context/tastes/quotation/empty-light.md)
- **Example:** [its scenes and tools, on the page of the examples of the design](../agent-context/styles/examples/quotation/tastes/empty-light/README.md)

## Ideas for the next video in it

- A mime or a stage actor, with an empty chair in the light.
