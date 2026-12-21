"""Read the facts of a media file with ffprobe, decode it whole to prove it plays, cut still frames from it, and
measure how much a still picture holds."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

PROBE_TIMEOUT_S = 300                                         # `-count_frames` decodes the whole video: a 4-minute 1080p one passed 60 s on a busy Mac
DECODE_TIMEOUT_S = 300                                        # a full decode of a 2-minute 1080p video takes seconds
SIGNAL_PREFIX = "lavfi.signalstats."                          # how FFmpeg's picture statistics name each value


def _run_probe(path: Path,
               is_counting: bool) -> subprocess.CompletedProcess:
    count_options = ["-count_frames"] if is_counting else []

    return subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
                           *count_options, str(path)], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=PROBE_TIMEOUT_S)


def probe_media(path: Path) -> dict:
    """Give me the file's duration, its video stream (codec, size, frame rate, frames, pixel format) and audio streams."""

    # the frame count a file stores (an MP4 does) is read as it is; a file that stores none is decoded whole to count them,
    # which took 8 s for each 1080p scene of a long video
    completed = _run_probe(path=path, is_counting=False)
    if completed.returncode != 0:
        return {"ok": False, "error": completed.stderr.strip()[:400] or "ffprobe could not read the file"}
    payload = json.loads(completed.stdout)
    video = next((stream for stream in payload.get("streams", []) if stream.get("codec_type") == "video"), None)
    if video is not None and str(video.get("nb_frames", "")).isdigit():
        video["nb_read_frames"] = video["nb_frames"]
    elif video is not None:
        completed = _run_probe(path=path, is_counting=True)
        if completed.returncode != 0:
            return {"ok": False, "error": completed.stderr.strip()[:400] or "ffprobe could not read the file"}
        payload = json.loads(completed.stdout)
        video = next((stream for stream in payload.get("streams", []) if stream.get("codec_type") == "video"), None)
    audio = [stream for stream in payload.get("streams", []) if stream.get("codec_type") == "audio"]
    facts = {"ok": True, "duration": float(payload.get("format", {}).get("duration", 0.0)),
             "audioStreams": [{"codec": stream.get("codec_name"), "sampleRate": int(stream.get("sample_rate", 0)),
                               "duration": float(stream.get("duration", 0.0))} for stream in audio]}
    if video is not None:
        numerator, denominator = (int(part) for part in video.get("r_frame_rate", "0/1").split("/"))
        facts["video"] = {"codec": video.get("codec_name"), "width": video.get("width"), "height": video.get("height"),
                          "fps": numerator / denominator if denominator else 0.0,
                          "frames": int(video.get("nb_read_frames", 0)), "pixFmt": video.get("pix_fmt"),
                          "duration": float(video.get("duration", 0.0))}

    return facts


def read_clip_facts(path: Path) -> dict | None:
    """Give me a recording's `seconds`, `width` and `height` from its container, without decoding it; None when
    ffprobe cannot read it or it has no picture."""

    completed = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams",
                                "-select_streams", "v:0", str(path)], capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=PROBE_TIMEOUT_S)
    if completed.returncode != 0:
        return None
    payload = json.loads(completed.stdout)
    stream_list = payload.get("streams") or []
    seconds = float(payload.get("format", {}).get("duration") or 0.0)
    if not stream_list or seconds <= 0:
        return None

    return {"seconds": round(seconds, 2), "width": int(stream_list[0].get("width") or 0),
            "height": int(stream_list[0].get("height") or 0)}


def decode_whole(path: Path) -> str:
    """Decode every frame and sample; give me the decoder's complaints, empty when the file plays cleanly."""

    completed = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "null", "-"], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=DECODE_TIMEOUT_S)

    return completed.stderr.strip()[:1000]


def measure_brightness_range(picture: Path) -> int:
    """Give me how far the picture's darkest and brightest pixels lie apart, 0 to 255: near 0 is a blank frame."""

    completed = subprocess.run(["ffmpeg", "-v", "error", "-i", str(picture), "-vf",
                                "signalstats,metadata=mode=print:file=-", "-f", "null", "-"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=PROBE_TIMEOUT_S, check=True)
    measured_dict = dict(line.split("=", 1) for line in completed.stdout.splitlines() if line.startswith(SIGNAL_PREFIX))
    darkest = float(measured_dict[f"{SIGNAL_PREFIX}YMIN"])
    brightest = float(measured_dict[f"{SIGNAL_PREFIX}YMAX"])

    return round(brightest - darkest)


def measure_edge_brightness(video: Path,
                            is_last_frame: bool) -> float:
    """Give me the mean brightness, 0 to 255, of the video's first frame, or of its last frame when `is_last_frame`."""

    # the last tenth of a second holds the last frame; the first frame alone is read, never the whole clip
    seek_options = ["-sseof", "-0.1"] if is_last_frame else []
    frame_options = [] if is_last_frame else ["-frames:v", "1"]
    completed = subprocess.run(["ffmpeg", "-v", "error", *seek_options, "-i", str(video), *frame_options, "-vf",
                                "signalstats,metadata=mode=print:file=-", "-an", "-f", "null", "-"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace",
                               timeout=PROBE_TIMEOUT_S, check=True)
    mean_list = [float(line.split("=", 1)[1]) for line in completed.stdout.splitlines()
                 if line.startswith(f"{SIGNAL_PREFIX}YAVG=")]

    return mean_list[-1] if is_last_frame else mean_list[0]


def extract_frames(video: Path,
                   seconds: list[float],
                   out_dir: Path,
                   width: int = 960) -> list[Path]:
    """Cut one PNG per time from the video, `width` pixels wide, named by the time; give me their paths."""

    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for second in seconds:
        target = out_dir / f"t{second:07.2f}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{second:.3f}", "-i", str(video), "-frames:v", "1",
                        "-vf", f"scale={width}:-1", str(target)], check=True, timeout=PROBE_TIMEOUT_S)
        paths.append(target)

    return paths
