"""Files go to the home share server whole, in pieces of the server's own size, one share per thing kept."""

import importlib.util
import io
import json
import tempfile
import urllib.error
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"
PASSWORD = "made-up-password"
TOKEN = "made-up-token"
SERVER_URL = "https://share.example.test"


class FakeResponse(io.BytesIO):
    """A stand-in for the answer `urllib` gives: a body that also closes as a `with` block."""

    def __enter__(self):
        return self

    def __exit__(self, *error):
        self.close()


class FakeServer:
    """A stand-in for the share server: it signs in, keeps each share's files, and lists finished shares only."""

    def __init__(self):
        self.request_list = []
        self.file_dict = {}                                           # each stored file's name and its bytes
        self.share_set = set()                                        # every share's id, finished or not
        self.finished_dict = {}                                       # a finished share's id and its size
        self.chunk_bytes = 8                                          # the server's own piece size, `share.chunkSize`
        self.timeout_dict = {}                                        # each called path and the seconds it was given

    def open_url(self, request, **options):
        self.request_list.append(request)
        url = urlparse(request.full_url)
        self.timeout_dict[url.path] = options["timeout"]
        if url.path == "/api/configs":
            return FakeResponse(json.dumps([{"key": "share.chunkSize", "value": str(self.chunk_bytes)}]).encode())
        if url.path == "/api/auth/signIn":
            return FakeResponse(json.dumps({"accessToken": TOKEN}).encode())
        assert request.get_header("Cookie") == f"access_token={TOKEN}", "every call after the sign-in carries the token"
        if url.path == "/api/shares" and request.get_method() == "GET":
            share_list = [{"id": share_id, "size": size} for share_id, size in self.finished_dict.items()]
            return FakeResponse(json.dumps(share_list).encode())
        if url.path == "/api/shares" and request.get_method() == "POST":
            share_id = json.loads(request.data)["id"]
            if share_id in self.share_set:
                raise urllib.error.HTTPError(request.full_url, 400, "Bad Request", {},
                                             io.BytesIO(b'{"message":"Share id already in use"}'))
            self.share_set.add(share_id)
            return FakeResponse(json.dumps({"id": share_id}).encode())
        if url.path.startswith("/api/shares/") and request.get_method() == "DELETE":
            self.share_set.discard(url.path.split("/")[3])
            self.finished_dict.pop(url.path.split("/")[3], None)
            return FakeResponse(b"{}")
        if url.path.endswith("/files"):
            if len(request.data) > self.chunk_bytes:                  # nginx answers a piece over the limit this way
                raise urllib.error.HTTPError(request.full_url, 413, "Request Entity Too Large", {}, None)
            name = parse_qs(url.query)["name"][0]
            self.file_dict[name] = self.file_dict.get(name, b"") + request.data
            return FakeResponse(json.dumps({"id": f"id-of-{name}", "name": name}).encode())
        if url.path.endswith("/complete"):
            self.finished_dict[url.path.split("/")[3]] = sum(len(data) for data in self.file_dict.values())
            return FakeResponse(b"{}")
        if url.path.endswith("/from-owner"):
            file_list = [{"name": name, "size": str(len(data))} for name, data in self.file_dict.items()]
            return FakeResponse(json.dumps({"files": file_list}).encode())
        raise AssertionError(f"a call the module should not make: {request.get_method()} {request.full_url}")


def _load_share_module(server: FakeServer,
                       folder: Path):
    """Give me the share module loaded fresh, talking to `server` with a login file in `folder`."""

    spec = importlib.util.spec_from_file_location("home_share_upload_under_test", SCRIPTS_DIR / "home_share_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.LOGIN_PATH = folder / "login.env"
    module.LOGIN_PATH.write_text(f"PINGVIN_HOME_URL={SERVER_URL}\nPINGVIN_USER=agents\nPINGVIN_PASSWORD={PASSWORD}\n",
                                 encoding="utf-8")
    module.open_url = server.open_url

    return module


class PieceOnlyPath(type(Path())):
    """A file that may be opened and read in pieces, never read whole into memory."""

    def read_bytes(self):
        raise AssertionError(f"{self.name} was read whole into memory")


def test_a_video_is_read_in_pieces_and_never_whole_into_memory_defect():
    # Defect: a 145 MB video was read whole into memory before its first piece went out, on a Mac that had no memory free, and the
    # system wrote the rest of its memory to the full disk. Fix: each piece is read from the file right before it is sent.
    server = FakeServer()
    with tempfile.TemporaryDirectory() as folder_name:
        share_module = _load_share_module(server=server, folder=Path(folder_name))
        video_path = PieceOnlyPath(folder_name) / "video.mp4"
        video_path.write_bytes(b"0123456789abcdefghi")
        empty_path = PieceOnlyPath(folder_name) / "empty.txt"
        empty_path.write_bytes(b"")
        share_module.store_files(share_id="my-video", file_dict={"video.mp4": video_path, "empty.txt": empty_path},
                                 description="a test")
    harness.check("the pieces make the whole file again, and an empty file is stored empty",
                  server.file_dict == {"video.mp4": b"0123456789abcdefghi", "empty.txt": b""}, str(server.file_dict))


def test_files_are_stored_whole_in_one_share():
    server = FakeServer()
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        share_module = _load_share_module(server=server, folder=folder)
        video_path = folder / "video.mp4"
        video_path.write_bytes(b"film" * 5)
        metadata_path = folder / "metadata.json"
        metadata_path.write_bytes(b'{"id": 1}')
        link = share_module.store_files(share_id="my-video",
                                        file_dict={"my-video.mp4": video_path, "metadata.json": metadata_path},
                                        description="a test")
    harness.check("the link names the share", link == f"{SERVER_URL}/share/my-video", link)
    harness.check("both files are there whole",
                  server.file_dict == {"my-video.mp4": b"film" * 5, "metadata.json": b'{"id": 1}'},
                  str(server.file_dict))
    share_request = next(request for request in server.request_list
                         if request.full_url.endswith("/api/shares") and request.get_method() == "POST")
    harness.check("the share has no end date", json.loads(share_request.data)["expiration"] == "never")
    harness.check("a password never goes in a URL",
                  all(PASSWORD not in request.full_url for request in server.request_list))


def test_a_machine_without_the_macs_certificate_file_stores_files_defect():
    # Defect: on Windows no file could be stored: the certificates were read from a path only a Mac has ("No such file or directory").
    # Fix: where that file is missing, the system's own certificates are read.
    server = FakeServer()
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        share_module = _load_share_module(server=server, folder=folder)
        share_module.CERTIFICATE_FILE = str(folder / "no-such-file.pem")
        video_path = folder / "video.mp4"
        video_path.write_bytes(b"film")
        share_module.store_files(share_id="windows", file_dict={"windows.mp4": video_path}, description="a test")
    harness.check("the file is stored", server.file_dict == {"windows.mp4": b"film"}, str(server.file_dict))


def test_a_piece_on_a_slow_line_gets_time_to_arrive_defect():
    # Defect: on a slow line no video was stored: each piece of 10 MB had 30 seconds to arrive ("The write operation timed out").
    # Fix: a piece gets ten minutes; only the short calls give up after 30 seconds, since a server that is off answers none.
    server = FakeServer()
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        share_module = _load_share_module(server=server, folder=folder)
        video_path = folder / "video.mp4"
        video_path.write_bytes(b"film")
        share_module.store_files(share_id="slow", file_dict={"slow.mp4": video_path}, description="a test")
    harness.check("a piece gets ten minutes", server.timeout_dict["/api/shares/slow/files"] == 600, str(server.timeout_dict))
    harness.check("the sign-in gives up after 30 seconds", server.timeout_dict["/api/auth/signIn"] == 30,
                  str(server.timeout_dict))


def test_pieces_follow_the_server_size_defect():
    # Defect: every piece went up at 10 MiB while the server takes 10,000,000 bytes, every video was refused ("413"),
    # and each left an empty share. Fix: pieces take the server's own size, and a failed upload removes its share.
    server = FakeServer()
    server.chunk_bytes = 5
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        share_module = _load_share_module(server=server, folder=folder)
        video_path = folder / "video.mp4"
        video_path.write_bytes(b"film" * 5)
        share_module.store_files(share_id="first", file_dict={"first.mp4": video_path}, description="a test")
        harness.check("pieces of the server's size join into the file", server.file_dict == {"first.mp4": b"film" * 5})
        share_module.read_chunk_bytes = lambda server_url, token: 64  # a module that ignores the server's size again
        try:
            share_module.store_files(share_id="second", file_dict={"second.mp4": video_path}, description="a test")
            error_text = ""
        except urllib.error.HTTPError as error:
            error_text = str(error)
    harness.check("a piece over the size is refused", "413" in error_text, error_text)
    harness.check("a failed upload leaves no new share", server.share_set == {"first"}, str(server.share_set))


def test_a_name_left_by_a_failed_upload_is_made_again_defect():
    # Defect: a failed run left an unfinished share under each video's name; the server lists no unfinished share, yet
    # answered every later try with "Share id already in use" (400). Fix: such a share is removed and made again; a
    # finished share of the files' size counts as the copy; a finished share of another size stays, with an error.
    server = FakeServer()
    server.share_set.add("left-over")
    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        share_module = _load_share_module(server=server, folder=folder)
        video_path = folder / "video.mp4"
        video_path.write_bytes(b"film" * 5)
        link = share_module.store_files(share_id="left-over", file_dict={"v.mp4": video_path}, description="a test")
        harness.check("the unfinished share is made again", link == f"{SERVER_URL}/share/left-over", link)
        harness.check("the new share is finished", server.finished_dict.get("left-over") == 20, str(server.finished_dict))
        request_count = len(server.request_list)
        share_module.store_files(share_id="left-over", file_dict={"v.mp4": video_path}, description="a test")
        sent_list = [request for request in server.request_list[request_count:] if "/files?" in request.full_url]
        harness.check("a finished copy is not sent again", not sent_list, str(len(sent_list)))
        video_path.write_bytes(b"film" * 6)
        try:
            share_module.store_files(share_id="left-over", file_dict={"v.mp4": video_path}, description="a test")
            error_text = ""
        except ValueError as error:
            error_text = str(error)
    harness.check("another file's share gives an error", "already holds" in error_text, error_text)
    harness.check("another file's share is never removed", "left-over" in server.finished_dict)


def test_a_share_id_holds_only_what_the_server_takes():
    share_module = _load_share_module(server=FakeServer(), folder=Path(tempfile.mkdtemp()))
    share_id = share_module.build_share_id(name="Who is: Tom Skerritt? " + "x" * 60)
    harness.check("no character the server refuses", all(c.isalnum() or c in "-_" for c in share_id), share_id)
    harness.check("at most 50 characters", len(share_id) == 50, str(len(share_id)))
