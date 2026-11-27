# Running in a container

The image holds the program and its libraries only. Models, settings, downloads and videos stay on your machine and
are mounted into the container, so the image stays small and a new model needs no rebuild.

## What is mounted

| On your machine | In the container | Holds |
|---|---|---|
| `playbook.local.json` | `/app/playbook.local.json` | your settings: the model servers' addresses |
| `output/` | `/app/output` | finished videos and their run folders |
| `models/` | `/models` | image, voice and presenter model weights (`MVS_MODELS_DIR`) |
| `assets/downloaded/` | `/app/assets/downloaded` | fonts and pictures `mvs fetch-assets` downloads |
| `projects/` | `/data/projects` | the studio's saved projects |

## Start

With Podman (Docker works the same with `docker` in place of `podman`):

```bash
cp playbook.local.example.json playbook.local.json   # then set your model host's address
podman compose up --build
```

The studio then answers at http://localhost:8790.

## Use the published image instead of building

Every push to `main` builds the image on GitHub and publishes it, for Apple-chip Macs (arm64) and PCs (amd64), as
`ghcr.io/<owner>/media-vibe-studio:latest`, with the commit's first seven characters as a second tag. To run the newest
version on a machine, pull it and start it with the same mounts:

```bash
podman pull ghcr.io/<owner>/media-vibe-studio:latest
podman tag ghcr.io/<owner>/media-vibe-studio:latest media-vibe-studio
podman compose up --no-build
```

Pull again after each push to get the newest version; nothing else on the machine changes.

Run any command instead of the studio:

```bash
podman compose run --rm studio mvs fetch-assets
podman compose run --rm studio mvs run --profile harness --topic "How a heat pump works" --output output/heat-pump.mp4
```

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

LM Studio must listen on your network, not only on its own machine: start its server with
`lms server start --bind 0.0.0.0`. Load the model with the context window you want before a run, since the
program cannot load it from inside the container.

## The other models: voices, voice-to-text, pictures, cut-outs and presenter clips

The container holds no voice, picture or presenter model either. `mvs serve-models` runs on your machine and serves the
ones installed there, through the same kind of requests a hosted provider takes (`/v1/audio/speech`,
`/v1/audio/transcriptions`, `/v1/images/generations`, `/v1/images/edits`, `/v1/videos`; `GET /v1/models` lists what it
serves). The container's settings then name it, one URL per kind:

```bash
mvs serve-models --host 0.0.0.0 --port 8791
docker run -e PB_PROVIDERS__SPEECH__URL=http://host.docker.internal:8791/v1 \
           -e PB_PROVIDERS__TRANSCRIPTION__URL=http://host.docker.internal:8791/v1 \
           -e PB_PROVIDERS__IMAGE__URL=http://host.docker.internal:8791/v1 \
           -e PB_PROVIDERS__CUTOUT__URL=http://host.docker.internal:8791/v1 \
           -e 'PB_PROVIDERS__PRESENTER__URLS=["http://host.docker.internal:8791/v1"]' ...
```

A Linux container needs `--host 0.0.0.0`: the default, `127.0.0.1`, listens on this machine only, and a container on
Linux reaches the host through the network, not through its own loopback. The server has no login, so start it that way
only on a network you trust. A kind with no URL stops the step that needs it and the message names the setting to fill
(for example `providers.speech.url`). The presenter takes several URLs and tries them in order.

The image installs `requirements.txt` only. The model packages (Torch, Diffusers, Kokoro, Piper, Whisper and the rest)
are in `requirements-host.txt`, the `host` extra of `pyproject.toml`, and are installed on the computer that runs
`mvs serve-models`: `pip install -e ".[host]"`. A test (`tests/cases/test_no_model_packages.py`) imports every module of
the program with those packages blocked, so the image starts without them.

## Graphics card

An NVIDIA card is used only when the container is started with GPU access (`--device nvidia.com/gpu=all` in Podman).
