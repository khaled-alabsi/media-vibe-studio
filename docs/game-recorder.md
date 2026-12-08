# Game recorder: game, game sound, face and voice as separate tracks

This page sets up a recording of you playing a game where the game picture, the game sound, your face and your voice
each land in their own track or file, all from one clock, so you can later put your face in a small circle, swap it
for an avatar, or swap your voice for a TTS voice. It uses two free, open source programs that run on macOS, Windows
and Linux: [OBS Studio](https://obsproject.com/) and its
[Source Record](https://github.com/exeldro/obs-source-record) plugin.

One recording gives you two files in the recording folder:

| File | What it holds |
|---|---|
| `game <date> <time>.mkv` | the game picture, with three sound tracks: 1 = game sound and voice mixed, 2 = game sound only, 3 = your voice only |
| `face <date> <time>.mkv` | your camera, started and stopped with the main recording |

## 1. Install on a Mac

Install OBS into your own Applications folder, which needs no administrator password:

```bash
mkdir -p ~/Applications
brew install --cask obs --appdir="$HOME/Applications"
```

Install the Source Record plugin into your own OBS plugin folder (the `.pkg` installer would ask for a password, so
unpack it instead). Take the newest version from the
[releases page](https://github.com/exeldro/obs-source-record/releases); `arm64` is for Apple chips:

```bash
mkdir -p /tmp/source-record && cd /tmp/source-record
curl -L -o source-record.pkg https://github.com/exeldro/obs-source-record/releases/download/0.5.0/source-record-0.5.0-macos-arm64.pkg
pkgutil --expand-full source-record.pkg expanded
mkdir -p "$HOME/Library/Application Support/obs-studio/plugins"
cp -R "expanded/source-record.pkg/Payload/Library/Application Support/obs-studio/plugins/source-record.plugin" \
      "$HOME/Library/Application Support/obs-studio/plugins/"
```

Turn on OBS's remote control without a password, so the setup script below can build the scenes. Run this while OBS
is closed:

```bash
mkdir -p "$HOME/Library/Application Support/obs-studio/plugin_config/obs-websocket"
cat > "$HOME/Library/Application Support/obs-studio/plugin_config/obs-websocket/config.json" <<'EOF'
{"alerts_enabled": false, "auth_required": false, "first_load": false, "server_enabled": true, "server_password": "", "server_port": 4455}
EOF
```

Open OBS once from `~/Applications/OBS.app` and allow the camera and the microphone when macOS asks. Screen
recording is not asked for: switch OBS on yourself in System Settings, Privacy and Security, Screen and System Audio
Recording, then quit OBS fully and open it again, since OBS sees the permission only after a restart. OBS's log
(Help, Log Files) says `Permission for screen capture granted` once it works.

## 2. Install on Windows

```powershell
winget install OBSProject.OBSStudio
```

Then run `source-record-<version>-windows-installer.exe` from the
[releases page](https://github.com/exeldro/obs-source-record/releases). In OBS, open Tools, WebSocket Server Settings,
tick "Enable WebSocket server" and untick "Enable Authentication".

The setup script below builds the Mac scene only. On Windows, build the same scene by hand, as section 4 describes,
with "Application Audio Capture (BETA)" for the game sound and "Video Capture Device" for the camera.

## 3. Build the OBS scene with the script

With OBS open, run this from the repository root, naming the app the game plays in (the browser for a web game, or
the game itself):

```bash
.venv/bin/python scripts/game_recorder_obs.py setup --game-app Firefox
```

Add `--camera "<part of its name>"` when the Mac has more than one camera, and `--folder <path>` to record somewhere
other than `~/Movies/game-recorder`. The script prints which track each sound goes to, so you can check it before you
record. Running it again updates the same scene instead of adding a second one.

Quit OBS and open it again after the first run, since OBS reads the recording settings (MKV with three sound tracks)
only when it starts. Both recorders use the Mac's hardware video encoder, because the face recorder with OBS's
default x264 encoder crashed OBS the moment a recording started.

## 4. What the scene holds

Since your face must stay out of the game picture so you can replace it later, OBS shows two scenes:

| Scene | Source | Goes to |
|---|---|---|
| Game recording | Game screen (the main display, fitted to the picture) | the picture of the main recording |
| Game recording | Game sound (the game's app only) | tracks 1 and 2 |
| Game recording | My voice (the default microphone) | tracks 1 and 3 |
| Face camera | Face camera, with the "Face recorder" filter | the face file |

To build it by hand, add the sources above and then:

1. In Edit, Advanced Audio Properties, tick tracks 1 and 2 for Game sound, tracks 1 and 3 for My voice, and no track
   for any other sound.
2. In Settings, Output, set Output Mode to Advanced, and on the Recording tab choose the MKV format and tick tracks
   1, 2 and 3.
3. Right-click Face camera, choose Filters, add "Source Record", and set Record Mode to "Recording" and the same
   folder.

## 5. Record

1. Start the game, for example Snail Sprint from the bench-lab game benchmark:
   `node serve.mjs 8602` in its folder, then open `http://127.0.0.1:8602/` in the browser you named.
2. In OBS, choose the Game recording scene and press Start Recording, or run
   `.venv/bin/python scripts/game_recorder_obs.py start` to hear "3, 2, 1, recording" before it starts.
3. Play and talk.
4. Press Stop Recording (or run `scripts/game_recorder_obs.py stop`) before you close OBS, since the plugin can crash
   when OBS closes during a recording.

## 6. Check and split a recording

This writes the game picture, the game sound and your voice of one recording as three files beside it:

```bash
.venv/bin/python scripts/game_recorder_obs.py split "$HOME/Movies/game-recorder/game 2026-12-08 11-30-00.mkv"
```

It refuses a recording with fewer than three sound tracks. The face file is already on its own. Play the voice file
alone to check no game sound leaks into it; when it does, the microphone hears the speakers, and headphones fix it.
