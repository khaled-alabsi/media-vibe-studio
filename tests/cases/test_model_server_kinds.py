"""Transcription, pictures, cut-outs and the presenter's clips through a model server: each client sends its request to
`providers.<kind>.url` (the presenter: `providers.presenter.urls`, tried in order), and `mvs serve-models` answers it over
the program's own functions. Every model here is a stand-in: no model is loaded and the cut-out model is never read."""

from __future__ import annotations

import base64
import io
import json
import sys
import tempfile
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
from model_server.host_device import HostDevice
from model_server.host_handles import HostHandles
from model_server.multipart_form import MultipartFormRefusedError
from model_server.multipart_form import read_multipart_form
from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import MachineStateSnapshot
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from models.picture_request import PictureRequest
from models.picture_request_errors import PictureRequestRefusedError
from services import image_cutout_service
from services import image_generation_service
from services import image_wire_service
from services import model_endpoint_client
from services import presenter_service
from services import presenter_wire_service
from services import transcription_wire_service

# the studio's voice-to-text sits in `studio/server/`, beside the program
sys.path.append(str(config.PLAYBOOK_ROOT / "studio" / "server"))

import transcription_service  # noqa: E402
from studio_errors import StudioHostError  # noqa: E402
from studio_errors import StudioRequestError  # noqa: E402

CPU = HostDevice("cpu", "cpu")
NOT_INSTALLED = Path(tempfile.gettempdir()) / "mvs-no-such-cutout-model" / "silueta.onnx"   # the real model is never read
WEBM_START = b"\x1a\x45\xdf\xa3"


class _Providers:
    """The provider settings a test replaces, put back by `restore`. No machine of `image.hosts` or `presenter.hosts` is
    named while it holds, so a way that falls back to another machine of the network reaches none."""

    def __init__(self,
                 provider_dict: dict) -> None:
        self.saved_providers = config.settings.providers
        self.saved_image_hosts = config.settings.image.hosts
        self.saved_presenter_hosts = config.settings.presenter.hosts
        config.settings.providers = config.Settings(**{"providers": provider_dict}).providers
        config.settings.image.hosts = []
        config.settings.presenter.hosts = []

    def restore(self) -> None:
        config.settings.providers = self.saved_providers
        config.settings.image.hosts = self.saved_image_hosts
        config.settings.presenter.hosts = self.saved_presenter_hosts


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
                          cut_out=_StandInCutter(), cutout_model_name=image_wire_service.CUTOUT_MODEL,
                          make_clip=_StandInClipMaker(), presenter_model_name=presenter_wire_service.PRESENTER_MODEL)
    listed = json.loads(endpoint_replies.build_models_reply(handles=handles, device=CPU).body)["data"]
    harness.check("the transcriber, cut-out and presenter are listed under the names their clients ask for",
                  {(item["id"], item["kind"]) for item in listed}
                  == {("whisper-small", "transcription"), ("silueta", "cutout"), ("flashhead", "presenter")}, str(listed))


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


def test_with_no_transcription_url_the_recording_is_written_down_on_this_machine():
    local_call_list: list[tuple[bytes, str]] = []
    saved = transcription_service.transcribe_audio_here
    transcription_service.transcribe_audio_here = lambda audio_bytes, language: local_call_list.append(
        (audio_bytes, language)) or "local words"
    providers = _Providers({})
    try:
        words = transcription_service.transcribe_audio(audio_bytes=WEBM_START + b"xx", language="en")
    finally:
        transcription_service.transcribe_audio_here = saved
        providers.restore()
    harness.check("the local way answered with the recording and the language", words == "local words"
                  and local_call_list == [(WEBM_START + b"xx", "en")], str(local_call_list))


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

        return Image.new("RGB", (request.side_px or 64, request.side_px or 64), (104, 195, 107))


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
                  (request.side_px, request.steps, request.guidance) == (scene_spec.side_px, scene_spec.steps,
                                                                           scene_spec.guidance), str(request))
    harness.check("the picture is a file and the same words asked twice are one drawing",
                  Path(made.path).is_file() and made.path == again.path and len(first_painter.request_list) == 2,
                  str(len(first_painter.request_list)))
    harness.check("other words are another file and another drawing", other_words.path != made.path, other_words.path)
    harness.check("the same words on another URL are another file and are drawn again",
                  other_url.path != made.path and len(second_painter.request_list) == 1, other_url.path)


def test_the_picture_body_is_written_and_read_by_one_pair_of_functions_and_a_bad_body_is_refused_by_field():
    request = PictureRequest(model="klein", prompt="a red ball", side_px=512, seed=3, steps=4, guidance=1.5)
    body = image_wire_service.build_picture_request_body(request=request)
    harness.check("what one side writes the other reads back whole",
                  image_wire_service.read_picture_request_body(body=json.loads(json.dumps(body))) == request, str(body))
    bare = image_wire_service.read_picture_request_body(body={"model": "klein", "prompt": "a ball"})
    harness.check("a body with only a model and words has no size, seed, steps or guidance of its own",
                  (bare.side_px, bare.seed, bare.steps, bare.guidance) == (None, None, None, None), str(bare))
    for name, broken, field in (("no words", {**body, "prompt": ""}, "prompt"), ("no model", {**body, "model": None}, "model"),
                                ("a text seed", {**body, "seed": "seven"}, "seed"),
                                ("a text guidance", {**body, "guidance": "high"}, "guidance"),
                                ("a size with a letter", {**body, "size": "big"}, "size")):
        try:
            image_wire_service.read_picture_request_body(body=broken)
            harness.check(f"{name} is refused", False, "it was read")
        except PictureRequestRefusedError as refused:
            harness.check(f"{name} is refused by the field {field!r}", field in str(refused), str(refused))
    fields = image_wire_service.build_cutout_fields(model="silueta", is_cropped=False)
    harness.check("the cut-out fields say whether the subject is cropped, and that reads back",
                  fields["crop"] == "false" and not image_wire_service.read_is_cropped(field_dict=fields)
                  and image_wire_service.read_is_cropped(field_dict={}), str(fields))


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
                                           ("a size that is not square", {**good, "size": "128x64"}, 400, "size")):
            refused = _find_refusal(lambda: model_endpoint_client.send_json(endpoint=endpoint, path="images/generations",
                                                                            body=body))
            harness.check(f"{name} is HTTP {status} naming {wanted!r}", refused is not None and refused.status == status
                          and wanted in str(refused), str(refused))
    item = answer["data"][0]
    picture = Image.open(io.BytesIO(base64.b64decode(item["b64_json"])))
    harness.check("a good request is drawn once, with its seed and size, and answers the picture as base64",
                  [(r.model, r.seed, r.side_px) for r in painter.request_list] == [("klein", 5, 128)]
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


class _StandInCutter:
    """Finds the red thing in a photo: the photo with only that alpha, cropped to it when asked; None when there is none."""

    def __init__(self) -> None:
        self.cropped_list: list[bool] = []

    def __call__(self,
                 image: Image.Image,
                 is_cropped: bool) -> Image.Image | None:
        self.cropped_list.append(is_cropped)
        pixels = np.asarray(image.convert("RGB"))
        is_red = (pixels[:, :, 0] > 200) & (pixels[:, :, 1] < 60)
        if not is_red.any():
            return None
        cutout = image.convert("RGBA")
        cutout.putalpha(Image.fromarray((is_red * 255).astype(np.uint8)))
        if not is_cropped:
            return cutout
        rows, columns = np.nonzero(is_red)

        return cutout.crop((int(columns.min()), int(rows.min()), int(columns.max()) + 1, int(rows.max()) + 1))


def _build_photo(has_subject: bool) -> Image.Image:
    photo = Image.new("RGB", (80, 60), (120, 120, 120))
    if has_subject:
        photo.paste((255, 0, 0), (20, 10, 50, 40))

    return photo


def test_a_photo_is_cut_out_by_the_cutout_url_cropped_and_kept_beside_it():
    # Defect: the cut-out ran the model on this machine only, so a container without it kept every photo whole. Fix: with
    # `providers.cutout.url` set, the photo goes to that server and the cut-out it answers is kept beside the photo.
    cutter = _StandInCutter()
    server = _build_server(HostHandles(cut_out=cutter))
    folder = Path(tempfile.mkdtemp())
    photo_path, empty_path = folder / "subject.png", folder / "nothing.png"
    _build_photo(has_subject=True).save(photo_path)
    _build_photo(has_subject=False).save(empty_path)
    seams = _PictureSeams()
    providers = _Providers({"cutout": {"url": _build_url(server)}})
    try:
        with model_server_fakes.serving(server):
            is_available = image_cutout_service.is_available()
            cut_path = image_cutout_service.build_cutout(str(photo_path))
            empty_result = image_cutout_service.build_cutout(str(empty_path))
            mask = image_cutout_service.find_subject_mask(_build_photo(has_subject=True))
            no_mask = image_cutout_service.find_subject_mask(_build_photo(has_subject=False))
    finally:
        providers.restore()
        seams.restore()
    harness.check("a cut-out is available with the URL set and the model not installed", is_available, str(is_available))
    harness.check("the cut-out is the subject's box, with the subject opaque",
                  cut_path is not None and Image.open(cut_path).size == (30, 30)
                  and Image.open(cut_path).getpixel((5, 5))[3] == 255, str(cut_path))
    harness.check("a photo with no subject gives None and writes no file", empty_result is None
                  and not (folder / "nothing-cut.png").exists(), str(empty_result))
    harness.check("the mask is True on the subject only, at the photo's size",
                  mask is not None and mask.shape == (60, 80) and bool(mask[20, 30]) and not mask[0, 0], str(mask))
    harness.check("a photo with no subject has no mask", no_mask is None, str(no_mask))
    harness.check("the cut-out asked for the crop and the mask asked for the whole photo",
                  cutter.cropped_list == [True, True, False, False], str(cutter.cropped_list))


def test_a_cutout_request_is_a_multipart_edit_with_the_photo_as_image_and_a_failing_server_is_not_hidden():
    stand_in = model_server_fakes.build_json_server(status=500, answer={"error": {"message": "out of memory"}})
    folder = Path(tempfile.mkdtemp())
    photo_path = folder / "subject.png"
    _build_photo(has_subject=True).save(photo_path)
    providers = _Providers({"cutout": {"url": stand_in.build_url(), "model": "my-cutout"}})
    try:
        with model_server_fakes.serving(stand_in):
            refused = _find_refusal(lambda: image_cutout_service.build_cutout(str(photo_path)))
    finally:
        providers.restore()
    request = stand_in.request_list[0]
    form = read_multipart_form(content_type=request.header_dict["Content-Type"], body=request.body)
    harness.check("it is POST /v1/images/edits", (request.method, request.path) == ("POST", "/v1/images/edits"),
                  str((request.method, request.path)))
    harness.check("the fields are the provider's model name, a transparent background, base64 and the crop",
                  form.field_dict == {"model": "my-cutout", "background": "transparent", "response_format": "b64_json",
                                      "crop": "true"}, str(form.field_dict))
    harness.check("the photo is the `image` part, a PNG of the same size",
                  Image.open(io.BytesIO(form.file_dict["image"].content)).size == (80, 60), str(form.file_dict.keys()))
    harness.check("a failing server raises its reason and no cut-out is kept", refused is not None
                  and "out of memory" in str(refused) and not (folder / "subject-cut.png").exists(), str(refused))


def test_with_no_cutout_url_and_no_model_here_a_photo_has_no_cutout_and_is_not_opened():
    seams = _PictureSeams()
    providers = _Providers({})
    try:
        is_available = image_cutout_service.is_available()
        result = image_cutout_service.build_cutout(str(Path(tempfile.gettempdir()) / "mvs-no-such-photo.png"))
    finally:
        providers.restore()
        seams.restore()
    harness.check("nothing is available", not is_available, str(is_available))
    harness.check("the photo is not even opened", result is None, str(result))


def test_the_server_refuses_a_cutout_request_with_no_picture_and_says_422_for_a_photo_with_no_subject():
    server = _build_server(HostHandles(cut_out=_StandInCutter()))
    with model_server_fakes.serving(server):
        endpoint = _build_endpoint(server)
        no_image = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="images/edits", field_dict={"model": "silueta"}, file_dict={}))
        not_a_picture = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="images/edits", field_dict={"model": "silueta"},
            file_dict={"image": MultipartFileSpec(file_name="x.png", content=b"not a picture", media_type="image/png")}))
        no_subject = _find_refusal(lambda: model_endpoint_client.send_multipart(
            endpoint=endpoint, path="images/edits", field_dict={"model": "silueta", "crop": "true"},
            file_dict={"image": MultipartFileSpec(file_name="x.png", content=_build_png(_build_photo(has_subject=False)),
                                                  media_type="image/png")}))
    harness.check("no `image` part is HTTP 400", no_image is not None and no_image.status == 400, str(no_image))
    harness.check("bytes that are no picture are HTTP 400", not_a_picture is not None and not_a_picture.status == 400,
                  str(not_a_picture))
    harness.check("a photo with no subject is HTTP 422", no_subject is not None and no_subject.status == 422, str(no_subject))


# ---------------------------------------------------------------- step 8: presenter


class _StandInClipMaker:
    """Writes a clip that holds the face's and the voice's bytes; keeps each call and whether a model lock was free."""

    def __init__(self,
                 failure: str = "") -> None:
        self.failure = failure
        self.call_list: list[tuple[str, str]] = []

    def __call__(self,
                 face_path: Path,
                 audio_path: Path,
                 clip_path: Path) -> None:
        self.call_list.append((face_path.name, audio_path.name))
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
    server = _build_server(HostHandles(make_clip=maker))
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
    failing = _build_server(HostHandles(make_clip=_StandInClipMaker(failure="no GPU memory")))
    silent = _build_server(HostHandles(make_clip=_StandInClipMaker(failure="no clip")))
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


def test_with_no_presenter_url_the_clip_is_made_on_this_machine_as_before():
    face_path, audio_path, cache_dir = _build_presenter_files()
    maker = _StandInClipMaker()
    previous_maker = presenter_service.set_clip_maker(maker)
    # this machine has memory to spare and no machine of `presenter.hosts` or `image.hosts` is named: the test reaches none
    previous_reader = image_generation_service.read_machine_state
    image_generation_service.read_machine_state = lambda: MachineStateSnapshot(
        is_language_model_loaded=False, unused_memory_gb=64.0, installed_model_names=frozenset())
    providers = _Providers({})
    try:
        clip_path = presenter_service.build_scene_clip(face_path=face_path, audio_path=audio_path, cache_dir=cache_dir)
    finally:
        providers.restore()
        image_generation_service.read_machine_state = previous_reader
        presenter_service.set_clip_maker(previous_maker)
    harness.check("the maker on this machine made it", maker.call_list == [("face.png", "voice.wav")] and clip_path.is_file(),
                  str(maker.call_list))


def test_the_video_job_is_made_while_the_model_lock_is_held_and_its_clip_is_fetched_once():
    lock_state_list: list[bool] = []

    class _LockedMaker(_StandInClipMaker):
        def __call__(self,
                     face_path: Path,
                     audio_path: Path,
                     clip_path: Path) -> None:
            lock_state_list.append(model_lock.locked())
            super().__call__(face_path, audio_path, clip_path)

    maker = _LockedMaker()
    server = _build_server(HostHandles(make_clip=maker))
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
            endpoint=endpoint, path="images/edits", field_dict={}, file_dict={}))
    harness.check("the list names each served model by its kind",
                  [(model["id"], model["kind"]) for model in listed["data"]]
                  == [("kokoro", "speech"), ("whisper-small", "transcription"), ("klein", "image")], str(listed))
    harness.check("a kind with no function has no route", no_videos is not None and no_videos.status == 404
                  and no_edits is not None and no_edits.status == 404, str((no_videos, no_edits)))


def test_every_kind_the_serve_models_command_serves_is_listed_with_its_model():
    handles = serve_models_command.build_host_handles(device=CPU)
    harness.check("the command serves voices, voice-to-text, pictures, cut-outs and clips",
                  handles.speak is not None and handles.transcribe is not None and handles.draw_picture is not None
                  and handles.cut_out is not None and handles.make_clip is not None, str(handles)[:200])
    harness.check("the cut-out and the clip are the program's functions that run on this machine",
                  handles.cut_out is image_cutout_service.synthesize_cutout
                  and handles.make_clip is presenter_service.make_clip_here, str(handles.cut_out))
    harness.check("the picture models it lists are image models of the program",
                  set(handles.picture_model_name_list) <= {spec.name for spec in image_generation_service.MODEL_LIST},
                  str(handles.picture_model_name_list))
