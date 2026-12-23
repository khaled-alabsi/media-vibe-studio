"""Ideogram 4.6 dev as the video program sees it (`ideogram` in `image-models.json`): its catalogue entry with the licence's
conditions and credit line, the build a Mac and an NVIDIA machine each fetch, and when the studio picks it for a scene. How it
draws is tested in mvs-sp, the server that runs it."""

from __future__ import annotations

from support import harness
from support import model_server_fakes

from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import PictureNeedRequest
from services import asset_fetch_service
from services import image_generation_service
from services import model_endpoint_client

CREDIT_LINE = "Picture made by Ideogram 4.6 dev (Ideogram), Ideogram 4.6 Non-Commercial Model Agreement"


def _choose_listed(model_names: list[str],
                   need: PictureNeedRequest) -> str | None:
    with model_server_fakes.serving_picture_models(model_names=model_names):
        endpoint = model_endpoint_client.find_endpoints(kind="image")[0]
        try:
            return image_generation_service._choose_server_model(endpoint=endpoint, need=need).name
        except PictureNotMadeError:
            return None


def test_the_catalogue_lists_ideogram_with_the_licences_conditions_and_the_credit_line():
    spec = image_generation_service.find_model(name="ideogram")
    others = [other for other in image_generation_service.MODEL_LIST if other.name != "ideogram"]
    harness.check("it runs through Ideogram's package, takes reference pictures and keeps the first picture's size",
                  (spec.runner, spec.can_take_reference_picture, spec.follows_reference_size) == ("ideogram", True, True),
                  str(spec))
    harness.check("it draws with the preset's 12 steps and no guidance", (spec.steps, spec.guidance) == (12, 0.0), str(spec))
    harness.check("its weights are gated on Hugging Face", spec.is_gated is True)
    harness.check("the Mac's build is fp8 and the NVIDIA machine's build is nf4",
                  (spec.repository, spec.cuda_repository)
                  == ("ideogram-ai/Ideogram-4.6-dev-fp8", "ideogram-ai/Ideogram-4.6-dev-nf4"), str(spec))
    harness.check("its credit line is the owner's", spec.credit == CREDIT_LINE, spec.credit)
    harness.check("its licence is named and its conditions say the revenue limit, the model service and the notice",
                  spec.licence == "Ideogram 4.6 Non-Commercial Model Agreement"
                  and all(part in spec.conditions for part in ("US$1,000,000", "model service", "separate agreement", "notice")),
                  spec.conditions)
    harness.check("the studio's own pictures never choose it: every other model ranks above it",
                  all(other.quality > spec.quality for other in others), str([(s.name, s.quality) for s in others]))
    harness.check("its memory and time are not recorded, since nothing was measured on the owner's Mac",
                  (spec.gpu_memory_gb, spec.seconds_per_picture) == (None, None))


def test_a_mac_loads_the_fp8_build_and_every_other_machine_the_nf4_build_and_a_model_with_one_build_loads_it_everywhere():
    spec = image_generation_service.find_model(name="ideogram")
    klein = image_generation_service.find_model(name="klein")
    find_build = image_generation_service.find_build_repository
    harness.check("a Mac loads fp8", find_build(spec=spec, platform_name="darwin") == "ideogram-ai/Ideogram-4.6-dev-fp8")
    harness.check("Windows and Linux load nf4", find_build(spec=spec, platform_name="win32")
                  == find_build(spec=spec, platform_name="linux") == "ideogram-ai/Ideogram-4.6-dev-nf4")
    harness.check("klein, with one build, loads it on both",
                  find_build(spec=klein, platform_name="darwin") == find_build(spec=klein, platform_name="win32")
                  == klein.repository)


def test_a_fetch_without_a_name_never_downloads_ideogram_and_a_fetch_with_its_name_downloads_the_machines_build():
    unasked = {repository for repository, _ in asset_fetch_service._list_models_to_fetch(image_model_names=None,
                                                                                         platform_name="darwin")}
    harness.check("no name: neither build is fetched, since it is gated, 14 to 21 GB and non-commercial",
                  not unasked & {"ideogram-ai/Ideogram-4.6-dev-fp8", "ideogram-ai/Ideogram-4.6-dev-nf4"}, str(unasked))
    named_on_mac = asset_fetch_service._list_models_to_fetch(image_model_names=["ideogram"], platform_name="darwin")
    named_on_windows = asset_fetch_service._list_models_to_fetch(image_model_names=["ideogram"], platform_name="win32")
    patterns = ("transformer/*", "vae/*", "text_encoder/*", "tokenizer/*")
    harness.check("named on a Mac: the fp8 build with its four folders",
                  ("ideogram-ai/Ideogram-4.6-dev-fp8", patterns) in named_on_mac, str(named_on_mac))
    harness.check("named on Windows: the nf4 build with its four folders",
                  ("ideogram-ai/Ideogram-4.6-dev-nf4", patterns) in named_on_windows, str(named_on_windows))


def test_the_studio_draws_its_scenes_with_ideogram_only_when_no_other_scene_model_is_served_and_never_a_thing_on_its_own():
    scene = PictureNeedRequest(draws="scene")
    harness.check("a server with Z-Image and Ideogram draws the scene with Z-Image",
                  _choose_listed(model_names=["zimage", "ideogram"], need=scene) == "zimage")
    harness.check("a server with only Ideogram draws the scene with it",
                  _choose_listed(model_names=["ideogram"], need=scene) == "ideogram")
    harness.check("a server with only Ideogram draws no thing on its own: it draws scenes",
                  _choose_listed(model_names=["ideogram"], need=image_generation_service.MAKE_NEED) is None)
