# Feedback register: hardware-speed-research style

Every piece of the owner's feedback on a video in this style is one numbered item here, with the owner's words, the rule
it became (written in `agent-context/styles/hardware-speed-research.md` or the video skill) and how it is checked. A
worker reads this whole file with the style before the first word of a video goes to the owner, and checks the draft
against every item before sending it.

A new piece of feedback is added here in the turn it is given: the item, the rule where it is read, and the check.

| Id | The owner's words (short) | The rule | Check |
|---|---|---|---|
| F01 | "I don't like a question as a title. Did you read the rule?" | The title, the abstract and the opening name the model, "my PC" and each thing tested, never a question and never "a home PC"; an agenda follows the style's order of parts. Rule in the style's planner part and the skill's constitution. | critic: read the title, the abstract's first line and the opening's first words |
| F02 | "There is a rule to draft with a cheap voice. Which model are you using?" | Every draft speaks Kokoro Isabella at the copied voice's measured pace (1 / 1.109); the copied voice only for the final version. Rule in the style's Voice part and the skill's constitution. | script: the project's `voice` is `bf_isabella` while the video is a draft |
| F03 | "Why are you ignoring instructions? There is also instruction to learn from your mistake. Fix them." | Before the first action on a video, read the style, its concept, its taste, this register and `docs/voice-models.md`; every correction becomes an item here and a rule where it is read, in the turn it is given. Rule in the skill's constitution. | critic: the reply that hands over a draft names these files as read |
| F04 | (found before sending the first draft) | The machine drawing fills the frame: `hardware_stack` with `unit_gb` 4 as the example, never 2, which shrinks the stack to a quarter of the frame. The opening's model name is drawn large. | critic: a frame of each scene, the drawing over half the frame's height |
