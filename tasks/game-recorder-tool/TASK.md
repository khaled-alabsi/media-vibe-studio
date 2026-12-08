# Game recorder tool

**Parent:** `~/.agents/skills/AGENTS.md`

## Start here

The owner asked on Telegram (thread #2, task `video-maker`) at 2026-12-08 11:02 for research first, plan later.
Research is done (below). Next step waits for the owner's choice.

## Objective

Record the owner playing a game (in the browser or a desktop game) with the game picture, the game sound, the
owner's face and the owner's voice each saved as its own track, in sync, so the face can later become an avatar and
the voice a TTS voice. Free, open source, and working on several operating systems. If no tool does it, build one.

Reached when: one recording session gives four synced tracks (game video, game sound, face video, voice) on the Mac,
and the same setup works on Windows.

## Sub-objectives

1. Research existing open source tools: done 2026-12-08 11:02.
2. Owner picks the route: pending.
3. Set up and test one recording on the Mac: pending.
4. Test on Windows: pending.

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

None yet.

## Trace

- 2026-12-08 11:02: research done, sub-objective 1.

## Todo

1. [done] Research free open source recorders, owner's words: "First do the research and come back to me with
   result." (2026-12-08 11:02)
2. [pending, waits for the owner] Make a plan for the tool.
