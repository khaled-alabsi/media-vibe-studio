"""The schema, the instruction and the validator state ONE contract, for every kind of call the pipeline makes.

The model is told about a field by the instruction it is sent (with the injected template catalogue), and the
validator or the compile step checks it on disk; a field named in one place and not the other is the drift that fails
every attempt while the answers are substantively fine.
"""

import re

from support import prompt_requests
from support.harness import check

import config
from models import output_contract
from models import output_kind
from prompts import script_messages
from schemas import outline_record
from schemas import review_record
from schemas import script_record
from schemas import visual_spec
from services import chain_dispatch_service
from services import schema_export_service
from services import template_data_service
from services import timeline_compile_service
from services import validation_service
from validators import outline_validator
from validators import script_validator

INSTRUCTIONS = config.AGENT_CONTEXT_DIR / "instructions"
CATALOGUE = config.AGENT_CONTEXT_DIR / "contracts" / "template-catalogue.md"
# kind -> (the instruction it is sent, the schemas whose fields that instruction must name)
CONTRACTS = {
    "outline": ("outline.md", (outline_record.OutlineRecord, outline_record.OutlineScene)),
    "script": ("script.md", (script_record.ScriptRecord, script_record.ScriptAnimation)),
    "visualize": ("visualize.md", (visual_spec.VisualSpec,)),
    "review": ("review.md", (review_record.ReviewRecord, review_record.ReviewIssue)),
}


def _read_taught_text(instruction: str) -> str:
    text = (INSTRUCTIONS / instruction).read_text(encoding="utf-8")

    return text + CATALOGUE.read_text(encoding="utf-8") if "{{INJECT:contracts}}" in text else text


def test_every_field_of_every_answer_is_named_in_the_instruction_its_model_is_sent():
    for kind, (instruction, schemas) in CONTRACTS.items():
        taught = _read_taught_text(instruction)
        for schema in schemas:
            for name, field in schema.model_fields.items():
                spelled = field.alias or name
                check(f"{instruction} names `{spelled}` of {schema.__name__}", f"`{spelled}`" in taught,
                      "the schema asks for it and the instruction never says what belongs in it")


def test_every_action_the_compile_step_accepts_is_taught_in_the_catalogue():
    catalogue = CATALOGUE.read_text(encoding="utf-8")
    actions = timeline_compile_service.COMMON_ACTIONS.union(*timeline_compile_service.TEMPLATE_ACTIONS.values())
    for action in sorted(actions):
        check(f"the catalogue teaches `{action}`", f"`{action}`" in catalogue, "an action no instruction names")


def test_every_review_fault_kind_is_taught():
    taught = (INSTRUCTIONS / "review.md").read_text(encoding="utf-8")
    kinds = review_record.ReviewIssue.model_fields["kind"].annotation.__args__
    for kind in kinds:
        if kind != "other":
            check(f"review.md teaches the fault `{kind}`", f"`{kind}`" in taught, "a fault kind nobody defines")


def test_the_catalogue_states_the_limits_the_compile_step_enforces():
    catalogue = CATALOGUE.read_text(encoding="utf-8")
    for number in (template_data_service.MAX_NODES, template_data_service.MAX_LABEL_CHARS,
                   template_data_service.MAX_PARTICIPANTS, template_data_service.MAX_MESSAGES,
                   template_data_service.MAX_ROWS, template_data_service.MAX_CELLS, template_data_service.MAX_BULLETS,
                   template_data_service.MAX_SUBTITLE_CHARS,
                   template_data_service.MAX_STEPS, timeline_compile_service.MAX_CAPTION_CHARS):
        check(f"the catalogue states the limit {number}", re.search(rf"\b{number}\b", catalogue) is not None,
              "a limit the model is refused for and never told")


def test_the_validators_limits_reach_the_requests_from_one_place():
    for kind in output_kind.OUTPUT_KINDS:
        rendered = prompt_requests.render_requests(kind)
        outline_text, script_text = rendered["outline"][1], rendered["script"][1]
        scene_range = f"Plan {outline_validator.MIN_SCENES} to {outline_validator.MAX_SCENES} scenes"
        if kind in output_kind.SINGLE_SCENE_KINDS:
            scene_range = "Plan exactly one scene"
        check(f"{kind}: the outline request renders the validator's scene range", scene_range in outline_text,
              outline_text[:300])
        # a hard count where the check counts animations (a picture), a guide for every other kind, both from the validator
        animation_line = script_messages.ANIMATION_COUNT_LINES.get(kind, script_messages.GUIDE_ANIMATION_COUNT_LINE)
        animation_range = animation_line.format(max_animations=script_validator.find_max_animations(kind))
        check(f"{kind}: the script request renders the validator's animation limit", animation_range in script_text,
              script_text[:300])


def test_the_exported_schema_files_match_the_contracts_the_program_validates_with():
    for name, contract in schema_export_service.EXPORTED_SCHEMAS.items():
        path = schema_export_service.SCHEMA_DIR / name
        check(f"schemas/{name} matches {contract.__name__}",
              path.is_file() and path.read_text(encoding="utf-8") == schema_export_service.render_schema(contract),
              "run `mvs export-schemas` after changing a contract")


def test_every_phase_file_is_written_by_a_phase_the_graph_has():
    for number, row in output_contract.PHASE_FILES.items():
        check(f"phase {number} is written by a known node phase", row["phase"] in output_contract.PHASE_NUMBERS,
              str(row))


def test_every_attempt_kind_has_a_validator():
    for kind in set(chain_dispatch_service.MESSAGE_BUILDERS) - chain_dispatch_service.SUB_CALL_KINDS:
        check(f"chain kind `{kind}` has a validator row", kind in validation_service.VALIDATORS,
              "a kind with no validator raises on its first attempt")
