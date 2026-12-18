# Installation

This page gets Media Vibe Studio running on macOS (Apple Silicon), Linux, or Windows and checks that it works.

Every command runs from the repository root.
The install adds the command `mvs` to the virtual environment. Activate the environment
(`source .venv/bin/activate` on macOS and Linux, `.venv\Scripts\Activate.ps1` on Windows) so that your shell finds it.
To use Podman or Docker instead of a local install, see [Running in a container](https://khaled-alabsi.github.io/media-vibe-studio/container/).

## Install on macOS

Install the system tools with Homebrew. Manim builds against Cairo and Pango,
and LaTeX is only needed for the `equation` and `plot` templates (plot writes its axis numbers with it).

```bash
brew install python@3.12 ffmpeg graphviz cairo pango pkgconf node
brew install --cask basictex
```

Then run the setup script. It makes one virtual environment at the repository root with the pinned packages,
installs the web renderer's libraries and browsers, and downloads the fonts, voices and speech model (the image
models are left out; see "Download the models and fonts" below). It names any system tool still missing, with the
line that installs it, and the same command works on macOS, Windows and Linux. Run it again after a pull that changes
what the program needs.

```bash
python3.12 scripts/setup_environment.py
```

On the computer that serves the models (`mvs serve-models`), install their packages as well.
Chatterbox and mflux pin older packages than the other models need, and therefore come without their own dependencies.

```bash
.venv/bin/pip install -e ".[host]"
.venv/bin/pip install --no-deps chatterbox-tts==0.1.7 mflux==0.24.0
```

If `pycairo` fails to build because pkg-config cannot find `bzip2`, write this file as
`.venv/pkgconfig/bzip2.pc` and install again with `PKG_CONFIG_PATH=$PWD/.venv/pkgconfig`.

```text
prefix=/opt/homebrew/opt/bzip2
libdir=${prefix}/lib
includedir=${prefix}/include
Name: bzip2
Description: bzip2 compression library
Version: 1.0.8
Libs: -L${libdir} -lbz2
Cflags: -I${includedir}
```

The setup script already installed the web renderer's libraries and its headless Chromium.

## Install on Linux

Linux is not tried yet. On Debian 12 or Ubuntu 24.04, which both ship Python 3.12, install the system tools with apt.
Take Node.js 20 or newer from nodejs.org when your distribution's is older, and LaTeX is only needed for the
`equation` and `plot` templates.

```bash
sudo apt-get install python3.12 python3.12-venv ffmpeg graphviz libcairo2-dev libpango1.0-dev pkg-config \
    build-essential nodejs npm
sudo apt-get install texlive-latex-base texlive-latex-extra
```

Then run the same setup script as on macOS, which also installs the libraries Chromium needs.

```bash
python3.12 scripts/setup_environment.py
```

On the computer that serves the models, install their packages as on macOS, without mflux.

```bash
.venv/bin/pip install -e ".[host]"
.venv/bin/pip install --no-deps chatterbox-tts==0.1.7
```

## Install on Windows

Install the current Microsoft Visual C++ Redistributable first, as an administrator, since with an older one
Python crashes on `import onnxruntime` without a message.

```powershell
winget install -e --id Microsoft.VCRedist.2015+.x64
```

Install the system tools with winget. Python and FFmpeg install for your user alone.
Install Graphviz and Node as an administrator, since they have no per-user installer,
or unpack Node's zip from nodejs.org into `%LOCALAPPDATA%\Programs` and add that folder
to your user `Path`. LaTeX (MiKTeX) is only needed for the `equation` and `plot` templates.

```powershell
winget install -e --id Python.Python.3.12 --scope user
winget install -e --id Gyan.FFmpeg --scope user
winget install -e --id Graphviz.Graphviz
winget install -e --id OpenJS.NodeJS.LTS
```

Graphviz's installer does not add its folder to `Path`. The program finds `dot` in
`C:\Program Files\Graphviz\bin` by itself; add that folder to your user `Path` to run `dot` yourself.

If `ffmpeg` then answers "blocked by your organization's Device Guard policy",
put the real folder of FFmpeg first in your user `Path`. It is
`%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-<version>-full_build\bin`.
Open a new terminal after each `Path` change.

Run the same setup script as on macOS. It makes the virtual environment, installs the packages (the Apple-only
ones are skipped on Windows, and torch runs on the CPU there), the web renderer and its browsers, and the fonts and
voices.

```powershell
py -3.12 scripts\setup_environment.py
```

On the computer that serves the models, install their packages as well, from PyTorch's CUDA index so that torch
runs on the NVIDIA card. Since mflux runs only on macOS, Windows installs Chatterbox alone without its dependencies.

```powershell
.venv\Scripts\python.exe -m pip install -e ".[host]" --extra-index-url https://download.pytorch.org/whl/cu132
.venv\Scripts\python.exe -m pip install --no-deps chatterbox-tts==0.1.7
```

## What depends on your machine

- **macOS only:** custom scene code, the MLX image models, and the Apple-GPU presenter.
- **NVIDIA card:** the talking presenter on Windows and Linux, as shown below.

## The talking presenter on an NVIDIA card

On Windows and Linux the presenter's clips come from SoulX-FlashHead, which runs in its own Python 3.10 environment
beside the studio's. Download its code and make the environment in a folder of your choice, here
`C:\flashhead` (on Linux, use the same steps with `python3.10 -m venv` and `venv/bin/python`):

```powershell
cd C:\flashhead
curl.exe -L -o code.zip https://github.com/Soul-AILab/SoulX-FlashHead/archive/refs/heads/main.zip
tar -xf code.zip
py -3.10 -m venv venv
venv\Scripts\python.exe -m pip install torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0 --index-url https://download.pytorch.org/whl/cu128
venv\Scripts\python.exe -m pip install diffusers==0.39.0 transformers==4.57.3 "tokenizers>=0.20.3" "accelerate>=1.8.1" tqdm imageio easydict ftfy imageio-ffmpeg scikit-image loguru pyloudnorm decord librosa opencv-python-headless einops huggingface_hub
```

Download its weights, about 8 GB, into the code's `models` folder:

```powershell
cd SoulX-FlashHead-main
..\venv\Scripts\python.exe -c "from huggingface_hub import snapshot_download as d; d('Soul-AILab/SoulX-FlashHead-1_3B', local_dir='models/SoulX-FlashHead-1_3B', allow_patterns=['Model_Lite/*', 'VAE_LTX/*', '*.json']); d('facebook/wav2vec2-base-960h', local_dir='models/wav2vec2-base-960h')"
```

Then point the model server at both folders in `playbook.local.json`:

```json
{"presenter": {"flashheadDir": "C:\\flashhead\\SoulX-FlashHead-main",
               "flashheadPython": "C:\\flashhead\\venv\\Scripts\\python.exe"}}
```

## Download the models and fonts

The setup script ran `fetch-assets --image-models none`. Run `fetch-assets` yourself to add the image models;
it downloads the voices, the speech models, the cut-out model, the font, and the image models once. After it, a run needs the network only to reach the model host.

```bash
mvs fetch-assets
```

To make videos through the [agent skill](https://khaled-alabsi.github.io/media-vibe-studio/agent-skill/), run `setup-skill-mode` in place of
`fetch-assets`, which shows the download size of each setup first (see
[Setting up skill mode](https://khaled-alabsi.github.io/media-vibe-studio/skill-mode-setup/)).

The downloads go to `assets/downloaded/`. To keep the models in another folder, such as an external drive, set
`modelsDir` in `playbook.local.json`, which stays on this machine and out of git. A model already downloaded into
another folder is found there when that folder is listed in `extraModelsDirs`.

The image models are many gigabytes. Name the ones you want, like `--image-models iris,klein`,
or pass `--image-models none` to fetch none, which is the sensible choice on Windows.

```powershell
mvs fetch-assets --image-models none
```

## Point the program at the model servers

Voices, pictures, voice-to-text, and the presenter are not part of the program, and each is a model server named
by a URL in `playbook.local.json`. A kind with no URL stops the step that needs it, and the message names the
setting to fill. `mvs serve-models` serves all four from the computer that holds the models,
once you installed their packages there as shown above.

```bash
mvs serve-models
```

Leave it running, and copy the example settings in a second terminal.
The copy names the server on `localhost`, port 8791, for every kind.

```bash
cp playbook.local.example.json playbook.local.json
```

On a computer without a large graphics card, English narration needs only Kokoro, which runs on the processor:
install its one package instead of the `host` extra, and name Kokoro for English in `playbook.local.json`. The
server then serves the voices and lists no image model, and a scene picture comes from the libraries and photo search.

```bash
.venv/bin/pip install kokoro-onnx==0.6.1      # Windows: .venv\Scripts\python.exe -m pip install kokoro-onnx==0.6.1
```

```json
{"providers": {"speech": {"url": "http://localhost:8791/v1"}},
 "narration": {"engines": {"en": "kokoro"}, "voices": {"en": "bf_emma"}}}
```

To serve the models to another computer, start the server with `--host 0.0.0.0`
and replace `localhost` in that computer's `playbook.local.json` with the server's address.
The server has no login, and you should use it only on a network you trust.
[Settings](https://khaled-alabsi.github.io/media-vibe-studio/settings/) lists other providers that can take a kind's place.

## Check that it works

Media Vibe Studio needs a model host, and the default settings expect LM Studio on the same machine serving
`qwen3.6-35b-a3b-mtp`. [Settings](https://khaled-alabsi.github.io/media-vibe-studio/settings/) lists the other hosts.

`models` shows which model each role uses, and `probe` checks that every configured host answers.

```bash
mvs models && mvs probe
```

When both commands succeed, continue with [Making a video](https://khaled-alabsi.github.io/media-vibe-studio/making-a-video/).
