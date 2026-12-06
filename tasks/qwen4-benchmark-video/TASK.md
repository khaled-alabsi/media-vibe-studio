# Qwen 4 benchmark video

## Objective

A video about the experiment in bench-lab (`experiments/qwen4-35b-pc/REPORT.md`): how fast Qwen4-35B-A3B runs on the
owner's PC at different context sizes and hardware setups. Reached when the owner accepts the finished video.

## Sub-objectives

1. Agenda and abstract written and sent to the owner on Telegram: done
2. Script per chapter: pending, after the owner's remarks on the agenda
3. Visuals (charts from the report, screenshots of the server's speed lines): pending
4. Video made and sent: pending

## Abstract

Can one home PC run a 35-billion-parameter model with a context of half a million tokens or more, fast enough to use?
We ran Qwen4-35B-A3B, released the day before, on the owner's Windows desktop: an Intel Core i7-12700KF, 48 GB of main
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

1. The question: how far can one home PC push a 35B model?
2. The machine: two graphics cards, 48 GB of main memory
3. The model, and why it does not fit on one card: 36.2 GB against 16 GB, the experts, the 11 GB "engram" table
4. How we measured: the hidden fact in the essays, reading speed against writing speed, "usable" means over 10 tokens
   a second
5. The settings we turned: cards, expert layers in main memory, MTP, picture reader, the model's build
6. The context steps: 131K, 262K, 524K, 1 million
7. One card against two cards: faster reading, slower writing
8. MTP: why guessing two tokens ahead wins
9. The five builds side by side: fastest writing per context size
10. Where the memory went: card, main memory, and the spill
11. What failed: one million tokens, settings that would not load
12. The best setting for each need, and what to try next

## Anti-patterns

None yet.

## Trace

- Agenda and abstract: sent to Telegram, sub-objective 1 done.

## Todo

1. [done 11:43] "create the experiment agenda and abstract and send it to telegram"
2. [pending] Script, visuals and video, after the owner's remarks
