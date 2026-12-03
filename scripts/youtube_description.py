"""Writes the YouTube description of the benchmarking video: what the test is, the results, the chapters (time stamps)
and the credits for what the video uses.

Usage: .venv/Scripts/python scripts/youtube_description.py <short project.json> <full/video-N folder> [<out.txt>]
The chapters come from the run's own timing (03_timing.json), so they match the rendered video.
The text is written to temp/youtube/description.txt unless an output file is given.
"""

import json
import sys
from pathlib import Path

CHAPTER_NAMES = {
    "Benchmarking": "The two models and the task",
    "The setup": "The setup: how every model is tested",
    "The task": "The task: a purchase-request app",
    "The hardware": "The hardware: where Qwen runs",
    "The speed": "The speed of Qwen on this PC",
    "The results": "The results",
    "The final score": "The final score",
    "The design: Claude Haiku 5.5": "The design of Claude Haiku 5.5's app",
    "The design: Qwen 3.8 Flash Next": "The design of Qwen 3.8 Flash Next's app",
    "The full walkthroughs": "Optional: the full walkthroughs of both apps",
}

HEAD = """A test of how a cloud model and a local model build the same app. This video is part of testing the best way to make and upload these videos; it stays private until the setup is ready.

THE TEST
One task for both models: build a purchase-request app (a process with many requirements, with an API and a user interface). Each model builds the whole app alone. Then every requirement is checked in a browser. What fails is sent back to the model in at most two follow-up calls, only to repair the faults found. The score is how many of the 14 requirements work.

THE MODELS
- Claude Haiku 5.5, in the cloud
- Qwen 3.8 Flash Next, IQ3_S build, on HotRod (a fork of Strata), on my own PC: an RTX 5060 Ti with 16 GB, 16 GB of main memory (XMP on, 3600 MHz) and an M.2 NVMe SSD; the model file is about 68 GB

THE RESULTS
- First build: Claude Haiku 5.5 meets 13 of 14 requirements, Qwen 3.8 Flash Next 12 of 14
- After the repairs: both reach 14 of 14
- Faults fixed: Claude Haiku 5.5 fixed 7 of its 11 faults, Qwen 3.8 Flash Next 16 of its 17
- Working time: Claude Haiku 5.5 19 minutes, Qwen 3.8 Flash Next 4 hours 21 minutes
- Speed of Qwen 3.8 Flash Next on this PC, reading and writing in tokens a second: a 1-page prompt 264 and 30, 11 pages 889 and 38, 32 pages 954 and 34, 333 pages 1,093 and 28

CHAPTERS (the first part is the short version; after the card at {optional} the full walkthroughs are optional)
"""

DISCLAIMER = """
DISCLAIMER
This video is an experiment and is provided "as is", for information only, with no warranty of any kind. The results come from one test on one computer and may not hold for other tasks, settings or hardware. The apps, the scores and this description were made with the help of AI, which can make mistakes; nothing here is professional advice. The author is not responsible or liable for any loss, damage or decision that follows from using or relying on this video or the apps shown. Model names and products belong to their owners; no affiliation or endorsement is claimed.
"""

CREDITS = """
CREDITS AND RESOURCES
- Music: "Cyberpunk synthwave loop", made for this project from plain notes, CC0 1.0 (no credit needed)
- Voice: Kokoro text-to-speech, voice "Puck" (model weights under Apache-2.0), with a radio effect added
- Fonts: Press Start 2P and Inter, both under the SIL Open Font License 1.1
- Icons: Tabler Icons, MIT licence
- Made with Media Vibe Studio (AGPL-3.0)
- The apps were written by the models and checked automatically; the walkthroughs are screen recordings of those apps.
"""


def stamp(seconds: float) -> str:
    return f"{int(seconds // 60)}:{int(seconds % 60):02d}"


def build(project: dict, timing: list[dict]) -> str:
    lines = []
    clock = 0.0
    optional = "0:00"
    for scene, item in zip(project["scenes"], timing):
        title = scene["title"]
        if title in CHAPTER_NAMES:
            name = CHAPTER_NAMES[title]
        else:
            model, _, part = title.partition(": ")
            name = f"Walkthrough, {model}: {part}"
        if scene["template"] == "chapter":
            optional = stamp(clock)
        lines.append(f"{stamp(clock)} {name}")
        clock += item["duration"]

    return HEAD.format(optional=optional) + "\n".join(lines) + "\n" + CREDITS + DISCLAIMER


if __name__ == "__main__":
    project = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    timing = json.loads((Path(sys.argv[2]) / "03_timing.json").read_text(encoding="utf-8"))["scenes"]
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parent.parent / "temp" / "youtube" / "description.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(project, timing), encoding="utf-8")
    print(f"written {out}")
