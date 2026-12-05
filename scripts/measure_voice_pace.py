"""Measure how many times as long a finished video's narrator speaks the same lines as a Kokoro voice at speed 1.0.

Usage: .venv/bin/python scripts/measure_voice_pace.py <run folder with 02_script.json and 03_audio/> <final voice> [count] [--save]
The final voice is the narrator's voice in that run (`chatterbox-copy`, `pocket-copy`, `bf_emma` for Chatterbox copying it). Prints,
per line, the spoken seconds (a silence over 0.25 s left out) of the video's voice and of its Kokoro stand-in, then one last
line: the lines counted and `final / kokoro`, the voice's pace. `count` is how many lines to measure, 40 when left
out. With `--save` the result is written to `assets/voices/draft-paces.json`, in place of the voice's entry if it has one: the
program writes an entry by itself after the first full video in a voice, and `--save` measures it again by hand. The first run
needs the Kokoro files (`mvs fetch-assets`) when the settings name no speech server; nothing else is downloaded.
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from services import draft_pace_service  # noqa: E402
from services import draft_voice_file_service  # noqa: E402


def _print_line(label: str,
                final_seconds: float,
                kokoro_seconds: float) -> None:
    print(f"{label}: final {final_seconds:5.1f} s, kokoro {kokoro_seconds:5.1f} s, ratio {(final_seconds / kokoro_seconds if kokoro_seconds else float('nan')):4.2f}")


def main() -> None:
    argument_list = [argument for argument in sys.argv[1:] if argument != "--save"]
    is_save = "--save" in sys.argv[1:]
    run_dir, final_voice = Path(argument_list[0]), argument_list[1]
    limit = int(argument_list[2]) if len(argument_list) > 2 else draft_pace_service.MEASURED_LINE_COUNT
    entry = draft_pace_service.measure_entry(narrator_voice=final_voice, run_dir=run_dir, report=_print_line, limit=limit)
    if entry is None:
        print("no plain line of the narrator with a spoken file in that run")

        return
    print(f"lines {entry.line_count}: final / kokoro {entry.kokoro_voice} {entry.pace:.3f} (the pace of {entry.voice} "
          f"under {entry.engine}, measured at speed {entry.measured_speed})")
    if is_save:
        draft_voice_file_service.save_entry(entry=entry)
        print(f"saved in {draft_voice_file_service.DRAFT_PACE_FILE}")


if __name__ == "__main__":
    main()
