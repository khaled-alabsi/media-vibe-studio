# Model workbench

A web app for the model server. One screen for every endpoint it offers: speak text, voices, write down a recording, make
music, draw a picture, cut out, find points, redraw as SVG, presenter clip, and the models in memory. It fits a phone (from 320 px),
a tablet, a laptop and a big screen, in a light and a dark colour scheme.

Each tool has a dropdown of every model the server lists, with a switch "Swap" (default, frees the previous model of that kind) or
"Keep both loaded", and an (i) button per model with its full name, size, licence and the facts the server knows. A model that
cannot run on the server's machine is greyed, cannot be picked, and says why. Results are kept in the browser (IndexedDB, the
newest 300 MB) in the History column.

## Run it on this Mac (no container)

The model server must run on `http://127.0.0.1:8791`.

```
cd model-server-ui
npm ci
npm run build && npm run preview     # the built page on http://127.0.0.1:8796
npm run dev                          # or: the page with hot reload on the same address
```

Both pass `/api` to the model server with `/api` cut off (`vite.config.mjs`). Another model server address:
`MODEL_SERVER_URL=http://other-host:8791 npm run preview`.

## Run it in a container (Docker or Podman)

The image is built from `Containerfile` (node builds the page, nginx serves it and passes `/api` to the model server). The model
server runs on the host machine, not in the image.

```
docker build -f Containerfile -t model-server-ui .
docker run -p 8795:8080 -e MODEL_SERVER_URL=http://host.docker.internal:8791 model-server-ui
```

Podman is the same with `podman` for `docker` and `host.containers.internal` for `host.docker.internal`. Then open
`http://127.0.0.1:8795`. `MODEL_SERVER_URL` has no slash at the end. On Linux Docker, add
`--add-host=host.docker.internal:host-gateway`.

From the repository's `compose.yaml`: `docker compose up model-server-ui` or `podman compose up model-server-ui`; the model
server address is `MODEL_SERVER_URL` in the `.env` file beside it. Nothing is built by hand on a Mac without Docker or Podman:
every push to main that changes this folder is built by `.github/workflows/model-server-ui-image.yml`, tested (the page
comes, `/api` answers 502 when the model server is not there, `nginx -t` passes) and published as
`ghcr.io/<owner>/<repository>-model-server-ui:latest` for amd64 and arm64.

## Tests

| Command | What it runs |
| --- | --- |
| `npm test` | Vitest with Testing Library: the client, the error words, the model groups, the history store, the video job poller, and every tool and component, in a simulated browser |
| `npm run test:e2e` | Playwright in Chromium at 1440, 1100, 768 (touch), 390 (an iPhone 13) and 320 (touch), against the built page and a stand-in model server made from answers saved from the real one (`tests/e2e/fixtures/`). It builds and serves the page itself |
| `MSUI_LIVE_URL=http://127.0.0.1:8796 npx playwright test --config playwright.config.js --project=desktop-1440` | Only `tests/e2e/live.e2e.spec.js`, against the real model server through a running `npm run preview`. It reads the models and speaks one short line with Kokoro; it never calls the image, SVG, points, music or video endpoints |

The browser tests also check, at every width and in both colour schemes, that nothing overflows sideways, that no control is
cut off by the screen, and that the page has no gradient and no purple. Screenshots go to `../temp/model-server-ui/`.

A stand-in model server for developing the page by hand: `node tests/e2e/stub_server.mjs`.

## Where things are

| Path | What |
| --- | --- |
| `src/theme.js` | The one theme file: colours (green hue 150, accent hue 14), fonts (IBM Plex), sizes |
| `src/api/` | The client of the model server and the words for its errors |
| `src/tools/` | One file per tool |
| `src/components/` | The model dropdown, the (i) facts, the memory choice, the result views, the history |
| `tests/unit/`, `tests/e2e/` | Vitest and Playwright |
| `Containerfile`, `nginx/default.conf.template` | The container |
