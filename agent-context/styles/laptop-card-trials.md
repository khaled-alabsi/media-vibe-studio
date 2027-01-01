# Style: laptop-card-trials

Fits: a narrated video of one local language model on one laptop graphics card, for a viewer who owns or wants a
laptop with that card: how the model fits on the card, the setting that made it fast, and trials of real work run on it
(a needle in a haystack, an app build, a game build), each played on the laptop's own screen. Not for a desktop PC with
several cards (`local-model-configuration`), not for ranking several models.

Playbook: `configuration` (`agent-context/playbooks/configuration.md`).

## For every worker

- The video is about the graphics card, never the laptop brand: the title and the first line name the card and its
  memory ("RTX A2000 Laptop GPU with 4 GB"); the laptop is only where the card sits, and the verdict says what any
  laptop with the same card can run. **Why:** the owner, on the first pictures: "Dell is example but the title and the
  video is about the graphic card ... If it work on this Dell with this graphic card then it work on another laptops
  with same graphic card."
- The viewer knows what a quantization, a token, tokens a second, a graphics card, layers and experts are: none is
  explained.
- Every number comes from the request's research write-up, with its unit. A trial whose result is not measured yet
  carries a "Result pending" stamp on the laptop's screen and a spoken "is coming soon", never a guessed number, and
  no screen line holds a number the write-up does not give.
- Main memory is one bar, never a row per stick.
- The narrator speaks as the one who set it up ("I moved the experts to main memory"); no face on the screen.

## Planner

Plan these parts in order, every one on the `laptop_xray` tool unless a part needs a chart:

0. Opening: the laptop opens, its keyboard turns see-through, the model's file flies in with the card's size marked on
   it. The first line is the model's name on the card ("Qwen3.6 35B A3B, on an RTX A2000 laptop card with 4
   gigabytes"), the second "In this video we will ..." with the trials listed on the laptop's screen, then the sizes.
   No greeting, no question, no text card.
1. How it fits: the parts fly into the card and main memory at their measured gigabytes; the screen shows the reading
   and writing speed.
2. The setting that mattered (a power or BIOS setting): the dial on the laptop's side turns, the screen says what it
   changed.
3. One part per trial, its task on the screen, then its result: a number with its unit, or the pending stamp.
4. The verdict: the setup to copy on the screen, the trials' results, one goodbye sentence.

## Scriptwriter

- One sentence per animation, at most one number each, with its unit.
- Moods: calm for the setup, curious for a trial's task, happy for a clear gain, serious for a loss.

## Director and design

- The light look (`whiteboard`), the accent a deep teal (`#0f766e`), never dark and never gold.
- Every word on the laptop's screen is a word the voice says in that animation.
- A trial scene keeps the model's file on the left, so the frame is never empty on one side.

## Voice

- Every draft speaks VelvetVoice's Jane (`velvet:jane`).

## Assembly

- Quiet music under the voice: `tech-synth-ambient`.
