# Limitations

Check a video for what does not work yet before you publish it.

## What the video says

The narration's facts are not checked against a source. A critic reads the script for wrong facts,
but it can miss them: one video said Kafka can "archive old partitions", when Kafka deletes old log
segments. Read the script before you publish, fix a wrong sentence in `02_script.json`, and run
`--from 3` to speak and draw it again.

Above 8,000 words, a document is shortened to its headings and the first sentence of each other
paragraph, and the planner and the scriptwriter see only that. Split a longer document into parts
and make one video for each.

## What the picture shows

- **Diagrams:** only a subset of Mermaid and PlantUML works, namely flowcharts, state diagrams,
  subgraphs, and sequence diagrams. Styling lines such as `classDef`, `style`, `click`, and notes
  are skipped, and a diagram outside the subset is refused with the line that failed.
- **Subgraph direction:** `direction TB` inside a subgraph of a left-to-right flowchart
  is ignored, since Graphviz lays out a whole diagram in one direction. Offsets written as a column
  inside a partition came out as a row beside it.
- **Timing of changes:** the picture changes only when an animation starts, and never at a word in the
  middle of an animation. End an animation where the picture should change.
- **Layout check:** it finds cut, overlapping, and tiny text, but not an arrow crossing a label or
  a box covering another box. The reviewer looks for those, and a scene that passes every other check
  is never blocked by its judgement alone. Look at the frames of the finished video.
- **Failed scenes:** a scene that fails 6 times becomes a text card of its narration, and the console
  names it. Redo it with `run --item`, then join the video again with `run --phase 6`.
- **Old run folders:** a run folder made before the director phase existed keeps its old file names,
  `04_scenes.json` and `05_report.json`, and the current program cannot resume it.

## Voices and languages

Narration is available in English, German, and Turkish only. English is spoken by Chatterbox,
German by Piper, and Turkish by Pocket TTS, and Kokoro has no German voice. Another language is
refused with the name of the setting to fill, `narration.engines.<language>`, and needs a Piper voice
for that language.

A scene can come out longer or shorter than planned with a voice or a `narration.speed` that has no
measured pace, because the script check estimates the speaking time from a pace set for the default
voices. Give such a voice its own number in `narration.charsPerSecond`. The pace is measured for
`af_heart` at 15 characters per second and for German `thorsten` at 20.4, and not yet on a whole video
for Chatterbox `bf_emma`, which is planned at Kokoro's 15.5, or for tiny-voca `F2`.

## Speed and machines

- **Model calls:** they take most of the time, and rendering a scene takes seconds. On the default
  model through LM Studio on an M1-class Mac, the first three scenes of one Kafka video took 7, 4, and
  28 minutes, and the last one needed 4 attempts and wrote 30,000 tokens, most of them thinking.
  A faster or hosted model for the scene designer shortens a run the most.
- **One scene at a time:** each scene reads the previous accepted one to keep names and styles the
  same, and only one render runs at a time, which makes a long video take long.
- **Local hosts:** a request that forces a JSON answer is 25 to over 300 times slower on LM Studio,
  and local hosts answer in plain text that d2v checks instead. A reply that is not valid JSON costs
  one more attempt.
- **Custom scenes:** a `custom` scene runs only on macOS, because its sandbox uses `sandbox-exec`.
  On another system, remove `custom` from `render.allowedTemplates`.
- **Presenter:** her clips are slow to make, and a machine without enough memory or a free GPU
  cannot make them, as [How it works](~/how-it-works/) says.
