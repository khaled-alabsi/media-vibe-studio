"""The `pixel_fx` web template: its contract and example hold together, every tool list knows it, the vendored pixel-art
engine keeps its licence files and has no font, and a render of every effect, wide and tall, draws what it says and draws
the same picture every time."""

import json
import re
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import presenter_place_service
from services import scene_render_service
from services import timeline_compile_service
from services import tool_index_service
from services import web_template_contract_service
from validators import scene_validator

TEMPLATES = config.PLAYBOOK_ROOT / "renderer_web" / "templates"
VENDOR = config.PLAYBOOK_ROOT / "renderer_web" / "vendor" / "pixelfx"
PAGE = TEMPLATES / "pixel_fx.html"
FONT_SUFFIXES = {".ttf", ".otf", ".woff", ".woff2", ".eot"}
IMPORT_LINE = re.compile(r"""^\s*(?:import|export)\b[^'"\n]*?from\s+["']([^"']+)["']""", re.MULTILINE)
FRAME_SIZE = {"wide": (1920, 1080), "tall": (1080, 1920)}
FPS = 15
VIVID_FLOOR = 140                                             # a pixel is "vivid" (an effect's colour, not the night sky) when its
VIVID_SPREAD = 90                                             # brightest channel is over this and its channels differ by over this
DARK_MEAN = 25.0                                              # the mean brightness (0 to 255) of a frame the screen has switched off
EACH_EFFECT = [
    # id, effect data, how long the effect runs (the contract's `does`), when it is looked at, and what the picture must show then
    ("count", {"effect": "countdown", "ramp": "neon", "number": 3}, 3.1, 1.0, "vivid"),
    ("level", {"effect": "level_up", "ramp": "gold", "text": "LEVEL UP!"}, 3.2, 1.6, "vivid"),
    ("combo", {"effect": "combo", "ramp": "fire", "text": "COMBO", "number": 5}, 1.5, 0.7, "vivid"),
    ("medal", {"effect": "achievement", "ramp": "gold", "text": "FIRST WIN", "detail": "UNLOCKED"}, 2.4, 1.2, "vivid"),
    ("coins", {"effect": "coin_collect", "ramp": "gold", "number": 8}, 2.5, 1.0, "vivid"),
    ("party", {"effect": "confetti"}, 3.4, 1.5, "vivid"),
    ("tv", {"effect": "crt_off", "part": "both"}, 2.0, 0.96, "dark"),
    ("wipe", {"effect": "glitch_wipe", "ramp": "cyber", "part": "both"}, 1.8, 0.9, "dark"),
]
GAP_S = 0.3                                                   # the page leaves this much after each effect's own length


def _read_contract() -> object:
    return web_template_contract_service.load_web_template_contracts()["pixel_fx"]


def _build_scene(effect_list: list[dict],
                 slug: str,
                 format_name: str,
                 length_list: list[float],
                 ramp: str = "neon",
                 crt: bool = True,
                 scale: float | None = None,
                 first_start: float = 0.0) -> Path:
    """Compile and render a pixel_fx scene of one animation per effect (animation n plays effect n) through the program's
    own steps, and give me the scene's folder. `first_start` is when the first animation's words begin, as after a
    voice's opening silence."""

    event_list = [{"animation": number, "action": "play", "targets": [effect["id"]]}
                  for number, effect in enumerate(effect_list, start=1)]
    web_data = {"effects": effect_list, "ramp": ramp, "backdrop": "night", "crt": crt, **({"scale": scale} if scale else {})}
    spec = {"template": "pixel_fx", "header": "Pixel effects",
            "web_data": web_data,
            "animations": [{"animation": event["animation"], "events": [{"action": event["action"], "targets": event["targets"]}]}
                           for event in event_list]}
    animation_list = []
    start = first_start
    for number, length in enumerate(length_list, start=1):
        animation_list.append({"index": number, "start": start, "end": start + length})
        start += length
    scene = {"slug": slug, "animations": animation_list, "duration": start + 0.6}
    timeline, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                                 resolution=FRAME_SIZE[format_name], fps=FPS)
    harness.check(f"the {format_name} pixel_fx scene compiles", report.ok, report.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    if not report.ok:
        return scene_dir
    if format_name == "tall":
        timeline["presenterFace"] = presenter_place_service.find_scene_presenter_face(
            presenter="young-woman", format_name="shorts", kind_name="video", template="agenda")
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check(f"the {format_name} pixel_fx scene renders", rendered["ok"], rendered["error"])

    return scene_dir


@lru_cache(maxsize=2)
def _render_each_effect(format_name: str) -> tuple[Path, list[float]]:
    """Render the eight effects one after the other, each in an animation as long as the effect runs, and give me the folder
    and the second each effect starts at."""

    effect_list = [{"id": effect_id, "hold": False, **data} for effect_id, data, _, _, _ in EACH_EFFECT]      # one effect at a time on the screen: none holds
    length_list = [duration + GAP_S for _, _, duration, _, _ in EACH_EFFECT]
    start_list = [sum(length_list[:index]) for index in range(len(length_list))]

    return _build_scene(effect_list=effect_list, slug=f"px-each-{format_name}", format_name=format_name,
                        length_list=length_list), start_list


def _cut_frame(scene_dir: Path,
               second: float) -> np.ndarray:
    """Give me the picture of the scene's film at `second`, as rows of red, green and blue."""

    frame_path = scene_dir / f"frame-{second:.2f}.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{second:.3f}", "-i", str(scene_dir / "video.mp4"),
                    "-frames:v", "1", str(frame_path)], check=True)

    return np.asarray(Image.open(frame_path).convert("RGB")).astype(int)


def _count_vivid(frame: np.ndarray) -> int:
    """Give me how many pixels hold an effect's bright colour (pink, gold, orange, cyan) and not the dim night sky."""

    top = frame.max(axis=2)
    spread = top - frame.min(axis=2)

    return int(((top > VIVID_FLOOR) & (spread > VIVID_SPREAD)).sum())


def _find_mean_brightness(frame: np.ndarray) -> float:
    return float(frame.mean())


def test_the_contract_is_registered_and_its_example_compiles():
    contract = _read_contract()
    harness.check("pixel_fx is a web template of the program", "pixel_fx" in config.WEB_TEMPLATE_NAMES, str(config.WEB_TEMPLATE_NAMES))
    harness.check("pixel_fx is offered in a tall video", "pixel_fx" in config.settings.render.tall_templates)
    example = contract.example
    effect_list = example["data"]["effects"]
    id_list = [effect["id"] for effect in effect_list]
    harness.check("the example gives every effect an id of its own", len(set(id_list)) == len(id_list), str(id_list))
    targeted = {target for event in example["events"] for target in event["targets"]}
    harness.check("every effect of the example is played by an event, and every event plays an effect of the example",
                  targeted == set(id_list), f"played {sorted(targeted)}, named {sorted(id_list)}")
    number_list = sorted({event["animation"] for event in example["events"]})
    spec = {"template": "pixel_fx", "header": "Pixel effects", "web_data": example["data"],
            "animations": [{"animation": number, "events": [{key: value for key, value in event.items() if key != "animation"}
                                                            for event in example["events"] if event["animation"] == number]}
                           for number in number_list]}
    scene = {"slug": "px-example", "duration": 4.0 * len(number_list) + 0.6,
             "animations": [{"index": number, "start": 4.0 * index, "end": 4.0 * index + 3.4}
                            for index, number in enumerate(number_list)]}
    _, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                          resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("the contract's example compiles into a timeline", report.ok, report.render_summary())


def test_every_effect_of_the_contract_has_a_drawing_in_the_page():
    contract = _read_contract()
    effect_choices = contract.data_schema["properties"]["effects"]["items"]["properties"]["effect"]["enum"]
    page_text = PAGE.read_text(encoding="utf-8")
    table = page_text[page_text.index("const EFFECTS"):]
    missing = [name for name in effect_choices if not re.search(rf"^\s*{name}\s*:", table, flags=re.MULTILINE)]
    harness.check("every effect a scene can name is a line of the page's table of effects", not missing, str(missing))
    harness.check("the contract offers the eight effects of the brief",
                  set(effect_choices) == {"countdown", "level_up", "combo", "achievement", "coin_collect", "confetti", "crt_off",
                                          "glitch_wipe"}, str(effect_choices))
    ramp_choices = contract.data_schema["properties"]["ramp"]["enum"]
    harness.check("the colours neon, cyber, matrix and night can be picked", {"neon", "cyber", "matrix", "night"} <= set(ramp_choices),
                  str(ramp_choices))
    harness.check("the old screen look is a switch of the scene", contract.data_schema["properties"]["crt"]["type"] == "boolean")


def test_the_tool_is_the_home_of_a_use_case_and_the_index_links_it():
    use_case_list = tool_index_service.load_use_cases()
    homes = [use_case.use_case_id for use_case in use_case_list if "pixel_fx" in [tool.tool for tool in use_case.tool_list]]
    harness.check("pixel_fx is the home of exactly one use case", len(homes) == 1, str(homes))
    index_text = (config.PLAYBOOK_ROOT / "agent-context" / "base" / "tool-index.md").read_text(encoding="utf-8")
    harness.check("the written tool index lists pixel_fx with its link", "- `pixel_fx`:" in index_text)


def test_the_vendored_engine_keeps_its_licence_files_and_no_font_and_no_import_is_missing():
    harness.check("the MIT licence of pixelfx is beside its code", (VENDOR / "LICENSE").read_text(encoding="utf-8").startswith("MIT License"))
    notice = (VENDOR / "NOTICE.md").read_text(encoding="utf-8")
    harness.check("the notice credits Hugo Duprez, Hollow Crown and Patch",
                  all(name in notice for name in ("Hugo Duprez", "Hollow Crown", "Patch")))
    harness.check("the notice says the pixelfx font is not copied", "font" in notice and "not here" in notice, notice[:400])
    code_list = sorted(VENDOR.rglob("*.js"))
    harness.check("the engine's source files are there", (VENDOR / "core" / "sim.js").exists() and (VENDOR / "core" / "act.js").exists()
                  and len(code_list) >= 20, str(len(code_list)))
    harness.check("no font file is copied", [path.name for path in VENDOR.rglob("*") if path.suffix.lower() in FONT_SUFFIXES] == [])
    unresolved = []
    for path in code_list + [PAGE]:
        for target in IMPORT_LINE.findall(path.read_text(encoding="utf-8")):
            if target.startswith(".") and not (path.parent / target).resolve().exists():
                unresolved.append((path.name, target))
    harness.check("every import of the page and of the vendored files points at a file that exists", not unresolved, str(unresolved))


def test_a_toasts_small_words_are_never_longer_than_its_big_words_defect():
    # Defect: the contract let the toast's small line be 14 characters while its big line was 12; a 14-character line ran out
    # of the toast's box on the right in a rendered frame. Fix: both lines are at most 12 characters.
    properties = _read_contract().data_schema["properties"]["effects"]["items"]["properties"]
    harness.check("the small words fit the box the big words make", properties["detail"]["maxLength"] <= properties["text"]["maxLength"],
                  f"detail {properties['detail']['maxLength']}, text {properties['text']['maxLength']}")


def _check_each_effect_draws(format_name: str) -> None:
    scene_dir, start_list = _render_each_effect(format_name=format_name)
    if not (scene_dir / "video.mp4").exists():
        return
    quiet = _cut_frame(scene_dir=scene_dir, second=start_list[1] - 0.1)      # between two effects: at second 0 the scene has not faded in yet
    quiet_vivid = _count_vivid(frame=quiet)
    quiet_brightness = _find_mean_brightness(frame=quiet)
    harness.check(f"the {format_name} frame before any effect is the sky: dim and not black",
                  quiet_vivid < 2000 and 8.0 < quiet_brightness < 90.0, f"{quiet_vivid} vivid pixels, brightness {quiet_brightness:.1f}")
    for (effect_id, data, _, look_at, shows), start in zip(EACH_EFFECT, start_list):
        frame = _cut_frame(scene_dir=scene_dir, second=start + look_at)
        if shows == "vivid":
            found = _count_vivid(frame=frame)
            harness.check(f"{format_name}: {data['effect']} draws its colours {look_at} s after it starts", found > quiet_vivid + 600,
                          f"{found} vivid pixels, {quiet_vivid} before any effect")
        else:
            before = _cut_frame(scene_dir=scene_dir, second=start + 0.05)
            brightness = _find_mean_brightness(frame=frame)
            harness.check(f"{format_name}: {data['effect']} turns the whole screen dark {look_at} s after it starts",
                          brightness < DARK_MEAN and brightness < 0.5 * _find_mean_brightness(frame=before),
                          f"brightness {brightness:.1f} against {_find_mean_brightness(frame=before):.1f} just after its start")


def test_every_effect_draws_in_a_wide_video():
    _check_each_effect_draws(format_name="wide")


def test_every_effect_draws_in_a_tall_video():
    _check_each_effect_draws(format_name="tall")


def _count_gold(frame: np.ndarray,
                top_share: float,
                bottom_share: float) -> int:
    """Give me how many gold pixels (red and green high, blue low) lie between two shares of the frame's height."""

    rows = frame[int(frame.shape[0] * top_share):int(frame.shape[0] * bottom_share)]
    red, green, blue = rows[..., 0], rows[..., 1], rows[..., 2]

    return int(((red > 200) & (green > 140) & (blue < 130)).sum())


def _build_words_scene(slug: str,
                       hold: bool | None,
                       length_list: list[float],
                       later_effect: dict | None = None) -> Path:
    """Render the project scene that showed the fault: a toast (BEST SETUP, 72.6 TOK/S, near the top) and LEVEL UP! in the
    first animation for about 6 s, then another effect in the second. `hold` is written on the two words' effects when it is not
    None."""

    holding = {} if hold is None else {"hold": hold}
    effect_list = [{"id": "level", "effect": "level_up", "ramp": "gold", "text": "LEVEL UP!", "x": 0.5, "y": 0.62, **holding},
                   {"id": "medal", "effect": "achievement", "ramp": "gold", "text": "BEST SETUP", "detail": "72.6 TOK/S",
                    "x": 0.5, "y": 0.16, **holding},
                   {"id": "later", **(later_effect or {"effect": "confetti", "x": 0.5, "y": 0.7})}]
    event_list = [{"animation": 1, "action": "play", "targets": ["level", "medal"], "step": 0.5},
                  {"animation": 2, "action": "play", "targets": ["later"]}]
    spec = {"template": "pixel_fx", "header": "Pixel effects",
            "web_data": {"effects": effect_list, "ramp": "neon", "backdrop": "night", "crt": True},
            "animations": [{"animation": event["animation"], "events": [{key: value for key, value in event.items() if key != "animation"}]}
                           for event in event_list]}
    animation_list = [{"index": 1, "start": 0.0, "end": length_list[0]},
                      {"index": 2, "start": length_list[0], "end": length_list[0] + length_list[1]}]
    scene = {"slug": slug, "animations": animation_list, "duration": sum(length_list) + 0.6}
    timeline, report = timeline_compile_service.compile_timeline(spec=VisualSpec.model_validate(spec), scene=scene,
                                                                 resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("the words scene compiles", report.ok, report.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    if not report.ok:
        return scene_dir
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("the words scene renders", rendered["ok"], rendered["error"])

    return scene_dir


def test_the_toast_and_level_up_words_stay_on_screen_until_the_scene_ends_defect():
    # Defect: in a real preview the achievement toast and the LEVEL UP words vanished 2 to 3 s after they played, so a scene
    # whose words ran 6 s ended on 10 s of empty starry sky. Fix: a words effect stays in its end state until the scene ends
    # (`hold`, on by default), unless a later wipe or crt_off clears the frame; with `hold` false it goes as before.
    held = _build_words_scene(slug="px-hold", hold=None, length_list=[6.0, 5.0])
    if (held / "video.mp4").exists():
        last = _cut_frame(scene_dir=held, second=10.8)
        toast = _count_gold(frame=last, top_share=0.06, bottom_share=0.36)
        level = _count_gold(frame=last, top_share=0.40, bottom_share=0.62)
        harness.check("10.8 s in, 5 s after the words played, the toast's words are still on the screen", toast > 1500,
                      f"{toast} gold pixels in the toast's rows")
        harness.check("10.8 s in, LEVEL UP! is still on the screen", level > 1500, f"{level} gold pixels in its rows")
    let_go = _build_words_scene(slug="px-hold-off", hold=False, length_list=[6.0, 5.0])
    if (let_go / "video.mp4").exists():
        last = _cut_frame(scene_dir=let_go, second=10.8)
        harness.check("with `hold` false the words are gone 5 s after they played",
                      _count_gold(frame=last, top_share=0.06, bottom_share=0.62) < 200,
                      f"{_count_gold(frame=last, top_share=0.06, bottom_share=0.62)} gold pixels")
    cleared = _build_words_scene(slug="px-hold-wipe", hold=None, length_list=[3.5, 2.1],
                                 later_effect={"effect": "glitch_wipe", "ramp": "cyber", "part": "both"})
    if (cleared / "video.mp4").exists():
        before = _cut_frame(scene_dir=cleared, second=3.3)
        after = _cut_frame(scene_dir=cleared, second=5.4)
        harness.check("the words are on the screen just before a wipe", _count_gold(frame=before, top_share=0.06, bottom_share=0.62) > 1500,
                      f"{_count_gold(frame=before, top_share=0.06, bottom_share=0.62)} gold pixels")
        harness.check("a wipe played later clears the held words for good",
                      _count_gold(frame=after, top_share=0.06, bottom_share=0.62) < 200,
                      f"{_count_gold(frame=after, top_share=0.06, bottom_share=0.62)} gold pixels")


def test_the_same_scene_renders_the_same_pictures_twice():
    effect_list = [{"id": "count", "effect": "countdown", "ramp": "neon"}, {"id": "party", "effect": "confetti"},
                   {"id": "wipe", "effect": "glitch_wipe", "part": "out"}]
    length_list = [1.5, 1.7, 1.2]
    first = _build_scene(effect_list=effect_list, slug="px-twice-a", format_name="wide", length_list=length_list)
    second = _build_scene(effect_list=effect_list, slug="px-twice-b", format_name="wide", length_list=length_list)
    first_keyframes = sorted((first / "keyframes").glob("t*.png"))
    second_keyframes = sorted((second / "keyframes").glob("t*.png"))
    harness.check("each render keeps one picture per animation", len(first_keyframes) == len(second_keyframes) == 3,
                  f"{len(first_keyframes)} and {len(second_keyframes)}")
    for one, other in zip(first_keyframes, second_keyframes):
        same = np.array_equal(np.asarray(Image.open(one).convert("RGB")), np.asarray(Image.open(other).convert("RGB")))
        harness.check(f"the picture at {one.stem} is the same in both renders", same)


def test_a_scaled_scene_draws_its_title_bigger_defect():
    # Defect: the owner found a video's opening title too small: a level-up title filled about a third of the frame's width,
    # and the tool had no way to make it bigger. Fix: the scene's `scale` makes every drawn pixel bigger.
    effect_list = [{"id": "title", "effect": "level_up", "text": "QWEN FLASH", "ramp": "neon"}]
    plain = _build_scene(effect_list=effect_list, slug="px-scale-1", format_name="wide", length_list=[3.0], crt=False)
    scaled = _build_scene(effect_list=effect_list, slug="px-scale-2", format_name="wide", length_list=[3.0], crt=False, scale=2)
    if (plain / "video.mp4").exists() and (scaled / "video.mp4").exists():
        plain_count = _count_vivid(frame=_cut_frame(scene_dir=plain, second=2.0))
        scaled_count = _count_vivid(frame=_cut_frame(scene_dir=scaled, second=2.0))
        harness.check("a scale of 2 draws the title with at least three times the bright pixels", scaled_count > 3 * plain_count,
                      f"{plain_count} at scale 1, {scaled_count} at scale 2")


def test_an_opening_title_shows_while_the_voice_is_still_silent_defect():
    # Defect: an opening card whose voice began after 2.5 s of silence showed an empty starry sky for those seconds, and its
    # title came only once the words began. Fix: the first animation's effects start with the scene, as a chapter card's do.
    effect_list = [{"id": "title", "effect": "level_up", "text": "QWEN FLASH", "ramp": "neon"}]
    late = _build_scene(effect_list=effect_list, slug="px-open-late", format_name="wide", length_list=[4.0], crt=False,
                        first_start=2.5)
    if (late / "video.mp4").exists():
        early_count = _count_vivid(frame=_cut_frame(scene_dir=late, second=1.5))
        harness.check("1.5 s in, before the voice's first word at 2.5 s, the title is already drawn", early_count > 1500,
                      f"{early_count} bright pixels")


TOAST_INNER_MARGIN_PX = 14                                    # a toast's box is cut this far in, so the night sky round its edge is not compared


def test_a_toast_stays_where_it_landed_while_later_toasts_arrive():
    # Reported in a draft video's opening: the frames at 22.5 s and 25 s differ, read as "each new toast makes the earlier ones
    # move". Rendered here: four toasts, one per animation, at their own x and y. The page's box of each toast and the picture inside
    # it are the same in every later animation; what differs between two such frames in a real opening is the held title's fireworks.
    toast_list = [{"id": f"win-{number}", "effect": "achievement", "text": f"TOAST {number}", "detail": "UNLOCKED", "x": x, "y": y}
                  for number, (x, y) in enumerate([(0.27, 0.3), (0.73, 0.3), (0.27, 0.6), (0.73, 0.6)], start=1)]
    # no crt layer: its glow blurs the neighbouring effects into a toast's colours by 1 or 2 steps of 255 as the others land
    scene_dir = _build_scene(effect_list=toast_list, slug="px-toasts-stay", format_name="wide", length_list=[3.0] * len(toast_list), crt=False)
    keyframe_list = sorted((scene_dir / "keyframes").glob("t*.png"))
    harness.check("each of the four animations keeps a picture", len(keyframe_list) == len(toast_list), str(keyframe_list))
    if len(keyframe_list) != len(toast_list):
        return
    snapshot_list = json.loads((scene_dir / "layout-report.json").read_text(encoding="utf-8"))["snapshots"]
    box_list_of_toast = {toast["id"]: [] for toast in toast_list}
    for snapshot in snapshot_list:
        for effect_box in snapshot["effectBoxes"]:
            box_list_of_toast[effect_box["id"]].append(effect_box["box"])
    for number, toast in enumerate(toast_list):
        box_list = box_list_of_toast[toast["id"]]
        harness.check(f"{toast['id']} is measured in the snapshot of its own animation and every later one",
                      len(box_list) == len(toast_list) - number, str(box_list))
        harness.check(f"{toast['id']} stands in the same box in every snapshot after it landed", all(box == box_list[0] for box in box_list),
                      str(box_list))
        left, top, right, bottom = (int(value) for value in box_list[0])
        picture_list = [np.asarray(Image.open(keyframe).convert("RGB")).astype(int)[top + TOAST_INNER_MARGIN_PX:bottom - TOAST_INNER_MARGIN_PX,
                                                                                     left + TOAST_INNER_MARGIN_PX:right - TOAST_INNER_MARGIN_PX]
                        for keyframe in keyframe_list[number:]]
        harness.check(f"{toast['id']} is drawn when it lands", _count_vivid(frame=picture_list[0]) > 200,
                      f"{_count_vivid(frame=picture_list[0])} bright pixels")
        harness.check(f"{toast['id']} looks the same in every later animation's picture",
                      all(np.array_equal(picture_list[0], picture) for picture in picture_list[1:]),
                      f"{[int(np.abs(picture_list[0] - picture).max()) for picture in picture_list]} largest change of a colour, per picture")


def _find_effects_overlap_details(effect_list: list[dict],
                                  animation_list: list[tuple[float, list[str]]],
                                  scale: float | None) -> list[str]:
    """Render a pixel_fx scene whose animation n lasts `animation_list[n][0]` seconds and plays the effects it names, through the
    program's own steps and the scene check's layout judgement, and give me the details of its EFFECTS_OVERLAP findings."""

    start = 0.0
    scene_animation_list = []
    for number, (length, _) in enumerate(animation_list, start=1):
        scene_animation_list.append({"index": number, "start": start, "end": start + length})
        start += length
    web_data = {"effects": effect_list, "ramp": "neon", "backdrop": "night", "crt": False, **({"scale": scale} if scale else {})}
    spec = {"template": "pixel_fx", "header": "Pixel effects", "web_data": web_data,
            "animations": [{"animation": number, "events": [{"action": "play", "targets": targets}]}
                           for number, (_, targets) in enumerate(animation_list, start=1)]}
    timeline, report = timeline_compile_service.compile_timeline(
        spec=VisualSpec.model_validate(spec), scene={"slug": "px-overlap", "animations": scene_animation_list, "duration": start + 0.6},
        resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("the overlap scene compiles", report.ok, report.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    timeline["layoutOnly"] = True
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("the overlap scene renders", rendered["ok"], rendered["error"])
    layout_report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)

    return [finding.detail for finding in layout_report.findings if finding.code == "EFFECTS_OVERLAP"]


def test_a_toast_is_as_wide_as_its_words_defect():
    # Defect: every achievement toast was 130 drawn pixels wide (780 px in a wide frame) whatever its words, so three short
    # badges could not stand side by side. Fix: a toast is as wide as its longer line of words, never wider than before.
    effect_list = [{"id": "short", "effect": "achievement", "text": "BEST", "detail": "16 GB", "x": 0.25, "y": 0.3},
                   {"id": "long", "effect": "achievement", "text": "FASTEST CARD", "detail": "UNLOCKED", "x": 0.5, "y": 0.7}]
    spec = {"template": "pixel_fx", "header": "Pixel effects",
            "web_data": {"effects": effect_list, "ramp": "neon", "backdrop": "night", "crt": False},
            "animations": [{"animation": 1, "events": [{"action": "play", "targets": ["short", "long"]}]}]}
    timeline, report = timeline_compile_service.compile_timeline(
        spec=VisualSpec.model_validate(spec), scene={"slug": "px-toast-width", "animations": [{"index": 1, "start": 0.0, "end": 3.0}],
                                                     "duration": 3.6},
        resolution=FRAME_SIZE["wide"], fps=FPS)
    harness.check("the toast scene compiles", report.ok, report.render_summary())
    scene_dir = Path(tempfile.mkdtemp())
    timeline["layoutOnly"] = True
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("the toast scene renders", rendered["ok"], rendered["error"])
    if not rendered["ok"]:
        return
    snapshot_list = json.loads((scene_dir / "layout-report.json").read_text(encoding="utf-8"))["snapshots"]
    width_of = {box["id"]: box["box"][2] - box["box"][0] for box in snapshot_list[-1]["effectBoxes"]}
    harness.check("a toast with the longest words allowed is at most the old full width of 780 px", 0 < width_of.get("long", 0) <= 780,
                  str(width_of))
    harness.check("the short toast is narrower than the long one and at most two thirds of 780 px",
                  0 < width_of.get("short", 0) < width_of.get("long", 0) and width_of.get("short", 0) <= 520, str(width_of))


OPENING_EFFECT_LIST = [{"id": "title", "effect": "level_up", "text": "QWEN FLASH", "ramp": "neon", "x": 0.5, "y": 0.3},
                       {"id": "win-a", "effect": "achievement", "text": "FASTEST", "detail": "UNLOCKED", "x": 0.27, "y": 0.66},
                       {"id": "win-b", "effect": "achievement", "text": "SMALLEST", "detail": "UNLOCKED", "x": 0.73, "y": 0.66},
                       {"id": "win-c", "effect": "achievement", "text": "CHEAPEST", "detail": "UNLOCKED", "x": 0.27, "y": 0.86},
                       {"id": "win-d", "effect": "achievement", "text": "BEST", "detail": "UNLOCKED", "x": 0.73, "y": 0.86}]


def test_two_toasts_drawn_over_each_other_are_found_by_the_scene_check_defect():
    # Defect: an opening scene's four achievement toasts at scale 1.8 stood on each other (each is about half the frame wide),
    # and "Check scene" listed no problem. Fix: the page tells the layout the box each effect fills and the check reports two
    # effects whose boxes cover each other as EFFECTS_OVERLAP, naming both; toasts placed far apart at the plain size are not.
    target_list = [effect["id"] for effect in OPENING_EFFECT_LIST]
    detail_list = _find_effects_overlap_details(effect_list=OPENING_EFFECT_LIST, animation_list=[(8.0, target_list)], scale=1.8)
    harness.check("the toasts at scale 1.8 are reported as drawn over each other", len(detail_list) >= 1, str(detail_list))
    harness.check("a finding names two of the toasts", any("'win-a'" in detail and "'win-b'" in detail for detail in detail_list),
                  str(detail_list))
    apart_list = [{**effect, "x": 0.2 if effect["x"] < 0.5 else 0.8} for effect in OPENING_EFFECT_LIST[1:3]]
    clear_list = _find_effects_overlap_details(effect_list=apart_list, animation_list=[(8.0, ["win-a", "win-b"])], scale=None)
    harness.check("two toasts at the plain size and 0.2 and 0.8 across stand clear of each other", clear_list == [], str(clear_list))


def test_a_title_and_toasts_whose_sparkles_and_fireworks_fly_round_each_other_are_not_reported_defect():
    # Defect: the overlap check measured a level_up by everything it draws (its pillar of light, sparkles and the fireworks that go
    # on for the whole scene) and an achievement with its speed lines and sparkles, so every opening scene with a title and
    # badges was reported as drawn over each other although the letters and the toasts' panels stand apart. Fix: a level_up is
    # measured by its title letters and an achievement by its panel; confetti has no box.
    effect_list = [{"id": "title", "effect": "level_up", "text": "QWEN FLASH", "ramp": "neon", "x": 0.5, "y": 0.08},
                   {"id": "win-a", "effect": "achievement", "text": "FASTEST", "detail": "UNLOCKED", "x": 0.5, "y": 0.33},
                   {"id": "win-b", "effect": "achievement", "text": "SMALLEST", "detail": "UNLOCKED", "x": 0.24, "y": 0.64},
                   {"id": "win-c", "effect": "achievement", "text": "CHEAPEST", "detail": "UNLOCKED", "x": 0.76, "y": 0.64},
                   {"id": "win-d", "effect": "achievement", "text": "BEST", "detail": "UNLOCKED", "x": 0.24, "y": 0.96},
                   {"id": "win-e", "effect": "achievement", "text": "NEWEST", "detail": "UNLOCKED", "x": 0.76, "y": 0.96},
                   {"id": "party", "effect": "confetti", "x": 0.5, "y": 0.5}]
    target_list = [effect["id"] for effect in effect_list]
    detail_list = _find_effects_overlap_details(effect_list=effect_list, animation_list=[(8.0, target_list)], scale=None)
    harness.check("the opening layout at the plain size has no effects drawn over each other", detail_list == [], str(detail_list))


def test_an_effect_a_wipe_has_cleared_does_not_overlap_the_one_that_comes_after_it_defect():
    # Defect (the other side of the overlap check): two effects at one place are only an overlap while both are on the screen.
    # Fix: the check reads the effects shown at each moment, so a toast a glitch wipe has cleared and the toast that takes
    # its place after the wipe are not reported, and without the wipe the same two are.
    effect_list = [{"id": "first", "effect": "achievement", "text": "FIRST", "detail": "UNLOCKED", "x": 0.5, "y": 0.5},
                   {"id": "second", "effect": "achievement", "text": "SECOND", "detail": "UNLOCKED", "x": 0.5, "y": 0.5},
                   {"id": "wipe", "effect": "glitch_wipe", "ramp": "cyber", "part": "both"}]
    without_wipe = _find_effects_overlap_details(effect_list=effect_list, animation_list=[(4.0, ["first"]), (4.0, ["second"])],
                                                 scale=None)
    harness.check("without a wipe the second toast covers the first, which is still held", len(without_wipe) >= 1, str(without_wipe))
    with_wipe = _find_effects_overlap_details(effect_list=effect_list,
                                              animation_list=[(4.0, ["first"]), (2.0, ["wipe"]), (4.0, ["second"])], scale=None)
    harness.check("after a wipe cleared the first toast the second one overlaps nothing", with_wipe == [], str(with_wipe))


TITLE_ROWS = (400, 510)                                       # the screen rows of a centred level_up title in a 1920 x 1080 frame
FIREWORK_COLUMNS = (500, 1420)                                # the columns the fireworks round that title stay inside
FIREWORK_CHANGE_FLOOR = 300                                   # screen pixels of the firework area whose colour must change in one second


def _make_vivid_mask(frame: np.ndarray) -> np.ndarray:
    """Give me, for each pixel of the picture, whether it holds an effect's bright colour and not the dim night sky."""

    top = frame.max(axis=2)

    return (top > VIVID_FLOOR) & ((top - frame.min(axis=2)) > VIVID_SPREAD)


def test_the_fireworks_of_a_held_level_up_go_on_while_its_title_stands_still_defect():
    # Defect: an opening card's LEVEL UP title played its fireworks for about 2 s and then everything froze, so the rest of
    # the scene showed a still picture. Fix: after the hold second the title stays as it is and new bursts keep firing round it
    # until the scene ends.
    effect_list = [{"id": "title", "effect": "level_up", "text": "QWEN FLASH", "ramp": "gold"}]
    scene_dir = _build_scene(effect_list=effect_list, slug="px-loop", format_name="wide", length_list=[7.0], crt=False)
    if not (scene_dir / "video.mp4").exists():
        return
    mask_by_second = {second: _make_vivid_mask(frame=_cut_frame(scene_dir=scene_dir, second=second)) for second in (4.0, 5.0, 6.0)}
    title_slice = (slice(*TITLE_ROWS), slice(*FIREWORK_COLUMNS))
    above_slice = (slice(150, TITLE_ROWS[0]), slice(*FIREWORK_COLUMNS))
    below_slice = (slice(TITLE_ROWS[1], 800), slice(*FIREWORK_COLUMNS))
    for earlier, later in ((4.0, 5.0), (5.0, 6.0)):
        changed = sum(int((mask_by_second[earlier][area] != mask_by_second[later][area]).sum()) for area in (above_slice, below_slice))
        harness.check(f"the fireworks above and below the title differ between {earlier} s and {later} s", changed > FIREWORK_CHANGE_FLOOR,
                      f"{changed} screen pixels changed colour, the floor is {FIREWORK_CHANGE_FLOOR}")
    title_before = mask_by_second[4.0][title_slice]
    title_after = mask_by_second[6.0][title_slice]
    harness.check("the title's words are drawn at 4 s", int(title_before.sum()) > 1500, f"{int(title_before.sum())} bright pixels")
    kept = int((title_before & title_after).sum()) / max(1, int(title_before.sum()))
    harness.check("the title's words stand where they stood 2 s later", kept > 0.95, f"{kept:.3f} of the title's bright pixels are still bright")
