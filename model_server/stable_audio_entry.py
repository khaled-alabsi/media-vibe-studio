"""The music maker's own process for Stable Audio 3: makes one piece of music from a description and writes it as a WAV.

It runs with the Python of the environment that has `stable_audio_3` (its packages never meet this program's), started by
`music_generation_service` for each piece, so the model's memory is freed when the piece is done. The weights are read from
the Hugging Face cache of the models folder, which the caller names in the environment, and nothing is downloaded.

    <Stable Audio python> model_server/stable_audio_entry.py --model-key small-music --description "calm piano" --seconds 30 --output music.wav

Only the standard library is imported at the top: the model's packages are imported when it runs."""

from __future__ import annotations

import argparse
import sys

SAMPLE_RATE = 44100                                           # what Stable Audio 3's model overview gives as its rate


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make music from a description with Stable Audio 3.")
    parser.add_argument("--model-key", required=True, help="`small-music` or `medium`")
    parser.add_argument("--description", required=True, help="the music's style and mood")
    parser.add_argument("--seconds", type=float, required=True, help="how long the music lasts")
    parser.add_argument("--output", required=True, help="where the WAV is written")

    return parser.parse_args()


def main() -> int:
    args = _parse_arguments()
    # the model's own packages, found in the environment this program runs in
    import numpy
    import soundfile
    from stable_audio_3 import StableAudioModel

    model = StableAudioModel.from_pretrained(args.model_key)
    audio = model.generate(prompt=args.description, duration=args.seconds)
    samples = audio.detach().cpu().numpy() if hasattr(audio, "detach") else numpy.asarray(audio)
    samples = numpy.squeeze(samples).astype(numpy.float32)
    if samples.ndim == 2 and samples.shape[0] < samples.shape[1]:
        samples = samples.T                                   # the model gives (channels, samples); a file wants (samples, channels)
    soundfile.write(file=args.output, data=samples, samplerate=SAMPLE_RATE, format="WAV", subtype="PCM_16")

    return 0


if __name__ == "__main__":
    sys.exit(main())
