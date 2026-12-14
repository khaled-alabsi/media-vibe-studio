"""Lay one music track from the sound library under a video's narration: looped to the video's length, quiet under the
voice and quieter still while a word is spoken, faded in and out."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

import config
from models.bar_loop_spec import BarLoopSpec
from models.music_mix_request import MusicMixRequest
from services import music_tempo_service

SOUND_DIR = config.PLAYBOOK_ROOT / "assets" / "sound"         # the library: music/, effects/ and index.json
INDEX_FILE = SOUND_DIR / "index.json"
MUSIC_UNDER_SPEECH_DB = -22                                    # the music's level against the narration
DUCK_THRESHOLD = 0.02                                          # narration louder than this pushes the music further down
DUCK_RATIO = 6                                                 # about 8 dB more while a word is spoken
SETTLE_AFTER_S = 6                                             # a settling track plays at its opening level this long
SETTLE_FADE_S = 8                                              # then fades down over this many seconds
FADE_IN_S = 2.0
FADE_OUT_S = 8.0                                               # the owner's choice: the music of every video fades out slowly
FADE_OUT_CURVE = "qsin"                                        # goes down slowly at first, so the music is still heard while the last picture is held
QUIET_FADE_S = 0.5                                             # the music fades out this long before a quiet window and back in this long after it
# a scene that asks for the music up in its pauses (`music_in_pauses` `up`): where nobody speaks the music rises from the bed's level
# (MUSIC_UNDER_SPEECH_DB, 22 dB under the voice) to 10 dB under it, loud enough to be heard as the scene's music and low enough that the
# next word, which comes in over the fade down, stays clear
PAUSE_MUSIC_DB = -10
PAUSE_FADE_S = 0.4                                             # the music rises over this long after a word and falls over this long before the next
MIN_PAUSE_S = 0.6                                              # a pause shorter than this keeps the bed's level: a rise and a fall in it would pump
RECORDING_TAIL_S = 3.0                                         # narration_service.RECORDING_TAIL_S: a real person's voice goes on this long after its chosen words
FFMPEG_TIMEOUT_S = 600


class MusicTrackUnknown(ValueError):
    """The music setting names a track the library does not hold; the message lists the ones it does."""


# Sound treatments of the narration, by id: a title for the page and the FFmpeg filters that make it. "cyberpunk" is a thin,
# slightly metallic voice with a short chorus, a grit of lost bits and a small echo, like a voice over a city's loudspeakers.
VOICE_EFFECTS = {
    "neon-radio": {"title": "Neon radio: narrow band, lost bits, light chorus",
                   "filters": ("highpass=f=500,lowpass=f=3800,acrusher=bits=8:mode=lin:aa=1:mix=0.6,"
                               "chorus=0.5:0.9:30:0.3:0.3:2,volume=1.6")},
    # the owner's chosen "5-telephone" sound: a narrow phone band, compressed, at -16 LUFS; the loudness step works at a high
    # rate, so the voice is brought back to 24 kHz
    "telephone": {"title": "Telephone: narrow phone band, compressed",
                  "filters": ("highpass=f=400,lowpass=f=3400,acompressor=threshold=-18dB:ratio=6,loudnorm=I=-16,"
                              "aresample=24000")},
    "hacker-terminal": {"title": "Hacker terminal: hard robot flutter, dry",
                        "filters": ("highpass=f=200,lowpass=f=6000,tremolo=f=120:d=0.55,"
                                    "acrusher=bits=9:mode=log:aa=0:mix=0.4,volume=1.3")},
    "android": {"title": "Android: lower, robot ring, small echo",
                "filters": ("aresample=24000,asetrate=22080,aresample=24000,atempo=1.0870,tremolo=f=75:d=0.45,highpass=f=120,lowpass=f=6500,"
                            "aecho=0.8:0.6:25|60:0.35|0.2,volume=1.2")},
    "cyberpunk": {"title": "Cyberpunk: metallic, gritty, with a short echo",
                  "filters": ("highpass=f=160,lowpass=f=7200,tremolo=f=38:d=0.16,"
                              "chorus=0.6:0.9:42|58:0.4|0.3:0.25|0.4:2|1.3,"
                              "acrusher=bits=11:mode=log:aa=1:mix=0.35,aecho=0.8:0.55:38|90:0.3|0.2,volume=1.15")},
    # the four the owner kept from the thirteen he heard; each ends at -16 LUFS at 24 kHz like "telephone"
    "announcer": {"title": "Announcer: warm, full, lightly compressed",
                  "filters": ("highpass=f=110,lowpass=f=9000,equalizer=f=180:width_type=o:width=1.5:g=5,"
                              "acompressor=threshold=-20dB:ratio=4,aecho=0.7:0.4:55:0.15,loudnorm=I=-16:TP=-1.5,aresample=24000")},
    "megaphone": {"title": "Megaphone: narrow, loud, a short slap echo",
                  "filters": ("highpass=f=700,lowpass=f=3200,acompressor=threshold=-25dB:ratio=10,aecho=0.6:0.4:40:0.3,"
                              "volume=1.8,loudnorm=I=-16:TP=-1.5,aresample=24000")},
    "old-tape": {"title": "Old tape: dull, wobbling, a little worn",
                 "filters": ("highpass=f=150,lowpass=f=4500,tremolo=f=5:d=0.2,acrusher=bits=12:mode=log:mix=0.4,volume=1.3,"
                             "loudnorm=I=-16:TP=-1.5,aresample=24000")},
    # a polish, not a character: the one the owner chose for his own voice from four made to "make the voice more pleasant to
    # hear" (hiss taken out, S sounds softened, even loudness, crisp and present, a tiny studio room)
    "broadcast": {"title": "Broadcast: clean, even, crisp, a tiny studio room",
                  "filters": ("highpass=f=90,afftdn=nf=-25,deesser=i=0.5,equalizer=f=120:width_type=o:width=1:g=2,"
                              "equalizer=f=350:width_type=o:width=1:g=-3,equalizer=f=3500:width_type=o:width=1.2:g=3,"
                              "equalizer=f=11000:width_type=o:width=1:g=2,acompressor=threshold=-24dB:ratio=4:attack=5:release=120:makeup=2,"
                              "aecho=0.8:0.85:25|40:0.06|0.04,loudnorm=I=-16:TP=-1.5,aresample=24000")},
    "radio-drama": {"title": "Radio drama: a studio mic of the 1950s, a touch of room",
                    "filters": ("highpass=f=300,lowpass=f=5000,aecho=0.5:0.3:20:0.2,acompressor=threshold=-20dB:ratio=3,volume=1.3,"
                                "loudnorm=I=-16:TP=-1.5,aresample=24000")},
}


class VoiceEffectUnknown(ValueError):
    """The effect setting names a treatment this program does not know; the message lists the ones it does."""


def list_voice_effects() -> list[dict]:
    """Give me the voice treatments as {id, title}, for the page's choice."""

    return [{"id": effect_id, "title": effect["title"]} for effect_id, effect in VOICE_EFFECTS.items()]


def find_voice_filters(effect_id: str) -> str:
    """Give me the FFmpeg filters of the voice treatment `effect_id`, or say which ids exist."""

    if effect_id not in VOICE_EFFECTS:
        raise VoiceEffectUnknown(f"no voice effect {effect_id!r}; its effects: {', '.join(sorted(VOICE_EFFECTS))}")

    return VOICE_EFFECTS[effect_id]["filters"]


def apply_voice_effect(narration_file: Path,
                       effect_id: str,
                       output_file: Path) -> Path:
    """Give me the narration with the voice treatment `effect_id` on it, written to `output_file`."""

    completed = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(narration_file), "-af",
                                find_voice_filters(effect_id), str(output_file)], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=FFMPEG_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg could not put the voice effect on the narration: {completed.stderr.strip()[:600]}")

    return output_file


def find_music_track(track_id: str) -> Path:
    """Give me the file of the library's music track `track_id`, or say which ids exist."""

    sound_list = json.loads(INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    music_by_id = {sound["id"]: sound for sound in sound_list if sound["kind"] == "music"}
    if track_id not in music_by_id:
        raise MusicTrackUnknown(f"no music track {track_id!r} in the sound library; its tracks: "
                                f"{', '.join(sorted(music_by_id))}")

    return SOUND_DIR / music_by_id[track_id]["file"]


def find_music_level(track_id: str) -> float:
    """Give me how many dB the library's track `track_id` sits below the voice: its own `under_speech_db` when the index
    gives one (an 8-bit tune is meant to be heard), else MUSIC_UNDER_SPEECH_DB."""

    sound_list = json.loads(INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    entry = next((sound for sound in sound_list if sound["id"] == track_id), {})
    return float(entry.get("under_speech_db", MUSIC_UNDER_SPEECH_DB))


def find_music_settle(track_id: str) -> float:
    """Give me how many dB further down the track `track_id` settles after its opening (the index's `settle_db`, a
    negative number), or 0 for a track that keeps one level."""

    sound_list = json.loads(INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    entry = next((sound for sound in sound_list if sound["id"] == track_id), {})
    return float(entry.get("settle_db", 0.0))


def find_music_settle_seconds(track_id: str) -> float:
    """Give me over how many seconds the track `track_id` fades down to its settled level (the index's `settle_fade_s`),
    or SETTLE_FADE_S for a track that gives none."""

    sound_list = json.loads(INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    entry = next((sound for sound in sound_list if sound["id"] == track_id), {})
    return float(entry.get("settle_fade_s", SETTLE_FADE_S))


def find_music_bar_loop(track_id: str) -> BarLoopSpec | None:
    """Give me where the library's track `track_id` repeats on a bar line, from the `bar_seconds` its index entry holds
    (`scripts/tag_music_tempo.py` writes them), or None for a track that has none: it then repeats from its very end to
    its very start."""

    sound_list = json.loads(INDEX_FILE.read_text(encoding="utf-8"))["sounds"]
    entry = next((sound for sound in sound_list if sound["id"] == track_id), {})
    if not entry.get("bar_seconds"):
        return None

    return music_tempo_service.calculate_bar_loop(bar_seconds=entry["bar_seconds"], track_seconds=float(entry["seconds"]))


def build_bar_loop_graph(bar_loop: BarLoopSpec,
                         seconds: float) -> str:
    """Give me the FFmpeg filter graph that turns input 1, the track, into the stream `[looped]` of at least `seconds`:
    the track plays once from its start up to the loop's end, then the loop's bars repeat, each repeat starting on the
    bar line where the one before ends. Each repeat is played the crossfade's length past its end, and the next one
    fades in under that stretch, so the join is a bar line and not a cut."""

    fade = bar_loop.crossfade_seconds
    loop_seconds = bar_loop.end_seconds - bar_loop.start_seconds
    repeat_count = 1 + max(1, math.ceil((seconds - bar_loop.end_seconds - fade) / loop_seconds))
    end_second = bar_loop.end_seconds + fade
    copy_names = [f"[copy{number}]" for number in range(repeat_count)]
    source_names = "".join(f"[source{number}]" for number in range(repeat_count))
    steps = [f"[1:a]aformat=sample_fmts=fltp:channel_layouts=mono,asplit={repeat_count}{source_names}",
             f"[source0]atrim=start=0:end={end_second:.3f},asetpts=PTS-STARTPTS{copy_names[0]}"]
    for number in range(1, repeat_count):
        steps.append(f"[source{number}]atrim=start={bar_loop.start_seconds:.3f}:end={end_second:.3f},"
                     f"asetpts=PTS-STARTPTS{copy_names[number]}")
    joined = copy_names[0]
    for number in range(1, repeat_count):
        is_last = number == repeat_count - 1
        output_name = "[looped]" if is_last else f"[joined{number}]"
        steps.append(f"{joined}{copy_names[number]}acrossfade=d={fade}:c1=qsin:c2=qsin{output_name}")
        joined = output_name

    return ";".join(steps)


def _format_second(second: float) -> str:
    """Give me `second` as the shortest decimal FFmpeg's expressions read (9.5, 20), to the millisecond."""

    return f"{second:.3f}".rstrip("0").rstrip(".")


def _build_offset_text(second: float) -> str:
    """Give me `t` minus `second` as the expression `(t-9.5)`; a negative second is written `(t+0.5)`."""

    return f"(t+{_format_second(-second)})" if second < 0 else f"(t-{_format_second(second)})"


def build_quiet_filter(window_list: tuple[tuple[float, float], ...]) -> str:
    """Give me the FFmpeg filter that turns the music off in each window: it fades out over QUIET_FADE_S ending where the
    window starts, is silent inside it, and fades back in over QUIET_FADE_S from where the window ends. It ends in a
    comma so it sits in the music's chain; no window gives an empty text."""

    if not window_list:
        return ""
    fade = _format_second(QUIET_FADE_S)
    factor_list = [f"(1-clip({_build_offset_text(start - QUIET_FADE_S)}/{fade},0,1)*(1-clip({_build_offset_text(end)}/{fade},0,1)))"
                   for start, end in window_list]

    return f"volume='{'*'.join(factor_list)}':eval=frame,"


def find_pause_window_list(scene_list: list[dict]) -> tuple[tuple[float, float], ...]:
    """Give me the seconds of the video where nobody speaks, in the scenes that ask for the music up in their pauses: a scene's
    lead-in before its first word, the gaps between its sentences and its tail after the last word, each at least MIN_PAUSE_S
    long. `scene_list` holds each scene's `start` and `seconds` in the video, `isMusicUp`, and `animations`, its spoken timing
    (each with `text`, `speechStart`, `speechEnd`, `isRecording`, in the scene's seconds); a real person's voice is taken to go on
    RECORDING_TAIL_S after its chosen words."""

    window_list: list[tuple[float, float]] = []
    for scene in scene_list:
        if not scene["isMusicUp"]:
            continue
        speech_list = []
        for animation in scene["animations"]:
            if not str(animation.get("text") or "").strip():
                continue                                       # a silent animation: its span is the whole animation, no word in it
            tail = RECORDING_TAIL_S if animation.get("isRecording") else 0.0
            speech_list.append((animation.get("speechStart", animation["start"]),
                                animation.get("speechEnd", animation["end"]) + tail))
        speech_list.sort()
        scene_end = (scene["seconds"], scene["seconds"])             # the tail after the last word ends with the scene
        quiet_from = 0.0
        for speech_start, speech_end in [*speech_list, scene_end]:
            quiet_to = min(speech_start, scene["seconds"])
            if quiet_to - quiet_from >= MIN_PAUSE_S:
                window_list.append((scene["start"] + quiet_from, scene["start"] + quiet_to))
            quiet_from = max(quiet_from, speech_end)

    return tuple(window_list)


def build_pause_filter(window_list: tuple[tuple[float, float], ...],
                       gain_db: float) -> str:
    """Give me the FFmpeg filter that raises the music by `gain_db` in each window where nobody speaks: it rises over
    PAUSE_FADE_S from the window's start and falls over PAUSE_FADE_S to its end, so it is back at the bed's level when the next
    word starts (a window shorter than two fades rises half way and falls). It ends in a comma so it sits in the music's chain;
    no window, or no gain, gives an empty text."""

    if not window_list or gain_db <= 0:
        return ""
    rise = math.floor((10 ** (gain_db / 20) - 1) * 10000) / 10000      # rounded down, so the music never passes PAUSE_MUSIC_DB
    rise_list = []
    for start, end in window_list:
        fade = _format_second(min(PAUSE_FADE_S, (end - start) / 2))
        rise_list.append(f"clip({_build_offset_text(start)}/{fade},0,1)*clip(({_format_second(end)}-t)/{fade},0,1)")

    return f"volume='1+{rise:.4f}*({'+'.join(rise_list)})':eval=frame,"


def build_music_mix_command(request: MusicMixRequest) -> list[str]:
    """Give me the FFmpeg command that lays the track under the narration for the request's seconds; see
    `build_music_bed`. A `bar_loop` that the video is long enough to need makes the track repeat on its bar lines
    (`build_bar_loop_graph`); without one, or for a video shorter than the track's first pass, the track is simply read
    round and round."""

    seconds, bar_loop = request.seconds, request.bar_loop
    level_db = MUSIC_UNDER_SPEECH_DB if request.level_db is None else request.level_db
    settle_seconds = SETTLE_FADE_S if request.settle_seconds is None else request.settle_seconds
    voice_filters = f"{find_voice_filters(request.voice_effect)}," if request.voice_effect else ""
    fade_out_start = max(0.0, seconds - FADE_OUT_S)
    settle_gain = 10 ** (request.settle_db / 20)
    settle_filter = ("" if not request.settle_db else
                     f"volume='if(lt(t,{SETTLE_AFTER_S}),1,if(lt(t,{SETTLE_AFTER_S + settle_seconds}),"
                     f"1-(1-{settle_gain:.4f})*(t-{SETTLE_AFTER_S})/{settle_seconds},{settle_gain:.4f}))':eval=frame,")
    is_repeating_on_bars = bar_loop is not None and seconds > bar_loop.end_seconds + bar_loop.crossfade_seconds
    music_source = (f"{build_bar_loop_graph(bar_loop=bar_loop, seconds=seconds)};[looped]" if is_repeating_on_bars
                    else "[1:a]aformat=sample_fmts=fltp:channel_layouts=mono,")
    loop_options = [] if is_repeating_on_bars else ["-stream_loop", "-1"]
    graph = (f"[0:a]aformat=sample_fmts=fltp:channel_layouts=mono,{voice_filters}asplit=2[voice][key];"
             f"{music_source}atrim=0:{seconds:.3f},asetpts=N/SR/TB,"
             f"volume={level_db}dB,{build_pause_filter(window_list=request.pause_window_list, gain_db=PAUSE_MUSIC_DB - level_db)}"
             f"{settle_filter}{build_quiet_filter(window_list=request.quiet_window_list)}afade=t=in:d={FADE_IN_S},"
             f"afade=t=out:st={fade_out_start:.3f}:d={FADE_OUT_S}:curve={FADE_OUT_CURVE}[music];"
             f"[music][key]sidechaincompress=threshold={DUCK_THRESHOLD}:ratio={DUCK_RATIO}:attack=20:release=400[ducked];"
             f"[voice][ducked]amix=inputs=2:duration=first:normalize=0[out]")

    return ["ffmpeg", "-v", "error", "-y", "-i", str(request.narration_file), *loop_options, "-i",
            str(request.track_file), "-filter_complex", graph, "-map", "[out]", "-t", f"{seconds:.3f}",
            str(request.output_file)]


def build_music_bed(request: MusicMixRequest) -> Path:
    """Give me the narration with the track under it, `request.seconds` long: the track loops, sits `level_db` below the
    voice (MUSIC_UNDER_SPEECH_DB when the request gives none), is pushed further down while a word is spoken, and fades
    in and out. A `settle_db` below 0 lets it start at `level_db` for SETTLE_AFTER_S seconds, then fade down over
    SETTLE_FADE_S seconds (or the request's own) by that many dB and stay there. A `voice_effect` (an id of
    VOICE_EFFECTS) puts its treatment on the voice only, before the track goes under it. A `bar_loop` (from
    `find_music_bar_loop`) makes each repeat of the track start on a bar line."""

    completed = subprocess.run(build_music_mix_command(request=request), capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=FFMPEG_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg could not lay the music under the narration: {completed.stderr.strip()[:600]}")

    return request.output_file


