"""Which tools show the scene's own headline: the Studio offers its line under the title only for those. Each tool's example is drawn twice with
two headlines of the same width; where the pictures are the same at the end of every animation, wide and tall, the tool shows none. The pages
open in a browser: run with `--integration`. `D2V_NEW_SCENE_TOOLS=pie,tree` draws only these tools."""

import tempfile
from pathlib import Path

from PIL import Image, ImageChops

from cases import test_new_scenes_draw                         # puts the Studio's server folder on the search path
from support import harness
from support import page_probe

import config
import scene_preview_service

HEADLINE_LIST = ["bdbd bdbd", "dbdb dbdb"]                       # the same letters in another order: as wide, and drawn otherwise
HEADLINE_SCRIPT = """() => {
  const headline = document.querySelector(".d2v-header");
  return headline !== null && getComputedStyle(headline).display !== "none";
}"""                                                             # is the page's own headline drawn at all, covered or not


def _find_headline_tools(item_list: list[dict],
                         is_every_animation: bool) -> tuple[set[str], dict[str, str]]:
    """Give me the tools whose picture changes with the headline, and the error of each tool that did not draw. Only the end of the last
    animation is looked at, or the end of every one."""

    case_list, place_list = [], []
    with tempfile.TemporaryDirectory() as folder:
        for number, item in enumerate(item_list):
            resolution = tuple(item["resolution"])
            for headline in HEADLINE_LIST:
                scene = {**item["scene"], "title": headline, "titleIsDefault": False, "titleLine": headline}
                preview = scene_preview_service.build_scene_preview(scene=scene,
                                                                    resolution=resolution,
                                                                    style_name=test_new_scenes_draw.STYLE_NAME,
                                                                    project_dir=None)
                timeline, _ = scene_preview_service.compile_scene_timeline(scene=scene,
                                                                           timing=preview["timing"],
                                                                           resolution=resolution,
                                                                           style_name=test_new_scenes_draw.STYLE_NAME,
                                                                           fps=15)
                animation_list = preview["timing"]["animations"]
                for animation in animation_list if is_every_animation else animation_list[-1:]:
                    place_list.append((number, animation["end"], headline))
                    case_list.append({"templatesDir": str(page_probe.PAGES), "timeline": timeline, "style": preview["style"],
                                      "seek": animation["end"] - 0.05, "screenshot": str(Path(folder) / f"{len(case_list)}.png"),
                                      "expression": HEADLINE_SCRIPT})
        shown_set, error_dict, first_dict = set(), {}, {}
        for at, (result, (number, second, headline)) in enumerate(zip(page_probe.probe_results(case_list), place_list)):
            tool = item_list[number]["tool"]
            if "error" in result:
                error_dict[tool] = str(result["error"])
                continue
            # two pictures of a playing recording differ by themselves: a page that hides the headline and draws none of its own shows none
            if not result["value"] and "timeline.title" not in (page_probe.PAGES / f"{tool}.html").read_text(encoding="utf-8"):
                continue
            picture = Image.open(Path(folder) / f"{at}.png").convert("RGB")
            if headline == HEADLINE_LIST[0]:
                first_dict[(number, second)] = picture
            elif (number, second) in first_dict:
                first = first_dict.pop((number, second))
                if first.size != picture.size or ImageChops.difference(first, picture).getbbox() is not None:
                    shown_set.add(tool)

    return shown_set, error_dict


def test_only_the_tools_that_show_the_headline_offer_its_line_defect():
    # Defect: the split title covers the headline with its two halves, and its first box "Line under the title" said it had changed something
    # nobody can see. Fix: the tools that show no headline are named, and the Studio shows no box for its line there.
    hidden_set = set(config.settings.render.no_headline_templates)
    item_list = test_new_scenes_draw._make_new_scenes()
    main_list = [item for item in item_list
                 if (tuple(item["resolution"]) == page_probe.WIDE) != (item["tool"] in config.settings.render.tall_only_templates)]
    shown_set, error_dict = _find_headline_tools(item_list=main_list, is_every_animation=False)
    # a headline can be gone by the end, or stand in the other frame only: the tools without one are looked at everywhere
    rest_list = [item for item in item_list if item["tool"] not in shown_set]
    later_set, later_dict = _find_headline_tools(item_list=rest_list, is_every_animation=True)
    shown_set |= later_set
    for tool in sorted({item["tool"] for item in item_list}):
        error = error_dict.get(tool) or later_dict.get(tool)
        harness.check(f"{tool}: its example draws with a headline", error is None, str(error)[:300])
        harness.check(f"{tool}: it is named as a tool with no headline only when it shows none", (tool in shown_set) == (tool not in hidden_set),
                      f"the headline is {'shown' if tool in shown_set else 'not shown'}")
