"""The music maker's own process: ACE-Step 1.5 makes one piece of instrumental music from a description and writes it as a WAV.

It runs with the Python of ACE-Step's own environment (its packages never meet this program's), started by
`music_generation_service` for each piece, so the model's memory is freed when the piece is done. It reads the model's
files from the `checkpoints` folder of the ACE-Step folder it is given and downloads nothing.

    <ACE-Step python> model_server/acestep_entry.py --acestep-dir <code folder> --description "calm piano" --seconds 10 \
        --output music.wav [--project-root <folder with checkpoints>]

Only the standard library is imported at the top: ACE-Step's code is found once its folder is on the path."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

DIT_NAME = "acestep-v15-turbo"                                # the checkpoint folder of the 2B turbo model: 8 steps, no guidance
SEED = 7                                                      # the same description and length make the same music


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Make instrumental music from a description with ACE-Step 1.5.")
    parser.add_argument("--acestep-dir", required=True, help="the ACE-Step folder that holds its code (`acestep/`)")
    parser.add_argument("--project-root", help="the folder whose `checkpoints` folder holds the weights; the ACE-Step "
                                               "folder itself when none is given")
    parser.add_argument("--description", required=True, help="the music's style and mood")
    parser.add_argument("--seconds", type=float, required=True, help="how long the music lasts")
    parser.add_argument("--output", required=True, help="where the WAV is written")

    return parser.parse_args()


def main() -> int:
    args = _parse_arguments()
    acestep_dir = Path(args.acestep_dir)
    sys.path.insert(0, str(acestep_dir))
    # ACE-Step's own modules, found through the folder just put on the path
    from acestep.handler import AceStepHandler
    from acestep.inference import GenerationConfig, GenerationParams, generate_music

    handler = AceStepHandler()
    status, is_ready = handler.initialize_service(project_root=args.project_root or str(acestep_dir), config_path=DIT_NAME,
                                                  device="auto")
    if not is_ready:
        print(f"ACE-Step did not start: {status}", file=sys.stderr)

        return 1
    params = GenerationParams(caption=args.description, lyrics="[Instrumental]", instrumental=True,
                              duration=args.seconds, inference_steps=8, seed=SEED, thinking=False)
    config = GenerationConfig(batch_size=1, audio_format="wav", use_random_seed=False, seeds=[SEED])
    result = generate_music(handler, None, params, config, save_dir=str(Path(args.output).parent))
    if not result.success:
        print(f"ACE-Step made no music: {result.error}", file=sys.stderr)

        return 1
    shutil.move(result.audios[0]["path"], args.output)

    return 0


if __name__ == "__main__":
    sys.exit(main())
