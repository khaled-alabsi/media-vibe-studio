"""Bring a finished sound to one loudness with a true-peak limit, in FFmpeg's two passes: the first pass measures how loud
the sound is, the second applies exactly the gain that reaches the target, with no guess made while it plays."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from models.loudness_measurement_result import LoudnessMeasurementResult
from models.loudness_target_spec import LoudnessTargetSpec

LOUDNESS_RANGE_LU = 11                                         # the widest gap between loud and quiet parts kept (EBU's upper figure for speech with music)
SILENCE_LUFS = -70.0                                           # a sound quieter than this overall is silence: loudnorm's own absolute gate
FFMPEG_TIMEOUT_S = 600


def build_measure_command(input_file: Path,
                          target: LoudnessTargetSpec) -> list[str]:
    """Give me the FFmpeg command of the first pass: it reads `input_file`, writes nothing, and prints the sound's
    loudness as JSON on its error output."""

    meter = f"loudnorm=I={target.target_lufs}:TP={target.true_peak_db}:LRA={LOUDNESS_RANGE_LU}:print_format=json"

    return ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-i", str(input_file), "-af", meter, "-f", "null", "-"]


def read_measurement(report_text: str) -> LoudnessMeasurementResult:
    """Give me the loudness that the first pass printed in `report_text` (FFmpeg's error output): the JSON object it
    prints last."""

    printed = json.loads(report_text[report_text.rindex("{"):report_text.rindex("}") + 1])

    return LoudnessMeasurementResult(integrated_lufs=float(printed["input_i"]), true_peak_db=float(printed["input_tp"]),
                                     range_lu=float(printed["input_lra"]),
                                     threshold_lufs=float(printed["input_thresh"]),
                                     offset_db=float(printed["target_offset"]))


def build_apply_command(input_file: Path,
                        output_file: Path,
                        measurement: LoudnessMeasurementResult,
                        target: LoudnessTargetSpec) -> list[str]:
    """Give me the FFmpeg command of the second pass: it gives `output_file` the gain that takes the sound `measurement`
    describes to the target, one steady gain over the whole sound (`linear`), held under the true-peak limit, at the
    target's rate."""

    applied = (f"loudnorm=I={target.target_lufs}:TP={target.true_peak_db}:LRA={LOUDNESS_RANGE_LU}:"
               f"measured_I={measurement.integrated_lufs}:measured_TP={measurement.true_peak_db}:"
               f"measured_LRA={measurement.range_lu}:measured_thresh={measurement.threshold_lufs}:"
               f"offset={measurement.offset_db}:linear=true:print_format=summary")

    return ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-v", "error", "-y", "-i", str(input_file), "-af", applied,
            "-ar", str(target.rate), str(output_file)]


def _run(command: list[str],
         what: str) -> str:
    completed = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=FFMPEG_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg could not {what}: {completed.stderr.strip()[-600:]}")

    return completed.stderr


def normalise_loudness(input_file: Path,
                       output_file: Path,
                       target: LoudnessTargetSpec) -> LoudnessMeasurementResult:
    """Give me what the sound in `input_file` measured before, after writing `output_file`: the same sound at the
    target's rate, as loud overall as the target with no true peak above its limit. A silent sound is written at its own
    level."""

    measurement = read_measurement(report_text=_run(command=build_measure_command(input_file=input_file, target=target),
                                                    what="measure the loudness"))
    if measurement.integrated_lufs < SILENCE_LUFS:
        _run(command=["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(input_file), "-ar", str(target.rate),
                      str(output_file)], what="write the silent sound")
        return measurement
    _run(command=build_apply_command(input_file=input_file, output_file=output_file, measurement=measurement,
                                     target=target),
         what="set the loudness")

    return measurement
