# The Studio

The Studio is a web page where you build a video scene by scene and watch each scene while you edit it.

It shows the scenes on the left, the live view of the chosen scene in the middle, and the scene's words,
content, and settings on the right. On a phone these become tabs.

## Start it

Every command runs from the repository root. Build the page once, then start the server.

```bash
npm run build:studio
.venv/bin/python studio/server/studio_server.py
```

The Studio then answers at http://localhost:8790.
To run it in a container, see [Running in a container](https://khaled-alabsi.github.io/media-vibe-studio/container/).

Log in with the user name `admin` and the password `admin`.
To give other people their own logins, save their names and passwords in a JSON file,
like `{"anna": "her-password"}`, and start the server with `--users-file` and that file's path.
The `admin` login then stops working.

| Option | Environment variable | Default |
| --- | --- | --- |
| `--host` | `MVS_HOST` | `127.0.0.1` |
| `--port` | `MVS_PORT` | `8790` |
| `--projects-dir` | `MVS_PROJECTS_DIR` | `output/studio-projects` |
| `--users-file` | `MVS_USERS_FILE` | None, and only `admin` logs in |
| `--base-path` | `MVS_BASE_PATH` | None, for a Studio served under an address like `/studio/` |

## Make a project

On the start screen, pick New project, name it, and choose its kind.
A Short project is tall, 1080 x 1920, up to about 90 seconds, for phones.
A Long project is wide, 1920 x 1080, and runs for minutes.

The project opens with a title card and the avatar in a circle.
Add a scene, pick its tool by subject or by search, and it plays with example content that you then change to your own.
Each project belongs to you alone until you share it from the top bar with other users.
Every change is saved as you type, and Undo takes back the last 30 changes.

To let the language model plan the video, write what it is about on the start screen, or use Draft for me.
It proposes a tool, a title, and the words of each scene, and you keep, change, or drop each row.
This needs a model host that answers, set by `MVS_LM_URL`, `MVS_LM_MODEL`, and `MVS_LM_API_KEY`.
Without them the Studio uses `lmstudioBaseUrl` from your [settings](https://khaled-alabsi.github.io/media-vibe-studio/settings/).

## Build a scene

Each scene has a tool, which is one of the [scene templates](https://khaled-alabsi.github.io/media-vibe-studio/templates/), and its content.
The content form changes with the tool. A table has cells, a chalkboard has handwriting and arrows,
and a diagram has nodes.

A scene's words are a list of animations. Each animation is one sentence the voice says,
with a mood and with the actions that happen while it is spoken, and the picture changes when the next one starts.
An empty animation is a pause.

The voice tab's "The speech model" menu picks the model that speaks: the usual voices, Chatterbox, VelvetVoice or
ZONOS3-Mini. Chatterbox and ZONOS3-Mini can copy a voice from a sound you upload, and the model server keeps it, so the
menu lists it as "Copy of <name>" the next time. A model downloads its files the first time it speaks, which takes a few
minutes.

Each scene can also have its own look, and an avatar, which is a face in a circle or none.
The face and the look can be set once for the whole project instead.

## Make the video

The Make menu holds three ways to a finished video.

- **Fast preview:** a small MP4 with a quick English voice, no avatar, and no model.
  It is the quickest way to check the timing, and it can preview the chosen scene alone.
- **Full video:** the whole video at full size, with the avatar speaking in the shape and place you chose.
  It runs on the Studio's computer, and you can close the dialog while it runs, open it again, and stop it.
- **Export for the agent:** a request folder and the whole project, as a folder and as a zip,
  for an agent that makes the video through the [agent skill](https://khaled-alabsi.github.io/media-vibe-studio/agent-skill/).
  The same folder runs from the command line with `mvs run --request`.

The Full video and the command line use the same programs. A finished project also builds from a terminal,
without opening the Studio.

```bash
mvs build --project output/studio-projects/<project folder>/project.json --talking
```

Both the Fast preview and the Full video need the voice, and a Full video with a presenter needs the other
[model servers](https://khaled-alabsi.github.io/media-vibe-studio/installation/) too.

## Let an agent drive the Studio

The Studio offers its tools to an AI agent that runs in your own browser (WebMCP).
The agent works as you, in the project you have open, and you see each change appear.

Chrome 146 or later has WebMCP behind the flag `chrome://flags/#enable-webmcp-testing`.
Any other browser needs an extension that reads WebMCP tools, like the MCP-B extension.
Then ask the agent to read the Studio's guide with `get_studio_guide` before it builds a video.
