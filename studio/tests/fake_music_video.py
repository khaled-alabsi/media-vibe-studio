"""The stand-in for the program's `mvs music-video ACTION` in the studio's tests of the music video place
(`MVS_MUSIC_VIDEO_SCRIPT`): it is given the action and the same arguments the program's command takes, prints the lines the
command prints, and writes a small file of the right kind where `--output` says (a 12 s sound, a 1.5 s clip, a 64 x 64 grey
picture, a beats file, a spec), so no model, no renderer and no model server is used.

What it does is named in the file `FAKE_MUSIC_VIDEO_MODE_FILE` points at: one word, and for `hold` three more, the paths of two
named pipes and of a file. `ok` goes through; `fail` ends the way the command ends when the model server does not answer; `hold`
writes its process number into the file, tells the test through the second pipe that it is held, and waits until something is written
to the first pipe (the reads and writes block, so no test waits on the clock), then goes through."""

import argparse
import json
import math
import os
import subprocess
import sys
import wave
from pathlib import Path

from PIL import Image

SONG_SECONDS = 12.0                                     # the beats file's song
TEMPO = 120.0
SAMPLE_RATE = 8000
CLIP_SECONDS = 1.5
LICENCE_LINE = ("Vidu S3 Avatar's licence: no use at all, free use included, in the European Union, the United Kingdom, the United "
                "States or South Korea without a written authorization from Beijing Shengshu Technology")
FAIL_LINE = "the model server at http://127.0.0.1:1/v1 did not answer: Connection refused"


def _write_wave(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as sound:
        sound.setnchannels(1)
        sound.setsampwidth(2)
        sound.setframerate(SAMPLE_RATE)
        sound.writeframes(b"".join(int(8000 * math.sin(2 * math.pi * 220 * number / SAMPLE_RATE)).to_bytes(2, "little", signed=True)
                                   for number in range(int(SAMPLE_RATE * SONG_SECONDS))))


def _write_clip(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=64x112:d={CLIP_SECONDS}:r=10", "-pix_fmt",
                    "yuv420p", "-c:v", "libx264", str(path)], check=True)


def _write_picture(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("L", (64, 64), 128).save(path)


def _build_beats() -> dict:
    beat_list = [round(second * 60 / TEMPO, 3) for second in range(int(SONG_SECONDS * TEMPO / 60))]
    loudness_list = [0.2 if second < 4 else 0.9 if second < 8 else 0.5 for second in (step / 10 for step in range(int(SONG_SECONDS * 10)))]

    return {"song": "song", "seconds": SONG_SECONDS, "tempo": TEMPO, "beats": beat_list, "strong_beats": beat_list[::4],
            "loudness_step_seconds": 0.1, "loudness": loudness_list,
            "drops": [{"at": 4.0, "effect": "lightning"}, {"at": 8.0, "effect": "crack"}]}


def _write_spec(path: Path,
                arguments: argparse.Namespace) -> None:
    beats = _build_beats()
    path.parent.mkdir(parents=True, exist_ok=True)
    if arguments.beats:
        beats = json.loads(Path(arguments.beats).read_text(encoding="utf-8"))
    (path.parent / "song-beats.json").write_text(json.dumps(beats), encoding="utf-8")
    tint_list = arguments.tints or ["#ff2d95"]
    face_list = [{"video": str(Path(face).resolve()), "bottle": "flask", "tint": tint_list[number % len(tint_list)]}
                 for number, face in enumerate(arguments.faces)]
    spec = {"song": str(Path(arguments.song).resolve()), "beats_file": "song-beats.json", "start": 0, "duration": beats["seconds"], "fps": 25,
            "resolution": [1080, 1920], "faces": face_list,
            "scenes": [{"kind": "show", "start": 0, "face": 0}, {"kind": "space", "start": beats["strong_beats"][2], "face": 0}],
            "drops": beats["drops"]}
    path.write_text(json.dumps(spec, indent=1), encoding="utf-8")


def _hold(mode_words: list[str]) -> None:
    """For `hold release_pipe held_pipe process_file`: write this program's process number, tell the test through the held pipe that it
    is held (the write blocks until the test reads), and wait for the release pipe (the read blocks until the test writes to it)."""

    if mode_words[0] == "hold":
        print("holding", flush=True)
        Path(mode_words[3]).write_text(str(os.getpid()), encoding="utf-8")
        Path(mode_words[2]).write_text("held", encoding="utf-8")
        Path(mode_words[1]).read_text(encoding="utf-8")


def _run(action: str,
         arguments: argparse.Namespace) -> None:
    output = Path(arguments.output)
    if action == "beats":
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(_build_beats()), encoding="utf-8")
        print(f"24 beats at {TEMPO} a minute over {SONG_SECONDS} s, 2 drops -> {output}", flush=True)
    elif action == "split-voice":
        _write_wave(output)
        print(f"the voice of {Path(arguments.song).name} -> {output}", flush=True)
    elif action == "sing":
        print(LICENCE_LINE, flush=True)
        _write_clip(output)
        print(f"her {'listening' if arguments.listening else 'singing'} -> {output}", flush=True)
    elif action in ("mouth", "shot", "join"):
        _write_clip(output)
        print(f"the {action} clip -> {output}", flush=True)
    elif action == "mask":
        _write_picture(output)
        print(f"mask 64 x 64 -> {output}", flush=True)
    elif action == "plan":
        _write_spec(path=output, arguments=arguments)
        print(f"a spec of 2 scenes -> {output}, with the song's beats beside it in song-beats.json", flush=True)
    else:
        _render(action=action, output=output, arguments=arguments)


def _render(action: str,
            output: Path,
            arguments: argparse.Namespace) -> None:
    """The render and the whole path: the numbered lines of `make`, a clip, and a picture for each second asked."""

    if action == "make":
        for line in ("1. 24 beats at 120.0 a minute over 12.0 s", "2. the voice split from the music -> voice.wav",
                     "3. face 1: 1 silent stretches closed -> closed.mp4", "4. a spec of scenes and drops -> clip-spec.json"):
            print(line, flush=True)
    _write_clip(output)
    work_dir = Path(arguments.work_dir) if arguments.work_dir else output.with_name(f"{output.stem}-work")
    for second in arguments.stills or []:
        _write_picture(work_dir / f"{output.stem}-t{int(float(second)):04d}.png")
    print(f"{'5. ' if action == 'make' else ''}300 frames in 40.0 s -> {output}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("action")
    parser.add_argument("--output", required=True)
    parser.add_argument("--song")
    parser.add_argument("--faces", nargs="+")
    parser.add_argument("--tints", nargs="+")
    parser.add_argument("--beats")
    parser.add_argument("--work-dir", dest="work_dir")
    parser.add_argument("--stills", nargs="*")
    parser.add_argument("--listening", action="store_true")
    arguments, _ = parser.parse_known_args()
    mode_words = Path(os.environ["FAKE_MUSIC_VIDEO_MODE_FILE"]).read_text(encoding="utf-8").split()
    if mode_words[0] == "fail":
        print(f"music-video {arguments.action}: {FAIL_LINE}", flush=True)
        return 1
    _hold(mode_words=mode_words)
    _run(action=arguments.action, arguments=arguments)

    return 0


if __name__ == "__main__":
    sys.exit(main())
