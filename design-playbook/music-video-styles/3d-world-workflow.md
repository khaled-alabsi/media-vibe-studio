# Workflow: make a 3D world from a song

Follow these nine steps in their order to make a song's long video and its Short as a [3D world](3d-world.md), a place built for this one
song with one main figure in it.

Read [3D world](3d-world.md) and [Burning motorcycle race](../burning-motorcycle-race.md) to their last lines first. They say what the
viewer sees, what works and how a finished one was made. This page says what to do, with which tool, and what must be right before the
next step starts.

| Step | What comes out | Who does it |
| --- | --- | --- |
| [1. The song](#1-the-song) | the sound file and its measured beats | music model, then a program |
| [2. The idea](#2-the-idea) | one sentence, the plan of the views and the great moments | you |
| [3. The main figure](#3-the-main-figure) | the figure alone, with real material | you, in three.js |
| [4. The movement](#4-the-movement) | steps, blows and flight that look real | you, in three.js |
| [5. The place](#5-the-place) | the world round it, with a light for each part of the song | you, in three.js |
| [6. The sound](#6-the-sound) | the equalizer and everything that moves on the beat | you, in three.js |
| [7. The great moments](#7-the-great-moments) | two or three changes of the whole picture | you, in three.js |
| [8. The draft](#8-the-draft) | the whole video, small, accepted | the song visualizer |
| [9. The final video](#9-the-final-video) | long video and Short in full HD, uploaded | the song visualizer, then you |

## Before you start

- **Folders, names, the PC:** they are the same as in the [sport film's workflow](sport-film-workflow.md#before-you-start). A 3D world needs
  no list of pictures, since no picture model and no video model takes part.
- **How it is drawn:** three.js, a 3D library for web pages, draws every frame in a browser without a window.
- **Your files:** `song_visualizer/scenes/<effect>.js` in `mvs-sp` for the song, the views and the events, and
  `song_visualizer/kit/<effect>-<part>.js` for each large part (figure, city, fire).
- **What you start from:** `kit/stage.js` gives light, glow and sparks, and `kit/song.js` gives the beats and the loudness.
- **Same picture at every call:** a frame depends on its second and the seed alone, never on the frame before it.
- **Taking over a world somebody else began:** look for the first step below whose "Go on when" does not hold yet, and start there.

## 1. The song

Do [step 1 of the sport film](sport-film-workflow.md#1-the-song). It is the same for every song.

## 2. The idea

1. Write the idea in one sentence out of the words of the song ("three motorcycles with wheels of fire race through an empty city").
2. Look for it in the table "3D world" of the [playbook's index](../index.md). Change it when a video has it already.
3. Choose one main figure or thing: a machine, an animal, a creature, or a figure in a helmet or a mask. An open human face looks like a doll.
4. Write down what each main thing is made of, how light falls on it, and how it moves in life.
5. Give each part of the song a view and a light of its own.
6. Plan two or three great moments, and the thing of the world that plays the song.

**Go on when** no main thing in the plan is flat or one plain colour, and every one of them comes from the song.

## 3. The main figure

1. Build it alone, before anything else. Give it worn metal, folds, skin or fur, with one strong light from the side.
2. Draw it from the front, the side and between both:

   ```bash
   bash scripts/song-videos/draw_stills_on_pc.sh <effect> <song> stills.mjs --features <song> --stills 1,2,3 --size 1920x1080 --card 3060
   ```

   Copy `stills.mjs` and its page from another world's folder in `temp/` of `mvs-sp`.
3. Lay the still beside a real photo of the same thing.

**Go on when** a stranger names the figure at the size of a thumbnail, and nothing on it looks like plastic or clay.

## 4. The movement

1. Build every step, blow and turn of the wing as whole-body poses: wind-up, hit, follow-through.
2. Put each foot, wheel and hoof on what lies under it. Let the scene's `check(t)` give the lowest point of every foot, and run it for every
   quarter of a second of the song.
3. Turn an animal along its own way, head first, and let it stand, walk and run as the song gets louder.
4. Give a fight two sides with different moves. The hit stops both for a moment, and the damage stays to the end.
5. Draw a strip of 10 frames a second of everything that walks, flies or strikes.

**Go on when** no foot slides or sinks in, nothing flies backwards, and nothing passes through a body.

## 5. The place

1. Close the place with walls, hills or things worth looking at. A bare floor up to an empty horizon looks unfinished.
2. Give everything on the ground a fixed spot, worked out from the way and never from where the figure is now.
3. Give each part of the song its light: one strong colour from one side, a second one from the other. Sky, ground and figure never share
   one hue.
4. Set the views. In two of three the main figure fills at least a third of the width, and it is whole in the wide and in the tall video.

**Go on when** the stills of all parts of the song look like different places of one world, and no still is nearly black or washed out.

## 6. The sound

1. Tie everything that moves to `song.buildPulse()`, the steady beat from the first to the last second.
2. Give kicks, snares and hi-hats a thing of their own. `song.bandsAt(t)` gives the loudness of each pitch for the equalizer.
3. Let the speed of the figure and of the eye change with the song.
4. Show one guest in each view, never all extras at once.

**Go on when** a still just before a beat and one just after it differ at first sight.

## 7. The great moments

1. Start each one on the first beat of a drop. `song.findLiftBeats()` names the drops, and `song.findExtremeSpans(0.9)` the loudest parts.
2. Change the shape of the place, the light, the size of things and the camera at once, for 8 seconds or longer.
3. Let the seed choose their order.
4. End each one on something strong, never on a picture its things have left.
5. Show the artist's name once, small, on a thing of the world.

**Go on when** a still from the middle of each moment stands out beside five calm stills at the size of a thumbnail.

## 8. The draft

1. Add the world to `visualizer_page.html` (its import and `BUILDERS`) and to `EFFECT_LIST` in `src/services/song_visualizer_service.py`.
2. Draw the whole video small:

   ```bash
   bash scripts/song-videos/draw_draft_on_pc.sh <effect> <song> 3060
   ```

3. Look at the two sheets with one picture for each second, then at strips of 10 frames a second of every loud part.
4. Look for what a stranger could read into it: a religious or political sign, a letter nobody meant, a part of a body, a rat.
5. Mend what you found and draw the draft again. Then send it, with its music, to the person who asked for the video.

**Go on when** the draft is accepted. Write each remark into [3D world](3d-world.md) as a rule for every later world.

## 9. The final video

Do [step 9 of the sport film](sport-film-workflow.md#9-the-final-video) with these differences:

- **Pictures:** there are none to enlarge or pack, so begin with `bring_effect_to_pc.sh <effect>`.
- **Texts:** write the three upload texts by hand into `internal/works/song-visualizer/youtube/`, in the shape of another world's
  `<song>-<effect>.txt`, `-short.txt` and `-tiktok.txt`. Each chapter lasts at least 10 seconds.
- **Label:** a 3D world gets no label for AI-generated pictures, since a program draws it.

**The world is done when** both videos are up with their day and thumbnail, and its page is in the playbook.
