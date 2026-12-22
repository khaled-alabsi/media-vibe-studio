"""The second a still picture of an animation is taken at: a page whose thing leaves again before the animation's end names the second
where it is there, so the Studio shows it. The pages open in a browser: run with `--integration`."""

import json
import subprocess
import sys

from support import harness
from support import page_probe

import config

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "studio" / "server"))
import scene_preview_service  # noqa: E402  the Studio's own maker of a scene's timeline
import template_catalogue_service  # noqa: E402  the tools as the Studio lists them

STYLE_NAME = "dark"
# tool -> the animation of its example whose thing leaves, and what says on the page that the thing is there at a second
LEAVING_DICT = {
    "set_take": (2, "window.setTakeState.slate.risen && window.setTakeState.slate.dropShare === 0"),
    "video_shelf": (2, None),
    "isometric": (2, None),
    "pixel_fx": (3, None),
}
READ_SCRIPT = """
  const [number, end] = [NUMBER, END];
  const moment = window.D2V.findAnimationMoment(number, end);
  await window.D2V.seek(moment);
  const isThere = CHECK;
  const other = window.D2V.findAnimationMoment(1000, end);
  return {moment, isThere, other};
"""


def test_an_animation_whose_thing_leaves_again_is_shown_while_it_is_there_defect():
    # Defect: the Studio showed an animation at its end, where the clapperboard had dropped, the box stood back on its shelf and the packet
    # had arrived, so the scene looked as if nothing happened. Fix: the page names the second where the thing is there.
    entry_list = [entry for entry in template_catalogue_service.load_template_catalogue() if entry["name"] in LEAVING_DICT]
    run = subprocess.run(["node", str(config.PLAYBOOK_ROOT / "tests" / "support" / "new_scenes.mjs")],
                         input=json.dumps({"entryList": entry_list, "resolutionList": [page_probe.TALL]}),
                         capture_output=True, text=True, timeout=60, check=False)
    harness.check("the Studio's page code makes the new scenes", run.returncode == 0, run.stderr[-600:])
    case_list, end_dict = [], {}
    item_list = json.loads(run.stdout)
    for item in item_list:
        number, check = LEAVING_DICT[item["tool"]]
        timing = scene_preview_service.estimate_timing(scene=item["scene"])
        timeline, finding_list = scene_preview_service.compile_scene_timeline(scene=item["scene"], timing=timing, resolution=page_probe.TALL,
                                                                             style_name=STYLE_NAME, fps=15)
        harness.check(f"{item['tool']}: the example compiles", timeline is not None, str(finding_list)[:400])
        end_dict[item["tool"]] = timing["animations"][number - 1]["end"]
        script = READ_SCRIPT.replace("NUMBER", str(number)).replace("END", str(end_dict[item["tool"]])).replace("CHECK", check or "true")
        case_list.append({"templatesDir": str(page_probe.PAGES), "timeline": timeline, "style": scene_preview_service.find_style(STYLE_NAME, {}),
                          "seek": 0, "expression": f"async () => {{{script}}}"})
    for item, result in zip(item_list, page_probe.probe_results(case_list)):
        tool, value = item["tool"], result.get("value")
        harness.check(f"{tool}: the page draws its example", value is not None, str(result.get("error"))[:400])
        if value is None:
            continue
        harness.check(f"{tool}: the second shown is before the thing has left", value["moment"] < end_dict[tool], str(value))
        harness.check(f"{tool}: the thing is there at that second", value["isThere"], str(value))
        harness.check(f"{tool}: an animation with no such second is shown at its end", value["other"] == end_dict[tool], str(value))
