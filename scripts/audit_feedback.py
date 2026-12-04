"""The feedback audit: check a Studio project against every item of the feedback register that a script can check.

Usage: python scripts/audit_feedback.py <project.json> [<full run folder>]

The register is `agent-context/audits/large-language-model-feedback.md`; each check below carries its item id. The
audit prints PASS or FAIL per item with the reason, and exits 1 when any item fails. Items the register marks `critic`
are read by the critic agent on the rendered video, never here.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

DIAGRAM_TOOLS = {"process_path", "breakdown", "board_mock", "hardware_stack"}
WALKTHROUGH_TOOL = "screen_recording"
USE_CASE_PLACES = ("company", "hospital", "university", "city office")


def read_words(scene: dict) -> str:
    return " ".join((animation.get("words") or "") for animation in scene.get("animations", []))


def read_all_words(project: dict) -> str:
    return " ".join(read_words(scene) for scene in project["scenes"])


def read_scene_text(scene: dict) -> str:
    """Every string the scene shows or says: its title, its data and its words."""

    return " ".join([scene.get("title", ""), " ".join(read_strings(scene.get("data", {}))), read_words(scene)])


def read_strings(value: object) -> list[str]:
    """Every text value inside a scene's data (never the field names, which are the program's words)."""

    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [text for item in value.values() for text in read_strings(item)]
    if isinstance(value, list):
        return [text for item in value for text in read_strings(item)]

    return []


def check_f02_f18(project: dict) -> tuple[bool, str]:
    for scene in project["scenes"]:
        words = read_words(scene).lower()
        if all(place in words for place in USE_CASE_PLACES) and "ask" in words and "approv" in words:
            return True, f"scene {scene['title']!r} names the four places with who asks and who approves"

    return False, "no scene names a company, a hospital, a university and a city office with who asks and who approves"


def check_f03(project: dict) -> tuple[bool, str]:
    count = sum(1 for scene in project["scenes"] if "frontend" in scene["title"].lower())

    return count >= 3, f"{count} scene titles name the frontend (3 needed)"


def check_f04(project: dict) -> tuple[bool, str]:
    text = read_all_words(project).lower() + " " + " ".join(read_scene_text(scene).lower() for scene in project["scenes"])

    return "to approve the approved" not in text, "no 'to approve the approved'"


def check_f06(project: dict) -> tuple[bool, str]:
    kept_effects = {"neon-radio", "cyberpunk", "announcer", "megaphone", "old-tape", "radio-drama"}    # the owner's kept sounds
    own_voice = project.get("voice") == "owner-nano" and project.get("voiceEffect") in (None, "", "telephone")
    ok = project.get("music") == "cyberpunk-synthwave-loop" and (own_voice or (project.get("voice") == "am_puck"
                                                                               and project.get("voiceEffect") in kept_effects | {"", None}))
    return ok, f"voice effect {project.get('voiceEffect')!r}, music {project.get('music')!r}, voice {project.get('voice')!r}"


def check_f05(project: dict) -> tuple[bool, str]:
    return project.get("music") == "cyberpunk-synthwave-loop", f"music {project.get('music')!r}"


def check_f07(project: dict) -> tuple[bool, str]:
    bad = [scene["title"] for scene in project["scenes"]
           if scene["template"] == WALKTHROUGH_TOOL and scene["data"].get("layout") != "full"]

    return not bad, f"recording scenes not full screen: {bad}" if bad else "every recording scene is full screen"


def check_f08(project: dict) -> tuple[bool, str]:
    words = read_all_words(project)
    versioned = {"Claude Haiku": r"Claude Haiku 5\.5", "Qwen": r"Qwen ?3\.8"}
    problems = []
    named = 0
    for family, with_version in versioned.items():
        first = re.search(rf"{family}\b[ -]?\S*", words)
        if not first:
            continue
        named += 1
        if not re.match(with_version, words[first.start():]):
            problems.append(first.group(0))

    return named > 0 and not problems, f"first mention without its version: {problems}" if problems else "every model is first named with its version"


def check_f09(project: dict) -> tuple[bool, str]:
    first = project["scenes"][0]

    return "fork of Strata" in read_scene_text(first), "scene 1 says HotRod is a fork of Strata"


def check_f10(project: dict) -> tuple[bool, str]:
    hits = [scene["title"] for scene in project["scenes"] if re.search(r"\bbranch", read_scene_text(scene), re.I)]

    return not hits, f"the word 'branch' is in: {hits}" if hits else "no 'branch'"


def check_f11(project: dict) -> tuple[bool, str]:
    looks = set()
    for scene in project["scenes"]:
        if scene["template"] == "retro_dialogue":
            looks |= {person.get("look") for person in scene["data"].get("characters", [])}

    return bool(looks & {"hacker", "android"}), f"talk looks: {sorted(look for look in looks if look)}"


def check_f12(project: dict) -> tuple[bool, str]:
    text = read_all_words(project).lower()
    hits = [phrase for phrase in ("other local models", "local models", "one of the local") if phrase in text]

    return not hits, f"sentences about local models: {hits}" if hits else "no sentence about other local models"


def check_f13(project: dict) -> tuple[bool, str]:
    off = [scene["title"] for scene in project["scenes"]
           if scene["template"] in DIAGRAM_TOOLS and scene["data"].get("camera_zoom") == 0]

    return not off, f"camera off in: {off}" if off else "no diagram scene has the camera turned off"


def check_f15(project: dict) -> tuple[bool, str]:
    for scene in project["scenes"]:
        if scene["template"] == "retro_dialogue":
            speakers = [animation.get("speaker", "narrator") for animation in scene["animations"]]
            if "woman" in speakers and "man" in speakers:
                return True, f"{scene['title']!r}: speakers {speakers}"

    return False, "the talk has no woman and man voices"


def check_f16(project: dict) -> tuple[bool, str]:
    for scene in project["scenes"]:
        if scene["template"] == "retro_dialogue":
            first = scene["animations"][0]

            return first.get("speaker", "narrator") == "narrator" and bool(first.get("words")), \
                f"{scene['title']!r} opens with {first.get('speaker', 'narrator')!r}"

    return False, "no talk scene"


def closing_score_scene(project: dict) -> dict | None:
    """The score screen that closes the quick first part: with an optional card (a chapter scene) the score screen sits
    before it, only design recordings in between; without one it is the last scene."""
    scenes = project["scenes"]
    chapter = next((i for i, scene in enumerate(scenes) if scene["template"] == "chapter"), None)
    index = (chapter if chapter is not None else len(scenes)) - 1       # with no card (a short) the design recordings close the video
    while index >= 0 and scenes[index]["template"] == "screen_recording":
        index -= 1
    return scenes[index] if index >= 0 and scenes[index]["template"] == "score_screen" else None


def check_f19(project: dict) -> tuple[bool, str]:
    scene = closing_score_scene(project)
    return scene is not None, ("the quick first part closes with the score screen" if scene else
                               "no score screen closes the quick first part (before the optional card and the design recordings)")


def check_f20(project: dict) -> tuple[bool, str]:
    first_scene = None
    for scene in project["scenes"]:
        if re.search(r"faults? fixed|fixed", read_scene_text(scene), re.I) and scene["template"] in ("results_table", "score_screen"):
            first_scene = scene
            break
    if first_scene is None:
        return False, "no scene shows faults fixed"
    words = read_words(first_scene).lower()
    explained = ("such as" in words or "for example" in words) and "fixed" in words
    last = closing_score_scene(project) or project["scenes"][-1]
    last_words = read_words(last).lower()
    last_explained = ("such as" in last_words or "for example" in last_words)

    return explained and last_explained, (f"first scene showing it: {first_scene['title']!r}, explained with an example: "
                                          f"{explained}; score screen explained: {last_explained}")


COUNTED_THINGS = ("requirement", "fault", "token", "gigabyte", "megahertz", "minute", "hour", "second", "page", "step", "quote",
                  "column", "card", "item", "box", "word", "line", "parameter", "dollar", "percent", "column", "department",
                  "round", "repair", "check", "tests", "scene", "file", "terabyte", "pip", "time", "total", "price", "amount", "budget",
                  "limit", "reserved", "cost", "order", "request", "threshold", "euro", "dollar", "model", "build")
NAMES_WITH_NUMBERS = re.compile(r"(Qwen ?3\.8(?:[- ]Flash[- ]Next|[- ]27B)?|Claude Haiku 5\.5|Haiku 5\.5|IQ3_S|IQ3|Unit 7|RTX \d+ ?\w*|"
                                r"U D Q four K X L|UD-Q4_K_XL|Q4_K_XL|A4|M\.2|DDR4|\b(?:model|branch|step|scene|animation) (?:one|two|three|four|five))", re.I)
COMPARISON = re.compile(r"\b(fixes more|fixed more|fix more|faster|slower|better|worse|far ahead|far faster|stronger|cleaner|more)\b", re.I)
SPELLED_NUMBERS = r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|sixteen|seventeen|twenty|thirty|forty|fifty|hundred|thousand)"


def check_f89(project: dict) -> tuple[bool, str]:
    """Every sentence that says a number says what it counts, and every comparison names what it compares: a sentence with a
    number and no counted thing, or with a comparison word and no number, is listed (the owner: any fact or number said
    without what it means is flagged)."""

    flagged = []
    for scene in project["scenes"]:
        for index, animation in enumerate(scene.get("animations", []), 1):
            for sentence in re.split(r"(?<=[.!?])\s+", (animation.get("words") or "").strip()):
                if not sentence:
                    continue
                bare = NAMES_WITH_NUMBERS.sub(" ", sentence)
                has_number = re.search(r"\d", bare) or re.search(rf"\b{SPELLED_NUMBERS}\b", bare, re.I)
                lowered = sentence.lower()
                counts_something = any(thing in lowered for thing in COUNTED_THINGS)
                if has_number and not counts_something:
                    flagged.append(f"{scene['title']} #{index}: number without what it counts: {sentence[:90]!r}")
                elif COMPARISON.search(sentence) and not has_number and "?" not in sentence and "step by step" not in lowered:
                    flagged.append(f"{scene['title']} #{index}: comparison without what it counts: {sentence[:90]!r}")
    detail = "; ".join(flagged[:12]) + (f" ... {len(flagged)} in all" if len(flagged) > 12 else "")

    return not flagged, detail or "every number says what it counts, every comparison what it compares"


def check_f21(project: dict) -> tuple[bool, str]:
    hits = [scene["title"] for scene in project["scenes"] if re.search(r"euro|€|\bEUR\b", read_scene_text(scene), re.I)]

    return not hits, f"euros in: {hits}" if hits else "no euro anywhere"


def check_f107(project: dict) -> tuple[bool, str]:
    said = [scene.get("title") or scene["template"] for scene in project["scenes"]
            if re.search(r"not measured|unmeasured|unknown|no data|(?:did not|didn't|do not|don't|never|not) (?:measure|test|know|check|run|cover)|not (?:tested|checked|known)", read_scene_text(scene), re.I)]
    hardware = [scene for scene in project["scenes"] if scene["template"] == "hardware_stack"]
    without_context = [scene.get("title") or "hardware" for scene in hardware
                       if not any(part.get("kind") == "context" for part in scene["data"].get("parts", []))]
    problems = [f"says what was not measured: {said}" if said else "", f"no Context block in: {without_context}" if without_context else ""]
    text = "; ".join(item for item in problems if item)

    return not text, text or "the Context block is shown and nothing says not measured"


def check_f108(project: dict) -> tuple[bool, str]:
    hits = [scene.get("title") or scene["template"] for scene in project["scenes"]
            if re.search(r"\bround (?:\d|one|two|three)\b|first round", read_scene_text(scene), re.I)]

    return not hits, f"says round 1 or round 2: {hits}" if hits else "no round numbers"


def check_f109(project: dict) -> tuple[bool, str]:
    hits = [scene.get("title") or scene["template"] for scene in project["scenes"]
            if len(set(re.findall(r"\d{1,3},\d{3} tokens", " ".join(read_strings(scene.get("data", {})))))) > 2]

    return not hits, f"lists several prompt sizes: {hits}" if hits else "one prompt size per model"


def check_f110(project: dict) -> tuple[bool, str]:
    repeated = [scene.get("title") or scene["template"] for scene in project["scenes"]
                if scene["template"] in ("face_off", "score_screen") and re.search(r"\b13\b", read_scene_text(scene))]

    return len(repeated) <= 1, f"the result 13 of 14 stands in {len(repeated)} scenes" if len(repeated) > 1 else "the result stands in one scene"


def check_f112(project: dict) -> tuple[bool, str]:
    hits = []
    for scene in project["scenes"]:
        if scene["template"] == "face_off" and (scene["data"].get("banner") or scene["data"].get("stake")):
            actions = [event["action"] for animation in scene.get("animations", []) for event in animation.get("events", [])]
            if ("banner" in scene["data"] and "banner" not in actions) or (scene["data"].get("stake") and "stake" not in actions):
                hits.append(scene.get("title") or "face_off")

    return not hits, f"face-off scenes whose banner shows before it is spoken: {hits}" if hits else "every banner has its own event"


def check_f113(project: dict) -> tuple[bool, str]:
    hits = []
    for scene in project["scenes"]:
        if scene["template"] == "stat_blocks" and any(len(block.get("numbers", [])) > 1 for block in scene["data"].get("blocks", [])):
            actions = [event["action"] for animation in scene.get("animations", []) for event in animation.get("events", [])]
            if "focus" not in actions:
                hits.append(scene.get("title") or "stat_blocks")

    return not hits, f"number scenes with no frame on the spoken number: {hits}" if hits else "every number scene frames the spoken number"


def check_f115(project: dict) -> tuple[bool, str]:
    wrong = [block.get("title") for scene in project["scenes"] if scene["template"] == "hardware_stack"
             for block in scene["data"].get("blocks", []) if block.get("icon") in ("🎮", "🧩")]

    return not wrong, f"icons that are not the real part: {wrong}" if wrong else "the icons are the real parts"


def check_f23(project: dict) -> tuple[bool, str]:
    counts = {}
    for scene in project["scenes"]:
        if scene["template"] == WALKTHROUGH_TOOL and not scene["title"].startswith("The design:"):
            model = scene["title"].split(":")[0]
            counts[model] = counts.get(model, 0) + 1
    ok = len(counts) >= 2 and len(set(counts.values())) == 1 and min(counts.values()) >= 5

    return ok, f"walkthrough scenes per model: {counts}"


def check_f25(project: dict) -> tuple[bool, str]:
    first = project["scenes"][0]

    return first["title"] == "Benchmarking", f"scene 1 title {first['title']!r}"


def check_f26(project: dict) -> tuple[bool, str]:
    return project.get("styleColours", {}).get("accent") == "#0d664a", f"accent {project.get('styleColours', {}).get('accent')!r}"


def check_f27(project: dict) -> tuple[bool, str]:
    words = read_all_words(project)
    if "5060" not in words:
        return True, "the card is not named"

    return bool(re.search(r"5060 T I", words)) and not re.search(r"5060 Ti", words), "the card is spelled 'T I'"


def check_f28(project: dict) -> tuple[bool, str]:
    return "only to repair" in read_all_words(project).lower(), "the follow-up calls are said to be only to repair"


def check_f29(project: dict) -> tuple[bool, str]:
    faces = [scene["title"] for scene in project["scenes"] if (scene.get("avatar") or {}).get("show")]

    return not faces, f"scenes with a face: {faces}" if faces else "no scene has a face"


def check_f30(project: dict) -> tuple[bool, str]:
    hits = [scene["title"] for scene in project["scenes"] if re.search(r"front end|back end", read_scene_text(scene), re.I)]

    return not hits, f"'front end' or 'back end' in: {hits}" if hits else "frontend and backend are one word"


def check_f32(project: dict) -> tuple[bool, str]:
    missing = []
    for scene in project["scenes"]:
        if scene["template"] == WALKTHROUGH_TOOL:
            has_zoom = any(event.get("action") == "zoom" for animation in scene["animations"] for event in animation.get("events", []))
            if not has_zoom:
                missing.append(scene["title"])

    return not missing, f"walkthroughs with no zoom: {len(missing)} of them" if missing else "every walkthrough zooms"


def check_f31(project: dict, run_folder: Path | None) -> tuple[bool, str]:
    if run_folder is None:
        return False, "no run folder given: render the video and pass its run folder"
    runs = sorted((run_folder / "_runs").glob("*/run.json"))
    if not runs:
        return False, "no run record"
    record = json.loads(runs[-1].read_text(encoding="utf-8"))
    blocked = [slug for slug, item in record["items"].items() if item["status"] == "blocked"]

    return not blocked, f"scenes refused by the checks: {blocked}" if blocked else "no scene refused"


def check_f80(project: dict, run_folder: Path | None) -> tuple[bool, str]:
    """A Short (kind short) is at most 180 seconds long, or YouTube does not take it as a Short."""

    if project.get("kind") != "short":
        return True, "not a short"
    if run_folder is None:
        return True, "no run folder given; the length is read from a render's 03_timing.json"
    timing = json.loads((run_folder / "03_timing.json").read_text(encoding="utf-8"))
    seconds = sum(scene["duration"] for scene in timing["scenes"])
    return seconds <= 180, f"the short runs {seconds:.1f} s; a YouTube Short may run at most 180 s"


# items about scenes only the long video has (the process talk, the frontend scenes, the score screen as last scene, the
# per-model walkthroughs); every other item holds for a short as well, "Qwen fixes more" included (F20)
ONLY_FOR_THE_LONG_VIDEO = {"F02/F18", "F03", "F11", "F15", "F16", "F19", "F23", "F28"}


def main() -> int:
    project = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    run_folder = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    checks = [("F02/F18", check_f02_f18), ("F03", check_f03), ("F04", check_f04), ("F05", check_f05), ("F06", check_f06),
              ("F07", check_f07), ("F08", check_f08), ("F09", check_f09), ("F10", check_f10), ("F11", check_f11),
              ("F12", check_f12), ("F13", check_f13), ("F15", check_f15), ("F16", check_f16), ("F19", check_f19),
              ("F20", check_f20), ("F21", check_f21), ("F89", check_f89), ("F23", check_f23), ("F25", check_f25), ("F26", check_f26),
              ("F27", check_f27), ("F28", check_f28), ("F29", check_f29), ("F30", check_f30), ("F32", check_f32),
              ("F107", check_f107), ("F108", check_f108),
              ("F109", check_f109), ("F110", check_f110),
              ("F112", check_f112), ("F113", check_f113),
              ("F115", check_f115)]
    failed = 0
    for item_id, check in checks:
        if project.get("kind") == "short" and item_id in ONLY_FOR_THE_LONG_VIDEO:
            print(f"n/a   {item_id}  only for the long video; not asked of a short")
            continue
        ok, reason = check(project)
        failed += 0 if ok else 1
        print(f"{'PASS' if ok else 'FAIL'}  {item_id}  {reason}")
    ok, reason = check_f31(project, run_folder)
    failed += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'}  F31  {reason}")
    ok, reason = check_f80(project, run_folder)
    failed += 0 if ok else 1
    print(f"{'PASS' if ok else 'FAIL'}  F80  {reason}")
    print(f"{failed} item(s) failed")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
