# Playbook: configuration

Fits: a video that shows how one local model was set up on one machine: each setting of the hardware and the model
server was tried, and the viewer leaves with the setup to copy and what each setting gives. Not for an experiment that
explains why numbers move (`experiment`), not for ranking several models (`benchmarking`).

What we are doing here, we are exploring. That is the main key: exploring the best configuration, the best trade-off
(one card and main memory, two cards and main memory, and the other settings), over the grid of setups the research
explored.

Every video of this playbook:

- Gets to the point at once. The first line is the model's full name and the one quantization, the second line is
  "In this video we will ..." naming what is set up, and nothing else comes before the first setting.
- Speaks to a viewer who runs local models: a quantization, a token, tokens a second, a graphics card, layers and
  experts are named, never explained.
- Has one goal, the one the request names: one model, one quantization, the machine's settings. Nothing from the source
  that the goal does not need (another quantization, another model) is shown.
- Takes one setting per part: what was tried, the measured result, and the value to use.
- Takes every number from the source's records, with its unit, and leaves out what the records do not hold.
- Ends on the setup to copy: each setting with the value that won, and one goodbye sentence.

Styles:

- `local-model-configuration`: one model in one quantization on the owner's PC, tuned setting by setting (layers in
  main memory, one card or two, the prompt size, MTP, the picture reader).
- `laptop-card-trials`: one model on one laptop graphics card, drawn as the laptop opened see-through, with trials of
  real work (a needle in a haystack, an app build, a game build) played on the laptop's own screen.
