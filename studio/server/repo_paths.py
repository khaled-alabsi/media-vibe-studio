"""Where the repository, the program and the studio's own page are, found from this file."""

from __future__ import annotations

import os
from pathlib import Path

REPO_MARKER = Path("main.py")                             # only the repository's root holds the program's entry file


def find_repo_root() -> Path:
    """Give me the repository's root: the first folder above this file that holds the program's entry file."""

    for folder in Path(__file__).resolve().parents:
        if (folder / REPO_MARKER).is_file():
            return folder
    raise FileNotFoundError(f"no folder above {__file__} holds {REPO_MARKER}")


REPO_ROOT = find_repo_root()                              # the repository's root folder
D2V_DIR = REPO_ROOT                                       # the program the studio drives sits at the root
WEB_DIR = REPO_ROOT / "studio" / "web"                    # the studio's page sources (React and Mantine) and its build setup
PAGE_DIR = Path(os.environ.get("MVS_PAGE_DIR") or WEB_DIR / "dist")   # the built page, made by `npm run build:studio`; git ignores it. `MVS_PAGE_DIR` serves another build (a test run on an older page)
TEMPLATES_DIR = D2V_DIR / "renderer_web" / "templates"    # the web templates' pages and their contracts
NODE_MODULES_DIR = REPO_ROOT / "node_modules"             # the libraries the page and the template pages load
PRESENTERS_DIR = D2V_DIR / "assets" / "presenters"        # the avatar faces, one picture each
DEFAULT_PROJECTS_DIR = REPO_ROOT / "output"               # the user's projects, one folder each beside the command-line runs; git ignores `output/`
DEFAULT_SAMPLES_DIR = REPO_ROOT / "studio" / "samples"    # the finished videos kept as samples; git keeps this folder
