"""An upload that YouTube or the line interrupts for a moment goes on where it stopped, and one that YouTube refuses ends at once."""

import importlib.util
from pathlib import Path

from googleapiclient.errors import HttpError
from httplib2 import Response
from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"


def _load_upload_script():
    """Give me the upload script loaded as a module."""

    spec = importlib.util.spec_from_file_location("youtube_upload_under_test", SCRIPTS_DIR / "youtube_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _build_error(status: int) -> HttpError:
    return HttpError(resp=Response({"status": status}), content=b"<title>Error</title>")


class _UploadRequest:
    """Stands in for YouTube's upload request: each call gives the next of its answers, and an error among them is raised."""

    def __init__(self, answer_list):
        self.answer_list = list(answer_list)
        self.calls = 0

    def next_chunk(self):
        self.calls += 1
        answer = self.answer_list.pop(0)
        if isinstance(answer, Exception):
            raise answer

        return None, answer


def test_a_server_error_in_a_long_upload_does_not_end_it_defect():
    # Defect: a five hour video was sent whole, YouTube answered 502 once, and the upload stopped with no video id.
    # Fix: the upload waits a moment, asks YouTube how much it has, and goes on from there.
    upload_script = _load_upload_script()
    wait_list = []
    request = _UploadRequest(answer_list=[None, _build_error(502), _build_error(503), ConnectionResetError("line broke"), None, {"id": "V1"}])
    response = upload_script.send_in_pieces(request=request, wait=wait_list.append)
    harness.check("the video's id comes back", response == {"id": "V1"}, str(response))
    harness.check("it waits before each new try, longer each time", wait_list == [5, 10, 20], str(wait_list))


def test_a_refusal_ends_the_upload_at_once():
    upload_script = _load_upload_script()
    wait_list = []
    request = _UploadRequest(answer_list=[_build_error(403), {"id": "V1"}])
    status = 0
    try:
        upload_script.send_in_pieces(request=request, wait=wait_list.append)
    except HttpError as error:
        status = error.resp.status
    harness.check("the refusal is passed on", status == 403, str(status))
    harness.check("nothing is tried again", (request.calls, wait_list) == (1, []), f"{request.calls} {wait_list}")


def test_an_upload_that_never_comes_back_ends_with_its_error():
    upload_script = _load_upload_script()
    wait_list = []
    request = _UploadRequest(answer_list=[_build_error(502) for _ in range(30)])
    status = 0
    try:
        upload_script.send_in_pieces(request=request, wait=wait_list.append)
    except HttpError as error:
        status = error.resp.status
    harness.check("the last error is passed on", status == 502, str(status))
    harness.check("after the most tries in a row", len(wait_list) == upload_script.MOST_TRIES_IN_A_ROW, str(len(wait_list)))
    harness.check("no wait is longer than five minutes", max(wait_list) == 300, str(max(wait_list)))
