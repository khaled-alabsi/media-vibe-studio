"""The `tour_photos` web template, a singer's life photo after photo with a backstage pass for the year and the place: its contract and
example hold together, and every tool list knows it."""

from support import harness

import config
from models.validation_report import ValidationReport
from services import tool_index_service
from services import web_template_contract_service

PAGE = config.PLAYBOOK_ROOT / "renderer_web" / "templates" / "tour_photos.html"


def test_the_tour_photos_contract_and_example_hold_together_and_every_tool_list_knows_it():
    contract = web_template_contract_service.load_web_template_contracts()["tour_photos"]
    report = ValidationReport(subject="tour_photos")
    web_template_contract_service.check_scene(template="tour_photos", scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes the contract", report.ok, str([finding.as_dict() for finding in report.findings]))
    harness.check("the contract's one action is stop", sorted(contract.actions) == ["stop"], str(sorted(contract.actions)))
    harness.check("the page has a branch for stop", '"stop"' in PAGE.read_text(encoding="utf-8"))
    use_case_list = tool_index_service.load_use_cases()
    harness.check("tour_photos is the home of one use case", tool_index_service.find_tools_with_two_homes(use_case_list) == []
                  and "tour_photos" not in tool_index_service.find_tools_without_home(use_case_list))
    harness.check("tour_photos is offered in a tall video", "tour_photos" in config.settings.render.tall_templates)
    harness.check("the tool index names tour_photos", "- `tour_photos`:" in tool_index_service.TOOL_INDEX_FILE.read_text(encoding="utf-8"))
