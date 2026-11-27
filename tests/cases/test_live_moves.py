"""A tall video's live moves: the director gives an animation a layout (`full`, `swipe-left`, `split`), and the talking faces'
windows grow, shrink, swipe or split on the screen, drawn frame by frame. The faces here are plain coloured clips, so a
colour at a pixel says which face is there."""

import copy
import dataclasses
import json
import math
import subprocess
import tempfile
import typing
from pathlib import Path
from types import SimpleNamespace

import cv2
import numpy as np
import soundfile
from PIL import Image

from support import harness

import config
from cases import test_character_faces
from cases import test_direction_plan
from cases import test_presenter
from graph.nodes import finalize_run_node
from models import live_plan
from models.video_face_spec import VideoFaceSpec
from prompts import final_review_messages
from prompts import review_messages
from models import output_contract
from models import video_format
from models.assembly_settings import AssemblySettings
from models.image_model_spec import MachineStateSnapshot
from models.live_plan import AvatarSpec
from models.validation_report import ValidationReport
from schemas import direction_record
from services import final_review_service
from services import image_generation_service
from services import live_compositor_service
from services import listening_clip_service
from services import live_layout_service
from services import media_probe_service
from services import presenter_place_service
from services import presenter_service
from services import scene_build_service
from services import video_assembly_service
from services.clip_frame_service import ClipFrameStore
from validators import direction_validator

def _with_big_faces(test):
    """Run a test of the big-face layouts (full, half, split, swipe) with them switched on: the program never draws them
    for the owner's videos, but their code is kept, so its tests keep it working."""

    def run():
        before = live_layout_service.ALLOW_BIG_FACE
        live_layout_service.ALLOW_BIG_FACE = True
        try:
            test()
        finally:
            live_layout_service.ALLOW_BIG_FACE = before

    run.__name__ = test.__name__

    return run


SCREEN = (270, 480)                                           # a small screen: the same geometry, drawn quickly
SECONDS = 3.0
BASE_GRAY = 70                                                # the drawing under the faces: a flat grey
NARRATOR_PLACE = (200, 40, 55)                                # the presenter's small round face, top right
JONAS_PLACE = (88, 102, 95)                                   # a character's face, under the title row
DIRECT_FILE = Path(__file__).resolve().parent.parent.parent / "agent-context" / "instructions" / "direct.md"


def _make_avatars(root: Path) -> dict[str, AvatarSpec]:
    """The narrator's clip is red and Jonas's green, each as long as the scene."""

    test_presenter._make_clip(root / "narrator.mp4", SECONDS, "0xFF0000", "64x64")
    test_presenter._make_clip(root / "jonas.mp4", SECONDS, "0x00FF00", "64x64")

    return {"narrator": AvatarSpec(speaker="narrator", clip=str(root / "narrator.mp4"), place=NARRATOR_PLACE),
            "jonas": AvatarSpec(speaker="jonas", clip=str(root / "jonas.mp4"), place=JONAS_PLACE)}


def _make_plan(avatars: dict[str, AvatarSpec],
               layouts: list[tuple[str, str, str]],
               move_seconds: float = 0.5) -> live_plan.LivePlanSpec | None:
    """A 3 s scene of three animations, starting at 0, 1 and 2 s: each is (speaker, layout, partner)."""

    timing = {"s1": {"animations": [{"index": number, "start": float(number - 1), "speaker": speaker}
                               for number, (speaker, _layout, _partner) in enumerate(layouts, start=1)]}}
    direction = {"scenes": [{"id": "s1", "shots": [{"animation": number, "layout": layout, "partner": partner}
                                                   for number, (_speaker, layout, partner) in enumerate(layouts,
                                                                                                       start=1)]}]}

    return live_layout_service.build_live_plan(placed_list=[{"slug": "s1", "start": 0.0, "seconds": SECONDS}],
                                               timing_by_slug=timing, direction=direction,
                                               avatar_dict_by_slug={"s1": avatars},
                                               stage=live_plan.LiveStageSpec(screen=SCREEN,
                                                                             move_seconds=move_seconds))


def _draw(plan: live_plan.LivePlanSpec,
          seconds: float) -> np.ndarray:
    """The frame the video shows at `seconds`, over a flat grey drawing, as a blue-green-red array."""

    base = np.full((SCREEN[1], SCREEN[0], 3), BASE_GRAY, dtype=np.uint8)
    reader = ClipFrameStore()
    try:
        return live_compositor_service.build_frame(base_frame=base, plan=plan, seconds=seconds, clip_frames=reader).copy()
    finally:
        reader.close()


def _is_red(pixel: np.ndarray) -> bool:
    return pixel[2] > 200 and pixel[1] < 60 and pixel[0] < 60


def _is_green(pixel: np.ndarray) -> bool:
    return pixel[1] > 200 and pixel[2] < 60 and pixel[0] < 60


def _is_base(pixel: np.ndarray) -> bool:
    return bool((abs(pixel.astype(int) - BASE_GRAY) < 4).all())


def test_a_video_whose_animations_all_stay_small_has_no_live_plan():
    avatars = _make_avatars(Path(tempfile.mkdtemp()))
    harness.check("no layout asked, no plan: the video is put together as before",
                  _make_plan(avatars, [("narrator", "small", ""), ("jonas", "small", ""), ("narrator", "", "")]) is None,
                  "")
    harness.check("a layout asked for a face the scene has no clip for gives no plan either",
                  _make_plan({"narrator": avatars["narrator"]}, [("narrator", "small", ""), ("jonas", "full", ""),
                                                                   ("narrator", "split", "jonas")]) is None, "")


@_with_big_faces
def test_the_screen_shows_the_drawing_with_small_round_faces_until_an_animation_asks_for_more():
    plan = _make_plan(_make_avatars(Path(tempfile.mkdtemp())),
                      [("narrator", "small", ""), ("narrator", "full", ""), ("narrator", "small", "")])
    frame = _draw(plan, 0.5)
    left, top, side = NARRATOR_PLACE
    centre = frame[top + side // 2, left + side // 2]
    corner = frame[top + 1, left + 1]
    harness.check("a small animation shows the narrator's face in its round frame", _is_red(centre), str(centre))
    harness.check("the round frame leaves the corner of its square to the drawing", _is_base(corner), str(corner))
    jonas_left, jonas_top, jonas_side = JONAS_PLACE
    harness.check("Jonas, who is in the scene, shows small too",
                  _is_green(frame[jonas_top + jonas_side // 2, jonas_left + jonas_side // 2]), "")
    harness.check("the drawing stays everywhere else", _is_base(frame[300, 20]), str(frame[300, 20]))


@_with_big_faces
def test_a_full_animation_fills_the_screen_with_the_speaker_s_face_and_hides_the_other_face_defect():
    # Defect: a talking face could only be a small round window at its place, so a video could never show its speaker
    # big, and no animation could be said straight to the viewer. Fix: the director's `full` layout makes the face of the
    # animation's speaker fill the screen, and the other faces and the drawing are covered.
    avatars = _make_avatars(Path(tempfile.mkdtemp()))
    plan = _make_plan(avatars, [("narrator", "small", ""), ("jonas", "full", ""), ("narrator", "small", "")])
    frame = _draw(plan, 1.8)                                  # after the move, in the middle of Jonas's animation
    harness.check("the middle of the screen is Jonas's face", _is_green(frame[240, 135]), str(frame[240, 135]))
    harness.check("the face covers the screen to its top edge, the face itself and no darkened, blurred copy of it",
                  _is_green(frame[5, 135]), str(frame[5, 135]))
    harness.check("the narrator's small face is gone", not _is_red(frame[40 + 27, 200 + 27]), "")
    before = _draw(plan, 0.5)
    harness.check("the animation before it shows the drawing, as before", _is_base(before[300, 20]), "")
    fallback = _make_plan(avatars, [("narrator", "small", ""), ("narrator", "full", ""), ("ghost", "full", "")])
    ghost_frame = _draw(fallback, 2.8)
    harness.check("a speaker with no face keeps the screen small", _is_base(ghost_frame[300, 20]), "")


@_with_big_faces
def test_a_face_grows_and_shrinks_between_its_small_window_and_the_full_screen_defect():
    # Defect: the faces had no motion at all, so "the avatar's window shrinks, then grows big again" could not be made.
    # Fix: for `move_seconds` at the start of an animation whose layout differs from the animation before, each window is drawn
    # halfway between the two layouts' windows.
    avatars = _make_avatars(Path(tempfile.mkdtemp()))
    plan = _make_plan(avatars, [("narrator", "small", ""), ("narrator", "full", ""), ("narrator", "small", "")])
    grow_start = live_layout_service.find_frame_layout(plan, 1.0).screen_list[0].item_list
    grow_half = live_layout_service.find_frame_layout(plan, 1.25).screen_list[0].item_list
    grow_end = live_layout_service.find_frame_layout(plan, 1.5).screen_list[0].item_list
    width = {name: next(item.state.width for item in items if item.speaker == "narrator")
             for name, items in (("start", grow_start), ("half", grow_half), ("end", grow_end))}
    harness.check("the narrator's window is its small face when the move starts", width["start"] == NARRATOR_PLACE[2],
                  str(width))
    harness.check("halfway it is between the small face and the screen",
                  NARRATOR_PLACE[2] < width["half"] < SCREEN[0], str(width))
    harness.check("when the move ends it is as wide as the screen", width["end"] == SCREEN[0], str(width))
    shrink_half = live_layout_service.find_frame_layout(plan, 2.25).screen_list[0].item_list
    shrink_width = next(item.state.width for item in shrink_half if item.speaker == "narrator")
    harness.check("the animation after a full one shrinks the face back, halfway too",
                  NARRATOR_PLACE[2] < shrink_width < SCREEN[0], str(shrink_width))
    middle = _draw(plan, 1.25)
    harness.check("while it grows the drawing still shows around the window", _is_base(middle[470, 5]), "")


@_with_big_faces
def test_a_swipe_moves_the_old_screen_out_and_the_speaker_s_face_in_defect():
    # Defect: a new speaker's face could only appear in its small window, with no sign that the screen went to them.
    # Fix: the director's `swipe-left` (or right, up, down) moves the old picture out in that direction and the
    # speaker's full face in from the other side.
    avatars = _make_avatars(Path(tempfile.mkdtemp()))
    plan = _make_plan(avatars, [("narrator", "small", ""), ("jonas", "swipe-left", ""), ("narrator", "small", "")])
    start = live_layout_service.find_frame_layout(plan, 1.0)
    half = live_layout_service.find_frame_layout(plan, 1.25)
    harness.check("a swipe draws two screens, the old one first", len(half.screen_list) == 2, str(half))
    harness.check("the new screen waits at the right edge when the swipe starts",
                  [screen.offset for screen in start.screen_list] == [(0, 0), (SCREEN[0], 0)],
                  str([screen.offset for screen in start.screen_list]))
    harness.check("halfway the old screen is half out to the left and the new one half in",
                  [screen.offset for screen in half.screen_list] == [(-SCREEN[0] // 2, 0), (SCREEN[0] // 2, 0)],
                  str([screen.offset for screen in half.screen_list]))
    frame = _draw(plan, 1.25)
    harness.check("the left half of the frame is the old drawing", _is_base(frame[440, 40]), str(frame[440, 40]))
    harness.check("the right half is Jonas's face coming in", _is_green(frame[240, 200]), str(frame[240, 200]))
    for name, direction in (("swipe-right", (1, 0)), ("swipe-up", (0, -1)), ("swipe-down", (0, 1))):
        other = _make_plan(avatars, [("narrator", "small", ""), ("jonas", name, ""), ("narrator", "small", "")])
        moved = live_layout_service.find_frame_layout(other, 1.25).screen_list[0].offset
        harness.check(f"{name} moves the old screen that way",
                      (np.sign(moved[0]), np.sign(moved[1])) == direction, str(moved))


@_with_big_faces
def test_a_split_shows_the_speaker_on_the_top_half_and_the_partner_below_defect():
    # Defect: two people talking to each other could not be shown together. Fix: the director's `split` layout puts the
    # animation's speaker on the top half of the screen and the shot's `partner` on the bottom half.
    avatars = _make_avatars(Path(tempfile.mkdtemp()))
    plan = _make_plan(avatars, [("narrator", "small", ""), ("jonas", "split", "narrator"), ("narrator", "small", "")])
    frame = _draw(plan, 1.8)
    harness.check("Jonas, the speaker, is on the top half", _is_green(frame[120, 135]), str(frame[120, 135]))
    harness.check("the narrator, the partner, is on the bottom half", _is_red(frame[360, 135]), str(frame[360, 135]))
    alone = _make_plan(avatars, [("narrator", "small", ""), ("jonas", "split", "ghost"), ("narrator", "small", "")])
    harness.check("a split with a partner that has no face is no split", alone is None, "")


@_with_big_faces
def test_a_half_keeps_the_drawing_on_the_top_half_and_the_speaker_below():
    # The owner: "split the start screen between the presenter and the title ... smaller presenter window size, make it
    # harder to detect AI polished avatars". The director's `half` keeps the drawing (the title) on the top half and the
    # animation's speaker talks on the bottom half.
    avatars = _make_avatars(Path(tempfile.mkdtemp()))
    plan = _make_plan(avatars, [("narrator", "small", ""), ("narrator", "half", ""), ("narrator", "small", "")])
    frame = _draw(plan, 1.8)
    harness.check("the drawing stays on the top half", _is_base(frame[120, 60]), str(frame[120, 60]))
    harness.check("the narrator talks on the bottom half", _is_red(frame[360, 135]), str(frame[360, 135]))
    harness.check("the narrator's small round face is not shown beside it",
                  not _is_red(frame[NARRATOR_PLACE[1] + 27, NARRATOR_PLACE[0] + 27]))


@_with_big_faces
def test_the_live_plan_follows_the_animations_across_scenes_and_ignores_a_scene_with_no_faces():
    avatars = _make_avatars(Path(tempfile.mkdtemp()))
    timing = {"s1": {"animations": [{"index": 1, "start": 0.5, "speaker": "narrator"}]},
              "s2": {"animations": [{"index": 1, "start": 0.0, "speaker": "narrator"},
                               {"index": 2, "start": 1.0, "speaker": "jonas"}]}}
    direction = {"scenes": [{"id": "s2", "shots": [{"animation": 1, "layout": "small"},
                                                   {"animation": 2, "layout": "full"}]}]}
    plan = live_layout_service.build_live_plan(
        placed_list=[{"slug": "s1", "start": 0.0, "seconds": 2.0}, {"slug": "agenda", "agendaReturn": 1, "start": 2.0,
                                                                     "seconds": 1.0},
                     {"slug": "s2", "start": 3.0, "seconds": 2.0}],
        timing_by_slug=timing, direction=direction, avatar_dict_by_slug={"s1": {}, "s2": avatars},
        stage=live_plan.LiveStageSpec(screen=SCREEN, move_seconds=0.5))
    harness.check("each animation of each scene is one segment, the first of a scene from the scene's start",
                  [(segment.start, segment.end, segment.layout) for segment in plan.segment_list]
                  == [(0.0, 2.0, "small"), (3.0, 4.0, "small"), (4.0, 5.0, "full")],
                  str([(s.start, s.end, s.layout) for s in plan.segment_list]))
    harness.check("a scene with no face has a segment with no window", plan.segment_list[0].state_dict == {}, "")


def _is_blue(pixel: np.ndarray) -> bool:
    return pixel[0] > 200 and pixel[1] < 60 and pixel[2] < 60


def _is_yellow(pixel: np.ndarray) -> bool:
    return pixel[1] > 200 and pixel[2] > 200 and pixel[0] < 60


def _make_listening_avatars(root: Path,
                            narrator_listens: bool = True,
                            jonas_listens: bool = True) -> dict[str, AvatarSpec]:
    """The same faces as `_make_avatars`, each with a listening clip of its own colour (the narrator's blue, Jonas's
    yellow) unless it is left without one."""

    avatars = _make_avatars(root)
    test_presenter._make_clip(root / "narrator-listening.mp4", SECONDS, "0x0000FF", "64x64")
    test_presenter._make_clip(root / "jonas-listening.mp4", SECONDS, "0xFFFF00", "64x64")
    if narrator_listens:
        avatars["narrator"] = dataclasses.replace(avatars["narrator"], listening_clip=str(root / "narrator-listening.mp4"))
    if jonas_listens:
        avatars["jonas"] = dataclasses.replace(avatars["jonas"], listening_clip=str(root / "jonas-listening.mp4"))

    return avatars


def _face_centre(frame: np.ndarray,
                 place: tuple[int, int, int]) -> np.ndarray:
    left, top, side = place

    return frame[top + side // 2, left + side // 2]


@_with_big_faces
def test_a_face_on_the_screen_while_another_speaks_plays_its_listening_loop_not_its_still_clip_defect():
    # Defect: a face on the screen while someone else spoke played its own talking clip, which FlashHead keeps still over
    # silence, so the listener looked frozen in every style. Fix: a face that does not speak in the animation the video is in
    # plays its listening clip; the face that speaks plays its talking clip.
    plan = _make_plan(_make_listening_avatars(Path(tempfile.mkdtemp())),
                      [("narrator", "small", ""), ("jonas", "small", ""), ("narrator", "small", "")])
    harness.check("a video whose animations are all small still gets a plan when a face listens", plan is not None, "")
    narrator_speaks = _draw(plan, 0.5)
    harness.check("while the narrator speaks she shows her talking clip (red)",
                  _is_red(_face_centre(narrator_speaks, NARRATOR_PLACE)), str(_face_centre(narrator_speaks, NARRATOR_PLACE)))
    harness.check("while the narrator speaks Jonas shows his listening clip (yellow), not his talking clip",
                  _is_yellow(_face_centre(narrator_speaks, JONAS_PLACE)), str(_face_centre(narrator_speaks, JONAS_PLACE)))
    jonas_speaks = _draw(plan, 1.5)
    harness.check("while Jonas speaks he shows his talking clip (green)",
                  _is_green(_face_centre(jonas_speaks, JONAS_PLACE)), str(_face_centre(jonas_speaks, JONAS_PLACE)))
    harness.check("while Jonas speaks the narrator shows her listening clip (blue), not her talking clip",
                  _is_blue(_face_centre(jonas_speaks, NARRATOR_PLACE)), str(_face_centre(jonas_speaks, NARRATOR_PLACE)))
    split_plan = _make_plan(_make_listening_avatars(Path(tempfile.mkdtemp())),
                            [("narrator", "small", ""), ("jonas", "split", "narrator"), ("narrator", "small", "")])
    split_frame = _draw(split_plan, 1.8)
    harness.check("in a split the speaker on the top half talks and the partner on the bottom half listens",
                  _is_green(split_frame[120, 135]) and _is_blue(split_frame[360, 135]),
                  f"{split_frame[120, 135]} {split_frame[360, 135]}")
    swipe_plan = _make_plan(_make_listening_avatars(Path(tempfile.mkdtemp())),
                            [("narrator", "small", ""), ("jonas", "swipe-left", ""), ("narrator", "small", "")])
    harness.check("halfway through a swipe the face coming in talks (green) and the old screen's narrator listens",
                  _is_green(_draw(swipe_plan, 1.25)[240, 200]), str(_draw(swipe_plan, 1.25)[240, 200]))
    old_screen = live_layout_service.find_frame_layout(swipe_plan, 1.25).screen_list[0]
    harness.check("the old screen's narrator is drawn from her listening clip",
                  [item.is_listening for item in old_screen.item_list if item.speaker == "narrator"] == [True],
                  str(old_screen.item_list))


def test_a_listening_loop_goes_on_across_animations_and_starts_again_after_the_face_spoke():
    avatars = _make_listening_avatars(Path(tempfile.mkdtemp()))
    plan = _make_plan(avatars, [("narrator", "small", ""), ("narrator", "small", ""), ("jonas", "small", "")])

    def listen_seconds(seconds: float, speaker: str) -> float:
        items = live_layout_service.find_frame_layout(plan, seconds).screen_list[0].item_list

        return next(item.clip_seconds for item in items if item.speaker == speaker and item.is_listening)

    harness.check("Jonas listens from the start of the scene: 0.5 s into it his loop is 0.5 s in",
                  listen_seconds(0.5, "jonas") == 0.5, str(listen_seconds(0.5, "jonas")))
    harness.check("his loop goes on into the next animation the narrator speaks, not starting again at 1 s",
                  listen_seconds(1.5, "jonas") == 1.5, str(listen_seconds(1.5, "jonas")))
    harness.check("the narrator starts listening when Jonas's animation starts, at 2 s: 2.5 s into the scene her loop is 0.5 s in",
                  listen_seconds(2.5, "narrator") == 0.5, str(listen_seconds(2.5, "narrator")))
    items_while_talking = live_layout_service.find_frame_layout(plan, 0.5).screen_list[0].item_list
    harness.check("the narrator, speaking, is drawn from her talking clip, which follows the scene's own clock",
                  [(item.clip, item.clip_seconds, item.is_listening) for item in items_while_talking
                   if item.speaker == "narrator"] == [(avatars["narrator"].clip, 0.5, False)], str(items_while_talking))


def _make_ramp_clip(path: Path,
                    levels: list[int]) -> None:
    """A 16 x 16 grey clip at 5 frames a second whose frame `n` has the grey level `levels[n]`."""

    writer = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "16x16",
                               "-r", "5", "-i", "-", "-c:v", "libx264", "-qp", "0", "-pix_fmt", "yuv444p", str(path)],
                              stdin=subprocess.PIPE)
    for level in levels:
        writer.stdin.write(np.full((16, 16, 3), level, dtype=np.uint8).tobytes())
    writer.stdin.close()
    if writer.wait() != 0:
        raise RuntimeError("ffmpeg could not write the ramp clip")


def test_a_listening_clip_plays_forward_then_backward_again_and_again():
    clip = Path(tempfile.mkdtemp()) / "ramp.mp4"
    _make_ramp_clip(clip, [0, 50, 100, 150, 200])                # five frames: one second of clip
    store = ClipFrameStore()
    try:
        # the middle of each of the first nine frame times of the loop (0.2 s apart)
        levels = [int(store.read_looped_frame(clip=str(clip), seconds=(number + 0.5) / 5)[0, 0, 0])
                  for number in range(9)]
    finally:
        store.close()
    harness.check("the loop goes up the clip's frames, comes back down to the first, and starts again",
                  [round(level / 50) for level in levels] == [0, 1, 2, 3, 4, 3, 2, 1, 0], str(levels))


def test_the_assembly_draws_a_listening_face_into_a_tall_video_that_asks_for_no_live_layout_defect():
    # Defect: a tall video whose animations were all `small` was put together by FFmpeg with each face's talking clip laid over
    # the whole scene, so the presenter looked frozen while a character spoke. Fix: when a face with a listening clip is
    # on the screen while another speaks, the video is drawn by the live compositor and that face plays its listening clip.
    root = Path(tempfile.mkdtemp())
    video = config.settings.video
    place = presenter_place_service.find_presenter_place(video=video, is_tall=True, is_opening=False)
    jonas_place = presenter_place_service.find_character_face_places(video=video, is_tall=True, face_count=1,
                                                                    has_presenter=True)[0]
    for name, colour in (("s1", "black"), ("narrator", "0xFF0000"), ("narrator-listening", "0x0000FF"),
                         ("jonas", "0x00FF00"), ("jonas-listening", "0xFFFF00")):
        test_presenter._make_clip(root / f"{name}.mp4", SECONDS, colour, "1080x1400" if name == "s1" else "64x64")
    audio_dir = root / "03_audio" / "s1"
    audio_dir.mkdir(parents=True)
    soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * SECONDS), dtype=np.float32), 24000)
    scene = {"slug": "s1", "duration": SECONDS, "sampleRate": 24000, "audio": "03_audio/s1/scene.wav",
             "animations": [{"index": 1, "start": 0.0, "end": 1.4, "text": "Hello.", "speaker": "narrator"},
                       {"index": 2, "start": 1.5, "end": SECONDS - 0.2, "text": "Hallo.", "speaker": "jonas"}]}
    (root / output_contract.DIRECTION_FILE).write_text(json.dumps(
        {"scenes": [{"id": "s1", "template": "bullets", "shots": [{"animation": 1, "action": "x", "layout": "small"},
                                                                  {"animation": 2, "action": "y", "layout": "small"}]}]}),
        encoding="utf-8")
    character_clip = {"speaker": "jonas", "clip": str(root / "jonas.mp4"), "place": jonas_place,
                      "listening": str(root / "jonas-listening.mp4")}
    video_assembly_service.assemble_video([{"slug": "s1", "path": str(root / "s1.mp4"), "isFallback": False}],
                                          {"language": "en", "scenes": [scene]}, root, root / "out.mp4",
                                          AssemblySettings(is_burning_captions=False,
                                                           video_format_name=video_format.SHORTS,
                                                           presenter_clips={"s1": str(root / "narrator.mp4")},
                                                           presenter_listening_clip=str(root / "narrator-listening.mp4"),
                                                           character_clips={"s1": [character_clip]}))
    width = video.shorts_width
    narrator_speaks = Image.open(media_probe_service.extract_frames(root / "out.mp4", [0.7], root / "a",
                                                                    width=width)[0]).convert("RGB")
    jonas_speaks = Image.open(media_probe_service.extract_frames(root / "out.mp4", [2.2], root / "b",
                                                                 width=width)[0]).convert("RGB")
    narrator_centre = (place[0] + place[2] // 2, place[1] + place[2] // 2)
    jonas_centre = (jonas_place[0] + jonas_place[2] // 2, jonas_place[1] + jonas_place[2] // 2)
    harness.check("while the presenter speaks she is red and Jonas, who listens, is yellow",
                  narrator_speaks.getpixel(narrator_centre)[0] > 200 and narrator_speaks.getpixel(narrator_centre)[2] < 60
                  and narrator_speaks.getpixel(jonas_centre)[2] < 60
                  and narrator_speaks.getpixel(jonas_centre)[1] > 200 and narrator_speaks.getpixel(jonas_centre)[0] > 200,
                  f"{narrator_speaks.getpixel(narrator_centre)} {narrator_speaks.getpixel(jonas_centre)}")
    harness.check("while Jonas speaks he is green and the presenter, who listens, is blue",
                  jonas_speaks.getpixel(jonas_centre)[1] > 200 and jonas_speaks.getpixel(jonas_centre)[0] < 60
                  and jonas_speaks.getpixel(narrator_centre)[2] > 200 and jonas_speaks.getpixel(narrator_centre)[0] < 60,
                  f"{jonas_speaks.getpixel(jonas_centre)} {jonas_speaks.getpixel(narrator_centre)}")


def test_a_face_with_no_listening_clip_still_shows_its_talking_clip_while_another_speaks():
    avatars = _make_listening_avatars(Path(tempfile.mkdtemp()), narrator_listens=False)
    plan = _make_plan(avatars, [("jonas", "small", ""), ("jonas", "small", ""), ("narrator", "small", "")])
    frame = _draw(plan, 0.5)
    harness.check("the narrator has no listening clip, so she keeps showing her talking clip (red)",
                  _is_red(_face_centre(frame, NARRATOR_PLACE)), str(_face_centre(frame, NARRATOR_PLACE)))
    harness.check("Jonas speaks and shows his talking clip (green)", _is_green(_face_centre(frame, JONAS_PLACE)),
                  str(_face_centre(frame, JONAS_PLACE)))
    later = _draw(plan, 2.5)
    harness.check("when the narrator speaks she is red and Jonas, who has a listening clip, listens (yellow)",
                  _is_red(_face_centre(later, NARRATOR_PLACE)) and _is_yellow(_face_centre(later, JONAS_PLACE)),
                  f"{_face_centre(later, NARRATOR_PLACE)} {_face_centre(later, JONAS_PLACE)}")
    nobody = _make_plan(_make_listening_avatars(Path(tempfile.mkdtemp()), narrator_listens=False, jonas_listens=False),
                        [("jonas", "small", ""), ("narrator", "small", ""), ("jonas", "small", "")])
    harness.check("with no listening clip and no live layout a video is put together as before", nobody is None, "")
    only_speaker = _make_plan(_make_listening_avatars(Path(tempfile.mkdtemp())),
                              [("ghost", "small", ""), ("ghost", "small", ""), ("ghost", "small", "")])
    harness.check("faces that listen while nobody with a face speaks still listen: a plan is made",
                  only_speaker is not None, "")
    narrator_only = _make_plan({"narrator": _make_listening_avatars(Path(tempfile.mkdtemp()))["narrator"]},
                               [("narrator", "small", ""), ("narrator", "small", ""), ("narrator", "small", "")])
    harness.check("a face that speaks the whole scene never listens, so a video with only her is put together as before",
                  narrator_only is None, "")


def test_a_listening_clip_made_from_a_picture_moves_the_head_gently_and_loops_without_a_jump():
    root = Path(tempfile.mkdtemp())
    picture = np.random.default_rng(7).integers(0, 255, (512, 512, 3), dtype=np.uint8)
    picture = np.ascontiguousarray(np.kron(picture[::16, ::16], np.ones((16, 16, 1), dtype=np.uint8)))
    face_path = root / "someone.png"
    Image.fromarray(picture[:, :, ::-1]).save(face_path)
    clip_path = listening_clip_service.find_listening_clip(face_path=face_path, cache_dir=root / "cache")
    frame_list = []
    capture = cv2.VideoCapture(str(clip_path))
    while True:
        is_read, frame = capture.read()
        if not is_read:
            break
        frame_list.append(frame.astype(np.float32))
    capture.release()
    harness.check("the clip is a little over 3 s at 25 frames a second", len(frame_list) == 85, str(len(frame_list)))
    harness.check("a photo given by its path keeps its clip in the cache folder",
                  clip_path.parent == root / "cache" and clip_path.name.endswith("-listening.mp4"), str(clip_path))
    harness.check("the face is still at the start and at the end of the clip, so the loop has no jump at either turn",
                  float(np.abs(frame_list[0] - frame_list[-1]).mean()) < 4.0,
                  str(float(np.abs(frame_list[0] - frame_list[-1]).mean())))
    harness.check("the head has moved by the middle of the clip",
                  float(np.abs(frame_list[0] - frame_list[42]).mean()) > 6.0,
                  str(float(np.abs(frame_list[0] - frame_list[42]).mean())))
    harness.check("one step between two frames is small, never a jump",
                  max(float(np.abs(frame_list[number + 1] - frame_list[number]).mean())
                      for number in range(len(frame_list) - 1)) < 15.0, "")
    again = listening_clip_service.find_listening_clip(face_path=face_path, cache_dir=root / "cache")
    harness.check("asked again it gives the same file and makes nothing", again == clip_path and
                  [path.name for path in (root / "cache").iterdir()] == [clip_path.name], str(list((root / "cache").iterdir())))


def test_a_listening_face_in_a_small_circle_moves_enough_to_be_seen_defect():
    # Defect: Zoe's small circle on the board looked frozen for 5 s while Finn spoke, though it played its listening
    # clip: the head moved under half a pixel at that size. Fix: the clip moves the top of the head about 14 px of 512.
    root = Path(tempfile.mkdtemp())
    picture = np.random.default_rng(11).integers(0, 255, (512, 512, 3), dtype=np.uint8)
    picture = np.ascontiguousarray(np.kron(picture[::16, ::16], np.ones((16, 16, 1), dtype=np.uint8)))
    face_path = root / "someone.png"
    Image.fromarray(picture[:, :, ::-1]).save(face_path)
    clip_path = listening_clip_service.find_listening_clip(face_path=face_path, cache_dir=root / "cache")
    capture = cv2.VideoCapture(str(clip_path))
    frame_list = []
    while True:
        is_read, frame = capture.read()
        if not is_read:
            break
        frame_list.append(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32))
    capture.release()
    top_rest, top_tilted = frame_list[0][40:200, 128:384], frame_list[21][40:200, 128:384]
    (shift_x, shift_y), _ = cv2.phaseCorrelate(top_rest, top_tilted)
    shift_px = math.hypot(shift_x, shift_y)
    harness.check("the top of the head moves at least 10 px of 512 a quarter into the clip, 4 px in a 220 px circle",
                  shift_px >= 10.0, f"{shift_px:.1f} px")


def test_every_face_of_the_library_has_a_listening_clip_and_its_record_in_the_credits_defect():
    # Defect: a face on the screen while another spoke looked frozen, and no face had a listening clip to play instead.
    # Fix: each library face keeps `<face>-listening.mp4` beside its picture, and its entry in `credits.json` records how
    # the clip was made.
    credits = json.loads((presenter_service.FACES_DIR / "credits.json").read_text(encoding="utf-8"))
    missing_clip = [name for name in presenter_service.list_face_names()
                    if not (presenter_service.FACES_DIR / f"{name}{listening_clip_service.LISTENING_SUFFIX}").is_file()]
    harness.check("every face has its listening clip", missing_clip == [], str(missing_clip))
    missing_record = [file_name for file_name, entry in credits.items() if "listening" not in entry]
    harness.check("every face's credits entry records its listening clip", missing_record == [], str(missing_record))
    harness.check("the faces the video uses most can be listened with",
                  all((presenter_service.FACES_DIR / f"{name}-listening.mp4").is_file()
                      for name in ("young-man-finn", "young-woman-zoe", "young-woman")), "")
    harness.check("a face list never offers a listening clip as a face",
                  all("listening" not in name for name in presenter_service.list_face_names()),
                  str(presenter_service.list_face_names()))


def test_the_layout_the_schema_offers_is_the_layout_the_program_draws_and_the_director_is_taught():
    offered = set(typing.get_args(direction_record.Shot.model_fields["layout"].annotation))
    harness.check("the schema's layouts are the program's", offered == set(live_plan.LAYOUTS), str(offered))
    # the instruction's section on layouts: elsewhere a layout's name is an ordinary word (the number line's `split` of a
    # unit into equal parts, backquoted as an action), which this check once read as the big face's layout
    taught = DIRECT_FILE.read_text(encoding="utf-8").split("# Live moves", 1)[-1]
    # the owner allows no big face, so the director is taught `small` alone and never a big layout
    big = [layout for layout in live_plan.LAYOUTS if layout != live_plan.LAYOUT_SMALL and f"`{layout}`" in taught]
    harness.check("the director's instruction teaches the small face", "small" in taught, "")
    harness.check("the director's instruction teaches no big-face layout", not big, str(big))
    shot = direction_record.Shot(animation=1, action="a thing appears")
    harness.check("a shot that names no layout is `small`, with no partner", shot.layout == "small" and shot.partner == "",
                  str(shot))


def _judge_layout(layout: str,
                  partner: str = "",
                  speaker: str = "narrator",
                  template: str = "diagram",
                  speaking: tuple[str, ...] = ("narrator", "jonas")) -> set[str]:
    report = ValidationReport(subject="direction")
    direction_validator._check_layout(report=report, slug="s1", template=template,
                                      shot={"animation": 1, "layout": layout, "partner": partner}, animation_speaker=speaker,
                                      scene_speaker_set=set(speaking), face_id_set={"jonas"})

    return harness.codes(report)


def test_a_layout_may_show_only_a_face_the_scene_has_a_clip_for():
    harness.check("small is always fine", _judge_layout("small", speaker="ghost") == set(), "")
    harness.check("full of the narrator is fine", _judge_layout("full") == set(), "")
    harness.check("a swipe to a character with a face who speaks is fine",
                  _judge_layout("swipe-up", speaker="jonas") == set(), "")
    harness.check("a split of two faces is fine", _judge_layout("split", partner="narrator", speaker="jonas") == set(), "")
    harness.check("full of a speaker with no face is refused",
                  _judge_layout("full", speaker="ayse", speaking=("narrator", "ayse")) == {"DIRECTION_LAYOUT"}, "")
    harness.check("a face in a hosts scene is refused", _judge_layout("full", template="hosts") == {"DIRECTION_LAYOUT"}, "")
    harness.check("a character's face in a title scene is refused",
                  _judge_layout("full", speaker="jonas", template="title") == {"DIRECTION_LAYOUT"}, "")
    harness.check("the narrator opens the video in a title scene", _judge_layout("full", template="title") == set(), "")
    harness.check("a split names its partner", _judge_layout("split", speaker="jonas") == {"DIRECTION_LAYOUT"}, "")
    harness.check("a partner of the speaker's own face is refused",
                  _judge_layout("split", partner="jonas", speaker="jonas") == {"DIRECTION_LAYOUT"}, "")
    harness.check("a partner with another layout is refused", _judge_layout("full", partner="jonas") == {"DIRECTION_LAYOUT"},
                  "")
    harness.check("a layout the program does not draw is refused", _judge_layout("zoom") == {"DIRECTION_LAYOUT"}, "")


def test_a_plan_with_a_live_layout_is_judged_by_the_file_check():
    plan = copy.deepcopy(test_direction_plan.ANSWERS["direction"])
    plan["scenes"][1]["shots"][0]["layout"] = "split"
    plan["scenes"][1]["shots"][0]["partner"] = "ghost"
    harness.check("a split with a partner nobody speaks as is refused in the plan file",
                  "DIRECTION_LAYOUT" in test_direction_plan._judge(plan), "")
    plan["scenes"][1]["shots"][0] = {**plan["scenes"][1]["shots"][0], "layout": "full", "partner": ""}
    harness.check("the narrator full is accepted", "DIRECTION_LAYOUT" not in test_direction_plan._judge(plan), "")


def _assemble_tall(layout: str) -> tuple[Path, Path]:
    """A tall 3 s video of one scene whose one animation has `layout`, with the presenter's red clip; give me the root and the
    video."""

    root = Path(tempfile.mkdtemp())
    test_presenter._make_clip(root / "s1.mp4", SECONDS, "black", "1080x1400")
    test_presenter._make_clip(root / "face.mp4", SECONDS, "0xFF0000", "64x64")
    audio_dir = root / "03_audio" / "s1"
    audio_dir.mkdir(parents=True)
    soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * SECONDS), dtype=np.float32), 24000)
    scene = {"slug": "s1", "duration": SECONDS, "sampleRate": 24000, "audio": "03_audio/s1/scene.wav",
             "animations": [{"index": 1, "start": 0.0, "end": SECONDS - 0.2, "text": "Hello.", "speaker": "narrator"}]}
    (root / output_contract.DIRECTION_FILE).write_text(json.dumps(
        {"scenes": [{"id": "s1", "template": "bullets", "shots": [{"animation": 1, "action": "x", "layout": layout}]}]}),
        encoding="utf-8")
    video_assembly_service.assemble_video([{"slug": "s1", "path": str(root / "s1.mp4"), "isFallback": False}],
                                          {"language": "en", "scenes": [scene]}, root, root / "out.mp4",
                                          AssemblySettings(is_burning_captions=False,
                                                           video_format_name=video_format.SHORTS,
                                                           presenter_clips={"s1": str(root / "face.mp4")}))

    return root, root / "out.mp4"


@_with_big_faces
def test_the_assembly_draws_the_directors_live_layout_into_the_finished_tall_video_defect():
    # Defect: the director's shots never reached the assembly, which laid the faces as small round windows for the whole
    # scene, so a live video could not be made. Fix: a tall video whose shots name a layout is drawn by the live
    # compositor, and the finished video shows the face full for that animation.
    root, video = _assemble_tall("full")
    off_root, off_video = _assemble_tall("small")
    width, height = config.settings.video.shorts_width, config.settings.video.shorts_height
    frame = Image.open(media_probe_service.extract_frames(video, [1.5], root / "on", width=width)[0]).convert("RGB")
    off_frame = Image.open(media_probe_service.extract_frames(off_video, [1.5], off_root / "off",
                                                              width=width)[0]).convert("RGB")
    harness.check("the finished video is tall", frame.size == (width, height), str(frame.size))
    centre = frame.getpixel((width // 2, height // 2))
    harness.check("a full animation fills the middle of the screen with the face", centre[0] > 200 and centre[1] < 60, str(centre))
    harness.check("the face's backdrop reaches the top of the screen", frame.getpixel((width // 2, 20))[0] > 60,
                  str(frame.getpixel((width // 2, 20))))
    off_centre = off_frame.getpixel((width // 2, height // 2))
    harness.check("with the layout switched off the middle of the screen is the drawing again", max(off_centre) < 40,
                  str(off_centre))
    harness.check("the video still has its picture for the whole scene",
                  media_probe_service.probe_media(video)["video"]["frames"] == int(SECONDS * config.settings.video.fps),
                  str(media_probe_service.probe_media(video)["video"]))


def test_the_presenter_s_lips_move_only_on_her_own_animations_when_a_character_speaks_defect():
    # Defect: the presenter's clip was made from the whole scene's sound, so her lips moved on a character's words
    # too, and a split of the narrator and a character showed both of them speaking. Fix: in a scene where a character
    # speaks, her clip is made from the sound with only the narrator's animations audible.
    root = Path(tempfile.mkdtemp())
    ctx = test_character_faces._build_run_context(root)
    timing = test_character_faces._build_scene_timing(ctx.paths.output_root)
    (ctx.paths.output_root / output_contract.SCRIPT_FILE).write_text(json.dumps(
        {"characters": [test_character_faces.MAN], "scenes": []}), encoding="utf-8")
    clips = test_character_faces._make_clips(ctx, timing)
    heard = []

    def maker(face_path, audio_path, output_path):
        samples, rate = soundfile.read(audio_path, dtype="float32")
        heard.append((float(abs(samples[:int(rate * 0.5)]).max()), float(abs(samples[int(rate * 0.7):int(rate * 1.2)]).max())))
        test_presenter._make_clip(output_path, len(samples) / rate, "0xFF0000", "64x64")

    free =MachineStateSnapshot(is_language_model_loaded=False, unused_memory_gb=20.0, installed_model_names=frozenset())
    previous_maker = presenter_service.set_clip_maker(maker)
    previous_reader, image_generation_service.read_machine_state = image_generation_service.read_machine_state, lambda: free
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []
    previous_nvidia, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    try:
        finalize_run_node._build_presenter_clips(ctx=ctx, clips=clips, timing={"scenes": [timing]},
                                                 run_input={"videoFormat": "shorts", "presenter": "young-woman",
                                                            "isPresenterGiven": True})
    finally:
        presenter_service.set_clip_maker(previous_maker)
        image_generation_service.read_machine_state = previous_reader
        config.settings.image.hosts = previous_hosts
        config.settings.presenter.hosts = previous_nvidia
    harness.check("the presenter hears her own animation and not Jonas's", heard == [(0.5, 0.0)], str(heard))


JONAS = {"id": "jonas", "name": "Jonas", "voice": "male", "language": "de", "face": "young-man-finn"}
FACE_DIRECTION = {"scenes": [
    {"id": "s01-open", "template": "title",
     "shots": [{"animation": 1, "layout": "full", "partner": ""}, {"animation": 2, "layout": "full", "partner": ""},
               {"animation": 3, "layout": "small", "partner": ""}, {"animation": 4, "layout": "full", "partner": ""}]},
    {"id": "s02-board", "template": "chalkboard",
     "shots": [{"animation": 1, "layout": "small", "partner": ""}, {"animation": 2, "layout": "swipe-left", "partner": ""},
               {"animation": 3, "layout": "split", "partner": "narrator"}]}]}
FACE_TIMING = {"scenes": [
    {"slug": "s01-open", "animations": [{"index": 1, "start": 2.0, "end": 4.5, "speaker": "narrator"},
                                   {"index": 2, "start": 5.5, "end": 9.0, "speaker": "narrator"},
                                   {"index": 3, "start": 9.7, "end": 13.7, "speaker": "narrator"},
                                   {"index": 4, "start": 14.0, "end": 16.0, "speaker": "jonas"}]},
    {"slug": "s02-board", "animations": [{"index": 1, "start": 1.0, "end": 3.0, "speaker": "narrator"},
                                    {"index": 2, "start": 3.5, "end": 6.0, "speaker": "jonas"},
                                    {"index": 3, "start": 6.5, "end": 8.0, "speaker": "jonas"}]}]}


def _build_face_animations(**changes) -> dict[str, list[dict]]:
    """The face animations of the two scenes above, as a tall video asking for the presenter `young-woman` gets them."""

    arguments = {"clips": [{"slug": "s01-open", "isFallback": False}, {"slug": "s02-board", "isFallback": False}],
                 "timing": FACE_TIMING, "direction": FACE_DIRECTION, "presenter": "young-woman",
                 "character_list": [JONAS], "is_tall": True, **changes}
    faces = VideoFaceSpec(presenter=arguments.pop("presenter"), character_list=arguments.pop("character_list"),
                       is_tall=arguments.pop("is_tall"))

    return final_review_service.build_face_animations(faces=faces, **arguments)


@_with_big_faces
def test_the_final_critic_is_told_which_animations_a_face_fills_defect():
    # Defect: in a lively video the final critic called the opening scene's first animations "an empty green board, no picture
    # in the first seconds" and sent the scene back, although the teacher's face fills the screen in those animations; the
    # critic was told it could not tell which animations a face fills. Fix: its request lists each scene's animations a face
    # fills, whose face and how it covers the screen, marks each still in one, and its instruction says an empty drawing
    # there is no issue.
    face_animations = _build_face_animations()
    harness.check("the opening's two full animations are listed, its small animation is not",
                  [animation["animation"] for animation in face_animations["s01-open"]] == [1, 2], str(face_animations))
    harness.check("the first animation shows from the start of the scene to the next animation's start",
                  (face_animations["s01-open"][0]["start"], face_animations["s01-open"][0]["end"]) == (0.0, 5.5),
                  str(face_animations["s01-open"][0]))
    harness.check("Jonas has no face in a title scene, so his full animation there stays small and is not listed",
                  4 not in [animation["animation"] for animation in face_animations["s01-open"]], str(face_animations["s01-open"]))
    harness.check("the board's swipe and split are listed",
                  [(animation["animation"], animation["layout"]) for animation in face_animations["s02-board"]]
                  == [(2, "swipe-left"), (3, "split")], str(face_animations["s02-board"]))
    harness.check("a wide video has none", _build_face_animations(is_tall=False) == {}, "")
    harness.check("without a presenter the narrator's animations have no face to show",
                  "s01-open" not in _build_face_animations(presenter=""), "")
    harness.check("a fallback scene is not listed",
                  "s02-board" not in _build_face_animations(clips=[{"slug": "s02-board", "isFallback": True}]), "")

    still = Path(tempfile.mkdtemp()) / "still.png"
    Image.new("RGB", (8, 8)).save(still)
    request = SimpleNamespace(inputs={
        "cuts": [], "ending": None, "presenter": "young-woman", "characters": [JONAS], "output_kind": "video",
        "face_animations": face_animations,
        "scene_stills": [{"slug": "s01-open", "stills": [{"second": 1.0, "path": str(still)},
                                                         {"second": 11.0, "path": str(still)}]}]})
    messages = final_review_messages.build_final_review_messages(request)
    texts = [part["text"] for part in messages[1].content if part["type"] == "text"]
    harness.check("the request says the presenter's face fills the screen in animation 1 of the opening, with its seconds",
                  "- s01-open, animation 1, 0.0 to 5.5 s: the presenter's face (young-woman) fills the whole screen"
                  in texts[0], texts[0])
    harness.check("the request says how the swipe and the split cover the screen",
                  "the screen swipes left to Jonas's face (young-man-finn), which fills the whole screen" in texts[0]
                  and "Jonas's face (young-man-finn) fills the top half of the screen and the presenter's face "
                  "(young-woman) the bottom half" in texts[0], texts[0])
    harness.check("the still at 1 s lies in a face animation and says so; the still at 11 s does not",
                  "s01-open at 1.0 s (animation 1: the presenter's face (young-woman) fills the whole screen, laid over "
                  "this still after this review):" in texts and "s01-open at 11.0 s:" in texts, str(texts))
    harness.check("the instruction says an empty drawing under such an animation is no issue",
                  "because the viewer sees the face: report nothing for it" in messages[0].content, "")
    plain = SimpleNamespace(inputs={**request.inputs, "face_animations": {}})
    plain_text = final_review_messages.build_final_review_messages(plain)[1].content[0]["text"]
    harness.check("a video with no face animation gets no list", "fills the whole screen" not in plain_text, plain_text)


@_with_big_faces
def test_the_scene_reviewer_is_told_which_animations_a_face_fills_defect():
    # Defect: the scene reviewer judged each still of a lively video's scene as the drawing alone, so it refused a
    # blank opening picture under the animations where the teacher's face fills the screen. Fix: its request says beside each
    # animation a face fills that the face is laid over it, whose face, and its instruction says the drawing there is no fault.
    scene_timing = FACE_TIMING["scenes"][0]
    shots = [{**shot, "action": "the opening picture holds"} for shot in FACE_DIRECTION["scenes"][0]["shots"]]
    request = SimpleNamespace(inputs={"output_kind": "video", "video_format": video_format.SHORTS,
                                      "plan": {"template": "title", "shots": shots}, "character_faces": []})
    face_animations = scene_build_service._list_face_animations(scene_timing=scene_timing, request=request,
                                                      presenter="young-woman")
    harness.check("the opening's animations 1 and 2 are face animations; Jonas's full animation 4 in a title scene is not",
                  [animation["animation"] for animation in face_animations] == [1, 2], str(face_animations))
    wide = SimpleNamespace(inputs={**request.inputs, "video_format": video_format.LANDSCAPE})
    harness.check("a wide video has none",
                  scene_build_service._list_face_animations(scene_timing=scene_timing, request=wide,
                                                       presenter="young-woman") == [], "")

    still = Path(tempfile.mkdtemp()) / "still.png"
    Image.new("RGB", (8, 8)).save(still)
    review = SimpleNamespace(inputs={"slug": "s01-open", "output_kind": "video", "presenter": "young-woman",
                                     "character_faces": [], "face_animations": face_animations, "shots": shots,
                                     "animations": [{**animation, "text": "Some words."} for animation in scene_timing["animations"][:3]],
                                     "frames": [str(still)] * 3})
    messages = review_messages.build_review_messages(review)
    texts = [part["text"] for part in messages[1].content if part["type"] == "text"]
    note = "A face fills this animation after this review: the presenter's face (young-woman) fills the whole screen."
    harness.check("animations 1 and 2 carry the note and animation 3, a small animation, does not",
                  note in texts[1] and note in texts[2] and note not in texts[3], str(texts))
    harness.check("the instruction says the drawing under such an animation is no fault",
                  "A face fills some animations after this review." in messages[0].content, "")


def test_a_face_stays_small_on_every_layout_the_director_gives():
    # Defect: the opening showed the presenter's face full screen, then small, then full again; the owner: "no full
    # screen avatar no more ... it looks as a cheap AI ... make it smaller to hide the detail". Fix: every layout is
    # drawn as the small round window.
    faces = ["narrator", "jonas"]
    got = {layout: live_layout_service.find_real_layout(layout=layout, speaker="narrator", partner="jonas",
                                                        face_speaker_list=faces)
           for layout in ("full", "half", "split", "swipe-left", "small")}
    harness.check("every layout is drawn small", set(got.values()) == {live_plan.LAYOUT_SMALL}, str(got))
