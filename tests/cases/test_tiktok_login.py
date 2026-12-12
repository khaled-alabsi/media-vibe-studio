"""The TikTok login builds TikTok's own address, takes only its own answer back, and keeps the newest token."""

import hashlib
import importlib.util
import json
import stat
import tempfile
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"  # where the script under test is
NOW = 1_800_000_000.0                                          # a fixed clock for every case, in seconds


def _load_login_script():
    """Give me the TikTok login script loaded as a module."""

    spec = importlib.util.spec_from_file_location("tiktok_login_under_test", SCRIPTS_DIR / "tiktok_login.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _build_answer(access_token: str,
                  refresh_token: str) -> dict:
    """Give me a token answer in the shape TikTok's token address sends."""

    return {"access_token": access_token, "expires_in": 86400, "open_id": "id-1", "refresh_token": refresh_token,
            "refresh_expires_in": 31536000, "scope": "user.info.basic,video.upload", "token_type": "Bearer"}


def _find_error(function, **arguments) -> str:
    """Give me the text of the login error the call raises, or an empty text when it raises none."""

    login_script = arguments.pop("login_script")
    try:
        function(**arguments)
    except login_script.TikTokLoginError as error:
        return str(error)

    return ""


def test_the_login_address_carries_the_hex_challenge_and_both_scopes():
    login_script = _load_login_script()
    verifier = "a" * 43
    address = login_script.build_login_address(client_key="key-1",
                                               state="state-1",
                                               verifier=verifier)
    query = {name: value_list[0] for name, value_list in parse_qs(urlsplit(address).query).items()}
    expected = {"client_key": "key-1", "response_type": "code", "scope": "user.info.basic,video.upload",
                "redirect_uri": "http://127.0.0.1:8723/callback/", "state": "state-1",
                "code_challenge": hashlib.sha256(verifier.encode()).hexdigest(), "code_challenge_method": "S256"}
    harness.check("the address is TikTok's", address.startswith("https://www.tiktok.com/v2/auth/authorize/?"), address)
    harness.check("the address holds every value TikTok asks for", query == expected, str(query))


def test_only_the_answer_to_this_login_is_taken():
    login_script = _load_login_script()
    code = login_script.read_callback(path="/callback/?code=abc%2A1&scopes=video.upload&state=state-1",
                                      state="state-1")
    harness.check("the code is read decoded", code == "abc*1", code)
    foreign = _find_error(login_script.read_callback,
                          login_script=login_script,
                          path="/callback/?code=abc&state=other",
                          state="state-1")
    harness.check("another login's answer is refused", "another login" in foreign, foreign)
    refused = _find_error(login_script.read_callback,
                          login_script=login_script,
                          path="/callback/?error=access_denied&error_description=User+said+no&state=state-1",
                          state="state-1")
    harness.check("TikTok's reason is shown", "User said no" in refused, refused)


def test_a_saved_token_is_private_and_still_good_is_not_renewed():
    login_script = _load_login_script()
    with tempfile.TemporaryDirectory() as folder:
        token_file = Path(folder) / "tiktok" / "token.json"
        login_script.save_token(answer=_build_answer(access_token="first", refresh_token="renew-1"),
                                token_file=token_file,
                                now=NOW)
        mode = stat.S_IMODE(token_file.stat().st_mode)
        harness.check("only the owner's user can read the file", mode == 0o600, oct(mode))
        sent_list = []
        token = login_script.read_access_token(token_file=token_file,
                                               client={"client_key": "key-1", "client_secret": "secret-1"},
                                               now=NOW + 60,
                                               request=sent_list.append)
        harness.check("the saved token is given back", token == "first", token)
        harness.check("TikTok is not asked", sent_list == [], str(len(sent_list)))


def test_every_renewal_uses_the_newest_renewal_token():
    login_script = _load_login_script()
    answer_list = [_build_answer(access_token="second", refresh_token="renew-2"),
                   _build_answer(access_token="third", refresh_token="renew-3")]
    sent_list = []

    def fake_request(form: dict) -> dict:
        sent_list.append(form)
        return answer_list[len(sent_list) - 1]

    with tempfile.TemporaryDirectory() as folder:
        token_file = Path(folder) / "token.json"
        login_script.save_token(answer=_build_answer(access_token="first", refresh_token="renew-1"),
                                token_file=token_file,
                                now=NOW)
        token_list = []
        for day in (2, 4):
            token = login_script.read_access_token(token_file=token_file,
                                                   client={"client_key": "key-1", "client_secret": "secret-1"},
                                                   now=NOW + day * 86400,
                                                   request=fake_request)
            token_list.append(token)
        used_list = [form["refresh_token"] for form in sent_list]
        harness.check("each renewal gives the new token", token_list == ["second", "third"], str(token_list))
        harness.check("the second renewal uses the first one's token", used_list == ["renew-1", "renew-2"], str(used_list))
        saved = json.loads(token_file.read_text(encoding="utf-8"))
        harness.check("the newest renewal token is saved", saved["refresh_token"] == "renew-3", saved["refresh_token"])


def test_an_error_answer_names_the_reason_and_never_the_secret():
    login_script = _load_login_script()
    message = _find_error(login_script.require_token_answer,
                          login_script=login_script,
                          answer={"error": "invalid_grant", "error_description": "Code is expired", "log_id": "1"})
    harness.check("the reason is named", "Code is expired" in message, message)
    with tempfile.TemporaryDirectory() as folder:
        client_file = Path(folder) / "client.json"
        client_file.write_text(json.dumps({"client_key": "key-1", "client_secret": ""}), encoding="utf-8")
        message = _find_error(login_script.read_client,
                              login_script=login_script,
                              client_file=client_file)
        harness.check("the missing value is named", "client_secret" in message, message)
        harness.check("no value is shown", "key-1" not in message, message)
