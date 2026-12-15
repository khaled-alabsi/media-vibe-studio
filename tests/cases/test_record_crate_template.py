"""The `record_crate` web template, a singer's works as plain records in a crate: its contract and example hold together, and every tool
list knows it."""

from support import harness

import config
from models.validation_report import ValidationReport
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "record_crate.html"


def test_the_record_crate_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["record_crate"]
    report = ValidationReport(subject="record_crate")
    web_template_contract_service.check_scene(template="record_crate", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's one action is pull", sorted(contract.actions) == ["pull"], str(sorted(contract.actions)))
    harness.check("the page has a branch for pull", '"pull"' in PAGE.read_text(encoding="utf-8"))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("record_crate is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "record_crate" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("record_crate is offered in a tall video", "record_crate" in config.settings.render.tall_templates)
    harness.check("the tool index names record_crate", "- `record_crate`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))
