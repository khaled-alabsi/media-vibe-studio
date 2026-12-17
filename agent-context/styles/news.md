# Style: news

Fits: a breaking story, a current event, an announcement told as a TV news report. Not for a lesson or a how-to.

Concept: `news-report` (`agent-context/concepts/news-report.md`). Tastes: none yet
(`agent-context/tastes/news/`).

Follow the part written for you. Read the other parts to know what the rest of the team is doing, so your work fits
theirs.

This file is a living blueprint: every piece of the owner's feedback on a video made in this style is written into the
part of the worker it concerns, as how to do it right, in the turn it is given. It is never kept as a list of past
mistakes.

## For every worker

- The channel is Big Ears News, logo "BEN", written "BIG EARS NEWS" beside it. Its regular cast, the same in every
  video of this style: Miss Muzzle, the anchor (a female donkey in a cream turtleneck sweater, a woman's voice);
  Kicky, the field reporter (a male donkey with soft curly dark-brown hair, a white shirt and a navy blazer, a man's
  voice). Their pictures are square portraits
  (`donkey-female-sweater`, `donkey-male-blazer`); the Director and casting part says what each picture shows.
- The video is a short TV news report, tall (1080 x 1920), about 45 to 70 seconds, shown at 25 frames per second with
  sound at 48,000 samples per second. Every talking clip is made square (512 x 512, 24 frames per second) and shown at
  1080 x 1080.
- Two talking characters: a studio anchor and a field reporter "live" from the place of the story. They talk to each
  other, not only to the viewer.
- Facts only, each from a reliable source a worker can name; what is only reported or alleged is said to be alleged,
  or left out. Never invent an event, a quote or a number about a real person.
- The order is seven parts, and a part is one speaker's lines in one layout: (1) ANCHOR: the anchor greets and
  states the headline, with the music; (2) TWO-WAY: the anchor hands over to the reporter by name and place;
  (3) TWO-WAY: the reporter greets and starts to answer; (4) REPORTER: the report, the longest part; (5) TWO-WAY: the
  anchor asks one follow-up question; (6) TWO-WAY: the reporter answers and hands back; (7) ANCHOR: the anchor thanks
  the reporter, puts the story in context and says good night. A video of this style is made again for another topic
  with the same seven parts, the same two characters, the same layouts, the same sound and the same look; only the
  story, the words, the headline and the place change.
- The look and sound never change between two videos of this style: the studio, the colours, the bars, the music,
  the voices and the feelings written below are used as they are. The worked example at the end shows one finished
  video part by part.

## Planner

- Plan the scenes as the seven parts above, in that order. The report (part 4) is the longest, about a quarter of the
  video; the openings and the exchanges are short (one or two lines each, 2 to 10 seconds). Finished video for
  guidance: parts of 10, 6, 4, 17, 2, 8 and 14 seconds make 62 seconds.
- Give the anchor and the reporter as the two cast members, the reporter with the place of the story, and the
  headline as one short line in capitals ("NVIDIA'S CEO JENSEN HUANG RESIGNS"); it is drawn on one line at the foot
  of every part.
- The place is the city or site the reporter stands in, in capitals and short ("SANTA CLARA"); the story needs a
  place a reporter can be "live" from.

## Scriptwriter

- Write it as spoken TV news: short sentences, dates said in words ("the twelfth of November"), one fact per
  sentence, a direct quote marked as a quote.
- The anchor greets, states the headline in one sentence, then hands over with a question to the reporter by place
  ("Our reporter is live in Santa Clara. How did we get here?").
- When the two talk to each other, they greet like two colleagues glad to see each other, by name and in a warm
  feeling, never a flat "Good evening." in a serious one: "Our reporter Kicky is live in Santa Clara. Good evening,
  Kicky!" and "Good evening! Great to be with you." A greeting written serious sounded dead, like a robot, to the
  owner.
- The reporter answers the anchor first, then reports, then answers one follow-up question, and hands back ("Back to
  you in the studio").
- The anchor thanks the reporter by name ("Thank you, Kicky."), never a bare "Thank you.": the voice model cuts or
  pads such very short lines most often.
- The anchor closes with one line that puts the story in context, then "Good night" or the like.
- Give each line a feeling (warm, excited, serious, curious, surprised, sad, happy, angry) so the voice can act it;
  greetings and thanks are warm. The feelings that worked, by kind of line: the anchor's greeting warm; the headline
  excited; the hand-over to the reporter warm (greeting by name); a question curious; the facts of the report
  serious; a quote or a twist surprised; a loss or a fall sad; the reporter's hand-back warm; the thanks warm; the
  anchor's last line of context serious, or surprised when it is a turn ("And yet, ..."); "Good night." warm.
- Write each part as a file of lines, one per spoken sentence or two, in the form `feeling|text` ("serious|Finance
  chief Colette Kress leads for now."). A part is one speaker's lines only; the other side's lines are another part.
- The lengths the example had: a greeting and headline about 10 seconds, a hand-over line 3 to 6 seconds, a question
  2 seconds, the report 16 seconds in three sentences (the event, the turn with the quote, the outcome), the answer to
  the follow-up about 8 seconds, the closing about 14 seconds. They are a guide; the length is never checked.

## Fact critic

- Check every fact against its source; mark anything only reported as alleged; refuse a line about a real person
  that no source supports.
- The facts come from one research note that lists each fact with its source (the example's is
  `temp/news-research/jensen-huang-2026-11.md`). Check each date, number and name, each said in words as it is
  spoken ("the twenty-ninth of October", "one hundred and fifteen point eight billion dollars"), and each quote: a
  quote is word for word and said to be one ("he told his staff, quote, ..."). A report by a newspaper is told as
  "the New York Times reported", never as the paper's fact.

## Director and casting

- Three layouts, and every part of the video uses one of them. Every layout sits in the same studio frame (below),
  so the bars and the headline are on every part.
  - ANCHOR: the anchor full size, 1080 x 1080, right above the bars. No name bar.
  - TWO-WAY: a split screen over the same 1080 x 1080 square. The anchor is the left half, the reporter the right
    half, each the middle 540 pixels of its picture (nothing is squeezed), a white line 6 pixels wide between, the
    reporter's red "KICKY  ·  LIVE  ·  <PLACE>" bar along the foot of his half. Nobody is drawn over anybody's face.
    The one who speaks plays its talking clip; the other plays its listening clip (below).
  - REPORTER: the reporter full size, with his red bar, 1080 pixels wide, along the foot of his picture.
- The frame, from top to bottom (the numbers are pixels of the 1080 x 1920 frame; colours are those the tool draws):
  1. The logo band, y 0 to 500: the studio background, the logo "BEN" in white bold capitals 120 pixels high at x 50
     and y 175, "BIG EARS NEWS" in light blue-grey (#DCE1F0) 48 pixels high 30 pixels to its right, and a red
     (#DC1E28) line 10 pixels thick under "BEN" (y 315 to 325), as wide as "BEN".
  2. The speaker square, y 500 to 1580. The reporter's red bar, 56 pixels high, takes y 1524 to 1580 of it.
  3. A 10 pixel strip of studio background, y 1580 to 1590.
  4. The red bar, y 1590 to 1700, #DC1E28, with "BREAKING NEWS" in white bold capitals 70 pixels high at x 40.
  5. The headline strip, y 1700 to 1920, #F5F5F5, the headline in dark (#14141E) bold capitals at x 40, centred
     up and down in the strip, 72 pixels high and made smaller in steps of 2 (never below 30) until it fits the
     width with 40 pixels at each side. It ends at the bottom edge of the frame.
  The studio background is deep blue, a vertical gradient: #060A32 at the top and bottom edges, #121B55 at the middle
  of the frame. The font is Arial Bold. No band of empty background anywhere.
- The reporter's red bar reads his name, then "LIVE", then the place, in capitals, two spaces each side of each dot
  ("KICKY  ·  LIVE  ·  SANTA CLARA"); white bold text, 34 pixels high and made smaller until it fits, 14 pixels from
  the bar's left end. The anchor's name is not drawn in this style so far.
- Movement. The reporter's live box takes over the screen and gives it back: when he starts his report (split screen
  to his full frame), the anchor's half slides out to the left while his picture grows from his half to the full
  frame, over 0.6 seconds; when the anchor asks again (his full frame to the split screen), her half slides back in
  from the left while his picture shrinks back to his half, over 0.6 seconds, and the white line appears once the
  slide ends. Every other change between parts is a hard cut: part 2 to part 3 changes who speaks in the split
  screen, part 6 to part 7 puts the anchor full size. The talking clips and the listening clips give all the
  movement inside a part.
- Each character keeps one face for the whole video, its gender matching its voice, and has a name that fits the
  channel. The regular cast is Miss Muzzle and Kicky; a name is changed only when the owner asks for another.
- A face drawn again, or a new one, is drawn and checked by the picture protocol
  (`agent-context/base/picture-protocol.md`); this style's look is the one the prompts below end with.
- The two faces, as drawn (a 1024 x 1024 picture each, made by the picture model
  `Disty0/FLUX.2-klein-4B-SDNQ-4bit-dynamic`, 4 steps, guidance 1.0, seed 7; the talking-clip tool is given the same
  picture at 512 x 512). Both prompts open "square portrait, the whole character small in the frame with a wide empty
  band of plain light grey background above the head" and end "facing the camera straight on, centered, framed from
  the chest up, ... soft studio light":
  - Miss Muzzle, `characters/donkey-female-sweater.png`: "stylized 3D cartoon character, an elegant signature donkey
    with short ears and a long silky light-brown fringe falling over the forehead, large human eyes with clear white
    sclera, blue irises, defined eyelids and long curled lashes like a cartoon princess, gentle eyebrows, a short
    snout with a human-like mouth and pink lips slightly open, ... a cream turtleneck sweater".
  - Kicky, `characters/donkey-male-blazer.png`: "3D animated film character, a friendly signature donkey with short
    rounded ears, soft curly dark-brown hair on top of the head, very human-like eyes: almond-shaped, white sclera,
    hazel irises, visible upper and lower eyelids, long thick eyelashes and expressive human eyebrows, a short muzzle
    with a wide human-like mouth and soft lips open mid-word, ... a white shirt and a navy blazer".
  A new face for this style is drawn the same way: the wide empty band above the head, human-like eyes and mouth,
  the chest-up framing, but with the lips closed in a soft smile, never "open mid-word". The listening clip keeps the
  picture's mouth: Kicky, drawn with lips open mid-word, listens with his lips apart in a still smile (the v3
  reviewer's finding), while Miss Muzzle's closed mouth reads as listening.
- The talking clips are made with the model that looks most natural on drawn faces (AnyTalker 1.3B was used for the
  finished example; SkyReels-V3 or FlashHead when it is not free), and each character is drawn with a human-like
  mouth and eyes so the model can move them.
- In the split screen the one who listens is alive: a listening clip of that character plays under the other's lines,
  never a still photo. It is made by the same model, the same picture and the same caption and settings as the
  talking clips, given 3.375 seconds (81 frames) of silence as the voice: the mouth stays closed, the character
  blinks and turns and tilts its head a little. It plays forward and then backward, and the two play again and
  again, 6.75 seconds a round, for as long as the other speaks; each part starts the loop from its beginning. It
  has no sound. Look at its frames once: a mouth that moves on silence is a fault in the clip. The owner saw it in a
  split-screen preview and approved it ("Nice, it fixed"). The two listening clips are made once per character and
  kept with its picture (`donkey-female-sweater-listening.mp4`,
  `donkey-male-blazer-listening.mp4`), so a new news video with the same cast reuses them and needs no new AnyTalker run for them.
  The program now does this for every style, not only this one: in any tall video, a face on the screen while another
  speaks plays its face's listening clip (`assets/presenters/<face>-listening.mp4`, forward and backward in a
  loop, restarting when the face has spoken). A face's library clip is used as it is, so the donkeys' AnyTalker clips
  can be put there; a face without one gets a clip the program makes from its picture (a slow breathing lean, a tilt and
  a sway of the head, never the mouth).
  Before a long AnyTalker run, show the owner such a preview made from the clips at hand: compose with
  `compose_news_v2.py` and cut the split-screen part (`ffmpeg -ss <start> -t <length>`); it takes under a minute.
- In the one-speaker layouts (ANCHOR, REPORTER) nobody else is on screen.

## Voice

- The anchor and the reporter each have their own voice, matching their character's gender, named in the
  character's personality file.
- Each line is spoken in its feeling, and every line has one that fits it: warm for a greeting, excited for the
  breaking headline, serious for facts, curious for a question, surprised for a quote or a twist, sad for a loss. A
  whole part in one even tone sounds flat.
- The voice is made by Chatterbox (multilingual, English here) copying a reference clip of the character's voice,
  spoken at normal speed, one sentence at a time. Each feeling is two numbers, the strength of the feeling
  (exaggeration) and how closely the voice keeps to the reference's rhythm (cfg weight): calm 0.3 and 0.5, happy 0.9
  and 0.3, surprised 1.3 and 0.25, sad 0.5 and 0.5, angry 1.8 and 0.15, excited 1.1 and 0.3, warm 0.7 and 0.4,
  serious 0.8 and 0.35, curious 1.0 and 0.3 (all nine are the program's own `narration.chatterboxMoods`). The silence at both ends of each sentence is cut off, then 0.45 seconds of silence
  is put after it, so the pause between two sentences is always 0.45 seconds.
- Each character has a personality file in `agent-context/characters/` (`miss-muzzle.md`, `kicky.md`): its
  voice and reference clip, the feelings it uses, its pace, how it greets and hands over, and the words it uses and
  avoids. A line is written and spoken as that file says. Miss Muzzle copies the clip of the Kokoro voice `bf_emma`;
  Kicky copies the owner's own changed voice (`input/voices/reference-kicky-owner.wav`, on trial). The owner rejected
  the deep `am_onyx` (`reference-am_onyx.wav`, the clip the finished example's reporter spoke with).
- Every line is heard whole, and only its own words. The voice code ends every line on a 15 millisecond fade, reads
  every spoken line back with Whisper, and speaks it again when it ends loud, runs far longer than its words, or says
  words its text does not have: "Good night." cut at full volume, "Thank you." spoken as "Thank you, and sad days often
  end here.", and "Thank you, Kicky." spoken as "Thank you, Kiki. Well, thank you." in the right length. A line gets 3
  tries, and a line of three words or fewer gets 6, since the short closing lines ("Thank you.", "Good night.") add
  words most often. A name Whisper only mishears ("Kiki" for "Kicky") is not a fault.

## Assembly

- Breaking-news music opens the video loud and strong, drops low under the anchor's first lines, and fades out
  before the reporter speaks. Use music whose licence allows free use in published videos, and keep its licence
  record. The music is the one file `music/news-intro.mp3`, "Breaking News - News" by NastelBom, 65.8 seconds, from
  Pixabay under the Pixabay Content License (free use, no credit needed; the optional credit line is `Music:
  "Breaking News - News" by NastelBom (Pixabay)`), its record in `news-intro.json`.
- The music's volume, from the first second of the video: full volume for 3 seconds; then down over 1 second to 0.12
  of full volume (12 percent); then at 0.12 under the anchor's lines; then a fade out of 1.5 seconds that ends at 85
  percent of the first part's length, and never earlier than the fourth second. The music is mixed with the voices as
  it is (no loudness normalising) and stops there: the rest of the video has no music.
- Each part is laid out on its own (its speaker's clip, the studio, the bars, the other side's listening clip) at 25
  frames per second, then the parts are joined in order; the reporter's 0.6-second grow and shrink (Director,
  Movement) is drawn inside the first 0.6 seconds of the part it leads into, every other join is a hard cut. The voice of
  each part is the one its clip carries; the video's length is the sum of its parts' lengths.

## Tools

The tools that build this style today (separate scripts outside the program, until the program has them):

- **Voices:** a Chatterbox script that takes a reference voice recording, a `<part>.txt` of lines and an output WAV
  speaks one part from `feeling|text` lines (feelings: warm, excited, serious, curious, surprised, sad, happy, calm,
  angry). The anchor copies `bf_emma`; the reporter's reference is the one the owner picks (see the Voice part).
  Run it on an NVIDIA card when one is free (an 8 GB card: about 6 s of work per second of speech, measured), not on a
  Mac's processor (about 31 s per second). It writes `<part>.wav` and `<part>.json` (each sentence's feeling, start
  and end second, and the seconds of work).
- **Talking clips:** AnyTalker 1.3B on an 8 GB NVIDIA card, about 110 to 130 s of
  work per second, in pieces of at most 3.375 s joined per part, one caption for all pieces so its text is encoded
  once; SkyReels-V3 on a 4 GB NVIDIA card, about 1,000 s of work per
  second of video; FlashHead on a Mac (`run_model.py --model flashhead`), about 19 s per second, when time is short.
  The settings of the finished example, to be used again as they are: checkpoint `Wan2.1-Fun-1.3B-Inp` with
  `1_3B-single-v1.pth`, task `a2v-1.3B`, size 512 x 512, 24 frames per second, 20 sampling steps, guide scale 4.5,
  seed 44, face detection threshold 0.05, mode `pad`, half precision, the text encoder on the processor, the model
  moved off the card between steps. The one caption, for every piece of both characters: "A cartoon donkey news
  presenter talks to the camera against a plain light grey background." (given as the caption and as the enhanced
  caption alike). The one picture per character is its 512 x 512 picture.
  - **Pieces:** a splitting script cuts a part's voice into pieces of
    at most 81 frames (3.375 s); the model makes `4n + 1` frames for a piece, so each piece is a whole `4n + 1`
    frames (at least 49, going down in steps of 4) and ends where the voice is quietest; the last piece is padded
    with silence to the next `4n + 1` frames. A batch file names every
    piece with the one caption, and one batch run makes them all on the NVIDIA machine. A joining script trims each
    finished piece to its real voice length, joins the pieces and puts the part's whole voice under them
    (H.264 at quality 18, AAC at 192 kilobits).
  - **A listening clip:** the same batch entry with the same picture, caption and settings and the 3.375 s silent
    voice `listen.wav`: one clip for Miss Muzzle, one for Kicky, each about 4 minutes of
    work after the model's 8-minute start.
- **Layout:** `compose_news_v2.py --parts <parts.json> --headline "..." --place "..." --music <mp3>
  --reporter-name Kicky --anchor-listening <clip> --reporter-listening <clip> --output <video.mp4>` lays out the
  ANCHOR, TWO-WAY (split screen) and REPORTER parts, the BEN logo, the bars at the bottom edge and the names; in the
  split screen the silent side plays its listening clip forward then backward in a loop. A layout fault is fixed in
  this tool, never in one video's frames. `<parts.json>` is a list with one entry per part in order, each
  `{"clip": <the part's clip>, "speaker": "anchor" or "reporter", "layout": "ANCHOR", "TWO-WAY" or "REPORTER"}`. It
  writes the video and a `.json` beside it with the video's seconds, each part's seconds and the second the music
  ends. The studio, the logo and the bars are drawn by `compose_news.py` (its sizes and colours are the Director and
  casting part's numbers).
- **A line spoken again:** a splicing script takes the part, the sentence and the new line's WAV,
  puts it into its part and rebuilds only the AnyTalker piece that holds it; the other pieces keep their clips.
- **Music:** the news intro track, `news-intro.mp3` (the licence and its record are in the Assembly part).

## Reviewers and final critic

- Check the order of the parts, that each layout shows the right speaker, that the music fades as described, and
  that no line states as fact what the sources only report.
- In each split screen, look at the silent side over several frames: a face that never moves is a fault, and so is a
  listener's mouth that opens and closes. A still, slightly open smile that comes from the face's picture is noted,
  not refused. When the reporter's box grows to the full frame (and shrinks back), his face keeps its size and more
  of his picture is revealed: that is the movement the owner asked for, not a fault. Listen to
  the end of every line: a word cut off, or words the script does not have, is a fault. Listen to every greeting
  and thanks between the two: one that sounds flat or cold is a fault.
- Look at one full-size frame of each layout against the Director and casting part: the logo band at the top, the
  speaker square with its 6 pixel white line in the split screen, the red LIVE bar with the reporter's name and the
  place, the red "BREAKING NEWS" bar and the headline strip ending at the bottom edge, the headline on one line and
  inside the width. A band of empty background, a face overlapped, or a headline running off the edge is a fault.
- Check the music against the Assembly part: full for 3 seconds, low by the fourth, gone by 85 percent of the first
  part, none after it. Check the seven parts and that each speaker in each layout is the one the script names.

## Worked example: the NVIDIA resignation video (v2)

The first full video of this style, as guidance for the next one on another topic: 62.04 seconds. Headline "NVIDIA'S CEO JENSEN HUANG RESIGNS", place "SANTA CLARA",
reporter Kicky.

The seven parts (layout, speaker, length, then each line with its feeling), as spoken in v2:

1. ANCHOR, Miss Muzzle, 10.39 s, with the music.
   - warm: "Good evening. Breaking news from the world of technology."
   - excited: "Jensen Huang, who built NVIDIA into one of the most valuable companies on Earth, has resigned as its chief
     executive."
2. TWO-WAY, Miss Muzzle speaks, Kicky listens, 6.45 s.
   - serious: "Our reporter is live in Santa Clara."
   - curious: "Good evening. How did we get here?"
3. TWO-WAY, Kicky speaks, Miss Muzzle listens, 4.04 s.
   - serious: "Good evening. It started three weeks ago with one newspaper report."
4. REPORTER, Kicky full size, 16.61 s.
   - serious: "On the twenty-ninth of October, the New York Times reported his close relationship with an executive linked
     to a company that buys NVIDIA's chips."
   - surprised: "Ten days later he told his staff, quote, "I was unfaithful to my wife.""
   - sad: "On the twelfth of November he resigned, and the stock fell more than thirteen percent."
5. TWO-WAY, Miss Muzzle speaks, 1.95 s.
   - curious: "And what happens now?"
6. TWO-WAY, Kicky speaks, 8.49 s.
   - serious: "Finance chief Colette Kress leads for now, and on the first of December he will face questions from
     Congress."
   - warm: "Back to you in the studio."
7. ANCHOR, Miss Muzzle, 14.07 s.
   - warm: "Thank you."
   - surprised: "And yet, NVIDIA just reported a record quarter: one hundred and fifteen point eight billion
     dollars!"
   - serious: "A company at its peak, without the man who built it."
   - warm: "Good night."

What the Scriptwriter part now asks for instead: the two greetings of parts 2 and 3 and the bare "Thank you." of part
7 are replaced by the warm versions it gives (the anchor says the reporter's name and greets him gladly, the
reporter answers "Good evening! Great to be with you.", the anchor says "Thank you, Kicky."). Everything else above
is the pattern to copy: one fact per sentence, dates and numbers in words, the quote marked, the twist said in a
surprised voice, the loss in a sad one, the anchor's last line a turn and then "Good night.".

The steps that made it, in order:
1. The research note with the facts and their sources.
2. The voice of each part: the voice script with the anchor's reference recording (`bf_emma`) and the part's lines,
   for parts 1, 2, 5 and 7, and the same with the reporter's reference recording (`am_onyx`, since replaced) for
   parts 3, 4 and 6.
3. The splitting script for each of the seven parts (22 pieces in all), one batch file naming every piece, one batch
   run on the NVIDIA machine (the AnyTalker settings above), then the joining script on each part, writing one clip per
   part and a timing file.
4. The listening clips: the same batch run with the silent `listen.wav`, giving one listening clip for the anchor and
   one for the reporter (made after v2, for the next video).
5. The video: the layout tool with the parts list, `--headline "NVIDIA'S CEO JENSEN HUANG RESIGNS" --place
   "SANTA CLARA" --reporter-name Kicky`, the news intro music, the two listening clips and an output path. v2 itself was made
   without the two listening flags (the silent side was a still); every video from now on uses them. The tool took
   26.6 seconds and the music ended at 8.83 seconds (85 percent of part 1).

Measured work (an 8 GB NVIDIA card): 22 AnyTalker pieces for 62.02 seconds of voice took
10,966.7 seconds, plus 512 seconds to encode the one caption once, 11,478.7 seconds (about 3 hours 11 minutes) in
all; the first piece includes the one-time model load of about 11 minutes. The slowest piece (3.2 seconds of voice)
took 752 seconds, the fastest (1.1 seconds of voice) 195 seconds. The voice: parts 1 to 3 ran on a Mac's processor
(1,245.8 s including the model load, 196.9 s and 125.1 s for 9.94, 6.0 and 3.59 seconds of speech), parts 4 to 7 on
the 8 GB card (76.8, 36.4, 64.8 and 83.5 seconds for 16.16, 1.5, 8.04 and 13.62 seconds of speech).
