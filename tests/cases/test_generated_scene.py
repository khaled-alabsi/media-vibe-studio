"""A video's opening picture is a whole scene drawn by the best scene model; a language model on the GPU is unloaded for
the drawing and loaded again after it. The image model and `lms` are faked: no test loads one."""

import json
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from support import harness

from models.image_generation_errors import PictureNotMadeError, PictureRefusedError
from models.image_model_spec import GeneratedPictureResult
from models.validation_report import ValidationReport
from models.image_model_spec import MachineStateSnapshot
from models.loaded_language_model import LoadedLanguageModel
from services import chat_model_service
from services import image_generation_service
from services import language_model_host_service
from services import picture_source_service
from validators import scene_validator

IRIS_ONLY = frozenset({"iris", "sdxs"})
WORKER = {"type": "llm", "modelKey": "qwen3.6-35b-a3b-mtp", "identifier": "qwen3.6-35b-a3b-mtp",
          "contextLength": 183040, "parallel": 1}


class _FakeHost:
    """Plays LM Studio: `ps` lists what is loaded, `unload` and `load` change it; keeps every command."""

    def __init__(self, loaded: list[dict]) -> None:
        self.loaded = list(loaded)
        self.commands: list[list[str]] = []

    def __call__(self, arguments: list[str], timeout_s: int) -> subprocess.CompletedProcess:
        self.commands.append(arguments[1:])
        if arguments[1] == "ps":
            return subprocess.CompletedProcess(arguments, 0, json.dumps(self.loaded), "")
        if arguments[1] == "unload":
            self.loaded = [entry for entry in self.loaded if entry["identifier"] != arguments[2]]
        if arguments[1] == "load":
            self.loaded.append({"type": "llm", "modelKey": arguments[2], "identifier": arguments[4],
                                "contextLength": int(arguments[arguments.index("--context-length") + 1]),
                                "parallel": int(arguments[arguments.index("--parallel") + 1])})

        return subprocess.CompletedProcess(arguments, 0, "", "")


def _with_fakes(host: _FakeHost,
                run,
                worker_base_url: str = "http://localhost:1234/v1") -> tuple[list, list]:
    """Run `run()` with the fake host, a state that follows the host, a fake picture maker and a cache folder, the
    workers calling LM Studio at `worker_base_url` (this Mac's by default, whatever `playbook.local.json` names)."""

    drawn: list = []

    def maker(spec, device, prompt):
        drawn.append((spec.name, device, prompt, [entry["identifier"] for entry in host.loaded]))
        if "chroma key" in prompt:
            # an object: a brown ball on the screen colour the prompt names, which the key lifts off
            screen = (0, 255, 0) if "green" in prompt else (255, 0, 255)
            picture = Image.new("RGB", (256, 256), screen)
            ImageDraw.Draw(picture).ellipse((60, 60, 196, 196), fill="#884422")
            return picture

        return Image.new("RGB", (64, 64), "#3366aa")

    def state() -> MachineStateSnapshot:
        return MachineStateSnapshot(is_language_model_loaded=bool(host.loaded),
                                    unused_memory_gb=2.0 if host.loaded else 24.0, installed_model_names=IRIS_ONLY)

    previous_host = language_model_host_service.set_command_runner(host)
    fake_lms = Path(tempfile.mkdtemp()) / "lms"
    fake_lms.write_text("", encoding="utf-8")
    previous_path, language_model_host_service.LMS_PATH = language_model_host_service.LMS_PATH, fake_lms
    previous_pause = language_model_host_service._PAUSE_AFTER_UNLOAD_S
    language_model_host_service._PAUSE_AFTER_UNLOAD_S = 0.0
    previous_maker = image_generation_service.set_picture_maker(maker)
    previous_reader = image_generation_service.set_machine_state_reader(state)
    previous_cache = image_generation_service.CACHE_DIR
    image_generation_service.CACHE_DIR = Path(tempfile.mkdtemp())
    previous_url = chat_model_service.config.settings.lmstudio_base_url
    chat_model_service.config.settings.lmstudio_base_url = worker_base_url
    # no machine of the network draws here, whatever `playbook.local.json` names: test_picture_host covers that way
    previous_hosts = chat_model_service.config.settings.image.hosts
    chat_model_service.config.settings.image.hosts = []
    results = []
    try:
        results.append(run())
    finally:
        chat_model_service.config.settings.image.hosts = previous_hosts
        chat_model_service.config.settings.lmstudio_base_url = previous_url
        image_generation_service.set_picture_maker(previous_maker)
        image_generation_service.set_machine_state_reader(previous_reader)
        image_generation_service.CACHE_DIR = previous_cache
        language_model_host_service.set_command_runner(previous_host)
        language_model_host_service.LMS_PATH = previous_path
        language_model_host_service._PAUSE_AFTER_UNLOAD_S = previous_pause

    return results, drawn


def test_a_scene_is_drawn_with_the_gpu_freed_and_the_language_model_loaded_again():
    host = _FakeHost([WORKER])
    results, drawn = _with_fakes(host, lambda: image_generation_service.build_generated_scene(
        "a person at a window looking at a letter box, thinking"))
    picture = results[0]
    harness.check("the best scene model drew it with no language model loaded",
                  len(drawn) == 1 and drawn[0][0] == "iris" and drawn[0][3] == [], str(drawn))
    harness.check("the picture is a file with Iris's credit", Path(picture.path).is_file() and "Iris" in picture.credit,
                  str(picture))
    harness.check("the language model is loaded again as it was",
                  host.loaded == [{**WORKER}] and host.commands[-1][:2] == ["load", "qwen3.6-35b-a3b-mtp"]
                  and "183040" in host.commands[-1], str(host.commands))


def test_a_made_object_is_drawn_by_the_best_model_with_the_gpu_freed_never_by_the_cpu_model_defect():
    # Defect: with the program's own language model loaded, a `make:` object went to the small model on the CPU, since
    # the GPU counted as busy; the owner: the program holds that memory itself and must unload what the current step
    # does not use, so a fallback for memory should never happen. Fix: the GPU is freed for the drawing, the best
    # model draws, and the language model is loaded again after it.
    host = _FakeHost([WORKER])
    original_reader = image_generation_service._machine_state_reader
    all_models = frozenset({"zimage", "iris", "klein", "sdxs"})
    cutout_model = image_generation_service.image_cutout_service.MODEL_PATH
    image_generation_service.image_cutout_service.MODEL_PATH = (
        image_generation_service.config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx")

    def draw_object():
        image_generation_service.set_machine_state_reader(lambda: MachineStateSnapshot(
            is_language_model_loaded=bool(host.loaded), unused_memory_gb=2.0 if host.loaded else 24.0,
            installed_model_names=all_models))
        return image_generation_service.build_generated_cutout("ship lantern")

    try:
        _, drawn = _with_fakes(host, draw_object)
    except PictureNotMadeError:
        drawn = None
    finally:
        image_generation_service.set_machine_state_reader(original_reader)
        image_generation_service.image_cutout_service.MODEL_PATH = cutout_model
    harness.check("the first model asked to draw the object was Z-Image, on the GPU, with no language model loaded",
                  drawn is not None and drawn[0][0] == "zimage" and drawn[0][1] == "mps" and drawn[0][3] == [],
                  str(drawn))
    harness.check("the language model is loaded again as it was", host.loaded == [{**WORKER}], str(host.loaded))


def test_a_model_another_program_holds_on_this_mac_is_never_unloaded_for_a_picture_defect():
    # Defect: with every worker calling the MacBook's LM Studio, a picture still unloaded whatever this Mac's LM Studio
    # held, which was another project's model in the middle of its run. Fix: this Mac's models are unloaded only when a
    # worker of the program calls them; otherwise the object goes to the CPU model and the scene picture is refused.
    host = _FakeHost([WORKER])
    cutout_model = image_generation_service.image_cutout_service.MODEL_PATH
    image_generation_service.image_cutout_service.MODEL_PATH = (
        image_generation_service.config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx")
    refusals: list[str] = []

    def draw_both():
        try:
            image_generation_service.build_generated_cutout("tin kettle")
        except PictureNotMadeError:
            pass                    # the fake draws a plain square on white, which no cut-out keeps; only who drew it counts
        try:
            image_generation_service.build_generated_scene("a quiet harbour at dawn")
        except PictureNotMadeError as refused:
            refusals.append(refused.detail)

    try:
        _, drawn = _with_fakes(host, draw_both, worker_base_url="http://192.0.2.30:1234/v1")
    finally:
        image_generation_service.image_cutout_service.MODEL_PATH = cutout_model
    harness.check("nothing is unloaded or loaded on this Mac",
                  not any(command[0] in ("unload", "load") for command in host.commands) and host.loaded == [WORKER],
                  str(host.commands))
    harness.check("the object is drawn by the CPU model beside the held model",
                  [(entry[0], entry[1]) for entry in drawn] == [("sdxs", "cpu")], str(drawn))
    harness.check("the scene picture is refused naming the other program's model",
                  refusals and "another program's language model" in refusals[0], str(refusals))


def test_no_description_is_written_for_a_scene_no_model_can_draw_now_defect():
    # Defect: with another program's model on this Mac's GPU, the picture writer described an opening picture and its
    # critic judged it, and only then was the picture found impossible to draw: two worker calls for nothing. Fix: the
    # program decides first whether a model can draw now, and asks the picture writer only then.
    host = _FakeHost([WORKER])
    described: list[str] = []
    old_describer = image_generation_service.set_picture_describer(
        lambda words, draws: described.append(words) or "a described harbour")
    refusals: list[str] = []

    def draw_scene():
        try:
            image_generation_service.build_generated_scene("a harbour no one drew before")
        except PictureNotMadeError as refused:
            refusals.append(refused.detail)

    try:
        _with_fakes(host, draw_scene, worker_base_url="http://192.0.2.30:1234/v1")
    finally:
        image_generation_service.set_picture_describer(old_describer)
    harness.check("the picture is refused", len(refusals) == 1, str(refusals))
    harness.check("the picture writer was never asked", described == [], str(described))


def test_the_image_model_leaves_the_gpu_before_the_language_model_returns_defect():
    # Defect: a made object's drawing never released the image model, so Z-Image's 16.5 GB stayed on the GPU while the
    # language model was loaded again beside it: two models on the GPU at once, the Mac at 100 MB free. Fix: the image
    # model is released inside the freed-GPU block, before the language model is loaded again.
    host = _FakeHost([WORKER])
    held_when_released = []
    original_release = image_generation_service.release_image_model
    image_generation_service.release_image_model = lambda: held_when_released.append(
        [entry["identifier"] for entry in host.loaded])
    original_reader = image_generation_service._machine_state_reader
    cutout_model = image_generation_service.image_cutout_service.MODEL_PATH
    image_generation_service.image_cutout_service.MODEL_PATH = (
        image_generation_service.config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx")

    def draw_object():
        image_generation_service.set_machine_state_reader(lambda: MachineStateSnapshot(
            is_language_model_loaded=bool(host.loaded), unused_memory_gb=2.0 if host.loaded else 24.0,
            installed_model_names=frozenset({"zimage", "iris", "klein", "sdxs"})))
        return image_generation_service.build_generated_cutout("wooden spoon")

    try:
        _with_fakes(host, draw_object)
    finally:
        image_generation_service.release_image_model = original_release
        image_generation_service.set_machine_state_reader(original_reader)
        image_generation_service.image_cutout_service.MODEL_PATH = cutout_model
    harness.check("the image model was released while no language model was loaded",
                  held_when_released and held_when_released[0] == [], str(held_when_released))
    harness.check("and the language model is loaded again after", host.loaded == [{**WORKER}], str(host.loaded))


def test_a_place_with_no_photo_is_drawn_whole_by_the_image_model_as_scene_defect():
    # Defect: a photo search brought a food court for "kitchen counter", casting refused it, and the repair was told to
    # take the background out, so a motion scene of three small things stood on a plain colour in a mostly empty tall
    # frame. Fix: `scene:<words>` is a place the image model draws whole, and the repair offers it.
    original = image_generation_service.build_generated_scene
    seen = []
    image_generation_service.build_generated_scene = lambda words: (seen.append(words), GeneratedPictureResult(
        path="/tmp/kitchen.png", credit=""))[1]
    try:
        report = ValidationReport(subject="s03")
        path = picture_source_service.resolve_look(source="scene:Kitchen Counter", report=report, credit_list=[])
        harness.check("the place is drawn from its plain words", path == "/tmp/kitchen.png" and seen == ["kitchen counter"],
                      f"{path} {seen}")
        harness.check("scene: names a picture", picture_source_service.is_picture_name("scene:kitchen counter"))

        def refuse(words):
            raise PictureRefusedError(detail="the critic refused it", fix="choose another place")
        image_generation_service.build_generated_scene = refuse
        refused = ValidationReport(subject="s03")
        harness.check("a refused place gives no file and the critic's reason", picture_source_service.resolve_look(
            source="scene:kitchen counter", report=refused, credit_list=[]) is None
            and "PICTURE_REFUSED" in harness.codes(refused), str(refused.as_dict()))
    finally:
        image_generation_service.build_generated_scene = original
    drawn = []
    image_generation_service.build_generated_scene = lambda words: (drawn.append(words), GeneratedPictureResult(
        path="/tmp/street.png", credit=""))[1]
    try:
        map_report = ValidationReport(subject="s05")
        harness.check("a drawn map is refused with the map template as the way, and nothing is drawn",
                      picture_source_service.resolve_look(source="scene:simple map of Turkey", report=map_report,
                                                          credit_list=[]) is None
                      and harness.codes(map_report) == {"SCENE_MAP"} and "`map` template" in map_report.findings[0].fix
                      and not drawn, str(map_report.as_dict()))
        street = ValidationReport(subject="s05")
        picture_source_service.resolve_look(source="scene:busy street", report=street, credit_list=[])
        harness.check("a place that is not a map is drawn", drawn == ["busy street"] and street.ok, str(drawn))
    finally:
        image_generation_service.build_generated_scene = original
    fix = scene_validator._build_recast_fix({"id": "background-animation-1", "look": "scenery:kitchen counter"})
    harness.check("a background no photo shows is offered as a drawn place", "`scene:kitchen counter`" in fix, fix)


def test_the_language_models_lm_studio_holds_are_read_with_what_loads_them_again():
    embedding = {"type": "embedding", "modelKey": "nomic-embed", "identifier": "nomic-embed", "contextLength": 2048}
    host = _FakeHost([WORKER, embedding])
    results, _ = _with_fakes(host, language_model_host_service.read_loaded_models)
    expected = [LoadedLanguageModel(model_key="qwen3.6-35b-a3b-mtp", identifier="qwen3.6-35b-a3b-mtp",
                                    context_length=183040, parallel=1)]
    harness.check("only the language model is read, with its key, name, context and parallel count",
                  results[0] == expected, str(results[0]))


def test_a_scene_a_lower_model_drew_is_drawn_again_by_the_best_model_defect():
    # Defect: the cache was searched across every installed model, so the opening picture Iris drew yesterday for the same
    # words came back after Z-Image became the default, and the owner asked why the first image was not Z-Image's. Fix:
    # only the best installed model's own picture is served from the cache.
    host = _FakeHost([WORKER])
    words = "a hand holding a crisp banknote in a shop"

    def run():
        image_generation_service.build_generated_scene(words)              # only Iris is installed: Iris draws it
        image_generation_service.set_machine_state_reader(lambda: MachineStateSnapshot(
            is_language_model_loaded=bool(host.loaded), unused_memory_gb=2.0 if host.loaded else 24.0,
            installed_model_names=frozenset({"zimage", "iris"})))
        image_generation_service.build_generated_scene(words)              # Z-Image is installed now
        image_generation_service.build_generated_scene(words)              # and its own picture is served

    _, drawn = _with_fakes(host, run)
    harness.check("Iris drew it first, Z-Image drew it again, and its picture is then served from the cache",
                  [entry[0] for entry in drawn] == ["iris", "zimage"], str([entry[0] for entry in drawn]))


def test_a_scene_drawn_before_is_served_again_without_touching_the_language_model():
    host = _FakeHost([WORKER])
    words = "a flooded kitchen floor under a dripping ceiling"

    def twice():
        image_generation_service.build_generated_scene(words)
        commands_after_first = len(host.commands)
        image_generation_service.build_generated_scene(words)

        return commands_after_first, len(host.commands)

    (counts,), drawn = _with_fakes(host, twice)
    harness.check("the second call draws nothing and sends no command", len(drawn) == 1 and counts[0] == counts[1],
                  str(counts))


def test_a_language_model_loaded_again_after_a_failed_drawing_and_the_failure_is_kept():
    host = _FakeHost([WORKER])

    def run():
        image_generation_service.set_picture_maker(lambda spec, device, prompt: (_ for _ in ()).throw(
            RuntimeError("no memory")))
        try:
            image_generation_service.build_generated_scene("a thing")
        except RuntimeError as failed:
            return str(failed)

        return ""

    (message,), _drawn = _with_fakes(host, run)
    harness.check("the error reaches the caller and the worker is back",
                  message == "no memory" and [entry["identifier"] for entry in host.loaded] == [WORKER["identifier"]],
                  message + str(host.loaded))


def test_no_scene_model_installed_leaves_the_language_model_alone_and_refuses_by_name():
    host = _FakeHost([WORKER])
    drawn_error: list[str] = []

    def run():
        previous = image_generation_service.set_machine_state_reader(lambda: MachineStateSnapshot(
            is_language_model_loaded=True, unused_memory_gb=1.0, installed_model_names=frozenset({"sdxs"})))
        try:
            image_generation_service.build_generated_scene("a thing")
        except PictureNotMadeError as refused:
            drawn_error.append(refused.detail)
        finally:
            image_generation_service.set_machine_state_reader(previous)

    _with_fakes(host, run)
    harness.check("refused by name, and the worker is loaded again",
                  drawn_error and "no image model can draw" in drawn_error[0]
                  and [entry["identifier"] for entry in host.loaded] == [WORKER["identifier"]],
                  str(drawn_error) + str(host.loaded))


def test_a_model_held_with_lm_studios_own_defaults_is_loaded_again_as_the_worker_asks_defect():
    # Defect: with every role on one model the program loaded nothing itself, so after an unload LM Studio loaded the
    # model by itself with its saved defaults, 160,000 tokens and 4 slots (about 26 GB of the Mac's 32), and its draft
    # decoder then failed for want of memory: a scene designer's call of 20 minutes ended as a failed call and blocked
    # scene 3, twice. Fix: the program loads the model with the worker's window and one slot, and loads it again when
    # it is held with other settings.
    asked = {"type": "llm", "modelKey": "qwen3.6-35b-a3b-mtp", "identifier": "qwen3.6-35b-a3b-mtp",
             "contextLength": 65536, "parallel": 1}
    empty_host = _FakeHost([])
    _with_fakes(empty_host, lambda: language_model_host_service.ensure_model_loaded("qwen3.6-35b-a3b-mtp", 65536))
    harness.check("nothing held: the model is loaded with the worker's window and one slot, not by LM Studio's defaults",
                  empty_host.loaded == [asked], str(empty_host.commands) + str(empty_host.loaded))
    defaults_host = _FakeHost([{**asked, "contextLength": 160000, "parallel": 4}])
    _with_fakes(defaults_host, lambda: language_model_host_service.ensure_model_loaded("qwen3.6-35b-a3b-mtp", 65536))
    harness.check("held with 160,000 tokens and 4 slots: unloaded, then loaded as asked",
                  [command[0] for command in defaults_host.commands] == ["ps", "unload", "load"]
                  and defaults_host.loaded == [asked], str(defaults_host.commands) + str(defaults_host.loaded))
    asked_host = _FakeHost([asked])
    _with_fakes(asked_host, lambda: language_model_host_service.ensure_model_loaded("qwen3.6-35b-a3b-mtp", 65536))
    harness.check("held as asked: left alone", [command[0] for command in asked_host.commands] == ["ps"],
                  str(asked_host.commands))


def test_a_run_on_one_model_still_loads_it_as_asked_on_this_macs_lm_studio_defect():
    # the same defect, through the function every worker's call goes through: it returned at once when the roles used
    # one model
    empty_host = _FakeHost([])
    previous_url = chat_model_service.config.settings.lmstudio_base_url
    chat_model_service.config.settings.lmstudio_base_url = "http://localhost:1234/v1"
    try:
        _with_fakes(empty_host, lambda: chat_model_service.prepare_role_model("storyboarder"))
    finally:
        chat_model_service.config.settings.lmstudio_base_url = previous_url
    window = chat_model_service.config.settings.resolve_model_for("storyboarder").num_ctx
    harness.check("the storyboarder's model is loaded with its window and one slot",
                  len(empty_host.loaded) == 1 and empty_host.loaded[0]["contextLength"] == window
                  and empty_host.loaded[0]["parallel"] == 1, str(empty_host.loaded))


def test_a_worker_on_another_model_swaps_the_held_model_out_first():
    # The owner asked for GLM-4.7-Flash, a text-only model, for the workers; the workers who judge pictures need a model
    # that sees, and asked for by name LM Studio would load it beside the first one. Fix: before a worker's call, d2v
    # unloads whatever else is held and loads the worker's model, one in memory at a time.
    host = _FakeHost([{**WORKER, "modelKey": "zai-org/glm-4.7-flash", "identifier": "zai-org/glm-4.7-flash"}])
    _with_fakes(host, lambda: language_model_host_service.ensure_model_loaded("qwen3.6-35b-a3b-mtp", 65536))
    harness.check("the text model is unloaded, then the seeing model is loaded with the worker's window and one slot",
                  [command[0] for command in host.commands] == ["ps", "unload", "load"]
                  and host.loaded == [{"type": "llm", "modelKey": "qwen3.6-35b-a3b-mtp",
                                       "identifier": "qwen3.6-35b-a3b-mtp", "contextLength": 65536, "parallel": 1}],
                  str(host.commands) + str(host.loaded))
    commands_before = len(host.commands)
    _with_fakes(host, lambda: language_model_host_service.ensure_model_loaded("qwen3.6-35b-a3b-mtp", 65536))
    harness.check("a model already held is left as it is", [c[0] for c in host.commands[commands_before:]] == ["ps"],
                  str(host.commands[commands_before:]))
