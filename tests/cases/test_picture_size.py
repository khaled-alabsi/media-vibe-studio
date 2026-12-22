"""A picture's size on the model server (`POST /v1/images/generations` and `/v1/images/edits`): a `size` of `WIDTHxHEIGHT`
reads as a width and a height, a square and a missing size read as before, a size that is not two whole numbers above
zero, or whose sides are not multiples of 16, is refused by its name, and the width and the height reach every runner (a
diffusers pipeline, mflux, Ideogram's package and another model server). Every model is a stand-in: nothing is loaded."""

from __future__ import annotations

import base64
import contextlib
import http.client
import io
import json
import stat
import sys
import tempfile
import types
from pathlib import Path

from PIL import Image

from support import harness
from support import model_server_fakes

from model_server import http_server
from model_server.host_handles import HostHandles
from models.host_device import HostDeviceSpec
from models.ideogram_draw_request import IdeogramDrawRequest
from models.picture_request import PictureRequest
from models.picture_request_errors import PictureRequestRefusedError
from services import ideogram_image_service
from services import image_generation_service
from services import image_model_catalogue_service
from services import image_wire_service

CPU = HostDeviceSpec("cpu", "cpu")
TALL_SIZE = "720x1280"                                    # a YouTube Short: 9:16, both sides multiples of 16
TALL_WIDTH, TALL_HEIGHT = 720, 1280
BASE_BODY = {"model": "klein", "prompt": "a red ball"}
# writes a PNG as wide and as tall as the --width and --height it is given, to the path after --output, as an mflux command
# writes its picture
SIZED_MFLUX_SCRIPT = f"""#!{sys.executable}
import sys
from PIL import Image
width = int(sys.argv[sys.argv.index("--width") + 1])
height = int(sys.argv[sys.argv.index("--height") + 1])
Image.new("RGB", (width, height), "red").save(sys.argv[sys.argv.index("--output") + 1])
"""


class _StandInPainter:
    """Draws a flat picture as wide and as tall as each request asks (64 pixels a side when it names no size), and keeps
    the requests."""

    def __init__(self) -> None:
        self.request_list: list[PictureRequest] = []

    def __call__(self,
                 request: PictureRequest) -> Image.Image:
        self.request_list.append(request)

        return Image.new("RGB", (request.width_px or 64, request.height_px or 64), (104, 195, 107))


class _StandInDiffusersPipeline:
    """Stands in for a diffusers pipeline: it keeps what it is called with and draws a picture of the width and height it
    is given."""

    def __init__(self) -> None:
        self.call_list: list[dict] = []

    def __call__(self,
                 **keyword_dict) -> types.SimpleNamespace:
        self.call_list.append(keyword_dict)

        return types.SimpleNamespace(images=[Image.new("RGB", (keyword_dict["width"], keyword_dict["height"]), "blue")])


class _StandInIdeogramPipeline:
    """Stands in for `Ideogram4_6Pipeline`: it keeps what it is called with and draws a picture of the width and height it
    is given (64 pixels a side when it is given none, where the real one takes the first reference picture's size)."""

    def __init__(self) -> None:
        self.call_list: list[dict] = []

    def __call__(self,
                 **keyword_dict) -> list[Image.Image]:
        self.call_list.append(keyword_dict)

        return [Image.new("RGB", (keyword_dict.get("width", 64), keyword_dict.get("height", 64)), "blue")]


class _StandInTorch:
    """Stands in for torch: a generator that takes a seed."""

    class Generator:
        def __init__(self,
                     device: str) -> None:
            self.device = device

        def manual_seed(self,
                        seed: int) -> "_StandInTorch.Generator":
            return self


@contextlib.contextmanager
def _swapped_modules(module_dict: dict):
    """Put the modules of `module_dict` (a name to a module) into `sys.modules` for the block, and the modules that were
    there back at the end."""

    absent = object()
    saved_dict = {name: sys.modules.get(name, absent) for name in module_dict}
    sys.modules.update(module_dict)
    try:
        yield
    finally:
        for name, saved in saved_dict.items():
            if saved is absent:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = saved


@contextlib.contextmanager
def _holding_pipeline(model: str,
                      device: str,
                      pipeline):
    """Make `pipeline` the one the image model `model` holds on `device` for the block, so no weights are loaded."""

    image_generation_service._loaded[(model, device)] = pipeline
    try:
        yield
    finally:
        image_generation_service._loaded.pop((model, device), None)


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


# ---------------------------------------------------------------- the runners


def test_a_diffusers_pipeline_is_called_with_the_width_and_the_height_asked_and_the_models_square_when_none_is():
    pipeline = _StandInDiffusersPipeline()
    spec = image_generation_service.find_model(name="klein")
    with _swapped_modules({"torch": _StandInTorch}), _holding_pipeline(model="klein", device="mps", pipeline=pipeline):
        tall = image_generation_service._draw_picture(spec=spec, device="mps", prompt="a red ball", width_px=TALL_WIDTH,
                                                      height_px=TALL_HEIGHT)
        own = image_generation_service._draw_picture(spec=spec, device="mps", prompt="a red ball")
    harness.check("the pipeline was called with width 720 and height 1280",
                  (pipeline.call_list[0]["width"], pipeline.call_list[0]["height"]) == (TALL_WIDTH, TALL_HEIGHT),
                  str(pipeline.call_list[0]))
    harness.check("the picture is 720 wide and 1280 tall", tall.size == (TALL_WIDTH, TALL_HEIGHT), str(tall.size))
    harness.check("with no size the pipeline is called with the model's own square",
                  (pipeline.call_list[1]["width"], pipeline.call_list[1]["height"]) == (spec.side_px, spec.side_px)
                  and own.size == (spec.side_px, spec.side_px), str(pipeline.call_list[1]))


def test_ideogram_is_asked_for_the_width_and_the_height_and_for_the_first_pictures_size_when_it_follows_it():
    pipeline = _StandInIdeogramPipeline()
    package = types.ModuleType("ideogram4")
    package.PRESETS_4_6 = {"V4_6_TURBO_12": types.SimpleNamespace(mu=1.25, std=2.25, alpha=0.25)}
    spec = image_generation_service.find_model(name="ideogram")
    request_list: list[IdeogramDrawRequest] = []
    real_draw_picture = ideogram_image_service.draw_picture

    def record_request(pipeline, request: IdeogramDrawRequest) -> Image.Image:
        request_list.append(request)

        return real_draw_picture(pipeline=pipeline, request=request)

    ideogram_image_service.draw_picture = record_request
    try:
        with _swapped_modules({"ideogram4": package}), _holding_pipeline(model="ideogram", device="mps", pipeline=pipeline):
            tall = image_generation_service._draw_picture(spec=spec, device="mps", prompt="a lighthouse", width_px=TALL_WIDTH,
                                                          height_px=TALL_HEIGHT)
            own = image_generation_service._draw_picture(spec=spec, device="mps", prompt="a lighthouse")
            following = image_generation_service._draw_picture(spec=spec, device="mps", prompt="a hat", is_following_reference=True)
    finally:
        ideogram_image_service.draw_picture = real_draw_picture
    harness.check("the Ideogram request holds width 720 and height 1280",
                  (request_list[0].width_px, request_list[0].height_px) == (TALL_WIDTH, TALL_HEIGHT), str(request_list[0]))
    harness.check("the package's pipeline was called with width 720 and height 1280 and drew that picture",
                  (pipeline.call_list[0]["width"], pipeline.call_list[0]["height"]) == (TALL_WIDTH, TALL_HEIGHT)
                  and tall.size == (TALL_WIDTH, TALL_HEIGHT), str(pipeline.call_list[0]))
    harness.check("with no size the request holds the model's own square",
                  (request_list[1].width_px, request_list[1].height_px) == (spec.side_px, spec.side_px)
                  and own.size == (spec.side_px, spec.side_px), str(request_list[1]))
    harness.check("an edit that follows the first picture asks for no width and no height",
                  (request_list[2].width_px, request_list[2].height_px) == (None, None)
                  and "width" not in pipeline.call_list[2] and "height" not in pipeline.call_list[2]
                  and following.size == (64, 64), str(pipeline.call_list[2]))


def test_the_mflux_command_is_given_the_width_and_the_height_asked():
    if sys.platform == "win32":
        return                                            # the stand-in command is a `#!` script
    script_path = Path(tempfile.mkdtemp()) / "fake-mflux"
    script_path.write_text(SIZED_MFLUX_SCRIPT, encoding="utf-8")
    script_path.chmod(script_path.stat().st_mode | stat.S_IXUSR)
    entry = next(entry for entry in json.loads(image_model_catalogue_service.CATALOGUE_FILE.read_text(encoding="utf-8"))["models"]
                 if entry["name"] == "iris")
    spec = image_model_catalogue_service._build_spec(entry={**entry, "mfluxCommand": str(script_path)})
    tall = image_generation_service._draw_picture(spec=spec, device="mps", prompt="a red ball", width_px=TALL_WIDTH,
                                                  height_px=TALL_HEIGHT)
    own = image_generation_service._draw_picture(spec=spec, device="mps", prompt="a red ball")
    harness.check("the command drew a picture 720 wide and 1280 tall", tall.size == (TALL_WIDTH, TALL_HEIGHT), str(tall.size))
    harness.check("with no size the command drew the model's own square", own.size == (spec.side_px, spec.side_px),
                  str(own.size))


def test_another_model_server_is_asked_for_the_width_and_the_height_as_a_size():
    painter = _StandInPainter()
    spec = image_generation_service.find_model(name="klein")
    with model_server_fakes.serving_picture_models(draw_picture=painter, model_names=["klein"]):
        tall = image_generation_service._draw_picture(spec=spec, device=image_generation_service.SERVER_DEVICE,
                                                      prompt="a red ball", width_px=TALL_WIDTH, height_px=TALL_HEIGHT)
        own = image_generation_service._draw_picture(spec=spec, device=image_generation_service.SERVER_DEVICE,
                                                     prompt="a red ball")
    harness.check("the server was asked for width 720 and height 1280 and the picture is that size",
                  (painter.request_list[0].width_px, painter.request_list[0].height_px) == (TALL_WIDTH, TALL_HEIGHT)
                  and tall.size == (TALL_WIDTH, TALL_HEIGHT), str(painter.request_list[0]))
    harness.check("with no size the server is asked for the model's own square",
                  (painter.request_list[1].width_px, painter.request_list[1].height_px) == (spec.side_px, spec.side_px)
                  and own.size == (spec.side_px, spec.side_px), str(painter.request_list[1]))


def test_synthesize_picture_draws_the_requests_width_and_height_and_an_edit_with_no_size_follows_the_first_picture():
    painted_list: list[dict] = []

    def stand_in_draw(**keyword_dict) -> Image.Image:
        painted_list.append(keyword_dict)

        return Image.new("RGB", (8, 8))

    saved_draw = image_generation_service._draw_picture
    image_generation_service._draw_picture = stand_in_draw
    try:
        image_generation_service.synthesize_picture(request=PictureRequest(model="klein", prompt="a ball", width_px=TALL_WIDTH,
                                                                           height_px=TALL_HEIGHT), device="mps")
        image_generation_service.synthesize_picture(request=PictureRequest(model="klein", prompt="a ball"), device="mps")
        image_generation_service.synthesize_picture(request=PictureRequest(model="ideogram", prompt="a hat",
                                                                           reference_list=(b"p",)), device="mps")
        image_generation_service.synthesize_picture(request=PictureRequest(model="ideogram", prompt="a hat", width_px=512,
                                                                           height_px=512, reference_list=(b"p",)), device="mps")
    finally:
        image_generation_service._draw_picture = saved_draw
    tall, own, following, sized_edit = painted_list
    harness.check("a tall request is drawn at width 720 and height 1280",
                  (tall["width_px"], tall["height_px"], tall["is_following_reference"]) == (TALL_WIDTH, TALL_HEIGHT, False),
                  str(tall))
    harness.check("a request with no size is drawn at no width and no height: the model's own square",
                  (own["width_px"], own["height_px"], own["is_following_reference"]) == (None, None, False), str(own))
    harness.check("an edit with no size of a model that follows the first picture follows it",
                  (following["width_px"], following["height_px"], following["is_following_reference"]) == (None, None, True),
                  str(following))
    harness.check("an edit with a size of that model is drawn at the size",
                  (sized_edit["width_px"], sized_edit["height_px"], sized_edit["is_following_reference"]) == (512, 512, False),
                  str(sized_edit))


def test_an_nvidia_card_loads_klein_in_its_own_number_format_as_a_mac_does_and_the_processor_in_float32_defect():
    # The defect: on a machine with an NVIDIA card klein loaded in 32-bit numbers, which take twice the card memory of
    # its own 16-bit format, because only a Mac's graphics chip was given that format.
    # The fix: every graphics device loads a model in its own format, and only the processor keeps 32-bit numbers.
    klein = image_generation_service.find_model(name="klein")
    find_dtype_name = image_generation_service.find_dtype_name
    harness.check("a Mac's graphics chip loads klein in bfloat16",
                  find_dtype_name(spec=klein, device="mps") == "bfloat16", find_dtype_name(spec=klein, device="mps"))
    harness.check("an NVIDIA card loads klein in bfloat16",
                  find_dtype_name(spec=klein, device="cuda") == "bfloat16", find_dtype_name(spec=klein, device="cuda"))
    harness.check("the processor loads klein in float32",
                  find_dtype_name(spec=klein, device="cpu") == "float32", find_dtype_name(spec=klein, device="cpu"))
