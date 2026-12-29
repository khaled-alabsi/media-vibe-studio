# Taste: pub-counter

Style: `who-is-singer`

Changes: the look of the two or three moments of a story that happen in a pub, a bar or a club where somebody was in disguise. There a leather cap and
mirrored sunglasses lie on a counter, with two drinks beside them, and later only the empty glasses are left. Every other scene is full screen
photos. The order of the scenes, the words, the voice and the music stay the style's.

Atmosphere: a pub counter late in the evening, polished red wood under two green lamps, bottles melting into warm lights behind it, and nobody to be seen.

Feeling: delight in a prank that worked, and then the doubt whether it ever happened: only one person tells of it.

Look: deep red and brown wood, brass, golden lamplight, black leather and dark mirrored lenses; the camera goes slowly nearer.

Themes: a famous person who went out unseen; a night with friends in disguise; a story that one witness tells and nobody else confirms; the wish to be
nobody for an hour.

Not for: a singer's whole life, a story with no night out in it, a fight with alcohol, a story of a death, and a meeting that photos show.

Example and template: `agent-context/styles/examples/who-is-singer/tastes/pub-counter/` (its `README.md` names the sample, and `template/` is the
project a new video starts as a copy of).

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything else the
style says of that scene still holds (what it tells, when things come in, which photo to choose).

## Every worker

- The project's `style` is `black`, so that the picture never goes white between two scenes.
- The counter is drawn: say so in the description, and never call it the real pub, in words or on a label.
- The drinks are a beer and a white wine. When the story names others, draw them first (`scripts/last-orders/pub.py`).

## Scene plan

- The opening is a full screen photo of the singer (`spotlight_photo`). The counter does not show there, since nobody knows yet of a pub.
- The counter tells two moments, each once, with full screen photos between them:

| The sentence says | The counter |
| --- | --- |
| what the disguise is, or that somebody stands at the bar in it | `pub_counter` with `view` `hiding`: `look` |
| what is ordered | `pub_counter` with `view` `hiding`: `served` at that word |
| they are still there | `pub_counter` with `view` `leaving`: `look` |
| they left, or nobody else saw it | `pub_counter` with `view` `leaving`: `gone` at that word |

- All other scenes: full screen photos (constitution rule 44, step 5), `footage_mix` with `how` `slide` for a part with many photos,
  `spotlight_photo` for one photo to a sentence, `tour_photos` for one part of the life.
- The closing question: `depth_photo`, as the concept says.
- Use no `stage_bar`, `gold_disc_wall`, `memorial_photo` or `text_card` in this taste: they belong to another design.
- Your own look at the built video refuses as `major` drinks that stand there before the words order them, empty glasses before the words say that
  somebody left, the same view of the counter twice, and words that tell the story of the one witness as a proven fact.
