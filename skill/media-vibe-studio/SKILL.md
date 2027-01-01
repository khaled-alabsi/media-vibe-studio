---
name: media-vibe-studio
description: The media-vibe-studio skill (formerly the vibe2video and d2v skill). Makes a narrated video, a video without a voice, one scene's animation, one still picture or a storyboard with this repository's program, with you, the agent running the skill (a harness such as Claude Code), as the one who makes the video. You take the steps from the video's playbook, style and type, do each step yourself with the program's tools (research, a Studio project, the voice, the scene renders, the build), and give the critics to fresh subagents. The program is your tool and never asks you anything. Use when the user asks to make a Media Vibe Studio or d2v video through the skill, to make a storyboard or a design draft of one, to make one step by step together, to continue a Studio project, or to make a video without a local or remote language model.
---

# media-vibe-studio: you make the video, the program is your tool

You make the video. The video's playbook, its style and its type say which steps it takes and what each step does; you
do every step yourself, in order, with the program's tools, and you give the critics to fresh subagents. The program
speaks the voice, renders the scenes, runs its checks and joins the video when you call it. It never asks you a
question and never tells you what to read: you read the files yourself.

## Constitution

**Parent: `AGENTS.md` at the repository root, when present.** It governs this skill. Where this file is silent,
the parent applies; where this file would contradict it, this file is wrong.

- **You are the orchestrator; the program is your tool.** Never start a run that waits for your answers (`mvs run
  --profile harness`, `mvs answer`, `mvs step`): a program that hands you requests decides what you read, and it
  leaves out what it does not know (a style's example). The owner's words: "you are the orchestrator, you are the
  master, not the program."
- **This skill gives guidance; the steps are in the playbook, the style and the type.** The playbook orders the steps,
  the style changes them for its kind of video, and a type changes some of them for its look. Each step is standalone
  and says what it reads, writes and may use. This skill never holds what one step does: when you learn how a step is
  done well, write it in the playbook, style or type it belongs to (`agent-context/playbooks/README.md`, "Keeping the
  definitions true"), never here. The owner's words: "The skill never tells you the step for creating a video. It gives
  you guidance, but the detail of the steps are in the concept and the style and the taste. So you have high level to
  bottom level."
- **Before any video, a draft too, read the constitution whole, then the playbook, the style and the type.** Do it
  before the first action on the video, never from memory of an earlier video. Read the style's template and example
  only at the first step whose own text names them (the planner, in most styles), never before: the research steps
  find the person's facts and take nothing from the template or the example. Every style names its example and its
  template (constitution rule 39); a style that names none is a gap you report to the user before you start. At each
  later step you read again, from the files, only what that step's own text names from the template and the example
  (its part in the playbook, the style or the type says it); a step whose text names nothing takes nothing from them.
  **Why:** an actor video was planned without its style's example, with no film reel and with wide drawings, and the
  owner: "Why then its look nothing like the last video". Then the template and example were read before research, and
  the owner: "The research has nothing to do with the template or the last example".
- **The template says what a video must keep, never how a scene looks; the example shows how good a finished scene is,
  never a layout to copy.** A scene is designed from its own words and pictures, and a template or example scene is
  never copied into a scene whose words call for another picture. **Why:** the owner: "using the template some kind
  disables your ability to design. So I don't want that."
- **Every word of a video you show the user outside the finished video follows the same files.** An agenda, a title or
  a script draft sent in chat is written only after reading the constitution, the playbook, the style, the type, the
  style's feedback register (`agent-context/audits/<style>-feedback.md`, when there is one) and `docs/voice-models.md`,
  and each line is checked against them before it is sent. Every correction the user gives is written, in the turn it
  is given, at the level it belongs to: the playbook, the style, the type, or the step's own instruction.
- **Only the critics are played by a subagent: the reviewer, the fact critic, the picture critic and the final
  critic.** Every other step and worker is you, never a subagent. A step has no critic of its own beyond these. The owner's words: "All are you. All. Never
  sub-agent. Only the critic is subagent." A critic that did not write the work judges it with fresh eyes. Give it the
  work, the files it judges against (the constitution, the playbook, the style, the type, the example, the step's
  critic instruction) and the frames or text to judge, never your own view of the work. Never tell a critic to count a
  fault as minor: when the tool cannot fix it, the scene changes its picture or its tool, and the fault stays as the
  critic named it. **Why:** a coordinator told the reviewer that wide pictures in bands were minor, the style calls them
  a fault, and a whole run of such scenes went to the owner.
- **A step loops until its checks and its critic pass.** You redo the step's work with the critic's findings and ask a
  fresh critic again; the program's checks (`mvs build`, `mvs check-tall`, `scripts/check_playbooks.py`) are run again
  after each change.
- **Look once through the built video yourself before it goes to the user, a draft too, and start no subagent to check
  it.** Cut a still of every second, read each beside the words spoken then, against the constitution, the playbook's and
  style's scene review and the user's remarks, and fix what a viewer would see is wrong. The critics of the earlier steps
  stay: the words before the voice, and each drawing. The owner, of the helper that checked the finished video:
  "Remove this step from flow".
- **A draft never speaks the expensive final voice.** Every English draft speaks VelvetVoice's Jane: a draft you build
  with `mvs build` sets the project's voice to `velvet:jane`, and the Studio's preview drafts in it by default
  (`docs/voice-models.md`, "A draft speaks Velvet's Jane, or Kokoro at the final voice's pace"). A draft in another
  language speaks Kokoro. The final voice is set back, and a copied or cloned voice made, only for the final version,
  after the user's changes.
- **A video is a Studio project, so the user sees and edits it in the Studio.** Its scenes, words, pictures and
  settings are its `project.json` in its own folder straight under the Studio's projects folder, `output/`
  (`output/<name>/`), beside the command-line runs, and the program builds it from there.

## Setup check

The program speaks and draws through mvs-sp, the model server, which holds the models: one voice model for every
language (Chatterbox Multilingual, 3.21 GB) with the small English voice it copies (Kokoro, 0.12 GB), and one picture
model (FLUX.2 klein 4B, 5.48 GB; SDXS-512, 1.77 GB, on a card of 6 GB). Run the wizard from the repository root; it lists
six setups with each one's download size and graphics memory, asks which one, fetches the program's own files (0.25 GB)
and prints the `mvs-sp setup-model-server` command that installs that setup's models. Run that command where mvs-sp is
installed. A user who has not chosen is asked, never given the standard one, because it is 33.72 GB:

```bash
mvs setup-skill-mode              # asks which setup; --setup standard --yes skips the questions
```

mvs-sp is a program of its own (https://github.com/khaled-alabsi/mvs-sp, `mvs-sp serve-models`, port 8791). A build needs its address
in `providers.*` of the settings it reads (the Studio's build sets it by itself), and `ffmpeg` on the `PATH`. The
settings files win over a `PB_PROVIDERS__SPEECH__URL` variable, so a variable counts only for a key no settings file
sets: when this machine's `settings/playbook.local.json` names another address (one only a container answers), build
with a profile of your own in `settings/` that names the address you reach, kept out of git as
`playbook.<name>.local.json` or a name the
`.gitignore` lists.

Before a build, read the free memory for the models it loads (the voice, the picture model): `top -l 1 -n 0 | grep
PhysMem` on macOS, `free -h` on Linux, `nvidia-smi` for an NVIDIA card. Build only when they fit.

## Workflow

1. **Find the video's playbook, style and type.** The user names a style, or the subject is what a style's `Fits:`
   line names (`agent-context/styles/`); a style names its playbook on its `Playbook:` line and its types on its
   `Types:` line. `agent-context/playbooks/README.md` says how the three levels fit together.
2. **Print the video's steps**, from the repository root:

   ```bash
   mvs workflow --style <style> [--type <type>]
   ```

   It prints every step in order: what it does, who does it (`tools`, `worker`, `program`), the workers it has, the
   tools it may use, what it reads and writes, and the text each level gives it (`shared` for every step, `parts` for
   this step). This is your plan. Read it whole before the first step.
3. **Read the files of step 1 of the Constitution**: the constitution, the playbook, the style and the type, each to
   its last line. The style's example and template are read at the first step that names them, after the research.
   Each step's own text says what to take from the template and the example: in general the planner takes the template's scene list and the parts the style
   says must stay, the scriptwriter takes the example's words for tone and length, the steps that choose a scene's
   tool and build it take the example's scenes for tools and the shape of their data, and the scene review takes the
   example's look as the quality bar. The style's own parts give the details.
4. **Start the video's Studio project as a copy of the style's template** (`agent-context/styles/examples/<style>/template/`,
   or the type's own template, `agent-context/styles/examples/<style>/types/<type>/template/`, when the type has one)
   in `output/<name>/`, its `folder` and `name` set to the new video. The copy is the project's shell
   (its folder, its `media/` and its placeholder scenes): the planner decides which template scenes stay, and every
   scene the plan does not use is deleted from the project. A style without a template is
   started from its example's `project.json` with its words and pictures cleared, and the missing template is reported.
5. **Do each step, in the order the workflow prints, until its checks and its critic pass.**
   - **Read the step's text**: its `shared` and `parts` from the workflow, and the instruction of each worker it names
     (`agent-context/instructions/<worker>.md`; `agent-context/context_map.json` names the files each worker is given).
   - **A `tools` step** is yours with the tools it names (a web search, an image search, writing files): write what it
     `writes` where the playbook says.
   - **A `worker` step** is yours, except its critic workers (`fact-check`, `picture-critique`, `review`,
     `final-review`), which go to a fresh subagent. Write the step's result into the Studio project: its `playbook`
     and its `videoStyle` (the style's name, so the build checks the parts every video of that style keeps) and its
     `videoType` (the type's name, when the video has one, so the type's settings count in the build too), the scenes
     and their order, each scene's `context` (what the viewer already knows when it starts, and the earlier scene it follows
     from; the build refuses a project with `playbook` set and a scene without it, constitution rule 43), each scene's tool (`template`) and its `data`, each animation's `words`, `mood` and `events`, and the
     pictures in `media/` with their credits in `pictures` (an opening portrait that one finished video shows already also
     has its reason in `planned_second_use`, constitution rule 28). Each tool's data and actions are in the template catalogue
     (`agent-context/contracts/web-template-catalogue.md`, `agent-context/contracts/template-catalogue.md`; the index
     is `agent-context/base/tool-index.md`).
   - **Keep each step's result in `output/<name>/flow/<step>.md`** when the workflow sets `step_files_kept` (every
     style of the playbook `who-is` does). `mvs build` refuses the voice while a step before it has no file, or while
     `flow/words-rule-check.md` does not end on "Rules broken: 0", while `flow/script-quality-gate.md` does not end on "Script
     faults: 0" and on `## Last hearing`, a `yes` row for each line the project speaks, word for word, or while
     `flow/script-entertainment.md` lacks one of its three improvements and two critics, and refuses the drawing while the scene plan or its check has
     none. A new version of a finished video (another voice, another speed) needs none: write that video's file, seen from
     the project's folder, into `flow/version-of.md` (`full/video-3.mp4`). Its voice (`--voice-only`) may be made as soon as that
     video's narration is spoken; its drawing waits for the finished file.
   - **Write the recording search down** when the workflow sets `person_recording_played` (every style about a person does). Search a film of
     the person before the photos, and give a found one a sentence of the story it shows:
     `flow/research-enhancement.md` holds `Recording of the person: media/<file>`, and the file is in the video, or
     `Recording of the person: none, searched <places and words>`.
   - **Count the script before anybody reads it:** `mvs check-script <script.md>` names a missing thread, peak, choice, turn
     or open line, each line with no source, a link that is not in the line before, a `cause` link with no spoken reason
     after `because:`, a sentence over 15 words, two lines in a row that open on a time, three `goes_on` links in a row, a scene
     that opens with a `goes_on` link, a contrast no word says, more than 12 events in a Short, a script too long, and a sentence another finished video of
     the same person already says. A script whose story goes on in another part says `NEXT PART: <number>` under
     its `THREAD:`.
   - **A `program` step** is the program's tool, called by you: the voice and the scenes are made and the video joined
     by the build below.
6. **Read the words as a viewer first.** Before every build, run `mvs check-story
   output/<name>/project.json --model <a model on your language host>` (or "Read as a viewer" in the
   Make menu). It lists each sentence nothing before it leads to, a flat welcome, no one to follow and scenes of
   numbers; change the words of every major fault and run it again until it exits 0. It keeps its reading beside the
   project (`story-check.json`), marked with the words it read. Its faults of the whole video (a flat opening, no
   thread) change from reading to reading.
   **Build the video**, in the background, from the repository root:

   ```bash
   mvs build --project output/<name>/project.json --profile studio-full \
     --output output/<name>/full/video-N.mp4
   ```

   It speaks every animation, checks each spoken line, renders every scene, runs the code checks and joins the video;
   it calls no language model. `--voice-only` stops after the voice. Read its log for each scene's line and the last
   line naming the file. A tall video is checked with `mvs check-tall <file>`.
7. **Judge it, fix it, judge it again**: the three critic rounds of the Constitution, each on full-size frames of
   every scene. Fix a fault in the project and build again: the build reuses every scene that did not change.
   When your language host has a model that reads pictures, let it look first: `mvs check-pictures
   output/<name>/full/video-N --scene <number> --reader-model <the model that reads pictures> --model
   <a model that judges>` cuts the picture on screen as each sentence of that scene ends, has the first model say what
   it shows and the second judge whether it belongs to its sentence, a picture held over three sentences or shown
   again. Look yourself at every picture it names before you change it; it is a first reader, never the judge.
8. **Send it to the user**, and take the user's changes the same way: change the project, build, judge, send.
9. **The lessons.** Every fault the video showed is a gap in the playbook, the style, the type, a step's instruction, a
   check or a tool. Write each fix where it belongs before the next video starts, so the next video comes out right
   without it being fixed by hand.

**Step by step with the user.** When the user wants to make the video together ("step by step", "draft the content
first"), show the result of each step before you start the next, take the user's changes, and go on only on the
user's word.

## Techniques

Ways of working that gave good results before, of any kind. Each is a hint, never a default or the only way: use one
when the request's playbook, style and needs call for it, mix it with others, or leave it out. When you find a new
technique that worked, add it under the part of its kind (planning, characters, design), or start a new part.

### Planning techniques

#### A storyboard: the whole video as one picture, before anything costly is made

**Trigger:** the user asks for a storyboard, a design draft, a quick draft to see the scenes, or "what will the video
look like" before it is made.

**Do:**
1. Plan the video in the style and type the user names, and write the plan as a storyboard JSON file: the cast (each
   a face of `assets/presenters/`), then one frame per shot with its seconds, its layout (always `small`: the face
   stays in its round window), its move, who speaks and the two or three words they say, and for a board its words
   (bright `live` ones are written in that shot) and its pictures still to be made (a dashed box with one word).
2. Serve the repository (`python3 -m http.server 8767 --bind 127.0.0.1` from its root) and draw the plan's frames as
   one picture with a small web page of your own, saved by a browser screenshot to `temp/storyboard/<name>.png`. It
   takes about 2 s and no model.
3. Look at the picture yourself (a cut line, a face missing, a board too empty), fix the plan, draw again, then show
   it. Keep the words on it few: the user wants a picture to look at, not text to read.
4. Change the plan as the user says and draw again; make the real video only after the user approves the storyboard.

**Never:** load an image model, a voice or an avatar for a storyboard, or send a text draft in its place.

### Character techniques

#### Making a signature character

When the user asks for a new talking character or avatar ("a smart donkey", "an anime teacher"), read
`references/signature-characters.md`: tips on the picture prompt that the talking-head model can animate, the image
model, a voice with feelings, a quick speaking test, and how to add the character to the program's presenters.

### Design techniques

#### Choose the pictures of a who-is video: the person, not a stand-in thing

In a video about a person, most frames show that person. A photo of a generic thing (an empty bed, empty theatre seats,
a street with nobody) teaches the viewer nothing about him and reads as filler, so it does not go in: use his photo, or a
drawing of the one thing the story names, and look at every photo at the size the video shows it before you plan it. The
rule of the choice is in the playbook `agent-context/playbooks/who-is.md`, part Scene plan; the checker is in
`agent-context/instructions/picture_check.md`; the style's own examples are in `agent-context/styles/who-is-actor.md`.
A picture a model draws is judged the same way: a drawn figure in a gown is a stand-in too, and the sentence goes when no
picture of the real thing exists.

#### Count the photos by shoot before you plan a single frame

Pictures of one shoot (one photographer, one day, the same clothes and background) are one photo, and a video may use it
twice at most. So before the scene plan, group the free photos by shoot and write how many frames each shoot can give.
Take out first the photos the style's fixed designs need (the speaker's large photo on a quote card); the build refuses a
bare quote in a style that asks for the photo. What the budget cannot cover is the person's real places (the base his show was filmed at, the hall he stood in) or one
of his role drawings - never a third photo of the same shoot, and never a stand-in of a type of place. The build refuses
a shoot used three times, and each refusal costs a whole rebuild.

#### Pick a technique for one photo that stays while the voice keeps talking

When the technique is the spotlight on a face, the light is not the box you write: the tool takes the face the program
finds and lights it whole, from the hairline to the chin. Look at a frame of every face light at full size before the
film goes out; the owner refused a light that sat on the forehead and the nose.

When a scene holds one photo (a portrait of the person, a place, a thing) for more words than the photo can say, you
design it as the scene designer does: read the card "One photo that stays while the voice keeps talking" in
`agent-context/base/motion-recipes.md`, the scene designer step's recipe page, and pick one of its techniques (the
spotlight, the face tour, the memorial, the depth pop), a different one for the next such scene. Never the brush and
never a newspaper clipping: an agent's build refuses both. When you build a new technique as a tool, add it to that card, never here.

#### Draw a design simply as a web page, then let a picture model refine it

When the user wants a designed picture (a logo, a channel banner, a title card, an object a scene needs), you can
first draw it yourself as a small web page with SVG shapes, saved by a browser screenshot. It takes seconds and no
model, every shape, colour and word sits exactly where you put it, and the SVG stays editable later in Inkscape,
Figma or Illustrator.

When the user wants more than flat shapes (realistic, 3D, engraved metal, a painted look), give that screenshot to a
picture model that takes a reference picture (`canTakeReferencePicture` in `image-models.json`, such as FLUX.2 klein)
through the model server's `POST /v1/images/edits`, one picture at a time, with words that name the look wanted and
the layout to keep. A video's list of drawings of a real person (the picture protocol, `agent-context/base/
picture-protocol.md`) is drawn with `mvs draw <list.json>`: each picture from its words, its look sentence and the
person's photo (a drawing with no person in it names no photo), its seconds printed as it lands, and the model server started first when nobody answers. Judge each
drawing the moment it lands with every check its critics make, and send it to them only when it passes. A failing
picture gets at most 6 tries, each scored by its critics from 0 to 10; when all 6 fail, the try with the best score
goes in, with every try's score and the line naming who chose it written into its review, and never one with a face,
letters or wrong people (the protocol's parts 6 and 7). A drawing shown
only in a sketch strip of the negative look goes to no critic: you look at it and put it in, and the build passes it
with no review (constitution rule 42). The model keeps the composition and redraws the surface. Look at each result before you show it.
A model draws text poorly, so put a name or a tagline on the model's picture afterwards, in the web page, rather than
asking the model to write it.

Use it when a clear layout matters and a plain description would leave the model guessing. Skip it when the user
wants a photo of a real place or person, or a free picture with no layout to keep.

#### Draw by code a picture with no real person in it

When you have the Code2Image Master skill (https://github.com/Correr-Zhou/code2image-master), draw a video's picture
that holds no real person of the video (a thing, a place, a moment told by its things) by code in one of its named
styles, as the picture protocol's part 4 says: no model server, and every line can be changed and drawn again. Read
that skill's `SKILL.md` before the first drawing, pick one style for the whole video (`node scripts/c2i.mjs styles
show <id>`), and draw at the frame's size. A real person of the video still goes to the picture model with their photo.
The drawing gets the same review in the project as a model's drawing, with a credit that starts "Illustration made by
code with Code2Image Master, style <id>".

A style can have several designs, each a type of its own. When its file says so, choose the design of a new video by the theme
of its story, before the scene plan: `mvs pick-design <style>` lists each design with its atmosphere, the themes it fits and the
stories it is not for. Take the one that fits, or the one the user names, with `mvs pick-design <style> --project
<project.json> --design <name> --why "<what of the story it fits>"`: it writes both into the project, and prints the type's
file to read and the template to start from. The build refuses a new video with no design or no reason.

A style or a type can give its videos several looks for their drawings. Run `mvs pick-drawing-look <project.json>` before
the first drawing: it draws one at random, keeps it in the project and prints the sentence that opens every prompt. In
the looks `pencil` and `watercolour`, draw each picture flat by code (natural colours, thin outlines, hard edges), then
paint them with `mvs paint-drawings <pictures> --look <name> --out <folder>`, which needs no model and no other skill.

#### Cut out the background, then redraw the picture as SVG

When a picture needs a see-through background (a logo to lay on any colour, a thing to place in a scene), send it to
the model server's background removal (`POST /v1/images/background-removal`, BEN3): a cut-out PNG comes back in
seconds, with clean edges. When the user wants the picture as an editable drawing, send that cut-out on to the SVG
model (`POST /v1/images/svg`, Unlimited SVG), which redraws it in named parts in a few minutes.

These steps chain with the one above into one pipeline: a web page drawn by hand, a picture model that refines it,
the cut-out, then the SVG. Take only the steps the request needs. Look at each result on a checkered background,
where a see-through part shows. The SVG model keeps big shapes (rings, buildings) and loses fine detail (thin lines,
map coastlines), and it can put a white square behind the drawing, which you delete from the SVG when the picture
must stay see-through.

### Music video techniques

#### Make a music video from a song with `mvs music-video`

Before you write a song's lyrics or prompt, read the song blueprint of its kind to its last line
(`agent-context/blueprints/`, listed in its `README.md`) and make the song by it.

A music video in which nobody sings on the screen (playbook `music-video`, styles `sport-film`, `fractal-dive`, `dancing-music`,
`dream-dance` and `3d-world`) is drawn by the song visualizer: print its steps with `mvs workflow --style <style>` and follow them one after the other. The rest of this part is for
the styles with a singer.

A music video with a singer (styles `avatar-singer`, `video-model-clip` and `techno`) is carried by animated design, and a
video model makes only short scenes cut into it, never the whole clip. It is made by one command with an action for
each tool, from the repository root. Each tool is also a call of the model server, so a client that is not the command can
ask for the same work:

| Action | What it does | The server's call it uses |
| --- | --- | --- |
| `beats --song S --output beats.json` | the song's beats, strong beats, loudness and the drops with an effect each | none, librosa |
| `split-voice --song S --output voice.wav` | the song's voice alone, the part a singing face is made from | `POST /v1/audio/separations` (Demucs) |
| `sing --face F --voice voice.wav --output sing.mp4` | her face sings the voice; `--listening` makes her listen with her mouth closed | `POST /v1/videos`, model `vidu-s3-avatar` |
| `mouth --singing sing.mp4 --listening-clip listen.mp4 --voice voice.wav --score song.abc --output closed.mp4` | her mouth closes wherever the voice is silent, and with `--score` (the song's ABC score, ACE Music's `--abc`) wherever the score's voice rests 1.5 s or more, since the split voice can stay loud where no words are sung | none |
| `mask --clip her.mp4 --output mask.mp4` | a mask clip that follows the singer through her own clip, about 5 masks a second grown 4 px, played in step with her; use it for every half and full body clip (`mask --picture F --output mask.png` makes a still mask grown 18 px, whose margin shows her clip's backdrop as a ring); refused without BEN3, since silueta cuts her dark clothes away | `POST /v1/images/background-removal` (BEN3) only |
| `shot --prompt "..." [--face F] --output shot.mp4` | a shot from words, and for `wan2.1-vace-1.3b` her picture | `POST /v1/videos`, model `wan2.1-vace-1.3b` or `wan2.1-t2v-1.3b` |
| `join --song S --shots a.mp4 b.mp4 --output clip.mp4` | the shots joined, cut on the strong beats, under the song | none |
| `plan --song S --faces a.mp4 b.mp4 --output spec.json` | a clip spec: a scene idea for each part of the song, each on a strong beat, a drop effect for each drop | none |
| `render --spec spec.json --output clip.mp4` | every frame of the music clip page, tall, or wide with the spec's `resolution` [1920, 1080], with the song under it unchanged | none |
| `check --spec spec.json --output check.mp4` | before the whole clip: 1.5 s at the start, the middle and the end of every scene and at every drop, one after another with their own sound, and `check-windows.json` saying what each stretch shows; render the whole clip only after the check passes | none |
| `make --song S --faces a.mp4 --listening-clip listen.mp4 --score S.abc --output clip.mp4` | beats, the voice split, the mouths closed (by the score too), the spec and the render in one go | the split |

The scene kinds of the page (the bottle scenes, `space` with her face flying among stars, the neon city's scenes with no bottle
for a face, a half body or a full body clip; a half or full body clip takes a `mask` clip made from itself; `shot` fills the frame with a short video model shot) and the drop effects (lightning, a
full-screen breaking glass, fire) are in `renderer_web/music_clip/music_clip.contract.json`; the style says which to use. Read
the model's licence before the clip is published: Vidu S3 Avatar's bans any use in the European Union, the United Kingdom, the
United States and South Korea without a written authorization, and `sing` prints it every time. The server needs Wan2GP,
Demucs and the models installed (`docs/container.md`); a model it lacks answers HTTP 503 naming `mvs-sp setup-model-server`.

### Publishing techniques

#### Publish a finished video on YouTube or TikTok

When the user asks to upload a video, or asks when to publish it, read the platform's file first:
`references/publish-on-youtube.md` or `references/publish-on-tiktok.md`. Each one holds the best hours, what brings
views, the platform's limits, its rules on AI and on logos, and the script that uploads.

## Edge cases

- **A build stopped part-way**: run `mvs build` again; the spoken lines and the scenes already drawn are taken from
  the project's cache, not made again.
- **One scene to change**: change that scene in `project.json` and build again; every other scene is reused.
- **A step you cannot do well** (a subject you do not know): say so to the user rather than write invented facts; the
  narration is spoken as true.
