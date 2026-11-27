# media-vibe-studio

media-vibe-studio turns a topic or a Markdown document into a narrated educational MP4 with animated diagrams.
A language model writes only data (an outline, the narration and a description of each scene), and local programs
make every pixel and every sound: local voices speak, Graphviz lays out the diagrams, Manim and a web renderer
(Playwright with GSAP) animate them, and FFmpeg joins the scenes.

> **Work in progress.** The code is moving into this repository step by step. Until it is here, this repository holds
> the documentation and the contribution guide. The commands below use `mvs`, the command the packaged program will
> have.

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
  `vibe2video` skill (`.claude/skills/vibe2video/SKILL.md`) while the program still speaks, draws and joins.
- **A web studio.** A page for building a video scene by scene, with the scenes on the left, a live view in the
  middle and the scene's details on the right (`studio/`).

## Requirements

| | macOS (Apple Silicon) | Windows |
|---|---|---|
| Python | 3.12 | 3.12 |
| Tools | FFmpeg, Graphviz, Cairo, Pango, pkgconf, Node.js, LaTeX (only for the `equation` template) | FFmpeg, Graphviz, Node.js, MiKTeX (only for the `equation` template) |
| Model host | LM Studio, Ollama, llama.cpp or a hosted API | the same |
| Also | | Smart App Control off and the current Microsoft Visual C++ Redistributable |

The Windows steps were tried on Windows 11 with an NVIDIA GPU. What works only on macOS: custom scene code (it runs
under `sandbox-exec`), the MLX image models, and the Apple-GPU talking presenter. On Windows the presenter's clips
come from an NVIDIA card.

You also need disk space for the models: the voices, the cut-out model and the font are downloaded once, and image
and presenter models are large (the standard setup of skill mode is 33.56 GB). Check your free disk first.

## Install (macOS)

```bash
brew install python@3.12 ffmpeg graphviz cairo pango pkgconf node
brew install --cask basictex                  # for the equation template
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
mvs fetch-assets
npm ci
npx playwright install chromium
```

Windows steps (winget and PowerShell, with no administrator needed for most tools) come with the installation guide.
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
- More guides follow as the code moves in: installation (macOS and Windows), making and fixing a video, step by
  step, settings, request folders, making a video through an agent, technology choices, and limitations.

## Contributing

Bug reports, ideas and pull requests are welcome. Read [CONTRIBUTING.md](CONTRIBUTING.md) first, and follow the
[Code of Conduct](CODE_OF_CONDUCT.md). Report a security problem as [SECURITY.md](SECURITY.md) says.

## License

media-vibe-studio is free software under the [GNU Affero General Public License v3.0](LICENSE). You may use, change
and share it. If you share a changed version, or run one as a service for others, you must publish its source code
under the same license. For use under other terms, open an issue to ask for a commercial license.

The tools, voices and models that media-vibe-studio uses have their own licenses; read them before you use a video
commercially.
