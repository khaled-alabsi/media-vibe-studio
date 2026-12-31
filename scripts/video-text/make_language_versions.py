"""Take finished English videos through every step of their Turkish and Arabic versions. A step whose result is there already is not done again,
so a stopped run goes on where it was.

Run it in a work folder that holds english/<video>.mp4, captions/<video>.ass and translations/<video>.tsv, with the Python that holds demucs,
pocket-tts-turkish, opencv, imageio-ffmpeg and matplotlib:
  python tools/make_language_versions.py <step> <language> <video>:<spoken styles> [<video>:<spoken styles> ...]
      [--turkish-model <folder>] [--speech-server https://host/v1]
A caption file that names another font than DejaVu Sans needs a folder fonts/ beside them with every font the files name, DejaVu Sans too.
With the picture model at models/big-lama.pt (see picture_filler.py) the words are taken off cleanly where the camera moves too.
The steps, in order: words (subtitles, sentences and the split of the sound), speak, mix, draw. `all` does the four.
The first language drawn keeps the picture without words in work/<video>/clean.mkv, and the next one only has its words drawn on it. Delete that file when
the old words left a trace, or when captions/<video>.ass or replace_drawn_text.py changed.
Results: work/<video>/ holds every part, finished/<video>-<language>.mp4 the video, finished/<video>-<language>.jpg a sheet of it.
"""
import argparse
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
TOOL_DIR = Path(__file__).resolve().parent
FILL_MODEL = Path("models/big-lama.pt")
STEP_LIST = ("words", "speak", "mix", "draw")
ARABIC_VOICE = ("higgs", "arabic-thaddeus", "ar")


def run_tool(name: str, *argument_list: str | Path) -> None:
    """Run one of the tools beside this one, and stop when it fails."""

    text_list = [str(argument) for argument in argument_list]
    subprocess.run([sys.executable, str(TOOL_DIR / name), *text_list], check=True)


def prepare_words(video: str,
                  voice_styles: str,
                  language: str) -> None:
    """Write a video's sound, its new subtitles and its sentences, and split its voice off."""

    folder = Path("work") / video
    folder.mkdir(parents=True, exist_ok=True)
    if not (folder / "sound.wav").exists():
        subprocess.run([FFMPEG, "-v", "error", "-y", "-i", f"english/{video}.mp4", "-vn", "-ac", "2", "-ar", "44100",
                        "-c:a", "pcm_f32le", str(folder / "sound.wav")], check=True)
    run_tool("translate_drawn_text.py", f"captions/{video}.ass", f"translations/{video}.tsv", language,
             folder / f"{language}.ass", folder / f"{language}.json", "--voice-styles", voice_styles)
    if not (folder / "rest.wav").exists():
        run_tool("split_and_speak.py", folder)


def draw_video(video: str, language: str) -> None:
    """Draw a video with its new words and sound, and a sheet with a frame every 4 seconds."""

    folder = Path("work") / video
    out = Path("finished") / f"{video}-{language}.mp4"
    out.parent.mkdir(exist_ok=True)
    if not out.exists():
        part = out.with_suffix(".part.mp4")
        font_argument_list = ["--fonts", "fonts"] if Path("fonts").is_dir() else []
        filler_argument_list = ["--fill-model", FILL_MODEL, "--fill-shrink", "2"] if FILL_MODEL.is_file() else []
        run_tool("replace_drawn_text.py", f"english/{video}.mp4", f"captions/{video}.ass", part,
                 "--new-text", folder / f"{language}.ass", "--sound", folder / f"{language}-mix.wav", *font_argument_list, *filler_argument_list,
                 "--clean-copy", folder / "clean.mkv")
        part.rename(out)
    subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", "1.5", "-i", str(out), "-vf", "fps=1/4,scale=270:-1,tile=8x4",
                    "-frames:v", "1", str(out.with_suffix(".jpg"))], check=True)


def main() -> None:
    """Read the command line and work through the steps."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=(*STEP_LIST, "all"))
    parser.add_argument("language", choices=("turkish", "arabic"))
    parser.add_argument("video", nargs="+", help="<video>:<spoken styles>, such as chain-fountain:Speech")
    parser.add_argument("--turkish-model")
    parser.add_argument("--speech-server")
    arguments = parser.parse_args()

    step_list = STEP_LIST if arguments.step == "all" else (arguments.step,)
    language = arguments.language
    if "speak" in step_list and not (arguments.turkish_model if language == "turkish" else arguments.speech_server):
        raise SystemExit("the step speak needs --turkish-model for Turkish and --speech-server for Arabic")
    video_dict = dict(video.split(":", 1) for video in arguments.video)
    folder_list = [Path("work") / video for video in video_dict]

    if "words" in step_list:
        for video, voice_styles in video_dict.items():
            prepare_words(video=video, voice_styles=voice_styles, language=language)
    if "speak" in step_list and language == "turkish":
        run_tool("split_and_speak.py", *folder_list, "--turkish-model", arguments.turkish_model)
    if "speak" in step_list and language == "arabic":
        run_tool("speak_with_server.py", arguments.speech_server, *ARABIC_VOICE, language, *folder_list)
    if "mix" in step_list:
        for folder in folder_list:
            run_tool("mix_new_voice.py", folder, language, folder / f"{language}-mix.wav")
    if "draw" in step_list:
        for video in video_dict:
            draw_video(video=video, language=language)


if __name__ == "__main__":
    main()
