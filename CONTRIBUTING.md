# Contributing to media-vibe-studio

Thank you for helping. This page tells you how to set up, test and submit a change.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). A change you submit is licensed under
the GNU Affero General Public License v3.0, the license of this repository (see `LICENSE`).

## Report a bug or suggest a feature

Open an issue with the template that fits ([bug report](.github/ISSUE_TEMPLATE/bug_report.md) or
[feature request](.github/ISSUE_TEMPLATE/feature_request.md)). A good bug report holds:

1. What you ran, with the exact command line.
2. What you expected and what happened, with the last console lines.
3. Your system (macOS or Windows, its version, the GPU), the Python and Node versions, and which model host and
   model you used.
4. The run folder's `00_input.json`, and for a scene that failed, the files in its attempt folder. Remove any
   private text first.

Report a security problem privately, as [SECURITY.md](SECURITY.md) says, never in a public issue.

## Set up a development environment

Install the system tools first (see "Install" in the [README](README.md)). Then, from the repository root:

```bash
python3.12 -m venv .venv                      # Windows: py -3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt     # Windows: .venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci
npx playwright install chromium
cd media-vibe-studio && ../.venv/bin/python main.py fetch-assets
```

Use one virtual environment, the `.venv/` at the repository root, and one `requirements.txt`. When a change needs a
new package, add it to `requirements.txt` with an exact version. Do not create a second environment inside a
folder.

Settings you change for your own machine go in `media-vibe-studio/playbook.local.json`, which git ignores. A secret
never goes in a settings file: the settings name an environment variable (`apiKeyEnv`) that holds the key.

## Run the tests

Every command below runs from the repository root unless it says otherwise.

| What | Command |
|---|---|
| The program's whole offline suite (no model host needed) | `cd media-vibe-studio && ../.venv/bin/python tests/run_tests.py` |
| One case file of the program | `cd media-vibe-studio && ../.venv/bin/python tests/run_tests.py media_steps` |
| The studio's server tests (pytest) | `.venv/bin/python -m pytest -q -c studio/pytest.ini studio/tests` |
| One studio server test file | `.venv/bin/python -m pytest -q -c studio/pytest.ini studio/tests/test_export.py` |
| A studio page rule test (Node) | `node --test studio/tests/project_model.test.mjs` |
| A studio browser test (Playwright) | `node --test --test-timeout=600000 studio/tests/studio_page.e2e.test.mjs` |
| The docs lint | `npm --prefix docs install && npm --prefix docs run lint` |

Notes:

- On Windows, read `.venv/bin/python` as `.venv\Scripts\python.exe`.
- Run the case file your change touches first, and the whole suite before you open a pull request. A name given to
  `run_tests.py` runs that one case file, and an unknown name exits with code 2.
- The offline suite drives the whole pipeline with a scripted model: real speech, real renders and real assembly. It
  needs the downloaded assets (`fetch-assets`), FFmpeg, Graphviz and the Node libraries, but no model host.
- The studio's Node tests are plain `node --test` files in `studio/tests/`, named `*.test.mjs`. The `*.e2e.test.mjs`
  files drive the page in headless Chromium and take minutes. The studio page is built first with
  `npm run build:studio`, which the pytest run does by itself.
- A scene's layout checks and renders run real Manim and Chromium, so a first run is slower than a later one.

## Branch and pull-request flow

1. Fork the repository and make a branch from `main` with a short, descriptive name (`fix-table-overflow`,
   `add-venn-template`).
2. Keep one change in one branch. A bug fix, a feature and a clean-up are three pull requests.
3. Write a test that fails without your change and passes with it. A bug fix names the fault it fixed in the test's
   comment.
4. Run the tests that your change touches, then the whole offline suite.
5. Commit with a message that says in plain words what was wrong and what works now ("a table no longer cuts its
   last column off"), not the names of internal functions.
6. Open a pull request against `main` and fill in the template. Say what you tested and what you could not test
   (for example a platform you do not have).
7. A maintainer reviews it. Push fixes to the same branch. The pull request is merged when the tests pass and a
   maintainer approves.

## Code style

Python:

- Python 3.12, type hints as the neighbouring modules write them, and at most five parameters on a public function.
- The program's code in `media-vibe-studio/src/` is in layers: `cli`, then the graph (assembly, routing, one node per
  module), then chains, prompts, schemas, validators and services, then utilities and data carriers. A lower layer
  never imports a higher one. Tests in `media-vibe-studio/tests/cases/` check these rules, so a wrong import fails
  the suite.
- A validator reads files and returns findings. It never calls a model and never writes a file.
- Only `chat_model_service.py` builds a model client.
- Schemas and state do no input or output.
- The renderer in `media-vibe-studio/renderer/` runs as its own process and imports nothing from
  `media-vibe-studio/src/`.
- Names say what a thing is. Prefer a plain word over an abbreviation.

One contract, one change: a model answer's schema field, the instruction that teaches it, the template catalogue and
the validator that checks it change together. After a schema change run
`../.venv/bin/python main.py export-schemas` from `media-vibe-studio/`, then the `contract_coherence` case file.

A new scene template needs its renderer (a page and a `<name>.contract.json` file in
`media-vibe-studio/renderer_web/templates/`, or a Manim template in `media-vibe-studio/renderer/` with its row in the
renderer's table), its actions, its catalogue text and a test. The
[architecture page](docs/ARCHITECTURE.md) shows where each part lives.

JavaScript and the studio page:

- The web templates are HTML pages animated with GSAP, in `media-vibe-studio/renderer_web/templates/`. The studio page
  is a React app in `studio/web/src/`, built with Vite (`npm run build:studio`).
- A page text names what the user sees on the screen (a button, a title), never a file path or an internal field.
- Test the page at the widths it supports (320, 390, 768, 1100 and 1440 px) and on touch.

Documentation:

- Pages are Markdown files under `docs/`. Write plain, active sentences, and use no em dash.
- A page generated from code says so at its top. Change its builder, never the page.

## Adding a resource (a voice, a picture, a sound)

A picture, sound or model you add needs a license that allows redistribution. Record its license and its credit with
the file, and show the credit where the license asks for it. Do not add a file whose license you cannot name.

## Questions

Open an issue and say what you tried.
