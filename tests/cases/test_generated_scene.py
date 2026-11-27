"""A video's opening picture is a whole scene drawn by the best scene model of the image model server
(`providers.image.url`). The server and its image model are stand-ins: no test loads a model."""

import tempfile
from pathlib import Path

from PIL import Image

from support import harness
from support import model_server_fakes

import config
from models.image_generation_errors import PictureNotMadeError, PictureRefusedError
from models.image_model_spec import GeneratedPictureResult
from models.validation_report import ValidationReport
from services import image_generation_service
from services import picture_source_service
from validators import scene_validator

IRIS_ONLY = ["iris", "sdxs"]


def _with_fakes(run,
                model_names: list[str] | None = None) -> tuple[list, list]:
    """Run `run()` with an image model server that lists `model_names` (every model of the catalogue when none), a fake
    picture maker that records each drawing, and a cache folder of its own."""

    drawn: list = []

    def maker(spec, device, prompt):
        drawn.append((spec.name, device, prompt))

        return Image.new("RGB", (64, 64), "#3366aa")

    previous_maker = image_generation_service.set_picture_maker(maker)
    previous_cache = image_generation_service.CACHE_DIR
    image_generation_service.CACHE_DIR = Path(tempfile.mkdtemp())
    results = []
    try:
        with model_server_fakes.serving_picture_models(model_names=model_names):
            results.append(run())
    finally:
        image_generation_service.set_picture_maker(previous_maker)
        image_generation_service.CACHE_DIR = previous_cache

    return results, drawn


def test_a_scene_is_drawn_by_the_best_scene_model_the_server_lists():
    results, drawn = _with_fakes(lambda: image_generation_service.build_generated_scene(
        "a person at a window looking at a letter box, thinking"), model_names=IRIS_ONLY)
    picture = results[0]
    harness.check("the best scene model the server lists drew it, on the server",
                  len(drawn) == 1 and drawn[0][0] == "iris" and drawn[0][1] == image_generation_service.SERVER_DEVICE,
                  str(drawn))
    harness.check("the picture is a file with Iris's credit", Path(picture.path).is_file() and "Iris" in picture.credit,
                  str(picture))


def test_no_description_is_written_for_a_scene_no_server_is_named_for_defect():
    # Defect: the picture writer described an opening picture and its critic judged it, and only then was the picture found
    # impossible to draw: two worker calls for nothing. Fix: the program decides first whether a server can draw, and asks
    # the picture writer only then.
    described: list[str] = []
    old_describer = image_generation_service.set_picture_describer(
        lambda words, draws: described.append(words) or "a described harbour")
    refusals: list[str] = []
    saved_providers = config.settings.providers
    config.settings.providers = config.Settings(**{"providers": {}}).providers
    try:
        try:
            image_generation_service.build_generated_scene("a harbour no one drew before")
        except PictureNotMadeError as refused:
            refusals.append(refused.detail)
    finally:
        image_generation_service.set_picture_describer(old_describer)
        config.settings.providers = saved_providers
    harness.check("the picture is refused, naming the setting to set",
                  len(refusals) == 1 and "providers.image.url" in refusals[0], str(refusals))
    harness.check("the picture writer was never asked", described == [], str(described))


def test_a_scene_a_lower_model_drew_is_drawn_again_by_the_best_model_defect():
    # Defect: the cache was searched across every model, so the opening picture Iris drew yesterday for the same words came
    # back after Z-Image became the default, and the owner asked why the first image was not Z-Image's. Fix: only the best
    # listed model's own picture is served from the cache.
    words = "a hand holding a crisp banknote in a shop"
    drawn: list = []

    def maker(spec, device, prompt):
        drawn.append(spec.name)

        return Image.new("RGB", (64, 64), "#3366aa")

    previous_maker = image_generation_service.set_picture_maker(maker)
    previous_cache = image_generation_service.CACHE_DIR
    image_generation_service.CACHE_DIR = Path(tempfile.mkdtemp())
    try:
        with model_server_fakes.serving_picture_models(model_names=IRIS_ONLY):
            image_generation_service.build_generated_scene(words)                  # only Iris is served: Iris draws it
        with model_server_fakes.serving_picture_models(model_names=["zimage", "iris"]):
            image_generation_service.build_generated_scene(words)                  # Z-Image is served now
            image_generation_service.build_generated_scene(words)                  # and its own picture is kept
    finally:
        image_generation_service.set_picture_maker(previous_maker)
        image_generation_service.CACHE_DIR = previous_cache
    harness.check("Iris drew it first, Z-Image drew it again, and its picture is then served from the cache",
                  drawn == ["iris", "zimage"], str(drawn))


def test_a_scene_drawn_before_is_served_again_without_drawing():
    words = "a flooded kitchen floor under a dripping ceiling"

    def twice():
        first = image_generation_service.build_generated_scene(words)

        return first, image_generation_service.build_generated_scene(words)

    (pair,), drawn = _with_fakes(twice)
    harness.check("the second call draws nothing and gives the same file", len(drawn) == 1 and pair[0].path == pair[1].path,
                  str(drawn))


def test_a_failed_drawing_reaches_the_caller_with_its_reason():
    def run():
        image_generation_service.set_picture_maker(lambda spec, device, prompt: (_ for _ in ()).throw(
            RuntimeError("no memory")))
        try:
            image_generation_service.build_generated_scene("a thing")
        except RuntimeError as failed:
            return str(failed)

        return ""

    (message,), _drawn = _with_fakes(run)
    harness.check("the error reaches the caller", message == "no memory", message)


def test_a_server_listing_no_scene_model_is_refused_by_name():
    refusals: list[str] = []

    def run():
        try:
            image_generation_service.build_generated_scene("a thing")
        except PictureNotMadeError as refused:
            refusals.append(refused.detail)

    _with_fakes(run, model_names=["not-a-model-of-the-catalogue"])
    harness.check("the refusal says the server lists no model that draws scenes",
                  refusals and "lists no model that draws" in refusals[0], str(refusals))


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
