"""The scenes of one video, joined when they were drawn on different machines: every picture of every scene is in the finished video."""

import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from support import harness

from models import video_format
from models.assembly_settings import AssemblySettings
from services import media_probe_service
from services import video_assembly_service

SCENE_SECONDS = 2.0
FRAME_RATE = 30


def _write_scene(root: Path, slug: str, colour_matrix: str) -> dict:
    """Give me the timing of a silent scene whose clip names `colour_matrix` as its colours' matrix, as another machine's FFmpeg writes it."""

    scene_dir, audio_dir = root / "05_scenes" / slug, root / "03_audio" / slug
    scene_dir.mkdir(parents=True)
    audio_dir.mkdir(parents=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s=1080x1920:r={FRAME_RATE}:d={SCENE_SECONDS}",
                    "-vf", f"format=yuv420p,setparams=colorspace={colour_matrix}", "-c:v", "libx264", "-preset", "ultrafast",
                    str(scene_dir / "video.mp4")], check=True, timeout=120)
    soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * SCENE_SECONDS), dtype=np.float32), 24000)

    return {"slug": slug, "duration": SCENE_SECONDS, "sampleRate": 24000, "audio": f"03_audio/{slug}/scene.wav",
            "animations": [{"index": 1, "start": 0.0, "end": SCENE_SECONDS - 0.2, "text": f"Scene {slug}."}]}


def test_scenes_drawn_on_two_machines_keep_every_picture_defect():
    # Defect: a video joined from scenes drawn on two machines had its whole sound and only a third of its pictures: the clips differ in a
    # colour tag (their chroma place, which FFmpeg 9.1 watches and 9.0 does not; the matrix used here is watched by both), FFmpeg started
    # its filters again at each change, and the held ending dropped every later picture.
    # Fix: the joined clips are read with FFmpeg's filters kept running.
    root = Path(tempfile.mkdtemp())
    scene_list = [_write_scene(root=root, slug=slug, colour_matrix=matrix) for slug, matrix in (("s1", "bt470bg"), ("s2", "bt709"), ("s3", "bt470bg"))]
    clip_list = [{"slug": scene["slug"], "path": str(root / "05_scenes" / scene["slug"] / "video.mp4")} for scene in scene_list]
    video_assembly_service.assemble_video(clip_list, {"language": "en", "scenes": scene_list}, root, root / "out.mp4",
                                          AssemblySettings(is_burning_captions=True, video_format_name=video_format.SHORTS))
    frame_count = media_probe_service.probe_media(root / "out.mp4")["video"]["frames"]
    expected = round((len(scene_list) * SCENE_SECONDS + video_assembly_service.ENDING_HOLD_S) * FRAME_RATE)
    harness.check("the video holds the pictures of all scenes and of its held ending", abs(frame_count - expected) <= 2,
                  f"{frame_count} pictures, expected {expected}")
