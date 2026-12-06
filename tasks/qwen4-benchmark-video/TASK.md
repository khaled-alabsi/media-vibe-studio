# Qwen 4 benchmark video

## Objective

A video about the experiment in bench-lab (`experiments/qwen4-35b-pc/REPORT.md`): how fast Qwen4-35B-A3B in its one
quantization UD-Q4_K_XL runs on the owner's PC with different hardware setups and prompt sizes. One goal only: no other
quantization, and no explanation of tokens a second or of a quantization (constitution rule 19). Reached when the
owner accepts the finished video.

## Sub-objectives

1. Agenda and abstract sent to the owner: done, then corrected to one quantization
2. Opening and My setup drafted and sent: draft 4 sent 17:05, waiting for the owner's word
3. The levels, takeaways and findings: pending, after the owner's word on the first two scenes
4. Final version in the copied voice: pending, after the owner has no more changes

Style: `local-model-configuration` (concept `configuration`), no taste. The video's project is `project.json` beside this file, built
with `mvs build --project tasks/qwen4-benchmark-video/project.json --output output/<name>.mp4`, with the speech server
started as `temp/qwen4-video/local-settings.json` says (Kokoro Isabella at 0.902 for drafts).

## Title

Qwen4-35B-A3B in UD-Q4_K_XL, run locally on my PC with an RTX 5060 Ti and an RTX 3070 Ti: how fast it reads and writes
on one card or two, with layers in main memory, MTP, the picture reader, and prompts up to one million tokens.

## Abstract

Qwen4-35B-A3B in its UD-Q4_K_XL quantization, run locally on my PC the day after its release. The PC has an Intel Core
i7-12700KF, 48 GB of main memory, an RTX 5060 Ti with 16 GB and an RTX 3070 Ti with 8 GB. The quantization's files are
36.2 GB, more than twice the larger card, so part of the model stays in main memory.

With a 131,072-token prompt memory the best setting is the 5060 Ti alone with 20 layers' experts in main memory: it
reads 753.4 to 1,174.1 and writes 45.7 to 41.4 tokens a second. The largest usable prompt memory is 524,288 tokens: a
500,023-token prompt read at 352.9 and written at 13.1 on one card, 508.4 and 10.4 on both cards. One million tokens
is not usable: both cards with a 4-bit prompt memory wrote 5.60 tokens a second. Both cards read long prompts 10% to
44% faster than one card and write 6% to 21% slower. MTP raises writing by 32.5% at 131K, 43.1% at 262K and 48.9% at
524K. The picture reader takes about 1.1 GB of the card and changes writing by -5.1% to +0.5%.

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
5. [doing] "Keep enhancing in loop. Never stop. Until I tell you" (non-stop mode); "it's context size", "main memory one row", "we are exploring ... define which grid": draft 26 critic round 1 found 7 faults, fixed at 19:08; part 1 (context size 131K, 262K, 524K, 1M as a reading and writing chart) added; draft 29 building
   5.1 [doing] Draft 29: critic rounds 1 to 3, then send
   5.2 [pending] Parts 2 to 6: one card or two, experts in main memory, MTP, picture reader, best configuration per context size
