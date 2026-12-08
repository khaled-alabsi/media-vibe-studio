"""`mvs voice-from-recording --recording FILE --name NAME`: save the cleanest part of a long recording of one voice as the saved
voice `clone:NAME`, so the voice server on this computer can speak in it."""

from __future__ import annotations

import argparse
from pathlib import Path

from models.voice_sample_errors import VoiceSampleError
from services import saved_voice_service
from services import voice_sample_service


def add_voice_from_recording_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--recording", dest="recording", type=Path, required=True,
                        help="the sound file of one person speaking (WAV, FLAC, OGG or MP3), as long as you like; "
                             "it may hold silence and game sound")
    parser.add_argument("--name", dest="voice_name", required=True,
                        help="the name the voice is saved under: it is then spoken as `clone:NAME`")
    parser.add_argument("--seconds", dest="target_seconds", type=float, default=voice_sample_service.TARGET_SECONDS,
                        help=f"how long a sample to take (default {voice_sample_service.TARGET_SECONDS:.0f}: what "
                             f"Chatterbox reads of a sample; at most {voice_sample_service.MAX_SECONDS:.0f})")
    parser.add_argument("--output", dest="output_file", type=Path, default=None,
                        help="also write the sample to this WAV file, to listen to it")


def cmd_voice_from_recording(args: argparse.Namespace) -> int:
    """Save the sample as a voice; exit 0 when it is saved, 1 when the recording gives no sample or the name cannot be used."""

    try:
        result = voice_sample_service.make_voice_sample(recording=args.recording, target_seconds=args.target_seconds)
        wav_bytes = voice_sample_service.build_sample_wav(result=result)
        voice = saved_voice_service.save_voice(name=args.voice_name, file_name="sample.wav", content=wav_bytes)
    except (VoiceSampleError, saved_voice_service.SavedVoiceError) as refused:
        args.logger.error(f"voice-from-recording: {refused}")

        return 1
    if args.output_file:
        args.output_file.parent.mkdir(parents=True, exist_ok=True)
        args.output_file.write_bytes(wav_bytes)
    taken_text = ", ".join(f"{start:.1f} s to {end:.1f} s" for start, end in result.stretch_list)
    args.logger.info(f"saved the voice {voice}: a sample of {result.seconds:.1f} seconds taken from {taken_text} of "
                     f"{args.recording.name} (it holds {result.speech_seconds:.1f} seconds of speech), in "
                     f"{saved_voice_service.find_saved_voice_path(voice=voice)}")

    return 0
