"""The model server's HTTP side, on the standard library's `ThreadingHTTPServer`: one request per thread, each answered
by the function its method and path name."""

from __future__ import annotations

import functools
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

from model_server import endpoint_replies
from model_server import idle_unloader
from model_server.host_device import HostDeviceSpec
from model_server.host_handles import HostHandles
from model_server.route_reply import RouteReply
from model_server.route_request import RouteRequest
from model_server.video_job_registry import VideoJobRegistry

MODELS_PATH = endpoint_replies.MODELS_PATH
MODELS_PREFIX = MODELS_PATH + "/"                             # the path of one model: `/v1/models/<id>`
SPEECH_PATH = "/v1/audio/speech"
MUSIC_PATH = "/v1/audio/music"                                # a description and a length in, new music as a WAV out
VOICES_PATH = "/v1/voices"                                    # the stock voices and the saved sounds: GET lists, POST saves one
TRANSCRIPTION_PATH = "/v1/audio/transcriptions"
IMAGES_PATH = "/v1/images/generations"
IMAGE_EDITS_PATH = "/v1/images/edits"                         # words and reference pictures in, a new picture out
BACKGROUND_REMOVAL_PATH = "/v1/images/background-removal"     # a picture in, its cut-out with the background clear out
UPSCALE_PATH = "/v1/images/upscale"                           # a photo in, the photo four times as wide and as tall out
POINTS_PATH = "/v1/images/points"                             # a picture and a sentence in, the points it names out
SVG_PATH = "/v1/images/svg"                                   # a picture in, its SVG drawing in named parts out
SEPARATIONS_PATH = "/v1/audio/separations"                    # a song in, one part of it (its voice) as a WAV out
VIDEOS_PATH = "/v1/videos"
VIDEOS_PREFIX = VIDEOS_PATH + "/"                             # a route whose key ends in `/` takes every path under it

RouteFunction = Callable[[RouteRequest], RouteReply]
# the kind of model each run's path uses: a run that names no model counts as a use of every model of its kind in memory
PATH_KIND_DICT = {SPEECH_PATH: "speech", TRANSCRIPTION_PATH: "transcription", IMAGES_PATH: "image", IMAGE_EDITS_PATH: "image",
                  BACKGROUND_REMOVAL_PATH: "background-removal", UPSCALE_PATH: "upscale", POINTS_PATH: "pointing",
                  SVG_PATH: "svg-drawing", MUSIC_PATH: "music", VIDEOS_PATH: "presenter",
                  SEPARATIONS_PATH: "audio-separation"}


def _is_valid_length(header: str | None) -> bool:
    """Say whether a Content-Length header is missing or a whole number of bytes, 0 or more."""

    return header is None or header.strip() == "" or header.strip().isdigit()


def _find_route(route_dict: dict[tuple[str, str], RouteFunction],
                method: str,
                path: str) -> RouteFunction | None:
    """Give me the function of the route whose key is this method and path, or whose key ends in `/` and starts the path."""

    exact = route_dict.get((method, path))
    if exact is not None:
        return exact
    for (route_method, route_path), route in route_dict.items():
        if route_method == method and route_path.endswith("/") and path.startswith(route_path):
            return route

    return None


class ModelRequestHandler(BaseHTTPRequestHandler):
    """Answers one request with the function of its method and path, given what the request carried."""

    def _answer(self,
                method: str) -> None:
        path, _, query = self.path.partition("?")
        route = _find_route(route_dict=self.server.route_dict, method=method, path=path)
        if route is None:
            reply = endpoint_replies.build_error_reply(status=404, error_type="not_found",
                                                       message=f"{method} {path} is not served: see GET {MODELS_PATH}")
        elif not _is_valid_length(self.headers.get("Content-Length")):
            reply = endpoint_replies.build_error_reply(status=400, error_type="invalid_request_error",
                                                       message="Content-Length must be a whole number of bytes, 0 or more")
        else:
            length = int(self.headers.get("Content-Length") or 0)
            request = RouteRequest(path=path, query=query, content_type=self.headers.get("Content-Type") or "",
                                   body=self.rfile.read(length) if length else b"")
            use_clock = self.server.handles.use_clock
            find_used = functools.partial(idle_unloader.find_used_model_list, request=request, method=method,
                                          kind=PATH_KIND_DICT.get(path, ""),
                                          residency_dict=self.server.handles.residency_dict, models_prefix=MODELS_PREFIX)
            running_list = find_used() if method == "POST" else []  # what the model list says runs now, till the answer
            use_clock.start_run(model_id_list=running_list)
            try:
                reply = route(request)
                for model_id in find_used():
                    use_clock.mark_used(model_id=model_id, at=time.time())
            except Exception as failure:  # noqa: BLE001
                # the one place every engine's failure ends: the caller gets the error as an HTTP 500 with its message,
                # never a dropped connection, and the trace goes to the server's own log
                self.server.log(traceback.format_exc())
                reply = endpoint_replies.build_error_reply(status=500, error_type="server_error",
                                                           message=f"{type(failure).__name__}: {failure}")
            finally:
                use_clock.end_run(model_id_list=running_list)
        self.send_response(reply.status)
        self.send_header("Content-Type", reply.content_type)
        self.send_header("Content-Length", str(len(reply.body)))
        self.end_headers()
        self.wfile.write(reply.body)

    def do_GET(self) -> None:
        self._answer(method="GET")

    def do_POST(self) -> None:
        self._answer(method="POST")

    def do_PATCH(self) -> None:
        self._answer(method="PATCH")

    def log_message(self,
                    format: str,
                    *args) -> None:
        self.server.log(f"{self.address_string()} {format % args}")


class ModelServer(ThreadingHTTPServer):
    """The server: bound when it is built, so a request sent before `serve_forever` starts waits to be taken."""

    # a stop waits for every running request: `server_close` joins their threads, so a restart while a picture draws hands
    # the picture back first instead of cutting its connection
    daemon_threads = False
    block_on_close = True

    def __init__(self,
                 address: tuple[str, int],
                 route_dict: dict[tuple[str, str], RouteFunction],
                 model_lock: threading.Lock,
                 handles: HostHandles) -> None:
        super().__init__(server_address=address, RequestHandlerClass=ModelRequestHandler)
        self.route_dict = route_dict
        self.model_lock = model_lock                          # held while a model runs: one model at a time
        self.handles = handles                                # what this machine serves, and when each model was last used
        # where a request's line and a failure's trace go, written at once: a log sent to a file waited in a buffer, so a
        # request's line was not there to read while the server ran
        self.log: Callable[[str], None] = functools.partial(print, flush=True)


def _build_route_dict(handles: HostHandles,
                      device: HostDeviceSpec,
                      model_lock: threading.Lock,
                      registry: VideoJobRegistry | None) -> dict[tuple[str, str], RouteFunction]:
    """Give me the routes of the kinds `handles` serves, and the model list."""

    route_dict: dict[tuple[str, str], RouteFunction] = {
        ("GET", MODELS_PATH): lambda request: endpoint_replies.build_models_reply(handles=handles, device=device,
                                                                                  query=request.query),
        ("GET", MODELS_PREFIX): lambda request: endpoint_replies.build_model_reply(
            handles=handles, device=device, model_id=request.path[len(MODELS_PREFIX):]),
        ("PATCH", MODELS_PREFIX): lambda request: endpoint_replies.build_model_change_reply(
            request=request, model_id=request.path[len(MODELS_PREFIX):], handles=handles, device=device,
            model_lock=model_lock)}
    if handles.speak is not None:
        route_dict[("POST", SPEECH_PATH)] = lambda request: endpoint_replies.build_speech_reply(
            request_body=request.body, speech_engine_name_list=handles.speech_engine_name_list, speak=handles.speak,
            model_lock=model_lock, find_unavailable_reason=handles.find_unavailable_reason)
    if handles.list_voices is not None:
        route_dict[("GET", VOICES_PATH)] = lambda request: endpoint_replies.build_voices_reply(list_voices=handles.list_voices)
    if handles.save_voice is not None:
        route_dict[("POST", VOICES_PATH)] = functools.partial(
            endpoint_replies.build_voice_save_reply, save_voice=handles.save_voice, describe_voice=handles.describe_voice,
            describing_model_name=handles.voice_describing_model_name,
            missing_model_name_list=handles.missing_model_name_list, model_lock=model_lock)
    if handles.transcribe is not None:
        route_dict[("POST", TRANSCRIPTION_PATH)] = functools.partial(
            endpoint_replies.build_transcription_reply, transcribe=handles.transcribe,
            transcribe_words=handles.transcribe_words, model_lock=model_lock)
    if handles.draw_picture is not None:
        route_dict[("POST", IMAGES_PATH)] = lambda request: endpoint_replies.build_images_reply(
            request_body=request.body, picture_model_name_list=handles.picture_model_name_list,
            missing_model_name_list=handles.missing_model_name_list, draw_picture=handles.draw_picture,
            model_lock=model_lock, find_unavailable_reason=handles.find_unavailable_reason)
        route_dict[("POST", IMAGE_EDITS_PATH)] = functools.partial(
            endpoint_replies.build_image_edits_reply, picture_model_name_list=handles.picture_model_name_list,
            reference_model_name_list=handles.reference_model_name_list,
            missing_model_name_list=handles.missing_model_name_list, draw_picture=handles.draw_picture,
            model_lock=model_lock, find_unavailable_reason=handles.find_unavailable_reason)
    if handles.remove_background is not None:
        route_dict[("POST", BACKGROUND_REMOVAL_PATH)] = functools.partial(
            endpoint_replies.build_background_removal_reply, model_name=handles.background_removal_model_name,
            missing_model_name_list=handles.missing_model_name_list, remove_background=handles.remove_background,
            model_lock=model_lock)
    if handles.upscale is not None:
        route_dict[("POST", UPSCALE_PATH)] = functools.partial(
            endpoint_replies.build_upscale_reply, model_name=handles.upscale_model_name,
            missing_model_name_list=handles.missing_model_name_list, upscale=handles.upscale, model_lock=model_lock)
    if handles.find_points is not None:
        route_dict[("POST", POINTS_PATH)] = functools.partial(
            endpoint_replies.build_points_reply, model_name=handles.pointing_model_name,
            missing_model_name_list=handles.missing_model_name_list, find_points=handles.find_points,
            model_lock=model_lock)
    if handles.draw_svg is not None:
        route_dict[("POST", SVG_PATH)] = functools.partial(
            endpoint_replies.build_svg_reply, model_name=handles.svg_drawing_model_name,
            missing_model_name_list=handles.missing_model_name_list, draw_svg=handles.draw_svg, model_lock=model_lock)
    if handles.make_music is not None:
        route_dict[("POST", MUSIC_PATH)] = functools.partial(endpoint_replies.build_music_reply, handles=handles,
                                                             model_lock=model_lock)
    if handles.split_voice is not None:
        route_dict[("POST", SEPARATIONS_PATH)] = functools.partial(
            endpoint_replies.build_voice_split_reply, model_name=handles.audio_separation_model_name,
            missing_model_name_list=handles.missing_model_name_list, split_voice=handles.split_voice, model_lock=model_lock,
            find_unavailable_reason=handles.find_unavailable_reason)
    if registry is not None:
        route_dict[("POST", VIDEOS_PATH)] = functools.partial(endpoint_replies.build_video_create_reply, registry=registry,
                                                              handles=handles)
        route_dict[("GET", VIDEOS_PREFIX)] = functools.partial(endpoint_replies.build_video_reply, registry=registry)

    return route_dict


def build_model_server(host: str,
                       port: int,
                       handles: HostHandles,
                       device: HostDeviceSpec) -> ModelServer:
    """Give me the server bound to `host` and `port` (0: a free port, read from `server_address`) that serves the kinds
    of model `handles` has a function for, one model at a time."""

    model_lock = threading.Lock()
    has_video_jobs = handles.make_clip is not None or handles.make_video is not None
    registry = (VideoJobRegistry(make_clip=handles.make_clip, model_lock=model_lock, make_video=handles.make_video)
                if has_video_jobs else None)
    route_dict = _build_route_dict(handles=handles, device=device, model_lock=model_lock, registry=registry)
    server = ModelServer(address=(host, port), route_dict=route_dict, model_lock=model_lock, handles=handles)
    if registry is not None:
        registry.log = lambda line: server.log(line)          # a failed job's trace goes where the server's own do

    return server
