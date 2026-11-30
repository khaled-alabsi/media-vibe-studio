"""The `cycle` page marks each stage's box with its place in the scene's data (`stages.2`, its words `stages.2.name`), so a tap
on a stage opens it in the studio's form, and a stage dropped on another stage's place on the ring moves there. The contract
names a stage by its words. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages as they were to see each test fail on them."""

from services import web_template_contract_service
from support import harness
from support.page_probe import TALL, WIDE, make_case, probe

RING = {"stages": [{"id": "plan", "name": "Plan"}, {"id": "do", "name": "Do"}, {"id": "check", "name": "Check"}, {"id": "act", "name": "Act"}]}
SHOW = [(1, {"action": "show"})]

SCRIPT = """
  const marks = [...document.querySelectorAll("[data-field]")].map((element) => [element.getAttribute("data-field"), element.getAttribute("data-field-text")]);
  const middleOf = (field) => {
    const box = document.querySelector(`[data-field="${field}"]`).getBoundingClientRect();
    return {x: box.left + box.width / 2, y: box.top + box.height / 2};
  };
  const drop = (field, onField) => {
    const from = middleOf(field);
    const to = middleOf(onField);
    return window.D2V.canDrag() ? window.D2V.readDrag(field, {dx: to.x - from.x, dy: to.y - from.y, x: to.x, y: to.y}) : "no drag";
  };
  const ids = (values) => (values && values.stages ? values.stages.map((stage) => stage.id) : values);
  return {marks, planOnCheck: ids(drop("stages.0", "stages.2")), actOnDo: ids(drop("stages.3", "stages.1")), doOnItself: drop("stages.1", "stages.1")};
"""


def test_each_stage_is_marked_and_a_stage_dropped_on_another_place_moves_there():
    for frame_name, found in zip(("wide", "tall"), probe([make_case("cycle", RING, SHOW, SCRIPT, time=4, resolution=frame) for frame in (WIDE, TALL)])):
        if not found:
            continue
        marks = sorted(tuple(mark) for mark in found["marks"])
        harness.check(f"each stage is marked with its place and its name, {frame_name} frame",
                      marks == [(f"stages.{index}", f"stages.{index}.name") for index in range(4)], str(marks))
        harness.check(f"Plan dropped on Check's place stands third, {frame_name} frame",
                      found["planOnCheck"] == ["do", "check", "plan", "act"], str(found["planOnCheck"]))
        harness.check(f"Act dropped on Do's place stands second, {frame_name} frame",
                      found["actOnDo"] == ["plan", "act", "do", "check"], str(found["actOnDo"]))
        harness.check(f"a stage dropped on its own place changes nothing, {frame_name} frame", found["doOnItself"] is None, str(found["doOnItself"]))


def test_the_cycle_contract_names_a_stage_by_its_words():
    # Defect: the action chips read "plan, stage, check" (the stages' ids) while the board showed their names.
    contract = web_template_contract_service.load_web_template_contracts()["cycle"]
    harness.check("a stage is named by its name in the studio", contract.data_schema["properties"]["stages"].get("shown_text") == "name",
                  str(contract.data_schema["properties"]["stages"].get("shown_text")))
