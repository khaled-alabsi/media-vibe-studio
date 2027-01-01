# Playbook: experiment

Fits: a video that reports a measured experiment: one thing (a model, a program, a machine) was run again and again
while one setting at a time was changed, and the viewer learns how much each setting moved the result and why, without
running the experiment themselves: a model's speed under different builds, memory and graphics cards; a program's
start time under different settings. Not for ranking several contenders on one task (`benchmarking`), not for a review
of one thing (`review`), and not for a lesson that teaches a skill (`teaching`).

Every video of this playbook:

- Opens on the question, in one plain sentence, before any number ("How much faster does this model run on two
  graphics cards than on one?").
- Shows the test bench next: the thing measured, the machine with its real parts, and what was measured, each named in
  everyday words before its first number ("writing speed: how many words a second the model writes"). One sentence says
  how a measurement is made ("the prompt is one sentence repeated to its length, the model writes 600 tokens") and what
  it cannot show ("speed only, not whether the answers stay good").
- Takes one setting at a time (one variable), in its own part: what changed, the numbers before and after, and the
  reason the numbers moved, said in plain words. When two settings changed together in the records (memory size and
  its speed, on other sticks), the part names both and never says "only the memory changed".
- Shows every number as a picture a viewer compares at a glance (bars side by side, a stack that fills), with its unit
  written and spoken. Values of one unit in one picture share one scale: 50 GB is drawn shorter than 78 GB, never as
  long because each bar was scaled on its own.
- Gives a value measured more than once as its range ("between 25 and 33 tokens a second on different days"), and a
  gain worked from such a value as a range too ("+50% to +108%"). A value from one run is said to be from one run.
- Names a thing the same way on the screen and in the words, or links the two names the first time ("Q2_0, the two-bit
  build"), so a viewer who reads the label knows what the voice spoke of.
- Says only what the experiment's records say: every number, every failure and every reason comes from them. What the
  records do not know is left out of the video entirely: no "not measured", "not explained yet" or "my records do not
  say why" in the words, and no unmeasured part in a drawing. A part whose size nobody measured is not drawn, never
  given a guessed size. **Why:** the owner: "you never say the things that are unknown, you omit it ... Why we need to
  show our own weakness?"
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
- Explains a surprising result (a slower setting that should be faster) with the reason the records give; with no
  reason in the records, it says the result and nothing about its cause. A reason measured under one setting (16 GB)
  is never given for a result under another (48 GB).
- Says something new in every scene: the closing scenes never repeat a number an earlier scene already gave.
- Ends on the takeaways, before the best setup: the settings ranked by how much each moved the result (the largest
  change first, with its percentage), then rules of thumb a viewer can apply to their own machine, each worked out from
  the numbers ("each time the prompt doubles, writing slows by about 3.5%"; "buy memory before a second card"). Then
  the best setup and one sentence per setting on how much it mattered.

Styles:

- `hardware-speed-research`: a language model's reading and writing speed measured across its builds (quantisations),
  main memory, one or two graphics cards and context sizes, on the owner's own machines.
