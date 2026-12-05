"""The casting agent: which looks it is shown, the stills it sees, how its decisions become looks, and how a refused
object in a moving scene refuses the scene."""

import csv
import json
import logging
import tempfile
import types
from pathlib import Path

from PIL import Image

from support import fakes
from support import harness

import config
from models import output_contract
from models.attempt_request import AttemptRequest
from models.run_paths import RunPaths
from models.scene_check_request import SceneCheckRequest
from prompts import casting_messages
from prompts import visual_messages
from schemas import casting_record
from schemas.visual_spec import VisualSpec
from services import call_log_service
from services import casting_service
from services import icon_library_service
from services import image_search_service
from services import look_still_service
from services import picture_source_service
from services import record_file_service
from services import run_paths_service
from services import scene_build_service
from services import validation_service
from services.ignore_list_service import IgnoreList
from validators import direction_validator
from validators import scene_validator

SLUG = "s03-market"
GOOD_CALL = {"response": {"outcome": "completed", "parsed": {"x": 1}, "finishReason": "stop", "text": "{}"}}
AMBER = (245, 165, 36)                                        # the icon stroke colour the still draws


def _find_repository_root() -> Path | None:
    """The maintainers' repository root: the folder holding CONTEXT.md, above the playbook; None in a checkout of the
    public repository alone, which has no such folder. The search stops at the drive's root, whose parent is itself:
    without that stop the whole test run hung on importing this file."""

    folder = config.PLAYBOOK_ROOT
    while not (folder / "CONTEXT.md").is_file():
        if folder.parent == folder:
            return None
        folder = folder.parent

    return folder


REPOSITORY_ROOT = _find_repository_root()
VERDICTS_FILE = (REPOSITORY_ROOT / "tasks" / "casting-agent" / "resources" / "verdicts.tsv") if REPOSITORY_ROOT else None


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _build_request(paths: RunPaths, inputs: dict, findings: list | None = None) -> AttemptRequest:
    run_paths_service.ensure_run_paths(paths)

    return AttemptRequest(job_kind="casting", attempt=1, repository=paths.repository, module="m", paths=paths,
                          ignore=IgnoreList(), inputs=inputs, findings=findings or [])


def test_each_character_is_judged_as_its_photo_and_each_part_as_its_icon():
    cast = [{"id": "baker", "label": "Baker", "stands_for": "old baker smiling", "icon": ""},
            {"id": "oven", "label": "Oven", "stands_for": "the bakery's oven", "icon": "flame"},
            {"id": "queue", "label": "Queue", "stands_for": "customers waiting", "icon": ""},
            {"id": "ship", "label": "Cargo ship", "stands_for": "the ship carrying the beans", "icon": ""},
            {"id": "worker", "label": "Halloren", "stands_for": "photo:factory worker", "icon": ""}]
    entries = casting_service.build_cast_entries(cast, characters=[{"id": "baker", "name": "Baker"}])
    looks = {entry["id"]: entry["look"] for entry in entries}
    # Defect: a part with no icon was never cast and drawn as a bare box (the chocolate video's cargo ship)
    harness.check("a character is its photo, a part its icon, a part with no icon the library's picture of its name, "
                  "and a part no library holds is not judged",
                  looks == {"baker": "photo:old baker smiling", "oven": "icon:flame", "ship": "object:Cargo ship",
                            # Defect: a part already given a picture was wrapped in `object:` and found an emoji welder
                            "worker": "photo:factory worker"},
                  str(looks))


def test_a_part_standing_for_the_owners_picture_is_never_cast_even_with_an_icon_defect():
    # Defect: a request named its own banknote picture; the director wrote `stands_for: resource:banknote.png` and an
    # icon too, the icon was checked first, and the banknote was cast as `icon:cash-banknote`, the owner's picture
    # never shown. Fix: a part standing for the owner's picture is left out of casting whatever icon it carries.
    cast = [{"id": "banknote", "label": "Banknote", "stands_for": "resource:banknote.png", "icon": "cash-banknote"},
            {"id": "coins", "label": "Coins", "stands_for": "resource:gold-coins-stack.png", "icon": "coins"},
            {"id": "tag", "label": "Price tag", "stands_for": "a price tag", "icon": "tag"}]
    looks = {entry["id"]: entry["look"] for entry in casting_service.build_cast_entries(cast, characters=[])}
    harness.check("only the part with no picture of the owner's is cast", looks == {"tag": "icon:tag"}, str(looks))


def test_an_icon_is_drawn_as_an_amber_outline_and_a_cutout_on_the_dark_background():
    if not icon_library_service.is_installed():
        harness.check("the icon library is not installed; nothing to draw", True)
        return
    folder = Path(tempfile.mkdtemp())
    icon_still = look_still_service.build_look_still(icon_library_service.build_icon_path("truck"), folder / "t.png")
    with Image.open(icon_still) as opened:
        colours = {pixel for pixel in opened.convert("RGB").getdata()}
        size = opened.size
    harness.check("the icon still is a square PNG of the still size",
                  size == (look_still_service.STILL_SIZE_PX, look_still_service.STILL_SIZE_PX), str(size))
    harness.check("its strokes are drawn in the page's amber", AMBER in colours, str(len(colours)))
    cutout = folder / "cut.png"
    Image.new("RGBA", (800, 400), (0, 0, 0, 0)).save(cutout)
    with Image.open(look_still_service.build_look_still(cutout, folder / "c.png")) as opened:
        corner = opened.convert("RGB").getpixel((0, 0))
        width = opened.size[0]
    harness.check("a see-through cut-out shows the dark background, scaled to the still size",
                  corner == (15, 27, 45) and width == look_still_service.STILL_SIZE_PX, f"{corner} {width}")


def test_the_owners_bad_icons_all_reach_the_casting_agent_as_pictures():
    # The 25 icons the owner marked bad in the Hatay and Halle videos are the worker's first test set: each must be
    # drawn and sent, so a model run on this request can be scored against the owner's marks.
    if not icon_library_service.is_installed():
        harness.check("the icon library is not installed; nothing to draw", True)
        return
    if VERDICTS_FILE is None or not VERDICTS_FILE.is_file():
        harness.check("the owner's verdicts are not in this checkout; nothing to draw", True)
        return
    with VERDICTS_FILE.open(encoding="utf-8") as table:
        bad_rows = [row for row in csv.DictReader(table, delimiter="\t") if row["verdict"] == "bad"]
    folder = Path(tempfile.mkdtemp())
    entries = [{"id": f"o{number}", "stands_for": row["meant"], "label": row["meant"], "look": f"icon:{row['icon']}",
                "still": str(look_still_service.build_look_still(icon_library_service.build_icon_path(row["icon"]),
                                                                  folder / f"o{number}.png"))}
               for number, row in enumerate(bad_rows, start=1)]
    paths = RunPaths(repository=folder, module="m", output_root_override=folder)
    request = _build_request(paths, {"video_title": "A border town", "entries": entries,
                                     "props": ["crown"], "output_kind": "video"})
    system, human = casting_messages.build_casting_messages(request)
    images = [part for part in human.content if part["type"] == "image_url"]
    harness.check("the owner's 25 bad icons", len(bad_rows) == 25, str(len(bad_rows)))
    harness.check("one picture per icon, each after its words", len(images) == 25
                  and human.content[1]["text"].startswith("Picture 1: id `o1`"), str(len(images)))
    harness.check("the worker is given the owner's test", "a viewer with the sound off name what it stands for"
                  in system.content, system.content[:400])


def test_a_scenes_casting_request_names_the_scene_and_its_narration_defect():
    # Defect: a scene's casting request named only the scene's slug and the video's title, so a picture was judged with
    # no idea what its scene says. Fix: the scene's title and every animation's words come first; phase 4 keeps the video's.
    folder = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=folder, module="m", output_root_override=folder)
    _write(paths.loop_items, {"title": "Market day", "items": [{"slug": SLUG, "title": "Weighing the fish"}]})
    _write(folder / output_contract.TIMING_FILE, {"scenes": [
        {"slug": "s01-intro", "animations": [{"index": 1, "text": "Morning at the harbour."}]},
        {"slug": SLUG, "animations": [{"index": 1, "text": "The trader lays a fish on the scale."},
                                 {"index": 2, "text": "Two kilos, so she names her price."}]}]})
    cutout = folder / "cut.png"
    Image.new("RGBA", (400, 400), (200, 120, 40, 255)).save(cutout)
    entries = [{"id": "scale", "stands_for": "the trader's scale", "label": "Scale", "look": "object:scale",
                "still": str(look_still_service.build_look_still(cutout, folder / "scale.png"))}]
    scene_inputs = {"slug": SLUG, "video_title": "Market day", "entries": entries,
                    "output_kind": "video"}
    _, human = casting_messages.build_casting_messages(_build_request(paths, scene_inputs))
    opening = human.content[0]["text"]
    harness.check("a scene's request names its title and each animation's words, and no other scene's", (
        "\"Weighing the fish\"" in opening and "1. \"The trader lays a fish on the scale.\"" in opening
        and "2. \"Two kilos, so she names her price.\"" in opening and "harbour" not in opening), opening)
    _, phase_4_human = casting_messages.build_casting_messages(_build_request(paths, {**scene_inputs, "slug": None}))
    harness.check("phase 4's request has the video's title and no scene's words",
                  "Market day" in phase_4_human.content[0]["text"]
                  and "Weighing the fish" not in phase_4_human.content[0]["text"], phase_4_human.content[0]["text"])


def test_a_recast_member_keeps_its_new_look_only_when_the_second_look_keeps_it():
    entries = [{"id": key, "stands_for": key, "look": f"icon:{key}"} for key in ("keep", "taken", "dropped", "bare",
                                                                                "unmade")]
    first = {"keep": {"decision": "keep", "critique": "c"},
             "taken": {"decision": "recast", "critique": "c", "new_look": "photo:fishing boat"},
             "dropped": {"decision": "recast", "critique": "c", "new_look": "icon:anchor"},
             "bare": {"decision": "recast", "critique": "c", "new_look": ""},
             "unmade": {"decision": "recast", "critique": "c", "new_look": "photo:zzz"}}
    second = {"taken": {"decision": "keep", "critique": "c"}, "dropped": {"decision": "recast", "critique": "c"}}
    rows = casting_service._decide_final_looks(entries, first, second, {"unmade": "PICTURE_NOT_FOUND"})
    finals = {row["id"]: row["final_look"] for row in rows}
    harness.check("keep keeps, a kept new look is taken, a dropped or unmade one or none leaves no picture",
                  finals == {"keep": "icon:keep", "taken": "photo:fishing boat", "dropped": "", "bare": "",
                             "unmade": ""}, str(finals))
    member = {"id": "taken", "icon": "taken"}
    casting_service._apply_look(member, rows[1])
    harness.check("a judged icon recast into a photo leaves the diagram no icon",
                  member == {"id": "taken", "icon": "", "look": "photo:fishing boat"}, str(member))


def test_a_recast_member_keeps_its_look_when_the_second_call_gives_no_answer():
    entries = [{"id": "boat", "stands_for": "boat", "look": "icon:boat"}]
    first = {"boat": {"decision": "recast", "critique": "c", "new_look": "photo:fishing boat"}}
    rows = casting_service._decide_final_looks(entries, first, {}, {}, is_second_answered=False)
    harness.check("a second call with no answer leaves the member its first look, not no picture",
                  rows[0]["final_look"] == "icon:boat", str(rows))


def test_a_plan_from_before_casting_validates_and_is_drawn_as_before():
    plan = {"template": "diagram", "shots": [{"animation": 1, "on_screen": ["oven"], "action": "the oven appears"}],
            "cast": [{"id": "oven", "label": "Oven", "style": "primary", "shape": "box", "stands_for": "the oven",
                      "icon": "flame"}]}
    timing = {"animations": [{"index": 1, "text": "The oven heats.", "seconds": 2.0}]}
    old_cast = visual_messages._render_cast(plan, timing)
    harness.check("no look, no picture line", "its picture" not in old_cast, old_cast)
    plan["cast"][0]["look"] = "icon:oven"
    harness.check("a look is named as the src to use", "its picture: `icon:oven`" in visual_messages._render_cast(
        plan, timing), visual_messages._render_cast(plan, timing))
    plan["cast"][0]["look"] = ""
    harness.check("an empty look says no picture", "its picture: none" in visual_messages._render_cast(plan, timing))


def test_a_plan_whose_casting_chose_a_screen_look_still_validates_defect():
    # Defect: casting recast a bill to `screen:receipt {...}`, as its instruction allows; the plan was accepted, but
    # the direction check knew no `screen:` look, so redoing one scene of the finished video stopped on DIRECTION_LOOK.
    from validators import direction_validator

    report = direction_validator.ValidationReport(subject="04_direction.json")
    member = {"id": "bill", "label": "Electricity bill", "stands_for": "an electricity bill", "icon": "",
              "look": 'screen:receipt {"title": "City Power", "lines": [{"item": "Power", "amount": "84.20"}]}'}
    direction_validator._check_cast(report, [member])
    harness.check("a screen look is a picture casting may choose", "DIRECTION_LOOK" not in harness.codes(report),
                  report.render_summary())
    member["look"] = "drawing of a bill"
    refused = direction_validator.ValidationReport(subject="04_direction.json")
    direction_validator._check_cast(refused, [member])
    harness.check("a look of no known kind is still refused", "DIRECTION_LOOK" in harness.codes(refused))


def test_a_plan_whose_cast_is_a_drawn_person_figure_is_refused_naming_the_allowed_pictures_defect():
    # Defect: the director could still cast a character or recast a part as a `person:` figure, a drawn whole-body
    # person that hops when it walks; the owner wants 3D people, photos and talking avatar faces. Fix: a cast look or
    # `stands_for` that starts with `person:` is refused as PERSON_NOT_OFFERED, and the finding says what to use.
    from validators import direction_validator

    for field in ("look", "stands_for"):
        member = {"id": "baker", "label": "Baker", "stands_for": "a baker", "icon": "", field: "person:man-baker"}
        report = direction_validator.ValidationReport(subject="04_direction.json")
        direction_validator._check_cast(report, [member])
        finding = report.findings[0] if report.findings else None
        harness.check(f"a `person:` {field} is refused by its own finding, once", harness.codes(report)
                      == {"PERSON_NOT_OFFERED"} and len(report.findings) == 1, report.render_summary())
        harness.check(f"the finding for a `person:` {field} names the 3D person, the photo and the avatar face",
                      finding is not None and picture_source_service.PERSON_LOOKS in finding.fix, str(finding))


def test_casting_is_told_a_person_is_a_3d_person_a_photo_or_an_avatar_face_never_a_drawn_figure_defect():
    # Defect: casting's request listed every drawn `person:` figure as a look a recast could name. Fix: the request
    # says a person is a 3D person picture, a photo or a talking avatar face, and lists no figure.
    folder = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=folder, module="m", output_root_override=folder)
    cutout = folder / "cut.png"
    Image.new("RGBA", (400, 400), (200, 120, 40, 255)).save(cutout)
    entries = [{"id": "scale", "stands_for": "the trader's scale", "label": "Scale", "look": "object:scale",
                "still": str(look_still_service.build_look_still(cutout, folder / "scale.png"))}]
    _, human = casting_messages.build_casting_messages(
        _build_request(paths, {"slug": None, "video_title": "Market day", "entries": entries, "output_kind": "video"}))
    opening = human.content[0]["text"]
    harness.check("the request names what a person is, in the finding's words, and no drawn figure",
                  picture_source_service.PERSON_LOOKS in opening and "old-woman" not in opening
                  and "man-baker" not in opening, opening)


def test_a_moving_scene_is_given_the_pictures_casting_kept_for_the_videos_things_defect():
    # Defect: a moving scene's shots name nobody, so the photo casting kept for the Leopoldina and the forklift never
    # reached the scene designer, who looked each thing up again and was refused for it.
    plan = {"template": "motion", "shots": [{"animation": 1, "on_screen": [], "action": "Tom points at the academy"}],
            "cast": [{"id": "leopoldina", "label": "Leopoldina", "style": "primary", "shape": "box",
                      "stands_for": "the national academy building", "icon": "", "look": "photo:Leopoldina Halle"},
                     {"id": "kugel", "label": "Kugel", "style": "primary", "shape": "box",
                      "stands_for": "a chocolate ball", "icon": "", "look": ""}]}
    timing = {"animations": [{"index": 1, "text": "Here sits the academy.", "seconds": 2.0}]}
    brief = visual_messages._render_cast(plan, timing)
    harness.check("the kept picture is listed for the moving scene, and a thing with no picture is not",
                  "leopoldina" in brief and "`photo:Leopoldina Halle`" in brief and "kugel" not in brief, brief)
    plan["template"] = "diagram"
    harness.check("a diagram scene lists only the cast its shots name", visual_messages._render_cast(plan, timing) == "")


def test_a_look_that_names_no_picture_is_refused_in_the_plan():
    report = direction_validator.ValidationReport(subject="plan")
    direction_validator._check_cast(report, [{"id": "a", "label": "A", "look": "a fishing boat"},
                                             {"id": "b", "label": "B", "look": ""},
                                             {"id": "c", "label": "C"},
                                             {"id": "d", "label": "D", "look": "photo:fishing boat"}])
    harness.check("only the look with no prefix is refused", [finding.detail for finding in report.findings]
                  == ["cast `a` has look 'a fishing boat'"], str(report.as_dict()))


def test_a_scene_without_cast_is_not_told_no_cast_member_is_on_screen_defect():
    # Defect: a motion scene's animations each said "on screen when it ends: no cast member"; the designer read that as
    # "show nothing" and left animation 1 empty (ANIMATION_MISSING). Fix: a template that draws no cast leaves the line out.
    timing = {"animations": [{"index": 1, "seconds": 5.0, "text": "A worker is stressed."}]}
    shots = [{"animation": 1, "on_screen": [], "action": "a stressed worker sits at a desk"}]
    motion = visual_messages._render_animations(timing, {"template": "motion", "shots": shots})
    diagram = visual_messages._render_animations(timing, {"template": "diagram", "shots": shots})
    harness.check("motion leaves it out, a diagram keeps it",
                  "on screen when it ends" not in motion and "on screen when it ends: no cast member" in diagram, motion)


def test_an_object_named_by_an_amount_is_judged_by_the_thing_in_its_picture_defect():
    # Defect: the judge was told a blank price tag "stands for \"EUR 80\"" and refused it four times for not showing the
    # amount, which the scene's label writes. Fix: the judge is told the thing, and that the label is written by the
    # program.
    web_data = {"objects": [{"id": "tag", "src": "make:price tag", "label": "\u20ac80"},
                            {"id": "jar", "src": "object:jar", "label": "Cookie jar"}]}
    resolved = {"objects": [{"id": "tag", "src": "/x/tag.png"}, {"id": "jar", "src": "/x/jar.png"}]}
    entries = casting_service.build_scene_entries(web_data, resolved, [], [{"index": 1, "text": "It costs more."}])
    stands = {entry["id"]: entry["stands_for"] for entry in entries}
    harness.check("an amount's name gives the thing and says the label is the program's",
                  stands["tag"].startswith("price tag (") and "\u20ac80" in stands["tag"], stands["tag"])
    harness.check("a library picture is told as the thing, with its name on screen and not to judge it as a symbol",
                  stands["jar"].startswith("jar (named \"Cookie jar\" on screen") and "best symbol" in stands["jar"],
                  stands["jar"])
    abstract = casting_service.build_scene_entries(
        {"objects": [{"id": "pins", "src": "object:pushpin", "label": "Trend"}]},
        {"objects": [{"id": "pins", "src": "/x/pin.png"}]}, [], [{"index": 1, "text": "The trend."}])
    harness.check("an idea's name on a pushpin is judged as the pushpin",
                  abstract[0]["stands_for"].startswith("pushpin (named \"Trend\""), abstract[0]["stands_for"]) 


def test_a_library_object_named_by_an_idea_is_judged_as_the_object_it_shows_defect():
    # Defect: round 17's summary was blocked three times because casting refused an arrow, a pushpin and a briefcase as
    # "too generic" for "trend", "migration" and "jobs". Fix: the entry itself tells the judge to decide only whether the
    # picture shows that thing.
    entry = {"id": "arrow", "stands_for": "arrow (named \"Trend\" on screen)", "look": "make:upward arrow",
             "label": "Trend", "file": "/x/a.png", "words": ["Growth went up."]}
    text = casting_messages._render_entry(1, entry)
    harness.check("the judge is asked only whether the picture shows an upward arrow",
                  "does the picture show a upward arrow" in text and "generic symbol" in text, text)
    person = casting_messages._render_entry(1, {**entry, "look": "photo:teacher", "label": "Teacher"})
    harness.check("a photo is not told that", "Decide only this" not in person, person)


def test_a_moving_scenes_objects_are_shown_with_their_name_and_the_words_said_while_they_are_on_screen():
    web_data = {"objects": [{"id": "lorry", "src": "icon:truck", "label": "Aid lorry"},
                            {"id": "gate", "src": "icon:fence", "label": "Border gate"},
                            {"id": "photo", "src": "/already/a/file.png"}],
                "sceneries": [{"src": "scenery:mountain road", "animation": 1}]}
    resolved = {"objects": [{"id": "lorry", "src": "/x/truck.svg"}, {"id": "gate", "src": "/x/fence.svg"},
                            {"id": "photo", "src": "/already/a/file.png"}],
                "sceneries": [{"src": "/x/road.jpg", "animation": 1}]}
    animation_events = [{"animation": 1, "events": [{"action": "show", "targets": ["lorry"]}]},
                   {"animation": 2, "events": [{"action": "hop", "targets": ["gate"]}]}]
    animations = [{"index": 1, "text": "Lorries roll in."}, {"index": 2, "text": "They wait at the gate."}]
    entries = casting_service.build_scene_entries(web_data, resolved, animation_events, animations)
    summary = {entry["id"]: (entry["look"], entry["file"], entry["words"]) for entry in entries}
    # Defect: a salt-works background was a steel sculpture and nothing judged it; backgrounds are now judged too
    harness.check("each named picture and each background, never a file", summary == {
        "lorry": ("icon:truck", "/x/truck.svg", ["Lorries roll in."]),
        "gate": ("icon:fence", "/x/fence.svg", ["They wait at the gate."]),
        "background-animation-1": ("scenery:mountain road", "/x/road.jpg", ["Lorries roll in."])}, str(summary))
    background = {"id": "background-animation-1", "look": "scenery:mountain road", "decision": "recast",
                  "critique": "a sculpture, not a road", "new_look": "scenery:Alpine pass road"}
    harness.check("a refused background tells the repair which scenery to change",
                  "scenery of animation 1" in scene_validator._build_recast_fix(background)
                  and "background that fades in at animation 1" in scene_validator._describe_refused_look(background))


def test_a_suggested_look_that_finds_no_picture_is_not_passed_on_as_the_fix_defect():
    # Defect: casting suggested `photo:Halle saltworks museum`, the designer used it, and the scene was refused again
    # because no photo was found. Fix: a suggestion is tried first; one that makes nothing is named as such.
    original_resolve = picture_source_service.resolve_look
    try:
        picture_source_service.resolve_look = lambda source, report, credit_list: None
        look = casting_service._check_new_look({"id": "works", "decision": "recast", "critique": "a factory",
                                                "new_look": "photo:Halle saltworks museum"})
    finally:
        picture_source_service.resolve_look = original_resolve
    fix = scene_validator._build_recast_fix(look)
    harness.check("the failed suggestion is not the fix, and the designer is told to choose another",
                  look["new_look"] == "" and "finds no picture" in fix and "`photo:Halle saltworks museum`" in fix
                  and "give `works` another" in fix, fix)
    kept = casting_service._check_new_look({"id": "works", "decision": "keep", "critique": "fine", "new_look": ""})
    harness.check("a kept look is left as it is", kept == {"id": "works", "decision": "keep", "critique": "fine",
                                                           "new_look": ""})


def test_a_moving_scene_whose_object_is_recast_is_not_rendered():
    if not icon_library_service.is_installed():
        harness.check("the icon library is not installed; nothing to draw", True)
        return
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    answer = {"looks": [{"id": "t1", "decision": "recast", "critique": "a box reads as a parcel, not tonnes of grain",
                        "new_look": ""}]}
    model = fakes.scripted(fakes.says(json.dumps(answer)))
    ctx = types.SimpleNamespace(model=model, run_dir=root / "_runs" / "r", log=logging.getLogger("casting-test"),
                                repository=root, module="m", paths=paths, ignore=IgnoreList())
    timing = {"slug": SLUG, "duration": 3.0, "animations": [{"index": 1, "start": 0.0, "end": 3.0, "seconds": 3.0,
                                                         "text": "The harvest weighs two thousand tonnes."}]}
    request = _build_request(paths, {"slug": SLUG, "video_title": "A harvest", "output_kind": "video",
                                     "timing": timing, "plan": None})
    _write(record_file_service.build_record_path(paths, SLUG),
           {"template": "motion", "header": "The harvest",
            "web_data": {"objects": [{"id": "t1", "src": "icon:package", "width": 200, "height": 200, "x": 900,
                                      "y": 500, "label": "2,000 t"}]},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["t1"]}]}]})
    outcome = scene_build_service.render_scene_from_record(ctx, request)
    scene_dir = root / output_contract.SCENES_DIR_NAME / SLUG
    harness.check("not rendered", outcome is None and not (scene_dir / scene_validator.RENDER_REPORT_FILE).exists(),
                  str(outcome) + str(json.loads((scene_dir / scene_validator.COMPILE_REPORT_FILE).read_text(encoding="utf-8"))))
    casting_path = scene_dir / scene_validator.CASTING_FILE
    harness.check("the casting answer waits for the scene check", casting_path.is_file()
                  and json.loads(casting_path.read_text(encoding="utf-8"))["looks"][0]["decision"] == "recast",
                  (scene_dir / scene_validator.COMPILE_REPORT_FILE).read_text(encoding="utf-8"))
    harness.check("one casting call", model.call_count == 1, str(model.call_count))
    judged_path = ctx.run_dir / "work" / SLUG / casting_service.JUDGED_FILE
    stored = json.loads(judged_path.read_text(encoding="utf-8")) if judged_path.is_file() else {}
    harness.check("the judged picture is kept for the run, by its file, with its refusal",
                  len(stored.get("judged", [])) == 1 and stored["judged"][0].startswith("t1 ")
                  and stored["judged"][0].endswith(".svg") and len(stored.get("refused", {})) == 1, str(stored))


def test_a_look_casting_kept_in_phase_4_is_not_judged_again_in_a_scene_defect():
    # Defect: the two characters were judged when the director's plan was cast, and again in the scene that drew them.
    if not icon_library_service.is_installed():
        harness.check("the icon library is not installed; nothing to draw", True)
        return
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    _write(root / output_contract.CASTING_FILE,
           {"members": [{"id": "lorry", "decision": "keep", "final_look": "icon:truck"}], "unmade": []})
    model = fakes.scripted()
    ctx = types.SimpleNamespace(model=model, run_dir=root / "_runs" / "r", log=logging.getLogger("casting-test"),
                                repository=root, module="m", paths=paths, ignore=IgnoreList())
    request = _build_request(paths, {"slug": SLUG, "video_title": "A border town", "output_kind": "video",
                                     "timing": {"animations": [{"index": 1, "text": "Lorries wait at the gate."}]}})
    truck = str(icon_library_service.build_icon_path("truck"))
    spec = VisualSpec(template="motion", header="At the gate", animations=[],
                      web_data={"objects": [{"id": "lorry", "src": "icon:truck", "label": "Lorry"}]})
    written = casting_service.check_scene_objects(ctx=ctx, request=request, spec=spec,
                                                  timeline={"data": {"objects": [{"id": "lorry", "src": truck}]}},
                                                  scene_dir=root / output_contract.SCENES_DIR_NAME / SLUG)
    harness.check("the kept look is not asked about again", written is None and model.call_count == 0,
                  str(model.call_count))


def test_a_refused_object_refuses_the_scene_once_with_its_new_look_as_the_fix_defect():
    # Defect: a fence stood for a border gate and a box for tonnes of olives, and no step looked at the pictures.
    # Fix: the casting agent's recast of an object refuses the scene as CAST_REFUSED, naming the src to use instead.
    if not icon_library_service.is_installed():
        harness.check("the icon library is not installed; nothing to draw", True)
        return
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    scene_dir = root / output_contract.SCENES_DIR_NAME / SLUG
    answer = {"looks": [{"id": "gate", "decision": "recast", "critique": "a fence reads as a garden, not a gate",
                         "new_look": "photo:border checkpoint"},
                        {"id": "lorry", "decision": "keep", "critique": "a lorry", "new_look": ""}]}
    gate_answer = {"looks": [{"id": "gate", "decision": "keep", "critique": "a truck at a gate", "new_look": ""}]}
    model = fakes.scripted(fakes.says(json.dumps(answer)), fakes.says(json.dumps(gate_answer)))
    ctx = types.SimpleNamespace(model=model, run_dir=root / "_runs" / "r", log=logging.getLogger("casting-test"),
                                repository=root, module="m", paths=paths, ignore=IgnoreList())
    request = _build_request(paths, {"slug": SLUG, "video_title": "A border town", "output_kind": "video",
                                     "timing": {"animations": [{"index": 1, "text": "Lorries wait at the gate."}]}})
    truck = str(icon_library_service.build_icon_path("truck"))
    fence = str(icon_library_service.build_icon_path("fence"))
    web_data = {"objects": [{"id": "gate", "src": "icon:fence", "label": "Gate"},
                            {"id": "lorry", "src": "icon:truck", "label": "Lorry"}]}
    resolved = {"objects": [{"id": "gate", "src": fence}, {"id": "lorry", "src": truck}]}
    spec = VisualSpec(template="motion", header="At the gate", web_data=web_data, animations=[])
    harness.check("the scripted answer is one the schema accepts", casting_record.CastingRecord.model_validate(answer)
                  .looks[0].new_look == "photo:border checkpoint")
    # the suggested photo is tried before it is passed on; the search is stood in for, so no test reaches the network
    original_resolve = picture_source_service.resolve_look
    picture_source_service.resolve_look = lambda source, report, credit_list: fence
    try:
        written = casting_service.check_scene_objects(ctx=ctx, request=request, spec=spec, timeline={"data": resolved},
                                                      scene_dir=scene_dir)
    finally:
        picture_source_service.resolve_look = original_resolve
    harness.check("the answer is written beside the scene", (scene_dir / scene_validator.CASTING_FILE).is_file()
                  and written["looks"][0]["look"] == "icon:fence", str(written))
    harness.check("its cost line names the kind", [row.get("kind") for row in call_log_service.read_call_metrics(
        ctx.run_dir)] == ["casting"])
    _write(call_log_service.build_call_log_path(paths, SLUG), GOOD_CALL)
    _write(record_file_service.build_record_path(paths, SLUG),
           {"template": "bullets", "header": "h", "bullets": [{"id": "b1", "text": "one"}],
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["b1"]}]}]})
    _write(scene_dir / scene_validator.COMPILE_REPORT_FILE, {"findings": []})
    check = SceneCheckRequest(slug=SLUG, scene_duration=3.0, fps=30, min_text_px=24.0)
    report = scene_validator.validate_scene(paths, check)
    harness.check("the scene is refused for the gate alone, before any render is judged",
                  [finding.code for finding in report.findings] == [scene_validator.CAST_REFUSED]
                  and "`photo:border checkpoint`" in report.findings[0].fix
                  and "a fence reads as a garden" in report.findings[0].detail, str(report.as_dict()))
    # Defect: round 12's scene 3 was refused by casting in four of its six attempts (a bell "not quite an alert", the
    # same bell three times "a duplicate") and ended blocked. Fix: casting refuses a scene once; a later refusal is kept
    # on record and the scene goes on to its render and its review.
    later = scene_validator.validate_scene(paths, SceneCheckRequest(slug=SLUG, scene_duration=3.0, fps=30,
                                                                    min_text_px=24.0, is_cast_binding=False))
    harness.check("a second casting refusal of the same scene is not a finding",
                  scene_validator.CAST_REFUSED not in {finding.code for finding in later.findings},
                  str(later.as_dict()))
    run_dir = root / "_runs" / "binding"
    harness.check("casting may refuse a scene no attempt was refused for a picture before",
                  validation_service.is_cast_refusal_binding(run_dir, SLUG, []))
    harness.check("an attempt told of a picture refusal is not refused for one again",
                  not validation_service.is_cast_refusal_binding(run_dir, SLUG, [{"code": "CAST_REFUSED"}]))
    _write(run_dir / "work" / SLUG / "attempt-1" / "validation.json", {"findings": [{"code": "CAST_REFUSED"}]})
    harness.check("nor when an earlier attempt of the scene was",
                  not validation_service.is_cast_refusal_binding(run_dir, SLUG, []))
    # Defect: after a scene's first refusal casting stopped for the run, so the picture that replaced the refused one
    # was drawn unjudged. Fix: each picture is judged once in a run, a new one included, a judged one never again
    again = casting_service.check_scene_objects(ctx=ctx, request=request, spec=spec, timeline={"data": resolved},
                                                scene_dir=scene_dir)
    harness.check("the same pictures again are not asked about a second time, and the refused one is refused again",
                  again is not None and model.call_count == 1
                  and [(look["id"], look["decision"]) for look in again["looks"]] == [("gate", "recast")], str(again))
    # Defect: `object:server rack` was swapped for `make:server rack`, the same drawn file, and casting was asked and
    # refused it again. Fix: a look that makes a file refused before is refused by name, with no call
    same_data = {"objects": [{"id": "gate", "src": "make:wooden fence", "label": "Gate"},
                             {"id": "lorry", "src": "icon:truck", "label": "Lorry"}]}
    same = casting_service.check_scene_objects(
        ctx=ctx, request=request, spec=VisualSpec(template="motion", header="At the gate", web_data=same_data, animations=[]),
        timeline={"data": resolved}, scene_dir=scene_dir)
    same_fix = scene_validator._build_recast_fix(same["looks"][0]) if same else ""
    harness.check("another look that makes the refused file is refused by name, with no call",
                  model.call_count == 1 and same is not None and same["looks"][0]["is_same_picture"]
                  and "the very picture refused before" in same_fix, same_fix)
    recast_data = {"objects": [{"id": "gate", "src": "icon:truck", "label": "Gate"},
                               {"id": "lorry", "src": "icon:truck", "label": "Lorry"}]}
    recast_spec = VisualSpec(template="motion", header="At the gate", web_data=recast_data, animations=[])
    recast = casting_service.check_scene_objects(ctx=ctx, request=request, spec=recast_spec,
                                                 timeline={"data": {"objects": [{"id": "gate", "src": truck},
                                                                                {"id": "lorry", "src": truck}]}},
                                                 scene_dir=scene_dir)
    harness.check("the gate's new picture is judged, alone", model.call_count == 2 and recast is not None
                  and [look["id"] for look in recast["looks"]] == ["gate"], str(recast))


def test_a_title_cards_photo_is_judged_and_a_refused_one_refuses_the_title_defect():
    # Defect: casting never looked at a title card's photo: "rain puddle" showed autumn leaves on wide water under the
    # video's opening title.
    # Fix: a title over a photo goes to the casting agent before it renders, like a moving scene's pictures; a refused
    # photo refuses the scene as CAST_REFUSED, its fix naming the `picture_query` to use.
    root = Path(tempfile.mkdtemp())
    photo_path = root / "leaves.jpg"
    Image.new("RGB", (800, 500), "#b5651d").save(photo_path)
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    answer = {"looks": [{"id": scene_validator.TITLE_PHOTO_ID, "decision": "recast",
                         "critique": "autumn leaves on wide water; a viewer sees no puddle",
                         "new_look": "scenery:puddle after rain"}]}
    model = fakes.scripted(fakes.says(json.dumps(answer)))
    ctx = types.SimpleNamespace(model=model, run_dir=root / "_runs" / "r", log=logging.getLogger("casting-test"),
                                repository=root, module="m", paths=paths, ignore=IgnoreList())
    timing = {"slug": SLUG, "duration": 3.0, "animations": [{"index": 1, "start": 0.0, "end": 3.0, "seconds": 3.0,
                                                         "text": "Where does the rain come from?"}]}
    request = _build_request(paths, {"slug": SLUG, "video_title": "The water cycle", "output_kind": "video",
                                     "timing": timing, "plan": None})
    _write(record_file_service.build_record_path(paths, SLUG),
           {"template": "title", "header": "Where does the rain come from?",
            "title_card": {"title": "Where does the rain come from?", "subtitle": "", "picture_query": "rain puddle"},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title"]}]}]})
    picture = image_search_service.PictureResult(path=str(photo_path), title="Leaves", creator="a", license="CC0",
                                                 license_url="", landing_url="")
    original_find = image_search_service.find_picture
    # the search is stood in for, so no test reaches the network; the suggested new photo is "found" too
    image_search_service.find_picture = lambda query, is_place=False: picture
    try:
        outcome = scene_build_service.render_scene_from_record(ctx, request)
    finally:
        image_search_service.find_picture = original_find
    scene_dir = root / output_contract.SCENES_DIR_NAME / SLUG
    casting_path = scene_dir / scene_validator.CASTING_FILE
    looks = json.loads(casting_path.read_text(encoding="utf-8"))["looks"] if casting_path.is_file() else []
    harness.check("the title's photo was shown to the casting agent once, and the title was not rendered",
                  model.call_count == 1 and outcome is None
                  and [(look["id"], look["decision"]) for look in looks] == [(scene_validator.TITLE_PHOTO_ID, "recast")],
                  f"calls {model.call_count}, outcome {outcome}, looks {looks}")
    fix = scene_validator._build_recast_fix(looks[0]) if looks else ""
    detail = scene_validator._describe_refused_look(looks[0]) if looks else ""
    harness.check("the finding names the title's photo, and its fix the new `picture_query` in plain words",
                  detail.startswith("the photo behind the title") and "`puddle after rain`" in fix
                  and "picture_query" in fix, f"{detail} | {fix}")


def _build_title_photo_look(new_look: str) -> dict:
    """A title photo casting refused, as the casting step records it, with the look it suggests instead."""

    return {"id": scene_validator.TITLE_PHOTO_ID, "look": "scenery:phone login screen", "decision": "recast",
            "critique": "a puzzle game's page", "new_look": new_look}


def test_a_title_photos_fix_keeps_the_kind_of_the_look_casting_suggested_defect():
    # Defect: casting refused round 11's title photo and suggested `object:mobile phone`; the fix told the designer to
    # give the title card the `picture_query` `mobile phone`, so the library picture became a photo search, which
    # brought another wrong phone.
    # Fix: a suggestion of a photo (`scenery:`, `photo:` or plain words) becomes the `picture_query`; a suggestion of
    # another kind is named as it is, and the title is told to stand on its own.
    object_fix = scene_validator._build_recast_fix(_build_title_photo_look("object:mobile phone"))
    harness.check("an object suggested for the title keeps its kind and is never made photo words",
                  "`object:mobile phone`" in object_fix and "`picture_query` `mobile phone`" not in object_fix
                  and "empty" in object_fix, object_fix)
    harness.check("a photo suggested for the title becomes its `picture_query`",
                  scene_validator._build_recast_fix(_build_title_photo_look("scenery:hand holding a phone"))
                  == "give the title card the `picture_query` `hand holding a phone`"
                  and scene_validator._build_recast_fix(_build_title_photo_look("phone in a hand"))
                  == "give the title card the `picture_query` `phone in a hand`")


def test_a_picture_kept_in_one_scene_is_not_asked_about_in_a_later_scene_defect():
    # Defect: casting kept the sea's picture in s02 and was asked about the very same picture again in s05.
    # Fix: a picture a scene's casting kept is written for the whole run, and no later scene asks about it again; a
    # picture another scene never judged is still asked about.
    if not icon_library_service.is_installed():
        harness.check("the icon library is not installed; nothing to draw", True)
        return
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    keep = {"looks": [{"id": "sea", "decision": "keep", "critique": "the sea", "new_look": ""}]}
    keep_sun = {"looks": [{"id": "sun", "decision": "keep", "critique": "the sun", "new_look": ""}]}
    model = fakes.scripted(fakes.says(json.dumps(keep)), fakes.says(json.dumps(keep_sun)))
    ctx = types.SimpleNamespace(model=model, run_dir=root / "_runs" / "r", log=logging.getLogger("casting-test"),
                                repository=root, module="m", paths=paths, ignore=IgnoreList())
    waves = str(icon_library_service.build_icon_path("ripple"))
    sun = str(icon_library_service.build_icon_path("sun"))
    for slug, objects, resolved in (
            ("s02-sea", [{"id": "sea", "src": "icon:ripple", "label": "Sea"}], [{"id": "sea", "src": waves}]),
            ("s05-sea", [{"id": "sea", "src": "icon:ripple", "label": "Sea"}, {"id": "sun", "src": "icon:sun"}],
             [{"id": "sea", "src": waves}, {"id": "sun", "src": sun}])):
        request = _build_request(paths, {"slug": slug, "video_title": "The water cycle", "output_kind": "video",
                                         "timing": {"animations": [{"index": 1, "text": "The drop goes back to the sea."}]}})
        spec = VisualSpec(template="motion", header="The sea", animations=[], web_data={"objects": objects})
        casting_service.check_scene_objects(ctx=ctx, request=request, spec=spec, timeline={"data": {"objects": resolved}},
                                            scene_dir=root / output_contract.SCENES_DIR_NAME / slug)
    shown_in_s05 = sorted(path.stem for path in
                          (root / output_contract.SCENES_DIR_NAME / "s05-sea" / "casting").glob("*.png"))
    harness.check("two calls: the sea in s02, then only the sun in s05", model.call_count == 2
                  and shown_in_s05 == ["sun"], f"calls {model.call_count}, shown in s05 {shown_in_s05}")
    second = json.loads((root / output_contract.SCENES_DIR_NAME / "s05-sea" / scene_validator.CASTING_FILE)
                        .read_text(encoding="utf-8"))
    harness.check("s05's answer is about the sun alone", [look["id"] for look in second["looks"]] == ["sun"],
                  str(second))


def test_a_picture_refused_for_one_object_is_not_refused_for_another_it_was_kept_for_defect():
    # Defect: an envelope stood for both the "Page request" and the "Packet"; casting refused it as the request and
    # kept it as the packet, and on the next attempt the packet was refused as CAST_REFUSED with the request's critique.
    # Fix: a refusal is kept for the object it was given for, with its picture; the packet's kept envelope passes.
    if not icon_library_service.is_installed():
        harness.check("the icon library is not installed; nothing to draw", True)
        return
    root = Path(tempfile.mkdtemp())
    paths = RunPaths(repository=root, module="m", output_root_override=root)
    scene_dir = root / output_contract.SCENES_DIR_NAME / SLUG
    first = {"looks": [{"id": "request", "decision": "recast", "new_look": "",
                        "critique": "an envelope reads as a letter, not a request for a web page"},
                       {"id": "packet", "decision": "keep", "critique": "a sealed envelope for a packet", "new_look": ""}]}
    second = {"looks": [{"id": "request", "decision": "keep", "critique": "a page for a page request", "new_look": ""}]}
    model = fakes.scripted(fakes.says(json.dumps(first)), fakes.says(json.dumps(second)))
    ctx = types.SimpleNamespace(model=model, run_dir=root / "_runs" / "r", log=logging.getLogger("casting-test"),
                                repository=root, module="m", paths=paths, ignore=IgnoreList())
    request = _build_request(paths, {"slug": SLUG, "video_title": "The TCP handshake", "output_kind": "video",
                                     "timing": {"animations": [{"index": 1, "text": "The laptop sends its request."}]}})
    envelope = str(icon_library_service.build_icon_path("mail"))
    page = str(icon_library_service.build_icon_path("file-text"))
    for request_src, request_file in (("icon:mail", envelope), ("icon:file-text", page)):
        web_data = {"objects": [{"id": "request", "src": request_src, "label": "Page request"},
                                {"id": "packet", "src": "icon:mail", "label": "Packet"}]}
        resolved = {"objects": [{"id": "request", "src": request_file}, {"id": "packet", "src": envelope}]}
        answer = casting_service.check_scene_objects(
            ctx=ctx, request=request, spec=VisualSpec(template="motion", header="h", web_data=web_data, animations=[]),
            timeline={"data": resolved}, scene_dir=scene_dir)
    refused = [look["id"] for look in (answer or {}).get("looks", []) if look["decision"] == "recast"]
    harness.check("the second attempt asks only about the request's new picture, and refuses nothing",
                  model.call_count == 2 and refused == [], f"calls {model.call_count}, answer {answer}")
    envelope_again = casting_service.check_scene_objects(
        ctx=ctx, request=request,
        spec=VisualSpec(template="motion", header="h", animations=[],
                        web_data={"objects": [{"id": "request", "src": "icon:mail"}]}),
        timeline={"data": {"objects": [{"id": "request", "src": envelope}]}}, scene_dir=scene_dir)
    refused_again = [look["id"] for look in (envelope_again or {}).get("looks", []) if look["decision"] == "recast"]
    harness.check("the request's own envelope is still refused by name, with no call",
                  refused_again == ["request"] and model.call_count == 2, f"{model.call_count} {envelope_again}")
