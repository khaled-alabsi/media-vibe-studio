"""The voice split's own process: Demucs `htdemucs` splits a song and writes one of its four parts as a WAV.

It runs with the Python of an environment that holds `demucs`, started by `voice_split_service` for each song, on the
processor. It reads the checkpoint from the folder it is given and downloads nothing.

    <Demucs python> model_server/demucs_entry.py --checkpoints <folder with 955717e8-8726e21a.th> --signature 955717e8 \
        --stem vocals --song song.mp3 --output vocals.wav

Only the standard library is imported at the top: Demucs and its torch are found in the environment that runs this."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

CHANNELS = 2                                                  # what htdemucs reads and writes: stereo


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Split one part of a song with Demucs htdemucs.")
    parser.add_argument("--checkpoints", required=True, help="the folder that holds the checkpoint file of the model")
    parser.add_argument("--signature", required=True, help="Demucs's signature of the checkpoint, the start of its file name")
    parser.add_argument("--stem", required=True, help="the part to write: vocals, drums, bass or other")
    parser.add_argument("--song", required=True, help="the song, any sound file ffmpeg reads")
    parser.add_argument("--output", required=True, help="where the part is written, a WAV")

    return parser.parse_args()


def main() -> int:
    args = _parse_arguments()
    # Demucs's own modules, found in the environment this runs in
    import soundfile
    import torch
    from demucs.apply import apply_model
    from demucs.audio import AudioFile
    from demucs.pretrained import get_model

    model = get_model(name=args.signature, repo=Path(args.checkpoints))
    if args.stem not in model.sources:
        print(f"the model has no part {args.stem!r}: its parts are {model.sources}", file=sys.stderr)

        return 1
    wave = AudioFile(Path(args.song)).read(streams=0, samplerate=model.samplerate, channels=CHANNELS)
    mean, spread = wave.mean(), wave.std()
    separated = apply_model(model, ((wave - mean) / spread)[None], device="cpu", split=True, progress=False)[0]
    part = (separated * spread + mean)[model.sources.index(args.stem)]
    soundfile.write(args.output, torch.clamp(part, -1, 1).T.numpy(), model.samplerate, subtype="PCM_16")

    return 0


if __name__ == "__main__":
    sys.exit(main())
