# Installation

This page gets Media Vibe Studio running on macOS (Apple Silicon) or Windows and checks that it works.

Every command runs from the repository root.
The install adds the command `mvs` to the virtual environment. Activate the environment
(`source .venv/bin/activate` on macOS, `.venv\Scripts\Activate.ps1` on Windows) so that your shell finds it.

## Install on macOS

Install the system tools with Homebrew. Manim builds against Cairo and Pango,
and LaTeX is only needed for the `equation` template.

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
Chatterbox and mflux pin older packages than the other models need, so they come without their own dependencies.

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

## Install on Windows

Install the current Microsoft Visual C++ Redistributable first, as an administrator, since with an older one
Python crashes on `import onnxruntime` without a message.

```powershell
winget install -e --id Microsoft.VCRedist.2015+.x64
```

Install the system tools with winget. Python and FFmpeg install for your user alone.
Install Graphviz and Node as an administrator, since they have no per-user installer,
or unpack Node's zip from nodejs.org into `%LOCALAPPDATA%\Programs` and add that folder
to your user `Path`. LaTeX (MiKTeX) is only needed for the `equation` template.

```powershell
winget install -e --id Python.Python.3.12 --scope user
winget install -e --id Gyan.FFmpeg --scope user
winget install -e --id Graphviz.Graphviz
winget install -e --id OpenJS.NodeJS.LTS
```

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
runs on the NVIDIA card. mflux runs only on macOS, so Windows installs Chatterbox alone without its dependencies.

```powershell
.venv\Scripts\python.exe -m pip install -e ".[host]" --extra-index-url https://download.pytorch.org/whl/cu132
.venv\Scripts\python.exe -m pip install --no-deps chatterbox-tts==0.1.7
```

Some features only work on macOS: the [agent skill](~/agent-skill/)'s harness host,
custom scene code, the MLX image models, and keeping the machine awake during a run.
The talking presenter needs an NVIDIA card on Windows.

### The talking presenter on an NVIDIA card

On Windows and Linux the presenter's clips come from SoulX-FlashHead, which runs in its own Python 3.10 environment
beside the studio's. Download its code and make the environment in a folder of your choice, here
`C:\flashhead`:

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

To make videos through the [agent skill](~/agent-skill/), run `setup-skill-mode` in place of
`fetch-assets`, which shows the download size of each setup first (see
[Setting up skill mode](~/skill-mode-setup/)).

The downloads go to `assets/downloaded/`. Set the environment variable `MVS_MODELS_DIR`
to keep the speech models in another folder.

The image models are many gigabytes. Name the ones you want, like `--image-models iris,klein`,
or pass `--image-models none` to fetch none, which is the sensible choice on Windows.

```powershell
mvs fetch-assets --image-models none
```

## Check that it works

Media Vibe Studio needs a model host, and the default settings expect LM Studio on the same machine serving
`qwen3.6-35b-a3b-mtp`. [Settings](~/settings/) lists the other hosts.

`models` shows which model each role uses, and `probe` checks that every configured host answers.

```bash
mvs models && mvs probe
```

When both commands succeed, continue with [Making a video](~/making-a-video/).
