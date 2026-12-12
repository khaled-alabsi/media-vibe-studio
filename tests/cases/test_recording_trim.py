"""Features: cutting the black start off a silent screen recording, and showing the first lit picture over the black start
of a film with its own sound. The films are real ones FFmpeg draws, so these cases run with `--integration`."""

import subprocess
import tempfile
from pathlib import Path

from support import harness

from services import film_sound_service
from services import recording_trim_service

BLACK_SECONDS = 1
LIT_SECONDS = 2


def _draw_film(film_file: Path,
               has_sound: bool) -> Path:
    """Write a film that is black for one second and white for two, with a tone under it when `has_sound`."""

    sound_input = ["-f", "lavfi", "-i", f"sine=frequency=440:duration={BLACK_SECONDS + LIT_SECONDS}"] if has_sound else []
    sound_output = ["-map", "2:a", "-c:a", "aac"] if has_sound else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=black:s=320x180:r=10:d={BLACK_SECONDS}",
                    "-f", "lavfi", "-i", f"color=white:s=320x180:r=10:d={LIT_SECONDS}", *sound_input,
                    "-filter_complex", "[0][1]concat=n=2:v=1:a=0[v]", "-map", "[v]", *sound_output,
                    "-pix_fmt", "yuv420p", str(film_file)], check=True, capture_output=True)

    return film_file


def _read_picture_seconds(film_file: Path) -> float:
    """Give me how many seconds the film's pictures last."""

    completed = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration",
                                "-of", "csv=p=0", str(film_file)], check=True, capture_output=True, text=True)

    return float(completed.stdout.strip())


def test_the_black_start_of_a_silent_recording_is_cut_defect():
    # Defect: the build stopped with "Cutting the black start off <film> failed": the cut was written to a `.part` file
    # whose ending names no film format, and the format was given to the input, not to that file.
    # Fix: the format stands beside the written file.
    with tempfile.TemporaryDirectory() as folder:
        recording = _draw_film(film_file=Path(folder) / "walk.mp4", has_sound=False)
        target = Path(folder) / "cut.mp4"

        cut_seconds = recording_trim_service.trim_black_lead(source=recording, target=target)

        harness.check("about one second was cut", abs(cut_seconds - BLACK_SECONDS) < 0.15, str(cut_seconds))
        harness.check("the cut recording starts lit", recording_trim_service.find_black_lead_seconds(target) == 0.0, "")


def test_a_film_with_its_own_sound_keeps_its_sound_and_its_seconds_defect():
    # Defect: a film of a person speaking that opens on black lost its sound and its first seconds in the build, so the
    # seconds its scene names (`clip_start`, `@<from>-<to>`) pointed at a later moment, with no voice.
    # Fix: such a film keeps its length and its sound, and shows its first lit picture while it was black.
    with tempfile.TemporaryDirectory() as folder:
        film = _draw_film(film_file=Path(folder) / "interview.mp4", has_sound=True)
        target = Path(folder) / "kept.mp4"

        cut_seconds = recording_trim_service.trim_black_lead(source=film, target=target)
        sound_array = film_sound_service.decode_film_samples(film_file=target, start_s=0.0, seconds=10.0, rate=8000)
        picture_seconds = _read_picture_seconds(film_file=target)

        harness.check("nothing was cut", cut_seconds == 0.0, str(cut_seconds))
        harness.check("it starts lit", recording_trim_service.find_black_lead_seconds(target) == 0.0, "")
        harness.check("its sound is whole", abs(len(sound_array) / 8000 - (BLACK_SECONDS + LIT_SECONDS)) < 0.15,
                      str(len(sound_array) / 8000))
        harness.check("its picture is as long as before", abs(picture_seconds - (BLACK_SECONDS + LIT_SECONDS)) < 0.15,
                      str(picture_seconds))


def test_a_film_that_starts_lit_is_copied_as_it_is():
    with tempfile.TemporaryDirectory() as folder:
        film = Path(folder) / "lit.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=white:s=320x180:r=10:d=1",
                        "-pix_fmt", "yuv420p", str(film)], check=True, capture_output=True)
        target = Path(folder) / "copy.mp4"

        recording_trim_service.trim_black_lead(source=film, target=target)

        harness.check("the copy is the same, byte for byte", target.read_bytes() == film.read_bytes(), "")
