# media-vibe-studio

media-vibe-studio turns a topic or a Markdown document into a narrated educational MP4 with animated diagrams.
A language model writes only data (an outline, the narration and a description of each scene), and local programs
make every pixel and every sound: local voices speak, Graphviz lays out the diagrams, Manim and a web renderer
(Playwright with GSAP) animate them, and FFmpeg joins the scenes.

## What it makes

Each picture below is a few seconds of a scene the program drew; the videos carry narration and subtitles.

| | |
|---|---|
| ![A presenter speaks full screen, then moves into a circle beside a table](docs/demos/talking-presenter.webp) | ![A neural network drawn layer by layer, its signals lighting up](docs/demos/neural-network.webp) |
| **A talking presenter**: she opens full screen, then explains from a circle beside the scene. | **Neural networks**: a forward pass from the inputs to the probability of each class. |
| ![A matrix bends the plane and its eigenvectors keep their line](docs/demos/transform-plane.webp) | ![A convolution filter sliding over an image](docs/demos/cnn.webp) |
| **Linear algebra**: a matrix bends the plane, step by step. | **Convolution networks**: a filter sliding over a picture. |
| ![Words written in chalk on a blackboard, joined by arrows](docs/demos/chalkboard.webp) | ![Two characters walking through a 3D forest](docs/demos/scene-3d.webp) |
| **A chalkboard**: handwriting, arrows and circles drawn live. | **3D scenes**: characters walking through a 3D world. |
| ![Two cartoon hosts presenting a rocket](docs/demos/hosts.webp) | |
| **Two hosts**: two 3D characters present the subject between them. | |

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
- **Local voices in three languages.** English (Chatterbox), German (Piper) and Turkish (Pocket TTS), each with
  subtitles in that language.
- **A talking presenter.** A face speaks each scene's narration in a round frame. A draft shows her as a still
  portrait, and a final version animates her.
- **Pictures from libraries first.** Icons, 3D objects, stickers and props come from libraries that the program
  fetches, then a photo search with the credit shown on screen, then an image model.
- **Checks on every answer.** Validators judge the model's answers from the files on disk, a layout check finds cut
  or overlapping text, and a vision reviewer looks at still frames. A scene that fails all its tries becomes a plain
  text card, and the run goes on.
- **Resume and redo.** A stopped run continues with `--resume`, and one scene can be redone with `--item`.
- **Request folders and step by step.** Write your own brief with pictures, or approve each step (content, plan,
  direction, each scene, finish) before the next one is made.
- **Many model hosts.** LM Studio, Ollama, llama.cpp, any OpenAI-style URL, OpenAI, Gemini, OpenRouter and Anthropic.
- **No model of its own, if you prefer.** An agent such as Claude Code can answer every worker request through the
  agent skill in [`skill/media-vibe-studio/SKILL.md`](skill/media-vibe-studio/SKILL.md) while the program still speaks, draws and joins.
- **A web studio.** A page for building a video scene by scene, with the scenes on the left, a live view in the
  middle and the scene's details on the right (`studio/`).

## Requirements

| | macOS (Apple Silicon) | Windows | Linux |
|---|---|---|---|
| Python | 3.12 | 3.12 | 3.12 |
| Tools | FFmpeg, Graphviz, Cairo, Pango, pkgconf, Node.js, LaTeX (only for the `equation` template) | FFmpeg, Graphviz, Node.js, MiKTeX (only for the `equation` template) | FFmpeg, Graphviz, Cairo and Pango with their headers, pkg-config, a C compiler, Node.js, TeX Live (only for the `equation` template) |
| Model host | LM Studio, Ollama, llama.cpp or a hosted API | the same | the same |
| Also | | Smart App Control off and the current Microsoft Visual C++ Redistributable | |

The Windows steps were tried on Windows 11 with an NVIDIA GPU. The Linux steps follow the container image's build
(Debian 12); they have not been tried on a Linux desktop yet, so a report of how they went is welcome.
What works only on macOS: custom scene code (it runs under `sandbox-exec`), the MLX image models, and the Apple-GPU
talking presenter. On Windows and Linux the presenter's clips come from an NVIDIA card.

You also need disk space for the models: the voices, the cut-out model and the font are downloaded once, and image
and presenter models are large (the standard setup of skill mode is 33.56 GB). Check your free disk first.

## Install (macOS)

```bash
brew install python@3.12 ffmpeg graphviz cairo pango pkgconf node
brew install --cask basictex                  # for the equation template
python3.12 -m venv .venv
.venv/bin/pip install -e .                    # installs the program and its `mvs` command into .venv
source .venv/bin/activate
mvs fetch-assets
npm ci
npx playwright install chromium
```

## Install (Linux)

On Debian 12 or Ubuntu 24.04 (both ship Python 3.12; Node.js 20 or newer comes from nodejs.org when your
distribution's is older):

```bash
sudo apt-get install python3.12 python3.12-venv ffmpeg graphviz libcairo2-dev libpango1.0-dev pkg-config \
    build-essential nodejs npm
sudo apt-get install texlive-latex-base texlive-latex-extra   # for the equation template
python3.12 -m venv .venv
.venv/bin/pip install -e .
source .venv/bin/activate
mvs fetch-assets
npm ci
npx playwright install --with-deps chromium
```

The Windows steps (winget and PowerShell, with no administrator needed for most tools) are in the
[installation guide](site/pages/installation.md). To run it in a container with Podman or Docker, read
[docs/container.md](docs/container.md).
Then point the program at a model host (LM Studio on the same computer is the default) and check it:

```bash
mvs models && mvs probe
```

## First run

```bash
mvs --topic "How a coffee order flows" --about-duration 90 --language en --output output/coffee.mp4
```

`--about-duration` is a wished length that the workers are told and nothing is refused for; `--duration` is a hard
length. The video is `output/coffee.mp4`, with `output/coffee.srt` beside it. Everything the run made (outline, script, audio,
each scene's description, clips and checks) is in `output/coffee/`.

More ways to start:

```bash
mvs run --document notes.md --output output/notes.mp4          # teach a document
mvs new-request input/coffee                                   # write your own brief, then:
mvs run --request input/coffee --output output/coffee.mp4
mvs run --output output/coffee.mp4 --resume                    # continue a stopped run
mvs run --output output/coffee.mp4 --item <scene-name>         # redo one scene, then add --phase 6
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md): the phases of a run and the main folders.
- [Installation](site/pages/installation.md), on macOS and Windows.
- [Making a video](site/pages/making-a-video.md) and [fixing a video](site/pages/fixing-a-video.md).
- [Step by step](site/pages/step-by-step.md), [request folders](site/pages/request-folders.md) and
  [settings](site/pages/settings.md).
- [Making a video through an agent](site/pages/agent-skill.md).
- [Templates](site/pages/templates.md), [technology](site/pages/technology.md) and
  [limitations](site/pages/limitations.md).
- [Running in a container](docs/container.md).
- [Asset licences](NOTICE).

## Contributing

Bug reports, ideas and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first, and follow the
[Code of Conduct](CODE_OF_CONDUCT.md). Report a security problem as [SECURITY.md](SECURITY.md) says.

## License

media-vibe-studio is free software under the [GNU Affero General Public License v3.0](LICENSE). You may use, change
and share it. If you share a changed version, or run one as a service for others, you must publish its source code
under the same license. For use under other terms, open an issue to ask for a commercial license.

The tools, voices and models that media-vibe-studio uses have their own licenses; read them before you use a video
commercially.
