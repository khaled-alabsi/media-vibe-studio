"""The video models, the voice split and the singer's mask through the model server, each with a stand-in for its model: a
client sends the request of the known providers (OpenAI's `/v1/videos` job for a shot, a multipart song for the split, the
background remover's `output=mask`) to `providers.<kind>.url`, and `mvs serve-models` answers over the program's own functions.
No model is loaded and nothing is downloaded."""

from __future__ import annotations

import base64
import io
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image
from PIL import ImageDraw

from support import harness
from support import model_server_fakes

from cases import test_model_server_kinds as kinds
from cli import serve_models_command
from model_server.host_handles import HostHandles
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from models.video_shot_request import VideoShotRequest
from services import model_endpoint_client
from services import video_generation_service
from services import video_generation_wire_service
from services import voice_split_service
from services import voice_split_wire_service

VACE = video_generation_service.VACE_MODEL.name
TEXT_TO_VIDEO = video_generation_service.WAN_TEXT_TO_VIDEO_MODEL.name
DEMUCS = voice_split_service.DEMUCS_MODEL.name


class _StandInShotMaker:
    """Writes a clip that holds the shot's words and its reference picture's bytes; keeps each shot and whether a model lock was
    free."""

    def __init__(self) -> None:
        self.shot_list: list[VideoShotRequest] = []
        self.lock_state_list: list[bool] = []
        self.model_lock = None

    def __call__(self,
                 shot: VideoShotRequest,
                 clip_path: Path) -> None:
        self.lock_state_list.append(self.model_lock.locked())
        reference = shot.reference_path.read_bytes() if shot.reference_path is not None else b"-"
        self.shot_list.append(shot)
        clip_path.write_bytes(f"SHOT:{shot.prompt}|".encode() + reference)


def _build_video_server(maker: _StandInShotMaker,
                        unavailable: dict[str, str] | None = None,
                        missing: list[str] | None = None):
    handles = HostHandles(video_model_name_list=[VACE, TEXT_TO_VIDEO], make_video=maker,
                          missing_model_name_list=missing or [],
                          find_unavailable_reason=lambda model: (unavailable or {}).get(model))
    server = kinds._build_server(handles)
    maker.model_lock = server.model_lock

    return server


def _send_shot(endpoint, field_dict: dict[str, str], reference: bytes | None = None) -> dict:
    file_dict = {} if reference is None else {
        "input_reference": MultipartFileSpec(file_name="singer.png", content=reference, media_type="image/png")}

    return model_endpoint_client.send_multipart(endpoint=endpoint, path="videos", field_dict=field_dict, file_dict=file_dict)


def test_a_video_shot_is_a_job_that_answers_at_once_and_ends_in_the_models_clip_made_from_the_words_and_the_picture():
    maker = _StandInShotMaker()
    server = _build_video_server(maker=maker)
    with model_server_fakes.serving(server):
        endpoint = kinds._build_endpoint(server)
        created = _send_shot(endpoint=endpoint, reference=b"PICTURE",
                             field_dict={"model": VACE, "prompt": "She sings at a bar.", "seconds": "3", "size": "480x832",
                                         "seed": "21", "negative_prompt": "blurry"})
        finished = model_endpoint_client.get_json(endpoint=endpoint, path=f"videos/{created['id']}?wait=1")
        clip = model_endpoint_client.get_bytes(endpoint=endpoint, path=f"videos/{created['id']}/content")
        second_fetch = kinds._find_refusal(
            lambda: model_endpoint_client.get_bytes(endpoint=endpoint, path=f"videos/{created['id']}/content"))
    harness.check("the job answered at once with an id, the model, its length and its size",
                  created["object"] == "video" and created["model"] == VACE and created["seconds"] == "3"
                  and created["size"] == "480x832" and finished["status"] == "completed", str((created, finished)))
    harness.check("the clip is the model's file, made from the words and the picture's exact bytes",
                  clip == b"SHOT:She sings at a bar.|PICTURE", str(clip))
    shot = maker.shot_list[0]
    harness.check("the model got the whole request: seconds, size, seed, negative prompt",
                  (shot.seconds, shot.width, shot.height, shot.seed, shot.negative_prompt, shot.model_path)
                  == (3.0, 480, 832, 21, "blurry", None), str(shot))
    harness.check("the model ran with the lock held", maker.lock_state_list == [True], str(maker.lock_state_list))
    harness.check("a clip is fetched once", second_fetch is not None and second_fetch.status == 404, str(second_fetch))


def test_a_shot_that_names_a_file_of_weights_passes_it_to_the_model_and_a_path_that_is_not_there_is_refused():
    maker = _StandInShotMaker()
    server = _build_video_server(maker=maker, missing=[TEXT_TO_VIDEO])
    weights_path = Path(tempfile.mkdtemp()) / "wan2.1_text2video_1.3B_mbf16.safetensors"
    weights_path.write_bytes(b"W")
    with model_server_fakes.serving(server):
        endpoint = kinds._build_endpoint(server)
        created = _send_shot(endpoint=endpoint, field_dict={"model": TEXT_TO_VIDEO, "prompt": "A street.",
                                                            "model_path": str(weights_path)})
        model_endpoint_client.get_json(endpoint=endpoint, path=f"videos/{created['id']}?wait=1")
        refused = kinds._find_refusal(lambda: _send_shot(endpoint=endpoint, field_dict={
            "model": TEXT_TO_VIDEO, "prompt": "A street.", "model_path": str(weights_path.parent / "nothing.safetensors")}))
        not_installed = kinds._find_refusal(lambda: _send_shot(endpoint=endpoint, field_dict={
            "model": TEXT_TO_VIDEO, "prompt": "A street."}))
    harness.check("the model got the path the request named, and a model the setup has not installed ran on it",
                  maker.shot_list[0].model_path == weights_path, str(maker.shot_list))
    harness.check("a path with nothing in it is HTTP 400 naming it", refused is not None and refused.status == 400
                  and "nothing.safetensors" in str(refused), str(refused))
    harness.check("the same model with no path is HTTP 503 and names the setup command",
                  not_installed is not None and not_installed.status == 503 and "mvs setup-model-server" in str(not_installed),
                  str(not_installed))


def test_a_shot_request_that_is_wrong_is_refused_by_name_and_starts_no_job():
    maker = _StandInShotMaker()
    server = _build_video_server(maker=maker, unavailable={TEXT_TO_VIDEO: "Wan2GP is not set up"})
    with model_server_fakes.serving(server):
        endpoint = kinds._build_endpoint(server)
        case_list = (("no words", {"model": VACE}, None, 400, "`prompt`"),
                     ("a length the model does not make", {"model": VACE, "prompt": "x", "seconds": "9"}, None, 400, "at most 5"),
                     ("a length that is no number", {"model": VACE, "prompt": "x", "seconds": "long"}, None, 400, "`seconds`"),
                     ("a size it does not make", {"model": VACE, "prompt": "x", "size": "485x832"}, None, 400, "multiple of 16"),
                     ("a picture for a model that takes none", {"model": TEXT_TO_VIDEO, "prompt": "x"}, b"P", 400,
                      "takes no reference picture"),
                     ("a model this machine cannot run", {"model": TEXT_TO_VIDEO, "prompt": "x"}, None, 503, "Wan2GP is not set up"),
                     ("a model the server does not know", {"model": "hunyuan", "prompt": "x"}, None, 404, "'hunyuan'"))
        for name, field_dict, reference, status, wanted in case_list:
            refused = kinds._find_refusal(lambda: _send_shot(endpoint=endpoint, field_dict=field_dict, reference=reference))
            harness.check(f"{name} is HTTP {status} saying {wanted!r}", refused is not None and refused.status == status
                          and wanted in str(refused), str(refused))
    harness.check("no refused request started a job", maker.shot_list == [], str(maker.shot_list))


def test_a_presenter_clip_and_a_video_shot_share_the_videos_route_and_the_presenters_prompt_reaches_its_model():
    clip_maker = kinds._StandInClipMaker()
    shot_maker = _StandInShotMaker()
    handles = HostHandles(make_clip=clip_maker, presenter_model_name_list=["flashhead", "vidu-s3-avatar"],
                          video_model_name_list=[VACE], make_video=shot_maker)
    server = kinds._build_server(handles)
    shot_maker.model_lock = server.model_lock
    face = MultipartFileSpec(file_name="face.png", content=b"F", media_type="image/png")
    voice = MultipartFileSpec(file_name="voice.wav", content=b"V", media_type="audio/wav")
    with model_server_fakes.serving(server):
        endpoint = kinds._build_endpoint(server)
        created = model_endpoint_client.send_multipart(
            endpoint=endpoint, path="videos", field_dict={"model": "vidu-s3-avatar", "prompt": "She sings."},
            file_dict={"input_reference": face, "audio": voice})
        model_endpoint_client.get_json(endpoint=endpoint, path=f"videos/{created['id']}?wait=1")
        default = model_endpoint_client.send_multipart(endpoint=endpoint, path="videos", field_dict={},
                                                       file_dict={"input_reference": face, "audio": voice})
        model_endpoint_client.get_json(endpoint=endpoint, path=f"videos/{default['id']}?wait=1")
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
    harness.check("the presenter model got the words the request gave, and a request with none gets an empty prompt",
                  clip_maker.prompt_list == ["She sings.", ""] and clip_maker.model_list == ["vidu-s3-avatar", "flashhead"],
                  str((clip_maker.prompt_list, clip_maker.model_list)))
    harness.check("a presenter's job names no length and no size", "seconds" not in created and "size" not in created, str(created))
    harness.check("the models list names the presenters as presenters and the shot model as video",
                  {(item["id"], item["kind"]) for item in listed["data"]}
                  == {("flashhead", "presenter"), ("vidu-s3-avatar", "presenter"), (VACE, "video")}, str(listed))


def test_the_client_asks_providers_video_url_for_a_shot_and_writes_the_clip_and_says_so_when_no_server_is_named():
    maker = _StandInShotMaker()
    server = _build_video_server(maker=maker)
    picture_path = Path(tempfile.mkdtemp()) / "singer.png"
    picture_path.write_bytes(b"PICTURE")
    clip_path = Path(tempfile.mkdtemp()) / "shot.mp4"
    shot = VideoShotRequest(model=VACE, prompt="She walks.", negative_prompt="", seconds=5.0, width=480, height=832, seed=7,
                            reference_path=picture_path)
    providers = kinds._Providers({"video": {"url": kinds._build_url(server)}})
    try:
        with model_server_fakes.serving(server):
            video_generation_wire_service.make_shot(shot=shot, clip_path=clip_path)
    finally:
        providers.restore()
    harness.check("the clip is the model's, made from the words and the picture", clip_path.read_bytes() == b"SHOT:She walks.|PICTURE",
                  str(clip_path.read_bytes()))
    harness.check("the request carried the model, the length and the size", (maker.shot_list[0].seconds, maker.shot_list[0].width,
                                                                              maker.shot_list[0].height) == (5.0, 480, 832),
                  str(maker.shot_list))
    providers = kinds._Providers({})
    try:
        try:
            video_generation_wire_service.make_shot(shot=shot, clip_path=clip_path)
            harness.check("no server named raises", False, "a clip was made")
        except ModelEndpointError as refused:
            harness.check("the refusal names the setting", "providers.video.url" in str(refused), str(refused))
    finally:
        providers.restore()


def _build_song_bytes() -> bytes:
    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=model_server_fakes.build_tone(seconds=0.3), samplerate=model_server_fakes.SAMPLE_RATE,
                    format="WAV", subtype="PCM_16")

    return buffer.getvalue()


class _StandInSplitter:
    """Gives back the part's name and the song's size as the part's WAV; refuses a part Demucs does not give."""

    def __init__(self) -> None:
        self.call_list: list[tuple[int, str]] = []

    def __call__(self,
                 song_bytes: bytes,
                 stem: str) -> bytes:
        if stem not in voice_split_service.STEM_LIST:
            raise ValueError(f"no part {stem!r}: the parts are {list(voice_split_service.STEM_LIST)}")
        self.call_list.append((len(song_bytes), stem))

        return _build_song_bytes()


def _send_song(endpoint, field_dict: dict[str, str], song: bytes | None):
    file_dict = {} if song is None else {"file": MultipartFileSpec(file_name="song.wav", content=song, media_type="audio/wav")}

    return model_endpoint_client.send_multipart_for_bytes(endpoint=endpoint, path="audio/separations", field_dict=field_dict,
                                                          file_dict=file_dict)


def test_a_song_sent_to_the_separations_route_comes_back_as_the_wav_of_its_voice_and_a_wrong_request_is_refused_by_name():
    splitter = _StandInSplitter()
    song = _build_song_bytes()
    handles = HostHandles(audio_separation_model_name=DEMUCS, split_voice=splitter,
                          find_unavailable_reason=lambda model: "Demucs is not set up" if model == "other-splitter" else None)
    server = kinds._build_server(handles)
    with model_server_fakes.serving(server):
        endpoint = kinds._build_endpoint(server)
        voice = _send_song(endpoint=endpoint, field_dict={}, song=song)
        drums = _send_song(endpoint=endpoint, field_dict={"model": DEMUCS, "stem": "drums"}, song=song)
        listed = model_endpoint_client.get_json(endpoint=endpoint, path="models")
        no_song = kinds._find_refusal(lambda: _send_song(endpoint=endpoint, field_dict={"model": DEMUCS}, song=None))
        bad_part = kinds._find_refusal(lambda: _send_song(endpoint=endpoint, field_dict={"stem": "guitar"}, song=song))
        unknown = kinds._find_refusal(lambda: _send_song(endpoint=endpoint, field_dict={"model": "spleeter"}, song=song))
    harness.check("the answer is a WAV, and a request naming no part gets the voice",
                  voice[:4] == b"RIFF" and drums[:4] == b"RIFF" and splitter.call_list == [(len(song), "vocals"), (len(song), "drums")],
                  str(splitter.call_list))
    harness.check("the models list names the splitter as audio-separation",
                  {"id": DEMUCS, "kind": "audio-separation"} in [{"id": item["id"], "kind": item["kind"]} for item in listed["data"]],
                  str(listed))
    harness.check("a form with no song is HTTP 400 naming the part", no_song is not None and no_song.status == 400
                  and "'file'" in str(no_song), str(no_song))
    harness.check("a part Demucs does not give is HTTP 400 naming it", bad_part is not None and bad_part.status == 400
                  and "'guitar'" in str(bad_part), str(bad_part))
    harness.check("an unknown model is HTTP 404", unknown is not None and unknown.status == 404 and "'spleeter'" in str(unknown),
                  str(unknown))


def test_the_separations_route_says_not_installed_and_not_available_in_the_one_error_shape_and_is_absent_without_a_splitter():
    handles = HostHandles(audio_separation_model_name=DEMUCS, split_voice=_StandInSplitter(), missing_model_name_list=[DEMUCS])
    unavailable_handles = HostHandles(audio_separation_model_name=DEMUCS, split_voice=_StandInSplitter(),
                                      find_unavailable_reason=lambda model: "Demucs is not set up: name its Python")
    song = _build_song_bytes()
    results = []
    for server in (kinds._build_server(handles), kinds._build_server(unavailable_handles), kinds._build_server(HostHandles())):
        with model_server_fakes.serving(server):
            results.append(kinds._find_refusal(lambda: _send_song(endpoint=kinds._build_endpoint(server), field_dict={}, song=song)))
    harness.check("a splitter the setup has not installed is HTTP 503 and names the setup command",
                  results[0] is not None and results[0].status == 503 and "mvs setup-model-server" in str(results[0]), str(results[0]))
    harness.check("a splitter this machine cannot run is HTTP 503 with the reason",
                  results[1] is not None and results[1].status == 503 and "name its Python" in str(results[1]), str(results[1]))
    harness.check("a server with no splitter has no route: HTTP 404", results[2] is not None and results[2].status == 404,
                  str(results[2]))


def test_the_voice_split_client_writes_the_part_the_server_sends_and_says_so_when_no_server_is_named():
    splitter = _StandInSplitter()
    server = kinds._build_server(HostHandles(audio_separation_model_name=DEMUCS, split_voice=splitter))
    folder = Path(tempfile.mkdtemp())
    song_path = folder / "song.wav"
    song_path.write_bytes(_build_song_bytes())
    providers = kinds._Providers({"voice_split": {"url": kinds._build_url(server)}})
    try:
        with model_server_fakes.serving(server):
            voice_split_wire_service.split_voice(song_path=song_path, part_path=folder / "out" / "voice.wav")
    finally:
        providers.restore()
    voice, rate = soundfile.read(folder / "out" / "voice.wav")
    harness.check("the voice is a WAV of the rate the server's part had", rate == model_server_fakes.SAMPLE_RATE and len(voice) > 100,
                  str((rate, len(voice))))
    providers = kinds._Providers({})
    try:
        try:
            voice_split_wire_service.split_voice(song_path=song_path, part_path=folder / "again.wav")
            harness.check("no server named raises", False, "a voice was written")
        except ModelEndpointError as refused:
            harness.check("the refusal names the setting", "providers.voice_split.url" in str(refused), str(refused))
    finally:
        providers.restore()


def test_the_background_removal_route_gives_the_singers_mask_when_the_form_asks_for_output_mask():
    remover = kinds._StandInRemover()
    photo = kinds._build_png(Image.new("RGB", (100, 100), (200, 120, 40)))
    server = kinds._build_server(HostHandles(background_removal_model_name="ben3", remove_background=remover))
    with model_server_fakes.serving(server):
        endpoint = kinds._build_endpoint(server)
        cutout_answer = kinds._send_picture(endpoint=endpoint, field_dict={}, picture_bytes=photo)
        mask_answer = kinds._send_picture(endpoint=endpoint, field_dict={"output": "mask", "grow": "10", "soften": "3"},
                                          picture_bytes=photo)
        refused = kinds._find_refusal(lambda: kinds._send_picture(endpoint=endpoint, field_dict={"output": "outline"},
                                                                  picture_bytes=photo))
        negative = kinds._find_refusal(lambda: kinds._send_picture(endpoint=endpoint, field_dict={"output": "mask", "grow": "-2"},
                                                                   picture_bytes=photo))
    cutout = Image.open(io.BytesIO(base64.b64decode(cutout_answer["data"][0]["b64_json"])))
    mask = Image.open(io.BytesIO(base64.b64decode(mask_answer["data"][0]["b64_json"])))
    mask_array = np.asarray(mask)
    harness.check("without `output` the answer is still the cut-out, with its alpha", cutout.mode == "RGBA", cutout.mode)
    # the stand-in clears the left half, so she is the right half: the mask is white there, grown 10 px past the middle
    harness.check("with output=mask the answer is a grey picture, white where she is and black far from her",
                  mask.mode == "L" and mask_array[50, 90] == 255 and mask_array[50, 0] == 0, str((mask.mode, mask_array[50, 90])))
    harness.check("the mask reaches past her edge by the grown pixels", mask_array[50, 45] > 200, str(mask_array[50, 45]))
    harness.check("an output the route does not give is HTTP 400 naming it", refused is not None and refused.status == 400
                  and "'outline'" in str(refused), str(refused))
    harness.check("a size below zero is HTTP 400", negative is not None and negative.status == 400 and "0 or more" in str(negative),
                  str(negative))


def test_the_serve_models_command_serves_the_video_models_and_the_split_and_asks_their_own_settings_whether_they_can_run():
    handles = serve_models_command.build_host_handles(device=kinds.CPU, missing_model_list=[])
    harness.check("it makes shots with the two video models, VACE first",
                  handles.make_video is video_generation_service.make_video and handles.video_model_name_list == [VACE, TEXT_TO_VIDEO],
                  str(handles.video_model_name_list))
    harness.check("it splits a song's voice with Demucs", handles.split_voice is voice_split_service.split_voice
                  and handles.audio_separation_model_name == "htdemucs", handles.audio_separation_model_name)
    video_reason = serve_models_command._find_unavailable_reason(model_id=VACE, backend="cuda")
    harness.check("whether a video model can run is asked of the video settings",
                  video_reason == video_generation_service.find_unavailable_reason(), str(video_reason))
    split_reason = serve_models_command._find_unavailable_reason(model_id="htdemucs", backend="cpu")
    harness.check("whether Demucs can run is asked of the voice split settings",
                  split_reason == voice_split_service.find_unavailable_reason(), str(split_reason))
    for model_id in (VACE, TEXT_TO_VIDEO, "htdemucs"):
        harness.check(f"{model_id} runs as a program of its own, so the server holds no memory for it",
                      handles.residency_dict[model_id].memory_control == "own-process", model_id)
