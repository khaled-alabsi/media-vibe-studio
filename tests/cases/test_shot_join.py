"""Video shots joined into one tall clip under a song, cut on the song's strong beats (the style `video-model-clip`). The cut
seconds are worked out from the shots' lengths and the strong beats; the join runs FFmpeg on three plain colour shots (red, green,
blue) and a click track, so a frame shows which shot it is."""

from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from cases import test_music_video_command
from models.music_clip_errors import MusicClipRenderError
from services import media_probe_service
from services import shot_join_service

RATE = 22050
STRONG_BEAT_LIST = [0.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0]       # a bar of 2 seconds


def test_the_next_shot_starts_at_the_latest_strong_beat_before_the_shot_ends_and_never_after_it():
    cut_list = shot_join_service.calculate_cut_list(shot_second_list=[5.0, 5.0, 5.0], strong_beat_list=STRONG_BEAT_LIST,
                                                    end_second=15.0)
    # shot 1 plays to 5 - 0.3 = 4.7: the latest strong beat is 4; shot 2 starts at 4 and plays to 8.7: the beat is 8
    harness.check("the cuts are on the strong beats 4 and 8", cut_list == [4.0, 8.0], str(cut_list))
    harness.check("a shot with no strong beat in its reach plays to its end",
                  shot_join_service.calculate_cut_list(shot_second_list=[1.5, 5.0], strong_beat_list=[0.0, 10.0], end_second=9.0)
                  == [1.2], "no beat")
    harness.check("the cuts stop where the clip ends: a shot that would start after the end is not used",
                  shot_join_service.calculate_cut_list(shot_second_list=[5.0, 5.0, 5.0], strong_beat_list=STRONG_BEAT_LIST,
                                                       end_second=6.0) == [4.0], "end")
    harness.check("a single shot has no cut", shot_join_service.calculate_cut_list(shot_second_list=[5.0],
                                                                                   strong_beat_list=STRONG_BEAT_LIST, end_second=9.0)
                  == [], "one")


def _build_inputs() -> tuple[list[Path], Path]:
    folder = Path(tempfile.mkdtemp())
    shot_list = []
    for colour in ("red", "green", "blue"):
        path = folder / f"{colour}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=360x640:r=25:d=5", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(path)], check=True)
        shot_list.append(path)
    samples = (0.3 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 14)) / RATE)).astype(np.float32)
    soundfile.write(folder / "song.wav", samples, RATE)

    return shot_list, folder / "song.wav"


def _read_colour(clip_path: Path,
                 second: float) -> tuple[int, int, int]:
    raw_bytes = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(second), "-i", str(clip_path), "-frames:v", "1", "-f", "rawvideo",
                                "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    frame = np.frombuffer(raw_bytes, dtype=np.uint8).reshape(1920, 1080, 3)
    red, green, blue = frame[960, 540]

    return int(red), int(green), int(blue)


def test_three_shots_become_one_tall_clip_that_changes_shot_on_the_strong_beats_under_the_song():
    shot_list, song_path = _build_inputs()
    output_path = song_path.parent / "joined.mp4"
    result = shot_join_service.join_shots(shot_path_list=shot_list, song_path=song_path, strong_beat_list=STRONG_BEAT_LIST,
                                          output_path=output_path, max_seconds=12.0)
    facts = media_probe_service.probe_media(path=output_path)
    harness.check("the clip is 1080 x 1920, 12 s long, with the song under it",
                  facts["ok"] and (facts["video"]["width"], facts["video"]["height"]) == (1080, 1920)
                  and abs(facts["duration"] - 12.0) < 0.2 and len(facts["audioStreams"]) == 1, str(facts))
    harness.check("it was cut on the strong beats 4 and 8 and used all three shots", result["cut_list"] == [4.0, 8.0]
                  and result["shots_used"] == 3 and result["seconds"] == 12.0, str(result))
    first = _read_colour(clip_path=output_path, second=2.0)
    second = _read_colour(clip_path=output_path, second=6.0)
    third = _read_colour(clip_path=output_path, second=10.0)
    harness.check("the first shot (red) plays first, then the second (green), then the third (blue)",
                  first[0] > 150 > first[2] and second[1] > 100 > second[0] and third[2] > 150 > third[0],
                  str((first, second, third)))


def test_the_join_command_reads_the_strong_beats_from_a_beats_file_and_says_where_it_cut():
    shot_list, song_path = _build_inputs()
    beats_path = song_path.parent / "beats.json"
    beats_path.write_text(json.dumps({"beats": STRONG_BEAT_LIST, "strong_beats": STRONG_BEAT_LIST}), encoding="utf-8")
    code, text = test_music_video_command._run(["join", "--song", str(song_path), "--shots", *[str(path) for path in shot_list],
                                                "--beats", str(beats_path), "--max-seconds", "12", "--output",
                                                str(song_path.parent / "cli.mp4")])
    harness.check("the command exits 0 and names the cuts and the length", code == 0 and "3 shots joined" in text
                  and "[4.0, 8.0]" in text and "12.0 s" in text, text)


def test_a_shot_that_cannot_be_read_is_a_render_error_naming_it():
    shot_list, song_path = _build_inputs()
    broken = song_path.parent / "broken.mp4"
    broken.write_bytes(b"not a video")
    try:
        shot_join_service.join_shots(shot_path_list=[shot_list[0], broken], song_path=song_path,
                                     strong_beat_list=STRONG_BEAT_LIST, output_path=song_path.parent / "out.mp4")
        harness.check("a shot that is no video raises", False, "a clip was made")
    except MusicClipRenderError as refused:
        harness.check("the refusal names the shot", "broken.mp4" in str(refused), str(refused))
