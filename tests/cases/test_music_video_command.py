"""`mvs music-video ACTION`: each tool of a music video as a command, and `make`, the whole path from a song and the singer's clips to
the clip. Servers are stand-ins (the model server of test_video_models_server), so no model is loaded; the last case renders for
real a clip of 2 seconds at 270 x 480 and runs with `--integration`."""

from __future__ import annotations

import json
import logging
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image

from support import harness
from support import model_server_fakes

import cli
import config
from cases import test_model_server_kinds as kinds
from cases import test_video_models_server as video_server
from cli import music_video_command
from model_server.host_handles import HostHandles
from services import media_probe_service
from services import presenter_wire_service
from services import singer_clip_service

RATE = 22050


class _Messages(logging.Handler):
    """Keeps every line the command logs, so a test reads what the command said."""

    def __init__(self) -> None:
        super().__init__()
        self.line_list: list[str] = []
        self.logger = logging.getLogger(config.PLAYBOOK_NAME)
        self.logger.addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        self.line_list.append(record.getMessage())

    def text(self) -> str:
        return "\n".join(self.line_list)

    def close(self) -> None:
        self.logger.removeHandler(self)
        super().close()


def _run(argument_list: list[str]) -> tuple[int, str]:
    """Run `mvs music-video ...` and give me its exit code and everything it logged."""

    messages = _Messages()
    try:
        code = cli.main(["music-video", *argument_list])
    finally:
        messages.close()

    return code, messages.text()


def _build_click_song(path: Path,
                      seconds: float) -> Path:
    samples = np.zeros(int(RATE * seconds), dtype=np.float32)
    click = (0.6 * np.sin(2 * np.pi * 800 * np.arange(int(RATE * 0.05)) / RATE)).astype(np.float32)
    for beat in range(int(seconds * 2)):
        start = int(beat * 0.5 * RATE)
        samples[start:start + len(click)] += click
    soundfile.write(path, samples, RATE)

    return path


def test_each_action_names_what_it_needs_and_exits_1_and_the_parser_takes_every_action():
    folder = Path(tempfile.mkdtemp())
    for action, wanted in (("beats", "--song"), ("mouth", "--singing"), ("mask", "--picture"), ("shot", "--prompt"),
                           ("join", "--shots"), ("plan", "--faces"), ("render", "--spec"), ("check", "--spec"),
                           ("make", "--faces"), ("sing", "--face"), ("split-voice", "--song")):
        code, text = _run([action, "--output", str(folder / "out")])
        harness.check(f"`{action}` with no inputs exits 1 and names {wanted}", code == 1 and wanted in text, text)
    code, text = _run(["sing", "--face", str(folder / "face.png"), "--output", str(folder / "clip.mp4")])
    harness.check("`sing` needs a voice or --listening", code == 1 and "--listening" in text, text)
    harness.check("the parser takes all eleven actions", len(music_video_command.ACTION_LIST) == 11
                  and set(music_video_command.ACTION_LIST) == set(music_video_command.ACTION_RUN_DICT), "actions")


def test_beats_writes_the_songs_beats_loudness_and_planned_drops_and_plan_writes_a_spec_beside_them():
    if not harness.has_model_packages("librosa"):
        return
    folder = Path(tempfile.mkdtemp())
    song_path = _build_click_song(path=folder / "song.wav", seconds=16)
    code, text = _run(["beats", "--song", str(song_path), "--output", str(folder / "beats.json")])
    beats = json.loads((folder / "beats.json").read_text(encoding="utf-8"))
    harness.check("beats exits 0 and writes the beats, the strong beats, the loudness and the drops",
                  code == 0 and {"beats", "strong_beats", "loudness", "drops", "tempo"} <= set(beats), text)
    face_path = folder / "face.mp4"
    face_path.write_bytes(b"F")
    code, text = _run(["plan", "--song", str(song_path), "--beats", str(folder / "beats.json"), "--faces", str(face_path),
                       "--tints", "#112233", "--output", str(folder / "spec" / "my-spec.json")])
    spec = json.loads((folder / "spec" / "my-spec.json").read_text(encoding="utf-8"))
    harness.check("plan exits 0 and writes the spec the output names, with the song's beats beside it",
                  code == 0 and (folder / "spec" / "song-beats.json").is_file() and spec["beats_file"] == "song-beats.json", text)
    harness.check("the spec is tall, names the song and the face by whole paths, and takes the tint given",
                  spec["resolution"] == [1080, 1920] and Path(spec["song"]).is_absolute() and spec["faces"][0]["tint"] == "#112233"
                  and Path(spec["faces"][0]["video"]).is_absolute(), str(spec))


def test_render_of_a_wrong_spec_exits_1_and_says_each_problem():
    folder = Path(tempfile.mkdtemp())
    (folder / "spec.json").write_text(json.dumps({"song": "s.wav", "duration": 5, "fps": 25, "resolution": [1080, 1920],
                                                  "scenes": [], "faces": []}), encoding="utf-8")
    code, text = _run(["render", "--spec", str(folder / "spec.json"), "--output", str(folder / "clip.mp4")])
    harness.check("the command exits 1 and lists what is wrong", code == 1 and "wrong" in text and "scenes" in text, text)


def test_mask_cuts_the_singer_out_by_the_background_remover_and_says_so_when_nothing_can():
    folder = Path(tempfile.mkdtemp())
    picture_path = folder / "singer.png"
    Image.new("RGB", (100, 100), (200, 120, 40)).save(picture_path)
    remover = kinds._StandInRemover()
    server = kinds._build_server(HostHandles(background_removal_model_name="ben3", remove_background=remover))
    providers = kinds._Providers({"background_removal": {"url": kinds._build_url(server)}})
    try:
        with model_server_fakes.serving(server):
            code, text = _run(["mask", "--picture", str(picture_path), "--output", str(folder / "mask.png"), "--grow", "5",
                               "--soften", "2"])
    finally:
        providers.restore()
    mask = np.asarray(Image.open(folder / "mask.png"))
    harness.check("the mask is written, grey, white where the stand-in remover kept her and black where it cleared",
                  code == 0 and mask.shape == (100, 100) and mask[50, 90] == 255 and mask[50, 5] == 0, text)
    harness.check("the remover was sent the picture's bytes", len(remover.picture_list) == 1, str(len(remover.picture_list)))
    code, text = _run(["mask", "--picture", str(folder / "nothing.png"), "--output", str(folder / "none.png")])
    harness.check("a picture that is not there exits 1 in words, never as a trace", code == 1 and "music-video mask" in text, text)


def test_a_singer_mask_with_no_background_remover_named_is_refused_and_never_cut_by_silueta_defect():
    # defect: with no model server named, the mask fell back to silueta, which cut the singer's black clothes away, so the
    # scenes showed her head alone or the wall through her body
    # fix: a singer's mask, of a picture or of a clip, is cut only by the background remover BEN3, and is refused without it
    folder = Path(tempfile.mkdtemp())
    picture_path = folder / "singer.png"
    Image.new("RGB", (100, 100), (200, 120, 40)).save(picture_path)
    providers = kinds._Providers({"background_removal": {"url": ""}})
    try:
        code, text = _run(["mask", "--picture", str(picture_path), "--output", str(folder / "mask.png")])
    finally:
        providers.restore()
    harness.check("the mask is refused in words naming BEN3", code == 1 and "BEN3" in text, text)
    harness.check("no mask was written", not (folder / "mask.png").exists(), str(list(folder.iterdir())))


def test_shot_and_split_voice_and_sing_reach_their_servers_with_the_words_and_files_the_command_was_given():
    folder = Path(tempfile.mkdtemp())
    picture_path = folder / "singer.png"
    picture_path.write_bytes(b"PICTURE")
    voice_path = folder / "voice.wav"
    voice_path.write_bytes(video_server._build_song_bytes())
    shot_maker = video_server._StandInShotMaker()
    clip_maker = kinds._StandInClipMaker()
    splitter = video_server._StandInSplitter()
    handles = HostHandles(video_model_name_list=[video_server.VACE], make_video=shot_maker, make_clip=clip_maker,
                          presenter_model_name_list=["flashhead", "vidu-s3-avatar"],
                          audio_separation_model_name="htdemucs", split_voice=splitter)
    server = kinds._build_server(handles)
    shot_maker.model_lock = server.model_lock
    url = kinds._build_url(server)
    providers = kinds._Providers({"video": {"url": url}, "voice_split": {"url": url}, "presenter": {"urls": [url]}})
    try:
        with model_server_fakes.serving(server):
            shot_code, shot_text = _run(["shot", "--prompt", "She sings.", "--face", str(picture_path), "--seconds", "2",
                                         "--size", "480x832", "--output", str(folder / "shot.mp4")])
            split_code, split_text = _run(["split-voice", "--song", str(voice_path), "--output", str(folder / "vocals.wav")])
            sing_code, sing_text = _run(["sing", "--face", str(picture_path), "--voice", str(voice_path),
                                         "--output", str(folder / "sings.mp4")])
            listen_code, listen_text = _run(["sing", "--face", str(picture_path), "--listening",
                                             "--output", str(folder / "listens.mp4")])
    finally:
        providers.restore()
    harness.check("the shot is the model's clip of the words and the picture",
                  shot_code == 0 and (folder / "shot.mp4").read_bytes() == b"SHOT:She sings.|PICTURE", shot_text)
    harness.check("the voice is the splitter's WAV", split_code == 0 and (folder / "vocals.wav").read_bytes()[:4] == b"RIFF", split_text)
    harness.check("she sings with Vidu S3 Avatar and the singing words, and listens with the listening words",
                  sing_code == 0 and listen_code == 0 and clip_maker.model_list == ["vidu-s3-avatar", "vidu-s3-avatar"]
                  and clip_maker.prompt_list == [singer_clip_service.SING_PROMPT, singer_clip_service.LISTEN_PROMPT],
                  str((clip_maker.model_list, clip_maker.prompt_list, sing_text, listen_text)))
    harness.check("singing warns what Vidu's licence bans before a clip can be published",
                  "European Union" in sing_text and "South Korea" in sing_text, sing_text)
    listening_voice = clip_maker.call_list[-1]
    harness.check("the listening clip was made over a silent voice, not the song's", listening_voice[1].endswith("silence.wav"),
                  str(listening_voice))


def test_a_narrated_videos_presenter_prompt_is_vidus_own_default_so_its_clip_is_the_same_as_before_defect():
    # Defect risk: the server now hands the request's prompt to Vidu S3 Avatar, and the narrated video's client sent a prompt
    # ("The face speaks the audio") that Vidu never read, so every narrated video's clip would have changed.
    # Fix: the client's default prompt is the words Vidu used before, written in its entry script.
    entry_text = (config.PLAYBOOK_ROOT / "presenter" / "vidu_avatar_entry.py").read_text(encoding="utf-8")
    harness.check("the client's default prompt is the one in Vidu's entry script",
                  f'PROMPT = "{presenter_wire_service.PROMPT}"' in entry_text, presenter_wire_service.PROMPT)


def test_make_closes_the_mouths_plans_nothing_when_given_a_spec_and_renders_the_clip_under_the_song():
    folder = Path(tempfile.mkdtemp())
    song_path = _build_click_song(path=folder / "song.wav", seconds=4)
    voice_array = np.concatenate([0.5 * np.sin(2 * np.pi * 220 * np.arange(RATE) / RATE), np.zeros(int(RATE * 1.5)),
                                  0.5 * np.sin(2 * np.pi * 220 * np.arange(int(RATE * 1.5)) / RATE)]).astype(np.float32)
    soundfile.write(folder / "voice.wav", voice_array, RATE)
    for name, colour in (("singing", "red"), ("listening", "blue")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={colour}:s=128x128:r=25:d=4", "-c:v", "libx264",
                        "-pix_fmt", "yuv420p", str(folder / f"{name}.mp4")], check=True)
    if not harness.has_model_packages("librosa"):
        return
    (folder / "spec.json").write_text(json.dumps({
        "song": "song.wav", "beats_file": "beats.json", "start": 0, "duration": 4, "fps": 10, "resolution": [270, 480],
        "scenes": [{"kind": "show", "start": 0, "face": 0}],
        "faces": [{"video": "work/face-0-closed.mp4", "bottle": "flask", "tint": "#ff2d95"}], "drops": []}), encoding="utf-8")
    beats = {"beats": [0, 0.5, 1, 1.5], "strong_beats": [0], "loudness_step_seconds": 0.1, "loudness": [0.5] * 40}
    (folder / "beats.json").write_text(json.dumps(beats), encoding="utf-8")
    code, text = _run(["make", "--song", str(folder / "song.wav"), "--faces", str(folder / "singing.mp4"),
                       "--listening-clip", str(folder / "listening.mp4"), "--voice", str(folder / "voice.wav"),
                       "--spec", str(folder / "spec.json"), "--work-dir", str(folder / "work"),
                       "--output", str(folder / "clip.mp4")])
    facts = media_probe_service.probe_media(path=folder / "clip.mp4")
    harness.check("make exits 0, closes the mouth over the voice's silence, and renders the clip with the song under it",
                  code == 0 and "silent stretches closed" in text and facts["ok"] and facts["video"]["width"] == 270
                  and len(facts["audioStreams"]) == 1, text)
