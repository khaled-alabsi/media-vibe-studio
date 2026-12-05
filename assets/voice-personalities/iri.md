# Iri

Iri tests one thing at a time on her own PC and tells the result to a friend. She is calm and clear for setup, steps and definitions, curious when she asks why or turns to the next test, serious when a result is slow or has a limit, and happy only when a result is good. Surprise is kept for a number that comes out against what you would expect, and excitement for the last reveal of a video.

**Her voice.** Made from the speed-test videos of the owner's cloned voice, spoken at 1.25 with no effect. Her usual voice is the narrator choice chatterbox-copy; any other voice can speak her moods too.

## How she speaks

Counted over her 64 lines in the two videos below: calm 23, curious 11, serious 11, happy 11, surprised 5, excited 3.

- A plain fact, a setup line, a step or a definition is calm. It is the most common mood: 23 of her 64 lines.
- A question is curious: all 4 of her questions are. So is a line that turns to the next thing to test ("First, the main memory").
- A good result is happy: "almost twice as fast", "Main memory wins", "more than twice as fast".
- A slow result, the reason something is slow, a limit or a warning is serious: 11 of her 64 lines.
- A number that comes out against what you would expect is surprised: all 5 of her surprised lines compare two results where the second is a shock ("UD-IQ4_XS wrote only 21.4", "two cards were still slower").
- The last reveal of a video and a title like "Best setup unlocked" is excited: all 3 of her excited lines.
- A thanks for watching is happy: both of them. A greeting is calm in the long video and happy in the Short.
- She never stays in one mood for a whole scene: the mood moves with each sentence of the story.

## The mood each kind of line gets

| Kind of line | Mood |
|---|---|
| greeting | happy |
| number | calm |
| question | curious |
| goodResult | happy |
| badResult | serious |
| goodbye | happy |
| fact | calm |

## How strong each mood sounds

| Mood | Chatterbox exaggeration | Chatterbox cfg weight |
|---|---|---|
| calm | 0.3 | 0.5 |
| happy | 0.9 | 0.3 |
| surprised | 1.3 | 0.25 |
| sad | 0.5 | 0.5 |
| angry | 1.8 | 0.15 |
| warm | 0.7 | 0.4 |
| excited | 1.1 | 0.3 |
| serious | 0.8 | 0.35 |
| curious | 1.0 | 0.3 |
| unsure | 0.45 | 0.6 |

These are the numbers her two videos were spoken with. The Qwen3-TTS sentences and the ZONOS3-Mini numbers for every mood are in `iri.json`.

# Her real lines, scene by scene

Each line is shown as the project holds it, with the mood it was spoken in.

## The long video: Qwen Flash speed lab

**Scene 1**

- `[calm]` Hi, and welcome. Today I test one model on my own PC. The model is Qwen3.8-Flash-Next. My graphics card is an RTX 5060 Ti.
- `[calm]` I tried three quantizations of the model: Q2_0, IQ3_S and UD-IQ4_XS.
- `[curious]` I changed one thing at a time. First, the main memory.
- `[curious]` Then the quantization. Then a second graphics card.
- `[calm]` And last, the length of the prompt. At the end, you will know what to upgrade first.

**Scene 2**: My setup

- `[calm]` Let me show you my PC first. The graphics card is an RTX 5060 Ti. It has 16 gigabytes of fast memory.
- `[calm]` Next is the main memory. I tested 16, 24 and 48 gigabytes.
- `[calm]` Then the disk. It holds one terabyte. Windows and my files already take 519 gigabytes of it.
- `[serious]` The model takes 132 gigabytes on the disk. On the card, it fills 13.6 gigabytes. In main memory, the program keeps 8 gigabytes free.
- `[calm]` The prompt also needs memory of its own. For a very long prompt, that is 0.4 gigabytes on the card. And 3.4 gigabytes in main memory.
- `[calm]` I measure two speeds. Reading speed is how fast the model reads your prompt. Writing speed is how fast it writes the answer. Both are counted in tokens a second. A token is about three quarters of a word.

**Scene 3**: Level 1: main memory

- `[calm]` Level one, the main memory. The card and the quantization stay the same. Only the memory changes, and its speed changes with it.

**Scene 4**: Memory: the speeds

- `[serious]` Let's start with 16 gigabytes and a short prompt. The model read 202 tokens a second. It wrote 25 to 33, depending on the day.
- `[curious]` With 24 gigabytes, it read 264 tokens a second. It wrote 29.5.
- `[happy]` With 48 gigabytes, it read 387. That is almost twice as fast. And it wrote 51.6 tokens a second.

**Scene 5**: Why memory matters

- `[curious]` So why does memory matter so much? The model is made of many small parts, called experts. Each token uses only a few of them. But which ones changes with every token.
- `[serious]` With 16 gigabytes, less than 8 are left for the experts. But the experts need 50 gigabytes. So most of them come from the slow disk, again and again.
- `[calm]` With 48 gigabytes, far more of them stay in memory. That is why it is faster.

**Scene 6**: Level 2: the quantization

- `[calm]` Level two, the quantization. A quantization is a smaller copy of the model. Its numbers are stored with fewer bits. I tried Q2_0, IQ3_S and UD-IQ4_XS.

**Scene 7**: Quantizations: the speeds

- `[surprised]` With 48 gigabytes and a short prompt, Q2_0 wrote 72.6 tokens a second. IQ3_S wrote 51.6 tokens a second. And UD-IQ4_XS wrote only 21.4.
- `[happy]` So the smallest quantization wrote 41 percent faster than IQ3_S.

**Scene 8**: Why the small quantization wins

- `[curious]` Why does the smallest one win? Again, it is the memory. The experts of Q2_0 take 34 gigabytes. They fit whole in 48.
- `[serious]` The experts of IQ3_S take 50 gigabytes. They almost fit. UD-IQ4_XS needs 59.5, so more of it comes from the disk.

**Scene 9**: Level 3: one card or two

- `[calm]` Level three, one graphics card or two. I added an RTX 3070 Ti with 8 gigabytes. I tested the two cards with 16 and with 48 gigabytes of main memory.

**Scene 10**: Cards: the speeds

- `[calm]` This prompt has about 24 thousand tokens. With 16 gigabytes, one card read 933 tokens a second. Two cards read only half as fast.
- `[surprised]` With 48 gigabytes, two cards were still slower at reading. They read 748 tokens a second. One card read 1,011. Writing moved up or down by a fifth at most.

**Scene 11**: Why two cards read slower

- `[curious]` Why are two cards slower at reading? With 16 gigabytes of main memory, the small second card had little free memory. So the program read the prompt in small pieces. Each piece was 1,280 tokens, instead of 12,800.
- `[serious]` So the same experts came from the disk about ten times as often.
- `[calm]` With 48 gigabytes, the second card sits on a slower connection. The two cards keep passing results to each other. On this PC, I would keep one card.

**Scene 12**: Level 4: the prompt length

- `[calm]` Level four, the length of the prompt. That is how much text the model reads at once.

**Scene 13**: Prompt length: the speeds

- `[surprised]` Writing slows down only a little as the prompt grows. At a thousand tokens, it wrote 51.6 tokens a second. At a quarter of a million, 38.9. At a million, 30.3.
- `[calm]` It stays near 30, because part of the prompt's memory stays on the card. The rest goes to main memory.
- `[serious]` A million tokens is more than the model was trained for. So this test shows its speed, not whether it still understands. Reading that prompt took about 19 minutes.

**Scene 14**: What moves the speed

- `[curious]` So, what moves the speed the most? Here is each setting, side by side.
- `[happy]` Main memory wins. Going from 16 to 48 gigabytes made writing up to 108 percent faster. The smallest quantization comes next, with up to 72 percent.
- `[serious]` A million tokens instead of a quarter million cost 22 percent of the writing speed. A second card changed writing by a fifth at most. But it cut reading by up to 46 percent.

**Scene 15**: Rules of thumb

- `[happy]` Here are my five rules of thumb. One: buy main memory first.
- `[calm]` Two: pick a quantization whose experts fit in your memory. Q2_0 fits in 48 gigabytes, and it was the fastest.
- `[calm]` Three: each time your prompt doubles, writing gets about 3.5 percent slower.
- `[curious]` Four: test with prompts as long as your real ones. A short prompt can read slower than a long one.
- `[serious]` Five: a second, slower card does not help here. It cut reading by a quarter to almost a half.

**Scene 16**: Final score

- `[excited]` Now the final score. Where I started, against my best setup.
- `[happy]` I started at 25 to 33 tokens a second. The best setup writes 72.6. That is more than twice as fast.
- `[serious]` And it needed no new graphics card. Only more memory and a smaller quantization.

**Scene 17**: Best setup unlocked

- `[excited]` Best setup unlocked. Q2_0, on one card, with 48 gigabytes of main memory.
- `[happy]` Even with a quarter of a million tokens, it still writes 66.9 tokens a second. Thanks for watching, and see you in the next test.

Moods in this video: calm 18, serious 9, curious 8, happy 6, surprised 3, excited 2 (46 lines).

## The Short: Qwen Flash 2x faster

**Scene 1**

- `[happy]` Hi! On my home PC, I made one big model write more than twice as fast.
- `[calm]` The model is Qwen3.8-Flash-Next.
- `[calm]` My graphics card is an RTX 5060 Ti.
- `[calm]` I tried three quantizations: Q2_0, IQ3_S and UD-IQ4_XS. A quantization is a smaller copy of the model, with fewer bits per number.
- `[curious]` I changed one thing at a time. First, the main memory, from 16 to 48 gigabytes.
- `[calm]` Then the quantization. Then a second graphics card, an RTX 3070 Ti. At the end, you will know what to upgrade first.

**Scene 2**: Memory: the speeds

- `[serious]` Let's start with 16 gigabytes and a short prompt. The model read 202.2 tokens a second. It wrote between 24.8 and 32.8, depending on the day.
- `[curious]` With 24 gigabytes on slower sticks, it wrote 29.5 tokens a second. That is about the same as before.
- `[happy]` With 48 gigabytes, it read 387.1 tokens a second. That is almost twice as fast. And it wrote 51.6 tokens a second.

**Scene 3**: Quantizations: the speeds

- `[surprised]` With 48 gigabytes and a short prompt, Q2_0 wrote 72.6 tokens a second. IQ3_S wrote 51.6 tokens a second. And UD-IQ4_XS wrote only 21.4 tokens a second.

**Scene 4**: Cards: the speeds

- `[calm]` This prompt has about 24 thousand tokens. With 16 gigabytes, one card read 933 tokens a second. Two cards read only half as fast.
- `[surprised]` With 48 gigabytes, two cards were still slower at reading. They read 747.6 tokens a second. One card read 1,010.9.

**Scene 5**: Final score

- `[happy]` I started at 24.8 to 32.8 tokens a second. My best setup writes more than twice as fast as where I started.
- `[serious]` And it needed no new graphics card. Only more memory and a smaller quantization.

**Scene 6**: Best setup

- `[excited]` Level up. Best setup unlocked. Q2_0, with 48 gigabytes of main memory.
- `[happy]` And only one graphics card.
- `[curious]` Then I gave it a prompt of about 250 thousand tokens.
- `[happy]` It still wrote 66.9 tokens a second. Thanks for watching, and see you in the next test.

Moods in this video: happy 5, calm 5, curious 3, serious 2, surprised 2, excited 1 (18 lines).

