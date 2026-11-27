"""Before the scenes are joined: show the final critic the cuts between accepted scenes, the video's end and the middle of
the longest scenes, in at most `PICTURE_BUDGET` pictures, and record its answer.

A critic that gives no answer reviews nothing: the video is joined as the scene checks accepted it.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from models import output_contract
from models import output_kind
from models import video_format
from models.attempt_request import AttemptRequest
from models.run_context import RunContext
from models.video_face_spec import VideoFaceSpec
from services import call_log_service
from services import chain_dispatch_service
from services import character_face_service
from services import live_layout_service
from services import media_probe_service
from services import phase_file_service
from services import presenter_service
from services import run_input_service
from services import video_format_service
from utils import json_store_utils

# The role whose model judges the cuts: the reviewer's, thinking off. It judges stills as the scene reviewer does; with
# the fact critic's thinking on, both final reviews of one video thought for 10 minutes into the output limit and
# answered nothing.
FINAL_REVIEW_ROLE = "reviewer"
FINAL_REVIEW_KIND = "final-review"                            # its message builder and answer schema
STILL_LEAD_S = 0.15                                           # a still is cut this long before its animation ends
FIRST_STILL_S = 1.0                                           # a scene's opening, once its first 0.8 s event has played
CUTS_DIR_NAME = "cuts"                                        # inside the assembly's working folder
# What one request shows, so a local model can read all of it. Pi with the 35B model in LM Studio (131072-token context)
# was given the 83 pictures of a 14-scene video's request, read them one by one at 1.4 to 2.2 minutes each and had its
# context full after 37 (LM Studio answered 413, no answer came); the run waits one hour for the answer. 24 pictures
# are 34 to 53 minutes and about two thirds of what filled that context. A longer video shows no more pictures: the
# program picks which (`choose_cut_numbers`, `choose_middle_scenes`) and nothing is refused.
PICTURE_BUDGET = 24
ENDING_PICTURES = 1                                           # the video's last still, which no cut shows
# a cut is one picture, the scene that ends on its left and the scene that begins on its right: the critic judges the
# thread across the cut by seeing both sides at once, and the cut costs one picture instead of two
CUT_STILL_WIDTH_PX = 640                                      # each side of a cut's picture
CUT_GAP_PX = 8                                                # the gap between the two sides
CUT_GAP_COLOUR = (128, 128, 128)                              # mid grey: a border that shows where one side ends
# a scene's middle, for the stretch between two cuts: the critic of a long video missed a 12 s empty opening and a 12 s
# still frame between two cuts. A scene up to this long has its opening and its end no more than this far apart (the
# cut's two stills), so the middle goes only to a longer scene, the longest first
MIDDLE_STILL_MIN_SCENE_S = 10.0
MIDDLE_STILL_WIDTH_PX = 480
MIDDLE_DIR_NAME = "middle"                                    # inside the cuts folder: each scene's middle still

__all__ = ["review_cuts", "build_review_pictures", "choose_cut_numbers", "choose_middle_scenes", "build_cuts",
           "build_ending", "build_scene_stills", "build_face_animations"]


def _build_cut_picture(before_still: Path,
                       after_still: Path,
                       picture_path: Path) -> Path:
    """Give me one picture holding `before_still` on its left and `after_still` on its right."""

    with Image.open(before_still) as before, Image.open(after_still) as after:
        height = max(before.height, after.height)
        picture = Image.new("RGB", (before.width + CUT_GAP_PX + after.width, height), CUT_GAP_COLOUR)
        picture.paste(before.convert("RGB"), (0, 0))
        picture.paste(after.convert("RGB"), (before.width + CUT_GAP_PX, 0))
    picture.save(picture_path)

    return picture_path


def choose_cut_numbers(cut_total: int,
                       slot_count: int) -> list[int]:
    """Give me which cuts (numbered from 1) the request shows: every one when they fit in `slot_count` pictures, else
    `slot_count` of them spread evenly over the video, the first and the last among them."""

    if cut_total <= slot_count:
        return list(range(1, cut_total + 1))
    if slot_count == 1:
        return [1]
    step = (cut_total - 1) / (slot_count - 1)

    return [1 + int(index * step + 0.5) for index in range(slot_count)]


def choose_middle_scenes(length_dict: dict[str, float],
                         count: int) -> list[str]:
    """Give me the scenes (by slug, in video order) whose middle the request shows: the `count` longest of those longer
    than `MIDDLE_STILL_MIN_SCENE_S`, the earlier one first when two are as long."""

    long_list = [slug for slug, length in length_dict.items() if length > MIDDLE_STILL_MIN_SCENE_S]
    longest_list = sorted(long_list, key=lambda slug: -length_dict[slug])[:max(0, count)]

    return [slug for slug in length_dict if slug in longest_list]


def build_cuts(clips: list[dict],
               timing: dict,
               cut_dir: Path,
               number_list: list[int] | None = None) -> list[dict]:
    """Give me the cuts between two accepted scenes, every one or only the numbered ones: the number in the video, the
    ids, the narration on both sides, a still on each side and the one picture that holds both."""

    scene_dict = {scene["slug"]: scene for scene in timing["scenes"]}
    accepted = [clip for clip in clips if not clip["isFallback"]]
    pair_list = list(zip(accepted, accepted[1:]))
    shown_list = range(1, len(pair_list) + 1) if number_list is None else number_list
    cuts = []
    for number in shown_list:
        before, after = pair_list[number - 1]
        before_scene, after_scene = scene_dict[before["slug"]], scene_dict[after["slug"]]
        last_animation, first_animation = before_scene["animations"][-1], after_scene["animations"][0]
        before_second = max(0.0, last_animation["end"] - STILL_LEAD_S)
        before_still = media_probe_service.extract_frames(Path(before["path"]), [before_second],
                                                          cut_dir / before["slug"], width=CUT_STILL_WIDTH_PX)[0]
        # the scene's opening as the viewer sees it right after the cut: cut at its first animation's end, it showed a
        # search already finished, and the critic reported the scene opening on it
        opening_s = min(first_animation["start"] + FIRST_STILL_S, first_animation["end"] - STILL_LEAD_S)
        after_second = max(0.0, opening_s)
        after_still = media_probe_service.extract_frames(Path(after["path"]), [after_second],
                                                         cut_dir / after["slug"], width=CUT_STILL_WIDTH_PX)[0]
        picture = _build_cut_picture(before_still=before_still, after_still=after_still,
                                     picture_path=cut_dir / f"cut-{number:03d}.png")
        cuts.append({"number": number, "before": before["slug"], "after": after["slug"],
                     "before_text": last_animation["text"], "after_text": first_animation["text"],
                     "before_still": str(before_still), "after_still": str(after_still), "picture": str(picture),
                     "before_second": before_second, "after_second": after_second})

    return cuts


def build_ending(clips: list[dict],
                 timing: dict,
                 cut_dir: Path) -> dict | None:
    """The last accepted scene's last still and words: no cut follows it, so without this the critic never saw the
    video's final picture (a summary whose first still is still empty)."""

    accepted = [clip for clip in clips if not clip["isFallback"]]
    if not accepted:
        return None
    last = accepted[-1]
    last_animation = next(scene for scene in timing["scenes"] if scene["slug"] == last["slug"])["animations"][-1]
    second = max(0.0, last_animation["end"] - STILL_LEAD_S)
    still = media_probe_service.extract_frames(Path(last["path"]), [second], cut_dir / f"{last['slug']}-end")[0]

    return {"slug": last["slug"], "text": last_animation["text"], "still": str(still), "second": second}


def build_scene_stills(clips: list[dict],
                       timing: dict,
                       cut_dir: Path,
                       slug_list: list[str]) -> list[dict]:
    """Give me the still from the middle of each accepted scene named in `slug_list`, with its second in the scene."""

    scene_dict = {scene["slug"]: scene for scene in timing["scenes"]}
    scene_still_list = []
    for clip in [clip for clip in clips if not clip["isFallback"] and clip["slug"] in slug_list]:
        middle_s = round(scene_dict[clip["slug"]]["animations"][-1]["end"] / 2, 2)
        path = media_probe_service.extract_frames(Path(clip["path"]), [middle_s],
                                                  cut_dir / MIDDLE_DIR_NAME / clip["slug"],
                                                  width=MIDDLE_STILL_WIDTH_PX)[0]
        scene_still_list.append({"slug": clip["slug"], "stills": [{"second": middle_s, "path": str(path)}]})

    return scene_still_list


def build_review_pictures(clips: list[dict],
                          timing: dict,
                          cut_dir: Path) -> dict:
    """Give me the pictures the final critic is shown, at most `PICTURE_BUDGET`, however long the video is: one for each
    cut (every cut, or the first, the last and cuts spread between when the video has more than fit), the video's last
    still, and with the pictures left the middles of the longest scenes. `cut_total` is the video's own count of cuts."""

    accepted = [clip for clip in clips if not clip["isFallback"]]
    cut_total = max(0, len(accepted) - 1)
    if cut_total == 0:
        return {"cuts": [], "cut_total": 0, "ending": None, "scene_stills": []}
    number_list = choose_cut_numbers(cut_total=cut_total, slot_count=PICTURE_BUDGET - ENDING_PICTURES)
    accepted_slug_set = {clip["slug"] for clip in accepted}
    scene_length_dict = {scene["slug"]: scene["animations"][-1]["end"] for scene in timing["scenes"]
                         if scene["slug"] in accepted_slug_set}
    middle_list = choose_middle_scenes(length_dict=scene_length_dict,
                                       count=PICTURE_BUDGET - ENDING_PICTURES - len(number_list))

    return {"cuts": build_cuts(clips=clips, timing=timing, cut_dir=cut_dir, number_list=number_list),
            "cut_total": cut_total,
            "ending": build_ending(clips=clips, timing=timing, cut_dir=cut_dir),
            "scene_stills": build_scene_stills(clips=clips, timing=timing, cut_dir=cut_dir, slug_list=middle_list)}


def build_face_animations(clips: list[dict],
                     timing: dict,
                     direction: dict,
                     faces: VideoFaceSpec) -> dict[str, list[dict]]:
    """Give me, for each accepted scene of a tall video, the animations a face will fill after this review (the director's
    `full`, `split` and `swipe-` layouts, as the assembly will really draw them), by the scene's slug. A scene that
    shows the presenter has her face to give an animation (when the run asks for her), and a scene that shows characters has
    the face of each one who speaks in it (`faces`). A wide video has none."""

    if not faces.is_tall:
        return {}
    direction_scene_dict = {scene["id"]: scene for scene in direction.get("scenes") or []}
    scene_dict = {scene["slug"]: scene for scene in timing["scenes"]}
    face_animations = {}
    for clip in [clip for clip in clips if not clip["isFallback"]]:
        slug = clip["slug"]
        direction_scene = direction_scene_dict.get(slug, {})
        speaking_list = character_face_service.list_scene_characters(character_list=faces.character_list,
                                                                     scene_timing=scene_dict[slug])
        face_speaker_list = live_layout_service.find_face_speakers(
            template=direction_scene.get("template") or "", is_tall=faces.is_tall, has_presenter=bool(faces.presenter),
            character_id_list=[character["id"] for character in speaking_list])
        face_animation_list = live_layout_service.build_face_animation_list(scene_timing=scene_dict[slug],
                                                                  shot_list=direction_scene.get("shots") or [],
                                                                  face_speaker_list=face_speaker_list)
        if face_animation_list:
            face_animations[slug] = face_animation_list

    return face_animations


def review_cuts(ctx: RunContext,
                clips: list[dict],
                timing: dict,
                work_dir: Path) -> dict | None:
    """Ask the final critic about the cuts, the end and the longest scenes' middles (`build_review_pictures`); write and
    give me its answer, or None when there is no cut or no answer."""

    review_path = ctx.paths.output_root / output_contract.FINAL_REVIEW_FILE
    review_path.unlink(missing_ok=True)
    pictures = build_review_pictures(clips=clips, timing=timing, cut_dir=work_dir / CUTS_DIR_NAME)
    if not pictures["cuts"]:
        return None
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    script = phase_file_service.read_phase_file(ctx.paths, output_contract.PHASE_NUMBERS["script"])
    character_list = [character for character in script.get("characters") or [] if character.get("face")]
    presenter = presenter_service.read_video_face(output_root=ctx.paths.output_root, run_input=run_input)
    direction_file = ctx.paths.output_root / output_contract.DIRECTION_FILE
    direction = json_store_utils.read_json(direction_file) if direction_file.is_file() else {}
    # faces are made and laid over the scenes only in a narrated tall video
    is_faced = (run_input["outputKind"] == output_kind.VIDEO
                and video_format_service.read_format(run_input) == video_format.SHORTS)
    request = AttemptRequest(job_kind=FINAL_REVIEW_KIND, attempt=1, repository=ctx.repository, module=ctx.module,
                             paths=ctx.paths, ignore=ctx.ignore,
                             inputs={"cuts": pictures["cuts"], "cut_total": pictures["cut_total"],
                                     "ending": pictures["ending"], "characters": character_list,
                                     "scene_stills": pictures["scene_stills"],
                                     "face_animations": build_face_animations(clips=clips, timing=timing, direction=direction,
                                                                    faces=VideoFaceSpec(presenter=presenter,
                                                                                     character_list=character_list,
                                                                                     is_tall=is_faced)),
                                     "presenter": presenter,
                                     "output_kind": run_input["outputKind"]})
    result = chain_dispatch_service.invoke_chain(ctx.model, FINAL_REVIEW_ROLE, FINAL_REVIEW_KIND,
                                                 chain_dispatch_service.build_messages(request))
    where = {"phase": "finalize", "slug": None, "attempt": 1, "kind": FINAL_REVIEW_KIND}
    call_log_service.append_sub_call_metrics(ctx.run_dir, where, result)
    if result.parsed is None:
        reason = call_log_service.record_unanswered_sub_call(run_dir=ctx.run_dir, where=where, result=result)
        ctx.log.warning(f"  final review: no answer ({reason}); joined as accepted")
        return None
    major = sum(issue.get("severity") == "major" for issue in result.parsed.get("issues", []))
    ctx.log.info(f"  final review: {len(pictures['cuts'])} of {pictures['cut_total']} cut(s) shown, "
                 f"{len(result.parsed.get('issues', []))} issue(s), {major} major")
    json_store_utils.write_json(review_path, result.parsed)

    return result.parsed
