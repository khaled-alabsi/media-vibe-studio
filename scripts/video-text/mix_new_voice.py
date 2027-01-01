"""Lay a new voice over a video's own sound effects and music.

Where the first voice speaks, the sound comes from the split without that voice; everywhere else the video's own sound stays untouched. Each new
sentence starts where the first one started and gets the loudness of the first voice. When it would run into the next one, it is spoken faster (at
most 1.25 times, the slow Arabic voice 1.5 times) and starts a little earlier or later, where its neighbours leave room.

Run from the program folder:
  .venv/bin/python scripts/video-text/mix_new_voice.py <folder> <language> <out.wav>
The folder holds sound.wav, voice.wav, rest.wav, <language>.ass (the new subtitles, whose times this program sets to the new voice),
<language>.json (the sentences with their times) and <language>-00.wav, -01.wav, ...
"""
import argparse
import json
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg
import numpy as np
import soundfile

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
LARGEST_SPEED = 1.25
LARGEST_SPEED_DICT = {"arabic": 1.5}   # the Arabic voice speaks 7.7 letters a second by itself, where about 10 are usual
SPEED_STEP = 0.05
GAP_BEFORE_NEXT = 0.12       # seconds of quiet between two sentences
LARGEST_HEAD_START = 0.5     # seconds a sentence may begin before the first voice's one
LARGEST_DELAY = 0.8          # seconds it may begin after it
ROOM_BEFORE = 0.15           # seconds before a subtitle in which the first voice may already speak
ROOM_AFTER = 0.35            # seconds after a subtitle in which it may still speak
FADE = 0.08                  # seconds of the change between the two sounds
HOLD_AFTER_VOICE = 0.25      # seconds a subtitle stays after its last word
SHORTEST_SHOW = 1.2          # seconds a sentence stays on the picture at least
SILENCE = 0.004            # quieter samples at a spoken file's ends are cut
PLACE_PATTERN = re.compile(r"\\pos\([^)]*\)")


@dataclass
class Placing:
    """Where each sentence of a video begins, how fast it is spoken, and the numbers of those that begin too late."""

    start_list: list[float]
    speed_list: list[float]
    late_list: list[int]


def calculate_room(sentence: dict) -> float:
    """Give me the seconds a sentence has until the next one."""

    return max(sentence["next_start"] - sentence["start"] - GAP_BEFORE_NEXT, 0.01)


def place_at_speed(sentence_list: list[dict], seconds_list: list[float], largest_speed: float) -> Placing:
    """Place a video's sentences with none spoken faster than a speed, so that no two of them run into each other."""

    speed_list = []
    for sentence, seconds in zip(sentence_list, seconds_list, strict=True):
        speed_list.append(min(max(seconds / calculate_room(sentence), 1.0), largest_speed))
    length_list = [seconds / speed for seconds, speed in zip(seconds_list, speed_list)]

    # 1. From the last one to the first: begin earlier when the next one would come too soon.
    earliest_list = []
    next_start = float("inf")
    for sentence, length in zip(reversed(sentence_list), reversed(length_list)):
        wanted = min(sentence["start"], next_start - GAP_BEFORE_NEXT - length)
        next_start = max(wanted, sentence["start"] - LARGEST_HEAD_START, 0.0)
        earliest_list.insert(0, next_start)

    # 2. From the first one to the last: wait until the one before has ended.
    start_list = []
    late_list = []
    free_from = 0.0
    for index, (sentence, earliest, length) in enumerate(zip(sentence_list, earliest_list, length_list)):
        start = max(earliest, free_from)
        start_list.append(start)
        if start - sentence["start"] > LARGEST_DELAY:
            late_list.append(index)
        free_from = start + length + GAP_BEFORE_NEXT

    return Placing(start_list=start_list, speed_list=speed_list, late_list=late_list)


def place_lines(sentence_list: list[dict], seconds_list: list[float], largest_speed: float) -> Placing:
    """Place a video's sentences, and let the voice go faster than usual only as far as the video needs it."""

    speed = min(LARGEST_SPEED, largest_speed)
    placing = place_at_speed(sentence_list=sentence_list, seconds_list=seconds_list, largest_speed=speed)
    while placing.late_list and speed < largest_speed:
        speed = min(speed + SPEED_STEP, largest_speed)
        placing = place_at_speed(sentence_list=sentence_list, seconds_list=seconds_list, largest_speed=speed)

    return placing


def load_line(path: Path,
              sample_rate: int,
              speed: float) -> np.ndarray:
    """Give me a spoken line as mono samples, played at a speed with its pitch kept."""

    command = [FFMPEG, "-v", "error", "-i", str(path), "-af", f"atempo={speed:.4f}", "-ac", "1", "-ar", str(sample_rate), "-f", "f32le", "-"]
    raw = subprocess.run(command, capture_output=True, check=True).stdout
    samples = np.frombuffer(raw, np.float32)
    loud_list = np.where(np.abs(samples) > SILENCE)[0]
    if not len(loud_list):
        raise SystemExit(f"{path} is silent")
    first = max(loud_list[0] - int(0.02 * sample_rate), 0)
    last = loud_list[-1] + int(0.08 * sample_rate)

    return samples[first:last]


def measure_loudness(samples: np.ndarray) -> float:
    """Give me the loudness of the parts of a sound where somebody speaks."""

    size = 1024
    count = len(samples) // size
    if not count:
        return 0.0
    power_array = (samples[:count * size].reshape(count, size) ** 2).mean(axis=1)
    loud_power_list = power_array[power_array > power_array.max() * 0.05]

    return float(np.sqrt(loud_power_list.mean()))


def build_voice_share(sentence_list: list[dict],
                      sample_count: int,
                      sample_rate: int) -> np.ndarray:
    """Give me 1 for each sample where the first voice may speak and 0 elsewhere, with a short fade between."""

    share = np.zeros(sample_count, np.float32)
    for sentence in sentence_list:
        first = max(int((sentence["start"] - ROOM_BEFORE) * sample_rate), 0)
        last = int((sentence["end"] + ROOM_AFTER) * sample_rate)
        share[first:last] = 1
    fade_size = int(FADE * sample_rate)
    fade = np.ones(fade_size, np.float32) / fade_size

    return np.convolve(share, fade, mode="same")


def write_ass_time(seconds: float) -> str:
    """Give me seconds as an .ass time (0:01:02.34)."""

    hundredths = round(seconds * 100)

    return f"{hundredths // 360000}:{hundredths // 6000 % 60:02d}:{hundredths // 100 % 60:02d}.{hundredths % 100:02d}"


def read_ass_time(ass_time: str) -> float:
    """Give me an .ass time (0:01:02.34) in seconds."""

    hours, minutes, seconds = ass_time.strip().split(":")

    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)


def find_sign_start(line_list: list[str],
                    spoken_line_set: set[int],
                    place: str | None,
                    after: float) -> float:
    """Give me the second at which the next sign nobody speaks comes at a place, and a second that never comes when there is none."""

    start_list = []
    for index, line in enumerate(line_list):
        found = PLACE_PATTERN.search(line)
        if place and index not in spoken_line_set and line.startswith("Dialogue:") and found and found.group(0) == place:
            start_list.append(read_ass_time(line.split(",", 2)[1]))

    return min((start for start in start_list if start > after), default=float("inf"))


def time_subtitles(subtitle_file: Path,
                   sentence_list: list[dict],
                   start_list: list[float],
                   spoken_seconds_list: list[float]) -> None:
    """Show each subtitle as long as the new voice speaks its words: a sentence's subtitles share its time by their letters.

    The last one stays until the first language's subtitle ends, since the picture behind those words was painted and looks best covered. It leaves
    when a sign comes at its place.
    """

    line_list = subtitle_file.read_text(encoding="utf-8").splitlines()
    last_end = max(sentence_list[-1]["next_start"], start_list[-1] + spoken_seconds_list[-1])
    next_start_list = [*start_list[1:], last_end]
    spoken_line_set = {subtitle["line"] for sentence in sentence_list for subtitle in sentence["subtitles"]}
    for sentence, first_second, next_start, spoken_seconds in zip(sentence_list, start_list, next_start_list, spoken_seconds_list, strict=True):
        place = PLACE_PATTERN.search(line_list[sentence["subtitles"][-1]["line"]])
        sign_start = find_sign_start(line_list=line_list,
                                     spoken_line_set=spoken_line_set,
                                     place=place.group(0) if place else None,
                                     after=first_second)
        next_start = min(next_start, sign_start)
        last_second = min(first_second + max(spoken_seconds + HOLD_AFTER_VOICE, SHORTEST_SHOW), next_start)
        letter_count = sum(subtitle["letters"] for subtitle in sentence["subtitles"])
        start = first_second
        for subtitle in sentence["subtitles"]:
            end = start + (last_second - first_second) * subtitle["letters"] / letter_count
            if subtitle is sentence["subtitles"][-1]:
                end = max(end, min(sentence["end"], next_start))
            field_list = line_list[subtitle["line"]].split(",", 3)
            field_list[1:3] = [write_ass_time(start), write_ass_time(end)]
            line_list[subtitle["line"]] = ",".join(field_list)
            start = end
    subtitle_file.write_text("\n".join(line_list) + "\n", encoding="utf-8")


def mix_new_voice(folder: Path,
                  language: str,
                  out: Path) -> list[str]:
    """Write the new sound, time the folder's subtitles to it, and give me a line for each sentence that had to be spoken faster."""

    sound, sample_rate = soundfile.read(folder / "sound.wav", dtype="float32", always_2d=True)
    first_voice, _ = soundfile.read(folder / "voice.wav", dtype="float32", always_2d=True)
    rest, _ = soundfile.read(folder / "rest.wav", dtype="float32", always_2d=True)
    sentence_list = json.loads((folder / f"{language}.json").read_text(encoding="utf-8"))

    # 1. Take the first voice out where it speaks.
    share = build_voice_share(sentence_list=sentence_list, sample_count=len(sound), sample_rate=sample_rate)
    mixed = sound * (1 - share[:, None]) + rest * share[:, None]

    # 2. Lay each new sentence at its place.
    first_loudness = measure_loudness(first_voice.mean(axis=1))
    path_list = [folder / f"{language}-{index:02d}.wav" for index in range(len(sentence_list))]
    seconds_list = [len(load_line(path=path, sample_rate=sample_rate, speed=1.0)) / sample_rate for path in path_list]
    placing = place_lines(sentence_list=sentence_list,
                          seconds_list=seconds_list,
                          largest_speed=LARGEST_SPEED_DICT.get(language, LARGEST_SPEED))
    note_list = []
    spoken_seconds_list = []
    for index, (sentence, path, start, speed) in enumerate(zip(sentence_list, path_list, placing.start_list, placing.speed_list)):
        moved = start - sentence["start"]
        if speed > 1.0 or moved:
            word = "TOO LATE" if index in placing.late_list else "fits"
            note_list.append(f"{folder.name} {language} {index:02d}: {seconds_list[index]:.2f} s in {calculate_room(sentence):.2f} s, speed {speed:.2f}, "
                             f"begins {moved:+.2f} s, {word}: {sentence['text']}")
        line = load_line(path=path, sample_rate=sample_rate, speed=speed)
        spoken_seconds_list.append(len(line) / sample_rate)
        line = line * (first_loudness / max(measure_loudness(line), 1e-6))
        first = int(start * sample_rate)
        line = line[:len(mixed) - first]
        mixed[first:first + len(line)] += line[:, None]

    # 3. Keep the loudest sample inside the file.
    loudest = float(np.abs(mixed).max())
    if loudest > 0.98:
        mixed *= 0.98 / loudest
    soundfile.write(out, mixed, sample_rate, subtype="PCM_16")
    time_subtitles(subtitle_file=folder / f"{language}.ass",
                   sentence_list=sentence_list,
                   start_list=placing.start_list,
                   spoken_seconds_list=spoken_seconds_list)

    return note_list


def main() -> None:
    """Read the command line and mix."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("language", help="turkish or arabic")
    parser.add_argument("out", type=Path)
    arguments = parser.parse_args()

    note_list = mix_new_voice(folder=arguments.folder, language=arguments.language, out=arguments.out)
    print("\n".join(note_list + [f"{arguments.out}: written, {len(note_list)} sentences spoken faster or moved"]))


if __name__ == "__main__":
    main()
