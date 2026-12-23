"""Ideogram 4.6 dev as the video program sees it (`ideogram` in `image-models.json`): its catalogue entry with the licence's
conditions and credit line, and when the studio picks it for a scene. Which build a machine fetches and how it draws are tested
in mvs-sp, the server that runs it."""

from __future__ import annotations

from support import harness
from support import model_server_fakes

from models.image_generation_errors import PictureNotMadeError
from models.image_model_spec import PictureNeedRequest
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


def test_the_studio_draws_its_scenes_with_ideogram_only_when_no_other_scene_model_is_served_and_never_a_thing_on_its_own():
    scene = PictureNeedRequest(draws="scene")
    harness.check("a server with Z-Image and Ideogram draws the scene with Z-Image",
                  _choose_listed(model_names=["zimage", "ideogram"], need=scene) == "zimage")
    harness.check("a server with only Ideogram draws the scene with it",
                  _choose_listed(model_names=["ideogram"], need=scene) == "ideogram")
    harness.check("a server with only Ideogram draws no thing on its own: it draws scenes",
                  _choose_listed(model_names=["ideogram"], need=image_generation_service.MAKE_NEED) is None)
