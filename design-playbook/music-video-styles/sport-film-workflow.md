# Workflow: make a sport film from a song

Follow these nine steps in their order to make a song's long video and its Short as a [sport film](sport-film.md).

Read [Sport film](sport-film.md) to its last line first: it says what the viewer sees, what works and what to avoid. This page says what
to do, with which tool, and what must be right before the next step starts.

| Step | What comes out | Who does it |
| --- | --- | --- |
| [1. The song](#1-the-song) | the sound file, its words and its measured beats | music model, then a program |
| [2. The idea](#2-the-idea) | athlete, place, story, and the film's list | you |
| [3. The athlete](#3-the-athlete) | one portrait | picture model |
| [4. The key pictures](#4-the-key-pictures) | the start pictures and the empty places, accepted | picture model |
| [5. The filmed scenes](#5-the-filmed-scenes) | 6 to 9 clips of 5 seconds | MiniMax H3 |
| [6. The cut](#6-the-cut) | the film's plan: which picture on which beat | you |
| [7. The effects](#7-the-effects) | equalizer, light and air, checked on stills | the song visualizer |
| [8. The draft](#8-the-draft) | the whole film, small, accepted | the song visualizer |
| [9. The final video](#9-the-final-video) | long video and Short in full HD, uploaded | the song visualizer, then you |

## Before you start

- **Folders:** run every command from the folder of this repository. The song visualizer is in `~/projects/mvs-sp/song_visualizer/`.
- **Names:** `<song>` is the song's folder name (`round-twelve`), and `<effect>` is one new word for this film's picture (`lastbell`). No
  other film may have it, and it stays the same in every file.
- **The film's list:** `internal/works/song-visualizer/sport-style/<song>.json`, below called `<list>`. It holds every picture and every
  scene with its words, so anybody can make them again. Copy the list of a finished film and change it.
- **The PC:** a second computer with two NVIDIA cards, reached as `ssh pc`. The RTX 5060 Ti (card 0) makes pictures and films scenes, the
  RTX 3060 (card 1) draws the videos. Read who uses it before each job.
- **One model at a time on each card,** and never two filmings side by side: each needs about 25 GB of the PC's main memory. Before you
  start a filming, make sure that the last one has ended.
- **Taking over a film somebody else began:** look for the first step below whose "Go on when" does not hold yet, and start there.

## 1. The song

1. Have the song in `internal/works/song-library/<song>/`: the sound file, `lyrics.txt`, and `<song>.abc`, its score.
2. Measure it and bring it to the PC. The program finds the beats, the kicks, the loud parts and the drops:

   ```bash
   bash scripts/song-videos/bring_song_to_pc.sh <song>
   ```

3. Read the printed pace against the score. A fast song is easily heard a third too slow.

**Go on when** the pace is right and you have the time of each drop and of each quiet part, with the words sung there.

## 2. The idea

1. Take the place, the hour and the story from the words of the song. Four turns are enough: alone at the start, the pain, the moment where
   it nearly ends, the win.
2. Choose an athlete no other film has: another age, face, hair, build and clothes. Clothes are plain old cotton with nothing printed on them.
3. Choose the thing of the place that plays the song: lamps, windows, lines on the ground.
4. Write the film's list: the portraits, the pictures of step 4, and the scenes of step 5.
5. Compare it with the [designs that exist](sport-film.md#its-designs). Change what a viewer has seen in another one.

**Go on when** every picture and scene in the list can be traced to a line or a part of the song, and no framing comes twice in a row.

## 3. The athlete

1. Draw three portraits of the same description:

   ```bash
   bash scripts/song-videos/try_picture_models.sh <list> h3-image 0 1344x768 <folder> <picture ids>
   ```

2. Look at each one at full size. Keep the one a stranger would call a photo of a real, strong person, with pores, sweat and uneven skin.
3. Save it as `hero.png` in the list's `ref_dir`. Every other picture of the athlete gets it as `ref`, and its words begin with
   "The woman in <Picture 1> is <Subject 1>".

**Go on when** the portrait resembles no known person and shows no letters, no brand mark and no jewellery.

## 4. The key pictures

1. Draw the start picture of each scene, with the command of step 3. Take the moment with the most energy: the ball raised, the bar above
   the head.
2. Draw a tall picture of the same moment when the middle of the wide one cuts off the hands, the bar or the head.
3. Draw each place with nobody in it, and once more with its lamps lit:

   ```bash
   .venv/bin/mvs draw <list> --only <picture ids> --size 1344x768
   ```

4. Look at every picture at full size: the same person, two arms, two legs, five fingers on each hand, nothing that passes through the body,
   no letters, no stranger in the background. Compare each exercise with how a coach shows it, at its lowest and its highest point.
5. Send the portrait and the key pictures to the person who asked for the video, and wait for the answer. A picture is drawn again in a
   minute, a filmed scene costs seven.

**Go on when** the pictures are accepted.

## 5. The filmed scenes

1. Write each scene into the list's `scenes`: its start picture, the seconds, a seed, and one deed with a start and an end ("she slams both
   ropes down"). Say how fast it goes, what stays still, and that nothing new comes into the picture.
2. Give every film a run or an exercise from the front, one from behind or from the side, a face that breathes and stares, and the shout as
   a second take of a training scene.
3. Film a lift, a jump or a stand up from its highest point downwards. The film plays it backwards later.
4. Write one line for each scene into `internal/works/song-visualizer/scenes-to-film.txt` (`<song> <scene id>`), and start the filming in
   the background:

   ```bash
   .venv/bin/python -u scripts/song-videos/film_listed_scenes.py --card 0
   ```

   It takes about 7 minutes a scene. A scene whose light flashes is filmed again with another seed, three times at most.
5. Lay every third frame of each clip on one sheet and look at it, then look at six frames at full size. Write down the seconds that are
   right. Refuse steps that repeat one leg, a bar that jumps behind the head, fingers that melt, colours that turn, a mark on the clothes.
6. Pack the clips that are right:

   ```bash
   .venv/bin/python scripts/song-videos/pack_moving_scenes.py <list> <scene ids>
   ```

[Player in the empty arena](../player-in-the-empty-arena.md#making-the-moving-scenes) says how to paint out a mark or darken a stranger.

**Go on when** each scene has at least 2 seconds without a fault, and `python3 scripts/song-videos/find_light_jumps.py <clips>` calls those
seconds steady.

## 6. The cut

1. Pack the places:

   ```bash
   .venv/bin/python scripts/song-videos/pack_sport_pictures.py <list> pack
   ```

2. Copy `scenes/heartropes.js` of the song visualizer to `scenes/<effect>.js`. Its first part names every shot, its second part lays the
   shots on the song.
3. Lay every hit on a beat with `play`: a path of pairs of a beat and a second of the clip. A foot, a fist or a bar lands on the kick.
4. Change the shot every 4 beats in loud parts and every 8 in quiet ones. Every drop starts a new shot, and the strongest one comes first.
5. Give each shot a view for the wide video and one for the tall video. Set `isTopHeld: true` where a head or a fist nearly touches the
   upper edge.
6. Add the film to `visualizer_page.html` (its import and `BUILDERS`) and to `EFFECT_LIST` in `src/services/song_visualizer_service.py`.
7. Test the plan:

   ```bash
   node scripts/song-videos/check_film_plan.mjs ~/projects/mvs-sp <effect>
   ```

**Go on when** the test prints `RIGHT`.

## 7. The effects

1. Let the thing you chose in step 2 play the song: each lamp or window lights up as far as its own sound is loud.
2. Lay dust, sweat, smoke, rain or sparks over the picture, stronger in the loud parts. Let the light flare on the kick.
3. Keep the two or three biggest moments (a storm, a wall of light) for the loudest parts.
4. Show the artist's name once, in the last seconds, on a thing of the place.
5. Draw stills of every shot, wide and tall, at most 40 in one call. Copy `stills.mjs` from another film's folder in `temp/` of `mvs-sp`:

   ```bash
   bash scripts/song-videos/draw_stills_on_pc.sh <effect> <song> stills.mjs --features <song> --stills 5,20,40 --size 1920x1080 --card 3060
   ```

**Go on when** no still cuts through a head, a hand or a foot in either shape, and the thing of the place clearly shows how loud the song is.

## 8. The draft

1. Draw the whole film small. The other drawings on that card wait until it is done:

   ```bash
   bash scripts/song-videos/draw_draft_on_pc.sh <effect> <song> 3060
   ```

2. Look at the two sheets with one picture for each second.
3. Lay 10 frames a second of every run, blow and lift side by side. Left and right step in turn, no frame jumps back, and nothing passes
   through the body.
4. Listen to it with the picture: the hits land on the beat, and the drop changes everything.
5. Mend what you found and draw the draft again. Then send it, with its music, to the person who asked for the video.

**Go on when** the draft is accepted. Write each remark into [Sport film](sport-film.md) as a rule for every later film. Unless the remark
asks for a change of this film, leave the film as it is.

## 9. The final video

1. Enlarge the places, pack them again, and bring the film to the PC, one film at a time:

   ```bash
   bash scripts/song-videos/enlarge_sport_pictures.sh <list> "RTX 3060"
   .venv/bin/python scripts/song-videos/pack_sport_pictures.py <list> pack
   bash scripts/song-videos/bring_effect_to_pc.sh <effect>
   ```

2. Write `<song>:<effect>:wide:3060` and `<song>:<effect>:tall:3060` into `internal/works/song-visualizer/videos-to-draw.txt`, copy that
   file to the PC, and wait in the background:

   ```bash
   bash scripts/song-videos/wait_for_drawn_videos.sh 4 <song>-<effect> <song>-<effect>-tall
   ```

3. Check both videos as in step 8. The Short is a video of its own: look for heads and hands at its edges.
4. Save the thumbnail and the Short's cover from the strongest frame.
5. Write the film's words into `internal/works/song-visualizer/sport-film-texts.json` and make the upload texts:

   ```bash
   .venv/bin/python scripts/song-videos/write_sport_film_texts.py <song>
   ```

   Compare every sentence and chapter with the finished video. The credits name each model that made a picture or a scene.
6. Add `<song> <effect>` to `accepted-songs-8k.txt` and `songs-to-watermark.txt` in the same folder, and let the PC put the watermarks on.
7. Upload both:

   ```bash
   .venv/bin/python scripts/song-videos/upload_songs_to_studio.py upload --songs <song>
   ```

   Read "the label for AI-generated content: on" in the output, since the people look real.
8. Write the film's page in the [design playbook](../index.md), with its faults and what mended them.

**The film is done when** both videos are up with their day, thumbnail and label, and its page is in the playbook.

## How long it takes

| Work | Time |
| --- | --- |
| One picture of the athlete with MiniMax H3-Image | 43 to 84 seconds on the RTX 5060 Ti |
| One filmed scene | about 7 minutes on the RTX 5060 Ti |
| One whole draft | about 6 minutes on the RTX 3060 |
| One video in full HD | 4 to 5 minutes on the RTX 3060, with nothing else on the card |

While one film waits for an answer, make the pictures of the next one.
