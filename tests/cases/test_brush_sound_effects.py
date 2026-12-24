"""The brush's sound under a `brush_photo` scene: dry bristles on paper, made in code, quiet under the voice, and lasting exactly as long
as each stroke is drawn, from the stroke's own start. The scene's strokes come from its layout report, as the chalkboard's pen strokes do."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np

from support import harness

from services import sound_effect_service

RATE = 16000
SCENE_START = 10.0
SPEED_PROFILE = [0.3, 0.45, 0.6, 0.75, 0.9, 1.0, 1.0, 0.95, 0.9, 0.8, 0.7, 0.6]


def _voice(seconds: float = 8.0) -> np.ndarray:
    """A steady voice at half scale, so its peak is known."""

    return (0.5 * np.sin(2 * np.pi * 200 * np.arange(int(RATE * seconds)) / RATE)).astype(np.float32)


def _rms(samples: np.ndarray) -> float:
    return float(np.sqrt(np.mean(samples ** 2)))


def test_a_stroke_sounds_from_its_start_to_its_end_exactly_and_nowhere_else_defect():
    # Defect risk: a sound that starts late, runs past its stroke or fills the gaps between strokes would be heard on nothing.
    silence = np.zeros(RATE * 8, dtype=np.float32)
    silence[0] = 1.0                                          # a voice of one click, so the peak is known and nothing else sounds
    mixed = sound_effect_service.add_brush_sounds(narration=silence, rate=RATE, strokes=[(2.0, 2.95, "circle", SPEED_PROFILE), (5.0, 5.65, "underline", SPEED_PROFILE)], seed="demo")
    brush = mixed.copy()
    brush[0] = 0.0
    harness.check("before the first stroke there is silence", float(np.max(np.abs(brush[:int(2.0 * RATE)]))) == 0.0)
    harness.check("the first stroke sounds in its first and its last tenth", _rms(brush[int(2.0 * RATE):int(2.1 * RATE)]) > 0 and _rms(brush[int(2.85 * RATE):int(2.94 * RATE)]) > 0)
    harness.check("after the first stroke and before the second there is silence", float(np.max(np.abs(brush[int(2.96 * RATE):int(5.0 * RATE)]))) == 0.0)
    harness.check("the second stroke sounds", _rms(brush[int(5.1 * RATE):int(5.5 * RATE)]) > 0)
    harness.check("after the second stroke there is silence", float(np.max(np.abs(brush[int(5.66 * RATE):]))) == 0.0)
    harness.check("the first stroke lasts as long as its 0.95 s", abs(np.flatnonzero(brush[:int(4 * RATE)])[-1] / RATE - 2.95) < 0.05)


def test_the_brush_is_34_db_under_the_voice_peak_and_is_quiet_defect():
    # Defect risk: a brush heard over the narration. Its loudest moment is 34 dB under the voice's peak (at 26 dB the owner: "The brush Sound is too high").
    voice = _voice()
    mixed = sound_effect_service.add_brush_sounds(narration=voice, rate=RATE, strokes=[(1.0, 2.0, "circle", SPEED_PROFILE), (3.0, 4.7, "paint", SPEED_PROFILE)], seed="level")
    brush = mixed - voice
    measured_db = round(20 * np.log10(float(np.max(np.abs(brush))) / float(np.max(np.abs(voice)))), 1)
    harness.check("the brush's peak is 40 dB under the voice's", abs(measured_db - (-40)) < 0.3, f"measured {measured_db} dB")
    harness.check("the brush's average is more than 12 dB under the voice's", 20 * np.log10(_rms(brush[RATE:2 * RATE]) / _rms(voice)) < -12)
    harness.check("a video without a stroke is left as it was", sound_effect_service.add_brush_sounds(narration=voice, rate=RATE, strokes=[], seed="none") is voice)


def test_the_sound_follows_the_hand_slow_at_the_start_and_quick_in_the_middle_and_is_the_same_on_every_render():
    voice = np.zeros(RATE * 4, dtype=np.float32)
    voice[0] = 1.0
    first = sound_effect_service.add_brush_sounds(narration=voice, rate=RATE, strokes=[(1.0, 2.0, "underline", SPEED_PROFILE)], seed="same")
    again = sound_effect_service.add_brush_sounds(narration=voice, rate=RATE, strokes=[(1.0, 2.0, "underline", SPEED_PROFILE)], seed="same")
    other = sound_effect_service.add_brush_sounds(narration=voice, rate=RATE, strokes=[(1.0, 2.0, "underline", SPEED_PROFILE)], seed="other")
    harness.check("the same video sounds the same on every render", np.array_equal(first, again))
    harness.check("another video's brush sounds different", not np.array_equal(first, other))
    brush = first.copy()
    brush[0] = 0.0
    start = _rms(brush[int(1.05 * RATE):int(1.2 * RATE)])
    middle = _rms(brush[int(1.4 * RATE):int(1.55 * RATE)])
    harness.check("the brush is louder where the hand is quick than where it starts", middle > 1.3 * start, f"{start} {middle}")
    rasp_share = []
    for first_second in (1.05, 1.45):
        piece = brush[int(first_second * RATE):int((first_second + 0.15) * RATE)]
        spectrum = np.abs(np.fft.rfft(piece)) ** 2
        frequency = np.fft.rfftfreq(len(piece), 1 / RATE)
        rasp_share.append(float(spectrum[frequency > 2400].sum() / spectrum.sum()))
    harness.check("the quick part has more rasp than the slow start", rasp_share[1] > rasp_share[0], str(rasp_share))


def test_the_strokes_of_a_scene_are_read_from_its_layout_report_and_placed_at_the_scenes_start():
    stroke_list = [{"begin": 0.5, "end": 1.2, "kind": "paint", "profile": SPEED_PROFILE}, {"begin": 3.0, "end": 3.95, "kind": "circle", "profile": SPEED_PROFILE}]
    folder = Path(tempfile.mkdtemp())
    (folder / "layout-report.json").write_text(json.dumps({"brushStrokes": stroke_list}), encoding="utf-8")
    read = sound_effect_service.read_brush_strokes(folder)
    harness.check("the strokes are read from the report", read == stroke_list)
    harness.check("a scene with no report has no stroke", sound_effect_service.read_brush_strokes(Path(tempfile.mkdtemp())) == [])
    plan = sound_effect_service.build_brush_plan(scene_list=[{"start": SCENE_START, "brushStrokes": read}, {"start": 30.0, "brushStrokes": []}])
    harness.check("each stroke starts and ends at the scene's start plus its own seconds",
                  [(round(start, 3), round(end, 3), kind) for start, end, kind, _ in plan] == [(10.5, 11.2, "paint"), (13.0, 13.95, "circle")], str(plan))


def test_a_photo_painted_in_has_no_effect_on_top_of_the_brush_and_no_mark_asks_for_an_effect():
    animation_list = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, 5)]
    event_list = [{"animation": 1, "action": "paint_in", "targets": [], "start": 0.2}, {"animation": 2, "action": "circle", "targets": ["face"], "start": 3.0},
                  {"animation": 3, "action": "underline", "targets": ["sign"], "start": 6.0}, {"animation": 4, "action": "scribble_note", "targets": ["face"], "start": 9.0}]
    painted = {"template": "brush_photo", "animations": animation_list, "events": event_list, "data": {}}
    plain = {**painted, "events": event_list[1:]}
    harness.check("a scene painted in plays no effect at all: the brush's sound is its arrival",
                  sound_effect_service.build_effect_plan(scene_list=[{"start": SCENE_START, "timeline": painted}], sound_set="arcade") == [])
    plan = sound_effect_service.build_effect_plan(scene_list=[{"start": SCENE_START, "timeline": plain}], sound_set="arcade")
    harness.check("a scene held from its first moment keeps its arrival and no mark adds an effect", [effect for _, effect in plan] == ["arcade-open"], str(plan))


def test_a_photo_cut_in_by_a_later_animation_has_the_arrival_effect_and_a_photo_painted_in_has_only_the_brush_defect():
    # Defect: the second photo of a scene came in with no sound at all when it was cut in, as the first photo's arrival has one.
    # Fix: a photo that starts at a later animation with no `paint_in` gets the set's arrival effect, a painted one gets the brush's strokes only.
    animation_list = [{"index": number, "start": 3.0 * (number - 1), "end": 3.0 * number} for number in range(1, 6)]
    action_list = ["circle", "underline", "circle", "paint_in", "underline"]
    event_list = [{"animation": number, "action": action, "targets": [] if action == "paint_in" else ["face"], "start": 3.0 * (number - 1)} for number, action in enumerate(action_list, start=1)]
    photo_list = [{"src": "a.png", "from_animation": 1}, {"src": "b.png", "from_animation": 3}, {"src": "c.png", "from_animation": 4}]
    timeline = {"template": "brush_photo", "animations": animation_list, "events": event_list, "data": {"photos": photo_list}}
    plan = sound_effect_service.build_effect_plan(scene_list=[{"start": SCENE_START, "timeline": timeline}], sound_set="arcade")
    harness.check("the first photo has its arrival and the cut-in second photo has one: two arrival effects", [effect for _, effect in plan] == ["arcade-open", "arcade-open"], str(plan))
    harness.check("the second photo's effect comes just before its animation starts, at 6 s into the scene",
                  abs(plan[1][0] - (SCENE_START + 6.0 - sound_effect_service.EFFECT_LEAD_SECONDS)) < 1e-6, str(plan))
    harness.check("the photo painted in at the fourth animation has no effect: the brush's strokes are its arrival", all(abs(time - (SCENE_START + 9.0)) > 1.0 for time, _ in plan), str(plan))
