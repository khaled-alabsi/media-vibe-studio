# Style: hardware-speed-research

Fits: a narrated report of how fast a language model runs on the owner's own machines when its build, its memory, its
graphics cards and its context size change, for a viewer who runs local models and wants to know which setup to pick
and why. Not for a quality ranking of models (`large-language-model`).

Concept: `experiment` (`agent-context/concepts/experiment.md`). Tastes: `neon-arcade`, a retro gaming and cyberpunk look
(`agent-context/tastes/hardware-speed-research/`).

Example: the owner's approved draft, its studio project and a picture of each kind of scene, in
`agent-context/styles/examples/hardware-speed-research/` (`README.md` lists them). Start a new video of this style from
its `blueprint.json`.

The owner's feedback on videos in this style, each item with its rule and check, is
`agent-context/audits/hardware-speed-research-feedback.md`: read it whole with this file, and check every draft against
it before it is sent.

Follow the part written for you. Read the other parts to know what the rest of the team is doing.

## For every worker

- The viewer runs models at home and knows what a graphics card, a quantization, a token and tokens a second are:
  none of these is explained. **Why:** a draft spent scenes explaining a quantization and the two speeds, and the owner:
  "we are not explaining what token a second means, we are not explaining what the quantization means".
- A video has one goal, the one the request names, and every scene serves it: a video of one quantization on several
  hardware setups shows that quantization only, never the other quantizations a research write-up also holds.
  **Why:** a draft added a scene of five quantizations from the write-up's other table, and the owner: "we are only
  focusing on one quantization, with different hardware setups. Did you forget the task?"
- The two speeds are always named the same way: reading speed (prompt processing: how many tokens a second the model
  reads of what it is given) and writing speed (token generation: how many tokens a second it writes back), both in
  tokens a second.
- Every number comes from the research write-up the request gives, with its unit. A number the write-up does not give
  is never said. Others' published numbers are said as others' numbers, never as the owner's.
- The narrator speaks in the first person as the one who ran the tests ("I ran the same prompt on one card, then on
  two"), with no face on the screen: no scene has an avatar.
- One setting per part, in this order: the build (quantisation), the main memory, one card or two, the context size.
  A setting the records do not cover is left out, never padded.
- Every value the records hold is shown: when main memory was tested at 16, 24 and 48 GB, all three are in the memory
  part, a size that crashed the machine said as a result ("with 24 GB in four mixed sticks the PC crashed on the
  longest prompts").
- Every comparison says what both sides ran with: "two cards against one, with 48 GB of main memory", and the same at
  16 GB when it was measured there too.
- The machine is drawn from the records' memory readings, never from the file sizes alone: on the graphics card the
  model's share and the context's share at their measured sizes; in main memory the model's experts, the context
  beyond what the card keeps, and what Windows and other programs hold; on the disk its real size, what is already on
  it, and the model's files. The context and "already used" each have their own colour.

## Planner

- Plan these parts in order.
  0. The opening: the model's name as a big title that fills the frame, then what was tested on it (the `pixel_fx`
     tool: a `glitch_wipe`, a `level_up` title in the taste's neon, an `achievement` badge naming the settings tested).
     Never a small line of text on an empty dark frame. The opening scene's own title is left empty, so no small
     title line sits above the big one, and its fireworks keep moving until the scene ends. The opening lasts about
     20 seconds, five sentences: the model's full name, what each part of the name means (A3B: 3 billion active
     parameters per token), its quantizations, that one setting was changed at a time, and what the viewer will know.
     Its badges are the full name and the quantizations, each staying on screen; each setting gets its badge in its
     own level card (part 2), never a badge per setting in the opening. **Why:** an opening with a badge per setting
     ran over a minute, and the owner: "Introduction too long". The first words name the one model and its quantizations, never a
     question at all. Bad: "Which setting makes a huge language model run fastest on a home PC?", and "How fast does
     Qwen3.8-Flash-Next run locally?". Good: "Qwen3.8-Flash-Next, run locally on my PC with an RTX 5060 Ti: how fast it reads and
     writes in its Q2_0, IQ3_S and UD-IQ4_XS quantizations." Name the card, each quantization and every other thing
     tested by its own name, never by a count ("three of them", "my hardware setup"), and call a quantization a
     quantization, never "a build". Then: "I changed one thing
     at a time: the main memory, the quantization, a second graphics card, and the length of the prompt. These
     numbers are for this model only."
  1. The presenter's machine, a scene titled "My setup" (the owner's own word for it; never "The test bench" or
     another name chosen for it): the machine's real parts (the `hardware_stack` tool with `parts`: graphics card memory, main
     memory and disk at their real sizes, each with the model's share, the context's share and what is already used,
     as measured) and what is measured (the two speeds, each in one sentence).
  2. One part per setting: a card naming the setting, then one chart scene of the measured speeds (the `bar_panels`
     tool: reading and writing for each case in one diagram), then one scene saying why the numbers moved.
  3. The takeaways: the settings ranked by how much each changed the writing speed (a `bar_panels` chart of each
     setting's largest change in percent, memory first when it moved most), then the rules of thumb, one per animation
     (a `score_screen` of rules: "Each doubling of the prompt: about 3.5% slower writing"; "Experts must fit in main
     memory").
  4. The findings: a score screen (the `score_screen` tool) with the best setup per question, and one closing sentence.
- One idea per scene; every sentence that names a part of the picture is its own animation and lights that part.

## Scriptwriter

- Follow `agent-context/instructions/script.md` whole, its introduction rules included, also when you write the
  narration by hand through the Studio page: this part only adds to it.
- The video has a start and an end. It opens with an introduction before any number: a greeting, what I tested and on
  what machine, why it matters to you, and what you will know at the end. It ends with a closing that sums up the
  advice in two or three sentences and says goodbye, never with a list of numbers.
- One sentence per animation, about 8 to 15 words, said the way a person talks to a friend. The voice pauses between
  animations, so a sentence of its own is a sentence the viewer can take in. Never two thoughts joined by a colon or a
  dash, never a list packed into one sentence.
- At most one number per sentence, and only the numbers the viewer needs to remember; a chart shows the rest. Read
  every sentence aloud in your head: one nobody would say out loud is rewritten.
- Short sentences, one fact each, "I" for the tester and "you" for the viewer.
- Every number is said with its unit and what it counts: "forty-seven tokens a second of writing", never "forty-seven".
- A "why" sentence says the cause the records give, in everyday words ("the model no longer fits on the card, so part
  of it is read from the slower main memory each step").
- Moods: calm for the setup, curious for a surprise, happy for a clear gain, serious for a failure or a loss.

## Director and design

- Charts are `bar_panels`; the machine is `hardware_stack`; cards are `chapter`; the findings are `score_screen`.
- Every word on screen (a title, the line under it, a badge, a callout, a table cell) uses the narration's own words
  and the owner's: "the prompt length" when the voice says prompt length, never "the context" beside it; no program
  name the voice never says ("HotRod"), no word of the trade ("pipeline", "engine"). A scene shows no line under its
  title unless the owner asked for one.
- One thing has one name in the whole video, on screen and in the voice: the text a model reads is "the prompt" and
  its store "prompt memory", never "the context" in one scene and "the prompt length" in the next.
- A "why" scene's title names exactly the result the chart before it showed ("Why two cards read slower" when only
  reading fell), so a bar that went the other way never contradicts it. One size of one thing in the whole video: the
  model's files on disk are one number everywhere.
- A size drawn is the size the voice says: a 16 GB card is drawn as 16 GB, never a measured 15.9 beside a spoken 16.
- A table cell is a short phrase a viewer reads at once ("Writing up to 108% faster"), never a formula ("−3.5% per 2×
  prompt").
- The look and the colours come from the taste.

## Voice

- The narrator of the final version is the owner's own voice copied by Chatterbox (`voice: "chatterbox-copy"`), at
  1.25 speed, with no voice effect, each sentence spoken in its own mood; the owner chose this sound for the style. A
  taste changes it only when the owner names another voice.
- Every draft speaks Kokoro Isabella (`bf_isabella`) at the copied voice's measured pace (1 / 1.109,
  `docs/voice-models.md`), so its timing matches the final video; the copied voice is made only once the owner has
  no more changes. **Why:** a draft was started in the copied voice, which took an hour for 13 lines on a 4 GB card,
  and the owner: "there is a rule to draft with a cheap voice".

## Assembly

- Music under the voice, quiet; the taste names the track.
- No captions over the charts.
