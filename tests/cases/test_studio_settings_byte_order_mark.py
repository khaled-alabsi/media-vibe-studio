"""The studio starts with a settings file Windows saved with a byte-order mark.

Defect: in the container on Windows the studio stopped at start with "Unexpected UTF-8 BOM", since Windows PowerShell's
`Set-Content -Encoding utf8` writes `playbook.local.json` with a byte-order mark and the studio's settings reader
refused it, while the video command's reader accepted it.
Fix: the studio's reader reads the settings files as `utf-8-sig`, which takes the file with the mark or without it."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from support.harness import check

STUDIO_SERVER_DIR = Path(__file__).resolve().parents[2] / "studio" / "server"
sys.path.insert(0, str(STUDIO_SERVER_DIR))
import maker_service  # noqa: E402  the studio's own settings reader
import repo_paths  # noqa: E402  where the studio looks for the settings files

LANGUAGE_URL = "http://host.containers.internal:1234/v1"


def _read_language_url(settings_text: str,
                       encoding: str) -> str:
    """The language host's address the studio reads from a settings file holding this text in this encoding."""

    old_folder = repo_paths.D2V_DIR
    with tempfile.TemporaryDirectory() as folder:
        settings_dir = Path(folder) / "settings"
        settings_dir.mkdir()
        (settings_dir / "playbook.local.json").write_text(settings_text, encoding=encoding)
        repo_paths.D2V_DIR = Path(folder)
        try:
            settings = maker_service.read_maker_settings(environment={})
        finally:
            repo_paths.D2V_DIR = old_folder

    return settings.language_url


def test_the_studio_reads_a_settings_file_saved_with_a_byte_order_mark_defect():
    settings_text = json.dumps({"lmstudioBaseUrl": LANGUAGE_URL})
    marked_url = _read_language_url(settings_text=settings_text, encoding="utf-8-sig")
    plain_url = _read_language_url(settings_text=settings_text, encoding="utf-8")
    check("a settings file with a byte-order mark gives the language host", marked_url == LANGUAGE_URL, marked_url)
    check("a settings file without one gives it too", plain_url == LANGUAGE_URL, plain_url)


def test_the_studio_reads_a_users_file_saved_with_a_byte_order_mark_defect():
    """Defect: the users file (`MVS_USERS_FILE`) was read as plain `utf-8`, so one Windows PowerShell saved stopped the
    studio at start with "Unexpected UTF-8 BOM". Fix: it is read as `utf-8-sig` too."""

    import user_store  # noqa: E402  the studio's reader of who may log in

    users = {"anna": "her-password"}
    with tempfile.TemporaryDirectory() as folder:
        users_file = Path(folder) / "users.json"
        users_file.write_text(json.dumps(users), encoding="utf-8-sig")
        try:
            loaded = user_store.load_users(users_file=users_file)
        except ValueError as error:
            loaded = str(error)
    check("a users file with a byte-order mark gives its users", loaded == users, loaded)
