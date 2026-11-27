"""Shared test setup: the page the server serves is built once for the whole pytest run."""

import subprocess

import pytest

import repo_paths


@pytest.fixture(scope="session")
def built_page():
    """Build the studio's page (`npm run build:studio`), so the server has something to serve at `/`."""

    result = subprocess.run(["npm", "run", "build:studio"], cwd=repo_paths.REPO_ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr

    return repo_paths.PAGE_DIR
