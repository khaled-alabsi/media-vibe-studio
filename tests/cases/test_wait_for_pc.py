"""The scripts that make hours of video on the PC wait while it answers nobody, by `scripts/song-videos/wait_for_pc.sh`."""

import os
import subprocess
import tempfile
from pathlib import Path

from support import harness

SCRIPT_FOLDER = Path(__file__).resolve().parents[2] / "scripts" / "song-videos"
# A stand-in for ssh: it counts its calls in a file, and answers from the call on that ANSWERS_FROM names
STAND_IN = """#!/bin/bash
echo call >> "$CALL_FILE"
[ "$(grep -c call "$CALL_FILE")" -ge "$ANSWERS_FROM" ] || { echo "Connection timed out during banner exchange" >&2; exit 255; }
printf 'ANSWERS \\r\\n'
"""


def _ask(answers_from: int, time_count: int) -> tuple[int, int, str]:
    """Give me how the script ended, how often it asked the PC, and what it printed."""

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        stand_in_path = folder / "ssh"
        stand_in_path.write_text(data=STAND_IN, encoding="utf-8")
        stand_in_path.chmod(0o755)
        call_path = folder / "calls.txt"
        environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "CALL_FILE": str(call_path), "ANSWERS_FROM": str(answers_from)}
        run = subprocess.run(args=["bash", str(SCRIPT_FOLDER / "wait_for_pc.sh"), str(time_count), "0"],
                             env=environment,
                             capture_output=True,
                             text=True,
                             check=False)
        call_count = len(call_path.read_text(encoding="utf-8").splitlines())

    return run.returncode, call_count, run.stdout


def test_a_pc_that_answers_holds_nothing() -> None:
    code, call_count, printed = _ask(answers_from=1, time_count=5)

    harness.check(name="the script goes on at once and says nothing", is_ok=(code, call_count, printed) == (0, 1, ""), detail=f"{code}, {call_count}, {printed}")


def test_a_pc_that_is_busy_for_a_while_is_no_full_drive_defect() -> None:
    # The defect: the PC answered no login for some minutes while a film's model filled its memory, and two sleep videos were given up with "drive D: has only
    # an unknown number of GB free".
    # The fix: both scripts wait until the PC answers before they ask it for its free space.
    code, call_count, _ = _ask(answers_from=3, time_count=5)

    harness.check(name="the script asks until it answers", is_ok=(code, call_count) == (0, 3), detail=f"{code}, {call_count}")


# A PC that refuses the logins whose numbers stand in REFUSED: it writes each command it took into TAKEN_FILE and gives the sizes and lengths that the script asks for
BUSY_PC = """#!/bin/bash
echo call >> "$CALL_FILE"
case " $REFUSED " in *" $(grep -c call "$CALL_FILE") "*) echo "Connection timed out during banner exchange" >&2; exit 255 ;; esac
last="${@: -1}"
case "$last" in "echo ANSWERS") echo ANSWERS; exit 0 ;; esac
echo "$(basename "$0") $last" >> "$TAKEN_FILE"
case "$last" in *Get-PSDrive*) echo 200 ;; *ffprobe*) echo "18000.0,9000000000" ;; *waiting-for-upload*) echo "$MOVE_ANSWER" ;; *) ;; esac
"""
# A PC that holds only the files whose paths stand in HELD_FILES: the uploaders ask it for the size of one file
PC_WITH_FILES = """#!/bin/bash
for held in $HELD_FILES; do case "$*" in *" $held size") echo 9000000000; exit 0 ;; esac; done
exit 1
"""


def _make_hours(refused: str,
                move_answer: str = "") -> tuple[int, str, str]:
    """Give me how the making of a sleep video ended, what it printed, and the commands that the PC took."""

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        for tool_name in ("ssh", "scp"):
            (folder / tool_name).write_text(data=BUSY_PC, encoding="utf-8")
            (folder / tool_name).chmod(0o755)
        for file_name in ("loop.mp4", "sound.wav"):
            (folder / file_name).write_text(data="something", encoding="utf-8")
        taken_path = folder / "taken.txt"
        environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "CALL_FILE": str(folder / "calls.txt"), "TAKEN_FILE": str(taken_path), "REFUSED": refused,
                       "MOVE_ANSWER": move_answer}
        run = subprocess.run(args=["bash", str(SCRIPT_FOLDER / "make_hours_on_pc.sh"), str(folder / "loop.mp4"), str(folder / "sound.wav"), "a-video"],
                             env=environment,
                             capture_output=True,
                             text=True,
                             check=False)
        taken = taken_path.read_text(encoding="utf-8")

    return run.returncode, run.stdout, taken


def test_a_pc_that_gets_busy_in_the_middle_loses_no_video_defect() -> None:
    # The defect: the PC answered the first logins of a sleep video and refused the one that makes the hours; the script asked no second time and gave the
    # video up with "should last 18000 s, the PC says: nothing".
    # The fix: each command and each copy is sent again once the PC answers (ask_pc.sh).
    for refused, what in (("", "a free PC"), ("5", "a PC that refuses the making"), ("3", "a PC that refuses the copy"), ("6", "a PC that refuses the measuring")):
        code, printed, taken = _make_hours(refused=refused)
        is_ok = code == 0 and "HOURS MADE a-video" in printed and taken.count("ffmpeg.exe -nostdin") == 1 and taken.count("scp ") == 2
        harness.check(name=f"{what} makes the video", is_ok=is_ok, detail=f"{code}, {printed}, {taken}")


def test_a_row_of_sleep_videos_does_not_fill_the_drive_it_is_made_on_defect() -> None:
    # The defect: every finished sleep video of 5 to 14 GB stayed on D: until its upload, one a day, so a row of 19 would have stopped for want of space.
    # The fix: a finished one moves to the folder of waiting videos on the large video drive; with that drive not there it stays, and the video counts as made.
    code, printed, taken = _make_hours(refused="", move_answer="MOVED")
    command = next((line for line in taken.splitlines() if "waiting-for-upload" in line), "")
    is_ok = code == 0 and "a-video.mp4 waits on E:" in printed and "if exist E:\\MVS-VIDEO-DRIVE.txt" in command and "del D:\\sleep-videos\\a-video.mp4" in command
    harness.check(name="a finished video moves to the video drive", is_ok=is_ok, detail=f"{code}, {printed}, {command}")

    code, printed, _ = _make_hours(refused="", move_answer="")
    is_ok = code == 0 and "a-video.mp4 stays on D:" in printed and "HOURS MADE a-video" in printed
    harness.check(name="without the video drive it stays where it was made", is_ok=is_ok, detail=f"{code}, {printed}")


def _find_sleep_video(held_files: str) -> tuple[int, str]:
    """Give me how the search for a sleep video ended and the path it printed, on a PC that holds only these files."""

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        (folder / "ssh").write_text(data=PC_WITH_FILES, encoding="utf-8")
        (folder / "ssh").chmod(0o755)
        environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "HELD_FILES": held_files}
        run = subprocess.run(args=["bash", "-c", f'. "{SCRIPT_FOLDER}/use_pc_videos.sh" && find_sleep_video a-video'],
                             env=environment,
                             capture_output=True,
                             text=True,
                             check=False)

    return run.returncode, run.stdout.strip()


def test_an_uploader_finds_a_sleep_video_on_either_drive() -> None:
    waiting_path = "E:/media-vibe-studio/waiting-for-upload/sleep-videos/a-video.mp4"
    made_path = "D:/sleep-videos/a-video.mp4"
    for held_files, wanted, what in ((waiting_path, waiting_path, "one that waits on the video drive"),
                                     (made_path, made_path, "one that lies where it was made"),
                                     (f"{made_path} {waiting_path}", waiting_path, "one on both drives, the moved copy first")):
        code, found = _find_sleep_video(held_files=held_files)
        harness.check(name=what, is_ok=(code, found) == (0, wanted), detail=f"{code}, {found}")

    code, found = _find_sleep_video(held_files="D:/sleep-videos/a-video-loop.mp4")
    harness.check(name="a video that is on no drive is not found", is_ok=code != 0 and found == "", detail=f"{code}, {found}")

    for script_name in ("upload_translated_sleep_video.sh", "upload_long_song.sh"):
        script = (SCRIPT_FOLDER / script_name).read_text(encoding="utf-8")
        harness.check(name=f"{script_name} looks on both drives", is_ok='find_sleep_video "$' in script)


# A PC whose first login is refused: then it holds one video, lists a program that keeps it awake, and writes each command it took into TAKEN_FILE
REFUSING_PC = """#!/bin/bash
echo call >> "$CALL_FILE"
[ "$(grep -c call "$CALL_FILE")" = 1 ] && { echo "Connection closed" >&2; exit 255; }
echo "$(basename "$0") $*" >> "$TAKEN_FILE"
case "$*" in *" size") echo 9000000000 ;; *"powercfg /requests"*) printf 'SYSTEM:\\npowershell.exe\\n\\nAWAYMODE:\\n' ;; *) ;; esac
"""


def _run_on_refusing_pc(command: str) -> tuple[int, str, str]:
    """Give me how the command ended, what it printed, and what the PC took after it had refused the first login."""

    with tempfile.TemporaryDirectory() as folder_name:
        folder = Path(folder_name)
        for tool_name in ("ssh", "scp"):
            (folder / tool_name).write_text(data=REFUSING_PC, encoding="utf-8")
            (folder / tool_name).chmod(0o755)
        taken_path = folder / "taken.txt"
        environment = {**os.environ, "PATH": f"{folder}:{os.environ['PATH']}", "CALL_FILE": str(folder / "calls.txt"), "TAKEN_FILE": str(taken_path), "AGAIN_PAUSE_S": "0"}
        run = subprocess.run(args=["bash", "-c", command], env=environment, capture_output=True, text=True, check=False)
        taken = taken_path.read_text(encoding="utf-8") if taken_path.exists() else ""

    return run.returncode, run.stdout, taken


def test_one_refused_login_ends_no_row_of_uploads_defect() -> None:
    # The defect: the PC refused one login, and a row of eight sleep videos ended with "the PC does not answer"; a refused question read as "the video is not there".
    # The fix: both ask again, and the PC is told to stay awake before its videos are read.
    source = f'. "{SCRIPT_FOLDER}/use_pc_videos.sh"'
    code, _, taken = _run_on_refusing_pc(command=f"{source} && prepare_pc_reader")
    is_ok = code == 0 and 0 <= taken.find("renew_keep_awake_pc.ps1") < taken.find("read_file_part.py")
    harness.check(name="the reader reaches a PC that stays awake", is_ok=is_ok, detail=f"{code}, {taken}")

    code, _, taken = _run_on_refusing_pc(command=f"{source} && is_on_pc D:/sleep-videos/a-video.mp4")
    harness.check(name="a refused question is asked again", is_ok=code == 0 and taken.count(" size") == 1, detail=f"{code}, {taken}")


def test_the_pc_is_held_awake_while_its_hold_is_renewed_defect() -> None:
    # The defect: the running hold was ended three seconds before the next one started; a PC nobody had touched for a day fell asleep in between, twice, in the
    # middle of a film, a drawing and an upload.
    # The fix: a script on the PC holds it awake itself, ends the running copy, and lets go only once the new copy holds.
    code, printed, taken = _run_on_refusing_pc(command=f'bash "{SCRIPT_FOLDER}/hold_pc_awake.sh"')
    is_ok = code == 0 and "stays awake" in printed and "schtasks /end" not in taken and "renew_keep_awake_pc.ps1" in taken
    harness.check(name="the Mac never ends the running hold by itself", is_ok=is_ok, detail=f"{code}, {printed}, {taken}")

    renewal = (SCRIPT_FOLDER / "renew_keep_awake_pc.ps1").read_text(encoding="utf-8")
    is_ok = 0 < renewal.find("SetThreadExecutionState([uint32]2147483649)") < renewal.find("schtasks /end") < renewal.find("schtasks /run")
    harness.check(name="the PC holds before it ends the running copy", is_ok=is_ok)
    copy = (SCRIPT_FOLDER / "keep_awake_while_working.ps1").read_text(encoding="utf-8")
    is_ok = 0 < copy.find("SetThreadExecutionState([uint32]2147483649)") < copy.find("System.Threading.Mutex")
    harness.check(name="the new copy holds before it says that it runs", is_ok=is_ok)


def test_a_pause_of_the_drawings_waits_for_a_busy_pc_defect() -> None:
    # The defect: the drawings on the PC were to stand still while a dancer was cut out of a clip, the PC answered no login just then, and nothing was paused.
    # The fix: the script waits until the PC answers before it sends anything.
    script = (SCRIPT_FOLDER / "pause_drawing.sh").read_text(encoding="utf-8")

    is_ok = 0 < script.find("/wait_for_pc.sh") < script.find("scp -q")
    harness.check(name="pause_drawing.sh waits before it sends its script", is_ok=is_ok)


def test_a_pc_that_never_answers_stops_the_script() -> None:
    code, call_count, printed = _ask(answers_from=99, time_count=4)

    is_ok = code == 1 and call_count == 4 and "STOPPED: the PC did not answer 4 times" in printed
    harness.check(name="it stops and says so", is_ok=is_ok, detail=f"{code}, {call_count}, {printed}")
