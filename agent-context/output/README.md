# output/ - what changes when a run makes no narrated video

A run makes one output kind: `video` (a narrated video, the default), `silent` (the same scenes with no voice),
`animation` (one scene's motion, no voice) or `image` (one scene, exported as one still picture).

Each file here tells one phase's model how its job differs for one kind, or for two kinds that differ the same way.
It is injected at `{{INJECT:output}}`, after the first paragraph of the phase's instruction, by a `when` rule on the
item field `outputKind` in `../context_map.json`. A narrated video matches no rule, so its prompt has no block here.

Declare each file in `../context_map.json`. A file nobody declares reaches nobody. Examples are invented, never taken
from a run's input.
