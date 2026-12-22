"""The model server's records of its models: `GET /v1/models` (with `?installed=all`), `GET /v1/models/{id}`, the built-in
voices of Kokoro and Piper in `GET /v1/voices`, and the loading and freeing of a model by `PATCH /v1/models/{id}`. Every
model here is a stand-in: no model is loaded and nothing is downloaded."""

from __future__ import annotations

import http.client
import json
import tempfile
from pathlib import Path

import numpy as np

from support import harness
from support import model_server_fakes

from model_server import http_server
from model_server.host_handles import HostHandles
from model_server.model_residency import ModelResidencySpec
from models.host_device import HostDeviceSpec
from services import tts_service
from services import voice_catalogue_service

CPU = HostDeviceSpec("cpu", "cpu")
PICTURE_NAME_LIST = ["klein", "zimage"]
FACTS_DICT = {
    "kokoro": {"kind": "speech", "install_name": "kokoro", "name": "Kokoro-82M", "maker": "hexgrad",
               "repository": "hexgrad/Kokoro-82M", "huggingface_url": "https://huggingface.co/hexgrad/Kokoro-82M",
               "licence": "Apache 2.0", "does": "A small English voice", "size_on_disk_bytes": 120, "memory_gb": None,
               "seconds_per_item": None, "details": {}},
    "velvet": {"kind": "speech", "install_name": "velvetvoice", "name": "VelvetVoice", "maker": "Yatharth Sharma",
               "repository": "YatharthS/VelvetVoice", "huggingface_url": "https://huggingface.co/YatharthS/VelvetVoice",
               "licence": "CC BY 4.0", "does": "27 voices", "size_on_disk_bytes": 500, "memory_gb": None,
               "seconds_per_item": None, "details": {}},
    "klein": {"kind": "image", "install_name": "klein", "name": "FLUX.2 klein 4B", "maker": "Black Forest Labs",
              "repository": "Disty0/FLUX.2-klein-4B-SDNQ-4bit-dynamic",
              "huggingface_url": "https://huggingface.co/Disty0/FLUX.2-klein-4B-SDNQ-4bit-dynamic",
              "licence": "Apache 2.0", "does": "Draws pictures", "size_on_disk_bytes": 9000, "memory_gb": 8.4,
              "seconds_per_item": 24, "details": {"side_px": 512, "steps": 4, "guidance": 1.0, "quality": 2,
                                                  "draws": ["one-thing", "scene"], "credit": "Picture made by ..."}},
    "zimage": {"kind": "image", "install_name": "zimage", "name": "Z-Image Turbo", "maker": "Tongyi",
               "repository": "Disty0/Z-Image-Turbo-SDNQ-uint4-svd-r32",
               "huggingface_url": "https://huggingface.co/Disty0/Z-Image-Turbo-SDNQ-uint4-svd-r32",
               "licence": "Apache 2.0", "does": "Draws pictures", "size_on_disk_bytes": None, "memory_gb": 6.0,
               "seconds_per_item": 30, "details": {}},
    "ben3": {"kind": "background-removal", "install_name": "ben3", "name": "BEN3", "maker": "Prama LLC",
             "repository": "PramaLLC/BEN3", "huggingface_url": "https://huggingface.co/PramaLLC/BEN3", "licence": "MIT",
             "does": "Cuts a picture out", "size_on_disk_bytes": None, "memory_gb": None, "seconds_per_item": None,
             "details": {}},
}


def _describe_model(model_id: str) -> dict | None:
    return FACTS_DICT.get(model_id)


def _build_server(handles: HostHandles) -> http_server.ModelServer:
    server = http_server.build_model_server(host="127.0.0.1", port=0, handles=handles, device=CPU)
    server.log = lambda line: None                            # the request lines are not the test's output

    return server


def _build_handles(missing_name_list: list[str] | None = None,
                   picture_name_list: list[str] | None = None) -> HostHandles:
    """Give me a host with the speech engines kokoro and velvet, the image models of `picture_name_list` and BEN3."""

    missing = missing_name_list or []
    picture_list = PICTURE_NAME_LIST if picture_name_list is None else picture_name_list
    return HostHandles(speech_engine_name_list=["kokoro", "velvet"],
                       speak=lambda request: (np.zeros(10, dtype=np.float32), 24000),
                       picture_model_name_list=[name for name in picture_list if name not in missing],
                       draw_picture=lambda request: None,
                       background_removal_model_name="ben3", remove_background=lambda picture_bytes: None,
                       missing_model_name_list=missing, describe_model=_describe_model)


def _send(server: http_server.ModelServer,
          method: str,
          path: str,
          body: dict | str | None = None) -> tuple[int, dict]:
    """Send one request to the stand-in server and give me its HTTP status and its JSON answer."""

    connection = http.client.HTTPConnection("127.0.0.1", server.server_address[1], timeout=10)
    try:
        payload = body if isinstance(body, str) else json.dumps(body) if body is not None else None
        connection.request(method, path, body=payload, headers={"Content-Type": "application/json"} if payload else {})
        answer = connection.getresponse()

        return answer.status, json.loads(answer.read())
    finally:
        connection.close()


def _find_entry(answer: dict,
                model_id: str) -> dict | None:
    for entry in answer["data"]:
        if entry["id"] == model_id:
            return entry

    return None


# ---------------------------------------------------------------- the list


def test_every_entry_of_the_model_list_says_whether_it_is_installed_loaded_and_how_its_memory_is_controlled():
    server = _build_server(_build_handles())
    with model_server_fakes.serving(server):
        status, answer = _send(server, "GET", "/v1/models")
    harness.check("the list answers 200 with every installed model", status == 200 and
                  [entry["id"] for entry in answer["data"]] == ["kokoro", "velvet", "klein", "zimage", "ben3"], str(answer))
    harness.check("every entry says it is installed", all(entry["installed"] is True for entry in answer["data"]), str(answer))
    harness.check("every entry has `loaded` and `memory_control`, whatever the host can tell",
                  all("loaded" in entry and "memory_control" in entry for entry in answer["data"]), str(answer))
    harness.check("an entry keeps its old fields",
                  _find_entry(answer, "klein") == {"id": "klein", "object": "model", "owned_by": "media-vibe-studio",
                                                   "kind": "image", "device": "cpu", "installed": True, "available": True,
                                                   "unavailable_reason": None, "loaded": None,
                                                   "memory_control": "other-program", "idle_minutes": None,
                                                   "unused_seconds": None, "running": False},
                  str(_find_entry(answer, "klein")))


def test_installed_all_lists_the_models_this_machine_lacks_and_the_default_list_does_not():
    server = _build_server(_build_handles(missing_name_list=["zimage", "ben3"]))
    with model_server_fakes.serving(server):
        _, default_answer = _send(server, "GET", "/v1/models")
        status, all_answer = _send(server, "GET", "/v1/models?installed=all")
    harness.check("the default list holds only the installed models",
                  [entry["id"] for entry in default_answer["data"]] == ["kokoro", "velvet", "klein"],
                  str(default_answer))
    harness.check("`installed=all` answers 200 and also lists the missing ones, each once",
                  status == 200 and sorted(entry["id"] for entry in all_answer["data"])
                  == ["ben3", "klein", "kokoro", "velvet", "zimage"], str(all_answer))
    zimage = _find_entry(all_answer, "zimage")
    harness.check("a missing model says installed false, loaded null and its kind",
                  (zimage["installed"], zimage["loaded"], zimage["kind"]) == (False, None, "image"), str(zimage))
    harness.check("an installed model of the same list says installed true",
                  _find_entry(all_answer, "klein")["installed"] is True, str(all_answer))


def test_the_voice_engine_velvet_is_missing_when_the_model_it_is_installed_as_is_missing_and_is_listed_once():
    server = _build_server(_build_handles(missing_name_list=["velvetvoice"]))
    with model_server_fakes.serving(server):
        _, answer = _send(server, "GET", "/v1/models?installed=all")
    harness.check("`velvet` is listed once and `velvetvoice` is not a model of its own",
                  [entry["id"] for entry in answer["data"]].count("velvet") == 1
                  and _find_entry(answer, "velvetvoice") is None, str(answer))
    harness.check("velvet says it is not installed", _find_entry(answer, "velvet")["installed"] is False, str(answer))
    harness.check("kokoro still says it is installed", _find_entry(answer, "kokoro")["installed"] is True, str(answer))


def test_installed_with_any_other_value_is_refused_and_names_the_value():
    server = _build_server(_build_handles())
    with model_server_fakes.serving(server):
        status, answer = _send(server, "GET", "/v1/models?installed=none")
    harness.check("the list is refused with HTTP 400 and its one error shape",
                  status == 400 and answer["error"]["type"] == "invalid_request_error" and "installed" in answer["error"]["message"]
                  and "'none'" in answer["error"]["message"], str(answer))


def test_a_model_the_machine_lacks_or_cannot_run_is_not_available_and_says_why_in_the_list_and_in_its_record():
    facts_dict = {**FACTS_DICT,
                  "stable": {"kind": "music", "install_name": "stable", "name": "Stable Audio", "maker": "Stability AI",
                             "repository": "stabilityai/stable", "huggingface_url": "https://huggingface.co/stabilityai/stable",
                             "licence": "Stability AI Community License", "does": "Makes music", "size_on_disk_bytes": None,
                             "memory_gb": None, "seconds_per_item": None, "is_gated": True, "details": {}},
                  "heart": {"kind": "music", "install_name": "heart", "name": "HeartMuLa", "maker": "HeartMuLa",
                            "repository": "HeartMuLa/heart", "huggingface_url": "https://huggingface.co/HeartMuLa/heart",
                            "licence": "Apache 2.0", "does": "Makes music", "size_on_disk_bytes": None, "memory_gb": None,
                            "seconds_per_item": None, "details": {}}}
    handles = _build_handles(missing_name_list=["zimage", "stable", "heart"])
    handles = HostHandles(**{**handles.__dict__, "describe_model": facts_dict.get, "make_music": lambda *args: None,
                             "music_model_name_list": ["stable", "heart"],
                             "find_unavailable_reason": {"heart": "needs an NVIDIA graphics card"}.get})
    server = _build_server(handles)
    with model_server_fakes.serving(server):
        _, listed = _send(server, "GET", "/v1/models?installed=all")
        _, plain = _send(server, "GET", "/v1/models")
        _, gated = _send(server, "GET", "/v1/models/stable")
        _, heart = _send(server, "GET", "/v1/models/heart")
    harness.check("an installed model is available with no reason",
                  (_find_entry(listed, "klein")["available"], _find_entry(listed, "klein")["unavailable_reason"])
                  == (True, None), str(_find_entry(listed, "klein")))
    harness.check("a model the machine lacks says to run the setup", _find_entry(listed, "zimage")["available"] is False
                  and "mvs setup-model-server" in _find_entry(listed, "zimage")["unavailable_reason"],
                  str(_find_entry(listed, "zimage")))
    harness.check("a gated model the machine lacks also says its licence must be accepted first",
                  "licence must be accepted on Hugging Face" in gated["unavailable_reason"], str(gated))
    harness.check("a model the host cannot run says why, before it says it is not installed",
                  heart["available"] is False and heart["unavailable_reason"] == "needs an NVIDIA graphics card"
                  and heart["installed"] is False, str(heart))
    harness.check("the models the machine lacks are only in the full list", _find_entry(plain, "heart") is None
                  and _find_entry(listed, "heart") is not None and _find_entry(listed, "stable")["kind"] == "music",
                  str(plain))


# ---------------------------------------------------------------- one model


def test_one_model_is_answered_with_its_whole_record_whether_it_is_installed_or_missing():
    server = _build_server(_build_handles(missing_name_list=["zimage"]))
    with model_server_fakes.serving(server):
        status, record = _send(server, "GET", "/v1/models/klein")
        missing_status, missing_record = _send(server, "GET", "/v1/models/zimage")
        velvet_status, velvet_record = _send(server, "GET", "/v1/models/velvet")
    harness.check("an installed model answers 200", status == 200, str(record))
    harness.check("its record holds the list entry's fields and the facts, in this order",
                  list(record) == ["id", "object", "owned_by", "kind", "device", "installed", "available",
                                   "unavailable_reason", "loaded", "memory_control", "idle_minutes", "unused_seconds",
                                   "running", "name", "maker", "repository", "huggingface_url", "licence", "does",
                                   "size_on_disk_bytes", "memory_gb", "seconds_per_item", "load_note", "details"],
                  str(list(record)))
    harness.check("its facts are the ones the host describes",
                  (record["name"], record["maker"], record["licence"], record["size_on_disk_bytes"], record["memory_gb"],
                   record["seconds_per_item"], record["details"]["side_px"])
                  == ("FLUX.2 klein 4B", "Black Forest Labs", "Apache 2.0", 9000, 8.4, 24, 512), str(record))
    harness.check("a model with no note on loading has a null `load_note`", record["load_note"] is None, str(record))
    harness.check("a missing model answers 200 with installed false and its facts",
                  missing_status == 200 and missing_record["installed"] is False and missing_record["licence"] == "Apache 2.0"
                  and missing_record["size_on_disk_bytes"] is None, str(missing_record))
    harness.check("a voice engine answers under its own id", velvet_status == 200 and velvet_record["id"] == "velvet"
                  and velvet_record["installed"] is True, str(velvet_record))


def test_a_model_the_server_does_not_know_answers_404_in_the_one_error_shape():
    server = _build_server(_build_handles())
    with model_server_fakes.serving(server):
        status, answer = _send(server, "GET", "/v1/models/no-such-model")
        install_name_status, _ = _send(server, "GET", "/v1/models/velvetvoice")
        empty_status, _ = _send(server, "GET", "/v1/models/")
    harness.check("an unknown id is HTTP 404 `model_not_found` naming it",
                  status == 404 and answer["error"]["type"] == "model_not_found" and "'no-such-model'" in answer["error"]["message"],
                  str(answer))
    harness.check("the name a voice engine is installed under is no model id", install_name_status == 404)
    harness.check("an empty id is not a model", empty_status == 404)


def test_a_host_that_describes_no_model_still_answers_the_record_of_a_listed_model_with_its_list_fields():
    handles = HostHandles(speech_engine_name_list=["kokoro"], speak=lambda request: (np.zeros(10, dtype=np.float32), 24000))
    server = _build_server(handles)
    with model_server_fakes.serving(server):
        status, record = _send(server, "GET", "/v1/models/kokoro")
    harness.check("the record holds the list fields and null facts",
                  status == 200 and record["id"] == "kokoro" and record["licence"] is None and record["details"] == {},
                  str(record))


# ---------------------------------------------------------------- the built-in voices of Kokoro and Piper


class _VoiceFiles:
    """Kokoro's voice table and a Piper folder made in a temporary folder, put in the places the program reads, put back by
    `restore`."""

    def __init__(self,
                 kokoro_voice_name_list: list[str],
                 piper_file_dict: dict[str, dict | None]) -> None:
        folder = Path(tempfile.mkdtemp())
        self.saved_voices, self.saved_piper_dir = tts_service.KOKORO_VOICES, tts_service.PIPER_DIR
        tts_service.KOKORO_VOICES = folder / "voices.bin"
        with open(tts_service.KOKORO_VOICES, "wb") as table:
            np.savez(table, **{name: np.zeros(3, dtype=np.float32) for name in kokoro_voice_name_list})
        tts_service.PIPER_DIR = folder / "piper"
        tts_service.PIPER_DIR.mkdir()
        for stem, description in piper_file_dict.items():
            (tts_service.PIPER_DIR / f"{stem}.onnx").write_bytes(b"x")
            if description is not None:
                (tts_service.PIPER_DIR / f"{stem}.onnx.json").write_text(json.dumps(description), encoding="utf-8")

    def restore(self) -> None:
        tts_service.KOKORO_VOICES, tts_service.PIPER_DIR = self.saved_voices, self.saved_piper_dir


GERMAN = {"code": "de_DE", "family": "de", "region": "DE", "name_native": "Deutsch", "name_english": "German",
          "country_english": "Germany"}
TURKISH = {"code": "tr_TR", "family": "tr", "region": "TR", "name_native": "Türkçe", "name_english": "Turkish",
           "country_english": "Turkey"}


def _list_voices_of(engine: str) -> list[dict]:
    return [voice for voice in voice_catalogue_service.list_voices() if voice.get("engine") == engine]


def test_the_voices_list_holds_the_built_in_voices_of_kokoro_and_piper_as_stock_voices():
    # Defect: the voice list gave only ZONOS3-Mini's and VelvetVoice's voices, so a page had to offer a typing box for
    # Kokoro's and Piper's voice names. Fix: the list holds their built-in voices too.
    files = _VoiceFiles(kokoro_voice_name_list=["af_heart", "bm_george", "jf_alpha", "zm_yunxi"],
                        piper_file_dict={"de_DE-thorsten-medium": {"language": GERMAN, "dataset": "thorsten",
                                                                   "audio": {"quality": "medium"}},
                                         "tr_TR-fahrettin-medium": {"language": TURKISH, "dataset": "fahrettin",
                                                                    "audio": {"quality": "x_low"}}})
    try:
        kokoro_list = _list_voices_of("kokoro")
        piper_list = _list_voices_of("piper")
    finally:
        files.restore()
    harness.check("Kokoro's English voices are listed, in the table's order, with a plain label",
                  kokoro_list == [{"engine": "kokoro", "id": "af_heart", "label": "Heart, American woman", "language": "en",
                                   "kind": "stock"},
                                  {"engine": "kokoro", "id": "bm_george", "label": "George, British man", "language": "en",
                                   "kind": "stock"}], str(kokoro_list))
    harness.check("Piper's voices are listed by their file's name with the language and quality their file says",
                  piper_list == [{"engine": "piper", "id": "de_DE-thorsten-medium",
                                  "label": "thorsten, German (Germany), medium quality", "language": "de", "kind": "stock"},
                                 {"engine": "piper", "id": "tr_TR-fahrettin-medium",
                                  "label": "fahrettin, Turkish (Turkey), x low quality", "language": "tr", "kind": "stock"}],
                  str(piper_list))


def test_a_machine_without_the_voice_files_lists_no_kokoro_or_piper_voice_and_a_piper_file_with_no_description_is_left_out():
    files = _VoiceFiles(kokoro_voice_name_list=[], piper_file_dict={"de_DE-lonely-low": None})
    tts_service.KOKORO_VOICES = Path(tempfile.mkdtemp()) / "no-such-table.bin"
    try:
        kokoro_list = _list_voices_of("kokoro")
        piper_list = _list_voices_of("piper")
    finally:
        files.restore()
    harness.check("no voice table: no Kokoro voice, and the list still answers", kokoro_list == [], str(kokoro_list))
    harness.check("a Piper model file with no `.onnx.json` is not a voice Piper can load", piper_list == [], str(piper_list))


# ---------------------------------------------------------------- the memory: loaded, freed, swapped


class _Memory:
    """The models the host holds in memory, as stand-ins: `loaded_set` names the ones in memory, `call_list` writes down every
    load and unload in order with whether the server's model lock was held, and `failing_load_name_list` names the models
    whose load raises."""

    def __init__(self,
                 loaded_name_list: list[str]) -> None:
        self.loaded_set = set(loaded_name_list)
        self.call_list: list[tuple[str, str]] = []
        self.kept_list: list[str] = []                        # the models asked to stay in memory, in order
        self.lock_held_list: list[bool] = []
        self.failing_load_name_list: list[str] = []
        self.server: http_server.ModelServer | None = None

    def build_residency(self,
                        model_id: str,
                        kind: str,
                        memory_control: str = "server",
                        can_load: bool = True,
                        load_note: str = "") -> ModelResidencySpec:
        return ModelResidencySpec(model_id=model_id, kind=kind, memory_control=memory_control,
                                  is_loaded=(lambda: model_id in self.loaded_set) if memory_control == "server" else (lambda: None),
                                  load=(lambda: self._load(model_id)) if can_load and memory_control == "server" else None,
                                  unload=(lambda: self._unload(model_id)) if memory_control == "server" else None,
                                  load_note=load_note,
                                  keep=(lambda: self.kept_list.append(model_id)) if memory_control == "server" else None)

    def _load(self,
              model_id: str) -> None:
        self.call_list.append(("load", model_id))
        self.lock_held_list.append(self.server.model_lock.locked())
        if model_id in self.failing_load_name_list:
            raise RuntimeError("no memory left on the card")
        self.loaded_set.add(model_id)

    def _unload(self,
                model_id: str) -> None:
        self.call_list.append(("unload", model_id))
        self.lock_held_list.append(self.server.model_lock.locked())
        self.loaded_set.discard(model_id)


def _build_memory_server(loaded_name_list: list[str],
                         missing_name_list: list[str] | None = None) -> tuple[http_server.ModelServer, _Memory]:
    """Give me a host with the speech engines kokoro, piper, chatterbox and ming, the image models klein and zimage and BEN3,
    where `loaded_name_list` are in memory."""

    memory = _Memory(loaded_name_list=loaded_name_list)
    residency_list = [memory.build_residency("kokoro", "speech"),
                      memory.build_residency("piper", "speech", can_load=False,
                                             load_note="Piper loads a voice when it first speaks it."),
                      memory.build_residency("chatterbox", "speech"),
                      memory.build_residency("ming", "speech", memory_control="own-process"),
                      memory.build_residency("klein", "image"), memory.build_residency("zimage", "image"),
                      memory.build_residency("ben3", "background-removal")]
    missing = missing_name_list or []
    handles = HostHandles(speech_engine_name_list=["kokoro", "piper", "chatterbox", "ming"],
                          speak=lambda request: (np.zeros(10, dtype=np.float32), 24000),
                          picture_model_name_list=[name for name in PICTURE_NAME_LIST if name not in missing],
                          draw_picture=lambda request: None,
                          background_removal_model_name="ben3", remove_background=lambda picture_bytes: None,
                          missing_model_name_list=missing, describe_model=_describe_model,
                          residency_dict={residency.model_id: residency for residency in residency_list})
    memory.server = _build_server(handles)

    return memory.server, memory


def test_the_list_and_the_record_say_which_models_are_in_memory_and_who_controls_their_memory():
    server, _ = _build_memory_server(loaded_name_list=["kokoro", "klein"])
    with model_server_fakes.serving(server):
        _, answer = _send(server, "GET", "/v1/models")
        _, piper_record = _send(server, "GET", "/v1/models/piper")
    state_list = [(entry["id"], entry["loaded"], entry["memory_control"]) for entry in answer["data"]]
    harness.check("each entry says whether it is in memory and who controls the memory",
                  state_list == [("kokoro", True, "server"), ("piper", False, "server"), ("chatterbox", False, "server"),
                                 ("ming", None, "own-process"), ("klein", True, "server"), ("zimage", False, "server"),
                                 ("ben3", False, "server")], str(state_list))
    harness.check("a model that cannot be loaded ahead says why in its record",
                  piper_record["load_note"] == "Piper loads a voice when it first speaks it.", str(piper_record))


def test_a_swap_frees_the_other_loaded_models_of_the_same_kind_before_it_loads_and_leaves_other_kinds_alone():
    server, memory = _build_memory_server(loaded_name_list=["kokoro", "piper", "klein", "ben3"])
    with model_server_fakes.serving(server):
        status, answer = _send(server, "PATCH", "/v1/models/chatterbox", {"loaded": True, "keep_others": False})
        _, list_answer = _send(server, "GET", "/v1/models")
    harness.check("the speech models in memory are freed in the list's order, then the model is loaded",
                  memory.call_list == [("unload", "kokoro"), ("unload", "piper"), ("load", "chatterbox")],
                  str(memory.call_list))
    harness.check("the answer is 200 with the model's record, loaded, and the ids it freed",
                  status == 200 and answer["id"] == "chatterbox" and answer["loaded"] is True
                  and answer["unloaded"] == ["kokoro", "piper"], str(answer))
    harness.check("the image model and the cut-out model stay in memory",
                  {entry["id"]: entry["loaded"] for entry in list_answer["data"]}
                  == {"kokoro": False, "piper": False, "chatterbox": True, "ming": None, "klein": True, "zimage": False,
                      "ben3": True}, str(list_answer))
    harness.check("every load and unload ran while the server's model lock was held", all(memory.lock_held_list),
                  str(memory.lock_held_list))


def test_a_request_that_says_nothing_of_the_others_swaps_and_keeping_both_frees_nothing():
    server, memory = _build_memory_server(loaded_name_list=["klein"])
    with model_server_fakes.serving(server):
        _, swapped = _send(server, "PATCH", "/v1/models/zimage", {"loaded": True})
        swap_calls = list(memory.call_list)
        _, kept = _send(server, "PATCH", "/v1/models/klein", {"loaded": True, "keep_others": True})
    harness.check("with no `keep_others` the other image model is freed first",
                  swap_calls == [("unload", "klein"), ("load", "zimage")] and swapped["unloaded"] == ["klein"],
                  str((swap_calls, swapped)))
    harness.check("with `keep_others` true nothing is freed and both are in memory",
                  memory.call_list[len(swap_calls):] == [("load", "klein")] and kept["unloaded"] == []
                  and memory.loaded_set == {"klein", "zimage"}, str((memory.call_list, kept)))
    harness.check("with `keep_others` true the model and the others in memory are asked to stay; a swap asks for none",
                  memory.kept_list == ["klein", "zimage"], str(memory.kept_list))


def test_a_model_is_freed_by_loaded_false_and_a_model_not_in_memory_is_left_as_it_is():
    server, memory = _build_memory_server(loaded_name_list=["kokoro"])
    with model_server_fakes.serving(server):
        status, freed = _send(server, "PATCH", "/v1/models/kokoro", {"loaded": False})
        _, again = _send(server, "PATCH", "/v1/models/kokoro", {"loaded": False})
    harness.check("the first request frees the model and names it",
                  status == 200 and freed["loaded"] is False and freed["unloaded"] == ["kokoro"], str(freed))
    harness.check("the second finds nothing to free: it answers 200, frees nothing and calls nothing",
                  again["loaded"] is False and again["unloaded"] == [] and memory.call_list == [("unload", "kokoro")],
                  str((again, memory.call_list)))


def test_a_swap_never_frees_a_model_the_server_does_not_control_and_such_a_model_cannot_be_loaded_or_freed():
    server, memory = _build_memory_server(loaded_name_list=["kokoro"])
    handles_without_residency = HostHandles(speech_engine_name_list=["kokoro"], speak=lambda request: None,
                                            describe_model=_describe_model)
    bare_server = _build_server(handles_without_residency)
    with model_server_fakes.serving(server), model_server_fakes.serving(bare_server):
        status, own_process = _send(server, "PATCH", "/v1/models/ming", {"loaded": True})
        free_status, _ = _send(server, "PATCH", "/v1/models/ming", {"loaded": False})
        bare_status, bare_answer = _send(bare_server, "PATCH", "/v1/models/kokoro", {"loaded": True})
    harness.check("a model that runs as a program of its own is refused with HTTP 409 saying who controls it",
                  status == 409 and "own-process" in own_process["error"]["message"] and free_status == 409,
                  str(own_process))
    harness.check("a host with no record of its memory refuses the same way",
                  bare_status == 409 and "other-program" in bare_answer["error"]["message"], str(bare_answer))
    harness.check("nothing was loaded or freed by the refused requests", memory.call_list == [], str(memory.call_list))


def test_a_model_that_cannot_be_loaded_ahead_still_frees_the_others_and_answers_that_it_is_not_in_memory():
    server, memory = _build_memory_server(loaded_name_list=["kokoro"])
    with model_server_fakes.serving(server):
        status, answer = _send(server, "PATCH", "/v1/models/piper", {"loaded": True, "keep_others": False})
    harness.check("the others of its kind are freed and nothing is loaded", memory.call_list == [("unload", "kokoro")],
                  str(memory.call_list))
    harness.check("the answer says it is not in memory and why, and what was freed",
                  status == 200 and answer["loaded"] is False and answer["unloaded"] == ["kokoro"]
                  and answer["load_note"] == "Piper loads a voice when it first speaks it.", str(answer))


def test_a_wrong_request_body_is_refused_with_the_field_it_is_wrong_in_and_nothing_is_freed():
    server, memory = _build_memory_server(loaded_name_list=["kokoro"])
    case_list = [("a body that is not JSON", "not json", "not JSON"),
                 ("a body that is not an object", "[true]", "JSON object"),
                 ("a body with no loaded", {}, "'loaded'"),
                 ("loaded that is not true or false", {"loaded": "yes"}, "'loaded'"),
                 ("keep_others that is not true or false", {"loaded": True, "keep_others": "no"}, "'keep_others'"),
                 ("keep_others on a request to free", {"loaded": False, "keep_others": True}, "'keep_others'"),
                 ("a field the server does not know", {"loaded": True, "swap": True}, "'swap'")]
    with model_server_fakes.serving(server):
        for name, body, wanted in case_list:
            status, answer = _send(server, "PATCH", "/v1/models/chatterbox", body)
            harness.check(f"{name} is refused with HTTP 400 naming {wanted}",
                          status == 400 and answer["error"]["type"] == "invalid_request_error"
                          and wanted in answer["error"]["message"], str(answer))
    harness.check("none of them freed or loaded a model", memory.call_list == [], str(memory.call_list))


def test_an_unknown_model_is_404_and_a_model_this_machine_lacks_is_503_before_anything_is_freed():
    server, memory = _build_memory_server(loaded_name_list=["klein"], missing_name_list=["zimage"])
    with model_server_fakes.serving(server):
        unknown_status, unknown = _send(server, "PATCH", "/v1/models/no-such-model", {"loaded": True})
        unknown_bad_status, _ = _send(server, "PATCH", "/v1/models/no-such-model", "not json")
        missing_status, missing = _send(server, "PATCH", "/v1/models/zimage", {"loaded": True})
        no_id_status, _ = _send(server, "PATCH", "/v1/models", {"loaded": True})
    harness.check("an unknown id is HTTP 404 `model_not_found`", unknown_status == 404
                  and unknown["error"]["type"] == "model_not_found", str(unknown))
    harness.check("the id is checked before the body", unknown_bad_status == 404)
    harness.check("a missing model is HTTP 503 `model_not_installed` naming the setup command",
                  missing_status == 503 and missing["error"]["type"] == "model_not_installed"
                  and "mvs setup-model-server" in missing["error"]["message"], str(missing))
    harness.check("the list itself takes no PATCH", no_id_status == 404)
    harness.check("the other image model was not freed by the refused request", memory.call_list == [], str(memory.call_list))


def test_a_load_that_fails_answers_500_with_its_message_and_the_model_is_not_in_memory():
    server, memory = _build_memory_server(loaded_name_list=[])
    memory.failing_load_name_list.append("chatterbox")
    with model_server_fakes.serving(server):
        status, answer = _send(server, "PATCH", "/v1/models/chatterbox", {"loaded": True})
        _, record = _send(server, "GET", "/v1/models/chatterbox")
    harness.check("the failure is HTTP 500 in the one error shape with the message",
                  status == 500 and answer["error"]["type"] == "server_error" and "no memory left" in answer["error"]["message"],
                  str(answer))
    harness.check("the model is not in memory afterwards", record["loaded"] is False, str(record))
