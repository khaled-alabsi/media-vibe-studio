# Media Vibe Studio in a container. Builds with Podman or Docker:
#   podman build -t media-vibe-studio -f Containerfile .
# No model is inside the image: models, settings and output are mounted from the host (see docs/container.md).

FROM docker.io/library/node:24.11.0-bookworm-slim AS node

# The programs and packages alone, for `scripts/build_in_container.sh`, which mounts the program's files instead of copying them:
#   docker build -t mvs-tools --target tools -f Containerfile .
FROM docker.io/library/python:3.12.12-slim-bookworm AS tools

# ffmpeg cuts and joins the video; graphviz lays out the diagrams; procps gives `ps`, which a run reset reads;
# Cairo, Pango and pkg-config build pycairo and ManimPango. tests/cases/test_container_image_programs.py checks the list.
RUN apt-get update && apt-get install -y --no-install-recommends \
        ffmpeg graphviz procps libcairo2-dev libpango1.0-dev pkg-config build-essential curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Node runs the web renderer (Playwright drives Chromium frame by frame)
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx

WORKDIR /app

COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir -r requirements.txt

# The build tools (vite) are dev packages: install them all, build the studio page, then drop them
COPY package.json package-lock.json* ./
RUN npm ci || npm install
RUN npx playwright install --with-deps chromium

FROM tools

COPY . .
RUN pip install --no-cache-dir --no-deps -e . \
    && npm run build:studio \
    && npm prune --omit=dev

# Every path the program writes or reads big files from is a mount point
ENV MVS_MODELS_DIR=/models \
    MVS_PROJECTS_DIR=/data/projects \
    MVS_HOST=0.0.0.0 \
    MVS_PORT=8790
VOLUME ["/models", "/app/output", "/app/assets/downloaded", "/data/projects"]

EXPOSE 8790

# The default fills the empty `/app/assets/downloaded` volume with the base kit first (fonts, icons, rivers, the photo
# cut-out; a no-op once they are there), so no scene is drawn without its font, then runs the studio. Offline, the
# studio still starts and says what is missing. Any `mvs ...` command can be given instead.
CMD ["sh", "-c", "mvs fetch-assets || echo 'base kit not complete: run mvs fetch-assets when online'; exec python studio/server/studio_server.py"]
