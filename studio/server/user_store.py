"""Who may use the studio: the users with their passwords, and the signed session a login gives the browser.

A session is the user's name and a signature made with a key only the server holds, so it stays valid across server
restarts and needs no list of sessions; a browser keeps it for 30 days, so closing the page never logs anyone out.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from pathlib import Path

from studio_errors import StudioLoginError

DEFAULT_USER_PASSWORD_DICT = {"admin": "admin"}   # the owner's first user, hard-coded at his request until accounts come
SESSION_COOKIE = "mvs_session"                    # the cookie the browser sends with every call
SESSION_SECONDS = 30 * 24 * 3600                  # a login lasts a month in the browser
SESSION_KEY_FILE = ".session-key"                 # beside the projects, never in git (`output/` is ignored)


def _read_session_key(projects_dir: Path) -> bytes:
    """The key is made once per projects folder and kept, so a restarted server accepts yesterday's login."""

    key_file = projects_dir / SESSION_KEY_FILE
    if not key_file.is_file():
        key_file.write_text(secrets.token_hex(32), encoding="utf-8")

    return key_file.read_text(encoding="utf-8").strip().encode("utf-8")


def _sign_user_name(user_name: str,
                    session_key: bytes) -> str:

    return hmac.new(key=session_key, msg=user_name.encode("utf-8"), digestmod=hashlib.sha256).hexdigest()


def load_users(users_file: Path | None) -> dict[str, str]:
    """Give me every user and password: from a JSON file `{"name": "password"}` when one is named, else admin."""

    if users_file is None:
        return dict(DEFAULT_USER_PASSWORD_DICT)

    return json.loads(users_file.read_text(encoding="utf-8-sig"))   # Windows PowerShell saves it with a byte-order mark


def check_login(user_password_dict: dict[str, str],
                user_name: str,
                password: str) -> None:
    """Refuse a name the studio does not know, or a wrong password, with one message for both."""

    known_password = user_password_dict.get(user_name)
    if known_password is None or not hmac.compare_digest(known_password, password):
        raise StudioLoginError("The user name or the password is wrong. Check both and try again.")


def make_session_token(projects_dir: Path,
                       user_name: str) -> str:
    """Give me the session a login hands the browser: the name and its signature."""

    signature = _sign_user_name(user_name=user_name, session_key=_read_session_key(projects_dir=projects_dir))

    return f"{user_name}:{signature}"


def read_session_user(projects_dir: Path,
                      user_password_dict: dict[str, str],
                      session_token: str) -> str:
    """Give me the user a session belongs to; refuse a session that is missing, forged or of a removed user."""

    user_name, _, signature = session_token.partition(":")
    expected = _sign_user_name(user_name=user_name, session_key=_read_session_key(projects_dir=projects_dir))
    if not signature or not hmac.compare_digest(expected, signature) or user_name not in user_password_dict:
        raise StudioLoginError("You are not logged in. Log in again.")

    return user_name
