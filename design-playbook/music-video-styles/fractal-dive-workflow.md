# Workflow: make a fractal dive from a song

Follow these eight steps in their order to make a song's long video and its Short as a [fractal dive](fractal-dive.md), one flight without
an end into a world that opens inside itself.

Read [Fractal dive](fractal-dive.md) and [Endless fractal dive](../endless-fractal-dive.md) to their last lines first. They say what the
viewer sees, what works and which fractals exist. This page says what to do, with which tool, and what must be right before the next step
starts.

| Step | What comes out | Who does it |
| --- | --- | --- |
| [1. The song](#1-the-song) | the sound file and its measured beats | music model, then a program |
| [2. The idea](#2-the-idea) | matter, light, three great moments | you |
| [3. The world](#3-the-world) | five forms that grow into each other, and a free way for the eye | a search program, then you |
| [4. The matter](#4-the-matter) | surface, light and mist | you, in one shader |
| [5. The sound](#5-the-sound) | the equalizer in the forms, and what the kick does | you, in one shader |
| [6. The great moments](#6-the-great-moments) | three changes of the whole world, without a cut | you |
| [7. The draft](#7-the-draft) | the whole dive, small, accepted | the song visualizer |
| [8. The final video](#8-the-final-video) | long video and Short in full HD, uploaded | the song visualizer, then you |

## Before you start

- **Folders, names, the PC:** they are the same as in the [sport film's workflow](sport-film-workflow.md#before-you-start). A fractal needs
  no list of pictures, since no picture model and no video model takes part.
- **How it is drawn:** one program for the graphics card, a fragment shader, works out the colour of every pixel from a formula.
- **Your file:** `song_visualizer/scenes/<effect>.js` in `mvs-sp`. The shared kit `song_visualizer/kit/foldworld-*.js` flies the dive, and
  your file brings the matter, the light and the great moments.
- **Taking over a dive somebody else began:** look for the first step below whose "Go on when" does not hold yet, and start there.

## 1. The song

Do [step 1 of the sport film](sport-film-workflow.md#1-the-song). It is the same for every song.

## 2. The idea

1. Take a matter from the words of the song: skin, bone, glass, metal, cloth, stone, water. Write it down in one sentence ("rings of black
   magnetic liquid that stands up in spikes").
2. Look for it in the [lists of all dives](../endless-fractal-dive.md#videos-in-this-design). Choose another one when a dive has it already.
3. Make it alien. When the first word for it is a flower, a rope or a jewel, change its surface and its light.
4. Choose five sets of colours, one for each part of the song, and one light that comes from inside the forms.
5. Choose three great moments in which the whole world changes: the liquid turns to copper, all lids open, the walls catch fire.
6. Choose one thing of known size that comes again and again, so that a viewer feels how large the world is.

**Go on when** nobody could take the sentence for a dive that exists.

## 3. The world

1. Search 40 worlds, and look at one picture of each. Both commands run from the folder of `mvs-sp`:

   ```bash
   node song_visualizer/search/fold-search.mjs worlds 7 400000 40 temp/foldworld/worlds.js
   bash ~/projects/media-vibe-studio/scripts/song-videos/draw_stills_on_pc.sh foldworld <song> stills.mjs --study worlds
   ```

2. Choose one with large forms and open room between them. Search the four worlds that go with it:

   ```bash
   node song_visualizer/search/fold-search.mjs circle temp/foldworld/worlds.js <number> 1 4000
   ```

   A "least unlike" of 0.6 or more keeps the view changing through the whole song.
3. Copy the scene of a finished dive, such as `scenes/ferroskin.js`, to `scenes/<effect>.js`, and give it your circle of worlds.
4. Read `narrowest` in the stills' `--facts`. Under 0.05 the eye flies into a form, and the picture is empty there: choose another circle.

A song that needs a formula of its own gets `kit/<effect>-forms.js` and `kit/<effect>-render.js`, built as `kit/fractal-forms.js` and
`kit/fractal-render.js` are. Follow the steps in [Endless fractal dive](../endless-fractal-dive.md#steps) for it.

**Go on when** the way is free from the first to the last second, and two stills 0.04 seconds apart look the same at three places where the
world begins again.

## 4. The matter

1. Write the surface in `relief` (how deep or high it is) and `matter` (its colour and light). Keep the relief under 0.06 of the form's size.
2. Leave most of the picture in deep shadow and coloured mist. Let the light come from inside the forms.
3. End every detail at the size of a pixel, and let far forms sink into the colour of the mist. Otherwise they turn to sand and flicker.
4. Look at single stills at 1920 x 1080. A sheet of small pictures hides sand.

**Go on when** a stranger cannot name what the stills show, sees no sand, no brown mud and no cross, and thinks of no part of a body.

## 5. The sound

1. Lay 64 lights, threads, spikes or lids into the forms. Each one follows its own pitch, from low to high.
2. Let the kick push the flight on and send a pulse of light down to the smallest form.
3. Let bass, middle and high change the angle, the size and the place of the folds, slowly. A form takes 24 beats to grow into the next one.
4. Take every number of the camera from a smooth function of the time. The eye turns at most about 0.35 to a side.

**Go on when** a still just before a beat and one just after it differ at first sight, and three stills 0.2 seconds apart show one movement.

## 6. The great moments

1. Start each one on the first beat of a drop. `song.findLiftBeats()` names the drops, and `song.findExtremeSpans(0.9)` the loudest parts.
2. Change the whole world for 8 seconds or longer while the dive goes on: no cut, no stop, no look back.
3. Close it as softly as it opens.
4. Show the artist's name once, small, in the last seconds.

**Go on when** a still from the middle of each moment stands out beside five calm stills at the size of a thumbnail.

## 7. The draft

1. Add the dive to `visualizer_page.html` (its import and `BUILDERS`) and to `EFFECT_LIST` in `src/services/song_visualizer_service.py`.
2. Measure one picture with the stills' `--time`. It takes under 90 milliseconds at 1920 x 1080 on the RTX 3060.
3. Draw the whole dive small:

   ```bash
   bash scripts/song-videos/draw_draft_on_pc.sh <effect> <song> 3060
   ```

4. Look at the two sheets with one picture for each second, then at 10 frames a second of every change. Look for a cut, a jump, an empty
   picture, and a view that stays the same for longer than half a minute.
5. Send the draft with its music to the person who asked for the video.

**Go on when** the draft is accepted. Write each remark into [Fractal dive](fractal-dive.md) as a rule for every later dive.

## 8. The final video

Do [step 9 of the sport film](sport-film-workflow.md#9-the-final-video) with these differences:

- **Pictures:** there are none to enlarge or pack, so begin with `bring_effect_to_pc.sh <effect>`.
- **Texts:** write the three upload texts by hand into `internal/works/song-visualizer/youtube/`, in the shape of another dive's
  `<song>-<effect>.txt`, `-short.txt` and `-tiktok.txt`. Each chapter lasts at least 10 seconds.
- **Label:** a dive gets no label for AI-generated pictures, since a formula draws it.
- **Playbook:** add a row to the lists in [Endless fractal dive](../endless-fractal-dive.md#videos-in-this-design). Only a new way of
  building a fractal gets a page of its own.

**The dive is done when** both videos are up with their day and thumbnail, and its row is in the playbook.
