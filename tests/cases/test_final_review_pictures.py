"""The final critic's request holds a number of pictures a local model can read, however long the video is.

The model is the only fake: it counts the pictures of the request it is sent and answers that every cut flows. Every
clip, still, join of two stills and message is the real one.
"""

import logging
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

from support import fixtures as fx
from support import harness
from support import pipeline_fakes

from agent_client.attempt_budget import AttemptBudget
from models import output_contract
from models.run_context import RunContext
from models.run_identity import RunIdentity
from models.run_input_request import RunInputRequest
from prompts import final_review_messages
from services import final_review_service
from services import phase_file_service
from services import run_input_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore

# What a local model read before its context was full: Pi with the 35B model in LM Studio (131072 tokens) read 37 of the
# 83 pictures of a 14-scene run's final critic request, and LM Studio then answered 413.
LOCAL_MODEL_READ_PICTURES = 37
SCENE_S = 20.0                                                # a scene of the 14-scene run lasted 20 s on average
CLIP_S = 30                                                   # the length of the clip every scene is cut from
ANSWER = {"issues": [], "summary": "every scene follows from the one before"}


class _CountingModel(pipeline_fakes.PipelineChatModel):
    """The fake critic: it notes how many pictures its request held."""

    picture_counts: list = []

    def _generate(self,
                  messages: list,
                  stop: list[str] | None = None,
                  run_manager: Any = None,
                  **kwargs: Any):
        self.picture_counts.append(sum(part["type"] == "image_url" for part in messages[-1].content))

        return super()._generate(messages=messages, stop=stop, run_manager=run_manager, **kwargs)


def _make_colour_clip(path: Path,
                      colour: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=320x180:r=5:d={CLIP_S}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)


def _build_run_context(root: Path,
                       model: _CountingModel) -> RunContext:
    paths = fx.make_paths(root)
    run_input_service.write_run_input(paths.output_root, RunInputRequest(topic="a long video", document=None,
                                                                         duration_s=60.0, language="en",
                                                                         output_file=root / "video.mp4"))
    phase_file_service.write_phase_file(paths=paths, number=output_contract.PHASE_NUMBERS["script"],
                                        payload={"characters": []})
    run_dir = root / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    store = RunStore.create(run_dir / "run.json",
                            RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                                        output_root=str(paths.output_root)),
                            budgets={"maxAttempts": 2}, models=[])

    return RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store, run_dir=run_dir,
                      log=logging.getLogger("final-review-pictures"), budget=AttemptBudget(10, 30, 40, 60),
                      ignore=IgnoreList(), model=model)


def _review_scenes(scene_length_list: list[float]) -> tuple[list[dict], list[str]]:
    """Run the final critic over scenes of these lengths, red and blue by turns; give me the cuts the request showed
    (each with the picture count of its call) and the request's text."""

    root = Path(tempfile.mkdtemp())
    _make_colour_clip(root / "red.mp4", "red")
    _make_colour_clip(root / "blue.mp4", "blue")
    model = _CountingModel(answers={"final_review": ANSWER}, calls=[], picture_counts=[])
    ctx = _build_run_context(root, model)
    slug_list = [f"s{number:02d}-scene" for number in range(1, len(scene_length_list) + 1)]
    timing = {"scenes": [{"slug": slug, "animations": [{"start": 0.0, "end": length, "text": f"words of {slug}"}]}
                         for slug, length in zip(slug_list, scene_length_list)]}
    clips = [{"slug": slug, "path": str(root / ("red.mp4" if index % 2 == 0 else "blue.mp4")), "isFallback": False}
             for index, slug in enumerate(slug_list)]
    final_review_service.review_cuts(ctx=ctx, clips=clips, timing=timing, work_dir=root / "work")

    return model.picture_counts, [call["human"] for call in model.calls]


def test_a_long_runs_final_critic_gets_a_picture_count_a_local_context_holds_defect():
    # Defect: the final critic's request of a 14-scene video listed 83 pictures (two stills at each cut and up to 8 a
    # scene); the local model read 37 of them, then its context was full (413) and it never answered, so the video was
    # joined without the critic's decision. Fix: the request shows one picture a cut, the end's still and the middle
    # of the longest scenes, at most `PICTURE_BUDGET`, however many scenes the video has.
    count_list, text_list = _review_scenes([SCENE_S] * 14)
    harness.check("the 14-scene request shows fewer pictures than a local model read before its context was full",
                  count_list == [count_list[0]] and count_list[0] < LOCAL_MODEL_READ_PICTURES, str(count_list))
    count_list, text_list = _review_scenes([SCENE_S] * 40)
    harness.check("a 40-scene request is no larger: the count does not grow with the video",
                  count_list == [count_list[0]] and count_list[0] < LOCAL_MODEL_READ_PICTURES, str(count_list))


def test_the_request_shows_at_most_the_budget_and_every_cut_of_a_14_scene_video_defect():
    # Defect: see the first test. Fix: of the budget, each cut of the video takes one picture, the end one, and the
    # pictures left go to the middle of the longest scenes.
    count_list, text_list = _review_scenes([SCENE_S] * 14)
    text = text_list[0]
    cut_total = 13
    harness.check("the 14-scene request keeps every one of its 13 cuts, each named once",
                  all(f"Cut {number}: from s{number:02d}-scene to s{number + 1:02d}-scene" in text
                      for number in range(1, cut_total + 1)) and text.count("Cut ") == cut_total, text[:400])
    harness.check("it is within the budget: the 13 cuts, the end, and the rest in the middles of the longest scenes",
                  count_list[0] == final_review_service.PICTURE_BUDGET
                  and text.count(" at 10.0 s") == final_review_service.PICTURE_BUDGET - cut_total - 1,
                  f"{count_list} {text.count(' at 10.0 s')}")
    harness.check("it says nothing about cuts left out, as none is", "are shown" not in text, text[:600])


def test_a_long_video_shows_cuts_spread_over_it_with_their_own_numbers_and_says_so_defect():
    # Defect: see the first test. Fix: a video with more cuts than the budget holds shows the first, the last and
    # cuts spread between them, each under its number in the whole video, and the request says how many it left out.
    count_list, text_list = _review_scenes([SCENE_S] * 40)
    text = text_list[0]
    shown = [int(number) for number in re.findall(r"Cut (\d+): from", text)]
    harness.check("the first and the last of the 39 cuts are shown, in order, with no number twice",
                  shown[0] == 1 and shown[-1] == 39 and shown == sorted(set(shown)), str(shown))
    harness.check("the request tells the critic how many cuts the video has, how many it sees, and the end's number",
                  "The video has 39 cuts" in text and f"only {len(shown)} of them are shown" in text
                  and "The end of the video is cut 40" in text, text[:700])


def test_a_short_video_loses_nothing_by_the_budget():
    # A 3-scene video of 12 s scenes: both cuts, the end, and a middle for each scene longer than the middle's minimum.
    count_list, text_list = _review_scenes([12.0, 12.0, 4.0])
    text = text_list[0]
    harness.check("both cuts and the end are shown, and a middle of each 12 s scene, none of the 4 s scene",
                  "Cut 1: from s01-scene to s02-scene" in text and "Cut 2: from s02-scene to s03-scene" in text
                  and "Last still of s03-scene" in text and "s01-scene at 6.0 s" in text
                  and "s02-scene at 6.0 s" in text and "s03-scene at" not in text and count_list == [2 + 1 + 2],
                  f"{count_list} {text}")
    harness.check("no sentence about a video of which only some cuts are shown", "are shown" not in text, text)


def test_the_longest_scenes_get_the_middles_when_the_budget_has_fewer_than_scenes_to_give():
    # 14 scenes whose lengths grow from 11 s to 24 s: 13 cuts and the end leave room for 10 middles, and the 10 longest
    # scenes (the last 10) get them.
    length_list = [11.0 + 1.0 * index for index in range(14)]
    count_list, text_list = _review_scenes(length_list)
    text = text_list[0]
    middled = [number for number in range(1, 15) if f"s{number:02d}-scene at " in text]
    harness.check("the scenes with a middle still are the 10 longest", middled == list(range(5, 15)), str(middled))


def test_a_cut_is_one_picture_holding_the_scene_that_ends_on_its_left_and_the_one_that_begins_on_its_right():
    root = Path(tempfile.mkdtemp())
    _make_colour_clip(root / "red.mp4", "red")
    _make_colour_clip(root / "blue.mp4", "blue")
    timing = {"scenes": [{"slug": "s01-a", "animations": [{"start": 0.0, "end": 6.0, "text": "one"}]},
                         {"slug": "s02-b", "animations": [{"start": 0.0, "end": 6.0, "text": "two"}]}]}
    clips = [{"slug": "s01-a", "path": str(root / "red.mp4"), "isFallback": False},
             {"slug": "s02-b", "path": str(root / "blue.mp4"), "isFallback": False}]
    cut = final_review_service.build_cuts(clips=clips, timing=timing, cut_dir=root / "cuts")[0]
    picture = Image.open(cut["picture"]).convert("RGB")
    left, right = picture.getpixel((picture.width // 4, picture.height // 2)), \
        picture.getpixel((3 * picture.width // 4, picture.height // 2))
    harness.check("the left half is the red scene's still and the right half the blue scene's",
                  left[0] > 200 and left[2] < 60 and right[2] > 200 and right[0] < 60, f"{left} {right}")
    harness.check("the two halves stand side by side, each as wide as one still",
                  picture.width >= 2 * Image.open(cut["before_still"]).width, str(picture.size))
    request = type("R", (), {})()
    request.inputs = {"output_kind": "video", "presenter": "", "cuts": [cut], "ending": None, "scene_stills": [],
                      "characters": [], "face_animations": {}, "cut_total": 1}
    parts = final_review_messages.build_final_review_messages(request)[1].content
    harness.check("the request shows that one picture for the cut, no more",
                  sum(part["type"] == "image_url" for part in parts) == 1, str(len(parts)))
    text = " ".join(part["text"] for part in parts if part["type"] == "text")
    harness.check("the text says which side is which",
                  "the last still of s01-a on its left" in text and "the first still of s02-b on its right" in text, text)


def test_the_cuts_to_show_are_all_of_them_when_they_fit_and_spread_evenly_when_they_do_not():
    harness.check("cuts that fit are all shown", final_review_service.choose_cut_numbers(cut_total=5, slot_count=23)
                  == [1, 2, 3, 4, 5], "")
    harness.check("no cut is shown when the video has none", final_review_service.choose_cut_numbers(
        cut_total=0, slot_count=23) == [], "")
    chosen = final_review_service.choose_cut_numbers(cut_total=100, slot_count=23)
    harness.check("100 cuts in 23 slots: 23 different cuts, the first and the last among them, in order",
                  len(chosen) == 23 and chosen[0] == 1 and chosen[-1] == 100 and chosen == sorted(set(chosen)),
                  str(chosen))
    harness.check("one slot shows the first cut", final_review_service.choose_cut_numbers(cut_total=9, slot_count=1)
                  == [1], "")
    harness.check("a middle goes to no scene when no picture is left",
                  final_review_service.choose_middle_scenes(length_dict={"a": 30.0}, count=0) == [], "")
    harness.check("a scene as long as the middle's minimum gets none",
                  final_review_service.choose_middle_scenes(
                      length_dict={"a": final_review_service.MIDDLE_STILL_MIN_SCENE_S}, count=5) == [], "")
