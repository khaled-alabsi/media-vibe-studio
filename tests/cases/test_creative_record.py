"""The creative worker's answer: its structure, the rows the program ships for it, and how a proposal is cleaned before it
is kept. No model is loaded here."""

import json

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import ValidationError

from support import harness

import config
from prompts import creative_messages
from prompts import system_prompt_builder
from schemas import creative_record
from services import chain_dispatch_service
from services import creative_service
from services import harness_chat_client

SCENE_ID_LIST = ["s01-intro", "s02-agenda", "s03-order-path"]
SCENE_ANIMATION_COUNTS = {"s01-intro": 2, "s02-agenda": 1, "s03-order-path": 3}
GOOD_PROPOSAL = {"area": "content", "scene": "s03-order-path", "animation": 2, "stage": "scriptwriter",
                 "idea": "Open the scene on the cashier's own words from p002.",
                 "why": "The viewer hears the real voice before the explanation."}


def _build_proposal(**changes) -> dict:
    return {**GOOD_PROPOSAL, **changes}


def _clean(proposal_list: list[dict],
           summary: str = "three ideas") -> tuple[list[dict], list[str]]:
    return creative_service.clean_creative_answer(parsed={"proposals": proposal_list, "summary": summary},
                                                  scene_animation_counts=SCENE_ANIMATION_COUNTS)


def test_an_answer_holds_proposals_with_an_area_a_scene_an_idea_a_reason_and_the_stage_that_owns_them():
    record = creative_record.CreativeRecord(proposals=[GOOD_PROPOSAL], summary="one idea")
    proposal = record.proposals[0]
    harness.check("the fields come back as written",
                  (proposal.area, proposal.scene, proposal.animation, proposal.stage, proposal.idea, proposal.why)
                  == ("content", "s03-order-path", 2, "scriptwriter", GOOD_PROPOSAL["idea"], GOOD_PROPOSAL["why"]))
    whole = creative_record.CreativeProposal(**_build_proposal(scene="", animation=None, area="structure"))
    harness.check("an idea for the whole video has no scene and no animation", whole.scene == "" and whole.animation is None)
    harness.check("an answer with no proposal is a legal answer, with its summary",
                  creative_record.CreativeRecord(proposals=[], summary="the video is already tight").proposals == [])


def test_an_area_or_a_stage_the_worker_does_not_know_is_refused():
    for field, value in (("area", "colour"), ("stage", "planner")):
        try:
            creative_record.CreativeProposal(**_build_proposal(**{field: value}))
            harness.check(f"a {field} {value!r} is refused", False, "it parsed")
        except ValidationError:
            harness.check(f"a {field} {value!r} is refused", True)


def test_content_and_structure_belong_to_the_scriptwriter_and_design_and_position_to_the_director():
    harness.check("each area names its stage",
                  creative_record.STAGE_OF_AREA == {"content": "scriptwriter", "structure": "scriptwriter",
                                                    "design": "director", "position": "director"},
                  str(creative_record.STAGE_OF_AREA))


def test_the_creative_worker_ships_in_every_table_a_worker_needs_a_row_in():
    harness.check("a message builder for the kind", chain_dispatch_service.MESSAGE_BUILDERS.get("creative")
                  is creative_messages.build_creative_messages)
    harness.check("an answer structure for the kind",
                  chain_dispatch_service.SCHEMAS.get("creative") is creative_record.CreativeRecord)
    harness.check("the kind is called inside another step", "creative" in chain_dispatch_service.SUB_CALL_KINDS)
    harness.check("the kind writes no record of its own", "creative" not in chain_dispatch_service.RECORD_WRITERS)
    harness.check("the role exists, so it can be played by a model of its own", "creative" in config.ROLES,
                  str(config.ROLES))
    harness.check("the role is not the fact critic's", creative_service.CREATIVE_ROLE == "creative"
                  and creative_service.CREATIVE_ROLE != "critic")


def test_the_instruction_the_worker_is_sent_names_its_job_and_teaches_both_sides_of_the_judgement():
    prompt = system_prompt_builder.build_system_prompt(phase="creative", item={"outputKind": "video"})
    for part in ("proposals", "quote card", "real voice", "never an invented fact", "When not to propose",
                 "scriptwriter", "director", "content", "design", "structure", "position"):
        harness.check(f"the instruction says {part!r}", part.lower() in prompt.lower(), prompt[:200])
    harness.check("it holds the constitution every worker reads", "Constitution" in prompt)


def test_the_harness_names_the_worker_from_its_instruction_and_asks_for_no_scene():
    messages = [SystemMessage(content=system_prompt_builder.build_system_prompt(phase="creative",
                                                                                item={"outputKind": "video"})),
                HumanMessage(content="Scene s03-order-path. Goal: show the path.")]
    harness.check("the request file says the worker is the creative one", harness_chat_client.name_worker(messages) == "creative",
                  harness_chat_client.name_worker(messages))
    harness.check("no marker of another worker matches its instruction",
                  [name for marker, name in harness_chat_client.WORKER_MARKERS.items()
                   if marker in str(messages[0].content)] == ["creative"])


def test_a_proposal_of_a_known_scene_is_kept_and_its_stage_follows_its_area():
    kept, notes = _clean([_build_proposal(area="design", stage="scriptwriter")] * 3)
    harness.check("the stage the area names wins over the one written", {proposal["stage"] for proposal in kept}
                  == {"director"}, str(kept))
    harness.check("the correction is said", any("stage" in note for note in notes), str(notes))
    kept, notes = _clean([_build_proposal(scene="", animation=None)] * 3)
    harness.check("an idea for the whole video stays", len(kept) == 3 and not notes, str(notes))


def test_a_proposal_that_names_a_scene_the_video_has_not_is_dropped_and_an_animation_out_of_range_is_not_named():
    kept, notes = _clean([_build_proposal(), _build_proposal(scene="s09-invented"), _build_proposal(animation=7),
                          _build_proposal(animation=None)])
    harness.check("the invented scene's idea is dropped", [proposal["scene"] for proposal in kept]
                  == ["s03-order-path"] * 3, str(kept))
    harness.check("an animation the scene does not have is left unnamed", [proposal["animation"] for proposal in kept]
                  == [2, None, None], str(kept))
    harness.check("both are said", any("s09-invented" in note for note in notes) and any("animation 7" in note
                                                                                         for note in notes), str(notes))


def test_more_than_twelve_proposals_are_cut_to_the_first_twelve_and_fewer_than_three_are_kept_and_said():
    kept, notes = _clean([_build_proposal(idea=f"idea {number}") for number in range(15)])
    harness.check("twelve are kept, in order", [proposal["idea"] for proposal in kept]
                  == [f"idea {number}" for number in range(12)], str(len(kept)))
    harness.check("the cut is said", any("12" in note for note in notes), str(notes))
    kept, notes = _clean([_build_proposal()] * 2)
    harness.check("two proposals are kept", len(kept) == 2)
    harness.check("the short answer is said", any("fewer than 3" in note for note in notes), str(notes))


def test_an_empty_answer_with_no_reason_is_said_and_one_with_a_reason_is_not():
    harness.check("no proposal and no summary is said",
                  any("no summary" in note for note in _clean([], summary="  ")[1]))
    harness.check("no proposal with its reason is quiet", _clean([], summary="Nothing would improve this video.")[1] == [])


def test_the_creative_answer_schema_is_json_the_harness_can_show():
    schema = json.dumps(creative_record.CreativeRecord.model_json_schema())
    harness.check("the schema names every field of a proposal",
                  all(f'"{name}"' in schema for name in ("area", "scene", "animation", "idea", "why", "stage")), schema[:200])


def test_the_skill_lists_the_creative_worker_by_its_first_words_and_says_a_fresh_subagent_plays_it():
    skill_text = (config.PLAYBOOK_ROOT / "skill" / "media-vibe-studio" / "SKILL.md").read_text(encoding="utf-8")
    marker = next(first for first, role in harness_chat_client.WORKER_MARKERS.items() if role == "creative")
    harness.check("the table row opens with the instruction's first words", f'| "{marker}" | creative |' in skill_text, marker)
    harness.check("the first words are the instruction's own", (config.PLAYBOOK_ROOT / "agent-context" / "instructions"
                                                                  / "creative.md").read_text(encoding="utf-8").count(marker) == 1)
    harness.check("the skill says the creative worker is played by a fresh subagent, like the critics",
                  "the casting worker and the creative worker are\n  each played by a fresh subagent" in skill_text)
