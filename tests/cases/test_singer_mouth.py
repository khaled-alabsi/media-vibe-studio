"""The singer's mouth closes wherever the voice is silent. The voice is made here: sung for 2 s, silent for 1.5 s, sung for
2 s. The face clips are plain colours (red singing, blue listening) so a frame shows which one it is."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from models.video_generation_errors import VideoNotMadeError
from services import media_probe_service
from services import singer_mouth_service
from services import song_score_service

RATE = 16000
FPS = 10
SIDE = 64


def _build_voice() -> Path:
    """Write a voice that sings 0 to 2 s and 3.5 to 5.5 s and is silent between, and give me its path."""

    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 2)) / RATE).astype(np.float32)
    samples = np.concatenate([tone, np.zeros(int(RATE * 1.5), dtype=np.float32), tone])
    path = Path(tempfile.mkdtemp()) / "voice.wav"
    soundfile.write(path, samples, RATE)

    return path


def _build_colour_clip(path: Path,
                       colour: str,
                       seconds: float) -> Path:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s={SIDE}x{SIDE}:r={FPS}:d={seconds}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)], check=True)

    return path


def _read_frame_colour(clip_path: Path,
                       second: float) -> tuple[int, int, int]:
    """Give me the red, green and blue of the middle of the clip's frame at `second`."""

    raw_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(clip_path), "-frames:v", "1",
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(raw_bytes, dtype=np.uint8).reshape(SIDE, SIDE, 3)
    red, green, blue = frame[SIDE // 2, SIDE // 2]

    return int(red), int(green), int(blue)


def test_a_singing_clip_that_is_no_video_is_refused_by_its_name_and_nothing_is_written():
    folder = Path(tempfile.mkdtemp())
    singing_path, output_path = folder / "singing.mp4", folder / "closed.mp4"
    singing_path.write_bytes(b"not a video")
    try:
        singer_mouth_service.close_mouths(singing_path=singing_path, listening_path=singing_path, voice_path=_build_voice(),
                                          output_path=output_path)
        harness.check("a clip that cannot be read is refused", False, "a clip was made")
    except VideoNotMadeError as refused:
        harness.check("the refusal names the singing clip", str(singing_path) in str(refused), str(refused))
    harness.check("no clip is written", not output_path.exists(), str(list(folder.iterdir())))


def test_the_silent_stretch_of_a_voice_is_found_and_a_short_breath_is_left_alone():
    span_list = singer_mouth_service.find_silent_span_list(voice_path=_build_voice())
    harness.check("one stretch, from 2 s to 3.5 s", len(span_list) == 1 and abs(span_list[0][0] - 2.0) < 0.1
                  and abs(span_list[0][1] - 3.5) < 0.1, str(span_list))
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 2)) / RATE).astype(np.float32)
    breath_path = Path(tempfile.mkdtemp()) / "breath.wav"
    soundfile.write(breath_path, np.concatenate([tone, np.zeros(int(RATE * 0.4), dtype=np.float32), tone]), RATE)
    harness.check("a gap of 0.4 s is a breath inside a line: the mouth may move through it",
                  singer_mouth_service.find_silent_span_list(voice_path=breath_path) == [],
                  str(singer_mouth_service.find_silent_span_list(voice_path=breath_path)))


def test_a_faint_echo_between_sung_lines_is_a_silence_her_mouth_closes_over_defect():
    # defect: between two sung lines the split voice held only a faint echo about 36 dB under its loudest moment, for
    # 0.9 s, and her mouth kept singing through it: two fresh critics refused it in two songs
    # fix: the voice is silent below 30 dB under its peak (it was 40, then 34), so such an echo closes her mouth; at 34
    # a song's echoes 31 to 33 dB under the peak (Golden Hour 57.5 to 58.7 s) still kept 12 faces singing
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 2)) / RATE).astype(np.float32)
    echo = (0.5 * 10 ** (-31 / 20) * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 0.9)) / RATE)).astype(np.float32)
    echo_path = Path(tempfile.mkdtemp()) / "echo.wav"
    soundfile.write(echo_path, np.concatenate([tone, echo, tone]), RATE)
    span_list = singer_mouth_service.find_silent_span_list(voice_path=echo_path)
    harness.check("a 0.9 s echo 31 dB under the voice's peak is one silence, from 2.0 to 2.9 s",
                  len(span_list) == 1 and abs(span_list[0][0] - 2.0) < 0.1 and abs(span_list[0][1] - 2.9) < 0.1, str(span_list))
    sung = (0.5 * 10 ** (-20 / 20) * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 0.9)) / RATE)).astype(np.float32)
    soft_path = Path(tempfile.mkdtemp()) / "soft.wav"
    soundfile.write(soft_path, np.concatenate([tone, sung, tone]), RATE)
    harness.check("a softly sung 0.9 s, 20 dB under the peak, is singing: the mouth moves through it",
                  singer_mouth_service.find_silent_span_list(voice_path=soft_path) == [],
                  str(singer_mouth_service.find_silent_span_list(voice_path=soft_path)))


def test_the_listening_face_shows_fully_inside_a_silence_and_fades_over_a_fifth_of_a_second_at_each_edge():
    span_list = [(2.0, 3.5)]
    share = lambda second: singer_mouth_service.calculate_listening_share(second=second, span_list=span_list)  # noqa: E731
    harness.check("none while she sings", share(1.0) == 0.0 and share(4.0) == 0.0, str((share(1.0), share(4.0))))
    harness.check("all of it in the middle of the silence", share(2.8) == 1.0, str(share(2.8)))
    harness.check("half of it halfway through the blend at the start and at the end",
                  abs(share(2.0 + 0.1) - 1.0) < 1e-9 and abs(share(1.9) - 0.5) < 1e-9 and abs(share(3.6) - 0.5) < 1e-9,
                  str((share(2.1), share(1.9), share(3.6))))


def _build_score() -> Path:
    """Write a song's ABC score at 120 a minute (a bar of 4/4 lasts 2 s): the voice rests in bar 1, sings bar 2 with a
    short breath, rests 1.5 s in bar 3 and sings to its end; an instrument voice plays all along. Give me its path."""

    score_text = "\n".join(["X:1", "T:", "M:4/4", "L:1/16", "Q:1/4=120",
                            'V: Vocal clef=treble name="Vocal Melody" snm="Vocal"',
                            'V: Ins clef=treble name="Ins Melody" snm="Inst."', "K:Am", "% intro", "V: Vocal",
                            '"Am"z16|"Am"d4d2z2d4d4|', "V: Ins", "d2A2e2f8z2|Z|", "% verse", "V: Vocal",
                            '"F"z12d4|"F"c3d3d4d6|', "V: Ins", "Z2|"])
    path = Path(tempfile.mkdtemp()) / "song.abc"
    path.write_text(score_text, encoding="utf-8")

    return path


def test_the_voices_rests_are_read_from_the_songs_score_and_a_short_breath_is_left_alone():
    span_list = song_score_service.find_vocal_rest_span_list(score_path=_build_score())
    harness.check("the voice rests from 0 to 2 s and from 4 to 5.5 s; the 0.25 s breath in bar 2 is a rest too",
                  [(round(start, 2), round(end, 2)) for start, end in span_list] == [(0.0, 2.0), (2.75, 3.0), (4.0, 5.5)],
                  str(span_list))


def test_her_mouth_closes_where_the_score_has_no_words_though_the_voice_is_loud_defect():
    # Defect: the mouth tool found silence only by the split voice's loudness; the split voice held sound with no words
    # (echo, instruments leaking into it) from 60 to 70 s of a song, so her mouth moved where no words are sung.
    # Fix: with the song's score, her mouth also closes wherever the score's voice rests for 1.5 s or more.
    folder = Path(tempfile.mkdtemp())
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 8)) / RATE).astype(np.float32)
    voice_path = folder / "voice.wav"
    soundfile.write(voice_path, tone, RATE)
    singing_path = _build_colour_clip(path=folder / "singing.mp4", colour="red", seconds=8.0)
    listening_path = _build_colour_clip(path=folder / "listening.mp4", colour="blue", seconds=2.0)
    output_path = folder / "closed.mp4"
    result = singer_mouth_service.close_mouths(singing_path=singing_path, listening_path=listening_path,
                                               voice_path=voice_path, output_path=output_path, score_path=_build_score())
    harness.check("the two long rests of the score are closed, the breath is not", result["silent_spans"] == 2,
                  str(result))
    rest_red, _, rest_blue = _read_frame_colour(clip_path=output_path, second=1.0)
    sung_red, _, sung_blue = _read_frame_colour(clip_path=output_path, second=3.5)
    second_rest_red, _, second_rest_blue = _read_frame_colour(clip_path=output_path, second=4.8)
    harness.check("her mouth is closed (blue) where the score rests and moves (red) where it sings",
                  rest_blue > 150 > rest_red and sung_red > 150 > sung_blue and second_rest_blue > 150 > second_rest_red,
                  str(((rest_red, rest_blue), (sung_red, sung_blue), (second_rest_red, second_rest_blue))))


def test_a_score_rest_that_runs_into_the_singing_is_cut_back_to_where_the_voice_sings_defect():
    # Defect: a song's score ran up to 2 s off the song, so a rest the score ended at 92.2 s closed her mouth while she
    # already sang from 90 s.
    # Fix: each end of a score's rest moves, at most 2.5 s, to where the voice really starts or stops singing.
    folder = Path(tempfile.mkdtemp())
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 2)) / RATE).astype(np.float32)
    samples = np.concatenate([tone, np.zeros(int(RATE * 2), dtype=np.float32), tone, tone])
    voice_path = folder / "voice.wav"
    soundfile.write(voice_path, samples, RATE)
    # the score rests from 1.5 s to 4.5 s, half a second early and late around the voice's silence from 2 to 4 s
    score_text = "\n".join(["X:1", "M:4/4", "L:1/16", "Q:1/4=120", 'V: Vocal name="Vocal Melody"', "K:Am", "V: Vocal",
                            "d12z12z12d4|d16|"])
    score_path = folder / "song.abc"
    score_path.write_text(score_text, encoding="utf-8")
    span_list = singer_mouth_service.find_closed_span_list(voice_path=voice_path, score_path=score_path)
    harness.check("one stretch, cut back to the voice's silence from 2 to 4 s",
                  len(span_list) == 1 and abs(span_list[0][0] - 2.0) < 0.1 and abs(span_list[0][1] - 4.0) < 0.1,
                  str(span_list))
    # the voice sings again from 4 s but breathes for 0.2 s right where the score's rest ends (4.4 to 4.6 s): the rest
    # still ends where the singing starts
    breath_samples = np.concatenate([tone, np.zeros(int(RATE * 2), dtype=np.float32), tone[:int(RATE * 0.4)],
                                     np.zeros(int(RATE * 0.2), dtype=np.float32), tone, tone])
    soundfile.write(voice_path, breath_samples, RATE)
    breath_span_list = singer_mouth_service.find_closed_span_list(voice_path=voice_path, score_path=score_path)
    harness.check("a breath at the rest's end does not hold her mouth closed over the singing before it",
                  abs(breath_span_list[0][1] - 4.0) < 0.1, str(breath_span_list))


def test_a_sung_line_that_runs_far_past_a_score_rests_start_keeps_her_mouth_singing_defect():
    # Defect: a song's voice sang from 148.65 to 162.65 s while its score rested from 152.8 s; a rest's start moved only
    # 2.5 s toward the voice, so her mouth stayed shut for 10 s of loud singing.
    # Fix: a sung line that began before the rest and runs on into it moves the rest's start to the line's end, however far.
    folder = Path(tempfile.mkdtemp())
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 8)) / RATE).astype(np.float32)
    # the line takes a 0.3 s breath at 4 s, as a sung line does
    samples = np.concatenate([tone[:int(RATE * 4)], np.zeros(int(RATE * 0.3), dtype=np.float32), tone[:int(RATE * 3.7)],
                              np.zeros(int(RATE * 4), dtype=np.float32)])
    voice_path = folder / "voice.wav"
    soundfile.write(voice_path, samples, RATE)
    # the score sings bar 1 (0 to 2 s) and rests from 2 to 12 s
    score_text = "\n".join(["X:1", "M:4/4", "L:1/16", "Q:1/4=120", 'V: Vocal name="Vocal Melody"', "K:Am", "V: Vocal",
                            "d16|z16|z16|z16|z16|z16|"])
    score_path = folder / "song.abc"
    score_path.write_text(score_text, encoding="utf-8")
    span_list = singer_mouth_service.find_closed_span_list(voice_path=voice_path, score_path=score_path)
    harness.check("one closed stretch, from the line's end at 8 s to 12 s",
                  len(span_list) == 1 and abs(span_list[0][0] - 8.0) < 0.1 and abs(span_list[0][1] - 12.0) < 0.1,
                  str(span_list))


def test_a_lone_short_sound_at_a_rests_start_does_not_open_her_mouth_defect():
    # Defect: in a song the line ended at 78.6 s, the voice was silent to 79.95 s, then a lone sound of 0.7 s with no
    # words (an echo) came just before the score's rest began at 80.1 s; the tool took it for the line going on and
    # opened her mouth to 80.65 s, inside a part with no words.
    # Fix: only a sung stretch of 1 s or more moves a rest's start, measured from where it really began; closed stretches
    # under 0.4 s apart join, so her mouth does not flicker open between them.
    folder = Path(tempfile.mkdtemp())
    tone = 0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 2)) / RATE).astype(np.float32)
    silence = lambda seconds: np.zeros(int(RATE * seconds), dtype=np.float32)  # noqa: E731
    # sung 0 to 2 s, silent 2 to 2.9 s, a lone sound 2.9 to 3.6 s, silent 3.6 to 6 s, sung from 6 s
    samples = np.concatenate([tone, silence(0.9), tone[:int(RATE * 0.7)], silence(2.4), tone])
    voice_path = folder / "voice.wav"
    soundfile.write(voice_path, samples, RATE)
    # the score sings bar 1 and half of bar 2 (0 to 3 s), rests 3 to 6 s, then sings bar 4 (6 to 8 s)
    score_text = "\n".join(["X:1", "M:4/4", "L:1/16", "Q:1/4=120", 'V: Vocal name="Vocal Melody"', "K:Am", "V: Vocal",
                            "d16|d8z8|z16|d16|"])
    score_path = folder / "song.abc"
    score_path.write_text(score_text, encoding="utf-8")
    span_list = singer_mouth_service.find_closed_span_list(voice_path=voice_path, score_path=score_path)
    harness.check("one closed stretch from the line's end at 2 s to the singing at 6 s, the lone sound inside it",
                  len(span_list) == 1 and abs(span_list[0][0] - 2.0) < 0.1 and abs(span_list[0][1] - 6.0) < 0.1,
                  str(span_list))


def _sing_note_list(note_list: list[tuple[float, float, float]],
                    seconds: float) -> np.ndarray:
    """Give me a voice of `seconds` that sings each `(start, end, hertz)` and is silent between."""

    samples = np.zeros(int(RATE * seconds), dtype=np.float32)
    for start, end, hertz in note_list:
        first, last = int(start * RATE), int(end * RATE)
        samples[first:last] = 0.5 * np.sin(2 * np.pi * hertz * np.arange(last - first) / RATE)

    return samples


def test_a_score_that_runs_far_off_its_song_is_moved_to_the_melody_defect():
    # Defect: a song sang its melody 14.6 s before its score had it, and the tool moves a rest's end only 2.5 s: her mouth
    # stood open over an echo with no words and shut over a held note, in three places of one video.
    # Fix: the whole score is moved to where its melody lies on the sung one, before its rests are read.
    hertz_dict = {"C": 261.63, "E": 329.63, "F": 349.23, "G": 392.0, "A": 440.0}
    # the score: 12 s of rest, a melody of 8 s, 4 s of rest, the melody's 4 s end
    score_text = "\n".join(["X:1", "M:4/4", "L:1/4", "Q:1/4=60", 'V: Vocal name="Vocal Melody"', "K:C", "V: Vocal",
                            "z4|z4|z4|C2E2|G2A2|z4|F2C2|"])
    score_path = Path(tempfile.mkdtemp()) / "song.abc"
    score_path.write_text(score_text, encoding="utf-8")
    # the song sings the same melody 8 s earlier, hums an echo inside its rest, and sings one long line the score lacks
    sung_list = [(4.0, 6.0, "C"), (6.0, 8.0, "E"), (8.0, 10.0, "G"), (10.0, 12.0, "A"), (16.0, 18.0, "F"), (18.0, 20.0, "C")]
    samples = _sing_note_list(note_list=[(start, end, hertz_dict[letter]) for start, end, letter in sung_list]
                              + [(23.0, 27.0, 392.0)], seconds=30.0)
    samples += 0.2 * _sing_note_list(note_list=[(13.0, 14.6, 233.08)], seconds=30.0)
    voice_path = score_path.with_name("voice.wav")
    soundfile.write(voice_path, samples, RATE)
    shift = singer_mouth_service.find_score_shift(voice_path=voice_path, score_path=score_path)
    harness.check("the score's melody lies 8 s before where it has it", shift is not None and abs(shift + 8.0) < 0.15, str(shift))
    span_list = singer_mouth_service.find_closed_span_list(voice_path=voice_path, score_path=score_path)
    wanted_list = [(0.0, 4.0), (12.0, 16.0), (20.0, 23.0), (27.0, 30.0)]
    is_right = len(span_list) == len(wanted_list) and all(abs(start - wanted_start) < 0.15 and abs(end - wanted_end) < 0.15
                                                          for (start, end), (wanted_start, wanted_end)
                                                          in zip(span_list, wanted_list))
    harness.check("her mouth is closed in the intro, over the echo and after the song, and open over the line the score lacks",
                  is_right, str(span_list))


def test_a_scores_notes_have_the_pitch_its_key_and_its_accidentals_give_them():
    score_text = "\n".join(["X:1", "M:4/4", "L:1/4", "Q:1/4=60", 'V: Vocal name="Vocal Melody"', "K:D#m", "V: Vocal",
                            "de=ee|ez3|"])
    score_path = Path(tempfile.mkdtemp()) / "key.abc"
    score_path.write_text(score_text, encoding="utf-8")
    note_list = song_score_service.find_vocal_note_list(score_path=score_path)
    # D sharp minor sharpens every letter but B: d is D sharp (3), e is E sharp (5); =e is E (4) up to the bar's end
    harness.check("each note's pitch class, the natural sign holding to its bar's end",
                  [pitch_class for _, _, pitch_class in note_list] == [3, 5, 4, 4, 5], str(note_list))
    harness.check("each note's seconds", [(start, end) for start, end, _ in note_list]
                  == [(0.0, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, 4.0), (4.0, 5.0)], str(note_list))


def test_a_blend_between_two_faces_at_different_places_shows_one_face_defect():
    # Defect: her listening face sat higher in its clip than her singing face, and the 0.2 s blend between them showed
    # two heads at once, one over the other, for a frame or two of a music video.
    # Fix: the tool measures how far apart the two faces lie and slides both onto one place inside the blend.
    random = np.random.default_rng(seed=5)
    singing_frame = np.zeros((240, 160, 3), dtype=np.uint8)
    singing_frame[60:140, 40:120] = random.integers(low=80, high=255, size=(80, 80, 3))
    listening_frame = singing_frame[np.r_[24:240, 0:24]]                                # the same head, 24 px higher
    down, right = singer_mouth_service._find_face_offset(singing_frame=singing_frame, listening_frame=listening_frame)
    harness.check("the listening face is found 24 px above the singing face", (down, right) == (24, 0), str((down, right)))
    share = 0.5
    moved_singing = singer_mouth_service._shift_frame(frame=singing_frame, down=round(-share * down), right=0)
    moved_listening = singer_mouth_service._shift_frame(frame=listening_frame, down=round((1 - share) * down), right=0)
    harness.check("half way through the blend both faces lie on the same pixels",
                  np.array_equal(moved_singing[40:200], moved_listening[40:200]))


def test_a_singing_clip_shows_the_listening_face_only_in_the_voices_silence():
    folder = Path(tempfile.mkdtemp())
    singing_path = _build_colour_clip(path=folder / "singing.mp4", colour="red", seconds=5.5)
    listening_path = _build_colour_clip(path=folder / "listening.mp4", colour="blue", seconds=2.0)
    output_path = folder / "closed.mp4"
    result = singer_mouth_service.close_mouths(singing_path=singing_path, listening_path=listening_path,
                                               voice_path=_build_voice(), output_path=output_path)
    facts = media_probe_service.probe_media(path=output_path)
    harness.check("every frame of the singing clip is written, one stretch is closed", result["frames"] == 55
                  and result["silent_spans"] == 1 and facts["ok"] and facts["video"]["width"] == SIDE, str((result, facts)))
    singing_red, _, singing_blue = _read_frame_colour(clip_path=output_path, second=1.0)
    listening_red, _, listening_blue = _read_frame_colour(clip_path=output_path, second=2.8)
    after_red, _, after_blue = _read_frame_colour(clip_path=output_path, second=4.5)
    harness.check("she is the singing face (red) while the voice sings, the listening face (blue) in its silence, and red again",
                  singing_red > 150 > singing_blue and listening_blue > 150 > listening_red and after_red > 150 > after_blue,
                  str(((singing_red, singing_blue), (listening_red, listening_blue), (after_red, after_blue))))


def test_a_change_between_her_two_faces_never_shows_both_in_one_frame_defect():
    # Defect: where her clip changed from the closed face to the singing one, both were mixed for up to 0.2 s: four eyes and
    # two mouths over each other, which a reviewer of a music video saw as a blocky patch at every change.
    # Fix: every frame is one of the two faces; the head slides to the other's place and changes face half way.
    folder = Path(tempfile.mkdtemp())
    output_path = folder / "closed.mp4"
    singer_mouth_service.close_mouths(singing_path=_build_colour_clip(path=folder / "singing.mp4", colour="red", seconds=5.5),
                                      listening_path=_build_colour_clip(path=folder / "listening.mp4", colour="blue", seconds=2.0),
                                      voice_path=_build_voice(), output_path=output_path)
    raw_bytes = subprocess.run(["ffmpeg", "-v", "error", "-i", str(output_path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               capture_output=True, check=True).stdout
    colour_array = np.frombuffer(raw_bytes, dtype=np.uint8).reshape(-1, SIDE, SIDE, 3)[:, SIDE // 2, SIDE // 2].astype(int)
    is_mixed_array = np.minimum(colour_array[:, 0], colour_array[:, 2]) > 60
    harness.check("no frame holds both red and blue", len(colour_array) == 55 and not is_mixed_array.any(),
                  str([(index / FPS, colour_array[index].tolist()) for index in np.flatnonzero(is_mixed_array)]))
