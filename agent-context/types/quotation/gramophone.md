# Type: gramophone

Style: `quotation`

**Very limited use.** Choose this design only when both hold:

1. The person is a singer or a musician of the time of the gramophone, before about 1930.
2. Their own record is free to use, its private test on YouTube was not blocked (`agent-context/playbooks/who-is.md`, "Research
   enhancement"), and it is the video's music, named in the project's `musicRecordings`. Test every record before you choose this
   design: with a blocked one the whole design falls.

For everybody else choose another design, also for a singer whose records are still protected: without the person's own voice the
gramophone tells nothing.

Changes: the look and the tools of the words, of the story's big moments and of the words' return, and the sound: the person's own
record plays, stops and plays on with the picture. The order of the parts, the words and the voice stay the style's.

Example and template: `agent-context/styles/examples/quotation/types/gramophone/` (its `README.md` names the sample, and `template/`
is the start of a new video).

Atmosphere: a room of a hundred years ago on a sunny day. A gramophone with a brass horn plays on a wooden table before a plain light
wall, and the shadow of the window lies over it.

Feeling: warm and near, as if the singer were in the next room. When the needle is lifted, the room is suddenly silent; when the song
goes on, it is a relief.

Look: a real 3D gramophone of wood and shining brass, a black record that turns with its own label, and paper sleeves with photos of
the person that are set down in front of it. The viewer goes close to the record and back again.

Themes: a singer or a musician whose life breaks off and goes on: a death, an illness, a farewell, a return to the stage; a gift that
comes back; a song that says what the person could not.

Not for: anybody who did not sing or play, a singer with no free record of their own, a story in which nothing breaks off or begins
again, or a person of the time after the gramophone.

Where this file names a tool for a scene, it takes the place of the tool the style names for that scene; everything else the
style says of that scene still holds (what it tells, when things come in, which photo to choose).

The owner, of its first draft: "Okay, do this video. Save the design, but add a note it's very limited use case design."

## Every video

- The project's `style` is `whiteboard`. The colours are the machine's own; set no others.
- `musicRecordings` names the person's own records, the one on the label first. The label says the real singer, title and year of the
  record that plays. With two records or more, cut each file so that the labelled one plays in every scene that shows the gramophone,
  and check it on the voice's times (`03_timing.json`): the music runs on unheard while the needle is up, and each record begins 3
  seconds before the one before it ends. Cut them again for every language, since each voice has its own length.
- Let the record say what the voice says, and only that: it stops at the word where the person's life breaks off, stays silent while
  they have given up, and plays on at the word where they begin again. One stop and one new start are enough for a video.
- Say in one sentence, in `videoTypeReason`, what the record tells about this person. ✅ "His song stops when his son dies, and plays on in
  the night he goes back to the stage."

## Scene plan

- The words: `gramophone_quote`; the words come up on the sleeve while the record plays.
- The gramophone opens the story and comes back at its big moments, in two `gramophone_table` scenes at most. Between them the story is
  told by full screen photos and films that slide to the next (`footage_mix`).
- Choose for it the sentences in which the person sings, stops or begins again:

| The sentence says | On the table |
| --- | --- |
| who said the words | the person's sleeve, with the name (`place`) |
| the person gives up, or the blow is near | the whole machine (`show_machine`), or the record from near (`show_record`) |
| the news comes, the life breaks off | the needle is lifted (`stop`), and the music with it; a telegram lies down on the still record (`place`) |
| another person the story turns on | their sleeve (`place`), with the name |
| the person begins again | the needle goes down (`play`), and the song goes on |

- After a `stop`, a later `gramophone_table` scene opens with `starts_silent` true.
- A sentence with no song, no blow and no new start in it is told by a full screen photo.
- **Never a loop** (constitution rule 44, step 5). A `gramophone_table` scene ends when nothing new comes onto the table: the bare
  machine or record never carries a second sentence. A photo that lay on a sleeve is shown nowhere else in the video, and the
  second table scene opens on another view than the first. ❌ The record turns alone under three sentences, full screen photos
  follow, the same record returns, and then the theater of the sleeve again, full screen.
- The words again: `gramophone_quote` with `still` true, 7 seconds; the record still turns. The closing question: `depth_photo`, as
  the playbook says.

## Scene review

- Refuse as `major` a record that turns in silence, a song that plays while the needle is up, and a `stop` or `play` at words that speak
  of no break and no new start.
- Refuse as `major` a label that names another record than the one that plays, and a telegram whose words no source quotes.
- Refuse as `major` a song that covers a word of the voice.
- Refuse as `major` a table scene that shows the bare machine or record under two sentences or more, a photo seen both on a sleeve
  and full screen, and a return to the table that looks as before.
- Refuse as `major` a gramophone that looks flat: look at a full-size still for depth, the shadow it casts on the table, and
  wood and brass that catch light as real ones do. The owner, of one that did not: "very cheap. No three D details, no shadows
  ... It's not realistic."
