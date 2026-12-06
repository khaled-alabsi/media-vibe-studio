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
- Every number comes from the request's research write-up, with its unit; a number the write-up does not give is never
  said.
- The narrator speaks as the one who set it up ("I moved the experts to main memory"); no face on the screen.
- The two speeds are reading speed and writing speed, both in tokens a second.

## Planner

Plan these parts in order.

0. The opening, two animations in one `kinetic_text` scene with no title:
   1. The model's full name and quantization, nothing more, on screen and in the voice: "**Qwen4-35B-A3B** UD-Q4_K_XL".
   2. "In this video we will ...": what is set up, on which cards, naming each setting by its own name.

   No greeting, no question, no badge, no explanation before My setup. **Why:** the owner, after an opening of five
   sentences explaining the name: "You just write the model ... it's just one line. It doesn't need that brainstorming.
   Then we say what is the goal of this video, in this format: in this video we will ...".
1. "My setup": the machine as measured (`hardware_stack`, without its arcade form): each graphics card, main memory,
   the model's share on each, the prompt memory and the working memory, and what was already in use.
2. One part per setting, in the agenda's order: a `kinetic_text` line naming the setting and what was tried, a
   `bar_panels` chart of the reading and writing speeds for each value tried, and one sentence giving the value to use.
3. The setup to copy: a `score_screen` with each setting and its winning value, then one goodbye sentence.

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
- The opening is large type on the plain background: the name in the accent colour, the goal line under it.
- Charts are `bar_panels`, the machine `hardware_stack`, the setting lines `kinetic_text`, the end `score_screen`; none
  of them in their arcade form.
- Every word on screen is a word the voice says; one thing has one name in the whole video.

## Voice

- The final version speaks the owner's copied voice (`chatterbox-copy`) at 1.25 speed with no effect.
- Every draft speaks Kokoro Isabella (`bf_isabella`) at the copied voice's pace (1 / 1.109, `docs/voice-models.md`).

## Assembly

- Quiet music under the voice: `tech-synth-ambient`.
- No captions over the charts.
