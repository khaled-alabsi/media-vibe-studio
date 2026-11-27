# Running in a container

The image holds the program and its libraries only. Models, settings, downloads and videos stay on your machine and
are mounted into the container, so the image stays small and a new model needs no rebuild.

## What is mounted

| On your machine | In the container | Holds |
|---|---|---|
| `playbook.local.json` | `/app/playbook.local.json` | your settings: the model host address, your machines |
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

The language model runs outside the container, in LM Studio or Ollama on your machine. Inside the container your
machine is `host.containers.internal`, so the settings name it like this:

```json
{ "lmstudioBaseUrl": "http://host.containers.internal:1234/v1" }
```

## Limits

- Models that run on Apple's GPU (MLX) do not run in a Linux container; on a Mac, those parts run outside it.
- An NVIDIA card is used only when the container is started with GPU access (`--device nvidia.com/gpu=all` in Podman).
