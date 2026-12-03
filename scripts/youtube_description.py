"""Writes the YouTube description of the benchmarking video: what the test is, the results, the chapters (time stamps)
and the credits for what the video uses.

Usage: .venv/Scripts/python scripts/youtube_description.py <short project.json> <full/video-N folder> [<out.txt>]
The chapters come from the run's own timing (03_timing.json), so they match the rendered video.
The part every video shares (credits, disclaimer) is read from agent-context/youtube/fixed-description.txt; the rest is built here.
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
    "The full walkthroughs": "Optional: the details, starting with the business logic",
    "Where a process like this is needed": "The process: where it is needed",
    "A request from an employee": "The process: a request from an employee",
    "The process": "The process: the steps and side paths",
}

TITLE = "HotRod (a fork of Strata): Qwen 3.8 Flash Next vs Claude Haiku 5.5, building the same app"
TAGS = ["HotRod", "Strata", "HotRod fork of Strata", "Qwen 3.8 Flash Next", "Qwen", "Claude Haiku 5.5", "Claude", "local LLM", "LLM benchmark", "AI coding benchmark", "llama.cpp", "RTX 5060 Ti"]

HEAD = """A test of how a cloud model (Claude Haiku 5.5) and a local model (Qwen 3.8 Flash Next, run with HotRod, a fork of Strata) build the same app. This video is part of testing the best way to make and upload these videos.

THE TEST
One task for both models: build a purchase-request app (a process with many requirements, with an API and a user interface). Each model builds the whole app alone. Then every requirement is checked in a browser. What fails is sent back to the model in at most two follow-up calls, only to repair the faults found. The score is how many of the 14 requirements work.

THE MODELS
- Claude Haiku 5.5, in the cloud
- Qwen 3.8 Flash Next, IQ3_S build, on HotRod (a fork of Strata), on my own PC: an RTX 5060 Ti with 16 GB, 16 GB of main memory (XMP on, 3600 MHz) and an M.2 NVMe SSD; the model file is about 84 GB (54.8 GB of weights and a 28.8 GB table that can stay on the disk), so 16 GB sit on the card, 16 GB in memory and about 52 GB on the disk

THE RESULTS
- First build: Claude Haiku 5.5 meets 13 of 14 requirements, Qwen 3.8 Flash Next 12 of 14
- After the repairs: both reach 14 of 14
- Faults fixed: Claude Haiku 5.5 fixed 7 of its 11 faults, Qwen 3.8 Flash Next 16 of its 17
- Working time: Claude Haiku 5.5 19 minutes, Qwen 3.8 Flash Next 4 hours 21 minutes
- Speed of Qwen 3.8 Flash Next on this PC, reading and writing in tokens a second: a 1-page prompt 264 and 30, 11 pages 889 and 38, 32 pages 954 and 34, 333 pages 1,093 and 28

CHAPTERS (the first part is the short version; after the card at {optional} the details are optional: the business logic of the process, then the full walkthroughs)
"""

SHORT_TITLE = "Qwen 3.8 Flash Next on HotRod vs Claude Haiku 5.5: same app, which wins? #Shorts"
SHORT_HEAD = """The short version: Claude Haiku 5.5 (cloud) and Qwen 3.8 Flash Next IQ3_S (local, run with HotRod, a fork of Strata, on my own PC) build the same purchase-request app. The app has to meet 14 requirements, each checked in a browser; faults go back to the model in at most two repair calls.

THE RESULTS
- First build: Claude Haiku 5.5 meets 13 of 14 requirements, Qwen 3.8 Flash Next 12 of 14
- After the repairs: both reach 14 of 14; Qwen 3.8 Flash Next's first repair fixed all 10 faults but broke 7 other things, its second fixed 6 of those 7
- Faults fixed: Claude Haiku 5.5 7 of 11, Qwen 3.8 Flash Next 16 of 17
- Working time: Claude Haiku 5.5 19 minutes, Qwen 3.8 Flash Next 4 hours 21 minutes
- Hardware: RTX 5060 Ti with 16 GB, 16 GB of main memory (XMP on, 3600 MHz), M.2 NVMe SSD; the model file is about 84 GB (54.8 GB of weights and a 28.8 GB table), so about 52 GB sit on the disk
- Speed, reading and writing in tokens a second: a 1-page prompt 264 and 30, 11 pages 889 and 38, 32 pages 954 and 34, 333 pages 1,093 and 28

The long version with the full walkthroughs: https://www.youtube.com/watch?v=mCeX2qStwI8

CHAPTERS
"""

FIXED_FILE = Path(__file__).resolve().parent.parent / "agent-context" / "youtube" / "fixed-description.txt"  # the part every video shares: credits and disclaimer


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

    return HEAD.format(optional=optional) + "\n".join(lines) + "\n\n" + FIXED_FILE.read_text(encoding="utf-8")


def build_short(project: dict, timing: list[dict]) -> str:
    lines = []
    clock = 0.0
    for scene, item in zip(project["scenes"], timing):
        lines.append(f"{stamp(clock)} {scene['title']}")
        clock += item["duration"]
    fixed = FIXED_FILE.read_text(encoding="utf-8").replace(
        "the walkthroughs are screen recordings of those apps.", "the two design scenes are screen recordings of those apps.")
    return SHORT_HEAD + "\n".join(lines) + "\n\n" + fixed + "\n\n#Shorts #LLM #AI\n"


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "short":
        project = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        timing = json.loads((Path(sys.argv[3]) / "03_timing.json").read_text(encoding="utf-8"))["scenes"]
        out = Path(sys.argv[4]) if len(sys.argv) > 4 else Path(__file__).resolve().parent.parent / "temp" / "youtube" / "short-description.txt"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(build_short(project, timing), encoding="utf-8")
        print(f"written {out}")
        print(f"title: {SHORT_TITLE}")
        sys.exit(0)
    project = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    timing = json.loads((Path(sys.argv[2]) / "03_timing.json").read_text(encoding="utf-8"))["scenes"]
    out = Path(sys.argv[3]) if len(sys.argv) > 3 else Path(__file__).resolve().parent.parent / "temp" / "youtube" / "description.txt"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(project, timing), encoding="utf-8")
    print(f"written {out}")
    print(f"title: {TITLE}")
