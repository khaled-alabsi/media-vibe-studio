"""Put a quiet sound effect on what the viewer sees happen: a scene arriving, a pin landing on a map, something
travelling, a highlight. At most one effect per animation. The chalkboard's chalk
is laid here too, one tap and one stretch of friction for every pen stroke the scene writes live."""

from __future__ import annotations

import json
import random
import subprocess
import zlib
from pathlib import Path

import numpy as np
import scipy.signal

from services import music_bed_service
from utils import json_store_utils

EFFECT_UNDER_VOICE_DB = -18                                   # an effect's peak against the narration's peak
MAX_HIGHLIGHT_DINGS = 2                                       # a ding on every highlight becomes noise
NO_EFFECT = ""                                                # a moment its set leaves quiet
# an action seen on screen -> its effect; the first such action of an animation sets the animation's one effect. No set
# holds a whoosh or a swoosh: the owner, "never use the hoosh sound effect"
ACTION_EFFECTS = {"mark": "pin-drop", "pin": "pin-drop", "highlight": "glass-ding"}
# the same moments as retro arcade bleeps (assets/sound/effects/arcade-*.wav), for a retro gaming video
ARCADE_ACTION_EFFECTS = {"mark": "arcade-select", "pin": "arcade-select", "route": "arcade-hop", "arc": "arcade-hop",
                         "send": "arcade-hop", "travel": "arcade-hop", "fly": "arcade-hop", "move": "arcade-hop",
                         "play": "arcade-hop", "pour": "arcade-bit-drop", "fill": "arcade-charge-up",
                         "highlight": "arcade-power-up"}
# the sets of sound effects a video may choose (the Studio's "Sound effects" menu): its name on the page, the effect of a
# scene's arrival, the effect of each action, and the effects of a verdict (a good result sounds bright, a bad one low);
# "standard" is the set of a video that chose none, and a scene arrives quietly in it; "none" lays no effect at all.
# The arcade library has no truly low effect: its
# nearest to one is the falling "arcade-bit-drop". "game" is the arcade set for a video about games: the same bleeps on
# what moves, the level-up fanfare for a good result and the falling bit-drop for a bad one.
ARCADE_SOUND_SET = {"title": "Retro arcade bleeps", "arrival": "arcade-open", "actions": ARCADE_ACTION_EFFECTS,
                    "verdict": {"good": "arcade-power-up", "bad": "arcade-bit-drop"}}
SILENT_SOUND_SET = "none"
SOUND_SETS = {"standard": {"title": "Soft dings and pin drops", "arrival": NO_EFFECT, "actions": ACTION_EFFECTS,
                           "verdict": {"good": "confirm-chime", "bad": "impact-soft"}},
              SILENT_SOUND_SET: {"title": "No sound effects", "arrival": NO_EFFECT, "actions": {},
                                 "verdict": {"good": NO_EFFECT, "bad": NO_EFFECT}},
              "arcade": ARCADE_SOUND_SET,
              "game": {**ARCADE_SOUND_SET, "title": "Game sounds: level-up and drop",
                       "verdict": {"good": "arcade-level-up", "bad": "arcade-bit-drop"}},
              # a model benchmark told as a title fight: the announcer library's ring bell opens each scene (each round), a cymbal
              # crash sounds a round won and a slam a round lost
              "fight": {**ARCADE_SOUND_SET, "title": "Title fight: ring bell, cymbal and slam", "arrival": "announcer-ring-bell-one",
                        "verdict": {"good": "announcer-cymbal-crash", "bad": "announcer-slam"}}}
EFFECT_SOUND_KINDS = ("effect", "announcer")                  # the kinds of the sound library an effect may be taken from
EFFECT_LEAD_SECONDS = 0.15                                    # an arrival or verdict effect starts this long before the word or stamp it marks, so the voice does not cover it
VERDICT_GAP_SECONDS = 0.6                                     # between the bright and the low sound of one result that has good and bad sides
VERDICT_TONE_DEFAULT = "good"                                 # a lineup side that never chose a result kind (its form's default)
DEFAULT_SOUND_SET = "standard"
# what a blow of a drawn fight (`duel_fight`) sounds like when it lands: the names its data may give a sound
IMPACT_EFFECTS = {"head": "hit-head", "body": "hit-body", "leg": "hit-leg", "block": "hit-block", "fall": "hit-fall"}
# a fallback text card stays quiet; a chalkboard carries over from scene to scene and makes only its own pen sound
NO_EFFECT_TEMPLATES = {"card", "chalkboard"}

# --- the chalkboard's pen sound ---
# The sound belongs to the chalk stick: each colour is one stick that picks once its recording, pitch and tone; a
# stroke of that colour changes only a little. The recordings hold only short strokes that fade, so the scratch is built
# from grains of their loudest moments, laid densely, into one unbroken scratch. The pen moves at a steady speed with a
# short speed-up and slow-down at each end, and the sound's loudness and pitch follow that same shape.
PEN_RECORDINGS = ("chalkboard-writing", "chalk-on-chalkboard")   # the real recordings (CC0) a stick picks one from
PEN_FRAME_S = 0.01                                            # the loudness envelope's frame
PEN_GRAIN_S = 0.025                                           # a grain of the scratch, with a Hann window
PEN_GRAIN_HOP_S = 0.008                                       # a new grain this often
PEN_LOUDEST_SHARE = 0.10                                      # grains come from the loudest tenth of the frames
# The scratch's level. "Half as loud" to a listener is about 10 dB lower, not 6 dB (half the amplitude): the owner
# asked twice for half, and a 6 dB step was heard as no change.
PEN_FRICTION_RMS = 0.0013
PEN_CEILING = 0.06                                            # the loudest the chalk may get, about -24 dB
PEN_TAP_PEAK = 0.02                                           # the touch: the owner asked only the drag to be quieter                                         # the tap's peak: no louder than the scratch after it
PEN_TAP_S = 0.03                                              # the touch of the chalk on the board
PEN_RAMP_S = 0.12                                             # the hand's speed-up and slow-down at each end of a stroke
PEN_LINE_GAIN = 0.8                                           # a line, box, circle or arrow is a little softer than a letter
# The two chalk sounds the owner chose: the one heard on a pink line, and the same one pitched a little higher. A colour
# takes the next of them in the order the colours first appear; tone 1 is bright, lower darker (a one-pole low-pass).
PEN_STICKS = ({"recording": "chalkboard-writing", "pitch": 0.863, "tone": 0.742},
              {"recording": "chalkboard-writing", "pitch": 0.95, "tone": 0.742})
PEN_STROKE_PITCH = 0.03                                       # inside one stick a stroke changes pitch by +-3 %
PEN_STROKE_GAIN = 0.1                                         # and loudness by +-10 %
PEN_WOBBLE = 0.04                                             # a slow +-4 % in rate and loudness: a hand is never even
PEN_SPEED_EXPONENT = 0.6                                      # loudness follows the stroke's speed to this power
# The board is heard from across a room, never with the ear on it: the sharp highs go, as distance takes them, and a
# short room echo follows each stroke; the chalk keeps its loudness.
PEN_DISTANCE_LOW_PASS_HZ = 3200                               # above this the scratch is taken away
PEN_DISTANCE_HIGH_PASS_HZ = 120                               # below this there is nothing of the chalk, only rumble
PEN_ROOM_DECAY_S = 0.12                                       # the room's echo falls to a third this fast
PEN_ROOM_TAIL_S = 0.5                                         # and is gone after this
PEN_ROOM_WET = 0.35                                           # how much of the echo is heard beside the chalk itself


# --- the brush's sound (brush_photo) ---
# Made in code, from filtered noise, so it needs no recording and no licence: dry bristles on paper. Each stroke is two
# bands of noise, a low swish and a high rasp, that follow the hand's speed (the page reports it for every stroke, the same
# curve its drawing uses): slow at the stroke's start, quick in the middle, slower at its end. The rasp is crackled, as
# bristles lift and touch, and more so toward the end, where the paint runs dry. It lasts exactly as long as the stroke.
BRUSH_UNDER_VOICE_DB = -40                                    # the loudest moment of the brush's sound against the narration's peak (the owner, at -26: "The brush Sound is too high"; at -34: "still too high, it reduces to the half")
BRUSH_LIMIT_CREST = 2.0                                       # the sound's peaks are rounded off above this many times its average
BRUSH_LOW_BAND_HZ = (350, 1100)                              # the swish of the brush's body on the paper
BRUSH_HIGH_BAND_HZ = (2400, 7000)                             # the rasp of single bristles
BRUSH_BAND_EDGE_SHARE = 0.45                                  # a band never reaches past this share of the sample rate (the filter's limit)
BRUSH_LOW_SHARE = {"paint": 0.75, "circle": 0.45, "underline": 0.45, "note": 0.3}   # the share of the swish; a broad painting stroke is low, a word is light
BRUSH_SWISH_SPEED_EXPONENT = 0.7                              # the swish's loudness follows the hand's speed to this power
BRUSH_RASP_SPEED_EXPONENT = 1.3                               # the rasp follows it more steeply: a slow brush makes almost none
BRUSH_CRACKLE_HZ = 70                                         # the rate of the bristles lifting and touching
BRUSH_CRACKLE_DEPTH = 0.9                                     # how far the rasp swings, and the end of a stroke swings further
BRUSH_NOTE_WOBBLE_HZ = 7                                      # a hand writing a word moves in small quick turns
BRUSH_NOTE_WOBBLE = 0.35
BRUSH_TAP_S = 0.02                                            # the touch of the brush on the paper, at a stroke's start
BRUSH_TAP_GAIN = 0.6
BRUSH_FADE_IN_S = 0.01                                        # no click at a stroke's start or end
BRUSH_FADE_OUT_S = 0.025


def _find_effect_file(effect_id: str) -> Path:
    sound_list = json.loads(music_bed_service.INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    entry = next(sound for sound in sound_list if sound["id"] == effect_id and sound["kind"] in EFFECT_SOUND_KINDS)

    return music_bed_service.SOUND_DIR / entry["file"]


def _load_effect(effect_id: str,
                 rate: int) -> np.ndarray:
    """The effect decoded to mono at the narration's rate."""

    completed = subprocess.run(["ffmpeg", "-v", "error", "-i", str(_find_effect_file(effect_id)), "-ac", "1", "-ar",
                                str(rate), "-f", "f32le", "-"], capture_output=True, check=True)

    return np.frombuffer(completed.stdout, dtype=np.float32)


def list_sound_sets() -> list[dict]:
    """Give me the sets of sound effects a video may choose, as the Studio's menu lists them: [{id, title}]."""

    return [{"id": set_id, "title": sound_set["title"]} for set_id, sound_set in SOUND_SETS.items()]


def _find_verdict_tone_list(timeline: dict,
                            event: dict) -> list[str]:
    """Give me the tones ("good", "bad") a verdict event sounds, each once in the order it first appears: a lineup's
    `result` for the sides it names (every side when it names none), a game cabinet's `stamp` for the stamps it names;
    nothing for any other event."""

    data = timeline.get("data") if isinstance(timeline.get("data"), dict) else {}
    named = [str(target) for target in event.get("targets") or []]
    if timeline.get("template") in ("lineup", "versus") and event.get("action") == "result":
        tone_list = [str(side.get("result_kind") or VERDICT_TONE_DEFAULT) for side in data.get("sides") or []
                     if not named or side.get("id") in named]
    elif timeline.get("template") == "game_cabinet" and event.get("action") == "stamp":
        tone_list = [str(stamp.get("mood")) for stamp in data.get("stamps") or [] if stamp.get("id") in named]
    else:
        return []

    return [tone for index, tone in enumerate(tone_list) if tone in ("good", "bad") and tone not in tone_list[:index]]


def _find_cut_in_animations(timeline: dict,
                            actions_by_animation: dict[int, list[str]]) -> list[int]:
    """Give me the animations where a `brush_photo` scene's later photo is cut in: each photo after the first that has no `paint_in` in its animation (a painted-in photo has the brush's strokes for its arrival). Empty for every other scene."""

    if timeline.get("template") != "brush_photo":
        return []
    data = timeline.get("data")
    photo_list = (data.get("photos") if isinstance(data, dict) else None) or []

    return [photo["from_animation"] for photo in photo_list[1:] if "paint_in" not in actions_by_animation.get(photo["from_animation"], [])]


def _find_impact_list(timeline: dict) -> list[tuple[float, str]]:
    """Give me (second in the scene, effect id) for every sound of a fight's blows, none past the next blow's word."""

    if timeline.get("template") != "duel_fight":
        return []
    move_by_id = {move["id"]: move for move in (timeline.get("data") or {}).get("moves", [])}
    strike_list = sorted((float(event.get("start") or 0.0), str(event["targets"][0])) for event in timeline.get("events", [])
                         if event.get("action") == "strike")
    end_list = [start for start, _ in strike_list[1:]] + [float("inf")]
    impact_list = []
    for (start, move_id), end in zip(strike_list, end_list):
        impact_list.extend((start + float(sound["at"]), IMPACT_EFFECTS[sound["sound"]])
                           for sound in move_by_id[move_id].get("sounds", []) if start + float(sound["at"]) < end)

    return impact_list


def build_effect_plan(scene_list: list[dict],
                      sound_set: str = DEFAULT_SOUND_SET) -> list[tuple[float, str]]:
    """Give me (time in the video, effect id) for every animation that shows a moment worth a sound: each scene's arrival,
    then per later animation its first action that has an effect, in the effects of `sound_set` (an id of SOUND_SETS),
    and each verdict (a lineup's result, a game cabinet's stamp) as its set's bright effect for good and low one for bad.
    An arrival or verdict effect starts EFFECT_LEAD_SECONDS before the word or stamp it marks, never before the scene
    starts. A moment the set leaves quiet (NO_EFFECT) is not in the plan. `scene_list` holds each scene's start in the
    video and its timeline."""

    if sound_set not in SOUND_SETS:
        raise ValueError(f"no set of sound effects called {sound_set!r}; the sets are {', '.join(SOUND_SETS)}")
    arrival_effect = SOUND_SETS[sound_set]["arrival"]
    action_effects = SOUND_SETS[sound_set]["actions"]
    verdict_effects = SOUND_SETS[sound_set]["verdict"]
    highlight_effect = action_effects.get("highlight", NO_EFFECT)   # the effect a video hears at most MAX_HIGHLIGHT_DINGS times
    planned, dings = [], 0
    for scene in scene_list:
        timeline = scene["timeline"]
        if timeline.get("template") in NO_EFFECT_TEMPLATES:
            continue
        if sound_set != SILENT_SOUND_SET:                     # a fight's hits are part of what is seen, in every other set
            planned.extend((scene["start"] + second, effect) for second, effect in _find_impact_list(timeline=timeline))
        # a verdict sounds on its own, besides the animation's one effect, and is no highlight
        for event in timeline.get("events", []):
            for position, tone in enumerate(_find_verdict_tone_list(timeline=timeline, event=event)):
                verdict_time = scene["start"] + float(event.get("start") or 0.0) + position * VERDICT_GAP_SECONDS
                planned.append((max(scene["start"], verdict_time - EFFECT_LEAD_SECONDS), verdict_effects[tone]))
        start_by_animation = {animation["index"]: animation["start"] for animation in timeline.get("animations", [])}
        actions_by_animation: dict[int, list[str]] = {}
        for event in timeline.get("events", []):
            actions_by_animation.setdefault(int(event.get("animation", 1)), []).append(str(event.get("action")))
        for move in (timeline.get("data") or {}).get("moves", []) if isinstance(timeline.get("data"), dict) else []:
            actions_by_animation.setdefault(int(move.get("animation", 1)), []).append(str(move.get("kind") or "move"))
        cut_in_animation_list = _find_cut_in_animations(timeline=timeline, actions_by_animation=actions_by_animation)
        for animation_index in sorted(start_by_animation):
            time = scene["start"] + start_by_animation[animation_index]
            if animation_index in cut_in_animation_list:
                planned.append((max(scene["start"], time - EFFECT_LEAD_SECONDS), arrival_effect))
                continue
            if animation_index == min(start_by_animation):
                # a photo painted in by the brush has the brush's sound for its arrival, not the set's effect as well
                is_painted_in = timeline.get("template") == "brush_photo" and "paint_in" in actions_by_animation.get(animation_index, [])
                if not is_painted_in:
                    planned.append((max(scene["start"], time - EFFECT_LEAD_SECONDS), arrival_effect))
                continue
            effect = next((action_effects[action] for action in actions_by_animation.get(animation_index, [])
                           if action in action_effects), None)
            if effect == highlight_effect:
                if dings >= MAX_HIGHLIGHT_DINGS:
                    continue
                dings += 1
            if effect:
                planned.append((time, effect))

    return [(time, effect) for time, effect in planned if effect != NO_EFFECT]


def read_pen_strokes(scene_dir: Path) -> list[dict]:
    """Give me the pen strokes a scene wrote live, from its layout report: [{begin, end, kind, colour, ...}] in the
    scene's seconds, empty for every scene whose page writes none."""

    report_file = scene_dir / "layout-report.json"
    if not report_file.is_file():
        return []

    return json_store_utils.read_json(report_file).get("penStrokes") or []


def build_pen_plan(scene_list: list[dict]) -> list[tuple[float, float, str, str, list[float] | None]]:
    """Give me (pen-down time, pen-up time, kind, chalk colour, speed profile) in the video for every stroke a scene
    wrote live. The profile is the page's measure of the hand along the stroke (24 moments, 1 at its fastest: slow in
    curves), None when the page gave none. `scene_list` holds each scene's start in the video and its `penStrokes`. A
    scene's prepared parts are not in the list: they make no sound."""

    return [(scene["start"] + stroke["begin"], scene["start"] + stroke["end"], stroke["kind"],
             str(stroke.get("colour") or "white"), stroke.get("profile"))
            for scene in scene_list for stroke in scene.get("penStrokes") or []]


def _read_recording(recording_id: str,
                    rate: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A recording's samples, its loudness per frame and the frames where the chalk touches the board."""

    samples = _load_effect(effect_id=recording_id, rate=rate)
    frame = int(PEN_FRAME_S * rate)
    frames = samples[: len(samples) // frame * frame].reshape(-1, frame)
    rms = np.sqrt((frames ** 2).mean(axis=1))
    loud_level = np.percentile(rms, 95)
    touches = np.array([index for index in range(2, len(rms) - 3)
                        if rms[index] > 4 * rms[index - 2] and rms[index] > 0.5 * loud_level], dtype=int)

    return samples, rms, touches


def _build_steady_scratch(recording: tuple[np.ndarray, np.ndarray, np.ndarray],
                          rate: int,
                          length: int,
                          rng: random.Random) -> np.ndarray:
    """`length` samples of one unbroken scratch: grains cut from the moments the recorded chalk is loudest, each at the
    same level, laid densely over each other, the whole at PEN_FRICTION_RMS."""

    samples, rms, _ = recording
    frame, grain, hop = int(PEN_FRAME_S * rate), int(PEN_GRAIN_S * rate), int(PEN_GRAIN_HOP_S * rate)
    loudest = np.flatnonzero(rms > np.percentile(rms, 100 * (1 - PEN_LOUDEST_SHARE)))
    window = np.hanning(grain).astype(np.float32)
    scratch = np.zeros(length + grain, dtype=np.float32)
    for at in range(0, length, hop):
        start = int(loudest[rng.randrange(len(loudest))]) * frame + rng.randint(0, frame)
        piece = samples[start: start + grain]
        if len(piece) < grain:
            continue
        scratch[at: at + grain] += piece / max(1e-6, float(np.sqrt((piece ** 2).mean()))) * window
    body = scratch[grain: length - grain] if length > 3 * grain else scratch
    scratch = scratch[:length] * (PEN_FRICTION_RMS / max(1e-6, float(np.sqrt((body ** 2).mean()))))

    return scratch


def _build_stroke_sound(stick: dict,
                        rate: int,
                        seconds: float,
                        kind: str,
                        rng: random.Random,
                        profile: list[float] | None = None) -> np.ndarray:
    """The sound of one pen stroke: a short tap taken from a real touch of the chalk, then the steady scratch, its
    loudness and pitch following the pen's speed (zero at the pen-down, steady, zero at the pen-up). The stroke changes
    its stick's pitch and loudness only a little."""

    gain = (1.0 if kind == "word" else PEN_LINE_GAIN) * rng.uniform(1 - PEN_STROKE_GAIN, 1 + PEN_STROKE_GAIN)
    pitch = stick["pitch"] * rng.uniform(1 - PEN_STROKE_PITCH, 1 + PEN_STROKE_PITCH)
    wobble_cycles, wobble_phase = rng.uniform(1.5, 4.0), rng.uniform(0, 2 * np.pi)
    samples, _, touches = stick["recording"]
    frame = int(PEN_FRAME_S * rate)

    # 1. the tap
    tap_start = int(touches[rng.randrange(len(touches))]) * frame if len(touches) else 0
    tap = samples[tap_start: tap_start + int(PEN_TAP_S * rate)].copy()
    tap *= np.exp(-np.linspace(0, 6, len(tap), dtype=np.float32))
    tap *= PEN_TAP_PEAK / max(1e-6, float(np.abs(tap).max()))

    # 2. the scratch, read faster where the hand is faster, louder there too
    length = max(int(seconds * rate), 1)
    progress = np.linspace(0, 1, length, dtype=np.float32)
    ramp = min(1 / 3, PEN_RAMP_S * rate / length)
    speed = np.clip(np.minimum(progress / ramp, (1 - progress) / ramp), 0, 1)
    if profile:                                               # the page's own measure of the hand: slow in curves
        speed = speed * np.interp(progress, np.linspace(0, 1, len(profile)), profile).astype(np.float32)
    wobble = 1 + PEN_WOBBLE * np.sin(2 * np.pi * progress * wobble_cycles + wobble_phase)
    read_at = np.cumsum(pitch * (0.8 + 0.4 * speed) * wobble)
    source = _build_steady_scratch(recording=stick["recording"], rate=rate, length=int(read_at[-1]) + 2, rng=rng)
    scratch = np.interp(read_at, np.arange(len(source)), source).astype(np.float32)
    scratch = scratch * np.power(speed, PEN_SPEED_EXPONENT) * wobble
    tone = stick["tone"]
    if tone < 0.99:
        scratch = scipy.signal.lfilter([tone], [1.0, -(1.0 - tone)], scratch).astype(np.float32)
        scratch = scratch / max(0.3, tone ** 0.5)             # the darker scratch keeps about the same loudness
    sound = scratch.copy()
    sound[: len(tap)] += tap[: len(sound)]

    return (sound * gain).astype(np.float32)


def _apply_room_distance(chalk: np.ndarray,
                         rate: int) -> np.ndarray:
    """The chalk as heard from across a room: its sharp highs and its rumble taken away, a short room echo added, at
    the loudness it had."""

    if not np.any(chalk):
        return chalk
    before = float(np.sqrt(np.mean(chalk ** 2)))
    band = scipy.signal.butter(2, [PEN_DISTANCE_HIGH_PASS_HZ, PEN_DISTANCE_LOW_PASS_HZ], btype="bandpass", fs=rate,
                               output="sos")
    dry = scipy.signal.sosfilt(band, chalk).astype(np.float32)
    tail = np.arange(int(PEN_ROOM_TAIL_S * rate), dtype=np.float32) / rate
    room = np.random.default_rng(0).standard_normal(len(tail)).astype(np.float32) * np.exp(-tail / PEN_ROOM_DECAY_S)
    room = scipy.signal.sosfilt(band, room).astype(np.float32)
    room /= float(np.sqrt(np.sum(room ** 2))) or 1.0
    wet = scipy.signal.fftconvolve(dry, room)[: len(dry)].astype(np.float32)
    heard = dry + PEN_ROOM_WET * wet
    heard[: int(np.argmax(chalk != 0))] = 0.0                  # the echo's arithmetic leaves no trace before the first sound
    after = float(np.sqrt(np.mean(heard ** 2))) or 1.0
    return (heard * (before / after)).astype(np.float32)


def add_pen_sounds(narration: np.ndarray,
                   rate: int,
                   strokes: list[tuple],
                   seed: str) -> np.ndarray:
    """Give me the narration with the chalk of every planned pen stroke added at its pen-down. Between strokes and
    before the first there is silence. A colour keeps one of the two PEN_STICKS sounds for the whole video, the first
    colour the first sound, the next colour the second, and so on in turn. `seed` is the video's: the grains and taps
    come from it, so one video sounds the same on every render."""

    if not strokes:
        return narration
    rng = random.Random(f"pen-sound:{seed}")
    recordings = {recording_id: _read_recording(recording_id=recording_id, rate=rate) for recording_id in PEN_RECORDINGS}
    sticks: dict[str, dict] = {}
    chalk = np.zeros(len(narration), dtype=np.float32)
    for stroke in strokes:
        begin, end, kind, colour = stroke[:4]
        profile = stroke[4] if len(stroke) > 4 else None   # the hand's speed along the stroke, when the page measured it
        if colour not in sticks:
            chosen = PEN_STICKS[len(sticks) % len(PEN_STICKS)]
            sticks[colour] = {"recording": recordings[chosen["recording"]], "pitch": chosen["pitch"],
                              "tone": chosen["tone"]}
        sound = _build_stroke_sound(stick=sticks[colour], rate=rate, seconds=end - begin, kind=kind, rng=rng,
                                    profile=profile)
        first = int(round(begin * rate))
        last = min(len(chalk), first + len(sound))
        if first < last:
            chalk[first:last] += sound[:last - first]
    chalk = _apply_room_distance(chalk=chalk, rate=rate)
    chalk = (PEN_CEILING * np.tanh(chalk / PEN_CEILING)).astype(np.float32)     # a soft limit: no click stands out

    return narration.astype(np.float32) + chalk


def read_brush_strokes(scene_dir: Path) -> list[dict]:
    """Give me the brush strokes a scene drew, from its layout report: [{begin, end, kind, profile}] in the scene's seconds,
    empty for every scene whose page draws none."""

    report_file = scene_dir / "layout-report.json"
    if not report_file.is_file():
        return []

    return json_store_utils.read_json(report_file).get("brushStrokes") or []


def build_brush_plan(scene_list: list[dict]) -> list[tuple[float, float, str, list[float] | None]]:
    """Give me (start, end, kind, speed profile) in the video for every brush stroke a scene drew. `scene_list` holds each
    scene's start in the video and its `brushStrokes` (see `read_brush_strokes`)."""

    return [(scene["start"] + stroke["begin"], scene["start"] + stroke["end"], str(stroke["kind"]), stroke.get("profile"))
            for scene in scene_list for stroke in scene.get("brushStrokes") or []]


def _smooth_noise(rng: np.random.Generator,
                  length: int,
                  rate: int,
                  cut_hz: float) -> np.ndarray:
    """`length` samples of slow random values with a mean of 0 and a spread of 1: noise with everything above `cut_hz` taken away."""

    noise = rng.standard_normal(length + int(rate / cut_hz)).astype(np.float32)
    slow = scipy.signal.sosfilt(scipy.signal.butter(2, cut_hz, btype="lowpass", fs=rate, output="sos"), noise).astype(np.float32)[int(rate / cut_hz):]

    return slow / (float(np.std(slow)) or 1.0)


def _filter_noise(rng: np.random.Generator,
                  length: int,
                  rate: int,
                  band_hz: tuple[float, float]) -> np.ndarray:
    """`length` samples of noise inside `band_hz` (its top kept under BRUSH_BAND_EDGE_SHARE of the rate), at a level of 1."""

    top = min(band_hz[1], BRUSH_BAND_EDGE_SHARE * rate)
    low = min(band_hz[0], top / 2)
    band = scipy.signal.butter(2, [low, top], btype="bandpass", fs=rate, output="sos")
    noise = scipy.signal.sosfilt(band, rng.standard_normal(length + rate // 10).astype(np.float32))[rate // 10:].astype(np.float32)

    return noise / (float(np.std(noise)) or 1.0)


def _build_brush_stroke_sound(rate: int,
                              seconds: float,
                              kind: str,
                              profile: list[float] | None,
                              rng: np.random.Generator) -> np.ndarray:
    """The sound of one brush stroke, `seconds` long to the sample: a swish and a rasp of noise that follow the hand's speed
    (`profile`, 1 at its fastest; a plain rise and fall when the page gave none), the rasp crackling more toward the stroke's
    end, and a soft touch at its start."""

    length = max(int(round(seconds * rate)), 1)
    progress = np.linspace(0, 1, length, dtype=np.float32)
    if profile:
        speed = np.interp(progress, np.linspace(0, 1, len(profile)), profile).astype(np.float32)
    else:
        speed = (0.3 + 0.7 * np.sin(np.pi * progress)).astype(np.float32)
    if kind == "note":                                        # a word is written in small quick turns of the hand
        wobble_phase = float(rng.uniform(0, 2 * np.pi))
        speed = speed * (1 + BRUSH_NOTE_WOBBLE * np.sin(2 * np.pi * BRUSH_NOTE_WOBBLE_HZ * progress * seconds + wobble_phase)).astype(np.float32)
    # the bristles lift and touch: the rasp dips at random, and the paint running dry deepens the dips toward the end
    crackle = np.clip(1 + BRUSH_CRACKLE_DEPTH * (0.4 + progress ** 1.5) * _smooth_noise(rng=rng, length=length, rate=rate, cut_hz=BRUSH_CRACKLE_HZ) * 0.5, 0.0, 2.0)
    low_share = BRUSH_LOW_SHARE.get(kind, 0.45)
    swish = _filter_noise(rng=rng, length=length, rate=rate, band_hz=BRUSH_LOW_BAND_HZ) * np.power(np.clip(speed, 0, None), BRUSH_SWISH_SPEED_EXPONENT)
    rasp = _filter_noise(rng=rng, length=length, rate=rate, band_hz=BRUSH_HIGH_BAND_HZ) * np.power(np.clip(speed, 0, None), BRUSH_RASP_SPEED_EXPONENT) * crackle
    sound = low_share * swish + (1 - low_share) * rasp
    touch = _filter_noise(rng=rng, length=int(BRUSH_TAP_S * rate), rate=rate, band_hz=(800, 3000))
    touch = touch * np.exp(-np.linspace(0, 5, len(touch), dtype=np.float32)) * BRUSH_TAP_GAIN
    sound[:len(touch)] += touch[:len(sound)]
    fade_in, fade_out = min(int(BRUSH_FADE_IN_S * rate), length), min(int(BRUSH_FADE_OUT_S * rate), length)
    sound[:fade_in] *= np.linspace(0, 1, fade_in, dtype=np.float32)
    sound[length - fade_out:] *= np.linspace(1, 0, fade_out, dtype=np.float32)

    return sound.astype(np.float32)


def add_brush_sounds(narration: np.ndarray,
                     rate: int,
                     strokes: list[tuple],
                     seed: str) -> np.ndarray:
    """Give me the narration with the brush's sound added for every planned stroke, from its start to its end exactly and
    nowhere else; the loudest moment of all the strokes is BRUSH_UNDER_VOICE_DB under the narration's peak. `strokes` is
    (start, end, kind, speed profile) in seconds, as `build_brush_plan` gives it. `seed` is the video's: the same video
    sounds the same on every render."""

    if not strokes:
        return narration
    rng = np.random.default_rng(zlib.crc32(f"brush-sound:{seed}".encode("utf-8")))
    brush = np.zeros(len(narration), dtype=np.float32)
    for begin, end, kind, profile in strokes:
        sound = _build_brush_stroke_sound(rate=rate, seconds=end - begin, kind=kind, profile=profile, rng=rng)
        first = int(round(begin * rate))
        last = min(len(brush), first + len(sound))
        if first < last:
            brush[first:last] += sound[:last - first]
    # a soft limit at BRUSH_LIMIT_CREST times the sound's average over the strokes: noise has sharp single peaks, and the
    # loudest of them would otherwise set the level the whole sound is laid at, leaving the rest too faint to hear
    sounding = brush[brush != 0]
    if len(sounding):
        limit = BRUSH_LIMIT_CREST * float(np.sqrt(np.mean(sounding ** 2)))
        brush = (limit * np.tanh(brush / limit)).astype(np.float32)
    brush_peak = float(np.max(np.abs(brush))) or 1.0
    voice_peak = float(np.max(np.abs(narration))) or 1.0
    brush *= voice_peak * 10 ** (BRUSH_UNDER_VOICE_DB / 20) / brush_peak

    return narration.astype(np.float32) + brush


def add_effects(narration: np.ndarray,
                rate: int,
                planned: list[tuple[float, str]]) -> np.ndarray:
    """Give me the narration with each planned effect added at its time, its peak EFFECT_UNDER_VOICE_DB under the
    narration's peak."""

    mixed = narration.astype(np.float32).copy()
    voice_peak = float(np.max(np.abs(narration))) or 1.0
    effect_cache: dict[str, np.ndarray] = {}
    for time, effect_id in planned:
        if effect_id not in effect_cache:
            effect = _load_effect(effect_id=effect_id, rate=rate)
            effect_peak = float(np.max(np.abs(effect))) or 1.0
            effect_cache[effect_id] = effect * (voice_peak * 10 ** (EFFECT_UNDER_VOICE_DB / 20) / effect_peak)
        effect = effect_cache[effect_id]
        first = int(round(time * rate))
        last = min(len(mixed), first + len(effect))
        if first < last:
            mixed[first:last] += effect[:last - first]

    return mixed
