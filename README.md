# media-vibe-studio

media-vibe-studio turns a topic or a Markdown document into a narrated educational MP4 with animated diagrams.

A language model writes the outline, the narration and each scene's content, and programs on your own computer make
every picture and every sound.

## What it makes

Each picture below is a few seconds of a scene the program drew, shown here without its narration and subtitles.

| | |
|---|---|
| ![A presenter speaks full screen, then moves into a circle beside a table](docs/demos/talking-presenter.webp) | ![A neural network drawn layer by layer, its signals lighting up](docs/demos/neural-network.webp) |
| **A talking presenter**: she opens full screen, then explains from a circle beside the scene. | **Neural networks**: a forward pass from the inputs to the probability of each class. |
| ![A matrix bends the plane and its eigenvectors keep their line](docs/demos/transform-plane.webp) | ![A convolution filter sliding over an image](docs/demos/cnn.webp) |
| **Linear algebra**: a matrix bends the plane, step by step. | **Convolution networks**: a filter sliding over a picture. |
| ![Words written in chalk on a blackboard, joined by arrows](docs/demos/chalkboard.webp) | ![Two characters walking through a 3D forest](docs/demos/scene-3d.webp) |
| **A chalkboard**: handwriting, arrows and circles drawn live. | **3D scenes**: characters walking through a 3D world. |
| ![Two cartoon hosts presenting a rocket](docs/demos/hosts.webp) | ![A task split into four parts, each a card with an icon, in an 8-bit arcade look](docs/demos/task-split-arcade.gif) |
| **Two hosts**: two 3D characters present the subject between them. | **A task split into parts**: a whole, a card with an icon for each part, in a retro arcade look. |

## Build it in the Studio

The Studio is a web page where you build a video scene by scene: the scenes on the left, the live view in the
middle, each scene's words and content on the right.

| | |
|---|---|
| ![Clicking through the scenes of a project in the Studio, then playing one](docs/demos/studio-browse.webp) | ![Typing a new chapter title in the Studio while the live view follows](docs/demos/studio-edit.webp) |
| **Walk through a project**: pick a scene, see it, play it. | **Change a scene**: the live view follows as you type. |

![Making a new project, picking the chalkboard from the tool list and playing it](docs/demos/studio-new.webp)

**Start a new video**: name it, pick a tool by subject or by search, and the scene plays with example content you
then make your own.

## Use cases from the command line

| You want | Run |
|---|---|
| A 90-second phone video on a topic | `mvs --topic "How a coffee order flows" --about-duration 90 --output output/coffee.mp4` |
| A wide YouTube lesson from your notes | `mvs run --document notes.md --format landscape --output output/notes.mp4` |
| The same lesson in German | `mvs run --document notes.md --language de --output output/notes-de.mp4` |
| Your own scenes, words and pictures | `mvs new-request input/coffee`, fill it in, then `mvs run --request input/coffee --output output/coffee.mp4` |
| One scene redone after a change | `mvs run --output output/coffee.mp4 --item <scene-name>`, then `--phase 6` |

## Features

- **Topic or document in, MP4 out.** Give a topic ("How Apache Kafka works") or a Markdown or text file, and get a
  video with narration, a soft subtitle track and an `.srt` file.
- **Other outputs.** A video without a voice, one scene as an MP4 or a looping GIF, or one still PNG picture.
- **Tall and wide formats.** Tall (1080 x 1920) for Shorts, TikTok and Reels is the default; wide (1920 x 1080) with
  `--format landscape`.
- **Scene templates drawn by Manim and by web pages.** Diagrams, sequence charts, flowcharts, code, tables, plots,
  maps, 3D scenes, data structures and more.
- **Local voices in three languages.** English (Chatterbox, or Kyutai's English Pocket TTS, which can also copy a voice
  from a recording), German (Piper) and Turkish (Pocket TTS Turkish), each with subtitles in that language. The
  Studio also offers ZONOS3-Mini, which speaks in a mood, and lets you upload a sound for Chatterbox
  and ZONOS3-Mini to copy.
- **A talking presenter.** A face speaks each scene's narration in a round frame. A draft shows her as a still
  portrait, and a final version animates her.
- **Pictures from libraries first.** Icons, 3D objects, stickers and props come from libraries that the program
  fetches, then a photo search with the credit kept for the video's description (never drawn on the screen), then an image model.
- **A run that finishes.** Every scene is checked for cut or overlapping text before it is kept. A scene that fails
  all its tries becomes a plain text card, and the rest of the video still comes out.
- **Resume and redo.** A stopped run continues with `--resume`, and one scene can be redone with `--item`.
- **Request folders and step by step.** Write your own brief with pictures, or approve each step (content, plan,
  direction, each scene, finish) before the next one is made.
- **Many model hosts.** LM Studio, llama.cpp, any OpenAI-style URL (Ollama too), Gemini and OpenRouter.
- **No model of its own, if you prefer.** An agent such as Claude Code can answer every worker request through the
  agent skill in [`skill/media-vibe-studio/SKILL.md`](skill/media-vibe-studio/SKILL.md) while the program still speaks, draws and joins.
- **A web studio.** A page for building a video scene by scene, with the scenes on the left, a live view in the
  middle and the scene's details on the right (`studio/`).
- **Songs and music videos from a phone.** A second page picks a music style, sings a song from its boxes and
  words, and draws its video ([`song-studio/`](song-studio/README.md)).

## Requirements

| | macOS (Apple Silicon) | Windows | Linux |
|---|---|---|---|
| Python | 3.12 | 3.12 | 3.12 |
| Tools | FFmpeg, Graphviz, Cairo, Pango, pkgconf, Node.js, LaTeX (only for the `equation` and `plot` templates) | FFmpeg, Graphviz, Node.js, MiKTeX (only for the `equation` and `plot` templates) | FFmpeg, Graphviz, Cairo and Pango with their headers, pkg-config, a C compiler, Node.js, TeX Live (only for the `equation` and `plot` templates) |
| Model host | LM Studio, llama.cpp, Ollama's OpenAI-style URL or a hosted API | the same | the same |
| Also | | the current Microsoft Visual C++ Redistributable | |

- **Tried on:** macOS on Apple Silicon, and Windows 11 with an NVIDIA GPU. Linux is not tried yet.
- **macOS only:** custom scene code, the MLX image models, the Apple-GPU presenter.
- **Presenter on Windows and Linux:** needs an NVIDIA card.
- **Disk:** about 34 GB for the standard model set.

## Install (macOS)

```bash
brew install python@3.12 ffmpeg graphviz cairo pango pkgconf node
brew install --cask basictex                  # for the equation and plot templates
python3.12 scripts/setup_environment.py       # everything else, in one command
source .venv/bin/activate
```

`scripts/setup_environment.py` makes the `.venv/`, installs the program and its `mvs` command, the Node libraries,
the browsers, and the fonts, icons and map data `mvs fetch-assets` downloads. It names any system tool still missing,
with the line that installs it. Run it again after a pull that changes what the program needs.

## Install (Linux)

On Debian 12 or Ubuntu 24.04 (both ship Python 3.12; Node.js 20 or newer comes from nodejs.org when your
distribution's is older):

```bash
sudo apt-get install python3.12 python3.12-venv ffmpeg graphviz libcairo2-dev libpango1.0-dev pkg-config \
    build-essential nodejs npm
sudo apt-get install texlive-latex-base texlive-latex-extra   # for the equation and plot templates
python3.12 scripts/setup_environment.py       # the same one command; it installs Chromium's libraries too
source .venv/bin/activate
```

- **Windows:** the steps, with winget and PowerShell, are in the [installation guide](site/pages/installation.md).
- **Container:** to run it with Podman or Docker, read [docs/container.md](docs/container.md).

The models come in three groups:

- **Replaceable, one URL each.** The language model comes from LM Studio, llama.cpp, Ollama's OpenAI-style URL or a
  hosted API. Voices, pictures and voice-to-text come from [mvs-sp](https://github.com/khaled-alabsi/mvs-sp), a server of
  its own that you install and start (`mvs-sp serve-models`) on the computer that holds those models, or from any provider
  that answers the same request.
- **The cut-out of a photo.** It asks mvs-sp's BEN3 first (`providers.background_removal.url`), and uses a
  4 MB model that runs on the processor, in the program and in the image, when no server is set or it does not answer.
  The small model's weights come with `mvs fetch-assets`.
- **Places named in words, and drawings made from a picture, on a Mac.** A mark that names its place in words ("the
  left engine") is placed by Molmo 3 (`providers.pointing.url`), and an `svg_drawing` scene gets its drawing from
  Unlimited SVG (`providers.svg_drawing.url`). Both run on mvs-sp on a Mac, and a scene that needs one is
  refused while its URL is not set.
- **The presenter, optional.** A video model that turns a portrait and the narration into a talking clip. It needs a
  graphics card: mvs-sp answers it on such a computer, or `providers.presenter.style = "fal"` sends it to
  fal.ai.

The [settings page](site/pages/settings.md) lists, for each kind, the providers that answer it and a settings example.

Point the program at the model servers, LM Studio on the same computer by default, and check that they answer:

```bash
mvs models && mvs probe
```

## First run

```bash
mvs --topic "How a coffee order flows" --about-duration 90 --language en --output output/coffee.mp4
```

The video is `output/coffee.mp4`, with its subtitles in `output/coffee.srt`. With `--about-duration`, the video can
come out a little longer or shorter than asked, and `--duration` holds it to the length. Pass `--resume` with the
same `--output` to continue a stopped run. The [use cases](#use-cases-from-the-command-line) above show the other ways
to start.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): the phases of a run and the main folders.
- [Installation](site/pages/installation.md), on macOS, Linux and Windows.
- [Making a video](site/pages/making-a-video.md) and [fixing a video](site/pages/fixing-a-video.md).
- [Step by step](site/pages/step-by-step.md), [request folders](site/pages/request-folders.md) and
  [settings](site/pages/settings.md).
- [Making a video through an agent](site/pages/agent-skill.md).
- [Templates](site/pages/templates.md), [technology](site/pages/technology.md) and
  [limitations](site/pages/limitations.md).
- [Running in a container](docs/container.md).
- [Asset licences](NOTICE).

## Contributing

Bug reports, ideas and pull requests are welcome. Read [CONTRIBUTING.md](.github/CONTRIBUTING.md) first, and
follow the [Code of Conduct](.github/CODE_OF_CONDUCT.md). Report a security problem as
[SECURITY.md](.github/SECURITY.md) says.

## License

media-vibe-studio is free software under the [GNU Affero General Public License v3.0](LICENSE). You may use, change
and share it. If you share a changed version, or run one as a service for others, you must publish its source code
under the same license. For use under other terms, open an issue to ask for a commercial license.

The tools, voices and models that media-vibe-studio uses have their own licenses; read them before you use a video
commercially.
