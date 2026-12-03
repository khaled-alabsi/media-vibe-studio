"""Checks the short version of the benchmarking video against the owner's feedback.

Usage: .venv/Scripts/python scripts/audit_short.py <short project.json> <long project.json> [<full/video-N folder>]

F37: wide kind, and (when a run folder is given) 3 to 4 minutes long.
F44: after the short part, a card and the full walkthrough scenes of both models.
F38: every scene's words are a rewrite shorter than the long version's words, never the same text.
The register items that hold in any video (F10, F12, F21, F26, F27, F29, F30) are run on the short project too.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_feedback as shared  # noqa: E402


def scene_words(scene: dict) -> list[str]:
    return [animation.get("words", "") for animation in scene["animations"]]


def check_f37(project: dict, run_folder: Path | None) -> tuple[bool, str]:
    if project.get("kind") != "long":
        return False, f"kind is {project.get('kind')!r}, not long (wide)"
    if run_folder is None:
        return True, "wide; no run folder given, so the length is not checked"
    timing = json.loads((run_folder / "03_timing.json").read_text(encoding="utf-8"))["scenes"]
    # the short part ends at the chapter card that starts the optional full walkthroughs (F44)
    end = next((index for index, scene in enumerate(project["scenes"]) if scene["template"] == "chapter"), len(timing))
    seconds = sum(item["duration"] for item in timing[:end])

    return 180 <= seconds <= 240, f"length {int(seconds // 60)} min {int(seconds % 60)} s (wanted 3 to 4 minutes)"


def check_f38(short: dict, long: dict) -> tuple[bool, str]:
    long_by_title = {scene["title"]: scene for scene in long["scenes"]}
    problems = []
    for scene in short["scenes"]:
        original = long_by_title.get(scene["title"])
        if original is None or scene["template"] == "screen_recording":  # the optional walkthroughs are kept whole (F44)
            continue
        short_text = " ".join(scene_words(scene))
        long_text = " ".join(scene_words(original))
        if short_text == long_text:
            problems.append(f"{scene['title']}: same text as the long video")
        elif len(short_text.split()) >= 0.8 * len(long_text.split()):
            problems.append(f"{scene['title']}: {len(short_text.split())} words against {len(long_text.split())}")

    return not problems, "; ".join(problems) if problems else "every scene's words are a shorter rewrite"


def check_f44(project: dict) -> tuple[bool, str]:
    templates = [scene["template"] for scene in project["scenes"]]
    if "chapter" not in templates:
        return False, "no card that starts the optional walkthroughs"
    after = project["scenes"][templates.index("chapter") + 1:]
    titles = [scene["title"] for scene in after if scene["template"] == "screen_recording"]
    models = [model for model in ("Claude Haiku 5.5", "Qwen3.8-Flash-Next") if any(title.startswith(model) for title in titles)]

    return len(models) == 2, f"optional walkthroughs: {len(titles)} scenes, models {models}"


def main() -> int:
    short = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    long = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    run_folder = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    results = [("F37", check_f37(short, run_folder)), ("F38", check_f38(short, long)), ("F44", check_f44(short))]
    for item_id, check in [("F10", shared.check_f10), ("F12", shared.check_f12), ("F21", shared.check_f21), ("F26", shared.check_f26),
                           ("F27", shared.check_f27), ("F29", shared.check_f29), ("F30", shared.check_f30)]:
        results.append((item_id, check(short)))
    failed = 0
    for item_id, (ok, reason) in results:
        failed += 0 if ok else 1
        print(f"{'PASS' if ok else 'FAIL'}  {item_id}  {reason}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
