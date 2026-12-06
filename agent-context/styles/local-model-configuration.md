# Style: local-model-configuration

Fits: a narrated video of one local language model in one quantization, set up on the owner's own PC setting by
setting, for a viewer who runs local models and wants the setup to copy. Not for a quality ranking of models.

Concept: `configuration` (`agent-context/concepts/configuration.md`).

The owner's feedback on videos in this style, each item with its rule and check, is
`agent-context/audits/local-model-configuration-feedback.md`: read it whole with this file, and check every draft
against it before it is sent.

## For every worker

- The viewer knows what a quantization, a token, tokens a second, a graphics card, layers and experts are: none is
  explained, not even the parts of a model's name (A3B, 35B).
- One goal: the one model in its one quantization on the owner's machine. No scene of another quantization or model.
- There is nothing called prompt memory. It's context size. Use the correct wording.
- No "already in use" memory: what Windows or other programs hold on a card is not shown or said.
- Little text: no pop-up tags naming the settings; a part is lit when the voice names it, and a size is written once.
- Main memory is one bar, never a row per stick.
- Every number comes from the request's research write-up, with its unit; a number the write-up does not give is never
  said.
- The narrator speaks as the one who set it up ("I moved the experts to main memory"); no face on the screen.
- The two speeds are reading speed and writing speed, both in tokens a second.

## Planner

Plan these parts in order.

0. The opening and "My setup" are one `pc_build` scene with no title: the owner's PC drawn open, the model as a
   cartridge on the left.
   1. The voice says the model's full name and quantization, nothing more ("Qwen4-35B-A3B, UD-Q4_K_XL"), while the
      board, the cartridge with that name, and the bodies of the cards and the memory sticks come in, with no name or
      size on them yet; the model flies into each part in the sentence that gives its size.
   2. The voice says "In this video we will ...", naming each setting by its own name, while a tag in the voice's
      words pops up on the part each setting changes, at its word ("Experts in main memory" on the main memory).
   3. Then the measured sizes, one sentence each, each lighting its part.

   No greeting, no question, no badge, no explanation before My setup. **Why:** the owner, after an opening of five
   sentences explaining the name: "You just write the model ... it's just one line. It doesn't need that brainstorming.
   Then we say what is the goal of this video, in this format: in this video we will ...". Never a text card
   (`kinetic_text`, `title`, `headline`, `chapter`): **Why:** the opening drawn as big words on a plain frame, and the
   owner: "the introduction looks like a PowerPoint slide".
1. One part per setting, in the agenda's order: the `pc_build` picture with that setting's part changed, a
   `bar_panels` chart of the reading and writing speeds for each value tried, and one sentence giving the value to use.
2. The setup to copy: a `score_screen` with each setting and its winning value, then one goodbye sentence.

One idea per scene; every sentence that names a part of the picture is its own animation and lights that part.

## Scriptwriter

- This style's opening replaces the introduction rules of `agent-context/instructions/script.md`; the rest of that
  file holds.
- One sentence per animation, said the way a person talks to a friend. At most one number per sentence, with its unit.
- No sentence defines a word the viewer knows (see "For every worker").
- Moods: calm for the setup, happy for a clear gain, serious for a loss.

## Director and design

- The light look: the `whiteboard` style, the accent a deep teal (`#0f766e`), never dark and never gold
  (`agent-context/design-brief.md`).
- The machine is `pc_build`, charts are `bar_panels`, the end `score_screen`; none of them in their arcade form. A tool
  that cannot draw what a scene needs is extended, or a new one is made (constitution rule 21). No scene is a text card (`outline.md`, "Every scene is a moving picture, never a
  slide").
- Every word on screen is a word the voice says; one thing has one name in the whole video.

## Voice

- The final version speaks the owner's copied voice (`chatterbox-copy`) at 1.25 speed with no effect.
- Every draft speaks Kokoro Isabella (`bf_isabella`) at the copied voice's pace (1 / 1.109, `docs/voice-models.md`).

## Assembly

- Quiet music under the voice: `tech-synth-ambient`.
- No captions over the charts.
