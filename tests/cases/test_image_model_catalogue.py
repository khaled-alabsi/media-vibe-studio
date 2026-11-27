"""The image models are read from `image-models.json` with what each can draw; a machine keeps the ones its settings
allow; a picture is drawn by the best model that can draw what it needs; an mflux model draws through its own command.
No test loads an image model: the mflux command is a small script that writes a picture."""

import json
import stat
import sys
import tempfile
from pathlib import Path

from support import harness

from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import MachineStateSnapshot
from models.image_model_spec import PictureNeedRequest
from services import asset_fetch_service
from services import image_generation_service
from services import image_model_catalogue_service

CATALOGUE = image_model_catalogue_service.load_catalogue()
ALL_MODELS = frozenset(spec.name for spec in CATALOGUE)
# writes a 64 x 64 red PNG to the path after --output, as an mflux command writes its picture
FAKE_MFLUX_SCRIPT = f"""#!{sys.executable}
import sys
from PIL import Image
Image.new("RGB", (64, 64), "red").save(sys.argv[sys.argv.index("--output") + 1])
"""
FAILING_MFLUX_SCRIPT = f"""#!{sys.executable}
import sys
print("model not found", file=sys.stderr)
sys.exit(3)
"""


def _build_state(unused_memory_gb: float,
                 is_language_model_loaded: bool = False,
                 installed: frozenset[str] = ALL_MODELS) -> MachineStateSnapshot:
    return MachineStateSnapshot(is_language_model_loaded=is_language_model_loaded,
                                unused_memory_gb=unused_memory_gb,
                                installed_model_names=installed)


def _write_catalogue(entry_list: list[dict]) -> Path:
    path = Path(tempfile.mkdtemp()) / "image-models.json"
    path.write_text(json.dumps({"models": entry_list}), encoding="utf-8")

    return path


def _write_command(script: str) -> Path:
    path = Path(tempfile.mkdtemp()) / "fake-mflux"
    path.write_text(script, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)

    return path


def _find_listed_entry(name: str) -> dict:
    listed = json.loads(image_model_catalogue_service.CATALOGUE_FILE.read_text(encoding="utf-8"))["models"]

    return next(entry for entry in listed if entry["name"] == name)


def test_the_model_list_file_reads_into_models_best_first():
    harness.check("the file lists Z-Image, Iris-3B, klein and SDXS, the best quality first",
                  [spec.name for spec in CATALOGUE] == ["zimage", "iris", "klein", "sdxs"],
                  str([s.name for s in CATALOGUE]))
    iris = next(spec for spec in CATALOGUE if spec.name == "iris")
    klein = next(spec for spec in CATALOGUE if spec.name == "klein")
    harness.check("Iris-3B runs through mflux at 1024 px, words only",
                  (iris.runner, iris.mflux_command, iris.side_px, iris.can_take_reference_picture)
                  == ("mflux", "mflux-generate-iris", 1024, False), str(iris))
    harness.check("klein runs through diffusers and takes a reference picture",
                  (klein.runner, klein.pipeline_class, klein.can_take_reference_picture)
                  == ("diffusers", "Flux2KleinPipeline", True), str(klein))


def test_a_wrong_model_entry_is_refused_by_name():
    iris_entry = _find_listed_entry(name="iris")
    misspelled_entry = {**iris_entry, "sidePixels": 512}
    no_command_entry = {key: value for key, value in iris_entry.items() if key != "mfluxCommand"}
    unknown_draws_entry = {**iris_entry, "draws": ["diagram"]}
    for entry, expected in ((misspelled_entry, "sidePixels"), (no_command_entry, "mfluxCommand"),
                            (unknown_draws_entry, "draws")):
        try:
            image_model_catalogue_service.load_catalogue(path=_write_catalogue(entry_list=[entry]))
            harness.check(f"an entry with a wrong {expected} is refused", False)
        except ValueError as error:
            harness.check(f"an entry with a wrong {expected} is refused naming it",
                          expected in str(error) and "iris" in str(error), str(error))
    try:
        image_model_catalogue_service.load_catalogue(path=_write_catalogue(entry_list=[iris_entry, iris_entry]))
        harness.check("a model listed twice is refused", False)
    except ValueError as error:
        harness.check("a model listed twice is refused naming it", "iris" in str(error), str(error))


def test_settings_keep_only_the_named_models():
    select = image_model_catalogue_service.select_allowed_models
    harness.check("no names keep every listed model", select(catalogue=CATALOGUE, allowed_names=[]) == CATALOGUE)
    harness.check("named models are kept in quality order, the rest dropped",
                  [spec.name for spec in select(catalogue=CATALOGUE, allowed_names=["sdxs", "iris"])]
                  == ["iris", "sdxs"])
    try:
        select(catalogue=CATALOGUE, allowed_names=["sdxl"])
        harness.check("a name the file does not list is refused", False)
    except ValueError as error:
        harness.check("a name the file does not list is refused naming it and the listed ones",
                      "sdxl" in str(error) and "klein" in str(error), str(error))


def test_fetch_assets_off_macos_leaves_out_the_models_only_apples_mlx_runs_defect():
    # Defect: on Windows, `fetch-assets` with no model named downloaded Iris-3B (7.5 GB), which runs on Apple's MLX
    # only and can never draw there. Fix: off macOS an mflux model is fetched only when its name is given.
    mflux_repositories = {spec.repository for spec in CATALOGUE if spec.runner == "mflux"}
    on_windows = {repository for repository, _patterns
                  in asset_fetch_service._list_models_to_fetch(image_model_names=None, platform_name="win32")}
    on_macos = {repository for repository, _patterns
                in asset_fetch_service._list_models_to_fetch(image_model_names=None, platform_name="darwin")}
    named_on_windows = {repository for repository, _patterns
                        in asset_fetch_service._list_models_to_fetch(image_model_names=["iris"], platform_name="win32")}
    harness.check("the catalogue holds an mflux model to leave out", bool(mflux_repositories))
    harness.check("off macOS no mflux model is fetched unasked", not on_windows & mflux_repositories, str(on_windows))
    harness.check("off macOS the diffusers models are still fetched",
                  {spec.repository for spec in CATALOGUE if spec.runner == "diffusers"} <= on_windows, str(on_windows))
    harness.check("on macOS every mflux model is fetched", mflux_repositories <= on_macos, str(on_macos))
    harness.check("off macOS an mflux model named by the user is fetched",
                  image_generation_service.find_model(name="iris").repository in named_on_windows,
                  str(named_on_windows))


def test_the_model_is_chosen_by_what_the_picture_needs():
    choose = image_generation_service.choose_model
    one_thing = image_generation_service.MAKE_NEED
    scene = PictureNeedRequest(draws="scene")
    same_person = PictureNeedRequest(draws="scene", needs_reference_picture=True)
    free_gpu = _build_state(unused_memory_gb=30.0)
    room_for_sdxs_only = _build_state(unused_memory_gb=8.0)
    busy_gpu = _build_state(unused_memory_gb=30.0, is_language_model_loaded=True)
    room_for_iris_only = _build_state(unused_memory_gb=12.0)
    harness.check("a free GPU draws one thing with the best model, Z-Image, the owner's default",
                  choose(state=free_gpu, need=one_thing)[0].name == "zimage")
    harness.check("a scene goes to the best model that draws scenes",
                  choose(state=free_gpu, need=scene)[0].name == "zimage")
    harness.check("with room for Iris-3B but not for Z-Image's 16.5 GB, Iris-3B draws",
                  choose(state=room_for_iris_only, need=one_thing)[0].name == "iris")
    harness.check("the same person from a picture goes to klein, the one that takes a reference picture",
                  choose(state=free_gpu, need=same_person) == (image_generation_service.find_model(name="klein"),
                                                               "mps"))
    harness.check("room for SDXS only draws one thing with SDXS on the GPU",
                  choose(state=room_for_sdxs_only, need=one_thing)[0].name == "sdxs")
    harness.check("a scene with room for SDXS only is drawn by nothing: SDXS draws no scenes",
                  choose(state=room_for_sdxs_only, need=scene) is None)
    harness.check("the same person beside a language model is drawn by nothing: klein does not run on the CPU",
                  choose(state=busy_gpu, need=same_person) is None)
    harness.check("a machine without Iris-3B draws one thing with klein",
                  choose(state=_build_state(unused_memory_gb=30.0, installed=frozenset({"klein", "sdxs"})),
                         need=one_thing)[0].name == "klein")


def test_an_mflux_model_draws_through_its_command():
    if sys.platform != "darwin":
        return                                  # mflux runs on Apple's MLX only, and the fake command is a `#!` script
    iris = image_generation_service.find_model(name="iris")
    working = image_model_catalogue_service._build_spec(
        entry={**_find_listed_entry(name="iris"), "mfluxCommand": str(_write_command(script=FAKE_MFLUX_SCRIPT))})
    picture = image_generation_service._draw_picture(spec=working, device="mps", prompt="a red ball")
    harness.check("the command's picture comes back", picture.size == (64, 64) and picture.getpixel((0, 0))[:3]
                  == (255, 0, 0), str(picture.size))
    failing = image_model_catalogue_service._build_spec(
        entry={**_find_listed_entry(name="iris"), "mfluxCommand": str(_write_command(script=FAILING_MFLUX_SCRIPT))})
    try:
        image_generation_service._draw_picture(spec=failing, device="mps", prompt="a red ball")
        harness.check("a failing command is refused", False)
    except PictureNotMadeError as error:
        harness.check("a failing command is refused with its exit code and last line",
                      "code 3" in error.detail and "model not found" in error.detail, error.detail)
    harness.check("the listed Iris-3B is drawn at its own size", iris.side_px == 1024)
