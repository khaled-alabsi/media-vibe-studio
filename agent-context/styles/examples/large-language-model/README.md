# Examples of the large-language-model style

One small picture and one settings file for each kind of scene the style uses, taken from the finished short video of the
benchmark. A worker reads these instead of watching a whole video. The picture shows what the scene looks like; the
`.json` beside it holds the tool, the look, the title line, the data and the words with their events.

| Scene | Picture and settings | What it shows |
|---|---|---|
| 1 Opening | `1-opening` | both models face to face, each with its score, and the task under them |
| 2 The setup | `2-setup` | the steps every model goes through, left to right |
| 3 The task | `3-task` | the task split into its parts, as cards |
| 4 The hardware | `4-hardware` | card, main memory and a disk at its real size (what the system already uses in its own colour), the model filling them |
| 5 The speed | `5-speed` | reading and writing speed as bars in one diagram, the two bars of a case under each other |
| 6 The results | `6-results` | one card per model with three lines: right at first, faults fixed, time |
| 7 The final score | `7-final-score` | the score screen: rows of values, a best tag, a closing line |
| 8 The design | `8-design-first-model` | a recording of one model's app while the words judge its look |
| 10 Optional card | `10-optional-walkthroughs-card` | a card saying the full walkthroughs that follow are optional |
| 11 Walkthrough | `11-walkthrough` | a full recording of one walk through one model's app |

## Resources every video in this style uses

- Look: light, accent green `#0d664a`, arcade cards (Press Start 2P for the pixel text, Inter for the rest), no faces.
- Voice: Kokoro, voice Puck, with the neon-radio effect.
- Music: the project's own CC0 loop `cyberpunk-synthwave-loop`.
- Icons and fonts: named with their licences in `agent-context/youtube/fixed-description.txt` and the repository's `NOTICE`.

## Keeping them true

When the style file `agent-context/styles/large-language-model.md` changes, or the owner's feedback changes how a scene
looks, the picture and the settings of that scene are made again from the new render in the same change. A wrong
example makes the next worker repeat the mistake.
