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
- Covers every value of a setting the records hold, the one that failed included: memory tested at three sizes is shown
  at three sizes, and a size that crashed the machine is a result said as such, never dropped.
- Names, in every comparison, the settings held fixed while one changed, on the screen and in the words: "one card
  against two, both with 48 GB of main memory". A comparison run at several values of a fixed setting shows each.
- Draws a machine's memory from measurements, part by part: on each device (graphics card, main memory, disk) the
  model's share at its measured size, the context (the model's working memory of the prompt) as its own part in its own
  colour, and what the system and other files already hold in a third colour. A disk is drawn at its real size with
  what is already on it. Never a size chosen to make the drawing fit, and never one model block that overflows from
  device to device.
- Says the failures as plainly as the wins: a build that did not fit, a setting that made it slower.
- Explains a surprising result (a slower setting that should be faster) with the reason the records give, or says it is
  not explained yet.
- Ends on the takeaways, before the best setup: the settings ranked by how much each moved the result (the largest
  change first, with its percentage), then rules of thumb a viewer can apply to their own machine, each worked out from
  the numbers ("each time the prompt doubles, writing slows by about 3.5%"; "buy memory before a second card"). Then
  the best setup and one sentence per setting on how much it mattered.

Styles:

- `hardware-speed-research`: a language model's reading and writing speed measured across its builds (quantisations),
  main memory, one or two graphics cards and context sizes, on the owner's own machines.
