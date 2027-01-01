"""Validate one scene's attempt in the scene phase: its spec, compile, render, timing, layout and review."""

from __future__ import annotations

from pathlib import Path

from models import output_contract
from models.scene_check_request import SceneCheckRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import call_log_service
from services import picture_hold_service
from services import record_file_service
from services import spec_edit_service
from utils import json_store_utils
from validators import chain_response_validator

# The contracts this validator enforces: the catalogues' templates, ids, actions and limits (the web templates' part
# written from their contract files), which the compile step checks and this validator turns into the attempt's
# findings.
ENFORCES = ("template-catalogue.md", "web-template-catalogue.md", "web-template-design-notes.md")
TIMELINE_FILE = "timeline.json"                               # what the scene is drawn from
COMPILE_REPORT_FILE = "compile-report.json"                   # what the compile step found wrong, if anything
RENDER_REPORT_FILE = "render-report.json"                     # how the render ended, and the clip's measured facts
LAYOUT_REPORT_FILE = "layout-report.json"                     # every visible text's pixel box at each animation end
REVIEW_FILE = "review.json"                                   # the vision reviewer's answer
CASTING_FILE = "casting.json"                                 # the casting agent's decision on each object's picture
CAST_REFUSED = "CAST_REFUSED"                                 # an object's picture a viewer would not recognise
BACKGROUND_ID_PREFIX = "background-animation-"                     # a judged background's id: the animation it fades in at
TITLE_PHOTO_ID = "title-photo"                                 # a judged title card's photo (`picture_query`)
# the looks a title card's `picture_query` can take: a searched photo, so a suggestion of another kind keeps its kind
# (`object:mobile phone` was turned into photo words, and the search found another wrong phone)
PHOTO_LOOK_KINDS = ("scenery", "photo")
EDIT_REPORT_FILE = spec_edit_service.EDIT_REPORT_FILE         # the enhancer's edits the program refused, if any
FRAME_MARGIN_PX = 8                                           # a text this close to the frame edge counts as cut off
PHONE_CUT_TOLERANCE_PX = 1.5                                  # words this far into the side band are the page's rounding
# TikTok and YouTube enlarge a tall video to fill a taller phone screen and cut about 100 px off each side; the owner:
# "the inner margin will be gone ... they are hardly seen"
PHONE_CUT_FIX = ("move the words at least the side band in from both sides of the tall frame (the page's content area, "
                 "kit.contentArea(), keeps it): a phone's player cuts that band off")
# a moving picture that covers words this long or longer hides them; shorter is a picture passing by. Every refusal of
# three videos' moving scenes was a crossing, most of them a hop or a flight passing over a name for a moment
TEXT_SIZE_TOLERANCE = 0.9                                     # a text line within 10% of the minimum size passes
CROSSING_MIN_S = 1.0
REST_CROSSING_S = 3.0                                         # a crossing this long is an object resting on the words
SAY_MOVER_PREFIX = "say:"                                     # a crossing whose mover is a speech bubble (motion.html)
THINK_MOVER_PREFIX = "think:"                                 # ... or a thought cloud
PICTURE_HELD_FIX = ("give each sentence of that stretch a change a viewer sees: another photo, or a camera move to a part "
                    "of the picture that the words name and that looks plainly different (a box that shows mostly the same view is no change)")
BOARD_TEMPLATES = ("chalk_drawing", "chalkboard")             # draw thin lines on one board: each new drawing is a change
READING_CHARACTERS_PER_SECOND = 15.0                         # a viewer reads this many characters a second (English, German, Turkish)
READING_FIND_S = 1.5                                          # and needs this long first to find the words on the screen
FLASHED_TEXT_TEMPLATES = ("kinetic_text",)                    # flashes the spoken phrases on the beat: heard, not read
READING_TEXT_FIX = ("keep the words on the screen longer (show them earlier in the animation, or leave them there until it "
                    "ends) or shorten them: a text needs 1.5 s plus 1 s for every 15 characters")
OVERLAP_SHARE = 0.15                                          # two texts sharing 15% of the smaller box overlap
OVERLAP_FIX = "shorten labels or show fewer items at once"
OVERFLOW_TOLERANCE_PX = 1.5                                   # words this much past their column's edge are its rounding, not an overrun
OVERFLOW_FIX = ("shorten the words so each word fits the column it stands in, or give the numbers more room: fewer numbers "
                "in a block, or fewer blocks in the row")
# a text with this share of its box on a picture that is not its own runs into it: "SYN-ACK 5000/1001" stood with 12%
# of its box on the server's picture, and its last digits were drawn over the rack
TEXT_ON_PICTURE_SHARE = 0.10
TEXT_ON_PICTURE_FIX = ("place the objects so every name stands clear of every other picture at each moment: start or "
                       "end a moving object further from the others, shorten its name, or leave the name out (`label` is optional) when "
                       "its picture shows what it is: a thing that lands inside another picture needs no name under it")
# words with this share of their box on a face lie on it, the same share as for any other picture; less is an edge that touches
TEXT_ON_FACE_SHARE = TEXT_ON_PICTURE_SHARE
TEXT_ON_FACE_FIX = ("never write on a face (constitution rule 37): give the words another `place` (`bottom` under the chin, or "
                    "`top_left` when the face stands low), move them to another photo, or leave them out when the voice says them")
# inside an animation the usual cause is a text drawn anew on top of the one it replaces
OVERLAP_INSIDE_ANIMATION_FIX = ("a text that changes inside an animation takes the old one's place: hide the old one first, or "
                           "change the one text, never draw a new one on top of it; else shorten labels or show "
                           "fewer items at once")
# two drawn effects sharing more than 10% of the smaller one's box overlap: at 15%, two badges over the top eighth of a
# "LEVEL UP!" title passed and its letters were cut in the video; badges stacked edge to edge share 3 to 6% and look right
EFFECTS_OVERLAP_SHARE = 0.10
EFFECTS_OVERLAP_FIX = ("move one of them with its `x` and `y` (shares of the free area, 0 to 1) so no two effects stand on "
                       "each other: a badge's box keeps its size whatever its words, so at most two stand side by side in "
                       "a wide frame (x 0.2 and 0.8) and one in a tall one; put the rest on rows below with `y`. A `scale` "
                       "above 1 makes every effect bigger; it never goes below 1")
# a recording shown smaller than itself by more than 5% on either axis is cut (the owner's "a few percent"): a phone film
# covering a tall frame lost 9% of its height at the top and the bottom, and the game's own bar and controls with it
FILM_CUT_SHARE = 0.05
FILM_CUT_FIX = ("show the whole recording: give it the shape of the frame (a template shows a film of another shape whole by itself), "
                "or choose the part to show with the recording's `crop`, so the cut is the maker's choice")
# a recording the template means to fill the video that shows less than half of the video's area is too small to read: a phone
# film in a Short fills 82% and a 16:10 film in a 16:9 video 90%, and both pass; a 1280 x 800 desktop film in a Short filled 35%,
# so the words of a game's result card were unreadable on a phone. A film fitted between the title strip and the caption strip is
# judged by the size its shape could have in the whole video (the strips are the program's, not the maker's choice of a small film)
FILM_TOO_SMALL_SHARE = 0.5
FILM_TOO_SMALL_FIX = ("set the recording's `crop` to the part that matters (the app or the card the words are about, as shares of "
                      "the recording: `x`, `y`, `width`, `height`), with the shape of the video where it can be, so that part is shown "
                      "large and its words can be read; or use the recording of the video's own shape (the phone one in a Short, "
                      "the desktop one in a wide video)")
OFF_FRAME_WORDS = {                                           # frame fault -> (what is wrong, the fix the model is shown)
    "cut": ("is cut by the frame edge", "shorten it, or zoom less with focus, so it stays inside the picture"),
    "outside": ("is shown outside the picture, where nobody sees it",
                "focus on targets that hold it, or reset_view before showing it"),
}
SMALL_TEXT_FIX = "fewer or shorter items, so the layout does not shrink text"
# a template whose catalogue entry gives the exact limit gets a fix that points at it, not the general words
SMALL_TEXT_FIX_BY_TEMPLATE = {
    "log": "shorter cell labels: the `log` entry of the catalogue gives the longest readable label for the number of "
           "cells in the longest row",
}


def _read_json(path: Path) -> dict | None:
    return json_store_utils.read_json(path) if path.is_file() else None


def _describe_refused_look(look: dict) -> str:
    named = f", named \"{look['label']}\"" if look.get("label") else ""
    look_id = str(look.get("id", ""))
    if look_id == TITLE_PHOTO_ID:
        what = "the photo behind the title"
    elif look_id.startswith(BACKGROUND_ID_PREFIX):
        what = f"the background that fades in at animation {look_id[len(BACKGROUND_ID_PREFIX):]}"
    else:
        what = f"object `{look_id}`"

    return f"{what} (`{look.get('look')}`{named}): {look.get('critique', '')}"


def _build_recast_fix(look: dict) -> str:
    """The casting agent's new look as the change to make: a new `src`, or no object when no picture shows it."""

    new_look = str(look.get("new_look") or "").strip()
    unmade = str(look.get("unmade_look") or "").strip()
    if look.get("id") == TITLE_PHOTO_ID:
        # the title's photo is named by `picture_query`, plain words with no `scenery:` or `photo:` in front
        kind, has_kind, words = new_look.partition(":")
        if has_kind and kind.strip() not in PHOTO_LOOK_KINDS:
            return (f"the casting agent suggests `{new_look}`, which is no photo, and a title card shows only a "
                    f"searched photo: leave its `picture_query` empty, so the title stands on its own, and show "
                    f"`{new_look}` as it is in a scene that has objects")
        new_words = words.strip() if has_kind else new_look
        return (f"give the title card the `picture_query` `{new_words}`" if new_words and not look.get("is_same_picture")
                else "leave the title card's `picture_query` empty: no photo found shows it, and the title stands on "
                     "its own")
    if unmade:
        # the casting agent's suggestion was tried and found nothing: told as the fix, it refused the scene again
        return (f"the casting agent's suggestion `{unmade}` finds no picture: give `{look.get('id')}` another "
                f"`src` (other plain words, or an `object:` from the library), or take it out")
    if look.get("is_same_picture"):
        # `object:server rack` was swapped for `make:server rack`, which gives the same drawn file, and was refused again
        return (f"`{look.get('look')}` gives the very picture refused before: give `{look.get('id')}` other words, an "
                f"`object:` from the library, or take the object out of the scene with its events")
    if str(look.get("id", "")).startswith(BACKGROUND_ID_PREFIX):
        animation = str(look.get("id"))[len(BACKGROUND_ID_PREFIX):]
        # no photo shows the place: the image model draws it whole (`scene:`), which fills the tall screen as a photo
        # does; a plain colour behind a few small things leaves the video not tall
        place = str(look.get("look", "")).split(":", 1)[-1].strip()
        return (f"give the scenery of animation {animation} the `src` `{new_look}`" if new_look else
                f"no photo found shows that place: give the scenery of animation {animation} the `src` `scene:{place}`, which "
                f"the image model draws whole, unless the place is a real named one")
    if new_look:
        return f"give object `{look.get('id')}` the `src` `{new_look}`"

    # "let its words carry it" was read as taking the words out too, and an animation about two numbers showed one
    # "take its picture out" was read as leaving `src` out of the object, which every spec needs, and the repair was refused
    return (f"take object `{look.get('id')}` out of the scene with its events (an object always has a `src`), and keep "
            f"its words on screen: its name and number go into a `say` move (an entry of `moves` with `kind` `say` and a "
            f"`text`, never an event's action) on the thing they belong to")


def _find_frame_fault(box: list[float],
                      width: float,
                      height: float) -> str:
    """Say whether a text box is cut by the frame edge, wholly outside the picture, or inside it ("")."""

    x0, y0, x1, y1 = box
    if x1 <= 0 or y1 <= 0 or x0 >= width or y0 >= height:
        return "outside"
    reaches_edge = (x0 < FRAME_MARGIN_PX or y0 < FRAME_MARGIN_PX or x1 > width - FRAME_MARGIN_PX
                    or y1 > height - FRAME_MARGIN_PX)

    return "cut" if reaches_edge else ""


def _read_timeline(scene_dir: Path,
                   timeline_file: str = TIMELINE_FILE) -> dict:
    return _read_json(scene_dir / timeline_file) or {}


def _is_one_drawing(first_id: str,
                    second_id: str) -> bool:
    """True when both ids are steps of one board drawing (`cell:pl` and `cell:pl:3`): a plot's arrows are drawn in its
    own space, one step an animation, so its steps always share one box and are not words written over each other."""

    first_cell, second_cell = str(first_id).split(":")[:2], str(second_id).split(":")[:2]

    return first_cell == second_cell and first_cell[0] == "cell" and len(first_cell) == 2


def _add_overlaps(report: ValidationReport,
                  texts: list[dict],
                  seen: set,
                  where: str,
                  fix: str) -> None:
    """Add a finding for each pair of texts on screen at one moment that cover each other, each pair once."""

    for first_index, first in enumerate(texts):
        for second in texts[first_index + 1:]:
            pair = ("overlap", first["id"], second["id"])
            if pair in seen or _is_one_drawing(first["id"], second["id"]):
                continue
            ax0, ay0, ax1, ay1 = first["box"]
            bx0, by0, bx1, by1 = second["box"]
            shared = max(0.0, min(ax1, bx1) - max(ax0, bx0)) * max(0.0, min(ay1, by1) - max(ay0, by0))
            smaller = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
            if smaller > 0 and shared / smaller > OVERLAP_SHARE:
                seen.add(pair)
                report.add("TEXT_OVERLAP", f"{where}: {first['text'][:30]!r} overlaps {second['text'][:30]!r}", fix=fix)


def _add_text_overflows(report: ValidationReport,
                        texts: list[dict],
                        seen: set,
                        where: str) -> None:
    """Add a finding for each text whose words reach past the column the page says they belong in (a unit past its half of a
    block, into the next number), each text once."""

    for text in texts:
        if "column" not in text or ("overflow", text["id"]) in seen:
            continue
        x0, _, x1, _ = text["box"]
        column_x0, _, column_x1, _ = text["column"]
        past_left = column_x0 - x0
        past_right = x1 - column_x1
        if max(past_left, past_right) > OVERFLOW_TOLERANCE_PX:
            seen.add(("overflow", text["id"]))
            side, past_px = ("right", past_right) if past_right >= past_left else ("left", past_left)
            report.add("TEXT_OVERFLOW", f"{where}: {text['text'][:40]!r} runs {round(past_px)} px past its column's {side} edge "
                                        f"(the words stand at x {round(x0)} to {round(x1)}, the column at x {round(column_x0)} to "
                                        f"{round(column_x1)})", fix=OVERFLOW_FIX)


def _add_texts_on_pictures(report: ValidationReport,
                           snapshot: dict,
                           seen: set,
                           where: str) -> None:
    """Add a finding for each text that stands on a picture other than its own at one moment, each pair once."""

    for text in snapshot["texts"]:
        tx0, ty0, tx1, ty1 = text["box"]
        text_area = (tx1 - tx0) * (ty1 - ty0)
        for picture in snapshot.get("pictures", []):
            pair = ("on picture", text["id"], picture["id"])
            if pair in seen or text["id"] in picture.get("ownTextIds", []) or text_area <= 0:
                continue
            px0, py0, px1, py1 = picture["box"]
            shared = max(0.0, min(tx1, px1) - max(tx0, px0)) * max(0.0, min(ty1, py1) - max(ty0, py0))
            if shared / text_area >= TEXT_ON_PICTURE_SHARE:
                seen.add(pair)
                report.add("TEXT_OVERLAP", f"{where}: {text['text'][:30]!r} runs into the picture of "
                                           f"{picture['id']!r} ({shared / text_area:.0%} of the words' box; the words stand at x "
                           f"{round(tx0)} to {round(tx1)}, y {round(ty0)} to {round(ty1)}, the picture at x "
                           f"{round(px0)} to {round(px1)}, y {round(py0)} to {round(py1)})",
                           fix=TEXT_ON_PICTURE_FIX)


def _add_texts_on_faces(report: ValidationReport,
                        snapshot: dict,
                        seen: set,
                        where: str) -> None:
    """Add a finding for each text that lies on a face of the photo on the screen at one moment, each text once."""

    for text in snapshot["texts"]:
        tx0, ty0, tx1, ty1 = text["box"]
        text_area = (tx1 - tx0) * (ty1 - ty0)
        if text_area <= 0 or not text["text"].strip():
            continue
        for face in snapshot.get("faces", []):
            fx0, fy0, fx1, fy1 = face["box"]
            shared = max(0.0, min(tx1, fx1) - max(tx0, fx0)) * max(0.0, min(ty1, fy1) - max(ty0, fy0))
            if shared / text_area >= TEXT_ON_FACE_SHARE and ("on face", text["id"]) not in seen:
                seen.add(("on face", text["id"]))
                report.add("TEXT_ON_FACE", f"{where}: {text['text'][:40]!r} lies on a face ({shared / text_area:.0%} of the words' box; "
                                           f"the words stand at x {round(tx0)} to {round(tx1)}, y {round(ty0)} to {round(ty1)}, the face at x "
                                           f"{round(fx0)} to {round(fx1)}, y {round(fy0)} to {round(fy1)})",
                           fix=TEXT_ON_FACE_FIX)


def _add_cut_films(report: ValidationReport,
                   film_list: list[dict],
                   seen: set,
                   where: str) -> None:
    """Add a finding for each recording shown smaller than itself on either axis by more than FILM_CUT_SHARE, unless the
    maker's `crop` chose the part shown, each recording once."""

    for film in film_list:
        if film["isCropped"] or ("film cut", film["id"]) in seen:
            continue
        recording_width, recording_height = film["recording"]
        x0, y0, x1, y1 = film["box"]
        shown_width, shown_height = x1 - x0, y1 - y0
        cut_width_share = 1 - shown_width / recording_width if recording_width > 0 else 0.0
        cut_height_share = 1 - shown_height / recording_height if recording_height > 0 else 0.0
        if max(cut_width_share, cut_height_share) > FILM_CUT_SHARE:
            seen.add(("film cut", film["id"]))
            report.add("FILM_CUT", f"{where}: the recording {film['id']!r} is drawn {round(recording_width)} x {round(recording_height)} px "
                                   f"and only {round(shown_width)} x {round(shown_height)} px of it shows "
                                   f"({cut_width_share:.0%} of its width and {cut_height_share:.0%} of its height are cut off)",
                       fix=FILM_CUT_FIX)


def _add_small_films(report: ValidationReport,
                     film_list: list[dict],
                     frame: dict,
                     seen: set,
                     where: str) -> None:
    """Add a finding for each recording the template means to fill the video, with no `crop`, whose shown part covers less than
    FILM_TOO_SMALL_SHARE of the video's area, each recording once. A film fitted into the band the title and the captions leave
    (`isInBand`) is counted by the size its own shape would have in the whole video: a phone film in a Short fills 82% of it,
    a desktop film 35%, whatever the strips take."""

    frame_area = frame["width"] * frame["height"]
    for film in film_list:
        if film["isCropped"] or not film.get("isMeantToFill") or ("film small", film["id"]) in seen or frame_area <= 0:
            continue
        x0, y0, x1, y1 = film["box"]
        shown_width = max(0.0, min(x1, frame["width"]) - max(x0, 0.0))
        shown_height = max(0.0, min(y1, frame["height"]) - max(y0, 0.0))
        counted_width, counted_height = shown_width, shown_height
        if film.get("isInBand") and shown_width > 0 and shown_height > 0:
            scale = min(frame["width"] / shown_width, frame["height"] / shown_height)
            counted_width, counted_height = shown_width * scale, shown_height * scale
        area_share = counted_width * counted_height / frame_area
        if area_share < FILM_TOO_SMALL_SHARE:
            seen.add(("film small", film["id"]))
            report.add("FILM_TOO_SMALL", f"{where}: the recording {film['id']!r} is shown {round(shown_width)} x {round(shown_height)} px "
                                         f"in a video of {round(frame['width'])} x {round(frame['height'])} px, so it fills only "
                                         f"{area_share:.0%} of the video and its words are too small to read",
                       fix=FILM_TOO_SMALL_FIX)


def _add_effects_overlaps(report: ValidationReport,
                          effect_box_list: list[dict],
                          seen: set,
                          where: str) -> None:
    """Add a finding for each pair of drawn effects (a canvas page's toast, title or counter) on screen at one moment whose
    boxes cover each other, each pair once."""

    for first_index, first in enumerate(effect_box_list):
        for second in effect_box_list[first_index + 1:]:
            pair = ("effects", first["id"], second["id"])
            if pair in seen:
                continue
            ax0, ay0, ax1, ay1 = first["box"]
            bx0, by0, bx1, by1 = second["box"]
            shared = max(0.0, min(ax1, bx1) - max(ax0, bx0)) * max(0.0, min(ay1, by1) - max(ay0, by0))
            smaller = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
            if smaller > 0 and shared / smaller > EFFECTS_OVERLAP_SHARE:
                seen.add(pair)
                report.add("EFFECTS_OVERLAP",
                           f"{where}: the effects {first['id']!r} and {second['id']!r} are drawn over each other "
                           f"({shared / smaller:.0%} of the smaller one's box; {first['id']!r} stands at x {round(ax0)} to "
                           f"{round(ax1)}, y {round(ay0)} to {round(ay1)}, {second['id']!r} at x {round(bx0)} to {round(bx1)}, "
                           f"y {round(by0)} to {round(by1)})",
                           fix=EFFECTS_OVERLAP_FIX)


def _keep_longer_run(longest_run_dict: dict[str, tuple[float, float]],
                     text_id: str,
                     start: float,
                     end: float) -> None:
    """Remember the stretch from `start` to `end` as the text's longest when it beats the one remembered."""

    if text_id not in longest_run_dict or end - start > longest_run_dict[text_id][1] - longest_run_dict[text_id][0]:
        longest_run_dict[text_id] = (start, end)


def _list_longest_runs(shown: dict) -> dict[str, tuple[float, float]]:
    """Give me, for each text the page showed, its longest stretch on the screen as (when it came, when it went)."""

    open_since: dict[str, float] = {}
    longest_run_dict: dict[str, tuple[float, float]] = {}
    for change in shown["changes"]:
        shown_now = set(change["ids"])
        for text_id in [text_id for text_id in open_since if text_id not in shown_now]:
            _keep_longer_run(longest_run_dict=longest_run_dict,
                             text_id=text_id,
                             start=open_since.pop(text_id),
                             end=float(change["time"]))
        for text_id in shown_now:
            open_since.setdefault(text_id, float(change["time"]))
    for text_id, start in open_since.items():
        _keep_longer_run(longest_run_dict=longest_run_dict,
                         text_id=text_id,
                         start=start,
                         end=float(shown["endSeconds"]))

    return longest_run_dict


def _add_short_reading_findings(report: ValidationReport,
                                shown: dict) -> None:
    """Add a finding for each text that leaves the screen before a viewer can read it: it stayed less than
    (characters / 15) + 1.5 s, less the gap between two samples of the page, each text once."""

    sample_gap = float(shown["stepSeconds"])
    ordered_run_list = sorted(_list_longest_runs(shown).items(), key=lambda item: (item[1][0], item[0]))
    for text_id, (start, end) in ordered_run_list:
        words = str(shown["words"].get(text_id, "")).strip()
        # a number or a sign is looked at, not read: a counter ticking from 0 to 100 is meant to pass by
        if not any(character.isalpha() for character in words):
            continue
        character_count = len("".join(words.split()))
        needed_s = character_count / READING_CHARACTERS_PER_SECOND + READING_FIND_S
        shown_s = end - start
        if shown_s + sample_gap < needed_s:
            report.add("TEXT_READ_TOO_SHORT",
                       f"{words[:40]!r} is on the screen for {shown_s:.1f} s from {start:.1f} s, but its "
                       f"{character_count} characters need {needed_s:.1f} s to read",
                       fix=READING_TEXT_FIX,
                       is_soft=True)


def _add_unshown_text_findings(report: ValidationReport,
                               shown: dict,
                               event_list: list[dict]) -> None:
    """Add a finding for each text a `text` event lays over the picture that the page showed on none of its sampled frames."""

    wanted_id_set = {target for event in event_list if event.get("action") == "text" for target in event.get("targets") or []}
    for target in sorted(wanted_id_set):
        if f"text:{target}" not in shown["words"]:
            report.add("TEXT_NEVER_SHOWN",
                       f"the words {target!r} of a `text` event stand on none of the scene's frames",
                       fix="put the `text` event where its words have time to come in before the scene ends; when they still "
                           "never show, the tool is at fault")


def _check_layout(report: ValidationReport,
                  layout: dict,
                  min_text_px: float,
                  timeline: dict) -> None:
    template = timeline.get("template", "")
    for code in ("TEXT_OFF_FRAME", "TEXT_IN_PHONE_CUT", "TEXT_OVERLAP", "TEXT_OVERFLOW", "TEXT_TOO_SMALL", "TEXT_ON_FACE", "EFFECTS_OVERLAP",
                 "FILM_CUT", "FILM_TOO_SMALL"):
        report.mark_ran(code)
    seen = set()
    last_boxes = {}                                           # text id -> its box in the previous animation's snapshot
    for snapshot in layout.get("snapshots", []):
        width, height = snapshot["frame"]["width"], snapshot["frame"]["height"]
        # an empty text draws nothing: a form field filled in a later animation measured as a 0 x 0 box at the frame's corner
        # and was refused as shown outside the picture
        texts = [text for text in snapshot["texts"] if text["text"].strip()]
        for text in texts:
            fault = _find_frame_fault(box=text["box"], width=width, height=height)
            was_shown_before = text["id"] in last_boxes
            # a text shown earlier whose box changed was moved by the camera (a zoom), which crops by nature
            is_moved_by_camera = was_shown_before and last_boxes[text["id"]] != text["box"]
            is_layout_fault = (fault == "cut" and not is_moved_by_camera) or (fault == "outside" and not was_shown_before)
            if is_layout_fault and ("off", text["id"]) not in seen:
                seen.add(("off", text["id"]))
                problem, fix = OFF_FRAME_WORDS[fault]
                report.add("TEXT_OFF_FRAME", f"animation {snapshot['animation']}: {text['text'][:40]!r} {problem}", fix=fix)
            side_band = snapshot["frame"].get("phoneSideBandPx", 0)
            x0, _, x1, _ = text["box"]
            is_in_phone_cut = (x0 < side_band - PHONE_CUT_TOLERANCE_PX or x1 > width - side_band + PHONE_CUT_TOLERANCE_PX)
            if side_band and fault == "" and not is_moved_by_camera and is_in_phone_cut and ("phone", text["id"]) not in seen:
                seen.add(("phone", text["id"]))
                report.add("TEXT_IN_PHONE_CUT", f"animation {snapshot['animation']}: {text['text'][:40]!r} stands at x {round(x0)} to "
                                                f"{round(x1)}, inside the {side_band} px a phone cuts off each side of the "
                                                f"{width} px wide frame", fix=PHONE_CUT_FIX)
            # 10% below the limit is hardly another text to the eye: round 13's labels at 23.9 and 22.6 px held a scene for four
            # attempts while the repairs moved them by a pixel
            if text["lineHeightPx"] < min_text_px * TEXT_SIZE_TOLERANCE and ("small", text["id"]) not in seen:
                seen.add(("small", text["id"]))
                report.add("TEXT_TOO_SMALL", f"animation {snapshot['animation']}: {text['text'][:40]!r} is {text['lineHeightPx']} px "
                                             f"tall", fix=SMALL_TEXT_FIX_BY_TEMPLATE.get(template, SMALL_TEXT_FIX))
        _add_overlaps(report=report,
                      texts=texts,
                      seen=seen,
                      where=f"animation {snapshot['animation']}",
                      fix=OVERLAP_FIX)
        _add_text_overflows(report=report, texts=texts, seen=seen, where=f"animation {snapshot['animation']}")
        _add_texts_on_pictures(report=report, snapshot=snapshot, seen=seen, where=f"animation {snapshot['animation']}")
        _add_texts_on_faces(report=report, snapshot=snapshot, seen=seen, where=f"animation {snapshot['animation']}")
        _add_effects_overlaps(report=report, effect_box_list=snapshot.get("effectBoxes", []), seen=seen,
                              where=f"animation {snapshot['animation']}")
        _add_cut_films(report=report, film_list=snapshot.get("films", []), seen=seen, where=f"animation {snapshot['animation']}")
        _add_small_films(report=report, film_list=snapshot.get("films", []), frame=snapshot["frame"], seen=seen,
                         where=f"animation {snapshot['animation']}")
        boxes_now = {text["id"]: text["box"] for text in texts}
        last_boxes.update(boxes_now)
    # the texts as each event inside an animation ended: two counters drawn over each other for 4 s inside an animation passed,
    # since only the animation's end was read, where one of them was gone
    for snapshot in layout.get("eventSnapshots", []):
        _add_overlaps(report=report,
                      texts=snapshot["texts"],
                      seen=seen,
                      where=f"animation {snapshot['animation']} at {snapshot['time']} s, inside the animation",
                      fix=OVERLAP_INSIDE_ANIMATION_FIX)
        _add_texts_on_pictures(report=report, snapshot=snapshot, seen=seen,
                               where=f"animation {snapshot['animation']} at {snapshot['time']} s, inside the animation")
        _add_texts_on_faces(report=report, snapshot=snapshot, seen=seen,
                            where=f"animation {snapshot['animation']} at {snapshot['time']} s, inside the animation")
        _add_effects_overlaps(report=report, effect_box_list=snapshot.get("effectBoxes", []), seen=seen,
                              where=f"animation {snapshot['animation']} at {snapshot['time']} s, inside the animation")
        _add_cut_films(report=report, film_list=snapshot.get("films", []), seen=seen,
                       where=f"animation {snapshot['animation']} at {snapshot['time']} s, inside the animation")
        _add_small_films(report=report, film_list=snapshot.get("films", []), frame=snapshot["frame"], seen=seen, where=f"animation {snapshot['animation']} at {snapshot['time']} s, inside the animation")
    # a moving object (a web template's picture) that passes over a text hides its words while it passes
    report.mark_ran("MOTION_CROSSES_TEXT")
    for crossing in layout.get("crossings", []):
        # a crossing seen for less than CROSSING_MIN_S is a picture passing by; a report from before the duration
        # was measured has no `seconds` and counts as long
        if float(crossing.get("seconds", CROSSING_MIN_S)) < CROSSING_MIN_S:
            continue
        where = (f" (the words stand at x {crossing['textBox'][0]} to {crossing['textBox'][0] + crossing['textBox'][2]}, "
                 f"y {crossing['textBox'][1]} to {crossing['textBox'][1] + crossing['textBox'][3]})"
                 if crossing.get("textBox") else "")
        span = f"from {crossing['time']} s to {crossing['until']} s" if "until" in crossing else f"at {crossing['time']} s"
        mover = str(crossing["mover"])
        if mover.startswith((SAY_MOVER_PREFIX, THINK_MOVER_PREFIX)):
            # a speech bubble or a thought cloud does not travel a path: it opens above its speaker, so the speaker or
            # the words move
            is_thought = mover.startswith(THINK_MOVER_PREFIX)
            speaker = mover[len(THINK_MOVER_PREFIX if is_thought else SAY_MOVER_PREFIX):].rsplit(":", 1)[0]
            report.add("MOTION_CROSSES_TEXT", f"{span}: the {'thought cloud' if is_thought else 'speech bubble'} of "
                                              f"{speaker!r} covers {crossing['words'][:30]!r}{where}",
                       fix=f"place {speaker!r} where the room above it is free when it {'thinks' if is_thought else 'speaks'}, "
                           f"move the words, or shorten the {'cloud' if is_thought else 'bubble'}'s `text`")
            continue
        seconds = float(crossing["until"]) - float(crossing["time"]) if "until" in crossing else 0.0
        if seconds >= REST_CROSSING_S:
            # a worker told "another path" worked out by hand where a path passes and never saw that the object stops
            # on the words: it covers them for the rest of the scene, so its last place is the fault
            fix = (f"it covers the words for {seconds:.1f} s, so it comes to rest on them: end it at another place "
                   "(change where its last move goes), leave the name out (`label` is optional) when the picture "
                   "shows what it is, or move the words; another path would not help")
        else:
            fix = ("move it along another path (`via` bends it around the text), put it at another place when it does "
                   "not move, leave the name out (`label` is optional) when the picture shows what it is, or move "
                   f"the words, so the object never sits on words for {CROSSING_MIN_S} s or more")
        box = crossing.get("moverBox")
        if isinstance(box, list) and len(box) == 4 and all(isinstance(number, (int, float)) for number in box):
            where += f"; {mover!r} stands at x {box[0]} to {box[0] + box[2]}, y {box[1]} to {box[1] + box[3]} then"
        report.add("MOTION_CROSSES_TEXT", f"{span}: {mover!r} covers {crossing['words'][:30]!r}{where}", fix=fix)
    # a web template's page reports which texts were on the screen when; the Manim renderer's report has no such list
    if "shownTexts" in layout and template not in FLASHED_TEXT_TEMPLATES:
        report.mark_ran("TEXT_READ_TOO_SHORT")
        _add_short_reading_findings(report=report, shown=layout["shownTexts"])
    if "shownTexts" in layout:
        report.mark_ran("TEXT_NEVER_SHOWN")
        _add_unshown_text_findings(report=report, shown=layout["shownTexts"], event_list=timeline.get("events") or [])


def _find_own_voice_spans(timing_path: Path,
                          slug: str) -> list[tuple[float, float]]:
    """Give me the stretches of the scene where a person's own recording plays: from each such line's start to the next
    line's start, or to the scene's end, since the recording plays on under its fade."""

    scene_list = (_read_json(timing_path) or {}).get("scenes", [])
    scene = next((entry for entry in scene_list if entry.get("slug") == slug), None)
    if not scene:
        return []
    animation_list = scene.get("animations", [])
    span_list = []
    for order, animation in enumerate(animation_list):
        if animation.get("isRecording"):
            end = animation_list[order + 1]["start"] if order + 1 < len(animation_list) else scene.get("duration", animation["end"])
            span_list.append((float(animation["start"]), float(end)))

    return span_list


def is_clip_length_right(frames: int,
                         fps: int,
                         scene_duration: float) -> bool:
    """Whether the clip lasts as long as its narration, within one frame."""

    return abs(frames / fps - scene_duration) <= 1.0 / fps + 0.02


def validate_layout_file(scene_dir: Path,
                         min_text_px: float,
                         timeline_file: str = TIMELINE_FILE) -> ValidationReport:
    """The rendered scene's text judged alone (off frame, overlapping, too small, gone before it can be read): what
    refuses a scene before the reviewer is worth asking. A scene that was only opened names its own timeline file."""

    report = ValidationReport(scene_dir.name)
    _check_layout(report=report,
                  layout=_read_json(scene_dir / LAYOUT_REPORT_FILE) or {},
                  min_text_px=min_text_px,
                  timeline=_read_timeline(scene_dir=scene_dir, timeline_file=timeline_file))

    return report


def validate_scene(paths,
                   check: SceneCheckRequest) -> ValidationReport:
    """Judge one scene's attempt from its files, cheapest check first, each failure an early return."""

    slug, fps = check.slug, check.fps
    scene_dir = Path(paths.output_root) / output_contract.SCENES_DIR_NAME / slug
    report = ValidationReport(slug)
    if check.has_model_call:
        report = chain_response_validator.validate_chain_response(call_log_service.build_call_log_path(paths, slug),
                                                                  slug)
        if not report.ok:
            return report
        for code in ("EDIT_EMPTY", "EDIT_TARGET_UNKNOWN", "EDIT_INVALID"):
            report.mark_ran(code)
        for finding in (_read_json(scene_dir / EDIT_REPORT_FILE) or {}).get("findings", []):
            report.add(finding["code"], finding["detail"], fix=finding.get("fix", ""))
        if not report.ok:
            return report
    report.mark_ran("SPEC_SCHEMA")
    record_path = record_file_service.build_record_path(paths, slug)
    try:
        VisualSpec.model_validate(json_store_utils.read_json(record_path))
    except (OSError, ValueError) as broken:                   # pydantic's ValidationError is a ValueError
        report.add("SPEC_SCHEMA", f"{slug}: the visual spec is missing or malformed: {str(broken)[:300]}",
                   fix="answer with every required field of the visual spec")
        return report
    compiled = _read_json(scene_dir / COMPILE_REPORT_FILE) or {"findings": [{"code": "SPEC_SCHEMA",
                                                                             "detail": "the spec was never compiled"}]}
    for finding in compiled.get("findings", []):
        report.add(finding["code"], finding["detail"], fix=finding.get("fix", ""))
    if not report.ok:
        return report
    report.mark_ran(CAST_REFUSED)
    casting = _read_json(scene_dir / CASTING_FILE)
    if casting and check.is_cast_binding:                     # this attempt's newly judged pictures only
        for look in casting.get("looks", []):
            if look.get("decision") == "recast":
                report.add(CAST_REFUSED, _describe_refused_look(look), fix=_build_recast_fix(look))
        if not report.ok:
            return report
    report.mark_ran("RENDER_FAILED")
    rendered = _read_json(scene_dir / RENDER_REPORT_FILE) or {"ok": False, "error": "the scene was never rendered"}
    if not rendered.get("ok"):
        report.add("RENDER_FAILED", f"the render failed: {rendered.get('error', '')}",
                   fix="change the spec so it draws: fix the part the error names")
        return report
    report.mark_ran("DURATION_MISMATCH")
    clip_seconds = rendered["media"]["video"]["frames"] / fps
    if not is_clip_length_right(rendered["media"]["video"]["frames"], fps, check.scene_duration):
        report.add("DURATION_MISMATCH", f"the clip lasts {clip_seconds:.3f} s, the narration "
                                        f"{check.scene_duration:.3f} s",
                   fix="this is a playbook bug: the renderer plays exactly the timeline's length")
    report.mark_ran("PICTURE_HELD")
    clip = scene_dir / "video.mp4"
    if clip.is_file():
        own_voice_span_list = _find_own_voice_spans(timing_path=Path(paths.output_root) / output_contract.TIMING_FILE,
                                                    slug=slug)
        is_drawn_on_board = _read_timeline(scene_dir).get("template") in BOARD_TEMPLATES
        held_from, held_s = picture_hold_service.find_longest_held_stretch(video=clip,
                                                                           own_voice_span_list=own_voice_span_list,
                                                                           is_drawn_on_board=is_drawn_on_board)
        if held_s > picture_hold_service.HELD_LIMIT_S:
            report.add("PICTURE_HELD", f"from {held_from:.0f} s the picture hardly changes for {held_s:.0f} s, more than "
                                       f"{picture_hold_service.HELD_LIMIT_S:.0f} s (constitution rule 18)",
                       fix=PICTURE_HELD_FIX)
    _check_layout(report, _read_json(scene_dir / LAYOUT_REPORT_FILE) or {}, check.min_text_px,
                  _read_timeline(scene_dir))
    report.mark_ran("VISUAL_ISSUE")
    review = _read_json(scene_dir / REVIEW_FILE)
    if review:
        for issue in review.get("issues", []):
            if issue.get("severity") == "major":
                report.add("VISUAL_ISSUE", f"animation {issue.get('animation')}: {issue.get('kind')}: {issue.get('detail')}",
                           fix="change what is shown in that animation so the frame reads clearly")

    return report
