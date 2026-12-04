# Concept: experiment

Fits: a video that reports a measured experiment: one thing (a model, a program, a machine) was run again and again
while one setting at a time was changed, and the viewer learns how much each setting moved the result and why, without
running the experiment themselves: a model's speed under different builds, memory and graphics cards; a program's
start time under different settings. Not for ranking several contenders on one task (`benchmarking`), not for a review
of one thing (`review`), and not for a lesson that teaches a skill (`teaching`).

Every video of this concept:

- Opens on the question, in one plain sentence, before any number ("How much faster does this model run on two
  graphics cards than on one?").
- Shows the test bench next: the thing measured, the machine with its real parts, and what was measured, each named in
  everyday words before its first number ("writing speed: how many words a second the model writes").
- Takes one setting at a time (one variable), in its own part: what changed, the numbers before and after, and the
  reason the numbers moved, said in plain words.
- Shows every number as a picture a viewer compares at a glance (bars side by side, a stack that fills), with its unit
  written and spoken.
- Says only what the experiment's records say: every number, every failure and every reason comes from them. A setting
  that was not measured is said as not measured, never guessed.
- Says the failures as plainly as the wins: a build that did not fit, a setting that made it slower.
- Explains a surprising result (a slower setting that should be faster) with the reason the records give, or says it is
  not explained yet.
- Ends on the findings: the best setup and one sentence per setting on how much it mattered.

Styles:

- `hardware-speed-research`: a language model's reading and writing speed measured across its builds (quantisations),
  main memory, one or two graphics cards and context sizes, on the owner's own machines.
