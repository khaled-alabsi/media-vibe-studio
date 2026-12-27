"""Films the same scenes with several versions of the film model, one after the other on one card of the PC, so the versions can be compared.

Usage, from the program folder, in the background: .venv/bin/python -u scripts/song-videos/compare_film_versions.py <plan.json> [--card 0]
The plan holds "ref_dir" (the folder of the pictures, where the clips come back), "scenes" as make_moving_scenes.sh reads them, and "versions":
{"name", "add_ons": [{"file", "strength"}], "word"}, where "word" stands in front of the scene's words when a version needs one. A scene keeps its
picture, words, seed and size in every version. A clip is called <scene>--<version>.mp4; one that is there already is left out, so a new start
goes on where the last one ended. Prints FILMED or FAILED for each clip, and TEST ENDED at the end.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path

FILMING_SCRIPT = Path(__file__).resolve().parent / "make_moving_scenes.sh"  # films the scenes of a list on the PC


def build_scene_list(plan: dict) -> list[dict]:
    """Give me every scene in every version, all versions of one scene behind each other."""

    scene_list = []
    for scene in plan["scenes"]:
        for version in plan["versions"]:
            word = version.get("word", "")
            prompt = f"{word} {scene['prompt']}" if word else scene["prompt"]
            scene_list.append({**scene, "id": f"{scene['id']}--{version['name']}", "prompt": prompt, "add_ons": version["add_ons"]})

    return scene_list


def _film_scene(plan_name: str,
                ref_dir: str,
                scene: dict,
                card_number: str) -> bool:
    """Film one scene on the PC and say whether its clip came back."""

    with tempfile.TemporaryDirectory() as work_folder:
        list_path = Path(work_folder) / f"{plan_name}.json"
        list_path.write_text(json.dumps({"ref_dir": ref_dir, "scenes": [scene]}), encoding="utf-8")
        command = ["bash", str(FILMING_SCRIPT), str(list_path), "--card", card_number, scene["id"]]
        finished = subprocess.run(command, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False)
    last_words = " | ".join(finished.stdout.strip().splitlines()[-2:])
    print(f"  {last_words}", flush=True)

    return f"made {scene['id']} " in finished.stdout and "SCENES MADE" in finished.stdout


def main() -> None:
    """Film every clip of the plan that is not there yet."""

    parser = argparse.ArgumentParser()
    parser.add_argument("plan")
    parser.add_argument("--card", default="0")
    arguments = parser.parse_args()
    plan_path = Path(arguments.plan)
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    for scene in build_scene_list(plan=plan):
        if (Path(plan["ref_dir"]) / f"{scene['id']}.mp4").exists():
            continue
        is_filmed = _film_scene(plan_name=plan_path.stem,
                                ref_dir=plan["ref_dir"],
                                scene=scene,
                                card_number=arguments.card)
        print(f"{time.strftime('%H:%M')} {'FILMED' if is_filmed else 'FAILED'} {scene['id']}", flush=True)
    print("TEST ENDED", flush=True)


if __name__ == "__main__":
    main()
