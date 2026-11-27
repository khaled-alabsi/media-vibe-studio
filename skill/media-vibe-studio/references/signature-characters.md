# Making a signature character

Help for turning a short description ("a smart donkey in a suit", "a friendly grandmother", "an anime girl") into a
talking presenter the program can use. These are tips from what worked and what failed in earlier avatar
experiments; change anything that does not fit your character.

## What usually works

**The talking-head model is FlashHead-Lite** (on a Mac's GPU, about 19 s of work per second of video; 5 s of speech
take about 95 s). It learned from human faces, so it moves what looks human:

- **A human-like mouth.** Full, clearly drawn lips in the middle of the face, the mouth a little open with teeth
  showing. An animal's muzzle or a closed anime mouth stays still. A short rounded snout with human lips under it
  works for animals.
- **Human-like eyes.** White around a coloured iris, clear upper and lower eyelids, long eyelashes. Big cartoon
  eyes without whites or lids do not blink or move.
- **The whole head inside the picture.** Ask for "the whole character small in the frame with a wide empty band of
  plain background above the head (ear tips, hair, hat)". Look at the picture before anything runs on it: a cut ear
  cannot be fixed later.
- **Front-facing, chest up, centred, plain light background, soft studio light.**
- A style word helps: "3D animated film character", "Pixar-style", "semi-realistic anime". A mostly photo-like or
  3D-film face moves best; flat anime needs the mouth and eyes above even more.

A starting prompt you can bend any way:

```text
square portrait, the whole character small in the frame with a wide empty band of plain light grey background above
the head, 3D animated film character, <who: a smart signature donkey / a kind grandmother / ...>, <what makes it
special: hair, glasses, clothes>, human-like eyes with white sclera, clear eyelids and long eyelashes, a wide
human-like mouth with full lips open mid-word showing upper teeth, facing the camera straight on, centered, framed
from the chest up, soft studio light
```

## The tools, in the order they are usually used

1. **Picture**: draw a square picture with FLUX.2 klein 4B (about 10 s) from your prompt; Z-Image Turbo takes about
   4.5 minutes and is more photo-like. Crop it to the 512 x 512 picture FlashHead reads, and save the prompt, model
   and seed in a small JSON file beside the picture, so the character can be drawn again. Draw two to four variants
   and keep the best.
2. **Voice**: `make_mood_narration.py --voice <Kokoro voice> --language en|ar|de --out <file.wav>` speaks one short
   talk whose feeling changes (happy, calm, surprised, sad, angry) with Chatterbox, so the clip shows how the face
   follows feelings. Every voice should carry feeling: give each line one that fits it (warm, excited, serious,
   curious, surprised, sad, happy, angry); a part spoken all "calm" sounds flat. `--lines <file>` speaks a script's
   own `feeling|text` lines. A man's voice for a male character (`am_onyx` is deep), a woman's for a female one.
   `--reference <clip.wav>` copies any voice; `--device cpu` keeps a busy GPU free. Cut 5 s with FFmpeg for a quick
   test.
3. **Speaking test**: `run_model.py --model flashhead --portrait input/portrait-<name>-512.png --audio <wav>`
   (`try_donkeys.sh <prompt file>` runs several characters and languages in a row and writes the work time of each
   clip to `output/donkey-tries.tsv`). Look at three frames: does the mouth open and close, do the eyes blink?
4. **Into the program**: copy the accepted 512 crop to `assets/presenters/<name>.png` and add its entry to
   `credits.json` there with `prompt`, `made_by` and a `fits` line saying which videos it suits ("a playful guide
   for children and light lessons; never a sad or medical topic"). The planner then offers it by that line. Give the
   face a `voice_id` (a Kokoro voice, such as `bm_lewis`) when it has a voice of its own: phase 3 then speaks the
   narration in that voice for an English video; a face with none speaks with the narrator's usual voice.

## Where it runs

FlashHead and the image models need an Apple GPU with about 10 GB free (FlashHead) or 16.5 GB (Z-Image); unload a
language model on that machine first and load it back after. AnyTalker 1.3B (on an NVIDIA card with 8 GB, about
75 s of work per second of video, lips only) and SkyReels-V3 are being tried as other options; see the POC README.
