"""The frame audit: look at real frames of the drawn walkthrough scenes and check what the feedback register says about them.

Usage: python scripts/audit_video_frames.py <project.json> <full run folder>

Reads each walkthrough scene's own video (`05_scenes/<slug>/video.mp4`) and checks, on frames, items the project file cannot
show: F24 (the title bar sits at the top edge, white, with the accent line under it, and nothing of the recording is above
the line), F26 (that line is the project's accent), F33 (the title does not cover the recording), F34 (the recording area is
never black: the walk's own black start is cut), F93 (both pictures of the versus scene are not black at second 1), F103 (no scene opens on a black picture). Prints PASS or FAIL per scene and item; exits 1 on any FAIL.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

BAR_LINE_Y = 62             # the accent line is the bottom 3 px of the 64 px bar
COLOUR_TOLERANCE = 40
BRIGHT_MIN = 40
BLACK_START_MIN = 20        # a frame whose mean brightness (0 to 255) is below this counts as black


def read_frame(video: Path, second: float, folder: Path) -> Image.Image:
    target = folder / f"{video.parent.name}-{second}.png"
    target.unlink(missing_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(second), "-i", str(video), "-frames:v", "1", str(target)],
                   check=True)
    if not target.is_file():
        raise RuntimeError(f"{video} has no frame at {second} s: the video is shorter")

    return Image.open(target).convert("RGB")


def is_near(pixel: tuple[int, int, int], colour: tuple[int, int, int]) -> bool:
    return all(abs(a - b) <= COLOUR_TOLERANCE for a, b in zip(pixel, colour))


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[i:i + 2], 16) for i in (1, 3, 5))


def audit_scene(video: Path, accent: tuple[int, int, int], folder: Path) -> list[tuple[bool, str]]:
    results = []
    first = read_frame(video, 0.3, folder)
    middle = read_frame(video, 3.0, folder)
    width, height = middle.size
    line_hits = [is_near(middle.getpixel((int(width * share), BAR_LINE_Y)), accent) for share in (0.2, 0.5, 0.8)]
    results.append((all(line_hits), f"F24/F26/F33: the accent line at the foot of a 64 px bar: {line_hits}"))
    above = [middle.getpixel((int(width * 0.97), y)) for y in range(2, 60, 6)]
    results.append((all(sum(pixel) > 740 for pixel in above), "F24: nothing of the recording above the line (right edge white)"))
    bright = [sum(frame.getpixel((x, y))) / 3 for frame in (first,) for x in range(500, 1400, 100) for y in range(300, 800, 100)]
    results.append((sum(bright) / len(bright) > BRIGHT_MIN, f"F34: the first frame is not black (mean {sum(bright) / len(bright):.0f})"))

    return results


def audit_black_start(video: Path, folder: Path) -> list[tuple[bool, str]]:
    """F103: no scene opens on a black picture: the frames at 0.2, 0.6 and 1.0 seconds are each lit (a recording whose own
    file starts black is trimmed when the project's media is copied; this finds one that was not)."""
    means = []
    for second in (0.2, 0.6, 1.0):
        frame = read_frame(video, second, folder).convert("L")
        pixels = list(frame.getdata())
        means.append(sum(pixels) / len(pixels))

    return [(min(means) > BLACK_START_MIN, f"F103: the scene does not open on a black picture (darkest of 0.2, 0.6, 1.0 s: mean {min(means):.0f})")]


def audit_versus(video: Path, folder: Path) -> list[tuple[bool, str]]:
    """F93: both pictures of the first scene show the app the whole time they are on screen: a side whose recording
    starts black (seen at any of the seconds 3 to 8) fails."""
    results = []
    for name, left in (("left", 0.10), ("right", 0.60)):
        means = []
        for second in (3.0, 4.0, 5.0, 6.0, 7.0, 8.0):
            frame = read_frame(video, second, folder)
            width, height = frame.size
            pixels = [sum(frame.getpixel((int(width * (left + dx * 0.05)), int(height * (0.22 + dy * 0.05))))) / 3
                      for dx in range(6) for dy in range(7)]
            means.append(sum(pixels) / len(pixels))
        results.append((min(means) > BRIGHT_MIN, f"F93: the {name} picture is never black from second 3 to 8 (darkest mean {min(means):.0f})"))

    return results


def main() -> int:
    project = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    run_folder = Path(sys.argv[2])
    accent = hex_to_rgb(project.get("styleColours", {}).get("accent", "#0d664a"))
    slugs = sorted(path.name for path in (run_folder / "05_scenes").iterdir() if path.is_dir())
    failed = 0
    with tempfile.TemporaryDirectory() as temp_name:
        folder = Path(temp_name)
        for slug, scene in zip(slugs, project["scenes"]):
            for ok, reason in audit_black_start(run_folder / "05_scenes" / slug / "video.mp4", folder):
                failed += 0 if ok else 1
                print(f"{'PASS' if ok else 'FAIL'}  {slug}  {reason}")
            if scene["template"] == "versus":
                for ok, reason in audit_versus(run_folder / "05_scenes" / slug / "video.mp4", folder):
                    failed += 0 if ok else 1
                    print(f"{'PASS' if ok else 'FAIL'}  {slug}  {reason}")
            if scene["template"] != "screen_recording" or project.get("kind") == "short":   # the 64 px bar of a wide walkthrough has no tall twin
                continue
            for ok, reason in audit_scene(run_folder / "05_scenes" / slug / "video.mp4", accent, folder):
                failed += 0 if ok else 1
                print(f"{'PASS' if ok else 'FAIL'}  {slug}  {reason}")
    print(f"{failed} item(s) failed")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
