"""Features: a kept picture's subject cut out of its background (kept as a new picture), and the places a few words name on it
(the pointing model's points, as shares of the picture). The model hosts are fake ones: no model is loaded."""

import base64
import io
import sys
import urllib.request

from PIL import Image

import repo_paths
from fake_model_host import make_png
from test_studio_server import _call, _log_in, server_url  # noqa: F401  the shared server fixture and helpers
from test_ways_server import _make_project

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))   # the program's services, which the cut-out test sets a path of

PICTURE_WIDTH, PICTURE_HEIGHT = 200, 120
PORTRAIT_FILE = repo_paths.REPO_ROOT / "studio" / "samples" / "_media" / "077262c9b0c87d5a81175876.jpg"   # one face, of a sample the repository keeps


def _keep_picture(server_url, cookie, folder, name="engines.png") -> dict:
    data = base64.b64encode(make_png(PICTURE_WIDTH, PICTURE_HEIGHT)).decode("ascii")
    status, kept = _call(url=f"{server_url}/api/make/own-picture", method="POST", cookie=cookie,
                         body={"folder": folder, "name": name, "data": data})
    assert status == 200

    return kept


def _make_request(server_url, cookie, what, body):
    return _call(url=f"{server_url}/api/make/{what}", method="POST", cookie=cookie, body=body)


def _list_requests(host, path_end) -> list[dict]:
    return [request for request in host.request_list if request["path"].endswith(path_end)]


def test_the_points_come_back_as_shares_of_the_picture_for_the_words_asked(server_url, pointing_host):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    kept = _keep_picture(server_url=server_url, cookie=cookie, folder=folder)

    status, answer = _make_request(server_url, cookie, "points", {"folder": folder, "file": kept["file"], "words": "each engine"})

    assert status == 200 and answer["words"] == "each engine"
    assert answer["points"] == [{"number": 1, "x": 0.2, "y": 0.25}, {"number": 2, "x": 0.8, "y": 0.75}]
    asked_list = _list_requests(pointing_host, "/images/points")
    assert len(asked_list) == 1 and asked_list[0]["prompt"] == "Point to each engine." and asked_list[0]["has_image"]


def test_no_more_than_four_points_are_given_back(server_url, pointing_host):
    pointing_host.point_list = [(10.0 * number, 10.0) for number in range(1, 8)]
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    kept = _keep_picture(server_url=server_url, cookie=cookie, folder=folder)

    _, answer = _make_request(server_url, cookie, "points", {"folder": folder, "file": kept["file"], "words": "each window"})

    assert [point["number"] for point in answer["points"]] == [1, 2, 3, 4]


def test_a_picture_the_model_finds_nothing_on_is_said_in_plain_words(server_url, pointing_host):
    pointing_host.point_list = []
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    kept = _keep_picture(server_url=server_url, cookie=cookie, folder=folder)

    status, answer = _make_request(server_url, cookie, "points", {"folder": folder, "file": kept["file"], "words": "the moon"})

    assert status >= 500 and answer["error"].startswith('The pointing model found nothing for "the moon"')


def test_no_words_and_no_pointing_server_are_each_said_in_plain_words(server_url):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    kept = _keep_picture(server_url=server_url, cookie=cookie, folder=folder)

    empty_status, empty = _make_request(server_url, cookie, "points", {"folder": folder, "file": kept["file"], "words": "  "})
    unset_status, unset = _make_request(server_url, cookie, "points", {"folder": folder, "file": kept["file"], "words": "each engine"})

    assert empty_status == 400 and empty["error"].startswith("Write what to point at first")
    assert unset_status >= 500 and unset["error"].startswith("No pointing model is set.")


def test_the_cut_out_is_kept_as_a_new_picture_cropped_to_the_subject_and_the_picture_stays(server_url, cutout_host):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    kept = _keep_picture(server_url=server_url, cookie=cookie, folder=folder)

    status, cutout = _make_request(server_url, cookie, "cut-out", {"folder": folder, "file": kept["file"]})

    assert status == 200 and cutout["file"] != kept["file"] and cutout["file"].startswith("picture-")
    assert cutout["prompt"] == f"Cut out of {kept['file']}"
    assert _list_requests(cutout_host, "/images/background-removal")[0]["has_image"]
    status, content_type, raw = _served(server_url, cookie, cutout["url"])
    assert (status, content_type) == (200, "image/png")
    with Image.open(io.BytesIO(raw)) as picture:
        assert picture.mode == "RGBA" and picture.size == (55, 55), "the subject (32 px) with the 12 px margin the program keeps"
    status, _, raw = _served(server_url, cookie, kept["url"])
    assert status == 200, "the picture it was made from is still there"


def test_the_cut_out_is_named_after_the_title_of_the_picture_it_was_cut_from_defect(server_url, cutout_host):
    # Defect: the cut-out of the cargo plane was listed as "Cut out of picture-9aa8731d4a7ad59b.png", the stored file's name.
    # Fix: the page sends the picture's title with the request, and the cut-out is named "Cut out of <that title>".
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    kept = _keep_picture(server_url=server_url, cookie=cookie, folder=folder, name="cargo-plane.png")

    status, cutout = _make_request(server_url, cookie, "cut-out", {"folder": folder, "file": kept["file"], "title": "cargo-plane.png"})

    assert status == 200 and cutout["prompt"] == "Cut out of cargo-plane.png"


def _served(server_url, cookie, url):
    request = urllib.request.Request(url=f"{server_url}/{url}", headers={"Cookie": cookie})
    with urllib.request.urlopen(request) as response:
        return response.status, response.headers["Content-Type"], response.read()


def test_no_cut_out_model_at_all_is_said_in_plain_words(server_url, monkeypatch):
    from services import image_cutout_service

    monkeypatch.setattr(image_cutout_service, "MODEL_PATH", repo_picture_missing_path())
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    kept = _keep_picture(server_url=server_url, cookie=cookie, folder=folder)

    status, answer = _make_request(server_url, cookie, "cut-out", {"folder": folder, "file": kept["file"]})

    assert status >= 500 and answer["error"].startswith("No cut-out model is set.")


def repo_picture_missing_path():
    return repo_paths.REPO_ROOT / "temp" / "no-such-cutout-model.onnx"


def test_the_face_of_a_kept_photo_is_found_as_shares_of_the_photo_and_a_photo_with_no_face_has_none(server_url):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    portrait = PORTRAIT_FILE.read_bytes()
    status, kept = _call(url=f"{server_url}/api/make/own-picture", method="POST", cookie=cookie,
                         body={"folder": folder, "name": "portrait.jpg", "data": base64.b64encode(portrait).decode("ascii")})
    assert status == 200
    no_face = _keep_picture(server_url=server_url, cookie=cookie, folder=folder)

    status, answer = _make_request(server_url, cookie, "faces", {"folder": folder, "file": kept["file"]})
    empty_status, empty_answer = _make_request(server_url, cookie, "faces", {"folder": folder, "file": no_face["file"]})

    assert status == 200 and len(answer["faces"]) == 1
    face = answer["faces"][0]
    assert 0 <= face["x"] < face["x"] + face["w"] <= 1 and 0 <= face["y"] < face["y"] + face["h"] <= 1
    assert empty_status == 200 and empty_answer == {"faces": []}


def test_a_recording_and_an_unknown_file_are_refused_by_both_calls(server_url, pointing_host):
    cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=cookie)
    recording = (repo_paths.REPO_ROOT / "assets" / "samples" / "screen-recording.mp4").read_bytes()
    _, kept = _call(url=f"{server_url}/api/make/own-recording", method="POST", cookie=cookie,
                    body={"folder": folder, "name": "walk.mp4", "data": base64.b64encode(recording).decode("ascii")})

    for what, body in (("points", {"words": "each engine"}), ("cut-out", {})):
        recording_status, recording_answer = _make_request(server_url, cookie, what, {"folder": folder, "file": kept["file"], **body})
        unknown_status, unknown_answer = _make_request(server_url, cookie, what,
                                                       {"folder": folder, "file": "picture-0000000000000000.png", **body})
        assert recording_status == 400 and recording_answer["error"].startswith("This is a recording.")
        assert unknown_status == 400 and "has no file called" in unknown_answer["error"]
    assert pointing_host.request_list == []


def test_another_users_picture_is_neither_cut_out_nor_pointed_at(server_url, pointing_host, cutout_host):
    admin_cookie = _log_in(server_url=server_url, user_name="admin")
    folder = _make_project(server_url=server_url, cookie=admin_cookie)
    kept = _keep_picture(server_url=server_url, cookie=admin_cookie, folder=folder)
    sara_cookie = _log_in(server_url=server_url, user_name="sara")

    for what, body in (("points", {"words": "each engine"}), ("cut-out", {})):
        status, _ = _make_request(server_url, sara_cookie, what, {"folder": folder, "file": kept["file"], **body})
        assert status == 403
    assert pointing_host.request_list == [] and cutout_host.request_list == []
