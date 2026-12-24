"""Stores files on the owner's home share server (Pingvin Share X), one share per thing kept, with no end date. The
server's address and the agents login come from `~/.agents/skills/_secrets/pingvin-agents.env`.

Used by `scripts/youtube_upload.py` (every uploaded video and its metadata) and by the private copy tool of the upload
protocol (each build as it was made)."""

import json
import re
import ssl
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

LOGIN_PATH = Path.home() / ".agents/skills/_secrets/pingvin-agents.env"   # the agents login of the share server
URL_KEY = "PINGVIN_HOME_URL"                                  # the server inside the house
CHUNK_KEY = "share.chunkSize"                                 # the server's own piece size, read from `/api/configs`
CONNECT_SECONDS = 30                                          # a server that is off answers nothing: give up after this
PIECE_SECONDS = 600                                           # our choice: a piece of 10 MB on a slow or shared line
CERTIFICATE_FILE = "/etc/ssl/cert.pem"                        # the python.org Python on a Mac has no certificates
SHARE_ID_PATTERN = re.compile(r"[^A-Za-z0-9_-]")              # the characters a share's id may not hold
SHARE_ID_MAX = 50                                             # the longest id the server takes
SHARE_NAME_MAX = 30                                           # the longest name the server takes
open_url = urllib.request.urlopen                             # a test puts a stand-in here


def _read_login() -> dict[str, str]:
    """Give me the share server's address and the agents login from the secrets file."""

    login_dict = {}
    for line in LOGIN_PATH.read_text(encoding="utf-8-sig").splitlines():
        key, separator, value = line.partition("=")
        if separator:
            login_dict[key.strip()] = value.strip().strip("\"'")
    for key in (URL_KEY, "PINGVIN_USER", "PINGVIN_PASSWORD"):
        if not login_dict.get(key):
            raise LookupError(f"{key} is not in {LOGIN_PATH}")

    return login_dict


def build_certificate_context() -> ssl.SSLContext:
    """Give me the certificates a server is checked against: the Mac's file where there is one, else the system's own."""

    certificate_file = CERTIFICATE_FILE if Path(CERTIFICATE_FILE).is_file() else None

    return ssl.create_default_context(cafile=certificate_file)


def _call(url: str,
          body: bytes | None,
          token: str | None,
          content_type: str = "application/json",
          method: str = "POST",
          wait_seconds: int = CONNECT_SECONDS) -> dict | list:
    """Give me the server's answer to one call, read as JSON."""

    header_dict = {"Content-Type": content_type}
    if token:
        header_dict["Cookie"] = f"access_token={token}"
    request = urllib.request.Request(url, data=body, headers=header_dict, method=method)
    with open_url(request, context=build_certificate_context(), timeout=wait_seconds) as response:
        return json.loads(response.read() or b"{}")


def find_chunk_bytes(server_url: str,
                     token: str) -> int:
    """Give me the largest piece the server takes, from its own settings: a larger one is refused whole."""

    setting_list = _call(url=f"{server_url}/api/configs", body=None, token=token, method="GET")
    for setting in setting_list:
        if setting["key"] == CHUNK_KEY:
            return int(setting["value"])

    raise LookupError(f"{CHUNK_KEY} is not in {server_url}/api/configs")


read_chunk_bytes = find_chunk_bytes                           # a test puts a stand-in here


def _create_share(server_url: str,
                  token: str,
                  share: dict) -> None:
    """Make the share; a share of that name an earlier failed upload left unfinished is removed and made again."""

    try:
        _call(url=f"{server_url}/api/shares", body=json.dumps(share).encode(), token=token)
    except urllib.error.HTTPError as error:                   # the server lists no unfinished share, yet keeps its name
        if error.code != 400 or b"already in use" not in error.read():
            raise
        _call(url=f"{server_url}/api/shares/{share['id']}", body=None, token=token, method="DELETE")
        _call(url=f"{server_url}/api/shares", body=json.dumps(share).encode(), token=token)


def _send_file(server_url: str,
               token: str,
               share_id: str,
               file_name: str,
               file_path: Path,
               chunk_bytes: int) -> None:
    """Send one file into the share under `file_name`, in pieces of the server's size; every piece after the first
    names its file."""

    piece_count = max(1, -(-file_path.stat().st_size // chunk_bytes))
    file_id = None
    with file_path.open("rb") as opened_file:                 # a video is never held whole in memory
        for piece_index in range(piece_count):
            query_dict = {"name": file_name, "chunkIndex": piece_index, "totalChunks": piece_count}
            if file_id:
                query_dict["id"] = file_id
            answer = _call(url=f"{server_url}/api/shares/{share_id}/files?{urlencode(query_dict)}",
                           body=opened_file.read(chunk_bytes),
                           token=token,
                           content_type="application/octet-stream",
                           wait_seconds=PIECE_SECONDS)
            file_id = answer["id"]


def build_share_id(name: str) -> str:
    """Give me a share id the server takes, made from `name`."""

    return SHARE_ID_PATTERN.sub("-", name)[:SHARE_ID_MAX]


def store_files(share_id: str,
                file_dict: dict[str, Path],
                description: str) -> str:
    """Give me the link of a share that holds every file of `file_dict` whole, kept with no end date.
    `file_dict`: each file's name on the server, and the file."""

    # 1. Sign in; the token lasts 15 minutes, longer than one video's upload.
    login_dict = _read_login()
    server_url = login_dict[URL_KEY].rstrip("/")
    sign_in = {"username": login_dict["PINGVIN_USER"], "password": login_dict["PINGVIN_PASSWORD"]}
    token = _call(url=f"{server_url}/api/auth/signIn", body=json.dumps(sign_in).encode(), token=None)["accessToken"]
    share_link = f"{server_url}/share/{share_id}"
    total_bytes = sum(file_path.stat().st_size for file_path in file_dict.values())

    # 2. A finished share of this name of the same size is the copy; one of another size is never touched.
    finished_dict = {owned["id"]: owned for owned in _call(url=f"{server_url}/api/shares", body=None, token=token,
                                                           method="GET")}
    if share_id in finished_dict:
        if int(finished_dict[share_id]["size"]) == total_bytes:
            return share_link
        raise ValueError(f"the share {share_id} already holds {finished_dict[share_id]['size']} bytes, "
                         f"the files {total_bytes}")

    # 3. The share, then its files, then the share read back: the copy counts only when every file is there whole.
    share = {"id": share_id, "name": share_id[:SHARE_NAME_MAX], "expiration": "never", "recipients": [],
             "security": {}, "description": description}
    chunk_bytes = read_chunk_bytes(server_url=server_url, token=token)
    _create_share(server_url=server_url, token=token, share=share)
    try:
        for file_name, file_path in file_dict.items():
            _send_file(server_url=server_url,
                       token=token,
                       share_id=share_id,
                       file_name=file_name,
                       file_path=file_path,
                       chunk_bytes=chunk_bytes)
        _call(url=f"{server_url}/api/shares/{share_id}/complete", body=b"", token=token)
        stored = _call(url=f"{server_url}/api/shares/{share_id}/from-owner", body=None, token=token, method="GET")
        stored_size_dict = {stored_file["name"]: int(stored_file["size"]) for stored_file in stored.get("files", [])}
        for file_name, file_path in file_dict.items():
            if stored_size_dict.get(file_name) != file_path.stat().st_size:
                raise ValueError(f"the share holds {stored_size_dict.get(file_name)} bytes of {file_name}, "
                                 f"the file {file_path.stat().st_size}")
    except (OSError, KeyError, ValueError):                   # an empty or half share is no copy: remove it, then say why
        _call(url=f"{server_url}/api/shares/{share_id}", body=None, token=token, method="DELETE")
        raise

    return share_link
