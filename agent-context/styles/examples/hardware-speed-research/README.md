# Example of the hardware-speed-research style

The owner's approved draft "Qwen Flash speed lab", in the `neon-arcade` taste: its whole studio project as
`blueprint.json`, and one picture for each kind of scene it uses. A worker reads these instead of watching the video.
The picture shows what the scene looks like; `blueprint.json` holds every scene's tool, data, words and events.

| Scene | Picture | What it shows |
|---|---|---|
| 1 Opening | `1-opening.jpg` | a glitch cut, the model's name as a big neon level-up title, a badge naming what was tested (`pixel_fx`) |
| 2 The test bench | `2-test-bench.jpg` | graphics card, main memory and disk at their real sizes, with the model, the context and what is already used each in its own colour (`hardware_stack` with `parts`) |
| 3 A setting's card | `3-level-card.jpg` | "Level 2: Main memory" as an arcade level-up with a medal (`pixel_fx`) |
| 4 The speeds | `4-speeds.jpg` | reading and writing for every value tested (16, 24 and 48 GB) in one arcade chart (`bar_panels`) |
| 5 Why memory | `5-why-memory.jpg` | the memory drawing again, the part that changed lit, with its measured sizes |
| 8 Why the build | `8-why-build.jpg` | why the smallest build is fastest, on the memory drawing |
| 11 Callouts | `11-callouts.jpg` | framed neon labels pointing at a card or the disk with the measured cause (`hardware_stack` `callout`) |
| 14 Final score | `14-final-score.jpg` | the best setup per question as an arcade score screen (`score_screen`) |
| 15 Best setup | `15-best-setup.jpg` | the closing medal "Best setup unlocked", held until the scene ends (`pixel_fx`) |

## Resources every video in this style uses

- Look: `neon`; the charts, the stack and the score screen in their `arcade` form; no faces.
- Voice: Kokoro, voice Puck (`am_puck`), with the neon-radio effect; card names respelled by the pronunciation list
  ("Ti" said "tee eye").
- Sound effects: "Retro arcade bleeps" on what moves.
- Music: the project's own CC0 loop `cyberpunk-synthwave-loop`.

## Keeping them true

When the style file `agent-context/styles/hardware-speed-research.md` or its taste changes, or the owner's feedback
changes how a scene looks, the picture and `blueprint.json` are made again from the new render in the same change. A
wrong example makes the next worker repeat the mistake.
