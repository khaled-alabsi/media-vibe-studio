"""The model server frees a model it holds in memory once nobody used it for its idle time: one idle time for every model
in the settings file, and a model's own idle time replaces it."""

from __future__ import annotations

import http.client
import json
import threading

import numpy as np

from support import harness
from support import model_server_fakes

import config
from model_server import http_server
from model_server import idle_unloader
from model_server.host_handles import HostHandles
from model_server.idle_unloader import IdlePolicy
from model_server.idle_unloader import ModelUseClock
from model_server.model_residency import ModelResidencySpec
from model_server.model_residency import OWN_PROCESS_CONTROL
from model_server.model_residency import SERVER_CONTROL
from model_server.route_request import RouteRequest
from models.host_device import HostDeviceSpec

CPU = HostDeviceSpec("cpu", "cpu")


class FakeModel:
    """A model the server holds: in memory or not, and how often it was freed."""

    def __init__(self,
                 is_loaded: bool) -> None:
        self.is_in_memory = is_loaded
        self.free_count = 0

    def unload(self) -> None:
        self.is_in_memory = False
        self.free_count += 1


def _build_residency(model_id: str,
                     model: FakeModel,
                     kind: str = "speech",
                     memory_control: str = SERVER_CONTROL) -> ModelResidencySpec:
    return ModelResidencySpec(model_id=model_id, kind=kind, memory_control=memory_control,
                              is_loaded=lambda: model.is_in_memory, unload=model.unload)


def _free_at(residency_dict: dict[str, ModelResidencySpec],
             use_clock: ModelUseClock,
             policy: IdlePolicy,
             now: float,
             model_lock: threading.Lock | None = None) -> list[str]:
    return idle_unloader.free_idle_models(residency_dict=residency_dict, use_clock=use_clock, policy=policy,
                                          model_lock=model_lock or threading.Lock(), now=now)


def test_a_models_own_idle_time_replaces_the_default_and_the_others_keep_the_default():
    policy = IdlePolicy(default_minutes=30, minutes_by_model={"zimage": 5, "kokoro": 0})
    harness.check("zimage takes its own 5 minutes", idle_unloader.find_idle_minutes(model_id="zimage", policy=policy) == 5)
    harness.check("kokoro's own 0 (never freed) replaces the default",
                  idle_unloader.find_idle_minutes(model_id="kokoro", policy=policy) == 0)
    harness.check("a model with no value of its own takes the default 30",
                  idle_unloader.find_idle_minutes(model_id="chatterbox", policy=policy) == 30)


def test_a_model_unused_longer_than_its_idle_time_is_freed_and_one_used_within_it_stays():
    kokoro, zimage = FakeModel(is_loaded=True), FakeModel(is_loaded=True)
    residency_dict = {"kokoro": _build_residency(model_id="kokoro", model=kokoro),
                      "zimage": _build_residency(model_id="zimage", model=zimage, kind="image")}
    use_clock = ModelUseClock()
    use_clock.mark_used(model_id="kokoro", at=1000)
    use_clock.mark_used(model_id="zimage", at=1000)
    policy = IdlePolicy(default_minutes=30, minutes_by_model={"zimage": 5})
    freed_at_6_min = _free_at(residency_dict=residency_dict, use_clock=use_clock, policy=policy, now=1000 + 6 * 60)
    harness.check("after 6 minutes unused, zimage (5 min of its own) is freed and kokoro (30 min) is not",
                  freed_at_6_min == ["zimage"] and zimage.free_count == 1 and kokoro.is_in_memory, str(freed_at_6_min))
    freed_at_31_min = _free_at(residency_dict=residency_dict, use_clock=use_clock, policy=policy, now=1000 + 31 * 60)
    harness.check("after 31 minutes kokoro is freed, and zimage, no longer in memory, is not freed twice",
                  freed_at_31_min == ["kokoro"] and zimage.free_count == 1, str(freed_at_31_min))


def test_a_model_first_seen_in_memory_counts_as_used_then_and_0_minutes_never_frees():
    kokoro, piper = FakeModel(is_loaded=True), FakeModel(is_loaded=True)
    residency_dict = {"kokoro": _build_residency(model_id="kokoro", model=kokoro),
                      "piper": _build_residency(model_id="piper", model=piper)}
    use_clock = ModelUseClock()
    use_clock.mark_used(model_id="piper", at=0)
    policy = IdlePolicy(default_minutes=1, minutes_by_model={"piper": 0})
    first = _free_at(residency_dict=residency_dict, use_clock=use_clock, policy=policy, now=10_000)
    harness.check("kokoro, with no use on record, is not freed at the first check, and its time starts then",
                  first == [] and use_clock.find_last_use(model_id="kokoro") == 10_000, str(first))
    later = _free_at(residency_dict=residency_dict, use_clock=use_clock, policy=policy, now=10_000 + 61)
    harness.check("a minute later kokoro is freed; piper, with 0 minutes of its own, never is",
                  later == ["kokoro"] and piper.is_in_memory, str(later))


def test_a_running_model_and_a_model_in_a_program_of_its_own_are_never_freed():
    kokoro, svg = FakeModel(is_loaded=True), FakeModel(is_loaded=True)
    residency_dict = {"kokoro": _build_residency(model_id="kokoro", model=kokoro),
                      "unlimited-svg": _build_residency(model_id="unlimited-svg", model=svg, kind="svg-drawing",
                                                        memory_control=OWN_PROCESS_CONTROL)}
    use_clock = ModelUseClock()
    use_clock.mark_used(model_id="kokoro", at=0)
    use_clock.mark_used(model_id="unlimited-svg", at=0)
    model_lock = threading.Lock()
    with model_lock:
        while_running = _free_at(residency_dict=residency_dict, use_clock=use_clock,
                                 policy=IdlePolicy(default_minutes=1), now=600, model_lock=model_lock)
    harness.check("while a model runs (the model lock is held), nothing is freed", while_running == [] and kokoro.is_in_memory)
    after = _free_at(residency_dict=residency_dict, use_clock=use_clock, policy=IdlePolicy(default_minutes=1), now=600,
                     model_lock=model_lock)
    harness.check("once the run ends kokoro is freed; the program of its own is not the server's to free",
                  after == ["kokoro"] and svg.free_count == 0, str(after))


def test_a_run_counts_as_a_use_of_the_model_it_names_or_of_every_model_of_its_kind_in_memory():
    kokoro, piper, whisper = FakeModel(is_loaded=True), FakeModel(is_loaded=True), FakeModel(is_loaded=True)
    residency_dict = {"kokoro": _build_residency(model_id="kokoro", model=kokoro),
                      "piper": _build_residency(model_id="piper", model=piper),
                      "whisper-small": _build_residency(model_id="whisper-small", model=whisper, kind="transcription")}
    speech = RouteRequest(path="/v1/audio/speech", query="", content_type="application/json",
                          body=json.dumps({"model": "piper", "input": "hi"}).encode())
    transcription = RouteRequest(path="/v1/audio/transcriptions", query="", content_type="multipart/form-data; boundary=x",
                                 body=b"--x\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\nen\r\n--x--\r\n")
    load = RouteRequest(path="/v1/models/kokoro", query="", content_type="application/json", body=b'{"loaded": true}')
    found_speech = idle_unloader.find_used_model_list(request=speech, method="POST", kind="speech",
                                                      residency_dict=residency_dict, models_prefix="/v1/models/")
    found_transcription = idle_unloader.find_used_model_list(request=transcription, method="POST", kind="transcription",
                                                             residency_dict=residency_dict, models_prefix="/v1/models/")
    found_load = idle_unloader.find_used_model_list(request=load, method="PATCH", kind="", residency_dict=residency_dict,
                                                    models_prefix="/v1/models/")
    harness.check("a speech run that names piper uses piper only", found_speech == ["piper"], str(found_speech))
    harness.check("a transcription that names no model uses the transcription model in memory",
                  found_transcription == ["whisper-small"], str(found_transcription))
    harness.check("a load of kokoro uses kokoro", found_load == ["kokoro"], str(found_load))


def test_the_model_list_says_each_models_idle_time_and_how_long_it_has_been_unused_after_a_run():
    kokoro = FakeModel(is_loaded=True)
    handles = HostHandles(speech_engine_name_list=["kokoro"], speak=lambda request: (np.zeros(10, dtype=np.float32), 24000),
                          residency_dict={"kokoro": _build_residency(model_id="kokoro", model=kokoro)},
                          idle_policy=IdlePolicy(default_minutes=30, minutes_by_model={"kokoro": 10}))
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=CPU)
    server.log = lambda line: None
    with model_server_fakes.serving(server):
        connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
        connection.request("POST", "/v1/audio/speech", body=json.dumps({"model": "kokoro", "voice": "v", "input": "Hi.", "speed": 1.0,
                                                                      "response_format": "wav", "language": "en"}),
                           headers={"Content-Type": "application/json"})
        speech_status = connection.getresponse().status
        connection.request("GET", "/v1/models")
        entry = json.loads(connection.getresponse().read())["data"][0]
        connection.close()
    harness.check("the speech run answered 200", speech_status == 200, str(speech_status))
    harness.check("kokoro's entry gives its own idle time, 10 minutes", entry["idle_minutes"] == 10, str(entry))
    harness.check("kokoro's entry says it has been unused for under 5 seconds, since the run just used it",
                  entry["unused_seconds"] is not None and 0 <= entry["unused_seconds"] < 5, str(entry))


def test_a_model_in_a_program_of_its_own_says_it_runs_while_its_request_runs_and_not_after():
    # Defect: while Unlimited-SVG drew in its own program (3.9 GB), the app's list said no model was in memory
    started, release = threading.Event(), threading.Event()

    def draw_svg(picture_bytes: bytes) -> str:
        started.set()
        release.wait(timeout=10)
        return "<svg/>"

    svg = FakeModel(is_loaded=False)
    handles = HostHandles(svg_drawing_model_name="unlimited-svg", draw_svg=draw_svg,
                          residency_dict={"unlimited-svg": _build_residency(model_id="unlimited-svg", model=svg,
                                                                            kind="svg-drawing",
                                                                            memory_control=OWN_PROCESS_CONTROL)},
                          idle_policy=IdlePolicy(default_minutes=30))
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=CPU)
    server.log = lambda line: None
    form = (b"--x\r\nContent-Disposition: form-data; name=\"model\"\r\n\r\nunlimited-svg\r\n"
            b"--x\r\nContent-Disposition: form-data; name=\"image\"; filename=\"p.png\"\r\nContent-Type: image/png\r\n\r\nPNG\r\n--x--\r\n")

    def send_svg() -> None:
        connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
        connection.request("POST", "/v1/images/svg", body=form, headers={"Content-Type": "multipart/form-data; boundary=x"})
        connection.getresponse().read()
        connection.close()

    def read_running() -> bool:
        connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
        connection.request("GET", "/v1/models")
        entry_list = json.loads(connection.getresponse().read())["data"]
        connection.close()
        return next(entry["running"] for entry in entry_list if entry["id"] == "unlimited-svg")

    with model_server_fakes.serving(server):
        sender = threading.Thread(target=send_svg)
        sender.start()
        started.wait(timeout=10)
        while_drawing = read_running()
        release.set()
        sender.join(timeout=10)
        after = read_running()
    harness.check("while the drawing runs, Unlimited-SVG's entry says running", while_drawing is True)
    harness.check("after the answer, it no longer says running", after is False)


def test_the_settings_file_takes_a_default_idle_time_and_one_per_model():
    settings = config.Settings.model_validate({"modelServer": {"idleMinutes": 20, "idleMinutesByModel": {"zimage": 5}}})
    harness.check("modelServer.idleMinutes and idleMinutesByModel are read",
                  settings.model_server.idle_minutes == 20 and settings.model_server.idle_minutes_by_model == {"zimage": 5},
                  str(settings.model_server))
    harness.check("with nothing set, an unused model is freed after 30 minutes",
                  config.Settings.model_validate({}).model_server.idle_minutes == 30)
