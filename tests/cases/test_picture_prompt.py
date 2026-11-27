"""The picture writer and the picture critic: before the image model draws a picture, the writer describes it in full
from the video's context, the critic (who reads the whole video) accepts it, sends it back once with its points, or
refuses the picture; the image model is told the description in place of the designer's few words."""

import dataclasses
import json
import logging
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from PIL import Image, ImageDraw

from support import fixtures as fx
from support import harness
from support import pipeline_fakes

import config
from agent_client.attempt_budget import AttemptBudget
from graph.nodes.retry_loop import attempt_request_builder
from models.image_generation_errors import PictureRefusedError
from models.image_model_spec import MachineStateSnapshot
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from models.validation_report import ValidationReport
from services import chain_dispatch_service
from services import image_cutout_service
from services import image_generation_service
from services import language_model_host_service
from services import picture_prompt_service
from services import picture_source_service
from services import run_input_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore

ANSWERS = json.loads(pipeline_fakes.ANSWERS_FILE.read_text(encoding="utf-8"))
CUTOUT_MODEL = config.PLAYBOOK_ROOT / "assets" / "downloaded" / "cutout" / "silueta.onnx"
SCENE_ID = ANSWERS["outline"]["scenes"][0]["id"]
FIRST = {"description": "A brass ship lantern with a domed top and four glass panes, its flame lit.", "note": ""}
SECOND = {"description": "A brass ship lantern with a domed top, a ring handle and four glass panes, its flame lit, "
                         "seen from the front at eye level.", "note": ""}
REVISE = {"decision": "revise", "missing": ["the ring handle the keeper carries it by"], "out_of_context": [],
          "reason": "the keeper carries it in scene 2"}
ACCEPT = {"decision": "accept", "missing": [], "out_of_context": [], "reason": "it fits the video"}
REFUSE = {"decision": "refuse", "missing": [], "out_of_context": [],
          "reason": "the video is about lighthouses, and a picnic lantern tells the viewer nothing about them"}


class _ScriptedModel(BaseChatModel):
    """Answers each call with the next answer of its list, and keeps each call's instruction and message."""

    answer_list: list = []
    call_list: list = []

    def bind_tools(self, tools: Any, **kwargs: Any) -> "_ScriptedModel":
        return self

    def _generate(self, messages: list[BaseMessage], stop=None, run_manager=None, **kwargs: Any) -> ChatResult:
        self.call_list.append({"system": str(messages[0].content), "human": str(messages[-1].content)})
        answer = self.answer_list[len(self.call_list) - 1]

        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=json.dumps(answer)))])

    @property
    def _llm_type(self) -> str:
        return "scripted-fake"


def _load_run_context(answer_list: list[dict]) -> RunContext:
    """A run folder holding the coffee story's outline and script, and a model answering `answer_list` in order."""

    tmp = Path(tempfile.mkdtemp())
    paths = fx.make_paths(tmp)
    identity = RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                           output_root=str(paths.output_root))
    store = RunStore.create(tmp / "run.json", identity, budgets={"maxAttempts": 3}, models=[])
    ctx = RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store, run_dir=tmp,
                     log=logging.getLogger("test"), budget=AttemptBudget(10, 30, 40, 60), ignore=IgnoreList(),
                     model=_ScriptedModel(answer_list=answer_list, call_list=[]))
    run_input_service.write_run_input(paths.output_root, RunInputRequest(
        topic="How a coffee order flows", document=None, duration_s=60.0, language="en",
        output_file=paths.output_root / "video.mp4"))
    for kind in ("outline", "script"):
        chain_dispatch_service.RECORD_WRITERS[kind](attempt_request_builder.build_standalone_request(ctx, kind),
                                                    ANSWERS[kind])

    return ctx


def test_a_description_sent_back_is_written_again_with_the_critics_points_and_kept_for_the_run():
    ctx = _load_run_context([FIRST, REVISE, SECOND, ACCEPT])
    describe = picture_prompt_service.build_describer(ctx=ctx, scene_id=SCENE_ID)
    description = describe("ship lantern", "one-thing")
    calls = ctx.model.call_list
    harness.check("the writer, the critic, the writer again and the critic again were asked", len(calls) == 4,
                  str(len(calls)))
    harness.check("the second description is the one drawn", description == SECOND["description"], description)
    harness.check("the writer was sent the critic's points the second time",
                  "the ring handle the keeper carries it by" in calls[2]["human"]
                  and FIRST["description"] in calls[2]["human"], calls[2]["human"][-600:])
    harness.check("the writer reads the scene it draws for; the critic reads every scene of the video",
                  f"Scene {SCENE_ID}" in calls[0]["human"]
                  and all(f"Scene {scene['id']}" in calls[1]["human"] for scene in ANSWERS["script"]["scenes"]),
                  calls[1]["human"][:600])
    harness.check("the same words in a later scene take the kept description with no model call",
                  picture_prompt_service.build_describer(ctx=ctx, scene_id=None)("ship lantern", "one-thing")
                  == SECOND["description"] and len(calls) == 4, str(len(calls)))


def test_a_picture_the_critic_refuses_is_a_finding_for_the_scene_designer_and_never_drawn():
    ctx = _load_run_context([FIRST, REFUSE])
    maker_call_list = []
    previous_maker = image_generation_service.set_picture_maker(lambda **kwargs: maker_call_list.append(kwargs))
    previous_describer = image_generation_service.set_picture_describer(
        picture_prompt_service.build_describer(ctx=ctx, scene_id=SCENE_ID))
    try:
        report = ValidationReport("motion")
        resolved = picture_source_service.resolve_picture_sources(
            scene_data={"objects": [{"id": "o1", "src": "make:picnic lantern"}]}, report=report)
    finally:
        image_generation_service.set_picture_maker(previous_maker)
        image_generation_service.set_picture_describer(previous_describer)
    harness.check("refused as PICTURE_REFUSED with the critic's reason, and nothing drawn",
                  resolved is None and harness.codes(report) == {"PICTURE_REFUSED"}
                  and "picnic lantern tells the viewer nothing" in report.render_summary() and not maker_call_list,
                  report.render_summary())
    ctx_again = dataclasses.replace(ctx, model=_ScriptedModel(answer_list=[], call_list=[]))
    try:
        picture_prompt_service.build_describer(ctx=ctx_again, scene_id=None)("picnic lantern", "one-thing")
        is_refused_again = False
    except PictureRefusedError:
        is_refused_again = True
    harness.check("the refusal is kept: a later scene asking for it is refused with no model call",
                  is_refused_again and not ctx_again.model.call_list)


def test_the_image_model_is_told_the_description_in_place_of_the_few_words_defect():
    # Defect: the image model was told only the designer's few words ("a price tag, studio photo, ..."), and drew
    # pictures the owner called stupid and senseless. Fix: it is told the picture writer's full description, with the
    # program's own background words after it.
    prompt_list = []

    def draw(spec, device, prompt):
        prompt_list.append(prompt)
        picture = Image.new("RGB", (512, 512), (250, 250, 250))
        ImageDraw.Draw(picture).ellipse((110, 110, 400, 400), fill="#884422")
        return picture

    previous_maker = image_generation_service.set_picture_maker(draw)
    previous_reader = image_generation_service.set_machine_state_reader(lambda: MachineStateSnapshot(
        is_language_model_loaded=True, unused_memory_gb=1.0, installed_model_names=frozenset({"sdxs"})))
    previous_describer = image_generation_service.set_picture_describer(lambda words, draws: SECOND["description"])
    previous_cache, previous_cutout = image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH
    image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH = Path(tempfile.mkdtemp()), CUTOUT_MODEL
    # freeing the GPU for a picture goes through `lms`: a test never reaches the real LM Studio, which a run may use
    previous_host = language_model_host_service.set_command_runner(
        lambda arguments, timeout_s: subprocess.CompletedProcess(arguments, 0, "[]", ""))
    # no machine of the network draws here, whatever `playbook.local.json` names: test_picture_host covers that way
    previous_hosts = image_generation_service.config.settings.image.hosts
    image_generation_service.config.settings.image.hosts = []
    try:
        image_generation_service.build_generated_cutout(words="ship lantern")
    finally:
        image_generation_service.config.settings.image.hosts = previous_hosts
        language_model_host_service.set_command_runner(previous_host)
        image_generation_service.set_picture_maker(previous_maker)
        image_generation_service.set_machine_state_reader(previous_reader)
        image_generation_service.set_picture_describer(previous_describer)
        image_generation_service.CACHE_DIR, image_cutout_service.MODEL_PATH = previous_cache, previous_cutout
    harness.check("the prompt opens with the description and ends with the program's background words",
                  len(prompt_list) == 1 and prompt_list[0].startswith(SECOND["description"].rstrip("."))
                  and prompt_list[0].endswith("isolated on a plain white background, centred, whole object visible, "
                                              "no shadow"), str(prompt_list))


def test_a_render_that_promises_no_model_call_draws_from_the_words_when_nothing_was_described():
    ctx = _load_run_context([])
    describe = picture_prompt_service.build_describer(ctx=ctx, scene_id=SCENE_ID, can_call_model=False)
    harness.check("no description and no model call", describe("ship lantern", "one-thing") is None
                  and not ctx.model.call_list)
