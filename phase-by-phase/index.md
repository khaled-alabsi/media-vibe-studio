# Phase by phase

Read what each phase measures and refuses to understand a refusal in the console or a video that came
out wrong.

[How it works](https://khaled-alabsi.github.io/media-vibe-studio/how-it-works/) tells the six phases in short, and every phase reads the files of the
earlier ones from the run folder. Any phase can run again alone with `--phase N`.
A language model answers eight kinds of questions, and everything else is plain code.

## What is saved before phase 1?

`00_input.json` records what the run was asked to make. A document is split into numbered paragraphs
(`p001`, `p002`, and so on), and the outline says which paragraphs each scene teaches.

Every phase reads the kind of the run (`video`, `silent`, `animation`, or `image`) from there,
and the same six phases run in the same order for every kind. An `image` or `animation` outline has
exactly one `body` scene, and an `image` script has 1 to 3 animations.

## Phase 1: outline

The planner answers with scenes, usually 4 to 12, each with a slug like `s03-partitions`, a goal,
a suggested template, and a target length. An outline is refused when its first scene is not an intro,
its last scene is not a summary, or it cites a paragraph that does not exist. An `agenda` scene, when there is one,
must come second and list 3 to 5 stops. With `--duration`, it is also refused when its scene lengths miss the duration by more than 15%.

## Phase 2: script

The scriptwriter writes the whole narration in one call, cut into animations that each carry a cue.
A script is refused for markup, URLs, emoji, a digit written as a number, an animation with no words, a scene with more than 6 animations,
an introduction with fewer than 4 animations, or text that is not in the asked language.
With `--duration`, it is also refused when a scene misses its target by more than
60% or the total misses by more than 10%, where Media Vibe Studio estimates a scene's speaking time from
15.5 characters per second in English and Turkish or 16.7 in German, plus the pauses.

The critic reads every animation for wrong facts and unclear or missing steps. A major issue sends the
script back once per run, with the critic's fix, and after that the critic's word is only recorded
in `02_fact_check.json`.

When the script passes, a creative worker reads it once with the outline, the document's paragraphs and the owner's files,
and proposes 3 to 12 richer ideas for the content, the structure, the design and the position of things on the frame. They
are written to `02_ideas.json`. The ideas for the content and the structure go back to the scriptwriter as one revision
round, which the same code checks and the critic judge again; when they refuse it, the accepted script stays. The ideas
for the design and the position wait for the director, who uses each one or leaves it. A resume reads `02_ideas.json`
and does not ask the worker again.

A phase that is still refused on its last attempt fails, and its answer is renamed, like
`02_script.refused.json`. Since a later `--phase 3` then finds no script, it never speaks a refused
one. The outline and the director's plan are set aside the same way.

## Phase 3: narrate

Each animation is spoken on its own. English is spoken by Chatterbox, copying Kokoro's `bf_emma` in the
mood of the animation, German by Piper, and Turkish by Pocket TTS, and the settings can choose Kokoro for
English or `--profile tiny-voca`. The silence at both ends of each animation is cut, the animations of a scene
are joined with 0.6 s gaps, or 1.1 s after a question, and 1.3 s of silence ends the scene.
The video starts with 2 s of silence.

The start and end of every animation are measured on the audio and written to `03_timing.json`, and a scene
lasts exactly as long as its audio. A spoken animation is cached by its engine, voice, speed, and text.

Only a `video` is spoken. For the other kinds the console says `phase 3: timing the animations without a
voice`, no audio is written, and each animation's length comes from a rule, with the same pauses
and `voice` set to `none` in `03_timing.json`. The gaps are 0.25 s and the scene ends with 0.6 s of silence:

| Kind        | Length of an animation                                          | Example                                |
| ----------- | --------------------------------------------------------- | -------------------------------------- |
| `silent`    | Its characters divided by the language's pace, at least 1.5 s | 15.5 characters per second in English |
| `animation` | The asked length split evenly, at least 1.0 s             | 10 s with 4 animations gives 2.16 s an animation  |
| `image`     | A fixed 2.5 s, room for the animation's events to finish       | 3 animations make an 8.6 s clip             |

The three times are the `outputKinds` setting. The timing check does not look for audio in a file
with no voice and does not judge a speaking pace.

## Phase 4: direct

The director plans the whole video in one call, from the outline and the words, cue, and spoken length
of every animation. It answers with the look, the cast, the template of each scene, and one shot per animation.
A plan is refused when its scenes are not the outline's in order, or a scene lacks exactly one shot per
animation. It is refused as well for a cast id used twice, a cast name over 28 characters, a template the
run does not allow, a look other than `dark`, `whiteboard`, `chalkboard`, `blueprint`, `neon`, or `arcade`, a shot that names a
part the cast lacks, more cast on screen than the template holds, or a shot's action of more than 15 words. A shot puts no cast on screen in a `title`, `bullets`,
`equation`, or `plot` scene.

**Casting.** After the plan is accepted, a casting worker looks at the picture of each character and object
and asks whether a viewer with the sound off would name what it stands for. It answers `keep` or `recast` with a
one-line critique. A recast names a new picture, like `object:` or `photo:` with words, and the new picture is shown
in a second call. A `keep` takes it, and a second `recast` leaves the member with no picture. Both turns are saved
in `04_casting.json`, and the scene designer draws each member with the look chosen. When a casting call gives no
answer, the plan stays as the director wrote it.

## Phase 5: visualize

Phase 5 is the only loop, and each scene goes through these steps in turn:

1. **Ask.** The storyboarder gets the scene's goal, the director's template, the cast on screen, each
   animation's words, shot, and measured length, the previous accepted scene, and on a retry the findings
   of the last attempt.
2. **Compile.** A `diagram` is written as Mermaid or PlantUML, parsed by the program, and laid out by Graphviz.
   A spec in another template than the director's is refused, and so is a spec that never draws a cast
   member a shot puts on screen. Every event is checked: its targets must exist at that moment, and
   `custom` code is checked for forbidden imports and calls before it runs.
3. **Make the pictures.** Every picture name becomes a file: `object:`, `prop:`, and
   `sticker:` from the program's libraries, `photo:` and `scenery:` searched, and `make:<1 to 4 words>` drawn
   by an image model. An `object:` that matches no 3D object is made the same way. A `motion` scene
   also shows each of its pictures to the casting worker, and a recast refuses the attempt with the
   new `src` named.
4. **Render.** Manim draws the timeline in its own process, with the events of an animation spread across its
   measured time, and the clip is exactly as long as the scene's audio. A scene drawn from the same
   timeline, the same recording and picture files (by their bytes), the same template page and the same
   renderer code is copied from the render cache, also from an earlier build of the project, and never
   drawn twice; the build's log says `scene N reused from video-M`.
5. **Look.** One still is cut at the end of each animation, and the reviewer names what a viewer would
   find unclear. A major problem refuses the attempt once, and on the next attempt it is only recorded.
6. **Check.** The scene check refuses text cut by the frame edge, text first shown outside the picture,
   two texts overlapping at the end of an animation or after an event inside it, text under 24 px at 1080p,
   and a clip whose length differs from its audio by more than one frame.
7. **Accept or repair.** An accepted scene is recorded in `05_scenes.json`. After a refusal, a repairer
   gets the refused spec and the findings and answers with small edits, like replacing an animation's events
   or a line of the diagram, and the same steps run again. When no spec was written yet, the scene is
   asked whole again. After 6 attempts, the scene is recorded as blocked and the run goes on.

Every attempt keeps its files in the run folder under `_runs/`, with the system prompt, the message sent,
the model's thinking, the findings, and the scene's files before and after.

**Pictures an image model draws.** The best image model that the server named in `providers.image.url` holds
and that can draw the thing draws it, the program lifts it off its background, and it keeps the result by its words
and model so the same words are never drawn twice. No credit is drawn on the screen: the model's license asks for none.
When no image server is named, no image model is installed, or the cut-out keeps too little of the picture,
the scene is refused as `PICTURE_NOT_MADE` with what to use instead.
[Settings](https://khaled-alabsi.github.io/media-vibe-studio/settings/) shows how to name the server, and `mvs fetch-assets` fetches the cut-out model.

## Phase 6: assemble

Before anything is joined, the final critic sees every cut between two accepted scenes, the last still
and closing words of one beside the first still and opening words of the next, plus the end of the video
and the middle of the longest scenes, in at most 24 pictures. It says what jars,
how badly, and which scene should change. The first major issue sends its scene back for one repair,
once per run, and a refused repair puts the accepted scene back. A minor issue is only recorded in
`06_final_review.json`.

The clips are joined with a plain cut. Each web scene fades out over its last half second, into the look's page. A
scene that is a full-screen film (a screen recording that fills the video) fades to black instead, so a cut
between two dark game films never flashes a light look's page between them.

Each scene's clip is joined with its audio. A blocked scene gets a plain text card of its narration,
and one warning line names it. The subtitles are at most two lines of 42 characters per cue, built from
the measured animation times, and added as a soft track. With `video.burnSubtitles` they are drawn into the
picture as well.

The final check reads the finished MP4 and decodes it whole. It expects H.264, the configured size and
frame rate, one AAC track, picture and sound within 0.1 s of each other, and a length equal to the sum
of the scenes. `06_report.json` lists each scene's start, length, and whether it was a text card, and
phase 6 can run alone after one scene was redone.

| Kind        | What phase 6 does                                                                    |
| ----------- | ------------------------------------------------------------------------------------ |
| `video`     | Everything above.                                                                    |
| `silent`    | Joins the clips with no sound track, and burns each animation's text as a caption unless you pass `--no-captions`. The critic reads the text at each cut as a caption. |
| `animation` | Copies the one scene's clip into the MP4, or turns it into a GIF of 15 frames a second, 960 px wide, looping forever. |
| `image`     | Saves the last animation's settled moment as a 1920 x 1080 PNG and refuses a blank one (`STILL_EMPTY`). |

An `animation` or `image` run with no accepted clip fails phase 6, because a text card is not a picture.

## Which check codes can the console show?

| Raised by                                         | Codes                                                                 |
| ------------------------------------------------- | --------------------------------------------------------------------- |
| Any model call that ended badly                   | `CALL_LOG_MISSING`, `MODEL_CALL_FAILED`, `MODEL_NO_STRUCTURED_OUTPUT`, `RESPONSE_CUT_AT_LIMIT`, `RESPONSE_LOOPED`, `RESPONSE_THINKING_ONLY` |
| Phase 1                                           | `OUTLINE_SCENE_COUNT`, `OUTLINE_DURATION`, `OUTLINE_ROLES`, `OUTLINE_SLIDES`, `OUTLINE_KIND`, `OUTLINE_SLUG`, `OUTLINE_CONTEXT`, `OUTLINE_SOURCE_REF`, `OUTLINE_AGENDA`, `OUTLINE_INTRO`, `OUTLINE_PRESENTER` |
| Phase 2                                           | `SCRIPT_SCENES`, `SCRIPT_ANIMATIONS`, `SCRIPT_ANIMATION_LENGTH`, `SCRIPT_CUE`, `SCRIPT_SCENE_LENGTH`, `SCRIPT_TOTAL_LENGTH`, `SCRIPT_SHORTS_LENGTH`, `SCRIPT_MARKUP`, `SCRIPT_LANGUAGE`, `SCRIPT_DIGITS`, `SCRIPT_INTRO`, `SCRIPT_SPEAKER`, `SCRIPT_FACE`, `SCRIPT_TERM`, `FACT_ISSUE` |
| Phase 3                                           | `TIMING_SCENES`, `TIMING_ANIMATION`, `TIMING_ORDER`, `TIMING_PACE`, `TIMING_SHORTS_LENGTH` |
| Phase 4                                           | `DIRECTION_SCENES`, `DIRECTION_CAST_ID`, `DIRECTION_CAST_LABEL`, `DIRECTION_TEMPLATE`, `DIRECTION_SHOTS`, `DIRECTION_SHOT_CAST`, `DIRECTION_SCENE_CAST`, `DIRECTION_ACTION`, `DIRECTION_ICON`, `DIRECTION_LOOK`, `DIRECTION_MUSIC`, `DIRECTION_LAYOUT` |
| Phase 5, a repair's edits                         | `EDIT_EMPTY`, `EDIT_TARGET_UNKNOWN`, `EDIT_INVALID`                    |
| Phase 5, compile                                  | `SPEC_SCHEMA`, `SPEC_TEMPLATE`, `SHOT_CAST_MISSING`, `DIAGRAM_SYNTAX`, `EVENT_TARGET_UNKNOWN`, `ANIMATION_MISSING`, `LABEL_TOO_LONG`, `TOO_MANY_ITEMS`, `PLOT_RANGE`, `CODE_FORBIDDEN`, `EVENT_TIME` |
| Phase 5, the casting worker refusing a picture    | `CAST_REFUSED`, `PICTURE_NOT_MADE`, `MAKE_WORDS`                       |
| Phase 5, render and look                          | `RENDER_FAILED`, `DURATION_MISMATCH`, `TEXT_OFF_FRAME`, `TEXT_OVERLAP`, `TEXT_OVERFLOW`, `TEXT_TOO_SMALL`, `EFFECTS_OVERLAP`, `FILM_CUT`, `FILM_TOO_SMALL`, `MOTION_CROSSES_TEXT`, `VISUAL_ISSUE` |
| Phase 6, the final critic                         | `CUT_ISSUE`                                                            |
| Phase 6, the finished file                        | `VIDEO_FORMAT`, `AUDIO_TRACK`, `AV_SYNC`, `VIDEO_LENGTH`, `VIDEO_DECODE`, and for an `image` run `STILL_SIZE`, `STILL_EMPTY` |
