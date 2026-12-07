"""The cut-out of a photo asks the model server's background removal (`providers.background_removal.url`, BEN3) first and
falls back to the program's own small model (silueta) when no URL is set or the server does not give a picture. Every
model here is a stand-in: the server is a stand-in HTTP server and silueta's session is a stand-in, so no weights are
read."""

from __future__ import annotations

import base64
import contextlib
import io
import os
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness
from support import model_server_fakes

import config
from services import image_cutout_service
from services import image_generation_service
from services import model_endpoint_client

NOT_INSTALLED = Path(tempfile.gettempdir()) / "mvs-no-such-cutout-model" / "silueta.onnx"   # the real weights are never read
SERVER_BOX = (50, 30, 110, 70)                                # where the stand-in server finds the subject: 60 x 40 px
SERVER_CROP_SIZE = (83, 63)                                   # that box with the 12 px margin of a cut-out on every side but the photo's edge


class _StandInSession:
    """Stands for silueta's onnxruntime session: its mask is high where the photo is red, and each run is counted."""

    class _Input:
        name = "input"

    def __init__(self) -> None:
        self.run_count = 0

    def get_inputs(self) -> list:
        return [self._Input()]

    def run(self,
            output_name_list,
            input_dict: dict) -> list:
        self.run_count += 1
        pixels = input_dict["input"]
        red = pixels[0, 0] * image_cutout_service.STD[0] + image_cutout_service.MEAN[0]
        green = pixels[0, 1] * image_cutout_service.STD[1] + image_cutout_service.MEAN[1]

        return [((red > 0.7) & (green < 0.3)).astype(np.float32)[None, None]]


class _Seams:
    """silueta's weights file and session replaced by stand-ins, and the provider settings replaced by the ones a test
    names; `restore` puts all of it back."""

    def __init__(self,
                 is_silueta_installed: bool,
                 provider_dict: dict) -> None:
        self.session = _StandInSession()
        self.saved_path = image_cutout_service.MODEL_PATH
        self.saved_loader = image_cutout_service._load_session
        self.saved_providers = config.settings.providers
        image_cutout_service.MODEL_PATH = Path(__file__) if is_silueta_installed else NOT_INSTALLED   # an existing file: never read
        image_cutout_service._load_session = lambda: self.session
        config.settings.providers = config.Settings(**{"providers": provider_dict}).providers

    def restore(self) -> None:
        image_cutout_service.MODEL_PATH = self.saved_path
        image_cutout_service._load_session = self.saved_loader
        config.settings.providers = self.saved_providers


def _build_photo() -> Image.Image:
    photo = Image.new("RGB", (160, 120), (120, 120, 120))
    photo.paste((255, 0, 0), (40, 20, 100, 80))

    return photo


def _save_photo(folder: Path) -> Path:
    photo_path = folder / "subject.png"
    _build_photo().save(photo_path)

    return photo_path


def _build_server_answer() -> dict:
    """What `POST /v1/images/background-removal` answers: the photo as a PNG, clear everywhere but in the box the server
    found."""

    picture = _build_photo().convert("RGBA")
    alpha = Image.new("L", picture.size, 0)
    alpha.paste(255, SERVER_BOX)
    picture.putalpha(alpha)
    buffer = io.BytesIO()
    picture.save(buffer, format="PNG")

    return {"created": 0, "model": "ben3", "data": [{"b64_json": base64.b64encode(buffer.getvalue()).decode("ascii")}]}


def _read_size(path: str | None) -> tuple[int, int] | None:
    if path is None:
        return None
    with Image.open(path) as picture:
        return picture.size


def test_the_servers_cutout_is_used_and_silueta_never_runs():
    folder = Path(tempfile.mkdtemp())
    photo_path = _save_photo(folder)
    server = model_server_fakes.build_json_server(status=200, answer=_build_server_answer())
    with model_server_fakes.serving(server):
        seams = _Seams(is_silueta_installed=True, provider_dict={"backgroundRemoval": {"url": server.build_url()}})
        console = io.StringIO()
        try:
            with contextlib.redirect_stderr(console):
                cut_path = image_cutout_service.build_cutout(str(photo_path))
                again_path = image_cutout_service.build_cutout(str(photo_path))
        finally:
            seams.restore()
    cut = Image.open(cut_path) if cut_path else None
    harness.check("the cut-out is the server's box with its margin, cropped from the server's picture",
                  _read_size(cut_path) == SERVER_CROP_SIZE and cut.getpixel((cut.width // 2, cut.height // 2))[3] == 255
                  and cut.getpixel((0, 0))[3] == 0, str(_read_size(cut_path)))
    harness.check("it is `<photo>-cut.png` beside the photo, and a second ask reads the kept file, not the server",
                  cut_path == str(folder / "subject-cut.png") and again_path == cut_path and len(server.request_list) == 1,
                  str((cut_path, again_path, len(server.request_list))))
    request = server.request_list[0]
    harness.check("the photo went to POST /v1/images/background-removal as the form's `image` file, with no `model` field",
                  request.method == "POST" and request.path == "/v1/images/background-removal"
                  and b'name="image"; filename="' in request.body and b'name="model"' not in request.body,
                  f"{request.method} {request.path}")
    harness.check("silueta never ran and nothing was printed", seams.session.run_count == 0 and console.getvalue() == "",
                  f"{seams.session.run_count} runs, {console.getvalue()!r}")


def test_the_model_a_provider_names_is_sent_in_the_form():
    folder = Path(tempfile.mkdtemp())
    photo_path = _save_photo(folder)
    server = model_server_fakes.build_json_server(status=200, answer=_build_server_answer())
    with model_server_fakes.serving(server):
        seams = _Seams(is_silueta_installed=True,
                       provider_dict={"backgroundRemoval": {"url": server.build_url(), "model": "ben3"}})
        try:
            image_cutout_service.build_cutout(str(photo_path))
        finally:
            seams.restore()
    harness.check("the form carries `model` ben3", b'name="model"\r\n\r\nben3\r\n' in server.request_list[0].body,
                  str(server.request_list[0].body[:60]))


def test_with_no_url_set_silueta_cuts_the_photo_out_and_no_line_is_printed():
    folder = Path(tempfile.mkdtemp())
    photo_path = _save_photo(folder)
    seams = _Seams(is_silueta_installed=True, provider_dict={})
    console = io.StringIO()
    try:
        with contextlib.redirect_stderr(console):
            cut_path = image_cutout_service.build_cutout(str(photo_path))
    finally:
        seams.restore()
    width, height = _read_size(cut_path)
    margin = image_cutout_service.CROP_MARGIN_PX
    harness.check("the cut-out is silueta's: the red box (60 px, give or take the mask's edge) and its margin",
                  abs(width - (60 + 2 * margin)) <= 4 and abs(height - (60 + 2 * margin)) <= 4, str((width, height)))
    harness.check("silueta ran once and no line was printed: no server was asked for, so nothing went wrong",
                  seams.session.run_count == 1 and console.getvalue() == "", f"{seams.session.run_count}, {console.getvalue()!r}")


def test_a_server_that_fails_leaves_the_cutout_to_silueta_with_one_warning_line_defect():
    # Defect: no cut-out went through the model server, so BEN3's clean edges were never used. Fix: the server is asked
    # first; when it refuses, answers nothing or answers no picture, silueta cuts the photo out and one line says why.
    folder = Path(tempfile.mkdtemp())
    refusing = model_server_fakes.build_json_server(
        status=503, answer={"error": {"message": "model ben3 is not installed", "type": "model_not_installed"}})
    broken = model_server_fakes.build_json_server(status=200, answer={"created": 0, "data": [{"b64_json": "bm90IGEgcGljdHVyZQ=="}]})
    nobody = model_server_fakes.build_json_server(status=200, answer={})
    nobody_url = nobody.build_url()
    nobody.server_close()                                      # its port is free again: a connection there is refused
    case_list = [("a server that answers HTTP 503", refusing, refusing.build_url(), "503"),
                 ("a server that answers something that is no picture", broken, broken.build_url(), "no picture"),
                 ("nobody listening", None, nobody_url, "did not answer")]
    for number, (name, server, url, expected_words) in enumerate(case_list):
        photo_path = folder / f"subject-{number}.png"
        _build_photo().save(photo_path)
        seams = _Seams(is_silueta_installed=True, provider_dict={"backgroundRemoval": {"url": url}})
        console = io.StringIO()
        try:
            with contextlib.redirect_stderr(console), contextlib.ExitStack() as stack:
                if server is not None:
                    stack.enter_context(model_server_fakes.serving(server))
                cut_path = image_cutout_service.build_cutout(str(photo_path))
        finally:
            seams.restore()
        line_list = console.getvalue().splitlines()
        width, height = _read_size(cut_path) or (0, 0)
        harness.check(f"{name}: silueta cut the photo out",
                      seams.session.run_count == 1 and abs(height - 84) <= 4 and abs(width - 84) <= 4,
                      str((seams.session.run_count, width, height)))
        harness.check(f"{name}: one warning line names the server's URL, why, and that silueta is used",
                      len(line_list) == 1 and url in line_list[0] and expected_words in line_list[0]
                      and "silueta" in line_list[0], str(line_list))


def test_a_server_that_gives_a_picture_with_no_subject_ends_in_no_cutout_and_silueta_is_not_asked():
    folder = Path(tempfile.mkdtemp())
    photo_path = _save_photo(folder)
    empty_picture = _build_photo().convert("RGBA")
    empty_picture.putalpha(Image.new("L", empty_picture.size, 0))
    buffer = io.BytesIO()
    empty_picture.save(buffer, format="PNG")
    answer = {"created": 0, "data": [{"b64_json": base64.b64encode(buffer.getvalue()).decode("ascii")}]}
    server = model_server_fakes.build_json_server(status=200, answer=answer)
    with model_server_fakes.serving(server):
        seams = _Seams(is_silueta_installed=True, provider_dict={"backgroundRemoval": {"url": server.build_url()}})
        try:
            cut_path = image_cutout_service.build_cutout(str(photo_path))
        finally:
            seams.restore()
    harness.check("no cut-out and no file, as for silueta's own empty mask, and silueta did not run",
                  cut_path is None and not (folder / "subject-cut.png").exists() and seams.session.run_count == 0,
                  str((cut_path, seams.session.run_count)))


def test_with_no_silueta_weights_the_server_alone_cuts_the_photo_out_and_a_failed_server_gives_none():
    folder = Path(tempfile.mkdtemp())
    photo_path = _save_photo(folder)
    server = model_server_fakes.build_json_server(status=200, answer=_build_server_answer())
    with model_server_fakes.serving(server):
        seams = _Seams(is_silueta_installed=False, provider_dict={"backgroundRemoval": {"url": server.build_url()}})
        try:
            is_available = image_cutout_service.is_available()
            is_server_named = image_cutout_service.is_server_named()
            cut_path = image_cutout_service.build_cutout(str(photo_path))
        finally:
            seams.restore()
    harness.check("silueta is not available here, a server is named, and the photo is cut out by the server",
                  not is_available and is_server_named and _read_size(cut_path) == SERVER_CROP_SIZE,
                  str((is_available, is_server_named, _read_size(cut_path))))
    nobody = model_server_fakes.build_json_server(status=200, answer={})
    nobody_url = nobody.build_url()
    nobody.server_close()
    other_photo_path = folder / "other.png"
    _build_photo().save(other_photo_path)
    seams = _Seams(is_silueta_installed=False, provider_dict={"backgroundRemoval": {"url": nobody_url}})
    console = io.StringIO()
    try:
        with contextlib.redirect_stderr(console):
            result = image_cutout_service.build_cutout(str(other_photo_path))
    finally:
        seams.restore()
    harness.check("a server that does not answer and no silueta weights: no cut-out, one line, nothing raised",
                  result is None and len(console.getvalue().splitlines()) == 1, console.getvalue())


def test_a_server_named_lets_a_model_that_paints_on_white_draw_there_without_silueta_weights():
    sdxs = image_generation_service.find_model(name="sdxs")
    seams = _Seams(is_silueta_installed=False, provider_dict={"backgroundRemoval": {"url": "http://127.0.0.1:1/v1"}})
    try:
        with_server = image_generation_service._list_screens(sdxs)
    finally:
        seams.restore()
    seams = _Seams(is_silueta_installed=False, provider_dict={})
    try:
        without_anything = image_generation_service._list_screens(sdxs)
    finally:
        seams.restore()
    harness.check("with a server named SDXS draws on white, to be cut out by it",
                  with_server == (image_generation_service.WHITE_SCREEN,), str(with_server))
    harness.check("with no server and no weights it draws on the colour screens",
                  without_anything != (image_generation_service.WHITE_SCREEN,), str(without_anything))


def test_the_background_removal_provider_is_empty_until_set_and_is_set_from_the_environment():
    providers = config.Settings().providers
    os.environ["PB_PROVIDERS__BACKGROUND_REMOVAL__URL"] = "http://env:9/v1"
    try:
        from_environment = config.Settings()
    finally:
        del os.environ["PB_PROVIDERS__BACKGROUND_REMOVAL__URL"]
    harness.check("no URL by default, so the program keeps silueta", providers.background_removal.url == ""
                  and model_endpoint_client.find_endpoints(kind="background_removal") == [], providers.background_removal.url)
    harness.check("PB_PROVIDERS__BACKGROUND_REMOVAL__URL sets it", from_environment.providers.background_removal.url == "http://env:9/v1",
                  from_environment.providers.background_removal.url)
