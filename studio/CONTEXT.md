# Media Vibe Studio: context

## What it is

Media Vibe Studio (MVS) is a web page for building a d2v video scene by scene, laid out like PowerPoint: the scenes on
the left, the chosen scene shown live in the middle, its details on the right. The owner takes the planner's and the
director's place: he chooses each scene's tool, its content, its words, its actions and its avatar. d2v stays the
engine: it checks every scene with the checks a video's scenes pass, and it draws each scene with its own template
pages. The parts still to come (the three ways to make the video, the picture and face maker)
are not built yet; what is built is listed in `FEATURES.md`.

## How it runs

One Python process, `server/studio_server.py`, started with the repository's `.venv` after the page is built:

```bash
npm run build:studio                                       # makes studio/web/dist/, the page the server serves
.venv/bin/python studio/server/studio_server.py            # http://<this Mac>:8790/, the phone on the same network too
.venv/bin/python studio/server/studio_server.py --host 127.0.0.1 --port 0 --projects-dir <folder> --users-file <json>
.venv/bin/python studio/server/studio_server.py --base-path /mac/vibe-studio   # behind a proxy that keeps the prefix
```

Without `--users-file` the only user is `admin` with the password `admin`, the owner's placeholder until accounts are
built; a users file is `{"name": "password"}`. The server refuses to start when `studio/web/dist/index.html` is missing.

The voices come from a model server (the program runs no model itself). When the settings name none
(`providers.speech.url`) but the folder of the model server mvs-sp (`modelServer.directory`), the studio starts
`mvs-sp serve-models` on port 8791 beside itself, sends its voices there and stops it when it ends
(`voice_server_service.py`; log `<projects-dir>/voice-server.log`). A program already listening on 8791 is taken for
a voice server started by hand. Its first line says which of these it chose; with neither, the fast preview cannot
speak.

Every setting can also come from an environment variable, and the flag wins over the variable: `MVS_HOST` (default
`0.0.0.0`), `MVS_PORT` (8790), `MVS_PROJECTS_DIR` (`output` under the repository), `MVS_SAMPLES_DIR`
(`studio/samples` under the repository), `MVS_USERS_FILE` (none) and `MVS_BASE_PATH` (`/`). No setting names a path of one machine, so a container needs only the environment and
two mounted folders (the projects and the users file).

The base path is the address the studio lives under at a reverse proxy, such as `https://example.com/mac/vibe-studio/`.
With `--base-path /mac/vibe-studio` the server answers only below that prefix: the bare root is a 404, the bare prefix
redirects to its slash form so the page's relative addresses resolve below it, and the login cookie is set for
`Path=/mac/vibe-studio/` and cleared on the same path. With the default `/` the cookie path is `/`, or the
`X-Forwarded-Prefix` header's value when a proxy that strips the prefix sends one. The built page writes every address
relative to itself (`base: "./"` in Vite, `api/...` for the API, `media-vibe-studio/renderer_web/...` for the live view's frame), so it
works under any prefix whether the proxy keeps or strips it; only the file paths d2v puts in a scene's timeline start
with a slash, and `web/src/base_path.js` puts the page's own base path (read from its address) in front of them
before the template page loads the scene.

It listens on every address by default, so the owner's phone on the home network opens the same page. It imports d2v's
code once at start (about 37 s on a busy Mac), then answers at once. It prints `Media Vibe Studio on http://...` when
it is ready; the browser tests wait for that line. Each request runs in its own thread, and up to 128 connections
wait to be taken: the page and a tool page ask for dozens of files at the same moment, and the standard 5 reset the
rest.

## The parts

The server (`server/`, Python, standard library only, plus d2v's own packages):

- `studio_server.py` serves the page, the libraries it loads, d2v's template pages and pictures, and the API.
- `project_store.py` makes, lists, reads, saves and shares projects, and refuses a user who is neither a project's
  owner nor shared on it.
- `sample_store.py` keeps a finished project as a sample, lists the samples and makes a user's own project from one (see
  "The samples").
- `video_template_store.py` lists the templates the video styles and their tastes bring and makes a user's own project
  from one (see "The templates of the video styles").
- `user_store.py` holds the users and passwords, checks a login and signs the session cookie (`mvs_session`, the user's
  name and an HMAC of it). The signing key is made once and kept in `<projects folder>/.session-key`, so a session
  stays valid across server restarts with no list of sessions; the browser keeps the cookie for 30 days.
- `template_catalogue_service.py` reads every web template's contract file into the tools the page offers.
- `known_names_service.py` reads the names the map's boxes take (its countries, its rivers, the things that can travel a route)
  from the files the map's page draws from; the catalogue gives them to the page as `knownNames` once, at the server's start.
- The program's `src/services/transcription_service.py` writes down the sound push to talk recorded: it sends the recording to the transcription
  model server (`providers.transcription.url`) and gives back one line of text; with no URL it refuses by the setting's
  name. The server side of it (`transcribe_audio_here`, run by `mvs-sp serve-models`) decodes the sound with PyAV to mono
  16 kHz numbers and has faster-whisper's Whisper small (or the size `MVS_WHISPER_MODEL` names) turn it into the text.
  `transcribe_words` and `transcribe_words_here` give the same with word times, the verbose JSON `{text, language, duration,
  words: [{word, start, end}], segments}`, for a recording of up to 256 MB (push to talk keeps 20 MB): the model server answers
  it to a request with `timestamp_granularities[]=word` and gives the plain `{text}` to every other request.
- `recording_import_job_service.py` takes the owner's game recording into a project in the background (one job for each
  project, kept by folder name): d2v's `recording_import_service` finds the recorder's three files, finds where the picture stops
  being the game, cuts all three there, and has `transcribe_words` write the voice track down; the picture, the game sound,
  the voice track and `words.json` go into the project's `media/` folder, made apart and moved in at the end.
- `scene_preview_service.py` turns one scene into the timeline and colours a template page needs, with d2v's
  `timeline_compile_service.compile_timeline`, `event_timing.place_event_starts` and `theme`.
- `maker_service.py` makes what the details panel asks for: words from an OpenAI-compatible chat host, the voice with
  Kokoro (made by the speech model server, English only, the face's own voice), a picture and a face from an
  OpenAI-compatible images host (`POST <url>/images/generations`, base64 answer); each as a file in the project's
  `media/` folder. The hosts come from `MVS_LM_URL` (else d2v's `lmstudioBaseUrl`), `MVS_LM_MODEL`, `MVS_LM_API_KEY`,
  `MVS_PICTURE_URL`, `MVS_PICTURE_MODEL`, `MVS_PICTURE_API_KEY` and `MVS_HOST_TIMEOUT_S` (`MVS_CRITIC_MODEL` and
  `MVS_PICTURE_READER_MODEL` name the models on the language host that read a project's words as a viewer and that
  read a built video's pictures); a host that is not set or does
  not answer is a `StudioHostError`, shown to the owner as a plain line. The studio calls no model on its own: only a
  button press does.
- `picture_tools_service.py` answers two questions about a kept picture of the project: `cut_out_picture` has the program's
  `image_cutout_service.build_cutout` cut the picture's subject out (BEN3 on `providers.background_removal.url`, else the
  program's silueta model) and keeps the result as a new `picture-<hash>.png` of the project; `find_points` asks the pointing
  model (`providers.pointing.url`, `POST /v1/images/points`, the sentence "Point to <words>.") and gives back every point it
  answers, at most 4, as shares of the picture. Neither is called until a button is pressed.
- `voice_library_service.py` lists the speech models the Voice tab offers beside Kokoro (`SPEECH_MODELS`: Chatterbox,
  VelvetVoice, ZONOS3-Mini, each with `copiesVoices` and `describesVoices`) and their stock voices (from
  `assets/voices/stock-voices.json`), and passes sounds to the voice server: `save_sound` posts an uploaded sound to its
  `POST /v1/voices`, and `describe_voice` posts a name and a sentence with no file, which makes VelvetVoice build a new voice
  on the voice server (about 2 minutes) and keep it with the saved sounds. `describe_voice_with_sample` then has
  `maker_service.make_voice` speak one fixed sentence in the new voice (`velvet:clone:<name>`) into the project's `media/`,
  so the page plays it once; a sample that cannot be spoken leaves the voice made and says why in `sampleProblem`. A voice
  server with no VelvetVoice installed answers 503, which the studio words as "VelvetVoice is not installed on the voice server".
  `save_voice_from_recording` copies a voice from a long recording of one person: it reads the file at `recording_path` on the
  studio's computer, or an upload (up to `MAX_RECORDING_BYTES`, 300 MB), has the program's `voice_sample_service` pick the
  cleanest 10 seconds (or `target_seconds`) of its speech, and passes that one-channel WAV to `save_sound`, so the voice
  server receives about 1 MB and never the recording; the recording's own refusals (not there, not sound, no speech, under 3
  seconds of speech) reach the page as 400 with the program's plain sentence.
- `export_service.py` (way A) writes a project as the request folder `mvs run --request` and the media-vibe-studio skill
  read, under `<project>/request/`: `request.md` (a section per worker, the owner's words, moods, tools, content,
  actions, looks and avatars in them), `studio-project.json` (the whole project; `project.json` is the name d2v reads as
  a step-by-step project) and `resources/`; it also builds the zip.
- `preview_video_service.py` and `preview_clip.mjs` (way B) make the fast preview in a background thread, one at a time:
  Kokoro speaks every animation (the language's own d2v voice for German and Turkish; a project whose narrator voice
  is an expensive one with a measured pace, such as the owner's copied voice `chatterbox-copy`, is drafted in its Kokoro
  stand-in at the speed that makes it last as long as the final voice, so the draft and the full video are the same length;
  the paces are in `assets/voices/draft-paces.json`, written by the program after the first full video in a new voice;
  the dialog's "Draft voice" choice (`draftVoice` in the start request: `kokoro`, the default, or `velvet`, English projects
  only, else 400) lets VelvetVoice speak the narrator instead, at its own pace with no stand-in pace: in the project's own
  VelvetVoice voice, or in the first of its voices (Alba) when the project uses another; the other people an animation names
  stay in Kokoro. With Kokoro chosen, a project whose voice is a VelvetVoice voice is drafted in Kokoro's usual voice at normal pace;
  a project's `personality` (a file of `assets/voice-personalities/`, or `custom`, which a project that never chose also is)
  decides the moods: with a personality the preview gives each animation without `moodByHand` the mood of its kind of line by
  rule (`mood_director_service.choose_project_moods_by_rule`, no model call), speaks it with that personality's settings and
  speed, and ignores mood tags in the words; with `custom` each tag starts a part spoken in its own mood. A tag is never read
  out, never counted in an animation's seconds (`animation_timing_service.count_words`, `project_model.estimateAnimationSeconds`)
  and never sent to `make_voice`),
  each animation's start and end are measured from the sound, d2v compiles each scene's timeline at the video's real size with those times
  (`scene_preview_service.compile_scene_timeline`), a Chromium lays the tool's page out at that size and screenshots it
  at half the width and height (device scale factor 0.5) and 15 frames a second, two scenes at a time, and FFmpeg joins
  the silent clips and puts the voice under them. Sentences and clips are cached under `<project>/preview/cache/` by
  their content; the video is `<project>/preview/preview.mp4`. The job's state (phase, done of total, message, then the
  seconds of work per second of video) is kept in memory per project and read by the page once a second.
- `full_video_service.py` (way C) makes the full video with the presenter's face talking: it runs d2v's own build as a child
  process (`mvs build --project <project.json> --output <project>/full/video-N.mp4 --talking --profile studio-full`)
  in a background thread, one at a time, and reads how far it is from the lines the build prints (the scene being drawn,
  the face being made and on which machine, the joining). The build speaks every animation with Kokoro, draws each scene at the
  video's full size, makes the talking clip of each scene whose avatar is not none on the first machine that answers (FlashHead-Lite, about
  20 s of work per second of video on a 4 GB NVIDIA card or an Apple Silicon Mac; each computer names its machines in
  `playbook.studio-full.local.json`, which git ignores, and a machine that does not answer is skipped for the rest of the build) and
  lays it in the corner, shape and size the project chose. A face that cannot be made fails the build with the machines'
  reasons and no video is assembled; the job then fails with that reason in plain words and the next build goes on in the
  same run folder. The talking clips made are copied into `<project>/full/cache/` and put into the next build's run folder
  first, so a face whose voice did not change is not made again. The job's state is kept in memory per project and read by
  the page every 2 s. The build runs in its own process group, so the owner's Stop ends it and every program it started
  (FFmpeg, the browser, ssh) with a termination signal, then a kill after 5 s for what stays; the job then reads
  `stopped` ("Stopped"), a job still waiting for the video before it is `stopped` at once, and the next build chooses the
  same run folder again and goes on from what was drawn and made. `MVS_FULL_BUILD_SCRIPT` names a script run in place of
  d2v's build, for the studio's own tests.
- `process_group_service.py` ends a child program and everything it started: a termination signal to its process group at
  once and a kill after a grace time (`taskkill` on Windows). The full video's Stop and the music video's Stop both use it.
- The music video place has four server parts and no model of its own; each tool of it is the program's `mvs music-video
  ACTION` run as a child process in its own process group.
  `music_video_workspace_service.py` keeps a music video as a folder `<projects folder>/.music-videos/<folder>/` (hidden
  from the project list) with `workspace.json` (name, owner, the list of files with their kind, what made each and what it was
  made from) and `files/`; only its owner reads it. Uploads are raw request bodies of up to 120 MB, accepted by kind (song,
  picture, voice, singing clip, listening clip, shot) and by file ending, and never overwrite a file.
  `music_video_job_service.py` checks each tool's request against the registered files (a wrong kind or a missing file is
  refused in a plain sentence), names the output files by number (`beats-1.json`, `singing-1.mp4`, `clip-1.mp4`), runs the
  command, and keeps each job `{id, action, title, status running | done | failed | stopped, message, done, total,
  lineList, outputList, failureReason, expectedSeconds, elapsedSeconds}` in memory and in `jobs/<id>.json`, with the
  command's output in `jobs/<id>.log`; a job found running after a restart reads stopped. The jobs that load a model
  or draw frames (mouth, join, render, make) run one at a time. A failed job gives the program's own reason (the line
  `music-video <action>: ...` without its prefix). `MVS_MUSIC_VIDEO_SCRIPT` names a script run in place of the program's
  command, for the studio's own tests.
  `music_video_spec_service.py` reads the scene contract of the music clip page (`renderer_web/music_clip/music_clip.contract.json`:
  the scene kinds, the drop effects, the glass shapes, the limits), and reads, checks and saves a clip's scenes with the
  program's own check, refusing a save with every problem joined.
  `music_video_models_service.py` gives one card for each model the music video uses (Vidu S3 Avatar, Demucs, the two
  video models): its name, maker, licence and conditions from the program's record of the model, replaced by the model
  server's own record when a server answers, and one sentence on whether the model server named in this computer's
  settings has it. Its conditions are the same text the program prints before a tool starts the model.
- `thumbnail_service.py` and `thumbnail_frames.mjs` draw the small pictures of scenes (the scene list, the tool cards,
  the project cards, the look cards, the Make dialogs): each is the scene's own tool page at the video's size at the end of
  its first animation, a JPEG up to 320 px on its long side, drawn by one Chromium (Playwright, no model) at a time under a lock
  and kept in `<projects folder>/.thumbnails/` by a hash of the scene's timeline, the look and colours, the second, the
  templates' fingerprint and the script's version (so a changed template draws the picture again); `POST /api/thumbnails`
  draws or finds a batch and answers a key or a reason for each, `GET /api/thumbnails/<key>.jpg` serves one.
- `animation_timing_service.py` gives each animation its seconds from its words, before any voice exists.
- `repo_paths.py` finds the repository's root by d2v's `main.py` and names every folder the server reads.

The page (`web/`, React with the Mantine component library, built by Vite into `web/dist/` and served at the server's
root; git ignores `dist/`). `npm run build:studio` builds it, and the pytest run and the browser tests build it first.
The page's one `package.json` is the repository's root one. The sources are in `web/src/`:

- `App.jsx` holds the start screen or the editor, the top bar (the project's name, its kind and "by <owner>" as plain
  text, Undo, Share, the colour scheme menu, and a red line only when a save failed), the phone tabs (Mantine Tabs),
  saving and the live view's rebuilds. A save that works shows nothing. Delete scene, Change tool and every Remove button
  ask no question: the button calls `markUndo` (from `undo_mark.js`, a React context the editor provides) with the
  notice's words right before its change, `changeProject` then keeps the project as it was (up to 30 steps), and the
  top bar's Undo, the notice's Undo and Ctrl+Z or Cmd+Z (not inside a text box, which keeps its own) put the newest
  one back and save it.
- The music video place is a page of its own at `#/music/<folder>`, which `App.jsx` shows in place of the editor and the
  start screen; the start screen's section "Music videos" (`MusicVideoSection.jsx`) lists the user's music videos and starts
  a new one. `MusicVideoPage.jsx` holds the header, the jobs (`MusicJobs.jsx`: each running job with its sentence, its bar
  when its length is known, the time it has run and a Stop button; the ended ones in a fold, with the program's reason for
  a failed one) and six tabs, all kept mounted: Song (`MusicSongPart.jsx`: bring a song, find its beats and loud jumps,
  drawn by `SongChart.jsx`, split its voice), Singer (`MusicSingerPart.jsx`: her picture and grey mask, her singing and
  listening clips, her mouth closed in the silences), Shots (`MusicShotsPart.jsx`: a video model's shot from a prompt and
  her picture, joining shots), Scenes (`MusicScenesPart.jsx` and `MusicSceneEditor.jsx`: plan the scenes, then change each
  scene's idea, start and singer clip, each loud jump's effect and each singer clip's colour, with the contract's check
  on every change), Clip (`MusicClipPart.jsx`: draw the clip, the whole path in one go, the player and the pictures of
  chosen seconds) and Licences (`MusicModelsPart.jsx`, each card drawn by `ModelLicence.jsx`). The Singer tab shows the
  Vidu S3 Avatar licence above the buttons that start the model, and those buttons stay off until the licence has loaded.
  The plain functions (the words for a time, which file a choice stands at, the loudness drawn, each change of the scenes)
  are in `music_video_model.js`, with no page. Choices are native selects and the glass colour is the browser's own colour
  input, so a phone shows its own pickers. A job goes on when the page is closed, and the page finds it again by asking
  the server every 2 s while one runs.
- `StartScreen.jsx`, `LoginScreen.jsx`, `SceneList.jsx`, `LiveView.jsx`, `SceneDetails.jsx` are the screens and the three
  panels. The start screen shows, between the New project card and the project lists, a row "Start from a template" (each
  style's template and each taste's template by its first scene) and a row "Start from a sample" (each
  sample's still and title; one click makes the user's own project and opens it). The start screen's New project card chooses the first scene's tool: "Create project" keeps the server's title
  card, while "Chalkboard" and "Another tool" (the `ToolPicker`) make the project, swap its title card for the tool's scene
  with `startWithTool` (`first_scene_model.js`: a chalkboard comes empty with one empty animation and the presenter's
  circle small, any other tool comes with its example), save it and open it, so the server still makes every project with
  the title card; `ComponentBar.jsx` is the bar over the live view (`bar_tools.js` chooses its tools); `SchemaForm.jsx` builds a
  tool's content form from its JSON schema. Menus, dialogs, tabs, buttons and inputs are Mantine's own (`Modal`, `Menu`,
  `Tabs`, `NativeSelect`, ...). The Voice tab's "Language and narrator" section holds `VoiceModelPicker.jsx` (the speech
  model menu: the usual Kokoro and Pocket TTS voices, or Chatterbox, VelvetVoice or ZONOS3-Mini from the
  catalogue's `speechModels`; the model's voices and the saved sounds it can copy under "The narrator's voice, for all
  scenes"; "Upload a sound to copy its voice"; and, for a model whose `describesVoices` is true (VelvetVoice), the
  "Describe a voice" box with "Make this voice", which shows "Making the voice. This takes about 2 minutes." while the
  voice server works, then plays the new voice once and puts it in the voice list as the project's voice;
  `voice_choices.js` holds the lists) and the Personality menu (the server's
  personalities, then "Custom: I write the mood tags", which is also what a project with no `personality` shows;
  `personality_choices.js`). With a personality chosen each animation's mood menu starts at "Mood: by the personality" and a
  mood picked by hand sets `moodByHand` on that animation; with Custom, a button per mood (`mood_tags.js`) under the words box
  puts its tag in at the caret place. A scene can instead be spoken by an announcer style (`announcer_choices.js`): the Voice
  tab's "Announcer style" section, folded unless the scene has a style, holds a menu "Announcer style for this scene"
  (None, then the server's styles) and the style's one-sentence summary; with a style chosen each animation is one line of
  the opening, so its speaker and mood menus, mood buttons and "Make the voice" button are replaced by a menu "Kind of line"
  (the style's kinds, the first kind given to the first animation, the next kinds to the next ones, the last kind repeating),
  a box "Name to shout" and, once a name is typed, a box "How the voice should spell it"; a red line names each animation
  with no kind, a kind the style lacks, or a name that is not among its words (the same refusals the server makes). The scene
  keeps `announcer` (the style's id) and each animation `announcerKind`, `announcerName` and `announcerSpelling`; None takes
  all four away. The page tool `set_announcer` (`webmcp_tools.js`) sets the same, and `get_options` lists `announcerStyles`.
  The fast preview speaks such a scene in the draft voice; the full video makes the finished sound. The ready-made scene
  "Opening: arena announcer" (`studio/scene_templates/intro-arena-announcer/`) is a `kinetic_text` scene with seven lines
  and two names.
- The stage's parts: `LiveView.jsx` is the stage (the frame on a dark backdrop, two stacked frames so the old picture stays
  until the new one is drawn, the avatar's drag and size handle, the scene stepper and swipe of a phone, the words strip and
  the transport row) with `Timeline.jsx` under it (`timeline_model.js` lays the scenes end to end from the builds' timing or
  the page's estimate; `playhead.js` holds the playhead's second outside React's state so a 60-frame-a-second change redraws
  only the playhead); `PanelHandle.jsx` resizes and folds the side panels (`App.jsx` keeps the widths in the browser's
  `localStorage` and the stage-only mode, key F and Escape); on a desktop whose stage leaves at least 150 px of dark room
  on each side of a tall board, the chalkboard's add buttons stand in a column on the board's left and the line about the
  pick on its right (`data-side-tools`), so the board takes the height they took under it (320 x 568 px at 1440 x 900, was
  272 x 484), and Line and Pen then keep the timeline, so the board never moves under the pointer; `Thumb.jsx` (with `thumbnail_client.js`) is every small picture;
  `ToolPicker.jsx` (with `tool_groups.js`, which reads the use cases from the program's `agent-context/tool_groups.json`,
  the file the workers' tool index is written from, so there is one list; a test names a tool no use case is the home of)
  is the tool cards; `LookCards.jsx` chooses the look, the accent colour and the "Old screen filter" (a project switch and a
  scene choice of Same as the project, On or Off, kept as `screenFilter` on the project and on the scene; the Fast preview and
  the Full video lay the filter over each scene's finished video, the live view draws the plain picture); `MakeSummary.jsx` shows what a Make dialog will make;
  `UserMenu.jsx` is the logged-in user's menu; `time_words.js` says how long ago a project changed. The page's colours for
  the stage come from `theme.js` as `--mvs-stage-*` variables, so no colour code is written outside it.
- A project-wide setting lives in the details menu of the part it belongs to, beside that part's per-scene setting: the
  language in Voice, the face for all scenes in Avatar, the look for all scenes in Scene.
- `section_memory.js` remembers, per scene and in the browser's storage only, which sections of the details a user opened or folded;
  a section with no choice starts as its own default says, and a page with no storage still works.
- `project_model.js` holds every change of the scenes and animations as plain functions with no page, which the unit tests
  call directly. A scene whose tool is changed keeps its words and moods, and a large face (the opening's) becomes a small
  circle in the same corner, since on another tool it would cover the content (`changeSceneTemplate`). It also reads what a tool's contract says about its form: the actions a kind of content offers
  (an action text that begins `quote:` belongs to the kind `quote`), what an action's `targets` text asks for (none,
  typed values, any number, at least one), the page-only keys of an action (`fixed_targets`, `target_numbers` (with an
  optional `shown_for` of its own), `target_kinds` (`[]` for no id button), `target_ids` (the kind of id from the
  tool's `ids` an action takes: a flowchart's send takes arrows, a dialogue's say takes lines; an action with it takes
  ids only, never a typed list), `target_hint` (the words
  under a typed box where `targets` is written for the models), `target_slots` (`[{title, <one kind>}]`: the places of an
  action whose targets are an ordered list of different kinds of value, a git history's `branch` (a branch, then the commit it
  starts from), saved in the order of the places; the kind is `ids` (the kind of id from the tool's `ids`; `optional: "<words
  for none>"` on a last place leaves it out), `names` (fixed words), `text` (the most characters), `value` (a number or a word),
  `number` (`{minimum, maximum}`) or `positions` (`{list, from, changed_by, past_end}`: the places a list of the content holds
  at that moment, `or_null: "<words>"` saves none as null); a `default` starts a text, value or number), `max_targets`, `for_kinds`
  (read against the content's
  `kind`, or the field its schema's `kind_field` names: a funnel's `shape`), `target_cells` (`{rows, columns, join}`: an
  action may name one cell by a row's id and a column's id joined by `join`), `event_fields` (the settings of an action besides
  its targets, each described like a data field, with `required: true` where a new action must start it), `needs_data` (the
  key of the content the action plays, or `{key: value}`: it is offered only while the content holds it, with that value), `ordered_targets` (the order of the
  chosen targets is the order they play in, so the buttons number them), `min_targets` (an ordered action needs at least that many
  targets: a path needs two boxes), `path_through` (`{list, from, to}` on an ordered action: each two targets next to each other must be
  the two ends of an item of that list, a sankey's trace follows its flows; a step no flow follows is red; `{tree, children, id}` for a
  tree's walk: each target must be a child of the one before, and a step that is not says "<node> is not directly below <node>"), `target_group_titles` (`{kind of id: title}`: the
  sections the buttons stand in), and `target_numbers`' `count_of` (the numbers 0 to one less than the number the content holds
  at a path, or the largest of several paths)) and of a field (`title`, `hint`, `less_than` (a whole number stays below the
  number the content holds at that path), `animation_number` (the number names an animation of the scene), `grid_of` (`{rows, columns}`:
  a list of rows of numbers that fills a grid of two lists of the content), `distinct` (`{keys, unset}`: no two items of the
  list share the place the keys give; a key left out stands for the value in `unset`; `{keys, step}` for numbers with decimals: a
  new item takes the free place nearest the last item, a step away), a list's `prefixItems` pair (one box
  of its own kind for each place) and `uniqueItems`, `kind_choices` (`{unset, kinds: [{title, start}]}` on a `oneOf`: a choice by
  titles, then the boxes of the chosen one), `names_from` (`{list, is_checked, unknown}`: a text box suggests the names of a list
  the server reads, `studio/server/known_names_service.py`, and is red when `is_checked` and the name is not in it), `value_prefix`
  (the words a saved value starts with that the box hides: `object:`), `start_between` (`{keys, list, id, at}`: a new item starts
  half way between two parts of the content), `prefix_choices` (`[{value, title, names_from}]` on a text: a choice of the kind of
  picture by its title, then a box for the words after the saved prefix; a value with no such prefix is shown whole), `frame_range`
  (`{axis, margin, half_of}` on a place's number: it stays inside the project's frame, and a new scene made from the tool's example
  has those numbers scaled to the frame), `tall_frame_maximum` (`{axis}` on a size: in a tall frame its greatest is the frame's own
  width (`x`) or height (`y`), and the field's `maximum` is the wide frame's), an action slot's `or_null` on a last choice of ids (saved as null: a cut arrow), the
  `changed_by` of a `target_numbers` (`{insert: 1, remove: -1}`: the list as the
  earlier actions leave it), a slot's `shown_for` (the slot exists only while the content holds that value: the gauge's set takes one
  number for a dial and a bar and a number for bars), a slot's `optional` (any kind may be left out), a `positions` slot's `count_of`
  (the places 0 to one less than the number the content holds at a path), a field's `series` (`"next"`: a new item's text goes on from the
  texts before it, `findNextInSeries`; `"narrowing"`: its number follows the narrowing of the last two, `findNextNarrowing`; both in
  `continueSeries`), `copies_into` (the path of a list that a list's new, removed and renamed items are copied into: a hash table's grown
  entries, `followCopiedLists`), `index_of` (a whole number that is the place of an item of another list is a choice of that list's words, and
  `followItemPlace` keeps it on its item when an item is removed or moved), `sets_number` (a words box whose first number sets
  the number field it names, so a duel row's bar follows "12 of 14" typed in the form or on the picture, `followTypedNumbers`), `joined_by` (the list of links that joins a list's items: one added item nothing joins is joined after the
  one before it, `followJoinedItems`), `held_by` (a fixed choice offered only while that list holds it, beside the start value: a
  hologram floats to a host in the studio), a `distinct` over a pair key (`readPlaceOf` flattens a pair into its
  two numbers), a `start_between` with one or two keys, its list as a text or a list of texts and an optional `step` (a place a step from the
  part the key names), a tool's and an action's `hint` (one everyday sentence the page shows in place of the models' `use_for` and `does`, which
  carry code words; the server's catalogue gives `hint` beside `useFor`), an action's `menu_title` (the words its action menu shows, "Writes" for
  the chalkboard's `write`; the saved value stays the action's name), and a chalkboard event's `until` (the animation whose end wipes a mark,
  chosen from this animation and the later ones, or "Never"),
  `shown_for` (also on a ticked box: `{donut: [true]}`; a box never set counts as its default, else unticked), `default` (a flag's tick,
  a choice's first word or the number the page draws for an empty box, shown as that box's placeholder), `keys_from` (the id path of
  a list of the content that the keys of a map of numbers follow: one box for each id, a new id 0, a removed id's number gone, a renamed
  id's number kept; read by `fitMapKeys` on every change of the content), `no_loops` (`{from, to}` on a list of flows: a new flow
  starts on two boxes with no way back, and a flow that closes a loop is red), `choose_from` (the id path of the list whose ids the box
  chooses from: `nodes[].id` for a list of
  items, `branches[]` for a list of plain texts, each text its own id; a list of such paths for a box that names a person or a thing:
  the people first, then the things, `readChoicePaths`), `enum_hints` (`{choice: sentence}`: the line under the box follows the chosen
  choice, `readHintOf`), `only_while_shown` (on a box that has a `shown_for`: the box holds a value only while it is shown, an empty one
  when it becomes shown and none when it becomes hidden, `followShownBoxes`: a move's place, which only a walk, a run or a drive has;
  a hint on a list is shown under its title), `shown_text` (on a
  list: the field of its items that is their shown text), `enum_titles` (the plain words of each choice, the saved
  value unchanged), `fits_in` (`{with, inside}`: the number plus the box beside it stays inside a number of the
  content; `{sum_of: "groups[].count", inside}`: the same number of every item of a list, added, stays inside it, and every box of the list
  is red while the sum runs past; `{inside}`: the number alone), and `uniqueItems` on a list of choices (the words of an `enum`, or ids
  with `choose_from`): each item offers the choices the others do not hold, and "+ Add" goes once all are held, `listFreeChoices`; this one
  is a real rule the models read too)), none of which the models'
  catalogue text shows (it shows only `targets` and `does` of an action and the schema without those words), the list
  ids a rename follows into the animations and into every box that is a choice from that list (an arrow's ends, a line's
  speaker, a task's waits; an arrow named in an action follows by its ends, a card by its suffix: `order.request`; a period named by a
  number is an id too), and a field's first help sentence. A
  `minimum`, `exclusiveMinimum` and `minLength` are real rules the models read too. `schema_rules.js` reads the `allOf` pairs of a
  schema (`if kind is X then required [...]`) to tell which boxes the chosen kind needs and which only another kind
  needs (and, for the checker's sentence "<list> is needed", which keys the chosen kind requires: a gauge of bars needs its
  bars), which boxes a field's `shown_for` shows for a record, and whether a typed number or text is outside its
  schema's limits. `applyMatchingRules(schema, record)` gives a schema with the matching `allOf` pair's `then`
  properties laid over it (a stack's 10-cell limit, a clock's start kind for its mode); the form's boxes, its limits and
  the live view's fault wording all read that merged schema. A field that takes a number or a text (`type` of `number`
  or `integer` together with `string`) is one box that keeps "2.5" a number. A list item that is not an object (a
  plain value, a pair) is never filled or read as one. `form_problem.js` says the checker's schema finding, and its
  finding about an action that names a part the content no longer holds, in the form's own labels, for the live view; it
  also says a tool page's own error as "This scene cannot be drawn: <first words>" with the whole text kept to show under
  More in the Scene part's Problems list; a page error that is no "Error:" line is listed by its first sentence that is not a
  line of the stack. When a tool's page cannot draw a build, the live view keeps the last build that
  was drawn, dimmed; the frame's `data-page-state` is `loading`, `drawn` or `failed`. A tool whose parts refer to a definition
  (`$ref` into `$defs`: the tree's node, whose children are nodes) is laid out where each part stands: the page reads the catalogue
  through `expandSchemaRefs` (`schema_rules.js`, called once in `App.jsx`), which replaces every `$ref` by the definition and follows a
  node that holds nodes for 6 levels, the level after that being a box of JSON; every walker of the schema then reads plain `properties`
  and `items`.
- `api_client.js` is one function per API call; an error carries the answer's status, and a 401 makes the page show
  `LoginScreen.jsx`.
- `DraftDialog.jsx` is "Draft for me": an idea, a context, a scene count and a kind of video (a style the catalogue's
  `videoStyles` lists, read by `video_style_service.py` from `agent-context/styles/`, whose planner and scriptwriter text
  comes from the style's compiled workflow, `src/services/workflow_compile_service.py`), with its taste when the style
  has tastes (each style's `tastes` in `videoStyles`, `{name, changes}` read by `workflow_compile_service.list_style_tastes`
  from `agent-context/tastes/<style>/`; the Taste menu's choices and line are in `video_style_choices.js`, and the taste
  is compiled into the same workflow) go to the plan route, the drafted scenes are
  rows the person changes, and `addPlannedScenes` (in `experience_model.js`) puts them after the chosen scene as one
  Undo step. `PushToTalk.jsx` is the microphone button of its two boxes (MediaRecorder while the button is held, the
  recording posted to `/api/transcribe/<language>`, the text added to the box); `microphone_words.js` says in plain
  words why a microphone does not work (refused, none found, busy, a page that is not https).
- `MakerParts.jsx` holds the four makers of the details panel (write the words, make an animation's voice, make a picture,
  make a face); a picture kept in a scene is in `project.pictures` and the scene's `pictures`, a kept face in
  `project.madeFaces` and named `made:<file>` where an avatar names its face. Under each kept picture (not a recording)
  `PictureTools` offers "Cut out", "Point at" (with a box for the words) and "Turn into a drawing". The result of the first
  two is shown on the stage over the scene page (`stagePicture` in `App.jsx`, drawn by `LiveView.jsx` as `.stage-picture`,
  its numbered dots at the points' shares) until "Back to editing". A place is kept as a mark of the scene's picture,
  `scene.picture = {file, marks: [{id, find, shape, label}]}` (the program's `picture.marks`, at most 4; `picture_tools.js`);
  nothing builds from it yet, because the studio's scenes are web tools. "Turn into a drawing" adds an `svg_drawing`
  scene after the open one with `data.src` `resource:<file>` and one `build` action; the program makes the drawing when the
  video is built.
- `target_check.js` finds the targets an animation's actions name that the scene's content no longer holds; the actions editor
  shows them as "<id> (missing)" and the Scene part lists them under Problems (`tests/target_check.test.mjs`).
- The chalkboard has its own content form in place of the schema form: `ChalkboardForm.jsx` (the board, the parts, the
  cells, the arrows, the sentences) and `ChalkboardDiagrams.jsx` (a ready-made diagram's form for each of its 15 kinds, a
  drawn diagram's form with its lists of pieces). A ready-made diagram's kind is chosen in `ChartKindPicker.jsx`, a grid of
  radio buttons, each a small drawing of the kind with its plain name under it (the drawings are data in
  `chart_kind_drawings.js`, one per kind of the contract, in `currentColor` so they follow the theme); an arrow key moves
  between the kinds and Space or Enter picks one, because a new kind starts the diagram's numbers again
  (`switchChartKind`) (`tests/chart_kind_picker.test.mjs`, `tests/chart_kind_picker.e2e.test.mjs`). A cell's card is titled by what the board shows ("Word: Hallo",
  "Formula: x² + 1 = 5", "Pie chart", `sayCellName`): a formula is read from its LaTeX as a person writes it
  (`sayFormula`: `\frac{1}{2}` as `1/2`, a matrix by its numbers, a row's entries apart and the rows after a semicolon,
  `(1 2; 3 4)`, so two matrices read apart), and a place of a matrix or a diagram's later step is
  said with its cell's name ("(1 2; 3 4), row 1 column 2", "Pie chart, step 2", `sayArrowEnd`) in the arrow menus, the
  action chips, the pick line and the Undo notice, while the stored end keeps its `<id>:entry 1 2` form. A formula's
  box has its maths keys always open under it, and under a phone's board while a formula is picked (`FormulaKeys`):
  each key shows the piece as it is drawn (`a⁄b`, `√x`, `x²`) and, after it is put in, selects the piece's first
  letter so the next typing replaces it (`insertFormulaPiece`, `chalk_formula.js`). Under a card's formula box the
  formula stands drawn as it is typed (`FormulaPreview`): `formula_mathml.js` reads the LaTeX the board draws (fractions,
  roots, powers and indices, matrices, brackets, Greek letters and signs, words) into the browser's own maths markup
  (MathML), with no maths library, and a piece it does not know is shown as its letters. A slash between two whole
  numbers (`1/2 + 1/4`) is a fraction in the preview and on the board alike (`writeSlashFractions`, and the same rule
  in the board page's formula reader); a slash between letters (`km/h`) stays a slash. A phone's strip has no such
  preview, since the board above it draws the picked formula. Each matrix the formula holds stands under it as a grid
  of boxes, one per entry, with "+ Row", "+ Column" and buttons that take the last row or column off, each an Undo step
  (`readMatrixGrid`, `writeMatrixGrid`, `resizeMatrixGrid` in `chalk_formula.js`); a box's text is written back between
  the matrix's `&` and `\\`, its brackets kept. Its id ("Name the animations use
  for it") and its kind ("Holds") sit in the card's folded More. Every card of a thing of the board carries `data-board-item` (`cell:<id>`, `sentence:<id>`,
  `arrow:<from>-><to>`, `part:<name>`). A word, a formula, a sentence, a diagram or an arrow is added with the row of
  buttons under the board in the live view ("Add to the board"; `listBoardAddChoices` keeps a kind the board is full of
  as a blocked button with the reason under the row, and the arrow waits for a second thing), never from the form:
  `addBoardThing` gives the new thing the next order on the board (a word joins the picked word's row, or the last
  row, while that row holds fewer than 3) and starts an arrow at the picked thing, the first animation with no action
  yet writes it, or a new animation at the end when every one has an action (`writeAddedThing`, so a board emptied of
  its example still draws what is added and nothing added stands there before the first word; a ready-made diagram is
  written together with its later steps, `listStepIds`, so its labels never stand there before it; a new arrow is drawn by
  an `arrow` action of the animation that writes the later of its two ends),
  App marks the add as one Undo step ("Word added"), moves the stage on to the animation that brings the new thing in
  (`findShowingAnimation`), so it is drawn while it is written, picks it, and puts the cursor in its card on a desktop or
  in the box under the board that writes the picked thing's words on a phone. On a board of more than 3 words, formulas
  and diagrams, each card folds its "Look and place on the board" settings except the picked thing's. "+ Part" on an
  empty list makes two parts, named "Part 1" and "Part 2"; a word's card on a board with no parts has "Put it on a part of
  its own", which makes the two and puts the word in the second. A word put somewhere by hand shows "Put it back in its
  row" in place of its row choice. The Undo notice of a remove names what went ("Removed Word: Haus").
  While things of the tool's example are left on the board the page counts the scene as the example, and "Remove the
  example" takes them off (`listExampleThingsLeft`, `removeExampleThings`), from the form or from the example note on the
  stage. A board with no word, formula or diagram cannot be drawn (`canDrawBoard`): the live view then shows no earlier
  drawing and no checker's finding, only the line "The board is empty" and where to add the first thing. An arrow's ends and an action's buttons are
  named by what each thing shows (`listArrowEndChoices`, `listBoardTargetChoices`), never by its id. The board writes a
  thing once, so a chip pressed in a `write` moves the thing out of every other write into this one, and a write left with
  no target goes (`setChalkTargets`); the chips of a write, an arrow and a laser are numbered in the order they play. Every
  change of an action (a chip, its menu, a setting, "+ Action") is its own Undo step, named for what changed ("Word: wir
  added to animation 2"). The form's last group, "When it appears", lists each animation's things in the order the chalk
  writes them, with Earlier and Later buttons that step one past its neighbour or into the animation before or after
  (`listAppearances`, `moveAppearance`), and names the things no action writes, which stand on the board from the first
  frame. d2v lets a chalkboard through with no action in animation 1 when its title is set or the board holds such a thing.
  `chalkboard_model.js` holds what the form's buttons do to a scene as
  plain functions (renaming or removing a cell, a sentence, an arrow or a part also changes the arrows and the animations'
  actions that name it), the ids each action of the chalkboard can name and the limits of the board read from its
  contract (`readBoardLimits`: the length of a word, a note and a sentence, the most cells, arrows and sentences);
  `chalk_formula.js` holds the pieces of
  LaTeX the page offers and reads a formula's matrices, whose rows, columns and entries an arrow's end or the laser dot
  can name. A `point` action of the chalkboard never leaves the laser dot resting on a point: the board underlines a line
  of text (the dot sweeps to and fro under it) and circles anything else (the dot goes all the way round a matrix with
  its brackets, a formula, a drawing, a row or an entry), and the action may carry a `trace` (`underline` or `circle`) to
  choose the other way. The Details panel sets it in a "Laser" choice under the action (Automatic, Underlines it,
  Circles it); d2v's event model keeps it, so it reaches the board's page. The dot has one small size. The schema form shared by every tool reads a pair of numbers as one row of boxes, a value of several kinds as
  a choice of the kind and its box, and a map of names as rows; a list has move buttons (`SchemaForm.jsx`). A text whose
  contract has a `colour` map and a `pattern` of the names and `#rrggbb` is a colour box (`ColourControl.jsx`): a choice of
  the look's colours and "A colour of my own" (the chalkboard's own form uses the same box for every chalk), drawn as
  swatches of what each colour word paints in the scene's look (`styleColours` of `/api/templates`, passed on by
  `SceneDetails.jsx`); the pages read
  a name or a `#rrggbb` through `kit.resolveColour`. Every tool whose page reads `text_size` (small, normal, large) draws its
  words through one scale (`kit.applyTextScale`), and an action that moves reads `seconds` and, where it brings in parts one
  by one, `step` from its event (`kit.readEventSeconds`, `kit.readEventStep`), both set in the Details panel by the action's
  `event_fields`. The matrix, scatter, physics, graph walk, Venn, unit chart and chalkboard keep their settings as optional keys of
  their data (the scatter's drawing keys in a `look` object), each with a default equal to what the page drew before. The gauge, funnel, heat map, sankey, pie, racing bars and bits keep their
  looks (colours, thickness, gaps, decimals, what a label shows) in one `look` object of their data, each key optional
  and read by the tool's page with a default equal to what the page drew before the key existed, so a scene with no
  `look` is drawn as it always was; a gauge zone's end that runs past the highest value turns red through `fits_in`.
  The tree, hash table, linked list, data structure, memory, state machine and flowchart are built the same way: their words, looks and
  shown parts are optional keys of their data (`text_size`, a `look` object, the memory's `areas` object, the printed words such as
  `hash_name`, `front_word`, `stack_title` and `end_marker_text`), each read by the page with a default equal to what it drew before, and the
  Tool tab shows each under its plain title, nested ones inside a folded group. The state machine and flowchart share one reader of their
  `look` in `kit/graph_kit.js`, which the graph walk uses too.
  The geometry tool is built the same way, with no code of the studio's own: its points and parts are lists of
  records whose fields appear by the part's kind (`shown_for`), its settings are the shared form's choices and boxes,
  and its `look` holds the colours, thickness and what is written; its live view loads the font that carries the angle
  sign from `assets/fonts/`, which the server serves like any other asset. The function plot and the
  number line are built the same way: their curves, points, jumps, intervals, splits and zooms are lists of records, a
  colour is a text with a `colour` map and a `pattern`, their `look` holds widths, sizes and colours, and the tool's `hint`
  is the line on its picker card; the live view and the preview play their own pages. The transform plane is built the
  same way, with one rule of the studio's own: an action whose contract names fixed targets and also `target_ids` (its
  `show` and `hide`: the picture's parts and the scene's shapes) offers the fixed names first and then the ids of those
  kinds, and the check for missing targets accepts both; its axis, direction and mirror choices are `target_slots` of
  names that appear by the scene's `dimension`, and a matrix action is one number box for each entry.
- `ShareDialog.jsx` is the owner's list of other users to share the open project with.
- `MakeMenu.jsx` is the top bar's Make menu with its three ways to make the video: `ExportDialog.jsx` (way A, the request
  folder for the agent), `PreviewDialog.jsx` (way B, the fast preview) and `FullVideoDialog.jsx` (way C, the full video with
  the talking face: it shows a running or finished video when opened and starts one only when there is none, or on "Make it
  again" and "Try again"). Under them it offers `ShortDialog.jsx` (a new tall project from the ticked scenes) and
  `SampleDialog.jsx` (keep the finished video as a sample).
- `webmcp_tools.js` and `webmcp_bridge.js` let an AI agent in the user's browser drive the open studio through WebMCP
  (`document.modelContext`). The bridge is what the page publishes to the tools: who is logged in, the catalogue, the open
  project and the same functions its buttons call (`markUndo` with `applyListChange`, `select`, `undo`, `saveNow`), each
  drawn at once with `flushSync` so the next tool call reads the project as it now is. The 39 tools in `webmcp_tools.js`
  are plain functions that build their answers and their changes with `project_model.js` and `experience_model.js`, so a
  tool's change shows on the screen and is undone with Undo like a button's. A browser without a native modelContext gets the
  MCP-B polyfill (`@mcp-b/global`, its own file loaded after the page is drawn, answering only the studio's own address).
  The agent has the user's login and no other permission. `docs/agent-guide.md` is the guide an agent reads before it
  drives the page (built into the page and given by the tool `get_studio_guide`), and `docs/webmcp.md` says how a user
  connects an agent.
- `base_path.js` reads the page's base path from its address and puts it in front of a timeline's root file paths.
- `Logo.jsx` draws the flat logo as an inline SVG in the theme's primary colour; the browser tab's icon is made from the
  same colour in `main.jsx`.

## The theme

`web/src/theme.js` is the one place a colour is written. It holds two hue values: `PRIMARY_HUE` (180, teal, the docs
website's accent hue) and `ACCENT_HUE` (14, a red-orange that Mantine's red, used by error messages and the Delete
button, follows). `buildTheme` makes Mantine's ten-shade colour scales from them with fixed lightness ladders (`brand`,
`accent`, `red`, and the greys `gray` and `dark`, which carry a trace of the primary hue, as the docs website's greys
carry its base hue), the system font stack, the docs' heading sizes and 8 px corners; `buildCssVariables` adds the few
colours Mantine has no name for (the live view's frame, the note over it, the avatar's rim) as `--mvs-*` variables per
colour scheme. `app.css` and every component use only Mantine's variables, so nothing else holds a colour code, and a
test searches every source file for one. The light and dark schemes are Mantine's: it follows the device until the user
picks one in the colour scheme menu, and keeps the choice in the browser. The studio's own look follows `BRO-UI-DEV-MODE.md`:
no violet, indigo or purple, no gradient, glow, glass or pill, no status mark, no letter-spaced capitals, and the system
font; the d2v template pages in the frame are not restyled.

## The API

- `POST /api/login` with `{user, password}` sets the session cookie; `POST /api/logout` clears it; `GET /api/me` gives
  `{user, otherUsers}`. These three are the only calls answered without a login; every other one answers 401.
- `GET /api/templates`: the tools (name, what each is for, data schema, ids, actions, example), the looks, the voice's
  moods (from `narration.chatterboxMoods` in `playbook.default.json`), the voice personalities (`personalities`: id,
  title, one-sentence summary and who it is, from `assets/voice-personalities/`), the announcer styles (`announcerStyles`:
  id, title, summary and each kind of line's id, title and what it is for, from `assets/announcer-styles/`), the avatar faces (the pictures in
  `assets/presenters/`) and the two kinds.
- `GET /api/projects` (the user's own and those shared with them, each with its `owner`), `POST /api/projects` with
  `{name, kind}`, `GET /api/projects/<folder>`, `PUT /api/projects/<folder>` with the whole project, and
  `PUT /api/projects/<folder>/sharing` with `{sharedWith}`, by the owner only. Someone else's project answers 403.
- `POST /api/preview` with `{scene, resolution, style, colours}` (`colours` optional: `{accent: "#rrggbb"}` changes the look's
  accent; any other text is refused by name): `{timeline, style, timing, findings}`; `timeline` is null when
  d2v's checks refuse the scene, and `findings` then says why. `GET /api/templates` also carries `styleColours` (the
  background, text and accent of each look, for the look cards).
- `POST /api/thumbnails` with `{items: [{scene, resolution, style, colours}]}` answers `{pictures: [{key} or {error}]}`;
  `GET /api/thumbnails/<key>.jpg` is the picture (a key that is not 32 hex digits is refused).
- `POST /api/check` with `{scene, resolution, style}`: `{findings}`; d2v draws the scene once at 2 frames a second (one
  drawing at a time, an unchanged scene answered from a cache) and answers its renderer's refusal or its layout check's
  findings. The page calls it after each preview that has a timeline and adds the findings to the Problems list.
- `POST /api/make/words` with `{folder, scene, language}`: `{sentences}`, one for each animation, written by the language
  model; `POST /api/make/voice` with `{folder, text, face, language}`: `{file, url, voice, seconds}`, the text spoken by
  Kokoro; `POST /api/make/picture` with `{folder, prompt}` and `POST /api/make/face` with `{folder, prompt}`: `{file,
  url, prompt}`, a picture or a 512 x 512 face from the picture model; `POST /api/make/cut-out` with `{folder, file}`:
  `{file, url, prompt}`, the kept picture's subject as a new picture; `POST /api/make/points` with `{folder, file, words}`:
  `{words, points: [{number, x, y}]}`. `GET /api/projects/<folder>/media/<file>` serves
  a picture, sound or film (wav, png, jpg, mp4) of the project's media folder by its plain name, never a path. All need a login and a project the user may open.
  A model host that is not set or does not answer gives 503 with the message the page shows beside the button.
  `POST /api/make/plan` with `{folder, topic, language}` and optionally `{context, sceneCount, sceneTitles, afterIndex}`:
  `{scenes}`, each `{tool, title, words}` (words: one sentence for each animation) and, for a tool that takes plain content
  and no ids (today the text card), `{content, actions}` the model wrote and the server checked against the tool's
  schema, planned by the language model from the topic over the tools the project's kind allows; `context` is quoted to
  the model as text to read, `sceneCount` 0 asks for the whole video (as many scenes as the topic needs, usually 4 to 12, at most 20) and 1 to 20
  for exactly that many,
  `sceneTitles` and `afterIndex` tell it which scenes exist and where the new ones go. A tool the model names that the
  catalogue lacks becomes `text_card`, an empty topic answers 400, and so does a count outside 0 to 20.
  `POST /api/transcribe/<language>` (`en`, `de`, `tr`; another value lets Whisper find the language) takes the
  recording the page made (webm, mp4, ogg or wav, up to 20 MB) as the request body and gives `{text}`: push to talk.
  `GET /api/voices` gives `{saved}`, the sounds and described voices the voice server keeps (`{id: "clone:<name>", label,
  engines}`; none when no server answers); `POST /api/voices` with `{name, fileName, data}` (base64) saves an uploaded sound
  and gives `{id}`; `POST /api/voices/describe` with `{folder, name, description}` makes a voice with VelvetVoice from the
  sentence and gives `{id, sample: {url, seconds} or null, sampleProblem}`, where `sample` is one spoken sentence in that
  voice, kept in the project's `media/`. A voice server with no VelvetVoice answers 503, and no name or no sentence answers 400.
  `POST /api/voices/from-recording` with `{name, path}` (a sound file on the studio's computer) or `{name, fileName, data}`
  (base64), and optionally `seconds`, saves the cleanest seconds of that recording as the voice `clone:<name>` and gives
  `{id, seconds, speechSeconds, taken: [{start, end}], recording}`; no name, no recording, a recording that is missing, is not
  sound or holds no speech answers 400, and no voice server answers 503. The page has no button for it yet.
  The catalogue's `speechModels` and `stockVoices` (by engine) feed the Voice tab's speech model menu.
  The program's `src/services/transcription_service.py` sends it to the transcription model server, where PyAV decodes it (faster-whisper's own
  reader does not work with the installed PyAV) and Whisper small writes it down on the processor.
- `POST /api/projects/<folder>/export` writes the request folder and gives `{path, files, sceneCount, missingPictures,
  command}`; `GET .../export/download` is the same folder as a zip. `POST .../preview-video` starts the fast preview (with
  `{sceneId}` in its body, of that scene alone, and `{draftVoice}`, `kokoro` or `velvet`; an unknown id or draft voice answers
  400, and so does `velvet` for a project not in English; a running one is handed back, never started
  twice) and gives its job `{status: running | done | failed, phase, done,
  total, message}`, which `GET .../preview-video` keeps up to date and which ends with `videoSeconds`, `workSeconds` and
  `workPerVideoSecond`; `GET .../preview-video/file` is the MP4 and answers `Range` requests (206, 416), which Safari
  needs to play it. Both read the saved project, so the page saves first. `POST .../recording-import` with `{source, language}`
  starts taking a game recording into the project (a folder, a base name or one of its files; `~/Movies/game-recorder` when
  none is named; a running one is handed back) and gives its job `{status: running | done | failed, phase: finding | looking |
  cutting | words | done, message}`; `GET .../recording-import` keeps it up to date, with `result` `{recording, fullSeconds,
  cutSeconds, keptSeconds, wordCount, sentenceCount, text, files}` when done (`cutSeconds` is null when the picture never
  leaves the game), `idle` when the project has no import, and `done` from its `words.json` after a restart. `POST .../full-video` starts the full video (a
  running one is handed back, never started twice) and gives its job `{status, phase: voice | draw | face | join | done,
  done, total, message, elapsedSeconds, faceCount}`, which `GET .../full-video` keeps up to date and which ends `done` with
  `video`, `videoSeconds`, `workSeconds` and `workPerVideoSecond`, `failed` with the build's reason as `message`, or
  `stopped` after `POST .../full-video/stop` (which answers the job at once with `isStopRequested` true while the programs
  end, and changes nothing when no video runs); `GET .../full-video/file` is the newest finished MP4 and answers `Range`
  requests like the preview's. `POST .../pre-video` speaks every line in the project's voice over its pictures
  (`server/pre_video_service.py`, counted against the style's longest length, 15 minutes when the style names none; a
  running one is handed back) and gives its job `{status: running | done | failed, phase: voice | mp4 | done, message}`,
  which `GET .../pre-video` keeps up to date and which ends `done` with `lineCount` and `seconds` (of speech); `GET
  .../pre-video/file` is its MP4 (`pre-video/pre-video.mp4`), answering `Range` requests like the preview's.
- The music video place answers under `/api/music-videos`, for the logged-in owner of each music video: `GET` lists the
  user's music videos and `POST` with `{name}` makes one; `GET /contract` gives the scene contract and `GET /models` the
  model cards with their licences; `GET /<folder>` gives the music video with its files and jobs; `POST
  /<folder>/upload/<kind>/<file name>` keeps the raw body as a file; `GET /<folder>/files/<name>` serves a file and answers
  `Range` requests; `POST /<folder>/jobs` with `{action, ...}` starts a tool (a wrong or missing file answers 400 with a
  plain sentence, a second heavy job waits for the first); `POST /<folder>/jobs/<id>/stop` ends one with every program it
  started; `GET` and `PUT /<folder>/spec/<name>` read and save a clip's scenes (a save with a problem answers 400 with every
  problem), and `POST /<folder>/spec-check` checks scenes the person has changed, without saving.
- A request the server cannot carry out answers 400 with `{error}`, which the page shows.
- Files are served only from the built page `studio/web/dist/` (at the root: `/`, `/assets/...`), `node_modules/`,
  `media-vibe-studio/renderer_web/` and `media-vibe-studio/assets/`; any other path is a 404.

## The project file

A project is a folder straight under `output/` (git ignores `output/`), beside the command-line runs' folders, holding
`project.json`, written whole
through a side file so a kill never leaves half of it. Its fields: `folder` (the name in small letters joined by
dashes, the project's identity, unique across all users), `name`, `kind` (`short` or `long`), `owner` (the user who
made it; a project with none belongs to `admin`), `sharedWith` (the other users who may open and edit it; a save from
the page never changes these two), `resolution` (1080 x 1920 or 1920 x 1080),
`language`, `face` (the default avatar, `young-woman` as d2v's `presenter.defaultFace`), `style`, `createdAt`,
`updatedAt` and `scenes`. A scene holds `id`, `title` (d2v's scene header, at most 48 characters; `titleIsDefault` is
true while the title is still the tool's name the studio gave, and then the video prints no headline), `template` (a web
template's name), `data` (the template's data in its contract's shape), `animations` (each `{words, mood, events}`, where an
event is d2v's `{action, targets, ...}`), `avatar` (`{shape: none | circle, corner, size: small | large, face}`; a saved `box`, the old square frame, opens as `circle`)
and an optional `style`. A scene converts to d2v's `VisualSpec` with `header` from `title` (empty while `titleIsDefault`), `web_data` from `data` and
the animations' events numbered from 1. Saved projects written with the old name 'beats' still open: they are read
through the retired-names list in studio/web/src/retired_names.js and src/utils/retired_names_utils.py, and only the new name is
written.

## The samples

A sample is a finished video kept in the repository, in `studio/samples/<folder>/` (git keeps it, unlike `output/`; the
folder can be moved with `--samples-dir` or `MVS_SAMPLES_DIR`). The folder is named like the project it was made from and
holds `project.json` (the project without `folder`, `owner`, `sharedWith`, `revision`, `createdAt` and `updatedAt`),
`media.json` (each made picture, face, photo and clip the scenes name, found by the same search a Short uses, with the
shared file that holds it; the files themselves sit once in `studio/samples/_media/`, named by the first 24 hex
characters of their SHA-256 and their ending, so a clip several samples use is kept one time, and a shared file no
sample lists any more is removed when a sample is kept; `sample_store.share_all_samples` moves a sample kept with its
own `media/` folder over),
`thumbnail.jpg` (one still of the project's newest finished full video, 640 px wide, taken a fifth of the way in) and
`sample.json` (`title`, `kind`, `sceneCount` and `youtube`, a link written by hand and empty until the video is on
YouTube). The built videos, previews and logs are never copied. "Keep as a sample" (the Make menu, the tool
`save_as_sample`, `POST /api/projects/<folder>/sample`) is open to anyone who can open the project, needs a finished full
video, builds the new folder beside the old one and moves it into place, so keeping a project again replaces its sample
and keeps the `youtube` link. Every logged-in user sees every sample: `GET /api/samples`, the still at
`GET /api/samples/<folder>/thumbnail.jpg`, and the start screen's "Start from a sample" row. Picking one
(`POST /api/samples/<folder>/start`, the tool `start_from_sample`) makes the user's own project from its content, with
`owner` the user, a free name (the sample's title, else "<title> 2", "<title> 3") and its made files copied into the new
project's `media/`; the sample never changes.

## The templates of the video styles

A video style can bring a template, `agent-context/styles/examples/<style>/template/`: a `project.json` with every scene of
the style and a `media/` folder of grey cards. Each of its tastes can bring its own, beside or instead of the style's, in
`agent-context/styles/examples/<style>/tastes/<taste>/template/`. It is the same folder the skill copies for a new video,
so the page and the agent start from one file. `GET /api/video-templates` reads every such folder on each call, one entry
each with its `styleName` and `tasteName` ("" for the style's own), and the start screen's "Start from a template" row
draws each one's first scene with the small-picture service, which finds the template's pictures by the item's
`videoTemplate` and `videoTemplateTaste`. Picking one (`POST /api/video-templates/<style>/start` with `{taste}`, the tool
`start_from_video_template {template, taste?}`) makes the user's own project the way a sample does, named without the
ending ": template", with `videoStyle` set to the template's style and `taste` to its taste (no `taste` for the style's
own template). The project store keeps `taste` wherever it keeps `videoStyle`, since it keeps every field of a project;
every build check of a design setting (the style check, the background music, the closing question's own scene, the
scene titles) reads one workflow, compiled from the project's concept, `videoStyle` and `taste` in
`studio_project_service._compile_project_workflow`, so a setting a style or a taste changes counts; it also finds the
level each design setting comes from (the lowest level that changed it), and each refusal names it in words ("the
concept who-is", "the style who-is-actor", "the taste vacation of the style who-is-place"). That function also
refuses, once for the whole build, a style that does not exist (naming the concept's styles), a taste with no style and
a taste the style does not have (naming the style's tastes). A ready-made scene
(`studio/scene_templates/`) is another thing: one scene put into an open project.

## The live view

The page shows a scene on the stage (a dark backdrop that takes the middle) by loading its tool's own page
(`media-vibe-studio/renderer_web/templates/<template>.html`) in a frame at the video's real size, scaled to fit, then calling `D2V.loadScene(timeline, style)` and `D2V.seek(second)` on it, as d2v's
renderer does in headless Chromium. Each change rebuilds the timeline half a second after the last keystroke; an
answer that comes back after a newer build started is dropped, so a slow old answer never replaces the newer board. A
new timeline loads a fresh page, since a template page builds its scene once. An animation is shown at its end second, when
its actions have played. A picture d2v resolved to a file path under the repository is handed to the page as the same
path from the server's root. While a scene cannot be built, the frame keeps the last page of the same tool that could be,
dimmed, with the problem over it said in the content form's labels; when the checker's finding and the page's own error are both
there, the two notes stack one under the other. On a phone the view is hidden while Details shows, and a tool's page drawn then
measures its texts in a box with no width, so when the view is first shown after such a drawing the page is made again at its real
size (`data-page-state` is `loading` meanwhile). The avatar is drawn by the studio over the frame (its
face picture in a circle), not by the template.

A tap or a click on the stage puts the cursor in the form box of what was tapped. The chalkboard's page marks each piece
it draws with `data-piece` (`cell:<id>`, `sentence:<id>`, `arrow:<from>-><to>`, `heading:<part>`, `title`, ...); the
frame has the studio's own origin, so `findPieceAt` (`stage_text.js`) reads the frame's pieces directly and takes the
piece whose chalk lies nearest the point, within 22 screen pixels (40 for a finger on an arrow or a drawn line, which are
thin); a piece drawn at this moment of the timeline wins over
one not drawn yet, a piece not drawn yet is picked only by a tap inside its own box (nothing shows where it stands), and a
tap inside a word's or a diagram's box counts as 6 screen pixels from it, so an arrow drawn over a diagram is still picked. `findBoardItemOfPiece` (`chalkboard_model.js`) names the thing of the scene it belongs to, and
the card with that `data-board-item` gets the cursor: the text box of a word, formula, sentence or part, the card's title
of a diagram or an arrow. A folded group round the card opens first. On a phone the pick stays on the View tab, so the
finger can drag it at once, and the card opens with "Open its card" under the board. The pick stays until a tap on an empty spot of the
board, on the dark stage round it (a phone's full portrait board may have no empty spot) or Escape: its card keeps a tint (`data-selected`), a white box with a dark outer line stands round every piece of it the page has drawn (dashed
while none is drawn yet at the timeline's moment), the line under the stage names it and says how to move it or why it
stays (`sayPickedLine`, `board_move.js`), and a "Picked on the board" card, kept at the top of the chalkboard form while
the form scrolls, names it too, with a button to its own card. While a thing is picked, a swipe does not change the scene. With the stage under the keyboard, the arrow keys pick
the next or previous thing the page has drawn, in the page's order. Where no piece is found (every other tool), the
words under the point are matched against the form's boxes (`listTextsAt`).

A second press on the picked word, formula or sentence itself lays a box to type in over it (`BoardTextBox.jsx`, at least
40 screen pixels tall and 220 wide, its letters 16 screen pixels): what is typed is saved as it is typed, the whole typing
is one Undo step ("Changed <name>"), Enter or a press elsewhere keeps it, and Escape puts the words back.

A picked word, formula, diagram or sentence moves: its box (`PickBox.jsx`) is dragged with a mouse or a finger, or
stepped with the arrow keys while the box has the keyboard (a hundredth of the frame, a twentieth with Shift). While it
is dragged, the page's pieces of it are shifted under the pointer, and the box snaps to the other things' edges and middles
and to the board's middle within 8 screen pixels, with a guide line where it snapped (`snapShift`). While it covers more
than 30 percent of another thing (of the smaller of the two boxes, `findCoverShare`), its box is red and the line under
the stage says it lies over another thing; the drop is never stopped. The drop writes the
thing's `at`, where the middle of its word, formula or sentence stands, as fractions of the frame's width and height
(`placeOf`, `board_move.js`; a drag stops where the thing's box meets the frame's edge, `limitShift`); the board then
leaves it out of its rows, so adding, removing or reordering other things never pushes it, and draws it there with its
frame, meaning, ring, lines and arrows. A scene saved before `at` existed may hold a `move` (a distance from the place the
board gives), which the board still draws and a new drop replaces. A thing just added under the board is placed by the
first tap on an empty spot of the board, its own box centred on the tap and kept inside the board (`placeAtTap`), and
the line under the stage says so. A drawn line moves too: a drag or an arrow key shifts all its points the same way,
kept inside the frame (`moveDrawing`, `chalkboard_model.js`). The "Picked on the board" card says where
it stands and puts it back (no `at`, no `move`); on a phone "Put it back" stands under the board too. Its "Written in"
choice (an arrow's "Drawn in") names the animation that brings the thing onto the board, or "On the board from the start",
and moves it there (`moveWritingTo`). A thing picked while it stands in another part of a wide board lies outside the frame:
no box is drawn, and the line under the stage names its part with a button to the animation whose camera shows it
(`findPartOfItem`). For a word, formula
or diagram that stands in the rows, the card shows its order and moves it to an earlier or a later row
(`shiftCellOrder`). Arrows, a part's heading and the title do not move: their places follow from other things.

A person draws on the board with the Line and Pen buttons of the add row: while one is on, a layer lies over the board
(the timeline folds away), and a drag with a mouse or a finger draws there. On letting go, `addDrawing`
(`chalkboard_model.js`) saves it in the data's `drawings` list as points in fractions of the frame (the Line keeps the two
ends, the Pen at most 40 points of the stroke), on the picked thing's part, as one Undo step, and picks it. A drawing
whose start, end or middle lands on a word, formula or sentence is written right after that thing, in the animation
that writes it, so a line under a sentence appears with the sentence (`writeAddedDrawing`); any other drawing is written
like an added thing. The board page
draws each drawing in chalk through its points (`data-piece="drawing:<id>"`, an arrow head when `arrow` is set), and a
`write` naming its id writes it like a word. A picked drawn diagram with 2D axes takes a point where a tap inside its
axes lands: the board page lays an empty box over the area between the axes that carries their numbers (`data-axes`),
`findAxesPointAt` (`stage_text.js`) turns the tap into the diagram's own numbers, and `addPlotPoint` rounds them to a
half and saves the point as one Undo step, "Point added"; the first point also writes the axes' ranges, so the axes
stay where they were drawn, and a diagram holding its most points takes no more. A picked word or sentence is ringed by "Ring it in animation N" on the Picked card and in a phone's strip: the
animation the stage shows, or the one that writes the thing when that comes later, and then the button says "(after it
is written)" (`findRingAnimation`). What a sentence's ring goes round is chosen from a row of its own words as buttons,
with "The whole sentence" first (`listRingWords`), on its card and in a phone's strip; it is saved as the sentence's
`mark_word`. A picked word, formula or sentence has "Underline it" on the Picked card,
which sets its `underline` chalk; the board draws that line under it, written with it; a card shows its "Line under it"
chalk only once it has a line. A round handle beside a picked word (right, left, above or below it, the first side that
covers no other thing, or the one that covers least on a phone's small board: `placeArrowHandle`)
is dragged to another word to draw an arrow between the two. The Arrow button of the add row turns on the same drag
from any word, formula or diagram to another; a drag that starts or ends on a row of a matrix's numbers takes that row
as the arrow's end (`M:row 2`, or `M:matrix 2 row 1` in a formula of two matrices): the board page lays an empty box
with `data-anchor` (the matrix, row and column) over each entry, and `findMatrixRowOfPiece` (`stage_text.js`) picks the
row nearest the press. An arrow whose straight line would cross a third word
standing between its ends arches over it: it leaves the first word's top, rises above the words in its way and comes
down onto the last word's top, below the row only when above would leave the board, so it never dips through a word's
meaning written under it. Every chalk box of the chalkboard form is a row of round swatches in the
board's own chalk colours (`CHALK_SWATCH_COLOURS` in `theme.js`, a test keeps them equal to the board page's), with one
for a colour of the person's own.

## Animation timing

Before a voice exists, an animation lasts its word count divided by 3.1 words a second, with 0.63 s between animations and 2 s for
an animation with no words, unless the animation carries its own `seconds` (0.5 to 15; used only while it has no words, with words
the voice decides): the fast preview and the full build then lay that many seconds of silence there, and `check_project` does not
list it as unfinished. The median pace and the mean pause were measured on 7 finished English videos' `03_timing.json`.
The server and `js/project_model.js` hold the same five numbers (pace, pause, 2 s, 0.5 s, 15 s), and
`tests/test_animation_timing.py` fails when they differ; the full build's own copy of the 0.5 and 15 is in
`src/services/studio_project_service.py`, which writes the animation's `silentSeconds` into the script for the voice phase.

An animation's actions start with its sentence's first words, never spread over the sentence: an action with no `at` starts
at 0 of the sentence, the next one 4% of the sentence later, and so on in the order written (`list_animation_events` in
`src/services/studio_project_service.py`, used by the video's build and by the live view and fast preview alike). An action
with its own `at` keeps it, and the ones written before it never start after it. A caption has no `at` and names the whole
sentence. The tools' pages bring the parts one action names in within 0.6 s of each other (`readEventStep` in
`renderer_web/kit/page_kit.js`), and what the first sentence shows with its first word is on screen from the scene's first
0.15 s, so the 2 s of silence before a video's first word never shows an empty page.

## Phone and desktop

Above 820 px wide the three panels sit side by side (250, the rest, 380 px at first; 220 and 330 px under 1200 px; the two
side panels can be dragged, folded, or hidden together in stage-only mode, and the page keeps that in the browser). At 820 px
and below, one panel shows at a time and three tabs sit at the bottom (Scenes, View, Details), each with an icon; tapping a
scene opens its view, which has its own scene stepper and a swipe across the stage; the component bar is a sheet there. In
the view the stage keeps at least 60% of the screen's height, so a finger can pick and drag a word on it, and the controls
under it scroll; the View tab always opens scrolled back to the whole board. Right under a chalkboard's board one strip
stays above the tabs: a row that never wraps and scrolls sideways (the animation stepper, then the add buttons, or while a
thing is picked "Open its card", "Put it back", Remove and "Add"), the box that writes the picked thing's words, and its
settings (`PickSheet` in `ChalkboardForm.jsx`: its chalk, "Written in" with Start and the animations' numbers, its ring
and its line). While a thing is picked the row shows its own buttons first and the add buttons after them. The board is
pinned at the top of the view at its full size, and the strip, the settings and the controls under it scroll beneath
it, so a pick never moves the board under the finger.
The top bar is one row: the project's name shrinks with an ellipsis, and Undo, Share and Make show their icons only. The
Undo notice stands at the top of the stage, and after its Undo it says "Undone: <what came back>." with no button. On a
touch screen every control of the Details panel is at least 44 px. 320 px is the smallest screen width the page supports: at 320, 390, 768, 1100 and 1440 px nothing runs past the
side of the screen.

## Tests

- `tests/test_*.py` (pytest, `studio/pytest.ini` puts `server/` on the path; `tests/conftest.py` builds the page once
  per run): the project store, the samples (`test_samples.py`), the catalogue, the animation timing, the live view's timeline and the server's API, files,
  base path and settings. Run: `.venv/bin/python -m pytest -q -c studio/pytest.ini studio/tests`.
- `tests/project_model.test.mjs` (Node's own test runner): the scene and animation changes. Run:
  `node --test studio/tests/project_model.test.mjs`.
- `tests/webmcp_tools.test.mjs` (Node's own test runner): the WebMCP tools against a fake page, a fake model context and a
  fake server. Run: `node --test studio/tests/webmcp_tools.test.mjs`.
- `tests/chalkboard_model.test.mjs` (Node's own test runner): what the chalkboard form's buttons do to a scene, the
  places of a formula's matrices, and the diagram kinds and pieces checked against the contract. Run:
  `node --test studio/tests/chalkboard_model.test.mjs`. `tests/chalkboard.e2e.test.mjs` (Playwright): every group of the
  form driven in the page at 320, 390, 768 and 1440 px, each step read back from the saved project.
  `tests/chalkboard_tap.e2e.test.mjs` (Playwright, an iPhone 13 with a finger and 1440 px with a mouse): a tap on a word
  the board drew puts the cursor in that word's card, a thing added under the board is picked and can be undone alone, a
  formula just added gets the cursor, and a picked word is dragged,
  stepped with an arrow key and put back from the "Picked" card. Run:
  `node --test --test-timeout=900000 studio/tests/chalkboard_tap.e2e.test.mjs`. `tests/chalkboard_phone.e2e.test.mjs`
  (Playwright, an iPhone 13): a picked word's chalk, "Written in" and ring set from the strip under the board with the
  board in sight, the animation stepper, the Undo notice, and the pick box back on the View tab after a change in
  Details. `tests/board_move.test.mjs` (Node's own
  test runner): what a drag or an arrow key writes into the scene. Run: `node --test studio/tests/board_move.test.mjs`.
- `tests/tool_fixes.e2e.test.mjs` (Playwright, 1280 px and a 375 px phone with touch, its own server): the text card's
  kinds, the chapter's buttons, a renamed phrase, the red line of an action that needs a target, the chalkboard's limits
  and the help lines. Run: `node --test --test-timeout=900000 studio/tests/tool_fixes.e2e.test.mjs`.
  `MVS_KEEP_BUILT_PAGE=1` runs it on the page as last built, without building again.
- `tests/start_first_tool.test.mjs` (Node's test runner): the first scene a project opens on when the start screen
  names its tool. `tests/start_first_tool.e2e.test.mjs` (Playwright, 1440 px with a mouse and an iPhone 13 with a finger,
  its own server): one click or tap on "Chalkboard" opens an empty board, "Another tool" picks a tool, "Create project"
  still opens the title card, and nothing runs past the side at 320, 390 and 1440 px. Run:
  `node --test --test-timeout=900000 studio/tests/start_first_tool.e2e.test.mjs`.
- `tests/theme.test.mjs` (Node's test runner): a changed hue changes the primary colour and the tinted greys, no scale
  holds violet, indigo or purple, text contrast, no colour code outside `theme.js`, and the base path functions. Run:
  `node --test studio/tests/theme.test.mjs`.
- `tests/studio_page.e2e.test.mjs` (Node's test runner with Playwright): builds the page, then runs the whole page in
  Chromium at 1440 x 900 and on an iPhone 13 with touch against its own servers and projects folders, the overflow
  check at 320, 390, 768, 1100 and 1440 px, the colour scheme menu, the check that nothing paints a gradient or a purple
  colour, and a second server started with `--base-path /mac/vibe-studio` that the login and an editor action go
  through. A save is awaited by the page's PUT request, since no line says "Saved". Run:
  `node --test --test-timeout=600000 studio/tests/studio_page.e2e.test.mjs`.
- `tests/test_maker.py` and `tests/details_makers.e2e.test.mjs`: the makers against `tests/fake_model_host.py`, a fake
  OpenAI-compatible host that answers sentences and flat-coloured pictures, so no real model is called; the voice is
  really spoken by Kokoro. Run: `.venv/bin/python -m pytest -q -c studio/pytest.ini studio/tests/test_maker.py` and
  `node --test --test-timeout=600000 studio/tests/details_makers.e2e.test.mjs`.
- `tests/test_full_video.py` and `tests/full_video.e2e.test.mjs`: the full video against `tests/fake_full_build.py`, a
  stand-in for d2v's build that prints the lines the build prints, makes a clip and a 2 s video, and ends as a test says
  (through, held at the face until a named pipe is written to, or the other machine not answering). Both check the
  progress, the finished video, the kept clips and the shown reason; the browser test runs at 320, 390, 768 and 1440 px in
  Chrome. Run: `.venv/bin/python -m pytest -q -c studio/pytest.ini studio/tests/test_full_video.py` and
  `node --test --test-timeout=600000 studio/tests/full_video.e2e.test.mjs`. `tests/page_checks.mjs` holds the overflow and
  colour checks the browser tests share. The program's own part is `tests/cases/test_studio_build_talking.py`.
  The stand-in can also hold with a helper program beside it, and say when it is held through a second pipe, so the
  stop tests check that both programs end.
- `tests/test_music_video.py`, `tests/music_video_model.test.mjs` and `tests/music_video.e2e.test.mjs`: the music video place
  against `tests/fake_music_video.py`, a stand-in for `mvs music-video ACTION` that prints the lines the command prints
  (the Vidu licence line for her clips, the numbered steps of the whole path), writes a small sound, clip, picture, beats
  file or scenes file where the job says, and fails or holds at a named pipe as a test says, so no model, renderer or model
  server is used. The pytest file checks the owner-only folders, the uploads, the jobs and their files, the program's
  reason for a failed one, the stop, the scenes' check and save, and the model cards against a stand-in model server; the
  Node file checks the page's plain functions; the browser test makes a music video from a song to a clip at 320, 390, 768
  and 1440 px (the last two with a mouse, the first two with touch), with the licence above her buttons, a job stopped
  while it runs and a failed job, in light and dark, and keeps its screenshots in `temp/music-video-ui/shots/`. Run:
  `.venv/bin/python -m pytest -q -c studio/pytest.ini studio/tests/test_music_video.py`, `node --test
  studio/tests/music_video_model.test.mjs` and `node --test --test-timeout=900000 studio/tests/music_video.e2e.test.mjs`.
- `tests/undo_and_stop.e2e.test.mjs` (Playwright, 1280 px and a 375 px phone with touch): each way to take back a delete,
  a tool change and a remove read back from the saved project, and the Stop of a full video held by the stand-in build.
  Run: `node --test --test-timeout=900000 studio/tests/undo_and_stop.e2e.test.mjs`.
- `tests/test_thumbnails.py` (pytest): the small pictures of scenes: drawn once and not again, one for each look and accent,
  a changed title draws a new one and a changed avatar does not, an undrawable scene gives its reason while the others are
  drawn, a bad key is refused. `tests/round15_model.test.mjs` (Node's test runner): the timeline's numbers, the tool groups
  (every tool in exactly one), the bar's tools and how long ago a project changed.
  `tests/stage_round15.e2e.test.mjs` (Playwright, 1440, 768, 375 and 320 px, light and dark, reduced motion): the stage, the
  panels, the movement, the pictures, the tool cards, the start screen, the timeline, the looks, the phone's stepper, the
  Make summary, the avatar's drag, the bar's order, Back and the address, the login's stage, no sideways scroll, and the
  screenshots of `temp/round15-shots/`. Run: `node --test --test-timeout=900000 studio/tests/stage_round15.e2e.test.mjs`.

## Limits of what is built

Only the 42 web templates are tools: the 16 Manim templates have no page to show live. The studio makes the request
folder for the agent, the fast preview and the full video with the talking face (made on another machine the local settings name, so it needs one of
them to answer; the build never falls back to a still photo). A
`run --request` on the exported folder follows `studio-project.json`: d2v writes the owner's scenes, words, actions and
avatars as the run's plan, so the skill's agent is asked only the scene reviewer, the final critic and the picture
workers; the request's worker sections stay in the folder for a reader and are not sent to a planner, scriptwriter or
director. The preview's Kokoro voice is English only; a language Kokoro lacks uses d2v's voice for
it.
