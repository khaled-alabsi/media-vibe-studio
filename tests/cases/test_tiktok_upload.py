"""A video reaches the TikTok inbox whole, in pieces TikTok accepts, and a refusal names TikTok's reason."""

import importlib.util
import sys
import tempfile
from pathlib import Path

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"  # where the script under test is
MEGABYTE = 1_000_000                                           # TikTok counts its limits in these


def _load_upload_script():
    """Give me the TikTok upload script loaded as a module."""

    if str(SCRIPTS_DIR) not in sys.path:
        sys.path.insert(0, str(SCRIPTS_DIR))
    spec = importlib.util.spec_from_file_location("tiktok_upload_under_test", SCRIPTS_DIR / "tiktok_upload.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def _find_error(upload_script, function, **arguments) -> str:
    """Give me the text of the error the call raises, or an empty text when it raises none."""

    try:
        function(**arguments)
    except upload_script.tiktok_login.TikTokLoginError as error:
        return f"login: {error}"
    except upload_script.TikTokUploadError as error:
        return str(error)

    return ""


def test_every_size_is_split_into_pieces_tiktok_accepts():
    upload_script = _load_upload_script()
    for video_bytes in (1, 4 * MEGABYTE, 64 * MEGABYTE, 64 * MEGABYTE + 1, 75_681_096, 4000 * MEGABYTE):
        chunk_bytes, range_list = upload_script.plan_chunks(video_bytes)
        is_joined = all(before[1] + 1 == after[0] for before, after in zip(range_list, range_list[1:]))
        is_whole = range_list[0][0] == 0 and range_list[-1][1] == video_bytes - 1
        harness.check(f"{video_bytes}: no byte is lost or sent twice", is_joined and is_whole, str(range_list[-1]))
        harness.check(f"{video_bytes}: the count is the size divided by the piece, rounded down",
                      len(range_list) == video_bytes // chunk_bytes, f"{len(range_list)} of {chunk_bytes}")
        size_list = [last - first + 1 for first, last in range_list]
        is_allowed = all(5 * MEGABYTE <= size <= 64 * MEGABYTE for size in size_list[:-1]) and size_list[-1] <= 128 * MEGABYTE
        harness.check(f"{video_bytes}: every piece has an allowed size", is_allowed, str(size_list[-1]))


def test_the_whole_film_arrives_byte_for_byte():
    upload_script = _load_upload_script()
    film = bytes(range(256)) * 100
    received = bytearray()
    header_list = []

    def fake_put(upload_url: str, headers: dict, body: bytes) -> int:
        received.extend(body)
        header_list.append(headers)
        return 201 if len(received) == len(film) else 206

    with tempfile.TemporaryDirectory() as folder:
        video = Path(folder) / "film.mp4"
        video.write_bytes(film)
        upload_script.send_chunks(video=video,
                                  range_list=[(0, 9999), (10000, 25599)],
                                  upload_url="https://upload.example/1",
                                  put=fake_put)
    harness.check("the film arrives unchanged", bytes(received) == film, str(len(received)))
    content_range_list = [headers["Content-Range"] for headers in header_list]
    harness.check("each piece says its place", content_range_list == ["bytes 0-9999/25600", "bytes 10000-25599/25600"],
                  str(content_range_list))


def test_a_refused_piece_stops_the_upload():
    upload_script = _load_upload_script()
    sent_list = []

    def fake_put(upload_url: str, headers: dict, body: bytes) -> int:
        sent_list.append(body)
        return 403

    with tempfile.TemporaryDirectory() as folder:
        video = Path(folder) / "film.mp4"
        video.write_bytes(b"0123456789")
        message = _find_error(upload_script,
                              upload_script.send_chunks,
                              video=video,
                              range_list=[(0, 4), (5, 9)],
                              upload_url="https://upload.example/1?upload_token=hidden",
                              put=fake_put)
    harness.check("the refusal is named", "403" in message, message)
    harness.check("the upload address is not shown", "hidden" not in message, message)
    harness.check("no further piece is sent", len(sent_list) == 1, str(len(sent_list)))


def test_the_start_names_the_reason_of_a_refusal():
    upload_script = _load_upload_script()
    body_list = []

    def fake_refusal(address: str, access_token: str, body: dict) -> dict:
        body_list.append(body)
        return {"data": {}, "error": {"code": "spam_risk_too_many_pending_share", "message": "Too many pending"}}

    message = _find_error(upload_script,
                          upload_script.start_upload,
                          access_token="token-1",
                          video_bytes=75_681_096,
                          post=fake_refusal)
    expected = {"source_info": {"source": "FILE_UPLOAD", "video_size": 75_681_096, "chunk_size": 10_000_000,
                                "total_chunk_count": 7}}
    harness.check("the film's size and pieces are announced", body_list == [expected], str(body_list))
    harness.check("TikTok's code is shown", "spam_risk_too_many_pending_share" in message, message)


def test_the_wait_ends_only_when_the_film_is_in_the_inbox():
    upload_script = _load_upload_script()

    def build_post(status_list: list[dict]):
        return lambda address, access_token, body: {"data": status_list.pop(0), "error": {"code": "ok"}}

    pause_list = []
    status = upload_script.wait_for_inbox(publish_id="id-1",
                                          access_token="token-1",
                                          post=build_post([{"status": "PROCESSING_UPLOAD"}, {"status": "PROCESSING_UPLOAD"},
                                                           {"status": "SEND_TO_USER_INBOX"}]),
                                          pause=pause_list.append)
    harness.check("the film is in the inbox", status == "SEND_TO_USER_INBOX", status)
    harness.check("it was asked again after each wait", len(pause_list) == 2, str(pause_list))
    message = _find_error(upload_script,
                          upload_script.wait_for_inbox,
                          publish_id="id-1",
                          access_token="token-1",
                          post=build_post([{"status": "FAILED", "fail_reason": "duration_check_failed"}]),
                          pause=pause_list.append)
    harness.check("TikTok's reason is named", "duration_check_failed" in message, message)
    endless_list = [{"status": "PROCESSING_UPLOAD"}] * 1000
    status = upload_script.wait_for_inbox(publish_id="id-1",
                                          access_token="token-1",
                                          post=build_post(endless_list),
                                          pause=pause_list.append)
    harness.check("a slow film is said to be still in work, never sent again", status == "PROCESSING_UPLOAD", status)
