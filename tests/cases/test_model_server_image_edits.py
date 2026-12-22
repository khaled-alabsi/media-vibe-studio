"""`POST /v1/images/edits`: a picture drawn from words and reference pictures, for the image models that take them."""

from __future__ import annotations

import http.client
import json

from PIL import Image

from support import harness
from support import model_server_fakes

from model_server import http_server
from model_server.host_handles import HostHandles
from models.host_device import HostDeviceSpec
from models.picture_request import PictureRequest
from services import image_wire_service

CPU = HostDeviceSpec("cpu", "cpu")


def _build_form(field_dict: dict[str, str],
                file_list: list[tuple[str, bytes]]) -> bytes:
    part_list = [f"--x\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode()
                 for name, value in field_dict.items()]
    part_list += [f"--x\r\nContent-Disposition: form-data; name=\"{name}\"; filename=\"p{number}.png\"\r\n"
                  f"Content-Type: image/png\r\n\r\n".encode() + content + b"\r\n"
                  for number, (name, content) in enumerate(file_list)]

    return b"".join(part_list) + b"--x--\r\n"


def _send_edits(field_dict: dict[str, str],
                file_list: list[tuple[str, bytes]]) -> tuple[int, dict, list[PictureRequest]]:
    drawn: list[PictureRequest] = []

    def draw_picture(request: PictureRequest) -> Image.Image:
        drawn.append(request)
        return Image.new("RGB", (8, 8), "red")

    handles = HostHandles(picture_model_name_list=["klein", "zimage"], reference_model_name_list=["klein"],
                          draw_picture=draw_picture)
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=CPU)
    server.log = lambda line: None
    with model_server_fakes.serving(server):
        connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
        connection.request("POST", "/v1/images/edits", body=_build_form(field_dict=field_dict, file_list=file_list),
                           headers={"Content-Type": "multipart/form-data; boundary=x"})
        response = connection.getresponse()
        reply = json.loads(response.read())
        connection.close()

    return response.status, reply, drawn


def test_klein_draws_from_words_and_every_reference_picture_in_the_order_sent():
    status, reply, drawn = _send_edits(field_dict={"model": "klein", "prompt": "the cat in a hat", "size": "512x512",
                                                   "seed": "7", "steps": "4", "guidance": "1.5"},
                                       file_list=[("image[]", b"first"), ("image[]", b"second")])
    harness.check("the edits form answers 200 with one picture", status == 200 and len(reply["data"]) == 1, str(reply)[:200])
    request = drawn[0] if drawn else None
    harness.check("the drawing gets both pictures, in the order sent",
                  request is not None and request.reference_list == (b"first", b"second"), str(request)[:200])
    harness.check("the form's text fields arrive as numbers",
                  request is not None and (request.width_px, request.height_px, request.seed, request.steps,
                                           request.guidance) == (512, 512, 7, 4, 1.5))


def test_a_model_that_draws_from_words_only_is_refused_naming_the_ones_that_take_pictures():
    status, reply, drawn = _send_edits(field_dict={"model": "zimage", "prompt": "a cat"}, file_list=[("image[]", b"p")])
    harness.check("zimage with a reference picture is refused with 400, naming klein",
                  status == 400 and "klein" in reply["error"]["message"] and drawn == [], str(reply))


def test_a_form_with_no_picture_or_too_many_pictures_is_refused():
    status, reply, _ = _send_edits(field_dict={"model": "klein", "prompt": "a cat"}, file_list=[])
    harness.check("no picture: 400 saying to send one", status == 400 and "no picture" in reply["error"]["message"], str(reply))
    too_many = [("image[]", b"p")] * (image_wire_service.MAX_REFERENCE_PICTURES + 1)
    status, reply, _ = _send_edits(field_dict={"model": "klein", "prompt": "a cat"}, file_list=too_many)
    harness.check("one picture over the most: 400 naming the most",
                  status == 400 and str(image_wire_service.MAX_REFERENCE_PICTURES) in reply["error"]["message"], str(reply))
    status, reply, _ = _send_edits(field_dict={"model": "klein", "prompt": "a cat", "steps": "four"},
                                   file_list=[("image", b"p")])
    harness.check("a step count that is no number: 400 naming the field", status == 400 and "steps" in reply["error"]["message"])
