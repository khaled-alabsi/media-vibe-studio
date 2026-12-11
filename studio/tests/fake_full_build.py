"""The stand-in for the program's build in the studio's tests of the full video (`MVS_FULL_BUILD_SCRIPT`): it is given
the project's file and the video to write, prints the lines the build prints in a full video of two scenes whose first
scene's face is made on another machine, `mac-box`, makes a talking clip in the run folder, and writes a 2 s H.264 video
with FFmpeg.

What it does is named in the file `FAKE_BUILD_MODE_FILE` points at: one word, and for `hold` a second word, the path of a
named pipe. `ok` goes through; `hold` stops at the face and waits until something is written to the pipe (no sleep: the
read blocks), then goes through; `unreached` ends the way the build ends when that machine does not answer.
`hold` may also name a third word, a second named pipe, and a fourth, a file: the build then makes its talking clip before
it stops, starts a helper program that waits on the first pipe too (as the build starts FFmpeg and a browser), writes the
build's and the helper's process numbers into the file, and writes to the second pipe once it is held, so a test that stops
the build knows when to do it and can check that both programs ended."""

import os
import subprocess
import sys
import time
from pathlib import Path

BUILD_LINES = [
    "profile studio-full: image, narration, presenter",
    "build 'Adding two matrices': 2 scene(s), short, profile studio-full, no worker, the presenter is a talking face",
    "phase 3: narration",
    "",
    "phase 5: drawing the scenes",
    "  scene 1 of 2: s01-adding-two-matrices",
    "      accepted (9.1 s)",
    "  scene 2 of 2: s02-the-rule",
    "      accepted (7.0 s)",
    "phase 6: joining the video",
    "  presenter: s01-adding-two-matrices (young-woman)",
    "    not made here: another program's language model holds this Mac's GPU",
    "  presenter: s01-adding-two-matrices (on mac-box)",
    "    made in 412 s on mac-box",
    "video: output/studio-projects/adding-two-matrices/full/video-1.mp4",
]
FACE_STARTED_LINE_COUNT = 13          # the lines up to the face being asked of the other machine
UNREACHED_LINES = [
    "  presenter: s01-adding-two-matrices (young-woman)",
    "    not made here: another program's language model holds this Mac's GPU",
    "  presenter: s01-adding-two-matrices (on mac-box)",
    "    not made there in 10.0 s: its folder was not made: ssh: connect to host mac-box port 22: Operation timed out",
    "phase 6 failed: the presenter's face was not made, so no video was assembled: here: another program's language model "
    "holds this Mac's GPU; mac-box: its folder was not made: ssh: connect to host mac-box port 22: Operation timed out",
]
CLIP_NAME = "s01-adding-two-matrices-0123456789abcdef0123.mp4"
VIDEO_SECONDS = 2


def hold_with_helper(release_pipe: str,
                     held_pipe: str,
                     process_file: str,
                     run_clips: Path) -> None:
    """Make the talking clip, start a helper that waits on the release pipe, write both process numbers and tell the test
    (through the held pipe) that the build is held."""

    run_clips.mkdir(parents=True, exist_ok=True)
    (run_clips / CLIP_NAME).write_bytes(b"talking clip")
    helper = subprocess.Popen([sys.executable, "-c", "import sys; open(sys.argv[1]).read()", release_pipe])
    Path(process_file).write_text(f"{os.getpid()} {helper.pid}", encoding="utf-8")
    Path(held_pipe).write_text("held", encoding="utf-8")            # blocks until the test reads the pipe


def main() -> int:
    output_file = Path(sys.argv[2])
    run_clips = output_file.with_suffix("") / "06_assembly" / "presenter"
    seeded = sorted(path.name for path in run_clips.glob("*.mp4")) if run_clips.is_dir() else []
    print("seeded clips: " + ",".join(seeded), flush=True)
    if "--voice-only" in sys.argv:              # speaks and stops before the drawing: noted in FAKE_VOICE_LOG when set
        print("phase 3: narration", flush=True)
        if os.environ.get("FAKE_VOICE_LOG"):
            with open(os.environ["FAKE_VOICE_LOG"], "a", encoding="utf-8") as voice_log:
                voice_log.write(f"{output_file}\n")
        return 0
    mode_list = Path(os.environ["FAKE_BUILD_MODE_FILE"]).read_text(encoding="utf-8").split()
    if mode_list[0] == "unreached":
        for line in UNREACHED_LINES:
            print(line, flush=True)
        return 1
    for number, line in enumerate(BUILD_LINES, start=1):
        print(line, flush=True)
        if mode_list[0] == "hold" and number == FACE_STARTED_LINE_COUNT:
            if len(mode_list) > 3:
                hold_with_helper(release_pipe=mode_list[1], held_pipe=mode_list[2], process_file=mode_list[3],
                                 run_clips=run_clips)
            # blocks until the test writes to the pipe; Windows has no named pipes, so there it is a file read until it is filled
            while not Path(mode_list[1]).read_text(encoding="utf-8") and os.name == "nt":
                time.sleep(0.05)
    run_clips.mkdir(parents=True, exist_ok=True)
    (run_clips / CLIP_NAME).write_bytes(b"talking clip")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s=64x64:r=10:d={VIDEO_SECONDS}",
                    "-f", "lavfi", "-i", f"sine=d={VIDEO_SECONDS}", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-c:a", "aac",
                    "-shortest", str(output_file)], check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
