"""A picture's size on the model server (`POST /v1/images/generations` and `/v1/images/edits`): a `size` of `WIDTHxHEIGHT`
reads as a width and a height, a square and a missing size read as before, a size that is not two whole numbers above
zero, or whose sides are not multiples of 16, is refused by its name, and the program asks the server for the width and the
height it wants. Every model is a stand-in: nothing is loaded."""

from __future__ import annotations

import base64
import http.client
import io
import json

from PIL import Image

from support import harness
from support import model_server_fakes

from model_server import http_server
from model_server.host_device import HostDeviceSpec
from model_server.host_handles import HostHandles
from models.picture_request import PictureRequest
from models.picture_request_errors import PictureRequestRefusedError
from services import image_generation_service
from services import image_wire_service

CPU = HostDeviceSpec("cpu", "cpu")
TALL_SIZE = "720x1280"                                    # a YouTube Short: 9:16, both sides multiples of 16
TALL_WIDTH, TALL_HEIGHT = 720, 1280
BASE_BODY = {"model": "klein", "prompt": "a red ball"}


class _StandInPainter:
    """Draws a flat picture as wide and as tall as each request asks (64 pixels a side when it names no size), and keeps
    the requests."""

    def __init__(self) -> None:
        self.request_list: list[PictureRequest] = []

    def __call__(self,
                 request: PictureRequest) -> Image.Image:
        self.request_list.append(request)

        return Image.new("RGB", (request.width_px or 64, request.height_px or 64), (104, 195, 107))


def _find_refusal(body: dict) -> str | None:
    """Give me the message a body is refused with, or None when it is read."""

    try:
        image_wire_service.read_picture_request_body(body=body)
    except PictureRequestRefusedError as refused:
        return str(refused)

    return None


def _send_generations(handles: HostHandles,
                      body: dict) -> tuple[int, dict]:
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=CPU)
    server.log = lambda line: None                        # the request lines are not the test's output
    with model_server_fakes.serving(server):
        connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
        try:
            connection.request("POST", "/v1/images/generations", body=json.dumps(body).encode("utf-8"),
                               headers={"Content-Type": "application/json"})
            answer = connection.getresponse()

            return answer.status, json.loads(answer.read())
        finally:
            connection.close()


# ---------------------------------------------------------------- reading the size


def test_a_tall_size_reads_as_its_width_and_its_height():
    request = image_wire_service.read_picture_request_body(body={**BASE_BODY, "size": TALL_SIZE})
    harness.check("720x1280 reads as width 720 and height 1280", (request.width_px, request.height_px)
                  == (TALL_WIDTH, TALL_HEIGHT), str(request))
    wide = image_wire_service.read_picture_request_body(body={**BASE_BODY, "size": "1280x720"})
    harness.check("1280x720 reads as width 1280 and height 720, the other way round", (wide.width_px, wide.height_px)
                  == (1280, 720), str(wide))


def test_a_square_size_and_a_missing_size_read_as_before():
    square = image_wire_service.read_picture_request_body(body={**BASE_BODY, "size": "512x512"})
    harness.check("512x512 reads as a width and a height of 512", (square.width_px, square.height_px) == (512, 512),
                  str(square))
    bare = image_wire_service.read_picture_request_body(body=BASE_BODY)
    harness.check("a body with no size has no width and no height: the model's own square",
                  (bare.width_px, bare.height_px) == (None, None), str(bare))


def test_a_malformed_size_is_refused_by_its_name():
    for size in ("big", "720", "720x", "x1280", "0x512", "512x0", "-720x1280", "720x-1280", "7.5x16", "720X1280",
                 "720x1280x3", " 720x1280", "720 x 1280", "", 720, ["720", "1280"], True):
        refused = _find_refusal(body={**BASE_BODY, "size": size})
        harness.check(f"the size {size!r} is refused naming 'size' and the form WIDTHxHEIGHT",
                      refused is not None and "'size'" in refused and "WIDTHxHEIGHT" in refused, str(refused))


def test_a_size_whose_side_is_not_a_multiple_of_16_is_refused_saying_so_and_never_rounded():
    for size in ("720x1281", "721x1280", "100x100", "1080x1920"):
        refused = _find_refusal(body={**BASE_BODY, "size": size})
        harness.check(f"the size {size!r} is refused naming 'size' and the multiple of 16",
                      refused is not None and "'size'" in refused and "multiple" in refused and "16" in refused
                      and size in refused, str(refused))
    harness.check("the sides 16 and 4096 are multiples of 16 and are read",
                  _find_refusal(body={**BASE_BODY, "size": "16x4096"}) is None)


def test_the_edits_form_reads_a_tall_size_as_its_width_and_its_height_and_refuses_a_bad_one():
    request = image_wire_service.read_picture_form(field_dict={**BASE_BODY, "size": TALL_SIZE}, reference_list=(b"p",))
    harness.check("a form's 720x1280 reads as width 720 and height 1280 beside the pictures",
                  (request.width_px, request.height_px, request.reference_list) == (TALL_WIDTH, TALL_HEIGHT, (b"p",)),
                  str(request))
    no_size = image_wire_service.read_picture_form(field_dict=BASE_BODY, reference_list=(b"p",))
    harness.check("a form with no size has no width and no height: an edit follows the first picture where the model does",
                  (no_size.width_px, no_size.height_px) == (None, None), str(no_size))
    try:
        image_wire_service.read_picture_form(field_dict={**BASE_BODY, "size": "720x1281"}, reference_list=(b"p",))
        harness.check("a form's 720x1281 is refused", False, "it was read")
    except PictureRequestRefusedError as refused:
        harness.check("a form's 720x1281 is refused naming 'size'", "'size'" in str(refused), str(refused))


def test_the_body_a_tall_request_is_written_as_is_read_back_whole():
    request = PictureRequest(model="klein", prompt="a red ball", width_px=TALL_WIDTH, height_px=TALL_HEIGHT, seed=3, steps=4,
                             guidance=1.5)
    body = image_wire_service.build_picture_request_body(request=request)
    harness.check("the body says size 720x1280", body["size"] == TALL_SIZE, str(body))
    harness.check("what one side writes the other reads back whole",
                  image_wire_service.read_picture_request_body(body=json.loads(json.dumps(body))) == request, str(body))
    square = PictureRequest(model="klein", prompt="a red ball", width_px=512, height_px=512)
    harness.check("a square is written as 512x512", image_wire_service.build_picture_request_body(request=square)["size"]
                  == "512x512")
    harness.check("a request with no size writes none",
                  "size" not in image_wire_service.build_picture_request_body(request=PictureRequest(model="klein",
                                                                                                     prompt="a red ball")))


def test_a_request_with_only_one_side_is_refused_when_it_is_made():
    try:
        PictureRequest(model="klein", prompt="a red ball", width_px=720)
        harness.check("a width with no height is refused", False, "it was made")
    except ValueError as refused:
        harness.check("a width with no height is refused naming both", "width_px" in str(refused) and "height_px" in str(refused),
                      str(refused))


def test_a_tall_size_is_drawn_by_the_server_as_a_tall_picture_and_a_bad_size_is_http_400_defect():
    # Defect: the server refused a size that was not a square ("'size' must be a square such as '512x512'"), so a tall
    # YouTube Short picture could not be asked. Fix: a WIDTHxHEIGHT size reaches the drawing as a width and a height and the
    # picture comes back that wide and that tall; a side that is no multiple of 16 is refused with HTTP 400.
    painter = _StandInPainter()
    handles = HostHandles(picture_model_name_list=["klein"], draw_picture=painter)
    status, answer = _send_generations(handles=handles, body={**BASE_BODY, "size": TALL_SIZE})
    harness.check("a tall size answers HTTP 200", status == 200, str(answer)[:200])
    picture = Image.open(io.BytesIO(base64.b64decode(answer["data"][0]["b64_json"])))
    harness.check("the drawing was asked for width 720 and height 1280 and the picture is that wide and that tall",
                  [(r.width_px, r.height_px) for r in painter.request_list] == [(TALL_WIDTH, TALL_HEIGHT)]
                  and picture.size == (TALL_WIDTH, TALL_HEIGHT), str(painter.request_list))
    bad_status, bad_answer = _send_generations(handles=handles, body={**BASE_BODY, "size": "720x1281"})
    harness.check("a side that is not a multiple of 16 answers HTTP 400 naming 'size' and draws nothing",
                  bad_status == 400 and "'size'" in bad_answer["error"]["message"] and len(painter.request_list) == 1,
                  str(bad_answer))


# ---------------------------------------------------------------- asking for the size


def test_the_model_server_is_asked_for_the_width_and_the_height_as_a_size():
    painter = _StandInPainter()
    spec = image_generation_service.find_model(name="klein")
    with model_server_fakes.serving_picture_models(draw_picture=painter, model_names=["klein"]):
        tall = image_generation_service._draw_picture(spec=spec, prompt="a red ball", width_px=TALL_WIDTH, height_px=TALL_HEIGHT)
        own = image_generation_service._draw_picture(spec=spec, prompt="a red ball")
    harness.check("the server was asked for width 720 and height 1280 and the picture is that size",
                  (painter.request_list[0].width_px, painter.request_list[0].height_px) == (TALL_WIDTH, TALL_HEIGHT)
                  and tall.size == (TALL_WIDTH, TALL_HEIGHT), str(painter.request_list[0]))
    harness.check("with no size the server is asked for the model's own square",
                  (painter.request_list[1].width_px, painter.request_list[1].height_px) == (spec.side_px, spec.side_px)
                  and own.size == (spec.side_px, spec.side_px), str(painter.request_list[1]))
