# Taste: braille-note

Style: `quotation`

Changes: the tools of two moments, the hour a private message is sent beside a public story, and the time only the message is left. The order of the parts, the
words, the voice and the music stay the style's, and so do its opening and its return of the words.

Example and template: `agent-context/styles/examples/quotation/tastes/braille-note/` (its `README.md` names the sample, and `template/` is the start of a
new video).

Atmosphere: a quiet study in autumn, an oak table by a window whose light sinks towards evening; at last one lamp, and the room round it dark.

Feeling: tenderness for something kept from the world. The viewer reads what everybody read, then sees that the blank sheet beside it was never blank.

Look: a real yellowed newspaper, light oak and thick cream paper, as sharp as a photo of one's own desk. Only the light moves: it sinks low, and raised dots grow
shadows on a sheet that looked empty.

Themes: a blind or deafblind person; a forbidden or secret love; a private message beside loud newspapers; somebody whose family, employer or press decided what
was told about them; a code, a secret writing, a hidden diary.

Not for: a public fighter, a champion, a comic life, a love everybody celebrated, a crime or a spy whose message hurt somebody, and a story whose message is
invented.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything else the
style says of that scene still holds (what it tells, when things come in, which photo to choose).

## Research enhancement

- Find the private message in the sources: who wrote it, to whom, how it could be read, and why it could not be said aloud. When no source tells of one, choose another
  design.
- Find a real, free newspaper page of those very days with an item on the person, and note its paper, its day and its page. Without it, choose another design; never
  invent a headline.
- When the message's text is not known, let the dots spell the person's own later words, and check each letter against the braille alphabet.

## Every video

- The project's `style` is `whiteboard`. The colours are the desk's own; set no others.
- The table, the sheet and the lamp are drawn, the newspaper is real: say both in the description, and never call the drawn sheet the true note, in words or on a label.
- Never explain the picture in the words ("only fingers could read it"): the words tell who might not speak to whom, and the viewer sees the rest.

## Scene plan

- The words: `transcript_quote`, the photo filling the screen, as the style says. The table does not show there, since nobody knows yet of a message.
- Draw the story's own set of pictures with `scripts/braille-note/scene.py`: its newspaper item and its words in braille.
- The table tells two moments at most, each in a scene of its own. Full screen photos (`footage_mix`, `spotlight_photo`, `film_reel`) tell everything between.
- Choose what the table does by what the sentence says:

| The sentence says | The table |
| --- | --- |
| the newspapers had the story | `braille_note` with `start` `day`: `read` at that word |
| the two may not speak | `braille_note` with `start` `day`: `blank` at that word |
| the message is written | `braille_note` with `start` `day`: `feel` at that word |
| what stayed when all was over | `braille_note` with `start` `risen`: `lamp` at that word |

- Leave the last picture on screen for at least one second after the last word of its scene.
- The words again: `transcript_quote` with `still` true. The closing question: `depth_photo`, as the concept says.

## Scene review

- Refuse as `major` dots that come up before the words tell of the message, and a lamp before the words say that it is over.
- Refuse as `major` a news item no real paper printed, and braille whose letters are wrong.
- Refuse as `major` the look in more than a third of the video's seconds.
- Refuse as `major` words or a label that call the drawn sheet the true note, or its dots the note's true text.
