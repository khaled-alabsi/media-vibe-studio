#!/usr/bin/env python3
"""Set up this checkout on a new machine in one command: everything the program, its tests and the studio need.

Run it from anywhere with Python 3.12, again whenever a pull changes what the program needs; a step already done is
quick the second time:

    python3.12 scripts/setup_environment.py           # Windows: py -3.12 scripts\\setup_environment.py

It makes the one `.venv/` at the repository root, installs the program and its `mvs` command, the Node libraries, the
browsers the renderer and the browser tests drive, and the base kit `mvs fetch-assets` downloads (fonts, voices, the
speech model, icons, the photo cut-out); the image models are left to `mvs fetch-assets` or `mvs setup-skill-mode`, since
each machine chooses its own. On a first setup run from a terminal it then asks, through `mvs setup-model-server`, which
models the model server (`mvs serve-models`) should have here, and installs the ones you name. System tools it cannot install (FFmpeg, Graphviz, Node.js, ...) are named at the start
with the line that installs them, and the setup goes on: the README's "Requirements" says which part needs which.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
IS_WINDOWS = platform.system() == "Windows"
VENV_DIR = REPO_ROOT / ".venv"
VENV_PYTHON = VENV_DIR / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")
VENV_MVS = VENV_DIR / ("Scripts/mvs.exe" if IS_WINDOWS else "bin/mvs")
NEEDED_PYTHON = (3, 12)

# the system tools the program starts, and how each system installs them
SYSTEM_TOOLS = {
    "ffmpeg": {"Darwin": "brew install ffmpeg", "Linux": "sudo apt-get install ffmpeg", "Windows": "winget install Gyan.FFmpeg"},
    "dot": {"Darwin": "brew install graphviz", "Linux": "sudo apt-get install graphviz", "Windows": "winget install Graphviz.Graphviz"},
    "node": {"Darwin": "brew install node", "Linux": "sudo apt-get install nodejs npm", "Windows": "winget install OpenJS.NodeJS.LTS"},
    "npm": {"Darwin": "brew install node", "Linux": "sudo apt-get install nodejs npm", "Windows": "winget install OpenJS.NodeJS.LTS"},
}


def run_step(title: str, command: list[str], is_needed: bool = True) -> bool:
    """Run one setup step from the repository root and say how it went; a needed step that fails stops the setup."""

    print(f"\n== {title}\n   {' '.join(command)}", flush=True)
    finished = subprocess.run(command, cwd=REPO_ROOT, check=False)
    if finished.returncode == 0:
        return True
    if is_needed:
        sys.exit(f"setup stopped: \"{title}\" failed with exit code {finished.returncode}")
    print(f"   not done (exit code {finished.returncode}); everything else works without it", flush=True)

    return False


def name_missing_tools() -> list[str]:
    """Name each system tool that is not on the search path, with the line that installs it here."""

    system = platform.system()
    missing = [name for name in SYSTEM_TOOLS if shutil.which(name) is None]
    if "dot" in missing and IS_WINDOWS:
        # Graphviz's Windows installer does not add its bin folder to the search path; the program finds it there
        # by itself, so it is named, not counted as missing
        graphviz_bin = Path(os.environ.get("PROGRAMFILES", r"C:\Program Files")) / "Graphviz" / "bin"
        if (graphviz_bin / "dot.exe").is_file():
            missing.remove("dot")
            print(f"Graphviz is installed in {graphviz_bin} but not on the search path; the program finds it there. "
                  f"Add that folder to your user Path to run `dot` yourself.")
    for name in missing:
        print(f"missing system tool: {name}; install it with: {SYSTEM_TOOLS[name].get(system, SYSTEM_TOOLS[name]['Linux'])}")

    return missing


def has_google_chrome() -> bool:
    """Say whether Google Chrome is installed where Playwright's "chrome" channel looks for it on this system."""

    if shutil.which("google-chrome") or shutil.which("google-chrome-stable"):
        return True
    places = {
        "Darwin": [Path("/Applications/Google Chrome.app")],
        "Windows": [Path(os.environ.get(name, "")) / "Google/Chrome/Application/chrome.exe"
                    for name in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA") if os.environ.get(name)],
        "Linux": [Path("/opt/google/chrome/chrome")],
    }

    return any(place.exists() for place in places.get(platform.system(), []))


def main() -> int:
    if sys.version_info[:2] != NEEDED_PYTHON:
        sys.exit(f"run this with Python {NEEDED_PYTHON[0]}.{NEEDED_PYTHON[1]} (this is {platform.python_version()}): "
                 "python3.12 scripts/setup_environment.py")
    missing = name_missing_tools()
    npm = shutil.which("npm")
    is_first_setup = not VENV_PYTHON.exists()
    if is_first_setup:
        run_step("make the one virtual environment at the repository root", [sys.executable, "-m", "venv", str(VENV_DIR)])
    run_step("install the program and its mvs command", [str(VENV_PYTHON), "-m", "pip", "install", "-e", "."])
    if npm:
        # `npm ci` empties node_modules first, which breaks a render or a studio running from this checkout: it runs
        # only on a first setup, and a later one adds what the lock file has new
        has_node_libraries = (REPO_ROOT / "node_modules").exists()
        run_step("install the Node libraries", [npm, "install", "--no-audit", "--no-fund"] if has_node_libraries else [npm, "ci"])
        npx = shutil.which("npx")
        # Chromium draws every web scene; the Linux line also installs the system libraries it needs
        chromium = [npx, "playwright", "install"] + (["--with-deps"] if platform.system() == "Linux" else []) + ["chromium"]
        run_step("install the browser that draws the web scenes", chromium)
        # the studio's preview test plays the preview's H.264 video, which only Google Chrome plays; Chromium does not.
        # Playwright installs Chrome on macOS, Windows and Linux; on Linux it asks for sudo, on Windows for an admin
        if not has_google_chrome():
            run_step("install Google Chrome for the studio's preview test", [npx, "playwright", "install", "chrome"], is_needed=False)
    run_step("download the fonts, voices, speech model, icons and photo cut-out", [str(VENV_MVS), "fetch-assets", "--image-models", "none"])
    if is_first_setup and sys.stdin.isatty():
        # the one question of the setup, asked only when someone can answer it; later setups leave the models alone
        run_step("choose the models the model server has on this machine", [str(VENV_MVS), "setup-model-server"],
                 is_needed=False)
    if missing:
        print(f"\nset up, except the system tools named above: {', '.join(missing)}")
        return 1
    print(f"\nset up: run the unit tests with {VENV_PYTHON.relative_to(REPO_ROOT)} tests/run_tests.py, "
          f"the studio with {VENV_PYTHON.relative_to(REPO_ROOT)} studio/server/studio_server.py")

    return 0


if __name__ == "__main__":
    sys.exit(main())
