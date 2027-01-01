# Qwen 4 benchmark video

Created: 2026-12-06 11:40
Last updated: 2026-12-07 21:03
Job: qwen4-configuration-video
**Parent:** `~/.agents/skills/AGENTS.md`

This file is also the handoff: git ignores `HANDOFF.md` in this repository, so everything a worker on another PC needs
is here.

## Message to the next agent

1. Pull this repository and `bench-lab` (github.com/khaled-alabsi/bench-lab) beside it. Every number comes from
   `bench-lab/experiments/qwen4-35b-pc/REPORT.md`.
2. Read `agent-context/base/constitution.md` (rules 18 to 21), `agent-context/playbooks/configuration.md`,
   `agent-context/styles/local-model-configuration.md`, its register
   `agent-context/audits/local-model-configuration-feedback.md` (the owner's words, F01 to F08) and this file.
3. Set the machine up once: `python scripts/setup_environment.py` (see `README.md`).
4. Start the draft voice server and keep it running:
   `MVS_LOCAL_SETTINGS_FILE="$PWD/tasks/qwen4-benchmark-video/local-settings.json" .venv/Scripts/mvs.exe serve-models --port 8791`
   (`.venv/bin/mvs` on Linux and Mac).
5. Build a draft with the same variable (a finished output is never overwritten, so use a new name):
   `MVS_LOCAL_SETTINGS_FILE="$PWD/tasks/qwen4-benchmark-video/local-settings.json" .venv/Scripts/mvs.exe build --project tasks/qwen4-benchmark-video/project.json --output output/<new name>.mp4`
6. Fix the faults under "Open faults", then run three fresh critic rounds (constitution rule 9) and send the draft to
   the owner. Then go on with sub-todo 5.2.

The owner asked the earlier worker to "keep enhancing in loop, never stop until I tell you", then asked for this
handoff. No wake-up job and no budget file are needed (the owner's word). Connect to Telegram only when the owner asks you to; the earlier worker signed as `--repo media-vibe-studio
--task video-creator`, about "Qwen 4 benchmark video", icon 🎬.

Running processes: none. The earlier worker's speech server, listener and wake-up have ended.

## Where the work stands

- The newest draft is draft 31 (140.3 s, 3 scenes): opening and the PC, the context size on the PC, the context speed
  chart. It was not sent and no critic saw it. Videos stay in `output/`, which git ignores: build it again.
- The same project is kept as the studio sample `studio/samples/qwen4-speed-lab/`. Edit `project.json` here, not the
  sample's copy.
- The last draft the owner saw is draft 24 (59.9 s): "Nice design, but content ..." (F05).
- `renderer_web/templates/pc_build.html` is the tool made for this video; its `setup` action moves every bar to another
  measured setup.

## Open faults (seen in draft 31's frames and the report, not fixed)

1. At 524K the PC picture shows run S8 (30 layers' experts in main memory, 7.8 GB of model on the card, 1,322 MiB
   spilled) while the chart shows the 34-layer run of §4.7.5 (345.2 reading, 13.5 writing). Picture and chart must be
   the same setup.
2. At 1M the picture shows one card (S9, stopped by hand) while the chart's 233.1 / 5.6 is both cards with a 4-bit
   context store (S13).
3. The context scene draws no working memory, so the 1M card looks as if it fits; S9 asks 20,089 MiB of a 16,310 MiB
   card.
4. The speed chart is a lone panel on an empty page (rule 20), and it starts blank for a moment.
5. The second PC scene opens with the cartridge beside an empty board for a few seconds.

## Objective

A video about the experiment in bench-lab (`experiments/qwen4-35b-pc/REPORT.md`): how fast Qwen4-35B-A3B in its one
quantization UD-Q4_K_XL runs on the owner's PC with different hardware setups and context sizes. One goal only: no other
quantization, and no explanation of tokens a second or of a quantization (constitution rule 19). Reached when the
owner accepts the finished video.

## Sub-objectives

1. Agenda and abstract sent to the owner: done, then corrected to one quantization
2. Opening and My setup drafted and sent: draft 24 sent, its content changes made
3. The grid's parts, takeaways and findings: part 1 (context size) in draft 31, parts 2 to 6 pending
4. Final version in the copied voice: pending, after the owner has no more changes

Style: `local-model-configuration` (playbook `configuration`), no type. The video's project is `project.json` beside this file, built
with `mvs build --project tasks/qwen4-benchmark-video/project.json --output output/<name>.mp4`, with the speech server
started as `local-settings.json` beside this file says (Kokoro Isabella at 0.902 for drafts).

## Title

Qwen4-35B-A3B in UD-Q4_K_XL, run locally on my PC with an RTX 5060 Ti and an RTX 3070 Ti: how fast it reads and writes
on one card or two, with layers in main memory, MTP, the picture reader, and context sizes up to one million tokens.

## Abstract

Qwen4-35B-A3B in its UD-Q4_K_XL quantization, run locally on my PC the day after its release. The PC has an Intel Core
i7-12700KF, 48 GB of main memory, an RTX 5060 Ti with 16 GB and an RTX 3070 Ti with 8 GB. The video explores which
setting writes fastest and which reads fastest at each context size (REPORT §4.7.5). Fastest writing: 131K, one card,
22 layers' experts in main memory, MTP 2, 41.2 tokens a second; 262K, one card, 28 layers, MTP 3, 31.2; 524K, one
card, 38 layers, MTP 2, 20.1. Fastest reading: both cards with the server's fit and no MTP, 746.8, 530.1 and 354.0.
One million tokens is not usable.

## Agenda

The owner: "what we are doing here, we are exploring ... the best configuration, the best trade-off ... define which
grid of solutions we explored". The grid (REPORT §4.7.5, §4.1, §4.6): context size 131K, 262K, 524K (1M tried) x
cards (RTX 5060 Ti alone, both, RTX 3070 Ti alone) x experts in main memory (18 to 40 layers, or the server's fit) x MTP
(off, 1, 2, 3); picture reader on or off at 131K on one card. Sent to the owner before 18:55.

0. Opening on the open PC: "Qwen4-35B-A3B, UD-Q4_K_XL", then "In this video we will explore the best configuration
   ..." naming the five settings; the model's measured place in the cards and main memory (S14)
1. Context size: 131K, 262K, 524K, 1M; what each needs and where it stops (1M: no setup usable)
2. One card or two: both cards read fastest (746.8, 530.1, 354.0), one card writes faster; both cards load only with fit
3. Experts in main memory: the layer count that fits each context, and what one more or fewer does
4. MTP: off, 1, 2, 3 at each context size; MTP 2 or 3 writes fastest
5. The picture reader: on and off at 131K
6. The best configuration per context size, and goodbye

## Anti-patterns

- The first agenda and abstract were sent before the style was read: the abstract opened with a question, said "a home
  PC" and put the parts in another order. Read the style and `agent-context/instructions/outline.md` before any words
  of the video go to the owner.

## Trace

- Agenda and abstract: sent to Telegram, sub-objective 1 done.

## Todo

1. [done 11:43] "create the experiment agenda and abstract and send it to telegram"
2. [done] "Fix your content and start creating the video, send me the introduction and the scene after that; I already have a style for it" (voice message): agenda fixed; draft `output/qwen4-speed-lab-draft2.mp4` (131.9 s, Kokoro Isabella at 0.902) sent; waiting for the owner's changes
3. [doing] Owner's remarks on draft 3: "one goal: one quantization with different hardware setups"; "we will not explain tokens a second or quantization"; "a constitution section named Unneeded details": rule 19 written, quantization and two-speeds scenes removed, three critic rounds done; draft 4 `output/qwen4-speed-lab-draft13.mp4` (84.6 s) sent 17:05
4. [doing] "Create a new style, a new concept, everything new; name it local model configuration style; the opening is the name line, then in this video we will": concept `configuration` and style `local-model-configuration` written, light look; draft `output/qwen4-speed-lab-draft15.mp4` (76.6 s) sent 17:24 as the design preview; the owner: "looks like a PowerPoint slide", "a scene's focus is never text" (constitution rule 20), "extend the tools or create your own" (rule 21); new tool `pc_build` built; three critic rounds (drafts 21, 22, 23) found 9, 12 and 8 faults, all fixed except a camera zoom (any zoom cuts words at the frame's edge); draft 24 `output/qwen4-speed-lab-draft24.mp4` (59.9 s) sent 18:26; waiting for the owner's word
5. [handed over] "Keep enhancing in loop. Never stop. Until I tell you" (non-stop mode); "it's context size", "main memory one row", "we are exploring ... define which grid": draft 26 critic round 1 found 7 faults, fixed at 19:08; part 1 (context size 131K, 262K, 524K, 1M as a reading and writing chart) added; draft 31 built
   5.1 [pending] Draft 31: fix the open faults, critic rounds 1 to 3, then send
   5.2 [pending] Parts 2 to 6: one card or two, experts in main memory, MTP, picture reader, best configuration per context size
