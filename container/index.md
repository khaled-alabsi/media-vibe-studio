# Running in a container

A container runs the Studio with Podman or Docker, and keeps your models, settings, downloads, and videos on your own machine.

Every command runs from the repository root.
Since the image holds the program and its libraries only, it stays small and a new model needs no rebuild.
No model runs inside it. The language model, the voices, the pictures, and the presenter stay on your machine
and the container reaches them by address.

## What is kept on your machine

Compose creates these folders beside `compose.yaml` on the first start and mounts them into the container.

| On your machine | In the container | Holds |
| --- | --- | --- |
| `settings/playbook.local.json` | `/app/settings/playbook.local.json` | Your settings, like the model servers' addresses |
| `output/` | `/app/output` | Finished videos and their run folders |
| `models/` | `/models` | Image, voice, and presenter model weights |
| `assets/downloaded/` | `/app/assets/downloaded` | Fonts, voices, and pictures that the first start downloads, about 800 MB |
| `projects/` | `/data/projects` | The Studio's saved projects |

## Before you start

Podman needs a compose program beside it, which its installer does not bring.
Install one with `pip install podman-compose`, or install Docker Compose and use `docker` where this page says `podman`.

On Windows, install Podman from podman.io, which needs WSL 2 (`wsl --install` as an administrator, once).
Install Python first and open a new terminal, because `podman-compose` is a Python program.
Then set Podman up once, and start its Linux machine before each session.

```powershell
winget install -e --id Python.Python.3.12 --scope user
python -m pip install --user podman-compose
$scripts = python -c "import sysconfig; print(sysconfig.get_path('scripts', 'nt_user'))"
[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path', 'User') + ";$scripts", 'User')
podman machine init
podman machine set --user-mode-networking=true
wsl --shutdown
Set-Content .env "MVS_HOST_ADDRESS=192.168.127.254" -Encoding ascii
podman machine start
```

Open a new terminal after the `Path` line, to let `podman compose` find `podman-compose`.
The `--user-mode-networking` line lets the container reach the model servers on your PC,
and the `.env` file next to `compose.yaml` names your PC's address in that network.

When `podman machine start` stops with "route state is missing a default route", do what the message says and start it again.

```powershell
podman machine stop
wsl --shutdown
podman machine start
```

## Start the Studio

Copy the example settings, set your model host's address in the copy as shown below, and start the Studio.

```bash
cp settings/playbook.local.example.json settings/playbook.local.json
podman compose up --build
```

The [Studio](https://khaled-alabsi.github.io/media-vibe-studio/studio/) then answers at http://localhost:8790.
Log in with the user name `admin` and the password `admin`.

To give other people their own logins, save their names and passwords as `projects/users.json`,
like `{"anna": "her-password"}`, add the line `MVS_USERS_FILE=/data/projects/users.json` to the `.env` file,
and start the Studio again. The built-in `admin` login then stops working.

To start the Studio again after every Windows restart, save this line as `media-vibe-studio.cmd` in your Startup folder
(press Win+R and open `shell:startup`), with the path to your own folder:

```bat
cd /d "C:\path\to\media-vibe-studio" && podman machine start && podman compose up -d --no-build
```

## Use the published image

Every push to `main` publishes an image for Apple-chip Macs and PCs as
`ghcr.io/khaled-alabsi/media-vibe-studio:latest`. To run it without building, pull it and start it with the same mounts.

```bash
podman pull ghcr.io/khaled-alabsi/media-vibe-studio:latest
podman tag ghcr.io/khaled-alabsi/media-vibe-studio:latest media-vibe-studio
podman compose up --no-build
```

Pull again to get a newer version, and nothing else on your machine changes.

To run a command in place of the Studio, use `compose run`.

```bash
podman compose run --rm studio mvs fetch-assets
podman compose run --rm studio mvs run --profile harness --topic "How a heat pump works" --output output/heat-pump.mp4
```

## Which model servers does the container reach?

Inside the container, your machine is `host.containers.internal` in Podman and `host.docker.internal` in Docker.
Name it in `playbook.local.json` in place of `localhost`.

```json
{ "lmstudioBaseUrl": "http://host.containers.internal:1234/v1" }
```

Without a settings file, an environment variable of the container does the same.

```bash
podman run -e PB_LMSTUDIO_BASE_URL=http://host.containers.internal:1234/v1 ...
docker run -e PB_LMSTUDIO_BASE_URL=http://host.docker.internal:1234/v1 ...
```

Pick a language model that reads pictures, since two workers send it still frames.
With llama.cpp's `llama-server`, pass the model's vision file as well (`--mmproj mmproj-<model>.gguf`),
or every picture request fails with "image input is not supported".
Start LM Studio's server with `lms server start --bind 0.0.0.0` to make it listen on your network,
and load the model with the context window you want before a run.

The other models come in four groups.

| Group | Where it runs | What you set |
| --- | --- | --- |
| Voices, voice-to-text, and pictures | A model server named by URL, like `mvs-sp serve-models` on your machine | `providers.speech.url`, `providers.transcription.url`, `providers.image.url` |
| The cut-out of a photo | BEN3 on the model server when `providers.backgroundRemoval.url` names one, else a 4 MB model inside the container, on the processor | Nothing, or `providers.backgroundRemoval.url` for cleaner edges |
| Places named in words, and drawings made from a picture | Molmo 3 and Unlimited SVG on `mvs-sp serve-models` on a Mac | `providers.pointing.url`, `providers.svgDrawing.url` |
| The presenter | A video server on a computer with a graphics card, or fal.ai | `providers.presenter.urls` |

Install [mvs-sp](https://github.com/khaled-alabsi/mvs-sp) on your machine and start it, then give the container one URL for each kind.
Since a Linux container reaches your machine through the network, start the server with `--host 0.0.0.0`.
The server has no login, and you should use that only on a network you trust.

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

A hosted provider takes the same place. To make the presenter's clips on fal.ai,
pass the key as an environment variable of the container and never write it into a file.

```bash
docker run -e FAL_KEY \
           -e PB_PROVIDERS__PRESENTER__STYLE=fal \
           -e PB_PROVIDERS__PRESENTER__API_KEY_ENV=FAL_KEY \
           -e 'PB_PROVIDERS__PRESENTER__URLS=["https://queue.fal.run/heygen/avatar-6/turbo/image-to-video"]' ...
```

[Settings](https://khaled-alabsi.github.io/media-vibe-studio/settings/) lists the providers that answer each kind, with a settings example for each.

## Graphics card

The container uses an NVIDIA card only when you start it with access to the card,
like `--device nvidia.com/gpu=all` in Podman.
