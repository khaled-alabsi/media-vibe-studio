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

Create one virtual environment at the repository root, with the pinned packages.

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install -e .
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

Then install the web renderer's libraries and its headless Chromium from the repository root.

```bash
npm ci
npx playwright install chromium
```

## Install on Windows

Two settings of Windows must allow Media Vibe Studio first, or every command stops while Python loads its packages.

- **Smart App Control off.** Find it in Windows Security, under App & browser control.
  While it is on, Windows blocks unsigned files inside the pip packages `av` and `scipy`
  and Graphviz's `dot.exe`, with the error "An Application Control policy has blocked this file".
- **The current Microsoft Visual C++ Redistributable,** installed as an administrator.
  With an older one, Python crashes on `import onnxruntime` without a message.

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

Create the virtual environment and install the packages. The Apple-only packages are skipped on
Windows, and torch runs on the CPU there.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip install -e .
```

On the computer that serves the models, install their packages as well. mflux runs only on macOS, so Windows
installs Chatterbox alone without its dependencies.

```powershell
.venv\Scripts\python.exe -m pip install -e ".[host]"
.venv\Scripts\python.exe -m pip install --no-deps chatterbox-tts==0.1.7
```

Then install the web renderer from the repository root, with the same two commands as on macOS
(`npm ci` and `npx playwright install chromium`).

Some features only work on macOS: the [agent skill](~/agent-skill/)'s harness host,
custom scene code, the MLX image models, and keeping the machine awake during a run.
The talking presenter needs an NVIDIA card on Windows.

## Download the models and fonts

`fetch-assets` downloads the voices, the speech models, the cut-out model, the font,
and the image models once. After it, a run needs the network only to reach the model host.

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
