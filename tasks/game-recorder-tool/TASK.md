# Game recorder tool

**Parent:** `~/.agents/skills/AGENTS.md`

## Start here

The owner asked on Telegram (thread #2, task `video-maker`) at 2026-12-08 11:02 for research first, plan later.
Research is done (below). Next step waits for the owner's choice.

## Objective

Record the owner playing a game (in the browser or a desktop game) with the game picture, the game sound, the
owner's face and the owner's voice each saved as its own track, in sync. Free, open source, and working on several
operating systems. If no tool does it, build one.

Then, when the owner wants, replace his face completely with a generated avatar, in the owner's words (2026-12-08
11:05): "Sometimes I want to remove my face completely and build one my own with some model, avatar model, lips sync
model. ... I already have the voice from the voice channel, then I will transform it into a text and then ... give it
to some model that do lips sync and we will do the avatar." The voice may also be replaced by a TTS voice.

The pipeline the owner described:

1. Record: game video, game sound, face video, voice, each its own track, synced.
2. Voice track to text with a speech model (with word times, so the avatar stays in sync).
3. Optional: the text read by a TTS voice in place of the owner's voice.
4. A lip-sync model drives an avatar from the voice (the owner's or the TTS one).
5. The avatar video goes where the face was, over the game video, in sync.

Reached when: one recording session on the Mac gives the four synced tracks, the same setup works on Windows, and
one test clip shows the game with an avatar whose lips follow the voice, in place of the owner's face.

## Sub-objectives

1. Research existing open source recorders: done 2026-12-08 11:02.
2. Owner picks the recording route: pending.
3. Set up and test one recording on the Mac: pending.
4. Test the recording on Windows: pending.
5. Voice track to text with word times: handed to agent cedar-lynx #8, task internal/tasks/recording-concept.
6. Research open source avatar and lip-sync models that run on this Mac or the PC: handed to #8, same task.
7. One test clip: game plus lip-synced avatar in place of the face: handed to #8, same task.
   This task keeps the recording setup, sub-objectives 2 to 4. #8 uses the owner's first recording in
   ~/Movies/game-recorder/ (game 2026-12-08 11-27-08 and its split files): never delete or move those files.

## Research result

**Best match: OBS Studio with the Source Record plugin.** Both free, open source (GPL), Windows, macOS, Linux.

- OBS records up to 6 audio tracks in one MKV file: game sound on one track, microphone on another. Video editors
  import each track; MKVToolNix extracts them to files.
- On macOS 13+ (OBS 30+), "Application Audio Capture" takes only the game's sound.
- Source Record (by Exeldro, v0.5.0, OBS 31 support) writes one source, such as the webcam, to its own video file
  while the main recording runs, so game and face are two files from the same clock.
- OBS can be driven from scripts through obs-websocket (built into OBS since version 28), so this repository can
  start and stop a recording.
- Known faults of Source Record: crashes reported when OBS closes during a recording, and audio is all sounds or one
  track only. Workaround: face file without audio, voice from the OBS audio track.

**Avatar from the face (later, from the face file):**

- Kalidoface 3D: browser, VRM avatar, open source, works on any system.
- OpenSeeFace: open source face tracker that sends tracking data; base of VSeeFace and others.
- SnekStudio: open source, cross-platform, VRM 0.0 models.

**Other recorders checked, weaker:** OpenShot (separate files, no system sound on macOS), OpenScreen and Recordly
(cross-platform, no separate webcam track confirmed), vokoscreenNG (separate mic and system sound, platforms not
confirmed).

Sources: obsproject.com/kb/multiple-audio-track-recording-guide, github.com/exeldro/obs-source-record,
obsproject.com/forum/resources/source-record.1285, obsproject.com/kb/macos-desktop-audio-capture-guide,
github.com/emilianavt/OpenSeeFace, github.com/JT5D/kalidoface-3d, github.com/ExpiredPopsicle/SnekStudio.

## Anti-patterns

- Asking OBS for its display list over the remote control (GetInputPropertiesListPropertyItems on the screen
  source) crashed OBS 33; read the display ID from macOS instead.
- The Source Record filter with x264 crashed OBS 33 when a recording started; use the Mac's hardware encoder.
- OBS sees a new screen recording permission only after it is quit and opened again.

## Trace

- 2026-12-08 11:02: research done, sub-objective 1.
- 2026-12-08 11:05: avatar and lip-sync goal added, sub-objectives 5 to 7.

## Todo

1. [done] Research free open source recorders, owner's words: "First do the research and come back to me with
   result." (2026-12-08 11:02)
2. [pending, waits for the owner] Make a plan for the tool.
4. [doing] Owner's go (2026-12-08 11:07): "download it, set up it and make it ready for me and We create some test
   scenario." Pick a game from the Haiku game benchmark in bench-lab. Record game, game sound, face (later a circle,
   small, bottom corner) and voice ("wow nice game"). Then check the tracks are separate, replace the voice with
   another voice, and maybe the face with an avatar.
   4.1 [done 11:11] OBS 33.0.3 in ~/Applications (brew --appdir, since /Applications needs a password) and Source
       Record 0.5.0 unpacked into ~/Library/Application Support/obs-studio/plugins.
   4.2 [done 11:11] Snail Sprint, served at http://127.0.0.1:8602/ (by a node process already running, pid 25374).
   4.3 [done 11:21] OBS scene built by `scripts/game_recorder_obs.py setup --game-app Firefox`. A 6 s test gave
       `game ....mkv` (h264 1668x1080 + 3 aac tracks) and `face ....mkv` (h264 1920x1080), both 5.717 s; frames
       looked at: the whole screen, and the owner's face. Test files deleted.
   4.4 [doing] Owner recorded 2026-12-08 11:27, 144.8 s (game and face files differ by 0.005 s). Split: game sound
       max -13.9 dB, voice max -4.3 dB. Leak of game sound into the voice track not checked yet. Countdown changed
       from beeps (owner did not hear them) to spoken "3, 2, 1, recording" at 11:30.
   4.5 [pending] Replace the voice with a TTS voice.
   4.6 [pending, maybe] Replace the face with an avatar.
   4.7 [doing, draft at docs/game-recorder.md, checked once the scene runs] Setup document, owner's words (2026-12-08 11:07): "create alongside a setup document. So if I want to
       repeat the whole step again, set up on a new PC ... all the step are there ... I can do it myself."
3. [done] Create a task with everything explained, owner's words: "Please create a task with everything that I
   explained." (2026-12-08 11:05)
