"""What a teacher sees and can do on the schedule (gantt) page: a problem named in the task's own words, the critical path
lit with no task named, rows spread over the frame, bars that are easy to pick, and a bar dragged on the live view to move
it or to change its length. Each case is read from the page's own picture. Set `D2V_PAGES_UNDER_TEST` to a copy of the pages
as they were to see each test fail on them."""

import json
import subprocess
import tempfile
from pathlib import Path

from support import harness
from support.page_probe import PROBE, TALL, WIDE, make_case, probe

import config
from services import web_template_contract_service

PLAN = {"span": 12, "unit": "day",
        "tasks": [{"id": "plan", "name": "Plan", "start": 0, "length": 2},
                  {"id": "build", "name": "Build", "start": 2, "length": 5, "after": ["plan"]},
                  {"id": "ship", "name": "Ship", "start": 7, "length": 1, "after": ["build"]},
                  {"id": "docs", "name": "Docs", "start": 0, "length": 3}]}
SHOWN = [(1, {"action": "show"}), (2, {"action": "grow"})]

# the bars as the page marks them (`.bar`, `tasks.N`), each with its drawn fill (`.bar-fill`, or the bar itself on an old page)
BARS_SCRIPT = """
  const rectOf = (element) => { const rect = element.getBoundingClientRect(); return {left: rect.left, top: rect.top, right: rect.right, bottom: rect.bottom, width: rect.width, height: rect.height}; };
  return [...document.querySelectorAll(".bar")].map((bar) => {
    const fill = bar.querySelector(".bar-fill") || bar;
    return {field: bar.getAttribute("data-field"), pick: rectOf(bar), fill: rectOf(fill), opacity: parseFloat(getComputedStyle(fill).opacity)};
  });
"""


def probe_raw(case_list: list[dict]) -> list[dict]:
    """Give me each case's answer with its page error, if any, as the probe writes it ({"value": ...} or {"error": ...})."""

    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        jobs_path.write_text(json.dumps(case_list), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=600, cwd=str(config.PLAYBOOK_ROOT), check=False)
        harness.check("the page probe runs", run.returncode == 0, run.stderr[-600:])

        return json.loads(output_path.read_text(encoding="utf-8")) if run.returncode == 0 else [{} for _ in case_list]


def read_message(result: dict) -> str:
    """Give me the page's own sentence of a failed probe (its browser prefix and stack lines taken off)."""

    return result.get("error", "").split("Error: ", 1)[-1].split("\n", 1)[0]


def test_a_task_past_the_timeline_is_named_in_words_and_says_what_to_change_defect():
    # Defect: a task that ran past the last day stopped the page with "task ship runs from 11 to 14, outside 0 to 12", a code id
    # and no advice, and a late run's message named ids too. Fix: the messages name the task by its words, give the days, and
    # say what to change.
    past = make_case("gantt", PLAN, SHOWN, BARS_SCRIPT)
    past["timeline"]["data"]["tasks"][2]["start"] = 11
    past["timeline"]["data"]["tasks"][2]["length"] = 3
    late = make_case("gantt", PLAN, [*SHOWN, (3, {"action": "delay", "targets": ["build", 5]})], BARS_SCRIPT)
    ghost = make_case("gantt", PLAN, SHOWN, BARS_SCRIPT)
    ghost["timeline"]["events"][1]["targets"] = ["ghost"]
    before_zero = make_case("gantt", PLAN, SHOWN, BARS_SCRIPT)
    before_zero["timeline"]["data"]["tasks"][0]["start"] = -1
    past_result, late_result, ghost_result, zero_result = probe_raw([past, late, ghost, before_zero])
    harness.check("a task past the last day is named by its words, with its days and the fix",
                  read_message(past_result) == "Ship runs from day 11 to 14 but the timeline ends at day 12. Make the timeline longer or Ship shorter.",
                  str(past_result))
    harness.check("a late run past the last day names the task by its words and says what to change",
                  read_message(late_result) == "Running Build 5 days late moves Ship to end on day 13, but the timeline ends at day 12. Make the timeline longer.",
                  str(late_result))
    harness.check("a task before the first day is named by its words",
                  read_message(zero_result) == "Plan starts before day 0. Give it a start of 0 or later.", str(zero_result))
    harness.check("an action naming a task the plan lacks lists the tasks by their words",
                  read_message(ghost_result) == 'An animation names the task "ghost", but the plan has only Plan, Build, Ship, Docs.', str(ghost_result))


def test_a_highlight_with_no_task_named_lights_the_longest_chain_defect():
    # Defect: to light the critical path the teacher had to name every task of the chain, and a highlight naming none dimmed
    # every bar. Fix: with no task named the page works out the longest chain from `after` and `length` (Plan, Build, Ship
    # here, 8 days) and lights it; a named list still lights just that list.
    chain = [(1, {"action": "show"}), (2, {"action": "grow"}), (3, {"action": "highlight"})]
    named = [(1, {"action": "show"}), (2, {"action": "grow"}), (3, {"action": "highlight", "targets": ["docs"]})]
    path, only_docs = probe([make_case("gantt", PLAN, chain, BARS_SCRIPT), make_case("gantt", PLAN, named, BARS_SCRIPT)])
    if not (path and only_docs):
        return
    lit_of = lambda found: {bar["field"]: bar["opacity"] > 0.9 for bar in found}
    harness.check("the longest chain is lit and the task outside it dims",
                  lit_of(path) == {"tasks.0": True, "tasks.1": True, "tasks.2": True, "tasks.3": False}, str(path))
    harness.check("a named task alone is still the only one lit", lit_of(only_docs) == {"tasks.0": False, "tasks.1": False, "tasks.2": False, "tasks.3": True},
                  str(only_docs))


def test_the_rows_spread_over_the_free_height_and_a_thin_bar_has_a_big_enough_pick_box_defect():
    # Defect: four rows filled about half of a wide frame's free height, and a one-day bar on a 60-day timeline was 22 px wide,
    # too thin to pick. Fix: the rows spread over the free height, and the marked box of a bar is at least 40 px wide and tall
    # while the bar is drawn as before.
    thin = {"span": 60, "unit": "day", "tasks": [{"id": "a", "name": "A", "start": 0, "length": 1}, {"id": "b", "name": "B", "start": 30, "length": 1}]}
    wide_rows, tall_rows, wide_thin, tall_thin = probe([make_case("gantt", PLAN, SHOWN, BARS_SCRIPT), make_case("gantt", PLAN, SHOWN, BARS_SCRIPT, resolution=TALL),
                                                       make_case("gantt", thin, SHOWN, BARS_SCRIPT), make_case("gantt", thin, SHOWN, BARS_SCRIPT, resolution=TALL)])
    if not (wide_rows and tall_rows and wide_thin and tall_thin):
        return
    free_top, free_bottom = 230, 960                      # a wide frame's chart area under the title and above the bottom margin
    reach = max(bar["pick"]["bottom"] for bar in wide_rows) - min(bar["pick"]["top"] for bar in wide_rows)
    harness.check("four rows of a wide frame reach over two thirds of its free height", reach >= 0.65 * (free_bottom - free_top), str(reach))
    for frame_name, found in (("wide", wide_thin), ("tall", tall_thin)):
        harness.check(f"a one-day bar's marked box is at least 40 px wide and tall, {frame_name} frame",
                      all(bar["pick"]["width"] >= 40 and bar["pick"]["height"] >= 40 for bar in found), str([bar["pick"] for bar in found]))
    harness.check("the thin bar itself is drawn as thin as its length says", wide_thin[0]["fill"]["width"] < 30, str(wide_thin[0]["fill"]))


def test_the_example_shows_its_chart_from_its_first_animation_defect():
    # Defect: the example's first animation only named the tasks, so the tool card's picture and the new scene's first view had
    # no bars. Fix: the first animation grows the bars as well.
    contract = web_template_contract_service.load_web_template_contracts()["gantt"]
    first = [(1, {key: value for key, value in event.items() if key != "animation"}) for event in contract.example["events"] if event["animation"] == 1]
    (found,) = probe([make_case("gantt", contract.example["data"], first, BARS_SCRIPT, time=2.9)])
    if not found:
        return
    harness.check("every bar of the example is drawn by the end of its first animation", all(bar["fill"]["width"] > 5 for bar in found), str(found))


DRAG_SCRIPT = """
  const rectOf = (element) => element.getBoundingClientRect();
  const dayTicks = [...document.querySelectorAll(".tick")].filter((tick) => /^[0-9]+$/.test(tick.textContent)).slice(0, 2).map((tick) => ({day: Number(tick.textContent), box: rectOf(tick)}));
  const dayWidth = ((dayTicks[1].box.left + dayTicks[1].box.width / 2) - (dayTicks[0].box.left + dayTicks[0].box.width / 2)) / (dayTicks[1].day - dayTicks[0].day);
  const bar = (index) => { const element = document.querySelectorAll(".bar")[index]; return rectOf(element.querySelector(".bar-fill") || element); };
  // a press at (x, y) and a move of `days` days to the right, as the studio reports it at the let-go
  const drag = (index, where, days) => {
    const box = bar(index);
    const x = where === "end" ? box.right - 3 : box.left + box.width / 2;
    const y = box.top + box.height / 2;
    const dx = days * dayWidth;
    return window.D2V.canDrag() ? window.D2V.readDrag(`tasks.${index}`, {dx, dy: 0, x: x + dx, y}) : "no drag";
  };
  return {
    bodyRight2: drag(1, "body", 2), bodyRightAlmost: drag(1, "body", 0.3), bodyLeftOut: drag(1, "body", -3), bodyRightOut: drag(1, "body", 6),
    bodyLeft2: drag(1, "body", -2),
    endRight2: drag(1, "end", 2), endLeftToOne: drag(1, "end", -4), endLeftToNothing: drag(1, "end", -5), endRightOut: drag(1, "end", 8),
    endRightAlmost: drag(1, "end", 0.4),
  };
"""


def test_a_bar_dragged_on_the_live_view_moves_or_lengthens_its_task_defect():
    # Defect: dragging a bar or its right end changed nothing, because the page gave the studio no drag; later a drag past the
    # last day changed nothing without a word. Fix: the page turns a drag into whole days: the body moves `start`, the right end
    # changes `length`, neither past the first day or under one day, and one past the last day makes the studio lengthen the timeline.
    wide, tall = probe([make_case("gantt", PLAN, SHOWN, DRAG_SCRIPT), make_case("gantt", PLAN, SHOWN, DRAG_SCRIPT, resolution=TALL)])
    for frame_name, found in (("wide", wide), ("tall", tall)):
        if not found:
            continue
        harness.check(f"a bar dragged two days right starts two days later, {frame_name} frame", found["bodyRight2"] == {"tasks.1.start": 4}, str(found))
        harness.check(f"a bar dragged two days left starts two days earlier, {frame_name} frame", found["bodyLeft2"] == {"tasks.1.start": 0}, str(found))
        harness.check(f"a drag of a third of a day snaps back and changes nothing, {frame_name} frame",
                      found["bodyRightAlmost"] is None and found["endRightAlmost"] is None, str(found))
        harness.check(f"a bar dragged past the first day starts on it, one dragged past the last day runs on, {frame_name} frame",
                      found["bodyLeftOut"] == {"tasks.1.start": 0} and found["bodyRightOut"] == {"tasks.1.start": 8}, str(found))
        harness.check(f"the right end dragged two days right makes the task two days longer, {frame_name} frame",
                      found["endRight2"] == {"tasks.1.length": 7}, str(found))
        harness.check(f"the right end dragged left down to one day leaves a one-day task, {frame_name} frame",
                      found["endLeftToOne"] == {"tasks.1.length": 1}, str(found))
        harness.check(f"the right end dragged to nothing leaves one day, one dragged past the last day runs on, {frame_name} frame",
                      found["endLeftToNothing"] == {"tasks.1.length": 1} and found["endRightOut"] == {"tasks.1.length": 13}, str(found))


THIN_DRAG_SCRIPT = """
  const centreOf = (text) => { const box = [...document.querySelectorAll(".tick")].find((tick) => tick.textContent === text).getBoundingClientRect(); return box.left + box.width / 2; };
  const dayWidth = (centreOf("10") - centreOf("0")) / 10;
  const element = document.querySelectorAll(".bar")[1];
  const box = (element.querySelector(".bar-fill") || element).getBoundingClientRect();
  const press = (x) => (window.D2V.canDrag() ? window.D2V.readDrag("tasks.1", {dx: 2 * dayWidth, dy: 0, x: x + 2 * dayWidth, y: box.top + box.height / 2}) : "no drag");
  return {box: {left: box.left, right: box.right}, body: press(box.left + 3), end: press(box.right - 1), pastEnd: press(box.right + 6)};
"""


def test_a_press_on_a_thin_bar_tells_its_end_from_its_body_defect():
    # Defect: no drag existed. Fix: on a bar too thin to hold two grips the last third of the bar and the room just beyond its
    # right end change the length, the rest moves the bar.
    thin = {"span": 60, "unit": "day", "tasks": [{"id": "a", "name": "A", "start": 0, "length": 1}, {"id": "b", "name": "B", "start": 30, "length": 1}]}
    (found,) = probe([make_case("gantt", thin, SHOWN, THIN_DRAG_SCRIPT)])
    if not found:
        return
    harness.check("a press on the left of a one-day bar moves it", found["body"] == {"tasks.1.start": 32}, str(found))
    harness.check("a press at the right end of a one-day bar lengthens it", found["end"] == {"tasks.1.length": 3}, str(found))
    harness.check("a press just past the right end of a one-day bar lengthens it too", found["pastEnd"] == {"tasks.1.length": 3}, str(found))


def test_the_unit_of_time_offers_the_usual_units_and_keeps_any_other_defect():
    # Defect (gantt F13): "Unit of time" was a bare box, so a teacher had to guess what the chart accepts.
    # Fix: the box suggests day, week, month, quarter and year from the studio's list, and still takes any other word.
    contract = json.loads((config.WEB_TEMPLATES_DIR / "gantt.contract.json").read_text(encoding="utf-8"))
    unit = contract["data_schema"]["properties"]["unit"]
    harness.check("the unit box suggests the studio's time units", unit.get("names_from", {}).get("list") == "time_units", str(unit))
    harness.check("a unit outside the list stays allowed", unit.get("names_from", {}).get("is_checked") is False and "enum" not in unit, str(unit))
