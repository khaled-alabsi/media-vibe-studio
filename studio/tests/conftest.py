"""Shared test setup: no run reads this machine's own settings, and the page the server serves is built once."""

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

import repo_paths
from fake_model_host import FakeModelHost

# `playbook.local.json` names real model servers on a machine that makes videos: name a file that does not exist in its
# place before anything imports the settings, so a test reaches only the stand-ins it starts itself
os.environ["MVS_LOCAL_SETTINGS_FILE"] = str(Path(tempfile.gettempdir()) / "mvs-tests-no-local-settings.json")


@pytest.fixture(scope="session")
def built_page():
    """Build the studio's page (`npm run build:studio`), so the server has something to serve at `/`."""

    # npm's own file is found by name: on Windows it is `npm.cmd`, which a bare "npm" never starts
    npm_file = shutil.which("npm") or "npm"
    result = subprocess.run([npm_file, "run", "build:studio"], cwd=repo_paths.REPO_ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr

    return repo_paths.PAGE_DIR


def _name_fake_host_for(kind: str, tmp_path):
    """Start a fake model host and name it as d2v's model server of `kind` (`providers.<kind>.url`) until the caller ends;
    a generator that yields the host. d2v's voice cache is moved into the test's folder."""

    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    import config
    from services import tts_service

    host = FakeModelHost().start()
    saved_providers, saved_cache_dir = config.settings.providers, tts_service.CACHE_DIR
    config.settings.providers = config.Settings(**{"providers": {kind: {"url": host.url}}}).providers
    tts_service.CACHE_DIR = tmp_path / "voice-cache"
    try:
        yield host
    finally:
        config.settings.providers, tts_service.CACHE_DIR = saved_providers, saved_cache_dir
        host.stop()


@pytest.fixture
def speech_host(tmp_path):
    """A fake speech host named in `providers.speech.url`: the program has no voice of its own, so every voice the studio
    makes comes from a host."""

    yield from _name_fake_host_for(kind="speech", tmp_path=tmp_path)


@pytest.fixture
def pointing_host(tmp_path):
    """A fake pointing host named in `providers.pointing.url`: it answers points for any picture and any sentence."""

    yield from _name_fake_host_for(kind="pointing", tmp_path=tmp_path)


@pytest.fixture
def cutout_host(tmp_path):
    """A fake background-removal host named in `providers.background_removal.url`: it answers a cut-out for any picture."""

    yield from _name_fake_host_for(kind="background_removal", tmp_path=tmp_path)


@pytest.fixture
def transcription_host(tmp_path):
    """A fake transcription host named in `providers.transcription.url`, the way push to talk gets its words."""

    yield from _name_fake_host_for(kind="transcription", tmp_path=tmp_path)
