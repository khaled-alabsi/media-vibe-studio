# Architecture

This page tells how media-vibe-studio is built: the idea behind it, the six phases of a run, and the main folders. The folder
names are the ones of the current source tree and may change when the package is published.

## The idea

A language model writes data only: an outline, the narration, and a description of each scene. Everything the viewer
sees and hears comes from deterministic programs. Local voices speak the narration, Graphviz lays out the diagrams,
Manim and a web renderer draw and animate the scenes, and FFmpeg joins the clips. No image or video model draws the
video itself.

Two rules shape the design:

1. **A scene lasts exactly as long as its measured narration.** Each sentence is spoken first, its audio is measured,
   and the picture is cut to that length. The picture changes only when a sentence starts.
2. **Checks decide from files, not from what the model says.** After each model answer, a validator reads the files
   on disk and returns findings, each with a code, a detail and a fix. The model is shown the fix and tries again.

## The six phases

A run is one command-line process that runs a LangGraph graph. Each phase reads the files the earlier phases wrote and
writes its own, so a run can stop after any phase and continue with `--resume`.

| Phase | Name | What happens | Main file it writes |
|---|---|---|---|
| 1 | Outline | The planner chooses 4 to 12 scenes, each with a goal, a picture kind and a length. | `01_outline.json` |
| 2 | Script | The scriptwriter writes each scene's narration in short animations. A critic checks the facts, and a major problem sends the script back once. A creative worker then proposes richer ideas: those for content and structure go back to the scriptwriter for one revision, those for design and position wait for the director. | `02_script.json`, `02_ideas.json` |
| 3 | Narrate | Local voices speak every animation. The audio is measured, and that decides the video's timing. | `03_timing.json`, `03_audio/` |
| 4 | Direct | The director plans the whole video before any scene is drawn: the look, the cast that appears in several scenes, a template per scene and a shot per animation. A casting worker checks how each picture looks. | `04_direction.json` |
| 5 | Visualize | Each scene is designed, drawn and checked in turn. A refused scene is repaired and drawn again, up to 6 tries. A scene that fails all of them becomes a plain text card. | `05_scenes/` |
| 6 | Assemble | A final critic looks at the cut between scenes. FFmpeg joins the clips with the audio and the subtitles, and the finished file is checked. | `06_report.json`, the MP4 and the `.srt` |

A run also writes `00_input.json` first, which holds what you asked for. The run folder is the output path without
its ending (`output/coffee.mp4` gives `output/coffee/`).

Other kinds of output use the same phases: a silent video has no voice, a scene animation is one scene as an MP4 or a
GIF, and an image is one scene saved as a PNG.

Redoing work: `--item <scene>` runs phase 5 for one scene, `--phase 6` joins the scenes again, and
`render-scene` draws one scene again from its spec file with no model call.

## Workflows: the steps of a video

The six phases above are the **base workflow**, the steps every video starts from. A playbook, a style or a type can
change them, and the program builds one workflow per video from these files:

| File | What it holds |
|---|---|
| `agent-context/steps/<step>/step.json` | One step of the packet: what it does, who runs it (`program`, `worker`, or `tools` for a worker that needs tools such as web search), the graph node that runs it, the `context_map.json` entries of the workers it asks, its tools, the run files it reads and writes, the headings of its part in a level's text, whether a type may add it (`design`), and its settings with their defaults. |
| `agent-context/steps/base.workflow.json` | The base steps in order, the files a run starts with (`request`) and every tool a step may name. |
| `<playbook, style or type>.workflow.json` | Beside the level's `.md`: only the level's changes to its parent's steps (add, remove, replace, move), the settings it changes, and the run files it adds to a step's `reads` (`"reads": {"<step>": [...]}`). |
| `<playbook, style or type>.md` | The level's text: a shared part for every step, and one part per step under the step's heading. |

`mvs workflow --style <style> [--type <type>]` prints the compiled workflow: the base steps, changed by the playbook,
then the style, then the type, each step with its settings and the text it is given. `agent-context/playbooks/README.md`,
part "Workflows", says how a level writes its changes. What each worker is told stays in `context_map.json`; a step
names those entries and adds the levels' text.

`mvs run --style <style> [--type <type>]` (or `--playbook`) builds the run's workflow and keeps it in the run folder as
`00_workflow.json`; a resumed run that names none keeps the one it has. Every worker's system prompt then ends with the
text its step is given (the levels' shared parts and the step's own parts), the same in skill mode and program mode
(`chain_dispatch_service.build_messages`). The Studio's "Draft for me" gives its planner the same compiled text.

A step with no graph node (`node` empty in its `step.json`), such as who-is research, is not run by the program yet:
a run with `--profile harness` lists it in its console as the agent's step before the run, and in program mode the
run is refused at the start, naming the step. In the skill the agent does every step itself, these included. A workflow that changes the order of the program's own steps is
refused the same way, since the graph still runs them in the base order. The who-is playbook does this: its sixteen steps
(timeline research, event ranking, research enhancement, story, scriptwriter, script validation, script quality gate, script
entertainment, words rule check, voice, scene plan, words-against-plan
check, draw sketches, scene designer, the maker's own look, assembly) replace the director's step with the agent's scene plan, so `mvs run`
refuses a who-is video and the skill makes it (`mvs workflow --style who-is-actor`, then `mvs build`). A style adds
a step of its own the same way: the long actor style (`who-is-actor_long_15`) adds the copyright review after the
script validation, in which a separate reviewer judges every part of the words about an existing film, series or book.

## How a scene is made

1. The scene designer's answer is a spec: a template name, its data, and events per animation (`show`, `hide`,
   `highlight` and the template's own).
2. The program compiles the spec into a timeline that places each event at a second inside its animation.
3. A renderer draws the timeline: Manim for 16 templates, a headless Chromium page animated with GSAP for the 42 web
   templates. The renderer is a separate process that gets only the timeline file.
4. The renderer also writes a layout report with the pixel box of every text. A check on these boxes finds text cut by
   the frame, overlapping text and tiny text, with no model call.
5. A vision reviewer can look at one still frame per sentence.
6. If a check refuses the scene, the findings go back to the designer, and the scene is drawn again.

## Main folders

| Folder | What it holds |
|---|---|
| `pyproject.toml`, `main.py` | The package and its `mvs` command; `main.py` starts the same command from a checkout. |
| `requirements.txt` | The program's packages. The models' packages are installed with mvs-sp. |
| `.github/` | What GitHub reads: the tests it runs, the issue forms, and the contributing, conduct and security pages. |
| `src/` | The Python code, in layers (below). |
| `renderer/` | The Manim renderer, one module per template, run as its own process per scene. |
| `renderer_web/` | The web renderer: `templates/` (a page and a contract file per template), `kit/` (shared page code) and the script that records frames with Playwright. |
| `agent-context/` | The text the model is taught: instructions, template catalogue, styles, characters and contracts. It is data, copied into each run folder. |
| `schemas/` | JSON Schemas of every model answer, generated by `mvs export-schemas`. |
| `assets/` | Icons, 3D objects, stickers, props, sounds, presenter faces and pronunciation lists. The fonts, the icon library, the rivers and the photo cut-out are downloaded into `assets/downloaded/` by `mvs fetch-assets` and ignored by git. |
| `tests/` | The offline suite: `run_tests.py`, `cases/`, `support/` (a scripted model) and `model_server/` (a stand-in for mvs-sp). |
| `settings/` | `playbook.*.json`: the default settings, a machine's local file, and named profiles (for example `harness`). `image-models.json` and `skill-mode-setups.json`: the picture models and the skill mode setups to choose from. |
| `studio/` | The web studio: `server/` (a Python server), `web/` (the React page) and `tests/`. |
| `site/` | The documentation website, built from `site/pages/`. |
| `docs/` | Notes for contributors: this file and the container guide. |
| `skill/media-vibe-studio/` | The skill that lets an agent answer the model's requests. |
| `input/`, `output/` | Your documents, and the runs and videos. Their contents stay out of git. |
| `voices/` | The sounds you saved to copy a voice from. They stay out of git. |
| `examples/` | Filled request folders to copy or run. |
| `tasks/` | Working notes of jobs done on the program, which uses nothing from it. |
| `Containerfile`, `compose.yaml` | The container image and how its folders are mounted. Its start fills `assets/downloaded/` with `mvs fetch-assets`. |
| `scripts/` | `setup_environment.py`, the one setup command on macOS, Windows and Linux: the `.venv/`, the program, the Node libraries, the browsers and `mvs fetch-assets`. |
| `scripts/song-videos/` | Draws, checks and uploads the music videos of the song visualizer (the repository mvs-sp) on a second, Windows machine. |
| `scripts/youtube_topic_views.py` | Prints how often the videos YouTube shows for a search, or a channel's Shorts, were viewed, to choose the subjects of a series. |
| `scripts/remote_file.py`, `scripts/read_file_part.py` | Let `scripts/youtube_upload.py` read a video from another machine over SSH (`<ssh host>:<path>`), with no copy on this one. |

## The Python layers

Code in `src/` is split by layer, the highest first in this table. A module imports only its own layer and the ones below
it, and `tests/cases/test_layer_order.py` refuses any other import.

| Layer | Folder | Job |
|---|---|---|
| Command line | `src/cli/` | Reads the command, finds the run folder and the phase range. |
| Graph | `src/graph/` | Says which nodes exist and where execution goes next. One flat node per module, no logic in the assembly. |
| Step | `src/steps/` | The program's part of a video's steps: asks a model worker one thing, or builds what its answer describes and has it judged. |
| Chain | `src/chains/` | Asks the model one structured question and returns the parsed answer or a failure. |
| Prompt | `src/prompts/` | Builds each call's messages from the instruction text on disk. |
| Validator | `src/validators/` | Decides an attempt from files and returns findings. Never calls a model, never writes. |
| Service | `src/services/` | Everything with an effect: model clients, speech, compile, render, probe and assembly. |
| Run state | `src/run_state/` | What one run holds open: its context, the run's record, each attempt's log and the files as they were before an attempt. |
| Utility | `src/utils/` | Pure helpers. |
| Schema | `src/schemas/` | The pydantic contract of each model answer. No input or output. |
| Data | `src/models/` | Data carriers with no functions, and the errors. |
| Agent client | `src/agent_client/` | The attempt budget, an agent's result and its file sandbox. Uses nothing else of the program. |
| Settings | `src/config.py` | The settings and the names every layer shares. |

The Studio's server stands on top of `src/` and imports it. Nothing in `src/` imports it.

Only `src/services/chat_model_service.py` builds a model client. It sets the provider, key, sampling and structured-answer
method for each role from the settings.

## Model hosts and roles

The program has these roles: planner, scriptwriter, critic (facts, pictures and the final cut), creative (richer ideas
for the script and the pictures), director, casting,
storyboarder (the scene designer and repairer), illustrator (writes a picture description) and reviewer (looks at
frames). Each role can use its own model. A model entry in the settings names a provider and a model, such as
`lmstudio:<model name>`. The providers are LM Studio, llama.cpp, any OpenAI-style URL (Ollama too), Gemini,
OpenRouter, and `harness`. The other models are not in this list. They fall into four groups:

1. **Replaceable models, one URL each (`providers.speech`, `providers.transcription`, `providers.image`).** They need a
   large download or a graphics card, and many providers answer the same request, so each is a server named by URL.
   [mvs-sp](https://github.com/khaled-alabsi/mvs-sp) is one such server, a repository of its own; a hosted provider or
   another local server can take its place. It serves only the models its machine has installed, and it also
   offers BEN3's background removal at `/v1/images/background-removal` (the cut-out of a photo asks it first, see
   group 2), 4xNomos8kDAT's photo enlarging at `/v1/images/upscale` and, on a Mac, Molmo 3's pointing at `/v1/images/points`. The one step that calls pointing is the compile of a
   `screen_recording` scene (`mark_pointing_service`, before the contract check): a mark that gives `find` ("the Save
   button") in place of x, y, width and height is located by `providers.pointing.url`, as `mark_pointing_service`'s
   header says. With no URL set, or when the server fails or finds nothing, the scene is refused and the program never
   guesses a place. On a Mac it also offers Unlimited SVG at `/v1/images/svg`, called by the compile of an
   `svg_drawing` scene (`svg_drawing_client_service`, after the picture names are resolved): the picture's drawing in
   named parts comes from `providers.svg_drawing.url` once and is kept in `assets/drawings-made/<picture hash>.svg`.
2. **The cut-out of a photo: the model server's BEN3 first, then a small model inside the program.** Every cut-out the
   program makes through `image_cutout_service.build_cutout` (the `picture` template's, a `photo:` object's and a made
   object's drawn on white) first asks the server
   `providers.background_removal.url` names, which keeps hair and fine edges. With no URL set, or when the server does
   not answer or gives no picture (one warning line says why), U^2-Net `silueta` cuts it out: about 4 MB, on the
   processor through `onnxruntime`, so it sits in the program and in the container image. Its weights are part of
   the base kit (`mvs fetch-assets`); without them and without an answering server a photo stays framed.
   The faces in a photo are found inside the program too (`photo_face_service`): OpenCV's YuNet, 0.2 MB in
   `assets/vision/`. The spotlight tool reads them and never zooms in on a face that already fills the picture.
3. **The presenter, a video model (`providers.presenter`).** It is a video job, "portrait and speech in, a video of
   the face speaking out", in the shape of OpenAI's `/v1/videos` request. It stays a server because it needs a
   graphics card, and it is optional. mvs-sp answers it on such a computer, and
   `providers.presenter.style = "fal"` makes it ask fal.ai's queue instead. The request's `prompt` says what the face
   does (Vidu S3 Avatar reads it: "She sings into the camera ..." makes a singer), and a request with the default
   words gives the talking face a narrated video has.
4. **The music video's models (`providers.video`, `providers.voice_split`).** `POST /v1/videos` also takes a video
   model: Wan 2.1 VACE 1.3B (a shot from a `prompt` and a reference picture of the singer, `input_reference`) and Wan 2.1
   text-to-video 1.3B (a shot from a `prompt`), with `seconds`, `size`, `seed`, `negative_prompt` and, to run a file or
   folder of weights that sits on the server's machine, `model_path`. The server runs a model directly or through a
   harness: both video models run in Wan2GP (`wgp.py --process <settings> --output-dir <folder>`), whose folder is the
   server's setting `videoModels.wan2gpDir`. `POST /v1/audio/separations` splits a song and answers one part of it (its
   voice) as a WAV, made by Demucs `htdemucs` on the processor in the environment `voiceSplit.python` names; the
   background remover's `output=mask` answers the singer's mask. `mvs music-video` is the one command that calls them.

## The music video

`mvs music-video ACTION` holds the tools of the playbook `music-video` and one path through all of them. `beats` reads a
song's beats, loudness and drops (`song_beats_service`, librosa); `split-voice` asks the model server for the voice;
`sing` makes the singer's face sing it (Vidu S3 Avatar through the presenter servers; `--listening` makes her listen
with her mouth closed); `mouth` lays the listening clip over every silence of the voice so her mouth moves only while
she sings (`singer_mouth_service`); `mask` cuts the singer out of a picture as a mask, or out of her clip as a mask clip
the page plays in step with her (`singer_mask_service`, on the background remover); `shot` makes a Wan 2.1 shot; `plan` writes the clip's spec from the beats and the singer's clips
(`music_clip_spec_service`: one scene idea for about each 14 seconds, each on a strong beat, none twice, a drop effect for
each of the loudest jumps); `render` draws the spec (`renderer_web/render_music_clip.mjs`, which opens the music clip page
`renderer_web/music_clip/music_clip.html` in Chromium, seeks every frame and lays the song under it, unchanged) into a
tall 1080 x 1920 clip; `check` draws only the spec's check windows (`music_clip_spec_service.build_check_spec`: 1.5 s
at the start, the middle and the end of every scene and at every drop) one after another, each with its own seconds of
the song, so every scene is seen before the whole clip is drawn; `make` runs beats, the voice split, the mouths, the plan and the render in that order. The page's
scene kinds, the drop effects (lightning, a full-screen breaking glass, fire) and the spec are in
`renderer_web/music_clip/music_clip.contract.json`. The music clip page is not a scene template of the narrated video:
its scenes last as long as the song's parts, not as long as a narration, so it has its own renderer and its own contract.

The providers that answer each kind, with a settings example, are in the settings page of the site.

With the `harness` provider, the run writes each request to a file and waits. An agent outside the program reads it
and sends its answer with `mvs answer`, and the program checks that answer like any model's answer. The skill in
`skill/media-vibe-studio/` does not work this way: there the agent makes the video. It takes the steps from `mvs
workflow`, does each one itself, writes the result into a Studio project, gives the critics to fresh subagents, and
calls `mvs build` to speak, render and join the video. The program never asks the agent anything.

## Speech, pictures and sound

- **Speech:** Chatterbox (English), Piper (German) and Pocket TTS (Turkish). Kokoro can be chosen for English, and so can Kyutai's English Pocket TTS (engine `pocket_en`):
  the narrator voice Jean, or a voice copied from a recording. Each
  animation is spoken on its own and cached by its text, so a second run speaks only the animations that changed.
- **Pictures:** a scene names a picture with a prefix (`icon:`, `object:`, `photo:`, `make:`, `resource:` and others).
  The program looks in its own libraries first, then searches for a photo, then asks an image model. A photo or a
  drawn picture of an object is cut out of its background inside the program, by a small CPU model.
- **Sound:** a looped music track lowered under speech, and quiet sound effects on what the viewer sees happen.
- **Presenter:** a talking face made by a video model that takes her portrait and the narration and answers a clip
  (see "Model hosts and roles"). A new run is a draft with her still portrait, and `--presenter-final` animates her.

## The studio

The studio is a web page and a Python server. You build a video scene by scene: the scenes on the left, the chosen
scene drawn live in the middle, its details on the right. The server reuses the program's compile and check code, so a
scene passes the same checks as in a run. A project can be exported as a request folder, which
`run --request` then makes into a video.

## Where to change what

| Change | Start in |
|---|---|
| A new command | one module in `src/cli/`, one row in the command table in `src/cli/__init__.py` |
| What a model is told | `agent-context/`, then the `contract_coherence` test |
| A new step any workflow can use | a folder in `agent-context/steps/` with its `step.json`, then `python scripts/check_playbooks.py` |
| The steps of one playbook, style or type | its `<name>.workflow.json` beside its `.md`, then `python scripts/check_playbooks.py` |
| A new check | the validator of its phase, with a test that makes it fire |
| A new template | its renderer or page and contract file, its actions, the catalogue text, a test |
| A new settings key | `src/config.py` and `settings/playbook.default.json` |

Change a model answer's schema, its instruction, the catalogue and the validator together, then run
`mvs export-schemas` and the `contract_coherence` test.
