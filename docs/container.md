# Running in a container

The image holds the program and its libraries only. Models, settings, downloads and videos stay on your machine and
are mounted into the container, so the image stays small and a new model needs no rebuild.

## What is mounted

| On your machine | In the container | Holds |
|---|---|---|
| `settings/playbook.local.json` | `/app/settings/playbook.local.json` | your settings: the model servers' addresses |
| `output/` | `/app/output` | finished videos and their run folders |
| `models/` | `/models` | image, voice and presenter model weights (`MVS_MODELS_DIR`) |
| `assets/downloaded/` | `/app/assets/downloaded` | fonts, icons, map data and the photo cut-out `mvs fetch-assets` downloads; the studio's start fills it the first time (91 MB of downloads) |
| `projects/` | `/data/projects` | the studio's saved projects |

## Before you start

`podman compose` needs a compose program beside Podman, and Podman's installer brings none, so install one with
`pip install podman-compose` (or install Docker Compose). On Windows, install Podman from its installer on podman.io,
which needs WSL 2 (`wsl --install`, as an administrator, once). Since `podman-compose` is a Python program, install
Python first and open a new terminal, then start Podman's Linux machine before each session:

```powershell
winget install -e --id Python.Python.3.12 --scope user   # once, then open a new terminal
python -m pip install --user podman-compose           # once
$scripts = python -c "import sysconfig; print(sysconfig.get_path('scripts', 'nt_user'))"
[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path', 'User') + ";$scripts", 'User')   # once
podman machine init                                   # once
podman machine set --user-mode-networking=true        # once
wsl --shutdown                                        # once, after the line above
Set-Content .env "MVS_HOST_ADDRESS=192.168.127.254" -Encoding ascii   # once, in the folder of compose.yaml
podman machine start
```

The `pip` line and the two after it put `podman-compose` in a folder on your `Path`, where `podman compose` finds it once you open a
new terminal. The `--user-mode-networking` line lets the container reach the model servers on your PC, and the `.env`
file names your PC's address in that network, 192.168.127.254.

When `podman machine start` stops with "route state is missing a default route", the machine's network was left
broken when its last terminal closed. Do what the message says, then start it again:

```powershell
podman machine stop
wsl --shutdown
podman machine start
```

## Start

With Podman (Docker works the same with `docker` in place of `podman`):

```bash
cp settings/playbook.local.example.json settings/playbook.local.json   # then set your model host's address
podman compose up --build
```

The studio then answers at http://localhost:8790. Log in with the user name `admin` and the password `admin`. To give
other people their own logins, save their names and passwords as `projects/users.json` (`{"anna": "her-password"}`),
add the line `MVS_USERS_FILE=/data/projects/users.json` to the `.env` file beside `compose.yaml`, and start the studio
again. `admin` then no longer logs in.

To start the studio again by itself after Windows restarts, save this line as `media-vibe-studio.cmd` in your Startup
folder (press Win+R and open `shell:startup`), with your own path to the folder of `compose.yaml`:

```bat
cd /d "C:\path\to\media-vibe-studio" && podman machine start && podman compose up -d --no-build
```

At each login it starts Podman's machine and the studio, then closes its window, and the studio keeps answering at
http://localhost:8790.

## Use the published image instead of building

Every push to `main` builds the image on GitHub and publishes it, for Apple-chip Macs (arm64) and PCs (amd64), as
`ghcr.io/khaled-alabsi/media-vibe-studio:latest`, with the commit's first seven characters as a second tag. To run the newest
version on a machine, pull it and start it with the same mounts:

```bash
podman pull ghcr.io/khaled-alabsi/media-vibe-studio:latest
podman tag ghcr.io/khaled-alabsi/media-vibe-studio:latest media-vibe-studio
podman compose up --no-build
```

Pull again after each push to get the newest version; nothing else on the machine changes.

Run any command instead of the studio:

```bash
podman compose run --rm studio mvs fetch-assets
podman compose run --rm studio mvs run --profile harness --topic "How a heat pump works" --output output/heat-pump.mp4
```

## Build one video on another machine

When your own disk or memory is too small for a build, let a Linux machine with Docker make the video and send it back.
You need SSH access to that machine with a key, about 3 GB of room there for the tools, and a model server that
both machines reach. Run this from the program's folder, with your own user, address, folder and project:

```bash
bash scripts/build_in_container.sh anna@192.168.1.20 /data/mvs http://192.168.1.20:8791/v1 output/my-video 1
```

The finished video is then `output/my-video/full/video-1.mp4` on your machine. The `1` is the video's number, and a
project whose video 1 is finished needs the next one.

- **Another SSH key:** put `MVS_SSH_KEY=~/.ssh/my_key` in front of the command.
- **Share of the machine:** the build takes up to 5 GB of memory and 8 processors, and `MVS_CONTAINER_MEMORY=8g` and
  `MVS_CONTAINER_CPUS=4` in front of the command change that.
- **A refused scene:** the command ends with the reasons and brings back no video. Change the scene and give the same
  command again, which draws only the changed scenes.
- **3D scenes:** without a graphics card the other machine can take longer over a 3D scene than the build allows. When your own
  machine has one, wait until the log says "opened N scenes", and let it draw the 3D scenes for the build with
  `.venv/bin/python scripts/draw_container_scenes_here.py anna@192.168.1.20 /data/mvs my-video 1`. When the build has refused
  a 3D scene already, run this first and give the build command again.
- **A new version of a finished video:** name that video's file in `flow/version-of.md` beside the project, and it is sent along,
  since the build asks for it.
- **A full disk:** when the video would leave less than 200 MB free on your machine, it stays on the other one, and the
  command's last line names the file there. Copy it with `scp` once you have made room.

## The language model

No model runs inside the container. The language model runs on your machine, in LM Studio, Ollama or any server
that answers OpenAI-style requests. Inside the container your machine is `host.containers.internal` in Podman and
`host.docker.internal` in Docker, so the settings name it like this:

```json
{ "lmstudioBaseUrl": "http://host.containers.internal:1234/v1" }
```

or, without a settings file, as an environment variable of the container:

```bash
podman run -e PB_LMSTUDIO_BASE_URL=http://host.containers.internal:1234/v1 ...
docker run -e PB_LMSTUDIO_BASE_URL=http://host.docker.internal:1234/v1 ...
```

Pick a model that reads pictures, since the casting and review workers send it still frames. With llama.cpp's
`llama-server`, pass the model's vision file as well (`--mmproj mmproj-<model>.gguf`), or every picture request fails
with "image input is not supported".

LM Studio must listen on your network, not only on its own machine: start its server with
`lms server start --bind 0.0.0.0`. Load the model with the context window you want before a run, since the
program cannot load it from inside the container.

## The other models: three groups

The models other than the language model fall into three groups, each with its own place.

| Group | Models | Where it runs | What you set |
| --- | --- | --- | --- |
| Replaceable models | voices, voice-to-text, pictures | A server named by URL: `mvs-sp serve-models` on your machine, or any hosted or local provider that answers the same request. They need a graphics card or a large download, so they stay out of the image. | `providers.speech.url`, `providers.transcription.url`, `providers.image.url` (and `providers.background_removal.url`, see the next row; `providers.pointing.url` for marks named in words on a screen recording or a picture, and `providers.svg_drawing.url` for an `svg_drawing` scene's drawing, both on a Mac, see below) |
| Cut-out of a photo | BEN3 on the model server, asked first; U^2-Net `silueta`, about 4 MB, when no server is set or it does not answer | BEN3 on the server of `providers.background_removal.url`. `silueta` inside the container, on the processor, with `onnxruntime` from `requirements.txt`: it is small and needs no card, so the container always has a way to cut a photo out. | `providers.background_removal.url` for BEN3's cleaner edges; with none the container uses `silueta`, whose weights are in the base kit (`mvs fetch-assets`), in the `/app/assets/downloaded` volume. Without them and without a server a photo stays framed. |
| Presenter | a talking-face video model | A video server on a computer with a graphics card, or fal.ai. The image cannot hold it, and it is optional: with no URL the video has no presenter clips. | `providers.presenter.urls`, and `providers.presenter.style` for fal.ai |

[mvs-sp](https://github.com/khaled-alabsi/mvs-sp) runs on your machine and serves the voices, voice-to-text, pictures, background removal, photo
enlarging, pointing and drawings (both on a Mac) and the presenter, through the same kind of requests a hosted provider
takes (`/v1/audio/speech`, `/v1/audio/transcriptions`, `/v1/images/generations`, `/v1/images/background-removal`,
`/v1/images/upscale`, `/v1/images/points`, `/v1/images/svg`, `/v1/videos`; `GET /v1/models` lists what it serves). The
container's settings then name it, one URL per kind:

```bash
mvs-sp serve-models --host 0.0.0.0 --port 8791
docker run -e PB_PROVIDERS__SPEECH__URL=http://host.docker.internal:8791/v1 \
           -e PB_PROVIDERS__TRANSCRIPTION__URL=http://host.docker.internal:8791/v1 \
           -e PB_PROVIDERS__IMAGE__URL=http://host.docker.internal:8791/v1 \
           -e PB_PROVIDERS__BACKGROUND_REMOVAL__URL=http://host.docker.internal:8791/v1 \
           -e PB_PROVIDERS__POINTING__URL=http://host.docker.internal:8791/v1 \
           -e PB_PROVIDERS__SVG_DRAWING__URL=http://host.docker.internal:8791/v1 \
           -e 'PB_PROVIDERS__PRESENTER__URLS=["http://host.docker.internal:8791/v1"]' ...
```

Choose the server's models once with `mvs-sp setup-model-server` on the machine that runs it. It lists the image models,
BEN3's background removal, 4xNomos8kDAT's photo enlarging and, on a Mac, Molmo 3's pointing with what each does, its download size and whether it is installed, and downloads only
the ones you name (`--list` shows them and downloads nothing). The server starts with whatever is installed, names each
missing model in a warning line, and answers a request for one with HTTP 503 and the command that installs it.

### Ask for a picture of a size

`POST /v1/images/generations` and `POST /v1/images/edits` take a `size` of `WIDTHxHEIGHT` in pixels: `"720x1280"` draws a
picture 720 wide and 1280 tall (a YouTube Short), `"1280x720"` a wide one, `"512x512"` a square. Each side is a whole
number above zero and a multiple of 16; any other `size` is refused with HTTP 400 naming `size`, and the server never
rounds one. A request with no `size` is drawn at the model's own square (its `details.side_px`), and an edit with no
`size` of a model whose `details.follows_reference_size` is true comes back at the size of its first reference picture.
A model can refuse a size it cannot draw (Ideogram: each side from 256 to 8192 pixels, at most 4096 by 4096 pixels in
all, and one side at most 6 times the other) with HTTP 400 and its own reason:

```bash
curl -s http://127.0.0.1:8791/v1/images/generations -H 'Content-Type: application/json' \
     -d '{"model": "zimage", "prompt": "a lighthouse at dusk", "n": 1, "size": "720x1280"}'
```

### Look at the models

`GET /v1/models` lists the models this machine has. Each entry holds `id`, `object`, `owned_by`, `kind`, `device`,
`installed`, `available`, `unavailable_reason`, `loaded` and `memory_control`. `GET /v1/models?installed=all` lists the
models the server serves but this machine lacks as well, each with `"installed": false` (any other value of `installed`
is HTTP 400). `GET /v1/models/{id}` answers the whole record of one model, installed or not (HTTP 404 `model_not_found`
for an id the server does not serve):

```bash
curl -s http://127.0.0.1:8791/v1/models/kokoro
# {"id": "kokoro", "object": "model", "owned_by": "mvs-sp", "kind": "speech", "device": "mlx",
#  "installed": true, "available": true, "unavailable_reason": null, "loaded": false, "memory_control": "server",
#  "name": "Kokoro-82M", "maker": "hexgrad",
#  "repository": "hexgrad/Kokoro-82M", "huggingface_url": "https://huggingface.co/hexgrad/Kokoro-82M",
#  "licence": "Apache 2.0", "does": "...", "size_on_disk_bytes": 120575669, "memory_gb": null,
#  "seconds_per_item": null, "load_note": null, "details": {}}
```

The licence, the full name and the maker are read from each model's card on Hugging Face (`unknown` when the card does
not settle it). `size_on_disk_bytes` is what the files in this machine's models folder take (`null` when the model is not
there), `memory_gb` and `seconds_per_item` are measured values the program records (`null` when none is), and `details`
holds what only one kind has: an image model's `side_px`, `steps`, `guidance`, `quality`, `draws`, `credit`,
`takes_reference_pictures`, `follows_reference_size` and `conditions`, a music model's `max_seconds`, `conditions` and
`credit_line`, and any other model whose licence asks something its `conditions` and `credit_line`.

`available` is `false` when the model cannot be used on this machine, and `unavailable_reason` says why in plain words:
`not installed: run \`mvs-sp setup-model-server\` on the machine that runs the server.` (with `Its licence must be accepted
on Hugging Face first, with a token that accepted it.` for a model whose files are gated), or what this machine lacks
(`needs an NVIDIA graphics card`, or for a presenter `FlashHead-Lite is not set up: name its folder in presenter.flashheadDir in playbook.local.json` or `Wan2GP is not set up: name its folder in presenter.wan2gpDir in playbook.local.json`, for Pocket TTS Turkish that its model is not downloaded (a request never downloads it), for Ming that `narration.ming.python` and `narration.ming.repositoryDir` are not set, and for Nano that its server does not answer at its address). The server shows such a model as not available and starts without it; a request for it
is HTTP 503, `model_not_installed` when the model is not installed and `model_not_available` when this machine cannot run it.

`loaded` says whether the model is in memory now (`null` when the server cannot tell), and `memory_control` says who holds
that memory: `server` (this server, so it can load and free the model), `own-process` (a program of its own that the
server starts for each piece of work and that holds nothing in between) or `other-program` (a program the server does not
control). A model is loaded or freed with `PATCH /v1/models/{id}`:

```bash
curl -s -X PATCH http://127.0.0.1:8791/v1/models/kokoro -H 'content-type: application/json' \
     -d '{"loaded": true, "keep_others": false}'    # loads Kokoro after freeing the other loaded models of its kind
curl -s -X PATCH http://127.0.0.1:8791/v1/models/kokoro -H 'content-type: application/json' -d '{"loaded": false}'
```

The answer is the model's record, with `"unloaded"` listing the models that were freed to make room. `keep_others: true`
keeps the other loaded models of the same kind (two image models stay together). The body names `loaded` as a boolean;
anything else is HTTP 400, an id the server does not serve is 404, a model this machine lacks or cannot run is 503, and a
model whose memory the server does not control (`own-process`, `other-program`) is 409 `model_not_controllable`.

### Music

`POST /v1/audio/music` with `{"model", "input", "seconds"}` answers a WAV of new music; `model` picks one of the six
music models (the first, Stable Audio 3 small-music, when the request names none; ACE-Step 1.5 holds up to 30.9 GB while
it works, too much for a 32 GB Mac). Each runs as a program of its own in its own Python
environment, folder named in `playbook.local.json` under `music`.

| Model | Weights licence | Conditions | Credit line | Longest piece | Where it runs | `music` setting |
| --- | --- | --- | --- | --- | --- | --- |
| `ace-step-1.5` | MIT | none | none | 30 s | any machine; run on a Mac with MLX | `music.aceStep.directory` |
| `magenta-realtime-2-small` | CC BY 4.0 | credit the maker | Music made with Magenta RealTime 2 by Google, CC BY 4.0 | 30 s | Apple Silicon only | `music.magentaRt.directory` |
| `heartmula-3b` | Apache 2.0 | none | none | 240 s | NVIDIA graphics card only | `music.heartmula.directory` |
| `stable-audio-3-small-music` | Stability AI Community License | free commercial use while annual revenue stays under USD 1,000,000, register with Stability AI, no training of other foundation models | Powered by Stability AI | 120 s | any machine; weights are gated | `music.stableAudio.directory` |
| `stable-audio-3-medium` | Stability AI Community License | the same | Powered by Stability AI | 380 s | NVIDIA graphics card with Flash Attention | `music.stableAudio.directory` |
| `ace-music-v1-flash` | ACE Music v1 Flash Community License | free commercial use while revenue stays under USD 500,000; a service whose main purpose is making music for others needs ACE Music's own licence | ACE Music (https://acemusic.ai) | 75 s | any machine with the `acemusic` program | `music.aceMusic.directory`, the folder of the `acemusic` program |

A model whose credit line is not "none" asks for that line in the description of a published video that uses its music.
Stable Audio 3 small-music has been run on the owner's MacBook Pro M1 Pro 32 GB (30 seconds of music in 2.5 seconds after
a 40.7 second load, holding at most 4.04 GB). ACE-Step 1.5 has been run there too (10 seconds of music in about 20
seconds after a 3 minute first load from a disk; it holds up to 30.9 GB in memory while it works). On the owner's PC with an RTX 3070 Ti 8 GB, the `acemusic`
program made a 30 second instrumental in 12.1 seconds. The other models have runner code written from the makers'
instructions and show as not available until their program folder is set and their weights are installed.

### Talking presenter

`POST /v1/videos` makes the face of `input_reference` speak the WAV of `audio`, and its `model` field picks one of two
presenter models, FlashHead when the request names none. The program picks the model with `providers.presenter.model`.

| Model | Where it runs | Settings in `playbook.local.json` |
| --- | --- | --- |
| `flashhead` | a Mac, or a computer with an NVIDIA card | `presenter.flashheadDir`, and on NVIDIA `presenter.flashheadPython` |
| `vidu-s3-avatar` | a computer with an NVIDIA card, through Wan2GP | `presenter.wan2gpDir` (the folder with `wgp.py`) and `presenter.wan2gpPython` (its environment's Python) |

- **Vidu S3 Avatar's licence:** you may not use it at all, free use included, in the European Union, the United Kingdom,
  the United States or South Korea without a written authorization from its maker. Elsewhere commercial use is free
  until a product's yearly revenue passes USD 1,000,000, and a commercial product shows "Vidu S3" on its interface.
- **Its weights:** `mvs-sp setup-model-server` installs about 24 GB from `DeepBeepMeep/Vidu-S3`, `DeepBeepMeep/Wan2.1` and
  `DeepBeepMeep/Wan2.2` into the models folder, and Wan2GP reads them there without downloading anything.
- **Its speed:** on an RTX 3070 Ti 8 GB it made a 7.6 second clip in 4 minutes 9 seconds, model load included.
- **Singing:** the request's `prompt` says what the face does and Vidu S3 Avatar reads it: `She sings into the camera with
  feeling, her mouth following the song, with small natural head moves.` over the song's voice makes a singer, and `She
  listens to the music with her mouth closed, small natural head moves and blinks, calm.` over a silent WAV makes her
  listening face. FlashHead has no prompt and ignores it. A request that names no `prompt` gets the model's own talking words.

### Video models

`POST /v1/videos` also makes a shot from words when its `model` names a video model. The request is OpenAI's video request:
the form fields `model`, `prompt`, `seconds` (up to 5, the 81 frames the model was trained on; default 5), `size` (`480x832`,
each side a multiple of 16 from 256 to 848; default `480x832`), `seed` (default 7), `negative_prompt` (default: no text, logo,
blur, deformed hands or faces) and, for a model that takes one, the file part `input_reference`, a picture of the person who
stays the same person in the shot (Wan2GP cuts her out of the picture first). The answer is a job at once
(`{"id", "object": "video", "model", "status", "seconds", "size"}`); `GET /v1/videos/{id}?wait=1` answers when it ends and
`GET /v1/videos/{id}/content` is the MP4, fetched once.

The server runs a model directly or through a harness, from the weights the request points at: the form field `model_path`
names a file or folder of weights on the server's machine, and the model reads that folder first, then the models folder
(a model not installed from the setup runs from a `model_path` alone). Both video models run in Wan2GP, a harness with its
own Python environment: `wgp.py --process <settings> --output-dir <folder>`, started for each shot, so the model's memory is
free again when the shot is done. Name Wan2GP's folder and Python in the settings of the machine that runs `mvs-sp serve-models`,
never in the code:

```json
"videoModels": {"wan2gpDir": "D:/Wan2GP", "wan2gpPython": "D:/Wan2GP/venv/Scripts/python.exe"}
```

| Model | Weights licence | Conditions | Takes a reference picture | Weights |
| --- | --- | --- | --- | --- |
| `wan2.1-vace-1.3b` | Apache 2.0 | the maker claims no rights over what it makes, and you answer for your use: nothing that breaks the law, harms people, spreads personal data or false information, or targets vulnerable groups | yes | the Wan 2.1 text-to-video 1.3B base (16-bit), the VACE module, the 8-bit text encoder and the picture coder, from `DeepBeepMeep/Wan2.1` |
| `wan2.1-t2v-1.3b` | Apache 2.0 | the same | no | the base, the text encoder and the picture coder |

The licences were read from the models' cards (`Wan-AI/Wan2.1-VACE-1.3B`, `Wan-AI/Wan2.1-T2V-1.3B`). On the owner's PC (an RTX
5060 Ti 16 GB) a 5 second VACE shot of 480 x 832 with 30 steps took 13 minutes. The program asks for a shot with
`providers.video.url` (`mvs music-video shot`).

### Voice split

`POST /v1/audio/separations` takes a song as the file part `file` and answers one part of it as a WAV: the form field `stem` is
`vocals` (the default), `drums`, `bass` or `other`, and `model` is `htdemucs` (Demucs, Meta, MIT). It runs as a program of its
own on the processor, so the graphics card and the server's packages are left alone; a 3-minute song took under 2 minutes on
the owner's PC. Name the Python of an environment that holds `demucs` in the settings of the machine that runs the server:
`"voiceSplit": {"python": "C:/demucs-env/Scripts/python.exe"}`. `mvs-sp setup-model-server` installs the one checkpoint file (84
MB, `955717e8-8726e21a.th`, from Meta's file server) into the `demucs` folder of the models folder, and Demucs reads it there
without reaching the network. The program asks for the split with `providers.voice_split.url` (`mvs music-video split-voice`).

### The singer's mask

The background remover (`POST /v1/images/background-removal`) also gives the singer's mask when the form field `output` is
`mask` (the default is `cutout`): a grey PNG in `data[0].b64_json`, white where she is, grown by `grow` pixels (default 18, so
her head moves stay inside it) and softened over `soften` pixels (default 9) at its edge. `mvs music-video mask` cuts the
picture out the way `image_cutout_service` does (BEN3 on the server first, then silueta) and builds the same mask.

### Ideogram 4.6 dev

`ideogram` draws pictures (`POST /v1/images/generations`, a `size` of `WIDTHxHEIGHT`) and edits them from up to four reference
pictures (`POST /v1/images/edits`, the pictures as `image[]` parts): describe one change and it keeps the rest. An edit that
names no `size` comes back at the size of the first reference picture. The words go to the model as written: no magic prompt
and no Hive screening, so nothing leaves the machine.

- **Weights.** The fp8 build (`ideogram-ai/Ideogram-4.6-dev-fp8`, 21 GB with an adapter the server does not fetch) on a Mac, the
  nf4 build (`ideogram-ai/Ideogram-4.6-dev-nf4`, 14 GB, NVIDIA cards only) on every other machine. Both are gated: accept the
  licence on each model page on Hugging Face, then run `mvs-sp setup-model-server --models ideogram` with `HF_TOKEN` set or after
  `hf auth login`. The files go to the models folder (`modelsDir` in `playbook.local.json`, or `MVS_MODELS_DIR`); a build already in a folder listed in
  `extraModelsDirs` is found there.
- **Program.** mvs-sp's `pip install -e ".[models]"` installs Ideogram's `ideogram4` package. A machine with no NVIDIA card and no Apple
  chip, or without the package, lists the model as `available: false` and answers HTTP 503 `model_not_available`.
- **Small cards.** On an NVIDIA card with under 12 GiB the text model waits in main memory and comes onto the card only to
  read a prompt; measured on an RTX 3070 Ti with 8 GB at 1376 by 768 pixels: 59.5 to 75.1 s a picture, 62.8 s to load.
- **Licence.** The weights come under the Ideogram 4.6 Non-Commercial Model Agreement: free for non-commercial use, commercial
  use only while you and your affiliates stay under US$1,000,000 a year in revenue, and offering the model to others as a
  model service for commercial use needs a separate agreement with Ideogram. Credit line: `Picture made by Ideogram 4.6 dev
  (Ideogram), Ideogram 4.6 Non-Commercial Model Agreement`. The studio's own pictures never choose it; ask for it by name.

Background removal takes a picture as the form field `image` and answers it in the shape of `/v1/images/generations`,
with the same picture as a PNG whose background is see-through in `data[0].b64_json`:

```bash
curl -F image=@portrait.jpg http://127.0.0.1:8791/v1/images/background-removal
```

Every cut-out of a photo the program makes sends the photo there first, when `providers.background_removal.url` names
the server. With no URL, or when the server does not answer, answers HTTP 503 (BEN3 not installed) or gives no picture,
the program prints one `warning:` line saying why and `silueta` cuts the photo out.

Photo enlarging takes a picture as the form field `image` and answers the same way, with the photo four times as wide
and as tall as a PNG in `data[0].b64_json`. It runs 4xNomos8kDAT (Philip Hofmann, CC BY 4.0, 154 MB), a model made for
real photos, so a small free photo can fill a frame a camera moves through. A video that shows an enlarged photo credits
it: `Photos enlarged with 4xNomos8kDAT by Philip Hofmann, CC BY 4.0`. On the owner's Mac (M1 Pro, 32 GB) a 640 x 428
photo came out 2560 x 1712 in 31.2 s, at most 4.03 GB of memory.

```bash
curl -F image=@small-photo.jpg http://127.0.0.1:8791/v1/images/upscale
```

Pointing takes a picture as `image` and a sentence as `prompt`, and answers with every point the sentence names, in the
picture's own pixels, each under the words Molmo 3 gave it. It runs on Apple's MLX, so only a server on a Mac offers it:

```bash
curl -F image=@plane.jpg -F "prompt=Point to each engine." http://127.0.0.1:8791/v1/images/points
# {"created": 1796650000, "model": "molmo3", "data": [{"label": "engine.", "x": 376.6, "y": 291.3}, ...]}
```

A `screen_recording` scene uses it for its marks: a mark that gives `find` ("the Save button") in place of x, y, width and
height is located when the scene is compiled. The program cuts one picture of the recording (at the scene's `clip_start`
second, the first picture when it gives none; cropped to the scene's `crop` when it has one), sends it with the sentence
"Point to the Save button." to the server `providers.pointing.url` names, and puts a square box centred on the first point
as the mark's place (12 % of the picture's shorter side, kept inside the recording). With no URL set, when the server
fails or finds nothing, or when no picture can be cut, the scene is refused, naming the mark, its words and the cause;
the program never guesses a place. The server must have Molmo 3 installed (`mvs-sp setup-model-server`).

A hosted provider takes the same place. fal.ai makes the presenter's clip from the portrait and the narration, with the
key in an environment variable of the container, never in a file:

```bash
docker run -e FAL_KEY \
           -e PB_PROVIDERS__PRESENTER__STYLE=fal \
           -e PB_PROVIDERS__PRESENTER__API_KEY_ENV=FAL_KEY \
           -e 'PB_PROVIDERS__PRESENTER__URLS=["https://queue.fal.run/heygen/avatar-6/turbo/image-to-video"]' ...
```

[Settings](../site/pages/settings.md) lists, for every kind, the providers whose documentation shows them answering
that request, with a settings example for each.

A Linux container needs `--host 0.0.0.0`: the default, `127.0.0.1`, listens on this machine only, and a container on
Linux reaches the host through the network, not through its own loopback. The server has no login, so start it that way
only on a network you trust. A kind with no URL stops the step that needs it and the message names the setting to fill
(for example `providers.speech.url`). The presenter takes several URLs and tries them in order.

The image installs `requirements.txt` only: the program's packages and `onnxruntime`, which the cut-out needs. The
model packages (Torch, Diffusers, Kokoro, Piper, Whisper and the rest) belong to mvs-sp, on the computer that runs it.
A test (`tests/cases/test_no_model_packages.py`) imports every module of the program with those packages blocked,
`onnxruntime` excepted, so the image starts without them.

## Graphics card

An NVIDIA card is used only when the container is started with GPU access (`--device nvidia.com/gpu=all` in Podman).
