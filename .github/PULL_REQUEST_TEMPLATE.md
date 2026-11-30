## What was wrong, and what works now

<!-- One or two plain sentences, for example: "A table cut off its last column; now every column fits." -->

## What changed

<!-- The main parts of the change. -->

## How you tested it

Tick what you ran and say what you could not run (a platform, a model host).

- [ ] The unit tests: `cd media-vibe-studio && ../.venv/bin/python tests/run_tests.py`
- [ ] For a change to a renderer, a template's drawing or the assembly: the integration tests, `tests/run_tests.py --integration`
- [ ] The case file for the change: `tests/run_tests.py <case>`
- [ ] The studio tests, if the studio changed (pytest and `node --test`)
- [ ] A real run or a rendered scene, if a template, a voice or the assembly changed

Not tested, and why:

## Checklist

- [ ] The change has a test that fails without it.
- [ ] A schema, its instruction, the catalogue and the validator changed together, and `export-schemas` was run, if a model answer changed.
- [ ] The documentation is updated for a new or changed feature.
- [ ] A resource I added (picture, sound, voice) has a license that allows redistribution, recorded with its credit.
- [ ] No secret, private path or private text is in the change.
- [ ] I read CONTRIBUTING.md and agree to the Code of Conduct.

## Related issue

<!-- Closes #... -->
