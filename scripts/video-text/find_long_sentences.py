"""Name the sentences that are too long for their place in the video, before their voice is made. The pace comes from the voices made so far.

Run it in the work folder of make_language_versions.py, with the same Python. Without a line for a video, all its sentences fit, spoken faster or a little
earlier or later; else shorten the named ones that need more seconds than they have:
  python tools/find_long_sentences.py <turkish|arabic> <video>:<spoken styles> [<video>:<spoken styles> ...]
"""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import mix_new_voice
import numpy as np

TOOL_DIR = Path(__file__).resolve().parent
SAMPLE_RATE = 16000
FEWEST_VOICES = 20              # to read a pace from
SMALLEST_LACK = 0.1             # seconds a sentence lacks at least to be named as one that pushes the next ones


def measure_pace(work_dir: Path, language: str) -> tuple[float, float]:
    """Give me the seconds every sentence takes and the seconds each of its letters adds, read from the voices made so far."""

    letter_count_list, second_list = [], []
    for sound_file in sorted(work_dir.glob(f"*/{language}-[0-9][0-9].wav")):
        sentence_list = json.loads((sound_file.parent / f"{language}.json").read_text(encoding="utf-8"))
        number = int(sound_file.stem[-2:])
        if number < len(sentence_list):
            line = mix_new_voice.load_line(path=sound_file, sample_rate=SAMPLE_RATE, speed=1.0)
            second_list.append(len(line) / SAMPLE_RATE)
            letter_count_list.append(len(sentence_list[number]["text"]))
    if len(second_list) < FEWEST_VOICES:
        raise SystemExit(f"only {len(second_list)} voices in {language} are there, {FEWEST_VOICES} are needed")
    seconds_a_letter, seconds_a_sentence = np.polyfit(letter_count_list, second_list, 1)

    return float(seconds_a_sentence), float(seconds_a_letter)


def load_sentences(video: str,
                   voice_styles: str,
                   language: str) -> list[dict]:
    """Give me a video's sentences as they stand in its table now."""

    with tempfile.TemporaryDirectory() as folder:
        sentence_file = Path(folder) / "sentences.json"
        subprocess.run([sys.executable, str(TOOL_DIR / "translate_drawn_text.py"), f"captions/{video}.ass", f"translations/{video}.tsv", language,
                        str(Path(folder) / "words.ass"), str(sentence_file), "--voice-styles", voice_styles],
                       check=True, stdout=subprocess.DEVNULL)

        return json.loads(sentence_file.read_text(encoding="utf-8"))


def main() -> None:
    """Read the command line and name the sentences."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("language", choices=("turkish", "arabic"))
    parser.add_argument("video", nargs="+", help="<video>:<spoken styles>, such as chain-fountain:Speech")
    arguments = parser.parse_args()

    largest_speed = mix_new_voice.LARGEST_SPEED_DICT.get(arguments.language, mix_new_voice.LARGEST_SPEED)
    seconds_a_sentence, seconds_a_letter = measure_pace(work_dir=Path("work"), language=arguments.language)
    print(f"the voice takes {seconds_a_sentence:.2f} s a sentence and {seconds_a_letter:.4f} s a letter")
    for entry in arguments.video:
        video, voice_styles = entry.split(":")
        sentence_list = load_sentences(video=video, voice_styles=voice_styles, language=arguments.language)
        seconds_list = [seconds_a_sentence + seconds_a_letter * len(sentence["text"]) for sentence in sentence_list]
        placing = mix_new_voice.place_lines(sentence_list=sentence_list, seconds_list=seconds_list, largest_speed=largest_speed)
        if not placing.late_list:
            continue
        for number in range(placing.late_list[-1] + 1):
            sentence, needed = sentence_list[number], seconds_list[number] / placing.speed_list[number]
            room = mix_new_voice.calculate_room(sentence)
            if needed > room + SMALLEST_LACK or number in placing.late_list:
                moved = placing.start_list[number] - sentence["start"]
                print(f"{video} {number:02d}: needs about {needed:.2f} s, has {room:.2f} s, begins {moved:+.2f} s: {sentence['text']}")


if __name__ == "__main__":
    main()
