"""Transcription, pictures and the presenter's clips through a model server: each client sends its request to
`providers.<kind>.url` (the presenter: `providers.presenter.urls`, tried in order), and `mvs serve-models` answers it over
the program's own functions. The cut-out runs inside the program, with a stand-in for its model's session. Every model
here is a stand-in: no model is loaded and the cut-out weights are never read."""

from __future__ import annotations

import base64
import io
import json
import os
import sys
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image
from PIL import ImageDraw

from support import harness
from support import model_server_fakes

import config
from cli import serve_models_command
from model_server import endpoint_replies
from model_server import http_server
from model_server.host_handles import HostHandles
from model_server.multipart_form import MultipartFormRefusedError
from model_server.multipart_form import read_multipart_form
from models.host_device import HostDeviceSpec
from models.image_generation_errors import PictureNotMadeError
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from models.picture_request import PictureRequest
from models.picture_request_errors import PictureRequestRefusedError
from services import image_cutout_service
from services import image_generation_service
from services import music_generation_service
from services import server_model_service
from services import image_wire_service
from services import model_endpoint_client
from services import presenter_service
from services import presenter_wire_service
from services import transcription_wire_service
from services import vidu_avatar_service

# the studio's voice-to-text sits in `studio/server/`, beside the program
sys.path.append(str(config.PLAYBOOK_ROOT / "studio" / "server"))

import transcription_service  # noqa: E402
from studio_errors import StudioHostError  # noqa: E402
from studio_errors import StudioRequestError  # noqa: E402

CPU = HostDeviceSpec("cpu", "cpu")
NOT_INSTALLED = Path(tempfile.gettempdir()) / "mvs-no-such-cutout-model" / "silueta.onnx"   # the real model is never read
WEBM_START = b"\x1a\x45\xdf\xa3"


class _Providers:
    """The provider settings a test replaces, put back by `restore`."""

    def __init__(self,
                 provider_dict: dict) -> None:
        self.saved_providers = config.settings.providers
        config.settings.providers = config.Settings(**{"providers": provider_dict}).providers

    def restore(self) -> None:
        config.settings.providers = self.saved_providers


def _build_server(handles: HostHandles) -> http_server.ModelServer:
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=CPU)
    server.log = lambda line: None                            # the request lines are not the test's output

    return server


def _build_url(server: http_server.ModelServer) -> str:
    return f"http://127.0.0.1:{server.server_address[1]}/v1"


def _build_endpoint(server: http_server.ModelServer) -> ModelEndpointSpec:
    return ModelEndpointSpec(base_url=_build_url(server), api_key_env="", timeout_s=10)


def _build_png(picture: Image.Image) -> bytes:
    buffer = io.BytesIO()
    picture.save(buffer, format="PNG")

    return buffer.getvalue()


def _build_wav() -> bytes:
    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=model_server_fakes.build_tone(seconds=0.2), samplerate=model_server_fakes.SAMPLE_RATE,
                    format="WAV", subtype="PCM_16")

    return buffer.getvalue()


def _find_refusal(action) -> ModelEndpointError | None:
    """Give me the refusal `action` ends in, or None when it was served."""

    try:
        action()
    except ModelEndpointError as refused:
        return refused

    return None


# ---------------------------------------------------------------- the form the server reads


def test_a_multipart_form_gives_its_fields_as_text_and_its_files_as_the_exact_bytes():
    # Defect: a body cut at the first line break inside a file would hand the model a damaged recording. The file here holds
    # every byte value, line breaks and a boundary-like line.
    content = bytes(range(256)) + b"\r\n--not-the-boundary\r\n" + bytes(range(255, -1, -1))
    boundary = "xyz-boundary"
    body = model_endpoint_client._build_multipart_body(
        boundary=boundary, field_dict={"model": "whisper-small", "language": "de"},
        file_dict={"file": MultipartFileSpec(file_name="recording.webm", content=content, media_type="audio/webm")})
    form = read_multipart_form(content_type=f"multipart/form-data; boundary={boundary}", body=body)
    harness.check("the fields come back as text", form.field_dict == {"model": "whisper-small", "language": "de"},
                  str(form.field_dict))
    harness.check("the file comes back with its name, type and every byte",
                  form.file_dict["file"] == MultipartFileSpec(file_name="recording.webm", content=content,
                                                              media_type="audio/webm"), str(form.file_dict)[:120])
    for name, content_type, wanted in (("a JSON request", "application/json", "multipart/form-data"),
                                       ("a form with no boundary", "multipart/form-data", "boundary")):
        try:
            read_multipart_form(content_type=content_type, body=b"{}")
            harness.check(f"{name} is refused", False, "it was read")
        except MultipartFormRefusedError as refused:
            harness.check(f"{name} is refused saying {wanted!r}", wanted in str(refused), str(refused))


# ---------------------------------------------------------------- step 5: transcription


class _StandInTranscriber:
    """Writes down every recording it is given and answers a fixed sentence."""

    def __init__(self) -> None:
        self.call_list: list[tuple[bytes, str]] = []

    def __call__(self,
                 audio_bytes: bytes,
                 language: str) -> str:
        self.call_list.append((audio_bytes, language))

        return "a doodle waves"


def test_a_recording_is_sent_to_the_transcription_url_and_the_words_come_back():
    # Defect: voice-to-text ran Whisper inside the process that serves the page, so a container with no model had none.
    # Fix: with `providers.transcription.url` set, `transcribe_audio` sends the recording to that server.
    transcriber = _StandInTranscriber()
    server = _build_server(HostHandles(transcribe=transcriber))
    recording = WEBM_START + b"\r\n recording bytes \r\n"
    providers = _Providers({"transcription": {"url": _build_url(server)}})
    try:
        with model_server_fakes.serving(server):
            words = transcription_service.transcribe_audio(audio_bytes=recording, language="de")
            transcription_service.transcribe_audio(audio_bytes=recording, language="fr")
    finally:
        providers.restore()
    harness.check("the words are the server's", words == "a doodle waves", words)
    harness.check("the server got the recording's exact bytes and the language the studio knows, and none for another",
                  transcriber.call_list == [(recording, "de"), (recording, "")], str([(len(a), b) for a, b in transcriber.call_list]))


def test_the_names_the_server_lists_are_the_names_the_wire_modules_ask_for():
    handles = HostHandles(transcribe=_StandInTranscriber(), transcription_model_name=transcription_wire_service.TRANSCRIPTION_MODEL,
                          make_clip=_StandInClipMaker(), presenter_model_name_list=[presenter_wire_service.PRESENTER_MODEL])
    listed = json.loads(endpoint_replies.build_models_reply(handles=handles, device=CPU).body)["data"]
    harness.check("the transcriber and presenter are listed under the names their clients ask for",
                  {(item["id"], item["kind"]) for item in listed}
                  == {("whisper-small", "transcription"), ("flashhead", "presenter")}, str(listed))


def test_the_transcription_request_names_the_model_and_the_recording_by_its_kind():
    stand_in = model_server_fakes.build_json_server(status=200, answer={"text": "ok"})
    providers = _Providers({"transcription": {"url": stand_in.build_url()}})
    try:
        with model_server_fakes.serving(stand_in):
            transcription_service.transcribe_audio(audio_bytes=WEBM_START + b"xx", language="en")
    finally:
        providers.restore()
    request = stand_in.request_list[0]
    form = read_multipart_form(content_type=request.header_dict["Content-Type"], body=request.body)
    harness.check("it is POST /v1/audio/transcriptions", (request.method, request.path) == ("POST", "/v1/audio/transcriptions"),
                  str((request.method, request.path)))
    harness.check("the fields are the model, the JSON format and the language",
                  form.field_dict == {"model": "whisper-small", "response_format": "json", "language": "en"},
                  str(form.field_dict))
    harness.check("the file part is named for the kind the first bytes show", form.file_dict["file"].file_name == "recording.webm",
                  str(form.file_dict["file"].file_name))


def test_a_transcription_server_that_fails_is_a_host_error_and_an_empty_recording_sends_nothing():
    transcriber = _StandInTranscriber()
    refusing = _build_server(HostHandles(transcribe=lambda audio_bytes, language: (_ for _ in ()).throw(
        RuntimeError("out of memory"))))
    server = _build_server(HostHandles(transcribe=transcriber))
    providers = _Providers({"transcription": {"url": _build_url(refusing)}})
    try:
        with model_server_fakes.serving(refusing), model_server_fakes.serving(server):
            try:
                transcription_service.transcribe_audio(audio_bytes=WEBM_START + b"xx", language="en")
                harness.check("a failing server raises", False, "words came back")
            except StudioHostError as failed:
                harness.check("the studio's error names the server's reason", "out of memory" in str(failed), str(failed))
            config.settings.providers = config.Settings(**{"providers": {"transcription": {"url": _build_url(server)}}}).providers
            try:
                transcription_service.transcribe_audio(audio_bytes=b"", language="en")
                harness.check("an empty recording is refused", False, "it was sent")
            except StudioRequestError:
                harness.check("an empty recording is refused here, before any request", transcriber.call_list == [],
                              str(transcriber.call_list))
    finally:
        providers.restore()


def test_with_no_transcription_url_the_recording_is_refused_naming_the_setting():
    providers = _Providers({})
    try:
        try:
            transcription_service.transcribe_audio(audio_bytes=WEBM_START + b"xx", language="en")
            harness.check("a recording with no server named is refused", False, "words came back")
        except StudioHostError as refused:
            harness.check("the refusal names the setting to set", "providers.transcription.url" in str(refused), str(refused))
    finally:
        providers.restore()


def test_the_server_refuses_a_transcription_request_with_no_recording_and_one_the_model_cannot_read():
    def unreadable(audio_bytes: bytes,
                   language: str) -> str:
        raise StudioRequestError("The studio could not read this recording.")

    server = _build_server(HostHandles(transcribe=unreadable))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        no_file = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="audio/transcriptions", field_dict={"model": "x"}, file_dict={}))
        bad_file = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="audio/transcriptions", field_dict={"model": "x"},
            file_dict={"file": MultipartFileSpec(file_name="a.webm", content=b"zz", media_type="audio/webm")}))
        not_multipart = _find_refusal(lambda: model_endpoint_client.send_json(
            endpoint=endpoint, path="audio/transcriptions", body={"model": "x"}))
    harness.check("a request with no `file` is HTTP 400 naming the part", no_file is not None and no_file.status == 400
                  and "'file'" in str(no_file), str(no_file))
    harness.check("a recording the model cannot read is HTTP 400 with the reason", bad_file is not None
                  and bad_file.status == 400 and "could not read this recording" in str(bad_file), str(bad_file))
    harness.check("a JSON request is HTTP 400", not_multipart is not None and not_multipart.status == 400, str(not_multipart))


# ---------------------------------------------------------------- step 6: pictures


class _StandInPainter:
    """Draws a flat picture for every request it is given and keeps the requests."""

    def __init__(self) -> None:
        self.request_list: list[PictureRequest] = []

    def __call__(self,
                 request: PictureRequest) -> Image.Image:
        self.request_list.append(request)

        return Image.new("RGB", (request.width_px or 64, request.height_px or 64), (104, 195, 107))


class _PictureSeams:
    """The picture cache folder and the cut-out model's path a test replaces, put back by `restore`."""

    def __init__(self) -> None:
        self.saved_cache_dir = image_generation_service.CACHE_DIR
        self.saved_model_path = image_cutout_service.MODEL_PATH
        image_generation_service.CACHE_DIR = Path(tempfile.mkdtemp())
        image_cutout_service.MODEL_PATH = NOT_INSTALLED

    def restore(self) -> None:
        image_generation_service.CACHE_DIR = self.saved_cache_dir
        image_cutout_service.MODEL_PATH = self.saved_model_path


def _build_picture_server(painter: _StandInPainter) -> http_server.ModelServer:
    return _build_server(HostHandles(picture_model_name_list=[spec.name for spec in image_generation_service.MODEL_LIST],
                                     draw_picture=painter))


def test_a_scene_is_drawn_by_the_image_url_with_the_model_the_server_lists_and_kept_by_url_and_request():
    # Defect: a picture could only be drawn by a model on the machine running the program. Fix: with `providers.image.url`
    # set, the program asks the server which models it has, sends the request of the first one that draws scenes, and
    # keeps the picture under the URL and the whole request.
    first_painter, second_painter = _StandInPainter(), _StandInPainter()
    first, second = _build_picture_server(first_painter), _build_picture_server(second_painter)
    scene_spec = next(spec for spec in image_generation_service.MODEL_LIST if "scene" in spec.draws)
    seams = _PictureSeams()
    providers = _Providers({"image": {"url": _build_url(first)}})
    try:
        with model_server_fakes.serving(first), model_server_fakes.serving(second):
            made = image_generation_service.build_generated_scene(words="a quiet harbour")
            again = image_generation_service.build_generated_scene(words="a quiet harbour")
            other_words = image_generation_service.build_generated_scene(words="a busy market")
            config.settings.providers = config.Settings(**{"providers": {"image": {"url": _build_url(second)}}}).providers
            other_url = image_generation_service.build_generated_scene(words="a quiet harbour")
    finally:
        providers.restore()
        seams.restore()
    request = first_painter.request_list[0]
    harness.check("the request names the first listed model that draws scenes and carries the scene prompt",
                  request.model == scene_spec.name and "a quiet harbour" in request.prompt, str(request))
    harness.check("the request carries the model's own size, steps and guidance",
                  (request.width_px, request.height_px, request.steps, request.guidance)
                  == (scene_spec.side_px, scene_spec.side_px, scene_spec.steps, scene_spec.guidance), str(request))
    harness.check("the picture is a file and the same words asked twice are one drawing",
                  Path(made.path).is_file() and made.path == again.path and len(first_painter.request_list) == 2,
                  str(len(first_painter.request_list)))
    harness.check("other words are another file and another drawing", other_words.path != made.path, other_words.path)
    harness.check("the same words on another URL are another file and are drawn again",
                  other_url.path != made.path and len(second_painter.request_list) == 1, other_url.path)


def test_the_picture_body_is_written_and_read_by_one_pair_of_functions_and_a_bad_body_is_refused_by_field():
    request = PictureRequest(model="klein", prompt="a red ball", width_px=512, height_px=512, seed=3, steps=4, guidance=1.5)
    body = image_wire_service.build_picture_request_body(request=request)
    harness.check("what one side writes the other reads back whole",
                  image_wire_service.read_picture_request_body(body=json.loads(json.dumps(body))) == request, str(body))
    bare = image_wire_service.read_picture_request_body(body={"model": "klein", "prompt": "a ball"})
    harness.check("a body with only a model and words has no size, seed, steps or guidance of its own",
                  (bare.width_px, bare.height_px, bare.seed, bare.steps, bare.guidance) == (None, None, None, None, None),
                  str(bare))
    for name, broken, field in (("no words", {**body, "prompt": ""}, "prompt"), ("no model", {**body, "model": None}, "model"),
                                ("a text seed", {**body, "seed": "seven"}, "seed"),
                                ("a text guidance", {**body, "guidance": "high"}, "guidance"),
                                ("a size with a letter", {**body, "size": "big"}, "size")):
        try:
            image_wire_service.read_picture_request_body(body=broken)
            harness.check(f"{name} is refused", False, "it was read")
        except PictureRequestRefusedError as refused:
            harness.check(f"{name} is refused by the field {field!r}", field in str(refused), str(refused))


def test_the_image_request_goes_to_the_images_path_as_an_openai_body_with_the_picture_as_base64():
    stand_in = model_server_fakes.build_json_server(status=500, answer={"error": {"message": "x"}})
    seams = _PictureSeams()
    providers = _Providers({"image": {"url": stand_in.build_url()}})
    try:
        with model_server_fakes.serving(stand_in):
            _find_refusal(lambda: image_generation_service._draw_picture(
                spec=image_generation_service.find_model(name="klein"), device=image_generation_service.SERVER_DEVICE,
                prompt="a red ball"))
    finally:
        providers.restore()
        seams.restore()
    request = stand_in.request_list[0]
    body = json.loads(request.body)
    harness.check("it is POST /v1/images/generations", (request.method, request.path) == ("POST", "/v1/images/generations"),
                  str((request.method, request.path)))
    harness.check("the body asks for one base64 picture of the model, the words and the model's square size",
                  body["model"] == "klein" and body["prompt"] == "a red ball" and body["n"] == 1
                  and body["response_format"] == "b64_json" and body["size"].count("x") == 1, str(body))


def test_an_image_server_that_fails_or_lists_no_scene_model_is_a_picture_not_made_naming_it():
    failing = _build_server(HostHandles(picture_model_name_list=[spec.name for spec in image_generation_service.MODEL_LIST],
                                        draw_picture=lambda request: (_ for _ in ()).throw(RuntimeError("out of memory"))))
    empty = _build_server(HostHandles(picture_model_name_list=[], draw_picture=_StandInPainter()))
    seams = _PictureSeams()
    providers = _Providers({"image": {"url": _build_url(failing)}})
    try:
        with model_server_fakes.serving(failing), model_server_fakes.serving(empty):
            for name, server, wanted in (("a failing server", failing, "out of memory"),
                                         ("a server with no model", empty, "lists no model")):
                config.settings.providers = config.Settings(**{"providers": {"image": {"url": _build_url(server)}}}).providers
                try:
                    image_generation_service.build_generated_scene(words="a quiet harbour")
                    harness.check(f"{name} raises", False, "a picture was made")
                except PictureNotMadeError as failed:
                    harness.check(f"{name}: the error says {wanted!r}", wanted in failed.detail, failed.detail)
    finally:
        providers.restore()
        seams.restore()


def test_the_server_refuses_a_picture_request_for_a_model_it_does_not_serve_and_a_body_it_cannot_read():
    painter = _StandInPainter()
    server = _build_server(HostHandles(picture_model_name_list=["klein"], draw_picture=painter))
    good = {"model": "klein", "prompt": "a ball", "n": 1, "response_format": "b64_json"}
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        answer = model_endpoint_client.send_json(endpoint=endpoint, path="images/generations", body={**good, "seed": 5,
                                                                                                    "size": "128x128"})
        for name, body, status, wanted in (("an unserved model", {**good, "model": "sdxs"}, 404, "'sdxs'"),
                                           ("two pictures", {**good, "n": 2}, 400, "n"),
                                           ("a URL answer", {**good, "response_format": "url"}, 400, "response_format"),
                                           ("a size with a side that is no multiple of 16", {**good, "size": "128x70"}, 400,
                                            "size")):
            refused = _find_refusal(lambda: model_endpoint_client.send_json(endpoint=endpoint, path="images/generations",
                                                                            body=body))
            harness.check(f"{name} is HTTP {status} naming {wanted!r}", refused is not None and refused.status == status
                          and wanted in str(refused), str(refused))
    item = answer["data"][0]
    picture = Image.open(io.BytesIO(base64.b64decode(item["b64_json"])))
    harness.check("a good request is drawn once, with its seed and size, and answers the picture as base64",
                  [(r.model, r.seed, r.width_px, r.height_px) for r in painter.request_list] == [("klein", 5, 128, 128)]
                  and picture.size == (128, 128), str(painter.request_list))


def test_a_made_cutout_is_drawn_by_the_image_url_and_keyed_here_without_the_cutout_model():
    # The server draws on the green screen; the key that lifts the thing off it runs here, with no cut-out model.
    ball_server_list: list[str] = []

    def draw_ball(request: PictureRequest) -> Image.Image:
        ball_server_list.append(request.prompt)
        picture = Image.new("RGB", (512, 512), (104, 195, 107))
        ImageDraw.Draw(picture).ellipse((110, 110, 400, 400), fill="#884422")

        return picture

    server = _build_server(HostHandles(picture_model_name_list=["klein"], draw_picture=draw_ball))
    seams = _PictureSeams()
    providers = _Providers({"image": {"url": _build_url(server)}})
    try:
        with model_server_fakes.serving(server):
            made = image_generation_service.build_generated_cutout(words="a red ball")
            again = image_generation_service.build_generated_cutout(words="a red ball")
    finally:
        providers.restore()
        seams.restore()
    harness.check("the cut-out is a picture with a clear corner", Image.open(made.path).getpixel((0, 0))[3] == 0, made.path)
    harness.check("the green screen was asked for and the second call kept the first's file",
                  "green" in ball_server_list[0] and len(ball_server_list) == 1 and again.path == made.path,
                  str(ball_server_list))


# ---------------------------------------------------------------- step 7: cut-out


class _StandInSession:
    """Stands for the cut-out model's onnxruntime session: its mask is high where the photo is red, so no weights are
    read and no onnxruntime is loaded."""

    class _Input:
        name = "input"

    def __init__(self) -> None:
        self.shape_list: list[tuple] = []

    def get_inputs(self) -> list:
        return [self._Input()]

    def run(self,
            output_name_list,
            input_dict: dict) -> list:
        pixels = input_dict["input"]                          # 1 x 3 x side x side, normalised with the ImageNet mean and std
        self.shape_list.append(pixels.shape)
        red = pixels[0, 0] * image_cutout_service.STD[0] + image_cutout_service.MEAN[0]
        green = pixels[0, 1] * image_cutout_service.STD[1] + image_cutout_service.MEAN[1]
        is_red = (red > 0.7) & (green < 0.3)

        return [is_red.astype(np.float32)[None, None]]


def _build_photo(has_subject: bool) -> Image.Image:
    photo = Image.new("RGB", (160, 120), (120, 120, 120))
    if has_subject:
        photo.paste((255, 0, 0), (40, 20, 100, 80))

    return photo


class _CutoutSeams:
    """The cut-out service's model file and session a test replaces by stand-ins, put back by `restore`."""

    def __init__(self,
                 is_installed: bool) -> None:
        self.session = _StandInSession()
        self.saved_path = image_cutout_service.MODEL_PATH
        self.saved_loader = image_cutout_service._load_session
        image_cutout_service.MODEL_PATH = Path(__file__) if is_installed else NOT_INSTALLED   # an existing file: never read
        image_cutout_service._load_session = lambda: self.session

    def restore(self) -> None:
        image_cutout_service.MODEL_PATH = self.saved_path
        image_cutout_service._load_session = self.saved_loader


def test_a_photo_is_cut_out_inside_the_program_cropped_and_kept_beside_it():
    # Defect: the cut-out was a server of its own (`providers.cutout.url`) that a container needed beside it. Fix: the
    # program runs the model itself, on the CPU, from the weights file; the cut-out is kept beside the photo.
    folder = Path(tempfile.mkdtemp())
    photo_path, empty_path = folder / "subject.png", folder / "nothing.png"
    _build_photo(has_subject=True).save(photo_path)
    _build_photo(has_subject=False).save(empty_path)
    seams = _CutoutSeams(is_installed=True)
    try:
        is_available = image_cutout_service.is_available()
        cut_path = image_cutout_service.build_cutout(str(photo_path))
        again_path = image_cutout_service.build_cutout(str(photo_path))
        empty_result = image_cutout_service.build_cutout(str(empty_path))
        mask = image_cutout_service.find_subject_mask(_build_photo(has_subject=True))
    finally:
        seams.restore()
    harness.check("a cut-out is available with the weights file there", is_available, str(is_available))
    cut = Image.open(cut_path) if cut_path else None
    margin = image_cutout_service.CROP_MARGIN_PX
    harness.check("the cut-out is the subject's box (60 px, give or take the mask's edge) and its margin, the subject opaque "
                  "and the margin clear",
                  cut is not None and all(abs(side - (60 + 2 * margin)) <= 4 for side in cut.size)
                  and cut.getpixel((cut.width // 2, cut.height // 2))[3] == 255 and cut.getpixel((0, 0))[3] == 0,
                  str(cut and cut.size))
    harness.check("the cut-out is `<photo>-cut.png` beside the photo and a second ask reads the kept file",
                  cut_path == str(folder / "subject-cut.png") and again_path == cut_path and len(seams.session.shape_list) == 3,
                  str((cut_path, again_path, seams.session.shape_list)))
    harness.check("the photo goes to the model as a 1 x 3 x 320 x 320 input", seams.session.shape_list[0] == (1, 3, 320, 320),
                  str(seams.session.shape_list))
    harness.check("a photo with no subject gives None and writes no file", empty_result is None
                  and not (folder / "nothing-cut.png").exists(), str(empty_result))
    harness.check("the mask is True on the subject only, at the photo's size",
                  mask is not None and mask.shape == (120, 160) and bool(mask[50, 70]) and not mask[0, 0], str(mask))


def test_with_no_weights_file_a_photo_has_no_cutout_and_is_not_opened():
    seams = _CutoutSeams(is_installed=False)
    try:
        is_available = image_cutout_service.is_available()
        result = image_cutout_service.build_cutout(str(Path(tempfile.gettempdir()) / "mvs-no-such-photo.png"))
        mask = image_cutout_service.find_subject_mask(_build_photo(has_subject=True))
    finally:
        seams.restore()
    harness.check("nothing is available", not is_available, str(is_available))
    harness.check("the photo is not even opened and the model never ran", result is None and mask is None
                  and seams.session.shape_list == [], str((result, mask)))


def test_the_program_has_no_cutout_provider_and_the_server_has_no_edits_route():
    kind_list = sorted(type(config.settings.providers).model_fields)
    harness.check("`providers` has no `cutout` kind", "cutout" not in kind_list, str(kind_list))
    try:
        config.Settings(**{"providers": {"cutout": {"url": "http://x/v1"}}})
        harness.check("the removed setting is refused by its name", False, "it was accepted")
    except ValueError as refused:
        harness.check("the removed setting is refused by its name", "cutout" in str(refused), str(refused)[:200])
    server = _build_server(HostHandles())
    with model_server_fakes.serving(server):
        no_edits = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=_build_endpoint(server), path="images/edits", field_dict={}, file_dict={}))
    harness.check("the server answers HTTP 404 to /v1/images/edits", no_edits is not None and no_edits.status == 404, str(no_edits))


# ---------------------------------------------------------------- background removal and models the machine lacks


class _StandInRemover:
    """Clears the picture's left half, as a background remover would its background; keeps the bytes it was sent."""

    def __init__(self) -> None:
        self.picture_list: list[bytes] = []

    def __call__(self,
                 picture_bytes: bytes) -> Image.Image:
        self.picture_list.append(picture_bytes)
        try:
            picture = Image.open(io.BytesIO(picture_bytes)).convert("RGBA")
        except OSError as unreadable:
            raise ValueError(f"the file is not a picture: {unreadable}") from unreadable
        ImageDraw.Draw(picture).rectangle((0, 0, picture.width // 2 - 1, picture.height - 1), fill=(0, 0, 0, 0))

        return picture


def _send_picture(endpoint: ModelEndpointSpec,
                  field_dict: dict[str, str],
                  picture_bytes: bytes | None) -> dict:
    file_dict = {} if picture_bytes is None else {
        "image": MultipartFileSpec(file_name="photo.png", content=picture_bytes, media_type="image/png")}

    return model_endpoint_client.send_multipart(endpoint=endpoint, path="images/background-removal", field_dict=field_dict,
                                                file_dict=file_dict)


def test_a_picture_sent_to_the_background_removal_route_comes_back_as_a_png_with_its_background_clear():
    remover = _StandInRemover()
    photo = _build_png(Image.new("RGB", (40, 20), (200, 120, 40)))
    server = _build_server(HostHandles(background_removal_model_name="ben3", remove_background=remover))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        answer = _send_picture(endpoint=endpoint, field_dict={"model": "ben3"}, picture_bytes=photo)
        answer_named_by_nothing = _send_picture(endpoint=endpoint, field_dict={}, picture_bytes=photo)
    cutout = Image.open(io.BytesIO(base64.b64decode(answer["data"][0]["b64_json"])))
    harness.check("`GET /v1/models` lists ben3 as a background remover",
                  {"id": "ben3", "kind": "background-removal"} in [{"id": m["id"], "kind": m["kind"]} for m in listed["data"]],
                  str(listed))
    harness.check("the answer is a PNG of the picture's size, its left corner clear and its right corner kept",
                  cutout.format == "PNG" and cutout.size == (40, 20) and cutout.getpixel((0, 0))[3] == 0
                  and cutout.getpixel((39, 0))[3] == 255, str((cutout.format, cutout.size)))
    harness.check("the remover got the picture's exact bytes, and a request naming no model is served by ben3 too",
                  remover.picture_list == [photo, photo] and "b64_json" in answer_named_by_nothing["data"][0],
                  str(len(remover.picture_list)))


def test_the_background_removal_route_refuses_a_form_with_no_picture_a_file_that_is_no_picture_and_an_unknown_model():
    server = _build_server(HostHandles(background_removal_model_name="ben3", remove_background=_StandInRemover()))
    photo = _build_png(Image.new("RGB", (8, 8), (0, 0, 0)))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        for name, field_dict, picture_bytes, status, wanted in (
                ("a form with no picture", {"model": "ben3"}, None, 400, "'image'"),
                ("a file that is no picture", {"model": "ben3"}, b"not a picture", 400, "not a picture"),
                ("a model the server does not know", {"model": "rembg"}, photo, 404, "'rembg'")):
            refused = _find_refusal(lambda: _send_picture(endpoint=endpoint, field_dict=field_dict, picture_bytes=picture_bytes))
            harness.check(f"{name} is HTTP {status} naming {wanted!r}", refused is not None and refused.status == status
                          and wanted in str(refused), str(refused))


class _StandInEnlarger:
    """Makes the picture four times as wide and as tall, as a photo enlarger would; keeps the bytes it was sent."""

    def __init__(self) -> None:
        self.picture_list: list[bytes] = []

    def __call__(self,
                 picture_bytes: bytes) -> Image.Image:
        self.picture_list.append(picture_bytes)
        try:
            picture = Image.open(io.BytesIO(picture_bytes)).convert("RGB")
        except OSError as unreadable:
            raise ValueError(f"the file is not a picture: {unreadable}") from unreadable

        return picture.resize((picture.width * 4, picture.height * 4))


def _send_picture_to_enlarge(endpoint: ModelEndpointSpec,
                             field_dict: dict[str, str],
                             picture_bytes: bytes | None) -> dict:
    file_dict = {} if picture_bytes is None else {
        "image": MultipartFileSpec(file_name="photo.png", content=picture_bytes, media_type="image/png")}

    return model_endpoint_client.send_multipart(endpoint=endpoint, path="images/upscale", field_dict=field_dict,
                                                file_dict=file_dict)


def test_a_photo_sent_to_the_upscale_route_comes_back_four_times_as_large_as_a_png():
    enlarger = _StandInEnlarger()
    photo = _build_png(Image.new("RGB", (40, 20), (200, 120, 40)))
    server = _build_server(HostHandles(upscale_model_name="4x-nomos8k-dat", upscale=enlarger))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        answer = _send_picture_to_enlarge(endpoint=endpoint, field_dict={"model": "4x-nomos8k-dat"}, picture_bytes=photo)
        answer_named_by_nothing = _send_picture_to_enlarge(endpoint=endpoint, field_dict={}, picture_bytes=photo)
    enlarged = Image.open(io.BytesIO(base64.b64decode(answer["data"][0]["b64_json"])))
    harness.check("`GET /v1/models` lists 4x-nomos8k-dat as an upscaler",
                  {"id": "4x-nomos8k-dat", "kind": "upscale"} in [{"id": m["id"], "kind": m["kind"]} for m in listed["data"]],
                  str(listed))
    harness.check("the answer is a PNG four times as wide and as tall as the photo",
                  enlarged.format == "PNG" and enlarged.size == (160, 80), str((enlarged.format, enlarged.size)))
    harness.check("the enlarger got the photo's exact bytes, and a request naming no model is served by it too",
                  enlarger.picture_list == [photo, photo] and "b64_json" in answer_named_by_nothing["data"][0],
                  str(len(enlarger.picture_list)))


def test_the_upscale_route_refuses_no_picture_a_file_that_is_no_picture_an_unknown_and_a_missing_model():
    photo = _build_png(Image.new("RGB", (8, 8), (0, 0, 0)))
    server = _build_server(HostHandles(upscale_model_name="4x-nomos8k-dat", upscale=_StandInEnlarger()))
    missing_server = _build_server(HostHandles(upscale_model_name="4x-nomos8k-dat", upscale=_StandInEnlarger(),
                                               missing_model_name_list=["4x-nomos8k-dat"]))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        for name, field_dict, picture_bytes, status, wanted in (
                ("a form with no picture", {"model": "4x-nomos8k-dat"}, None, 400, "'image'"),
                ("a file that is no picture", {}, b"not a picture", 400, "not a picture"),
                ("a model the server does not know", {"model": "esrgan"}, photo, 404, "'esrgan'")):
            refused = _find_refusal(lambda: _send_picture_to_enlarge(endpoint=endpoint, field_dict=field_dict,
                                                                     picture_bytes=picture_bytes))
            harness.check(f"{name} is HTTP {status} naming {wanted!r}", refused is not None and refused.status == status
                          and wanted in str(refused), str(refused))
    with model_server_fakes.serving(missing_server):
        missing_endpoint = _build_endpoint(missing_server)
        listed = model_endpoint_client.get_json(endpoint=missing_endpoint, path="models")
        not_installed = _find_refusal(lambda: _send_picture_to_enlarge(endpoint=missing_endpoint, field_dict={},
                                                                       picture_bytes=photo))
    harness.check("an enlarger the machine lacks is not listed",
                  "4x-nomos8k-dat" not in [m["id"] for m in listed["data"] if m.get("installed", True)], str(listed))
    harness.check("its request is HTTP 503 naming the setup command",
                  not_installed is not None and not_installed.status == 503
                  and "setup-model-server" in str(not_installed), str(not_installed))


def test_a_model_the_machine_lacks_is_not_listed_and_its_request_is_http_503_naming_the_setup_command():
    remover, painter = _StandInRemover(), _StandInPainter()
    server = _build_server(HostHandles(background_removal_model_name="ben3", remove_background=remover,
                                       picture_model_name_list=["klein"], draw_picture=painter,
                                       missing_model_name_list=["ben3", "sdxs"]))
    photo = _build_png(Image.new("RGB", (8, 8), (0, 0, 0)))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        no_ben3 = _find_refusal(lambda: _send_picture(endpoint=endpoint, field_dict={"model": "ben3"}, picture_bytes=photo))
        no_sdxs = _find_refusal(lambda: model_endpoint_client.send_json(
            endpoint=endpoint, path="images/generations",
            body={"model": "sdxs", "prompt": "a ball", "n": 1, "response_format": "b64_json"}))
        drawn = model_endpoint_client.send_json(endpoint=endpoint, path="images/generations",
                                                body={"model": "klein", "prompt": "a ball", "n": 1,
                                                      "response_format": "b64_json"})
    listed_name_list = [model["id"] for model in listed["data"]]
    harness.check("the models the machine lacks are not listed, the one it holds is",
                  "ben3" not in listed_name_list and "sdxs" not in listed_name_list and "klein" in listed_name_list,
                  str(listed_name_list))
    for name, refused, model in (("background removal", no_ben3, "ben3"), ("a picture", no_sdxs, "sdxs")):
        harness.check(f"{name} with a model the machine lacks is HTTP 503 naming {model!r} and `mvs setup-model-server`",
                      refused is not None and refused.status == 503 and f"'{model}'" in str(refused)
                      and "mvs setup-model-server" in str(refused), str(refused))
    harness.check("no model ran for a missing model, and the model it holds still draws",
                  remover.picture_list == [] and [request.model for request in painter.request_list] == ["klein"]
                  and "b64_json" in drawn["data"][0], str(painter.request_list))


# ---------------------------------------------------------------- pointing at what a sentence names


class _StandInPointer:
    """Points at the picture's centre and one corner under the sentence's own words; keeps what it was asked."""

    def __init__(self) -> None:
        self.request_list: list[tuple[bytes, str]] = []

    def __call__(self,
                 picture_bytes: bytes,
                 prompt: str) -> list[dict]:
        self.request_list.append((picture_bytes, prompt))
        try:
            picture = Image.open(io.BytesIO(picture_bytes))
        except OSError as unreadable:
            raise ValueError(f"the file is not a picture: {unreadable}") from unreadable

        return [{"label": prompt, "x": picture.width / 2, "y": picture.height / 2}, {"label": prompt, "x": 0.0, "y": 0.0}]


def _send_pointing(endpoint: ModelEndpointSpec,
                   field_dict: dict[str, str],
                   picture_bytes: bytes | None) -> dict:
    file_dict = {} if picture_bytes is None else {
        "image": MultipartFileSpec(file_name="photo.png", content=picture_bytes, media_type="image/png")}

    return model_endpoint_client.send_multipart(endpoint=endpoint, path="images/points", field_dict=field_dict,
                                                file_dict=file_dict)


def test_a_picture_and_a_sentence_sent_to_the_points_route_come_back_as_the_points_the_pointer_named():
    pointer = _StandInPointer()
    photo = _build_png(Image.new("RGB", (40, 20), (200, 120, 40)))
    server = _build_server(HostHandles(pointing_model_name="molmo3", find_points=pointer))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        answer = _send_pointing(endpoint=endpoint, field_dict={"model": "molmo3", "prompt": "Point to each engine."},
                                picture_bytes=photo)
        answer_named_by_nothing = _send_pointing(endpoint=endpoint, field_dict={"prompt": "Point to the tail."},
                                                 picture_bytes=photo)
    harness.check("`GET /v1/models` lists molmo3 as a pointer",
                  {"id": "molmo3", "kind": "pointing"} in [{"id": m["id"], "kind": m["kind"]} for m in listed["data"]],
                  str(listed))
    harness.check("the answer names the model and holds every point with its label, in the picture's pixels",
                  answer["model"] == "molmo3" and answer["data"] == [
                      {"label": "Point to each engine.", "x": 20.0, "y": 10.0},
                      {"label": "Point to each engine.", "x": 0.0, "y": 0.0}], str(answer))
    harness.check("the pointer got the picture's exact bytes and the sentence, and a request naming no model is served",
                  pointer.request_list == [(photo, "Point to each engine."), (photo, "Point to the tail.")]
                  and len(answer_named_by_nothing["data"]) == 2, str(pointer.request_list)[:200])


def test_the_points_route_refuses_a_form_with_no_picture_no_sentence_a_file_that_is_no_picture_and_an_unknown_model():
    pointer = _StandInPointer()
    server = _build_server(HostHandles(pointing_model_name="molmo3", find_points=pointer,
                                       missing_model_name_list=["molmo3-missing"]))
    photo = _build_png(Image.new("RGB", (8, 8), (0, 0, 0)))
    asked = {"prompt": "Point to the dot."}
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        for name, field_dict, picture_bytes, status, wanted in (
                ("a form with no picture", asked, None, 400, "'image'"),
                ("a form with no sentence", {"model": "molmo3"}, photo, 400, "'prompt'"),
                ("a file that is no picture", asked, b"not a picture", 400, "not a picture"),
                ("a model the server does not know", {**asked, "model": "florence"}, photo, 404, "'florence'"),
                ("a model the machine lacks", {**asked, "model": "molmo3-missing"}, photo, 503, "mvs setup-model-server")):
            refused = _find_refusal(lambda: _send_pointing(endpoint=endpoint, field_dict=field_dict,
                                                           picture_bytes=picture_bytes))
            harness.check(f"{name} is HTTP {status} naming {wanted!r}", refused is not None and refused.status == status
                          and wanted in str(refused), str(refused))
    harness.check("the pointer ran only for the file that is no picture", [prompt for _, prompt in pointer.request_list]
                  == ["Point to the dot."], str(pointer.request_list)[:200])


def test_molmo3_missing_is_not_listed_and_its_points_request_is_http_503():
    server = _build_server(HostHandles(pointing_model_name="molmo3", find_points=_StandInPointer(),
                                       missing_model_name_list=["molmo3"]))
    photo = _build_png(Image.new("RGB", (8, 8), (0, 0, 0)))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        refused = _find_refusal(lambda: _send_pointing(endpoint=endpoint, field_dict={"prompt": "Point to the dot."},
                                                       picture_bytes=photo))
    harness.check("molmo3 is not listed", "molmo3" not in [model["id"] for model in listed["data"]], str(listed))
    harness.check("its request is HTTP 503 naming 'molmo3' and the setup command", refused is not None
                  and refused.status == 503 and "'molmo3'" in str(refused) and "mvs setup-model-server" in str(refused),
                  str(refused))


# ---------------------------------------------------------------- a picture redrawn as an SVG drawing


class _StandInDrawer:
    """Redraws the picture as one rectangle of its size; keeps the bytes it was sent."""

    def __init__(self) -> None:
        self.picture_list: list[bytes] = []

    def __call__(self,
                 picture_bytes: bytes) -> str:
        self.picture_list.append(picture_bytes)
        try:
            picture = Image.open(io.BytesIO(picture_bytes))
        except OSError as unreadable:
            raise ValueError(f"the file is not a picture: {unreadable}") from unreadable

        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{picture.width}" height="{picture.height}">'
                f'<rect id="body" width="{picture.width}" height="{picture.height}"/></svg>')


def _send_svg(endpoint: ModelEndpointSpec,
              field_dict: dict[str, str],
              picture_bytes: bytes | None) -> dict:
    file_dict = {} if picture_bytes is None else {
        "image": MultipartFileSpec(file_name="photo.png", content=picture_bytes, media_type="image/png")}

    return model_endpoint_client.send_multipart(endpoint=endpoint, path="images/svg", field_dict=field_dict,
                                                file_dict=file_dict)


def test_a_picture_sent_to_the_svg_route_comes_back_as_the_drawing_the_drawer_made():
    drawer = _StandInDrawer()
    photo = _build_png(Image.new("RGB", (40, 20), (200, 120, 40)))
    server = _build_server(HostHandles(svg_drawing_model_name="unlimited-svg", draw_svg=drawer))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        answer = _send_svg(endpoint=endpoint, field_dict={"model": "unlimited-svg"}, picture_bytes=photo)
        answer_named_by_nothing = _send_svg(endpoint=endpoint, field_dict={}, picture_bytes=photo)
    harness.check("`GET /v1/models` lists unlimited-svg as an SVG drawer",
                  {"id": "unlimited-svg", "kind": "svg-drawing"}
                  in [{"id": m["id"], "kind": m["kind"]} for m in listed["data"]], str(listed))
    harness.check("the answer names the model and holds the drawing as text",
                  answer["model"] == "unlimited-svg" and answer["data"][0]["svg"].startswith("<svg")
                  and 'width="40"' in answer["data"][0]["svg"], str(answer)[:200])
    harness.check("the drawer got the picture's exact bytes, and a request naming no model is served too",
                  drawer.picture_list == [photo, photo] and "svg" in answer_named_by_nothing["data"][0],
                  str(len(drawer.picture_list)))


def test_the_svg_route_refuses_a_form_with_no_picture_a_file_that_is_no_picture_an_unknown_and_a_missing_model():
    server = _build_server(HostHandles(svg_drawing_model_name="unlimited-svg", draw_svg=_StandInDrawer(),
                                       missing_model_name_list=["unlimited-svg"]))
    photo = _build_png(Image.new("RGB", (8, 8), (0, 0, 0)))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        cases = [("a form with no picture", {"model": "unlimited-svg"}, None, 400, "'image'"),
                 ("a model the server does not know", {"model": "starvector"}, photo, 404, "'starvector'"),
                 ("the model the machine lacks", {}, photo, 503, "mvs setup-model-server")]
        refusal_list = [(name, status, wanted, _find_refusal(
            lambda field_dict=field_dict, picture_bytes=picture_bytes: _send_svg(
                endpoint=endpoint, field_dict=field_dict, picture_bytes=picture_bytes)))
            for name, field_dict, picture_bytes, status, wanted in cases]
    for name, status, wanted, refused in refusal_list:
        harness.check(f"{name} is HTTP {status} naming {wanted!r}", refused is not None and refused.status == status
                      and wanted in str(refused), str(refused))
    harness.check("the missing drawer is not listed", "unlimited-svg" not in [m["id"] for m in listed["data"]],
                  str(listed))
    installed = _build_server(HostHandles(svg_drawing_model_name="unlimited-svg", draw_svg=_StandInDrawer()))
    with model_server_fakes.serving(installed):
        no_picture = _find_refusal(lambda: _send_svg(endpoint=_build_endpoint(installed), field_dict={},
                                                     picture_bytes=b"not a picture"))
    harness.check("a file that is no picture is HTTP 400 saying so", no_picture is not None and no_picture.status == 400
                  and "not a picture" in str(no_picture), str(no_picture))


# ---------------------------------------------------------------- music


class _StandInMusicMaker:
    """Gives a quiet tone as long as asked, at 32,000 samples a second; keeps each call; refuses past 30 s as the real one does."""

    def __init__(self) -> None:
        self.call_list: list[tuple[str, str, float]] = []

    def __call__(self,
                 model: str,
                 description: str,
                 seconds: float) -> tuple[np.ndarray, int]:
        self.call_list.append((model, description, seconds))
        if seconds > 30:
            raise ValueError(f"seconds must be above 0 and at most 30, not {seconds:g}")

        return np.full(int(seconds * 32000), 0.1, dtype=np.float32), 32000


def test_a_music_request_comes_back_as_a_wav_of_the_length_asked_for_made_by_the_maker():
    maker = _StandInMusicMaker()
    server = _build_server(HostHandles(music_model_name_list=["ace-step-1.5", "magenta-realtime-2-small"], make_music=maker))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        wav_bytes = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path="audio/music",
                                                              body={"model": "magenta-realtime-2-small",
                                                                    "input": "slow orchestral space theme",
                                                                    "seconds": 2.5})
        default_bytes = model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path="audio/music",
                                                                  body={"input": "calm piano", "seconds": 1})
    samples, rate = soundfile.read(io.BytesIO(wav_bytes))
    harness.check("`GET /v1/models` lists both music models as music makers",
                  [m["id"] for m in listed["data"] if m["kind"] == "music"] == ["ace-step-1.5", "magenta-realtime-2-small"],
                  str(listed))
    harness.check("the answer is a WAV of 2.5 seconds at 32,000 samples a second", rate == 32000 and len(samples) == 80000,
                  f"{rate} {len(samples)}")
    harness.check("the maker got the model the request named, the description and the length, and the first music model "
                  "when the request named none",
                  maker.call_list == [("magenta-realtime-2-small", "slow orchestral space theme", 2.5),
                                      ("ace-step-1.5", "calm piano", 1)], str(maker.call_list))
    harness.check("the request without a model is answered too", len(default_bytes) > 44, str(len(default_bytes)))


def test_the_music_route_refuses_no_description_no_length_a_length_too_long_an_unknown_and_a_missing_model():
    installed = _build_server(HostHandles(music_model_name_list=["ace-step-1.5"], make_music=_StandInMusicMaker()))
    with model_server_fakes.serving(installed):
        endpoint = _build_endpoint(installed)
        cases = [("no description", {"seconds": 5}, 400, "`input`"),
                 ("no length", {"input": "calm piano"}, 400, "`seconds`"),
                 ("a length too long", {"input": "calm piano", "seconds": 31}, 400, "at most 30"),
                 ("a model the server does not know", {"model": "musicgen-small", "input": "calm piano", "seconds": 5},
                  404, "'musicgen-small'")]
        refusal_list = [(name, status, wanted, _find_refusal(
            lambda body=body: model_endpoint_client.send_json_for_bytes(endpoint=endpoint, path="audio/music", body=body)))
            for name, body, status, wanted in cases]
    missing = _build_server(HostHandles(music_model_name_list=["ace-step-1.5"], make_music=_StandInMusicMaker(),
                                        missing_model_name_list=["ace-step-1.5"]))
    with model_server_fakes.serving(missing):
        missing_endpoint = _build_endpoint(missing)
        listed = model_endpoint_client.get_json(endpoint=missing_endpoint, path="models")
        refusal_list.append(("the model the machine lacks", 503, "mvs setup-model-server", _find_refusal(
            lambda: model_endpoint_client.send_json_for_bytes(endpoint=missing_endpoint, path="audio/music",
                                                              body={"input": "calm piano", "seconds": 5}))))
    for name, status, wanted, refused in refusal_list:
        harness.check(f"{name} is HTTP {status} naming {wanted!r}", refused is not None and refused.status == status
                      and wanted in str(refused), str(refused))
    harness.check("the missing music maker is not listed", "ace-step-1.5" not in [m["id"] for m in listed["data"]],
                  str(listed))


def test_a_music_model_this_machine_cannot_run_is_refused_with_the_reason_and_listed_as_not_available():
    reason_by_model = {"heartmula-3b": "needs an NVIDIA graphics card"}
    maker = _StandInMusicMaker()
    server = _build_server(HostHandles(music_model_name_list=["ace-step-1.5", "heartmula-3b"], make_music=maker,
                                       find_unavailable_reason=reason_by_model.get))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        refused = _find_refusal(lambda: model_endpoint_client.send_json_for_bytes(
            endpoint=endpoint, path="audio/music", body={"model": "heartmula-3b", "input": "calm piano", "seconds": 5}))
    entry_by_id = {entry["id"]: entry for entry in listed["data"]}
    harness.check("the model the machine cannot run is HTTP 503 `model_not_available` with the reason",
                  refused is not None and refused.status == 503 and "cannot run on this machine" in str(refused)
                  and "needs an NVIDIA graphics card" in str(refused), str(refused))
    harness.check("the maker was never called", maker.call_list == [], str(maker.call_list))
    harness.check("the list says it is not available, with the reason, and the other one is available",
                  entry_by_id["heartmula-3b"]["available"] is False
                  and entry_by_id["heartmula-3b"]["unavailable_reason"] == "needs an NVIDIA graphics card"
                  and entry_by_id["ace-step-1.5"]["available"] is True
                  and entry_by_id["ace-step-1.5"]["unavailable_reason"] is None, str(entry_by_id))


# ---------------------------------------------------------------- step 8: presenter


class _StandInClipMaker:
    """Writes a clip that holds the face's and the voice's bytes; keeps each call and whether a model lock was free."""

    def __init__(self,
                 failure: str = "") -> None:
        self.failure = failure
        self.call_list: list[tuple[str, str]] = []
        self.model_list: list[str] = []                       # the presenter model each call named
        self.prompt_list: list[str] = []                      # the words each call was given for what the face does

    def __call__(self,
                 model: str,
                 face_path: Path,
                 audio_path: Path,
                 clip_path: Path,
                 prompt: str) -> None:
        self.call_list.append((face_path.name, audio_path.name))
        self.model_list.append(model)
        self.prompt_list.append(prompt)
        if self.failure == "no clip":
            return
        if self.failure:
            raise RuntimeError(self.failure)
        clip_path.write_bytes(b"CLIP:" + face_path.read_bytes() + b"|" + audio_path.read_bytes())


def _build_presenter_files() -> tuple[Path, Path, Path]:
    folder = Path(tempfile.mkdtemp())
    scene_dir = folder / "scene-1"
    scene_dir.mkdir()
    face_path, audio_path = folder / "face.png", scene_dir / "voice.wav"
    face_path.write_bytes(_build_png(Image.new("RGB", (8, 8), (200, 100, 50))))
    audio_path.write_bytes(_build_wav())

    return face_path, audio_path, folder / "clips"


def test_a_clip_is_made_by_the_first_presenter_url_that_makes_it_and_kept_by_its_face_and_voice():
    # Defect: the presenter's clip was made on this machine or on a machine named in `presenter.hosts` by SSH. Fix: with
    # `providers.presenter.urls` set, the urls are tried in order as a video job (create, wait, fetch the clip); a url that
    # fails passes the job to the next.
    face_path, audio_path, cache_dir = _build_presenter_files()
    broken = model_server_fakes.build_json_server(status=500, answer={"error": {"message": "the machine is off"}})
    maker = _StandInClipMaker()
    server = _build_server(HostHandles(make_clip=maker, presenter_model_name_list=[presenter_wire_service.PRESENTER_MODEL]))
    providers = _Providers({"presenter": {"urls": [broken.build_url(), _build_url(server)]}})
    try:
        with model_server_fakes.serving(broken), model_server_fakes.serving(server):
            clip_path = presenter_service.build_scene_clip(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
            again = presenter_service.build_scene_clip(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
    finally:
        providers.restore()
    harness.check("the first url was asked and refused, the second made the clip", len(broken.request_list) == 1
                  and len(maker.call_list) == 1, str((len(broken.request_list), maker.call_list)))
    harness.check("the clip holds what the model wrote from the face's and the voice's exact bytes",
                  clip_path.read_bytes() == b"CLIP:" + face_path.read_bytes() + b"|" + audio_path.read_bytes(), str(clip_path))
    harness.check("the same face and voice again take the kept clip with no request",
                  again == clip_path and len(broken.request_list) == 1 and len(maker.call_list) == 1,
                  str((again, len(broken.request_list))))
    request = broken.request_list[0]
    form = read_multipart_form(content_type=request.header_dict["Content-Type"], body=request.body)
    harness.check("the request is POST /v1/videos with the face as `input_reference` and the voice as `audio`",
                  (request.method, request.path) == ("POST", "/v1/videos") and form.field_dict["model"] == "flashhead"
                  and set(form.file_dict) == {"input_reference", "audio"}, str((request.path, form.field_dict)))


def test_a_clip_no_url_makes_is_a_presenter_not_made_naming_every_urls_reason_and_keeps_no_file():
    face_path, audio_path, cache_dir = _build_presenter_files()
    failing = _build_server(HostHandles(make_clip=_StandInClipMaker(failure="no GPU memory"),
                                        presenter_model_name_list=[presenter_wire_service.PRESENTER_MODEL]))
    silent = _build_server(HostHandles(make_clip=_StandInClipMaker(failure="no clip"),
                                       presenter_model_name_list=[presenter_wire_service.PRESENTER_MODEL]))
    providers = _Providers({"presenter": {"urls": [_build_url(failing), _build_url(silent)]}})
    try:
        with model_server_fakes.serving(failing), model_server_fakes.serving(silent):
            try:
                presenter_service.build_scene_clip(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
                harness.check("two failing urls raise", False, "a clip was made")
            except presenter_service.PresenterNotMade as refused:
                harness.check("the error names the first url's reason", "no GPU memory" in str(refused), str(refused))
                harness.check("the error names the second url's reason", "without writing the clip" in str(refused), str(refused))
    finally:
        providers.restore()
    harness.check("no clip is kept", not list(cache_dir.glob("*.mp4")), str(list(cache_dir.iterdir())))


def test_with_no_presenter_url_the_clip_is_refused_naming_the_setting_and_no_maker_runs():
    face_path, audio_path, cache_dir = _build_presenter_files()
    maker = _StandInClipMaker()
    previous_maker = presenter_service.set_clip_maker(maker)
    providers = _Providers({})
    try:
        try:
            presenter_service.build_scene_clip(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
            harness.check("a clip with no server named is refused", False, "a clip was made")
        except presenter_service.PresenterNotMade as refused:
            harness.check("the refusal names the setting to set", "providers.presenter.urls" in str(refused), str(refused))
    finally:
        providers.restore()
        presenter_service.set_clip_maker(previous_maker)
    harness.check("the program's own maker was not called", maker.call_list == [], str(maker.call_list))


def test_the_video_job_is_made_while_the_model_lock_is_held_and_its_clip_is_fetched_once():
    lock_state_list: list[bool] = []

    class _LockedMaker(_StandInClipMaker):
        def __call__(self,
                     model: str,
                     face_path: Path,
                     audio_path: Path,
                     clip_path: Path,
                     prompt: str) -> None:
            lock_state_list.append(model_lock.locked())
            super().__call__(model, face_path, audio_path, clip_path, prompt)

    maker = _LockedMaker()
    server = _build_server(HostHandles(make_clip=maker, presenter_model_name_list=[presenter_wire_service.PRESENTER_MODEL]))
    model_lock = server.model_lock
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        face = MultipartFileSpec(file_name="face.png", content=b"F", media_type="image/png")
        voice = MultipartFileSpec(file_name="voice.wav", content=b"V", media_type="audio/wav")
        created = model_endpoint_client.send_multipart(endpoint=endpoint, path="videos", field_dict={"model": "flashhead"},
                                                       file_dict={"input_reference": face, "audio": voice})
        finished = model_endpoint_client.get_json(endpoint=endpoint, path=f"videos/{created['id']}?wait=1")
        clip = model_endpoint_client.get_bytes(endpoint=endpoint, path=f"videos/{created['id']}/content")
        second_fetch = _find_refusal(lambda: model_endpoint_client.get_bytes(endpoint=endpoint,
                                                                             path=f"videos/{created['id']}/content"))
        no_audio = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="videos", field_dict={"model": "flashhead"}, file_dict={"input_reference": face}))
        unknown = _find_refusal(lambda: model_endpoint_client.get_json(endpoint=endpoint, path="videos/video_nothing"))
    harness.check("the job answered at once with an id and, after the wait, `completed`",
                  created["object"] == "video" and finished["status"] == "completed", str((created, finished)))
    harness.check("the clip is the model's file", clip == b"CLIP:F|V", str(clip))
    harness.check("the model ran with the lock held", lock_state_list == [True], str(lock_state_list))
    harness.check("a clip is fetched once: the second fetch is HTTP 404", second_fetch is not None and second_fetch.status == 404,
                  str(second_fetch))
    harness.check("a request with no `audio` is HTTP 400 naming the part", no_audio is not None and no_audio.status == 400
                  and "'audio'" in str(no_audio), str(no_audio))
    harness.check("an unknown job is HTTP 404", unknown is not None and unknown.status == 404, str(unknown))


def test_a_presenter_this_machine_cannot_run_is_listed_not_available_and_a_video_request_for_it_is_refused_defect():
    # Defect: the server listed FlashHead as available on a Mac with no FlashHead folder in its settings, and POST /v1/videos
    # started a job that ended `failed` with "FlashHead-Lite is not at .".
    # Fix: the list says `available: false` with the reason, and POST /v1/videos answers HTTP 503 `model_not_available`
    # with the same reason, in the one error shape, without starting a job.
    reason = "FlashHead-Lite is not set up: name its folder in presenter.flashheadDir in playbook.local.json"
    maker = _StandInClipMaker()
    server = _build_server(HostHandles(make_clip=maker, presenter_model_name_list=[presenter_wire_service.PRESENTER_MODEL],
                                       find_unavailable_reason={"flashhead": reason}.get))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        face = MultipartFileSpec(file_name="face.png", content=b"F", media_type="image/png")
        voice = MultipartFileSpec(file_name="voice.wav", content=b"V", media_type="audio/wav")
        refused = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="videos", field_dict={"model": "flashhead"},
            file_dict={"input_reference": face, "audio": voice}))
    entry = {model["id"]: model for model in listed["data"]}["flashhead"]
    harness.check("the list says FlashHead is not available, with the reason",
                  entry["available"] is False and entry["unavailable_reason"] == reason, str(entry))
    harness.check("the video request is HTTP 503 saying the model cannot run on this machine, with the reason",
                  refused is not None and refused.status == 503 and "cannot run on this machine" in str(refused)
                  and reason in str(refused), str(refused))
    harness.check("no job was started: the clip maker was never called", maker.call_list == [], str(maker.call_list))


def test_two_presenter_models_are_listed_and_a_video_request_runs_the_one_it_names():
    vidu = vidu_avatar_service.VIDU_AVATAR_MODEL.name
    maker = _StandInClipMaker()
    server = _build_server(HostHandles(make_clip=maker, presenter_model_name_list=["flashhead", vidu]))
    lacking = _build_server(HostHandles(make_clip=maker, presenter_model_name_list=["flashhead", vidu],
                                        missing_model_name_list=[vidu]))
    face = MultipartFileSpec(file_name="face.png", content=b"F", media_type="image/png")
    voice = MultipartFileSpec(file_name="voice.wav", content=b"V", media_type="audio/wav")
    with model_server_fakes.serving(server), model_server_fakes.serving(lacking):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        created = model_endpoint_client.send_multipart(endpoint=endpoint, path="videos", field_dict={"model": vidu},
                                                       file_dict={"input_reference": face, "audio": voice})
        finished = model_endpoint_client.get_json(endpoint=endpoint, path=f"videos/{created['id']}?wait=1")
        unnamed = model_endpoint_client.send_multipart(endpoint=endpoint, path="videos", field_dict={},
                                                       file_dict={"input_reference": face, "audio": voice})
        model_endpoint_client.get_json(endpoint=endpoint, path=f"videos/{unnamed['id']}?wait=1")
        unknown = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="videos", field_dict={"model": "hallo"}, file_dict={"input_reference": face,
                                                                                         "audio": voice}))
        not_installed = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=_build_endpoint(lacking), path="videos", field_dict={"model": vidu},
            file_dict={"input_reference": face, "audio": voice}))
        lacking_listed = model_endpoint_client.get_json(endpoint=_build_endpoint(lacking), path="models")
    harness.check("both presenter models are listed as presenters",
                  [(item["id"], item["kind"]) for item in listed["data"]] == [("flashhead", "presenter"), (vidu, "presenter")],
                  str(listed["data"]))
    harness.check("the model a request names makes its clip, and its job says so",
                  maker.model_list[0] == vidu and created["model"] == vidu and finished["model"] == vidu,
                  str((maker.model_list, created, finished)))
    harness.check("a request that names no model is made by the first presenter model",
                  maker.model_list[1:] == ["flashhead"] and unnamed["model"] == "flashhead", str((maker.model_list, unnamed)))
    harness.check("a model the server does not serve is HTTP 404 naming the presenter models",
                  unknown is not None and unknown.status == 404 and vidu in str(unknown), str(unknown))
    harness.check("a model this machine has not installed is HTTP 503 naming the setup command, with no job started",
                  not_installed is not None and not_installed.status == 503 and "mvs setup-model-server" in str(not_installed)
                  and maker.model_list.count(vidu) == 1, str(not_installed))
    harness.check("a presenter model not installed is left out of the list",
                  [item["id"] for item in lacking_listed["data"]] == ["flashhead"], str(lacking_listed["data"]))


def test_the_serve_models_command_asks_the_presenter_settings_whether_flashhead_can_run():
    saved = config.settings.presenter
    config.settings.presenter = saved.model_copy(update={"flashhead_dir": ""})
    try:
        reason = serve_models_command._find_unavailable_reason(model_id=presenter_wire_service.PRESENTER_MODEL, backend="mlx")
    finally:
        config.settings.presenter = saved
    harness.check("a machine with no FlashHead folder in its settings gives the plain reason",
                  reason is not None and "presenter.flashheadDir" in reason, str(reason))


# ---------------------------------------------------------------- the list of models


def test_the_server_serves_and_lists_only_the_kinds_it_has_a_function_for():
    server = _build_server(HostHandles(speech_engine_name_list=["kokoro"], speak=lambda request: (np.zeros(10), 24000),
                                       transcribe=_StandInTranscriber(), transcription_model_name="whisper-small",
                                       picture_model_name_list=["klein"], draw_picture=_StandInPainter()))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        no_videos = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="videos", field_dict={}, file_dict={}))
        no_edits = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="images/variations", field_dict={}, file_dict={}))
    harness.check("the list names each served model by its kind",
                  [(model["id"], model["kind"]) for model in listed["data"]]
                  == [("kokoro", "speech"), ("whisper-small", "transcription"), ("klein", "image")], str(listed))
    harness.check("a kind with no function has no route", no_videos is not None and no_videos.status == 404
                  and no_edits is not None and no_edits.status == 404, str((no_videos, no_edits)))


def test_every_kind_the_serve_models_command_serves_is_listed_with_its_model():
    handles = serve_models_command.build_host_handles(device=CPU, missing_model_list=[])
    harness.check("the command serves voices, voice-to-text, pictures, background removal and clips",
                  handles.speak is not None and handles.transcribe is not None and handles.draw_picture is not None
                  and handles.remove_background is not None and handles.make_clip is not None, str(handles)[:200])
    harness.check("its background removal is BEN3", handles.background_removal_model_name == "ben3",
                  handles.background_removal_model_name)
    harness.check("on macOS it points with Molmo 3; elsewhere, where MLX does not run, it has no points route",
                  (handles.find_points is not None and handles.pointing_model_name == "molmo3")
                  if sys.platform == "darwin" else handles.find_points is None, handles.pointing_model_name)
    harness.check("on macOS it draws SVGs with Unlimited SVG; elsewhere it has no SVG route",
                  (handles.draw_svg is not None and handles.svg_drawing_model_name == "unlimited-svg")
                  if sys.platform == "darwin" else handles.draw_svg is None, handles.svg_drawing_model_name)
    harness.check("it makes music with Stable Audio 3 small-music first and offers the other five music models",
                  handles.make_music is not None
                  and handles.music_model_name_list == [spec.name for spec in music_generation_service.MUSIC_MODEL_LIST]
                  and handles.music_model_name_list[0] == "stable-audio-3-small-music", str(handles.music_model_name_list))
    harness.check("the clip is the program's function that runs on this machine",
                  handles.make_clip is presenter_service.make_clip_here, str(handles.make_clip))
    harness.check("it makes clips with FlashHead first and offers Vidu S3 Avatar",
                  handles.presenter_model_name_list == ["flashhead", vidu_avatar_service.VIDU_AVATAR_MODEL.name],
                  str(handles.presenter_model_name_list))
    vidu_reason = serve_models_command._find_unavailable_reason(model_id=vidu_avatar_service.VIDU_AVATAR_MODEL.name,
                                                                backend="cuda")
    harness.check("whether Vidu S3 Avatar can run is asked of its own settings",
                  vidu_reason == vidu_avatar_service.find_unavailable_reason(), str(vidu_reason))
    harness.check("the picture models it lists are image models of the program",
                  set(handles.picture_model_name_list) <= {spec.name for spec in image_generation_service.MODEL_LIST},
                  str(handles.picture_model_name_list))


def test_a_server_without_huggingface_hub_lists_no_picture_model_and_still_starts():
    # a voice-only machine (skill mode's `least` or `voice` setup) has no huggingface_hub: `mvs serve-models` stopped
    # with ModuleNotFoundError before serving its voices
    hidden = sys.modules.get("huggingface_hub", None)
    sys.modules["huggingface_hub"] = None                     # makes `import huggingface_hub` raise ModuleNotFoundError
    try:
        names = image_generation_service.list_installed_model_names()
        missing_model_list = server_model_service.list_missing_models(model_list=server_model_service.list_server_models())
        handles = serve_models_command.build_host_handles(device=CPU, missing_model_list=missing_model_list)
    finally:
        if hidden is None:
            del sys.modules["huggingface_hub"]
        else:
            sys.modules["huggingface_hub"] = hidden
    harness.check("no picture model is listed", names == frozenset(), str(names))
    harness.check("the server still serves its voices", handles.speak is not None and handles.picture_model_name_list == [],
                  str(handles.picture_model_name_list))


# ---------------------------------------------------------------- the presenter through fal.ai's queue API

FAL_MODEL_PATH = "/heygen/avatar-6/turbo/image-to-video"
FAL_CLIP = b"\x00\x00\x00\x18ftypmp42 a fal clip"


class _StandInFalQueue(ThreadingHTTPServer):
    """A stand-in for fal.ai's queue: it takes a submission, says IN_QUEUE, IN_PROGRESS and then COMPLETED, answers the
    result with a video address on the same server, and serves that clip. It keeps every request it took."""

    daemon_threads = True

    def __init__(self,
                 final_status: dict | None = None) -> None:
        super().__init__(("127.0.0.1", 0), _FalHandler)
        self.request_list: list[tuple[str, str, dict, bytes]] = []
        self.status_call_count = 0
        self.final_status = final_status or {"status": "COMPLETED"}

    def build_url(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}{FAL_MODEL_PATH}"


class _FalHandler(BaseHTTPRequestHandler):

    def _send_json(self,
                   status: int,
                   body: dict) -> None:
        text = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)

    def _answer(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        self.server.request_list.append((self.command, self.path, dict(self.headers.items()), body))
        base = f"http://127.0.0.1:{self.server.server_address[1]}"
        if self.command == "POST" and self.path == FAL_MODEL_PATH:
            self._send_json(200, {"request_id": "r1", "status_url": f"{base}/heygen/requests/r1/status",
                                  "response_url": f"{base}/heygen/requests/r1", "cancel_url": f"{base}/heygen/requests/r1/cancel"})
        elif self.path == "/heygen/requests/r1/status":
            self.server.status_call_count += 1
            if self.server.status_call_count == 1:
                self._send_json(200, {"status": "IN_QUEUE", "queue_position": 0})
            elif self.server.status_call_count == 2:
                self._send_json(200, {"status": "IN_PROGRESS"})
            else:
                self._send_json(200, self.server.final_status)
        elif self.path == "/heygen/requests/r1":
            self._send_json(200, {"video": {"url": f"{base}/files/clip.mp4"}})
        elif self.path == "/files/clip.mp4":
            self.send_response(200)
            self.send_header("Content-Length", str(len(FAL_CLIP)))
            self.end_headers()
            self.wfile.write(FAL_CLIP)
        else:
            self._send_json(404, {"detail": "no such path"})

    do_GET = _answer
    do_POST = _answer

    def log_message(self,
                    format: str,
                    *args) -> None:
        return


def test_a_clip_is_made_through_fal_with_a_key_the_two_files_as_data_urls_and_the_clip_downloaded_without_the_key():
    face_path, audio_path, cache_dir = _build_presenter_files()
    queue = _StandInFalQueue()
    saved_wait, saved_key = presenter_wire_service.wait_seconds, os.environ.get("MVS_TEST_FAL_KEY")
    waits: list[float] = []
    presenter_wire_service.wait_seconds = waits.append        # no real pause between two status reads
    os.environ["MVS_TEST_FAL_KEY"] = "secret-fal-key"
    providers = _Providers({"presenter": {"urls": [queue.build_url()], "style": "fal", "apiKeyEnv": "MVS_TEST_FAL_KEY"}})
    try:
        with model_server_fakes.serving(queue):
            clip_path = presenter_service.build_scene_clip(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
    finally:
        providers.restore()
        presenter_wire_service.wait_seconds = saved_wait
        del os.environ["MVS_TEST_FAL_KEY"]
        if saved_key is not None:
            os.environ["MVS_TEST_FAL_KEY"] = saved_key
    submit = queue.request_list[0]
    body = json.loads(submit[3])
    harness.check("it submits with POST to the endpoint's own address", (submit[0], submit[1]) == ("POST", FAL_MODEL_PATH),
                  str(submit[:2]))
    harness.check("the key goes as `Authorization: Key <key>`", submit[2].get("Authorization") == "Key secret-fal-key",
                  str(submit[2]))
    harness.check("the body is `image_url` and `audio_url`, each a data URL of the file's bytes",
                  set(body) == {"image_url", "audio_url"} and body["image_url"].startswith("data:image/png;base64,")
                  and body["audio_url"].startswith("data:audio/") and base64.b64decode(body["image_url"].split(",", 1)[1])
                  == face_path.read_bytes() and base64.b64decode(body["audio_url"].split(",", 1)[1]) == audio_path.read_bytes(),
                  str({key: value[:40] for key, value in body.items()}))
    harness.check("the status was read until COMPLETED, then the result, then the clip",
                  [request[1] for request in queue.request_list[1:]] == ["/heygen/requests/r1/status"] * 3
                  + ["/heygen/requests/r1", "/files/clip.mp4"], str([request[1] for request in queue.request_list]))
    harness.check("the program paused between the status reads, twice", len(waits) == 2, str(waits))
    harness.check("the clip is the downloaded file and no `.part` is left",
                  Path(clip_path).read_bytes() == FAL_CLIP and not list(Path(clip_path).parent.glob("*.part")), str(clip_path))
    harness.check("the key is not sent to the address the video is downloaded from",
                  "Authorization" not in queue.request_list[-1][2], str(queue.request_list[-1][2]))


def test_a_fal_request_that_ends_with_an_error_or_without_a_video_is_a_clip_not_made_naming_the_reason():
    face_path, audio_path, cache_dir = _build_presenter_files()
    failing = _StandInFalQueue(final_status={"status": "COMPLETED", "error": "the face was not found"})
    saved_wait = presenter_wire_service.wait_seconds
    presenter_wire_service.wait_seconds = lambda seconds: None
    providers = _Providers({"presenter": {"urls": [failing.build_url()], "style": "fal"}})
    try:
        with model_server_fakes.serving(failing):
            refused = _find_presenter_refusal(lambda: presenter_service.build_scene_clip(
                face_path=face_path, audio_path=audio_path, cache_dir=cache_dir))
    finally:
        providers.restore()
        presenter_wire_service.wait_seconds = saved_wait
    harness.check("the reason fal gave is in the message", refused is not None and "the face was not found" in str(refused),
                  str(refused))
    harness.check("a key-less fal endpoint sends no Authorization header",
                  all("Authorization" not in request[2] for request in failing.request_list), str(failing.request_list[0][2]))
    harness.check("the setting defaults to the OpenAI style", config.Settings().providers.presenter.style == "openai")
    try:
        config.Settings(**{"providers": {"presenter": {"style": "replicate"}}})
        harness.check("a style the program does not know is refused", False, "it was accepted")
    except ValueError as refused_style:
        harness.check("a style the program does not know is refused by its name", "style" in str(refused_style), str(refused_style)[:160])


def _find_presenter_refusal(action):
    try:
        action()
    except presenter_service.PresenterNotMade as refused:
        return refused

    return None
