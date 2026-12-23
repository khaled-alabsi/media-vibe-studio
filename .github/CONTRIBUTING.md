# Contributing to media-vibe-studio

Thank you for helping. This page tells you how to set up, test and submit a change.

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md). A change you submit is licensed under
the GNU Affero General Public License v3.0, the license of this repository (see `LICENSE`).

## Report a bug or suggest a feature

Open an issue with the template that fits ([bug report](ISSUE_TEMPLATE/bug_report.md) or
[feature request](ISSUE_TEMPLATE/feature_request.md)). A good bug report holds:

1. What you ran, with the exact command line.
2. What you expected and what happened, with the last console lines.
3. Your system (macOS or Windows, its version, the GPU), the Python and Node versions, and which model host and
   model you used.
4. The run folder's `00_input.json`, and for a scene that failed, the files in its attempt folder. Remove any
   private text first.

Report a security problem privately, as [SECURITY.md](SECURITY.md) says, never in a public issue.

## Set up a development environment

Install the system tools first (see "Install" in the [README](../README.md)). Then, from the repository root:

```bash
python3.12 scripts/setup_environment.py       # Windows: py -3.12 scripts\setup_environment.py
```

The script makes the `.venv/`, runs `pip install -e .`, installs the Node libraries, Chromium (and Google Chrome,
which the studio's preview test needs to play an H.264 video), and the fonts, voices and icons of `mvs fetch-assets`.
It names each system tool that is still missing. When your change needs a new dependency (a package, a browser, a
downloaded file, a system tool), add it to this script and to the `Containerfile` in the same change, so the next
developer and the container get it without asking.

`pip install -e .` installs the packages of `requirements.txt` and the `mvs` command, which runs the code in this
checkout, so a change you make is used at once. `pip install -e ".[host]"` adds the model packages of
`requirements/requirements-host.txt`, which only a computer that runs the models with this environment needs. The server
that runs them is [mvs-sp](https://github.com/khaled-alabsi/mvs-sp), a repository of its own.

Use one virtual environment, the `.venv/` at the repository root. When a change needs a new package, add it with an
exact version to `requirements.txt`, or to `requirements/requirements-host.txt` when it is a model package (the program itself and the container image never import one, except `onnxruntime`, which runs
the 4 MB cut-out on the processor; `tests/cases/test_no_model_packages.py`
checks it). Do not create a second environment inside a folder.

Settings you change for your own machine go in `settings/playbook.local.json` (start from
`settings/playbook.local.example.json`), which git ignores. A secret never goes in a settings file: the settings name an environment variable (`apiKeyEnv`) that holds the key.

## Run the tests

Every command below runs from the repository root unless it says otherwise.

| What | Command |
|---|---|
| The program's unit tests, every render stopped (minutes; the routine check) | `.venv/bin/python tests/run_tests.py` |
| The integration tests, with real rendering (about 40 minutes, every core busy; rarely) | `.venv/bin/python tests/run_tests.py --integration` |
| One case file of the program | `.venv/bin/python tests/run_tests.py media_steps` |
| The studio's server tests (pytest) | `.venv/bin/python -m pytest -q -c studio/pytest.ini studio/tests` |
| One studio server test file | `.venv/bin/python -m pytest -q -c studio/pytest.ini studio/tests/test_export.py` |
| A studio page rule test (Node) | `node --test studio/tests/project_model.test.mjs` |
| A studio browser test (Playwright) | `node --test --test-timeout=600000 studio/tests/studio_page.e2e.test.mjs` |
| The docs lint | `npm --prefix site install && npm --prefix site run lint` |

Notes:

- On Windows, read `.venv/bin/python` as `.venv\Scripts\python.exe`.
- Run the case file your change touches first, and the unit tests before you open a pull request. A name given to
  `run_tests.py` runs that one case file, and an unknown name exits with code 2.
- **Two kinds of test, run apart.** A unit test uses stand-ins for every model, voice and server, and renders nothing:
  the default run stops a case the moment it starts a real render (the scene renderer, Node and Chromium, FFmpeg) and
  lists it as an integration case. Write a new test as a unit test with its render faked; write an integration test
  only for what needs the real picture or video. Run `--integration` rarely: before a release, or after a change to a
  renderer, a template's drawing or the assembly. It renders hundreds of scenes, took 50 minutes at full processor
  load on a Windows laptop, and is never the routine check.
- The integration run drives the whole pipeline with a scripted model: real speech, real renders and real assembly.
  It needs the downloaded assets (`fetch-assets`), FFmpeg, Graphviz and the Node libraries, but no model host.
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
- The program's code in `src/` is in layers: `cli`, then the graph (assembly, routing, one node per module), then
  chains, prompts, schemas, validators and services, then utilities and data carriers. A lower layer never imports a
  higher one. Tests in `tests/cases/` check these rules, so a wrong import fails the suite.
- A validator reads files and returns findings. It never calls a model and never writes a file.
- Only `chat_model_service.py` builds a model client.
- Schemas and state do no input or output.
- The renderer in `renderer/` runs as its own process and imports nothing from `src/`.
- Names say what a thing is. Prefer a plain word over an abbreviation.

One contract, one change: a model answer's schema field, the instruction that teaches it, the template catalogue and
the validator that checks it change together. After a schema change run
`mvs export-schemas`, then the `contract_coherence` case file.

A new scene template needs its renderer (a page and a `<name>.contract.json` file in `renderer_web/templates/`, or a
Manim template in `renderer/` with its row in the renderer's table), its actions, its catalogue text and a test. The
[architecture page](../docs/ARCHITECTURE.md) shows where each part lives.

JavaScript and the studio page:

- The web templates are HTML pages animated with GSAP, in `renderer_web/templates/`. The studio page
  is a React app in `studio/web/src/`, built with Vite (`npm run build:studio`).
- A page text names what the user sees on the screen (a button, a title), never a file path or an internal field.
- Test the page at the widths it supports (320, 390, 768, 1100 and 1440 px) and on touch.

Documentation:

- Pages are Markdown files under `site/pages/`. Write plain, active sentences, and use no em dash.
- A page generated from code says so at its top. Change its builder, never the page.

## Adding a resource (a voice, a picture, a sound)

A picture, sound or model you add needs a license that allows redistribution. Record its license and its credit with
the file, and show the credit where the license asks for it. Do not add a file whose license you cannot name.

## Questions

Open an issue and say what you tried.

## Style examples

A style file in `agent-context/styles/` has an examples folder beside it (`agent-context/styles/examples/<style>/`): a small
picture and the settings of each kind of scene. When you change a style, or a scene's look changes because of feedback, update
that style's examples in the same change. Never put a whole video in the examples.
