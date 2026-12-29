# Taste: hidden-globe

Style: `quotation`

Changes: the tools of two moments, the finding of a last present and the count of who is gone. The order of the parts, the words, the voice and the music stay the
style's, and so do its opening and its return of the words.

Example and template: `agent-context/styles/examples/quotation/tastes/hidden-globe/` (its `README.md` names the sample, and `template/` is the start of a
new video).

Atmosphere: a quiet house in winter, a white closet with a few wrapped presents, then a wooden table by a window with snow light behind it.

Feeling: loss told without a loud word. The viewer is glad of a present for a moment, then sees how many places on the globe have become empty.

Look: a big antique globe with a real old map, dark walnut, brass and a thin red silk ribbon, as sharp as a photo. Small paper flags with handwritten names stand
at one home; each one falls slowly to the table or goes over the sea.

Themes: a parent or a partner left alone; a family lost one after the other; a last present found after a death; children who moved to other countries; an
emigrant whose people stayed behind.

Not for: a traveller's adventure, a conqueror or a ruler, a war, a comic life, a story whose family is whole at its end, and a death by suicide.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything else the
style says of that scene still holds (what it tells, when things come in, which photo to choose).

## Research enhancement

- Find in the sources who belonged to the family, where each one lived, and who died or went away in which order. Without a source for the order, choose another design.
- The closet belongs only to a story whose sources tell of a present that was hidden and found. In any other story, use the globe with its flags alone.
- Find a free map of the world printed within about twenty years of the story, so the borders are those of its time.

## Every video

- The project's `style` is `whiteboard`. The colours are the room's own; set no others.
- The room, the globe and the flags are drawn, the map on the globe is a real one: say both in the description, and never call the drawn globe the true one, in words
  or on a label.
- Never explain the flags in the words ("her flag falls"): the voice says the names, and the viewer sees the rest.

## Scene plan

- The words: `transcript_quote`, the photo filling the screen, as the style says. The globe does not show there, since nobody knows yet of a present.
- Draw the story's own set of pictures with `scripts/hidden-globe/scene.py`: its names, its home, and where each flag goes.
- The globe tells two moments at most, each in a scene of its own. Full screen photos (`footage_mix`, `spotlight_photo`, `film_reel`) tell everything between.
- Choose what the globe does by what the sentence says:

| The sentence says | The globe |
| --- | --- |
| something was hidden for somebody | `hidden_globe` with `start` `closet`: `open` at that word |
| what it was | `hidden_globe` with `start` `closet`: `near` at that word |
| who is gone, name by name | `hidden_globe` with `start` `flags`: one `next` at each name |
| the ones who are gone, spoken of together | `hidden_globe` with `start` `flags`: `near` after the last `next` |

- Leave the last picture on screen for at least one second after the last word of its scene.
- The words again: `transcript_quote` with `still` true. The closing question: `depth_photo`, as the concept says.

## Scene review

- Refuse as `major` a flag that goes before its name is said, one that goes in another order than the voice names, and one that falls for somebody who only moved away.
- Refuse as `major` a closet in a story whose sources tell of no hidden present.
- Refuse as `major` the look in more than a third of the video's seconds.
- Refuse as `major` words or a label that call the drawn globe the true one.
