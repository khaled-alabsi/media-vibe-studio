# Qwen 4 benchmark video

## Objective

A video about the experiment in bench-lab (`experiments/qwen4-35b-pc/REPORT.md`): how fast Qwen4-35B-A3B runs on the
owner's PC at different context sizes and hardware setups. Reached when the owner accepts the finished video.

## Sub-objectives

1. Agenda and abstract written and sent to the owner on Telegram: done
2. Script per chapter: pending, after the owner's remarks on the agenda
3. Visuals (charts from the report, screenshots of the server's speed lines): pending
4. Video made and sent: pending

Style: `hardware-speed-research`, taste `neon-arcade`. The video's project is `project.json` beside this file, built
with `mvs build --project tasks/qwen4-benchmark-video/project.json --output output/<name>.mp4`.

## Title

Qwen4-35B-A3B, run locally on my PC with an RTX 5060 Ti and an RTX 3070 Ti: how fast it reads and writes in its
UD-Q2_K_XL, UD-IQ3_XXS, UD-Q3_K_XL, UD-IQ4_XS and UD-Q4_K_XL quantizations, with prompts up to one million tokens.

## Abstract

Qwen4-35B-A3B, run locally on my PC, the day after its release. The PC has an Intel Core i7-12700KF, 48 GB of main
memory, an RTX 5060 Ti with 16 GB and an RTX 3070 Ti with 8 GB. The model's 4-bit build is 36.2 GB, more than twice
the larger card, so part of it has to live in main memory.

We tried 237 settings and measured 185 of them. They combine five builds of the model (from UD-Q2_K_XL at 27.7 GB to
UD-Q4_K_XL at 36.2 GB), four context sizes (131K, 262K, 524K and 1 million tokens), three card setups (the 5060 Ti
alone, both cards, the 3070 Ti alone), how many layers' experts sit in main memory, the model's own guessing of the
next tokens (MTP, off or 1 to 3 tokens), and the picture reader on or off. Every call hid one fact in a long text of
essays and asked for it back, and a setting counted as usable when it found the fact and wrote more than 10 tokens a
second.

The largest usable context is 524K tokens: on one card the Q4 build wrote 20.1 tokens a second there with MTP 2. One
million tokens loaded only on both cards with a 4-bit context store, and wrote 5.6 tokens a second, too slow. Two
cards read long prompts 10% to 44% faster than one card, but wrote 6% to 21% slower. Guessing two tokens ahead (MTP 2)
gave the fastest writing for 9 of the 15 pairs of build and context size, and raised the Q4 build's writing by up to
48.9%; a third guess often cost more time than it saved.
The fastest writing measured was 72.0 tokens a second, with UD-Q2_K_XL at 131K on both cards. The picture reader took
about 1.1 GB of the card and changed writing by -5.1% to +0.5%. Every measured setting found the hidden fact.

## Agenda

In the style's order: the opening, my setup, one part per setting (a card, the speeds, why they moved), the takeaways,
the findings.

0. Opening: Qwen4-35B-A3B as the big title, and a badge for each setting tested
1. My setup: both graphics cards and the main memory, with the model, the prompt memory and the working memory at
   their measured sizes; the two speeds
2. Level 1, the quantization: UD-Q2_K_XL, UD-IQ3_XXS, UD-Q3_K_XL, UD-IQ4_XS and UD-Q4_K_XL, fastest writing at each
   prompt size, and why
3. Level 2, main memory: how many layers' experts wait in main memory, and why fewer read slower
4. Level 3, one card or two: two cards read long prompts faster but write slower, and why
5. Level 4, the prompt size: 131K, 262K, 524K and one million tokens, and where it stops being usable
6. Level 5, MTP: guessing one, two or three tokens ahead, and why two wins most often
7. Level 6, the picture reader: on and off
8. Takeaways: each setting ranked by how much it changed the writing speed, then the rules of thumb
9. Findings: the best setup for each need, and goodbye

## Anti-patterns

- The first agenda and abstract were sent before the style was read: the abstract opened with a question, said "a home
  PC" and put the parts in another order. Read the style and `agent-context/instructions/outline.md` before any words
  of the video go to the owner.

## Trace

- Agenda and abstract: sent to Telegram, sub-objective 1 done.

## Todo

1. [done 11:43] "create the experiment agenda and abstract and send it to telegram"
2. [done] "Fix your content and start creating the video, send me the introduction and the scene after that; I already have a style for it" (voice message): agenda fixed; draft `output/qwen4-speed-lab-draft2.mp4` (131.9 s, Kokoro Isabella at 0.902) sent; waiting for the owner's changes
3. [pending] The remaining parts, after the owner's word on the first two scenes
