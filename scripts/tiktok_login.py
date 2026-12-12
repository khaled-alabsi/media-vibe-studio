"""Makes and keeps the login (a token) for the owner's TikTok account.

First run (once): .venv/bin/python scripts/tiktok_login.py login
  Prints TikTok's own address and waits. The owner opens it, signs in and allows the app; the token is then saved in
  temp/tiktok/tiktok-token.json, which git ignores, so it is never pushed.
Check: .venv/bin/python scripts/tiktok_login.py whoami
  Prints the account's name, and renews the token first when it has run out.

The app's client key and client secret, from its page on developers.tiktok.com, are read from temp/tiktok/client.json:
{"client_key": "...", "client_secret": "..."}. On Windows the Python is .venv/Scripts/python.
"""

import hashlib
import http.server
import json
import os
import secrets
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from pathlib import Path

import certifi

TIKTOK_FOLDER = Path(__file__).resolve().parent.parent / "temp" / "tiktok"  # temp/ is git-ignored: never pushed
CLIENT_FILE = TIKTOK_FOLDER / "client.json"                                 # the app's key and secret
TOKEN_FILE = TIKTOK_FOLDER / "tiktok-token.json"                            # the account's token
LOGIN_ADDRESS = "https://www.tiktok.com/v2/auth/authorize/"                 # TikTok's docs, "Login Kit for Desktop"
TOKEN_ADDRESS = "https://open.tiktokapis.com/v2/oauth/token/"               # TikTok's docs, "Manage User Access Tokens"
ACCOUNT_ADDRESS = "https://open.tiktokapis.com/v2/user/info/"               # TikTok's docs, "Get User Info"
SCOPES = "user.info.basic,video.upload"                                     # read the account's name, send it drafts
CALLBACK_PORT = 8723                                                        # the port registered on the app's page
CALLBACK_PATH = "/callback/"                                                # the path registered on the app's page
REDIRECT_ADDRESS = f"http://127.0.0.1:{CALLBACK_PORT}{CALLBACK_PATH}"       # must equal the registered address exactly
RENEW_BEFORE_SECONDS = 300                                                  # our choice: renew 5 minutes before the end
REQUEST_TIMEOUT_SECONDS = 30                                                # our choice: TikTok answers within seconds


class TikTokLoginError(Exception):
    """The login could not be made, read or renewed; the text says why and what to do."""


def send_request(request: urllib.request.Request) -> dict:
    """Give me TikTok's answer to a request, an error answer included."""

    context = ssl.create_default_context(cafile=certifi.where())
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS, context=context) as response:
            return json.loads(response.read())
    except urllib.error.HTTPError as error:
        # TikTok sends its reason as JSON with a refused request, and the caller shows that reason
        return json.loads(error.read())


def _request_token(form: dict) -> dict:
    """Give me TikTok's answer to a request for a token."""

    request = urllib.request.Request(url=TOKEN_ADDRESS,
                                     data=urllib.parse.urlencode(form).encode(),
                                     headers={"Content-Type": "application/x-www-form-urlencoded"})

    return send_request(request)


def read_client(client_file: Path) -> dict:
    """Give me the app's client key and client secret."""

    if not client_file.exists():
        raise TikTokLoginError(f"{client_file} is missing: save the app's client_key and client_secret there")
    client = json.loads(client_file.read_text(encoding="utf-8-sig"))
    for name in ("client_key", "client_secret"):
        if not client.get(name):
            raise TikTokLoginError(f"{client_file} has no {name}")

    return client


def build_login_address(client_key: str,
                        state: str,
                        verifier: str) -> str:
    """Give me TikTok's address where the owner allows the app."""

    challenge = hashlib.sha256(verifier.encode()).hexdigest()  # TikTok wants it in hex, where the standard says base64
    query = urllib.parse.urlencode({"client_key": client_key, "response_type": "code", "scope": SCOPES,
                                    "redirect_uri": REDIRECT_ADDRESS, "state": state, "code_challenge": challenge,
                                    "code_challenge_method": "S256"})

    return f"{LOGIN_ADDRESS}?{query}"


def read_callback(path: str,
                  state: str) -> str:
    """Give me the code TikTok sent back to this login."""

    query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
    if query.get("state") != [state]:
        raise TikTokLoginError("the answer belongs to another login: run login again and open the new address")
    if "code" not in query:
        reason = query.get("error_description") or query.get("error") or ["no reason given"]
        raise TikTokLoginError(f"TikTok did not allow the login: {reason[0]}")

    return query["code"][0]


def require_token_answer(answer: dict) -> None:
    """Refuse an answer with no token in it, with TikTok's reason."""

    if not answer.get("access_token") or not answer.get("refresh_token"):
        reason = answer.get("error_description") or answer.get("error") or "no reason given"
        raise TikTokLoginError(f"TikTok gave no token: {reason}")


def save_token(answer: dict,
               token_file: Path,
               now: float) -> None:
    """Save the token so that only this computer's user can read it."""

    require_token_answer(answer)
    record = {"access_token": answer["access_token"], "refresh_token": answer["refresh_token"],
              "open_id": answer.get("open_id"), "scope": answer.get("scope"), "expires_at": now + answer["expires_in"],
              "refresh_expires_at": now + answer["refresh_expires_in"]}
    token_file.parent.mkdir(parents=True, exist_ok=True)
    # written beside the old file first, since a half-written file would lose the only renewal token
    new_file = token_file.with_suffix(".new")
    new_file.unlink(missing_ok=True)
    descriptor = os.open(new_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as file:
        json.dump(record, file, indent=2)
    new_file.replace(token_file)


def read_access_token(token_file: Path,
                      client: dict,
                      now: float,
                      request: Callable[[dict], dict] = _request_token) -> str:
    """Give me a token that works now, renewed when the saved one has run out."""

    if not token_file.exists():
        raise TikTokLoginError("there is no TikTok login yet: run scripts/tiktok_login.py login")
    record = json.loads(token_file.read_text(encoding="utf-8"))
    if now < record["expires_at"] - RENEW_BEFORE_SECONDS:
        return record["access_token"]

    answer = request({"client_key": client["client_key"], "client_secret": client["client_secret"],
                      "grant_type": "refresh_token", "refresh_token": record["refresh_token"]})
    save_token(answer=answer, token_file=token_file, now=now)

    return answer["access_token"]


def read_account_name(access_token: str) -> str:
    """Give me the name of the TikTok account the token belongs to."""

    request = urllib.request.Request(url=f"{ACCOUNT_ADDRESS}?fields=open_id,display_name",
                                     headers={"Authorization": f"Bearer {access_token}"})
    answer = send_request(request)
    if answer.get("error", {}).get("code") != "ok":
        raise TikTokLoginError(f"TikTok did not give the account's name: {answer.get('error', {}).get('message')}")

    return answer["data"]["user"]["display_name"]


class _CallbackServer(http.server.HTTPServer):
    """Waits on this computer for the one answer TikTok sends back."""

    callback_path = ""


class _CallbackHandler(http.server.BaseHTTPRequestHandler):
    """Keeps the answer's address and tells the owner to go back to the terminal."""

    def do_GET(self) -> None:
        is_answer = urllib.parse.urlsplit(self.path).path == CALLBACK_PATH
        self.send_response(200 if is_answer else 404)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        if is_answer:
            self.server.callback_path = self.path
            self.wfile.write(b"TikTok has answered. You can close this page; the terminal says if the login worked.")

    def log_message(self, *arguments) -> None:
        """Print nothing, since the request line holds the login's code."""


def login() -> None:
    """Make the login: print TikTok's address, wait for the owner, save the token."""

    client = read_client(client_file=CLIENT_FILE)
    state = secrets.token_urlsafe(24)
    verifier = secrets.token_hex(32)  # 64 characters; TikTok takes 43 to 128
    address = build_login_address(client_key=client["client_key"],
                                  state=state,
                                  verifier=verifier)
    with _CallbackServer(("127.0.0.1", CALLBACK_PORT), _CallbackHandler) as server:
        print(f"Open this address, sign in and allow the app:\n{address}", flush=True)
        while not server.callback_path:
            server.handle_request()
        callback_path = server.callback_path

    code = read_callback(path=callback_path, state=state)
    answer = _request_token({"client_key": client["client_key"], "client_secret": client["client_secret"], "code": code,
                             "grant_type": "authorization_code", "redirect_uri": REDIRECT_ADDRESS,
                             "code_verifier": verifier})
    save_token(answer=answer, token_file=TOKEN_FILE, now=time.time())
    print(f"saved {TOKEN_FILE}")


def print_account_name() -> None:
    """Print the name of the account the saved login belongs to."""

    access_token = read_access_token(token_file=TOKEN_FILE,
                                     client=read_client(client_file=CLIENT_FILE),
                                     now=time.time())
    print(f"TikTok account: {read_account_name(access_token)}")


def main() -> int:
    """Run the command named on the command line."""

    command_dict = {"login": login, "whoami": print_account_name}
    if len(sys.argv) != 2 or sys.argv[1] not in command_dict:
        print("usage: tiktok_login.py login | whoami", file=sys.stderr)

        return 2
    try:
        command_dict[sys.argv[1]]()
    except TikTokLoginError as error:
        print(error, file=sys.stderr)

        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
