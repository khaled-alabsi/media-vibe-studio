"""Split the voices off the sound of many videos, and speak their sentences in Turkish. Runs where `demucs` and `pocket-tts-turkish` are
installed (a container of its own on the home server), never in the program's environment.

For each folder it is given it reads `sound.wav`, and writes what is missing of:
  voice.wav and rest.wav    the voice alone, and everything else (Demucs htdemucs)
  turkish-00.wav, ...       one file for each sentence of `turkish.json`, when that file is there (Pocket TTS Turkish)

  python split_and_speak.py <folder> [<folder> ...] [--turkish-model <folder of wite-tech/pocket-tts-turkish>] [--voice female_1]
"""
import argparse
import json
import time
from pathlib import Path

import soundfile
import torch
from demucs.apply import apply_model
from demucs.pretrained import get_model
from pocket_tts_turkish.audio import save_wav
from pocket_tts_turkish.model import TurkishTTS

CHECKPOINT_NAME = "955717e8"     # what Demucs calls htdemucs
SEED = 7                         # the same sentence sounds the same at every run


def split_sound(model: torch.nn.Module, folder: Path) -> None:
    """Write the voice of a folder's sound and everything else as two files."""

    samples, sample_rate = soundfile.read(folder / "sound.wav", dtype="float32", always_2d=True)
    if sample_rate != model.samplerate or samples.shape[1] != 2:
        raise SystemExit(f"{folder}/sound.wav must be stereo at {model.samplerate} Hz")
    wave = torch.from_numpy(samples.T)
    mean, spread = wave.mean(), wave.std()
    normal_wave = (wave - mean) / spread
    part_list = apply_model(model, normal_wave[None], device="cpu", split=True, progress=False)[0]
    voice = part_list[model.sources.index("vocals")] * spread
    rest = wave - voice           # the rest is what is left, so voice and rest give the first sound back
    for name, part in (("voice", voice), ("rest", rest)):
        soundfile.write(folder / f"{name}.wav", part.T.numpy(), sample_rate, subtype="FLOAT")


def speak_sentences(speaker: TurkishTTS,
                    folder: Path,
                    voice: str) -> int:
    """Speak each sentence of a folder's Turkish list that has no file yet, and give me the count of sentences."""

    sentence_list = json.loads((folder / "turkish.json").read_text(encoding="utf-8"))
    for index, sentence in enumerate(sentence_list):
        out = folder / f"turkish-{index:02d}.wav"
        if not out.exists():
            samples = speaker.generate(sentence["text"], voice=voice, seed=SEED)
            save_wav(str(out), samples, speaker.sample_rate)

    return len(sentence_list)


def main() -> None:
    """Read the command line and work through the folders."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, nargs="+")
    parser.add_argument("--voice", default="female_1")
    parser.add_argument("--turkish-model", help="the folder of the Turkish voice model; without it nothing is spoken")
    arguments = parser.parse_args()

    split_model = get_model(name=CHECKPOINT_NAME, repo=Path(torch.hub.get_dir()).parent / "checkpoints")
    split_model.eval()
    speaker = None
    if arguments.turkish_model:
        speaker = TurkishTTS.from_pretrained(arguments.turkish_model, device="cpu")
    for folder in arguments.folder:
        started = time.time()
        if not (folder / "rest.wav").exists():
            split_sound(model=split_model, folder=folder)
        split_seconds = time.time() - started
        sentence_count = 0
        if speaker and (folder / "turkish.json").exists():
            sentence_count = speak_sentences(speaker=speaker, folder=folder, voice=arguments.voice)
        print(f"{folder.name}: split in {split_seconds:.0f} s, {sentence_count} sentences, {time.time() - started:.0f} s in all", flush=True)


if __name__ == "__main__":
    main()
