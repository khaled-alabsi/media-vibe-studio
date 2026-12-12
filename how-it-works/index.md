# How it works

Media Vibe Studio makes a video in six phases, and you can stop, look, and continue after each one.

A language model decides what to say and what to show, and local programs speak the words,
draw every picture, and join the result. Each phase saves its result for the later phases in the
run folder, which is the output path without its ending.

## Which words does it use?

- **Scene:** one part of the video with one picture and its own narration. A video usually has 4 to 12.
- **Animation:** one or two sentences of a scene's narration, about 40 words at most, spoken and measured on
  its own. A scene has 1 to 6.
- **Cue:** the scriptwriter's short note with each animation, saying what the picture should show while
  the animation is spoken.
- **Cast:** every part the video draws, like a box, a column of a message chart, or a row of cells.
  Each has one id, name, color, and shape for the whole video, and looks the same in every scene.
- **Shot:** the director's plan for one animation, naming the cast members on screen when it ends and
  what changes during it.
- **Event:** one change to the picture at the start of an animation, like `show`, `hide`, `highlight`,
  `cross_out`, `connect`, or `send`, and the template-specific ones such as `append` or `trace`.
  [What a video can show](https://khaled-alabsi.github.io/media-vibe-studio/what-a-video-can-show/) lists the templates.
- **Finding:** one problem a check found, with a code like `TEXT_OFF_FRAME`, a detail, and the fix
  the model is shown. [Phase by phase](https://khaled-alabsi.github.io/media-vibe-studio/phase-by-phase/) lists the codes.

## The six phases

1. **Outline.** The planner chooses the scenes, usually 4 to 12, for the topic or document, each with a goal,
   a picture kind, and a length. Each scene of a document names the numbered paragraphs it
   teaches.
2. **Script.** The scriptwriter writes the narration of every scene in short animations of one or two
   sentences, with a note on what the picture should show during each animation. A critic reads the
   script for wrong facts and unclear steps, and a major issue sends it back once. A creative worker then reads the
   accepted script once and proposes richer ideas: the ones for content and structure go back to the scriptwriter
   for one revision, the ones for design and position go to the director.
3. **Narrate.** Local voices speak every animation. Since a scene lasts exactly as long as its audio,
   this phase decides the timing of the whole video, and a second run speaks only the animations whose
   text changed.
4. **Direct.** The director plans the pictures of the whole video before any scene is drawn.
   It chooses the look (`dark`, `whiteboard`, `chalkboard`, `blueprint`, `neon`, or `arcade`), the sound effects, the music, the parts that appear
   in several scenes, the picture kind of each scene, and the presenter. A casting worker then checks how each part looks and
   replaces a picture a viewer could not name.
5. **Visualize.** Each scene is designed, drawn, and checked in turn. When a check refuses a
   scene, it is repaired and drawn again, up to 6 attempts. A scene that fails all of them
   becomes a plain text card of its narration, and the run goes on.
6. **Assemble.** A final critic looks at every cut between two scenes, at the end of the video, and at the
   middle of the longest scenes, and can send one scene back for a repair. Then FFmpeg joins the clips with the audio, adds the subtitles, and checks the
   finished MP4.

## What each phase leaves for you

The console names every scene that became a text card, and you can open the video after phase 6.
Redo such a scene with `run --item`, as [Fixing a video](https://khaled-alabsi.github.io/media-vibe-studio/fixing-a-video/) shows.

A new video shows the presenter as a still portrait, and the last console line says
`draft: the presenter is a still photo`. Run it again with `--resume --presenter-final` to animate her,
which makes the last phase much slower. When no machine can make her clips, the video comes
out without her, the run ends as not whole, and the last console line says `NOT WHOLE`.
Continue with `--resume` to try again.

## Other kinds of output

The same six phases make the other kinds, which `--kind` chooses. A `silent` video has no voice,
an `animation` is one scene as an MP4 or a looping GIF, and an `image` is one scene saved as a PNG.
Without `--kind`, the ending of `--output` decides, then the words of the topic, then `video`.

## Where to go next

- [Making a video](https://khaled-alabsi.github.io/media-vibe-studio/making-a-video/) shows how to start one.
- [The Studio](https://khaled-alabsi.github.io/media-vibe-studio/studio/) builds the same video in a web page, scene by scene.
- [Fixing a video](https://khaled-alabsi.github.io/media-vibe-studio/fixing-a-video/) shows how to continue or redo part of a run.
- [What a video can show](https://khaled-alabsi.github.io/media-vibe-studio/what-a-video-can-show/) lists the picture kinds the director chooses from.
- [Phase by phase](https://khaled-alabsi.github.io/media-vibe-studio/phase-by-phase/) tells what each phase refuses and measures.
- [Template gallery](https://khaled-alabsi.github.io/media-vibe-studio/templates/) shows every web template.
- [Technology choices](https://khaled-alabsi.github.io/media-vibe-studio/technology/) names the tools, their licenses, and the measurements behind the defaults.
