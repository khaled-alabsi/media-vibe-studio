"""The draft version of a video with a presenter: her clip is her still portrait held for the scene's length, made with
no presenter model and no GPU, and `run --resume --presenter-final` makes the animated clips and assembles again while
everything else is kept. The owner asked for it because the avatar takes hours and a video is changed many times first:
"in phase one, we create the whole video with just a photo instead of the avatar ... when everything is okay, the final
version animates the avatar". The avatar model is faked: no test loads it."""

import argparse
import contextlib
import io
import json
import logging
import shutil
import tempfile
from pathlib import Path

import cv2
import numpy as np
import soundfile

from support import fixtures as fx
from support import harness

import cli
import config
from agent_client.attempt_budget import AttemptBudget
from cli import run_command
from graph.nodes import finalize_run_node
from models import presenter_stage
from models.run_context import RunContext
from models.run_identity import RunIdentity
from services import agenda_return_service
from services import image_generation_service
from services import machine_host_service
from services import media_probe_service
from services import phase_file_service
from services import presenter_service
from services import run_input_service
from services import video_assembly_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore

SECONDS = 2.5
RATE = 24000


def _parse(*words: str) -> argparse.Namespace:
    args = cli.build_parser().parse_args(["run", *words])
    args.logger = logging.getLogger("presenter-draft")

    return args


def _write_narration(root: Path,
                     slug: str) -> Path:
    audio = root / "03_audio" / slug / "scene.wav"
    audio.parent.mkdir(parents=True)
    soundfile.write(audio, np.zeros(int(SECONDS * RATE), dtype=np.float32), RATE)

    return audio


def _read_clip(clip_path: Path) -> tuple[float, tuple[int, int], np.ndarray]:
    """Give me a clip's length in seconds, its (width, height) and its first frame."""

    video = cv2.VideoCapture(str(clip_path))
    try:
        frames = video.get(cv2.CAP_PROP_FRAME_COUNT)
        fps = video.get(cv2.CAP_PROP_FPS)
        size = (int(video.get(cv2.CAP_PROP_FRAME_WIDTH)), int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)))
        _read, first_frame = video.read()
    finally:
        video.release()

    return frames / fps, size, first_frame


class _NoModelCalls:
    """Stands in for every way a talking clip is made: the avatar model here, the GPU read, and every other machine. Any
    call is counted, and the clip maker writes a red clip as long as the narration, as the real one does."""

    def __init__(self) -> None:
        self.call_list: list[str] = []
        self._saved: list[tuple[object, str, object]] = []

    def _fake(self, name: str):
        def called(*arguments, **options):
            self.call_list.append(name)
            raise AssertionError(f"{name} was called")
        return called

    def __enter__(self) -> "_NoModelCalls":
        def make_red_clip(face_path: Path, audio_path: Path, output_path: Path) -> None:
            self.call_list.append("clip maker")
            samples, rate = soundfile.read(audio_path)
            import subprocess
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                            f"color=c=0xFF0000:s=64x64:r=30:d={len(samples) / rate}", "-c:v", "libx264", "-pix_fmt",
                            "yuv420p", str(output_path)], check=True)

        self.previous_maker = presenter_service.set_clip_maker(make_red_clip)
        for module, name in ((image_generation_service, "read_machine_state"),
                             (machine_host_service, "run_program_on_host"), (machine_host_service, "run_main_command"),
                             (machine_host_service, "copy_to_host"), (machine_host_service, "copy_into_host_folder")):
            self._saved.append((module, name, getattr(module, name)))
            setattr(module, name, self._fake(f"{module.__name__}.{name}"))

        return self

    def __exit__(self, *exception_info) -> None:
        presenter_service.set_clip_maker(self.previous_maker)
        for module, name, original in self._saved:
            setattr(module, name, original)


def _load_run_context(root: Path) -> RunContext:
    paths = fx.make_paths(root)
    run_dir = root / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    store = RunStore.create(run_dir / "run.json",
                            RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                                        output_root=str(paths.output_root)),
                            budgets={"maxAttempts": 2}, models=[])

    return RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store,
                      run_dir=run_dir, log=logging.getLogger("presenter-draft-run"), budget=AttemptBudget(10, 30, 40, 60),
                      ignore=IgnoreList(), is_dry_run=True)


def test_the_draft_clip_is_the_still_portrait_as_long_as_the_narration_and_calls_no_model():
    root = Path(tempfile.mkdtemp())
    audio = _write_narration(root, "s02-a")
    face = presenter_service.find_face("young-woman")
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []
    previous_nvidia, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    try:
        with _NoModelCalls() as watch:
            clip = presenter_service.build_scene_clip(face, audio, root / "presenter", is_still=True)
            made_at = clip.stat().st_mtime_ns
            again = presenter_service.build_scene_clip(face, audio, root / "presenter", is_still=True)
    finally:
        config.settings.image.hosts, config.settings.presenter.hosts = previous_hosts, previous_nvidia
    harness.check("no presenter model, no GPU read and no other machine was used", watch.call_list == [],
                  str(watch.call_list))
    seconds, size, first_frame = _read_clip(clip)
    harness.check("the clip is as long as the narration", abs(seconds - SECONDS) < 0.1, f"{seconds} s")
    harness.check("the clip is the portrait's size", size == (512, 512), str(size))
    portrait = cv2.resize(cv2.imread(str(face), cv2.IMREAD_COLOR), (512, 512), interpolation=cv2.INTER_AREA)
    difference = float(np.abs(first_frame.astype(np.int16) - portrait.astype(np.int16)).mean())
    harness.check("its frame is the face's portrait", difference < 8, f"mean difference {difference:.1f} of 255")
    harness.check("it is kept, so a second call reads it", again == clip and clip.stat().st_mtime_ns == made_at,
                  f"{again}")
    animated = presenter_service.find_scene_clip_path(face_path=face, audio_path=audio, cache_dir=root / "presenter")
    harness.check("it never takes the name of the animated clip", clip != animated and clip.name.endswith("-still.mp4"),
                  f"{clip.name} {animated.name}")


def test_a_draft_shows_her_talking_where_the_talking_clip_is_already_made():
    # The owner, after a draft was assembled with her still portrait while four scenes' talking clips were made:
    # "send the talking faces in it, that already done". A draft uses a scene's talking clip when it exists.
    root = Path(tempfile.mkdtemp())
    audio = _write_narration(root, "s03-a")
    face = presenter_service.find_face("young-woman")
    talking = presenter_service.find_scene_clip_path(face_path=face, audio_path=audio, cache_dir=root / "presenter")
    talking.parent.mkdir(parents=True, exist_ok=True)
    talking.write_bytes(b"a talking clip made earlier")
    with _NoModelCalls() as watch:
        clip = presenter_service.build_scene_clip(face, audio, root / "presenter", is_still=True)
    harness.check("the draft takes the talking clip already made", clip == talking, f"{clip}")
    harness.check("no presenter model was called for it", watch.call_list == [], str(watch.call_list))


def test_a_face_the_library_keeps_only_as_its_listening_clip_is_drawn_from_that_clips_first_frame():
    root = Path(tempfile.mkdtemp())
    faces_dir = root / "faces"
    faces_dir.mkdir()
    shutil.copyfile(presenter_service.FACES_DIR / "young-woman-listening.mp4", faces_dir / "ghost-listening.mp4")
    audio = _write_narration(root, "s02-a")
    previous_dir, presenter_service.FACES_DIR = presenter_service.FACES_DIR, faces_dir
    try:
        face = presenter_service.find_draft_face("ghost")
        clip = presenter_service.build_still_clip(face, audio, root / "presenter")
    finally:
        presenter_service.FACES_DIR = previous_dir
    seconds, size, _first_frame = _read_clip(clip)
    harness.check("the listening clip stands in for the missing portrait", face.name == "ghost-listening.mp4", str(face))
    harness.check("its still clip is as long as the narration", abs(seconds - SECONDS) < 0.1 and size[0] == 512,
                  f"{seconds} s {size}")


def _build_for_stage(root: Path,
                     stage: str) -> tuple[dict, str, list[str]]:
    """Give me what the assembly's presenter step makes for one scene in `stage`: its clips, the reason none, and the
    calls of every way a talking clip is made."""

    ctx = _load_run_context(root)
    scene_dir = root / "scene-s02-a"
    scene_dir.mkdir(exist_ok=True)
    (scene_dir / "timeline.json").write_text(json.dumps({"template": "motion"}), encoding="utf-8")
    _write_narration(ctx.paths.output_root, "s02-a")
    clips = [{"slug": "s02-a", "path": str(scene_dir / "video.mp4"), "isFallback": False}]
    timing = {"scenes": [{"slug": "s02-a", "audio": "03_audio/s02-a/scene.wav"}]}
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []
    previous_nvidia, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    try:
        with _NoModelCalls() as watch:
            # a talking clip may be made here only when memory is free: the draft must not even ask
            image_generation_service.read_machine_state = lambda: _free_memory(watch)
            with contextlib.redirect_stdout(io.StringIO()):
                presenter_clips, reason = finalize_run_node._build_presenter_clips(
                    ctx, clips, timing, {"presenter": "young-woman", "presenterStage": stage})
    finally:
        config.settings.image.hosts, config.settings.presenter.hosts = previous_hosts, previous_nvidia

    return presenter_clips, reason, list(watch.call_list)


def _free_memory(watch: _NoModelCalls):
    from models.image_model_spec import MachineStateSnapshot
    watch.call_list.append("read_machine_state")

    return MachineStateSnapshot(is_language_model_loaded=False, unused_memory_gb=40.0,
                                installed_model_names=frozenset())


def test_the_draft_assembly_gives_each_spoken_scene_a_still_clip_and_the_final_gives_it_the_animated_one():
    draft_clips, draft_reason, draft_calls = _build_for_stage(Path(tempfile.mkdtemp()), presenter_stage.DRAFT)
    harness.check("the draft makes one still clip for the scene and says nothing is missing",
                  list(draft_clips) == ["s02-a"] and draft_clips["s02-a"].endswith("-still.mp4") and draft_reason == "",
                  f"{draft_clips} {draft_reason}")
    harness.check("the draft asks neither the avatar model nor the GPU", draft_calls == [] , str(draft_calls))
    final_clips, final_reason, final_calls = _build_for_stage(Path(tempfile.mkdtemp()), presenter_stage.FINAL)
    harness.check("the final makes the talking clip with the avatar model",
                  list(final_clips) == ["s02-a"] and not final_clips["s02-a"].endswith("-still.mp4")
                  and final_reason == "" and final_calls == ["read_machine_state", "clip maker"],
                  f"{final_clips} {final_calls}")
    old_clips, _reason, old_calls = _build_for_stage(Path(tempfile.mkdtemp()), "")
    harness.check("a run input that names no version of her is not a draft",
                  not old_clips["s02-a"].endswith("-still.mp4") and old_calls == ["read_machine_state", "clip maker"],
                  f"{old_calls}")


def test_the_final_step_makes_only_her_clips_and_keeps_the_scenes_and_the_critics_review():
    # the draft is assembled and judged once; `--presenter-final` assembles again with her talking clips: the scenes are
    # not drawn again (chalkboard lessons), the final critic is not asked again, and the draft's still clips stay
    root = Path(tempfile.mkdtemp())
    ctx = _load_run_context(root)
    scene_dir = root / "scene-s02-a"
    scene_dir.mkdir()
    (scene_dir / "timeline.json").write_text(json.dumps({"template": "motion"}), encoding="utf-8")
    _write_narration(ctx.paths.output_root, "s02-a")
    clip_list = [{"slug": "s02-a", "path": str(scene_dir / "video.mp4"), "isFallback": False}]
    timing = {"scenes": [{"slug": "s02-a", "audio": "03_audio/s02-a/scene.wav", "animations": []}]}
    ctx.paths.loop_items.write_text("{}", encoding="utf-8")
    run_input = {"outputKind": "video", "outputFile": str(root / "talk.mp4"), "hasCaptions": True,
                 "presenter": "young-woman", "presenterStage": presenter_stage.DRAFT}
    seen = {"review": 0, "lay": 0, "assembled": []}

    def assemble(clips, timing_, output_root, output_file, settings):
        seen["assembled"].append(dict(settings.presenter_clips))

        return {"scenes": [], "totalSeconds": 2.5, "cueCount": 0, "video": str(output_file), "subtitles": ""}

    replaced = [(finalize_run_node, "_draw_chalkboard_scenes_again", lambda ctx_: seen.update(lay=seen["lay"] + 1)),
                (finalize_run_node, "_collect_clips", lambda ctx_, timing_: clip_list),
                (finalize_run_node, "_review_and_repair", lambda ctx_, clips, timing_: seen.update(review=seen["review"] + 1)),
                (finalize_run_node, "_build_character_clips", lambda ctx, clips, timing, run_input: ({}, "")),
                (agenda_return_service, "insert_returns", lambda clips, outline, work_dir, log: clips),
                (video_assembly_service, "assemble_video", assemble),
                (media_probe_service, "probe_media", lambda path: {}),
                (media_probe_service, "decode_whole", lambda path: [])]
    saved = [(module, name, getattr(module, name)) for module, name, _new in replaced]
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []
    previous_nvidia, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    try:
        for module, name, new in replaced:
            setattr(module, name, new)
        with _NoModelCalls() as watch:
            image_generation_service.read_machine_state = lambda: _free_memory(watch)
            with contextlib.redirect_stdout(io.StringIO()):
                draft_report = finalize_run_node._assemble_video(ctx, timing, run_input)
                phase_file_service.write_phase_file(ctx.paths, finalize_run_node.PHASE_NUMBER, draft_report)
                draft_calls = list(watch.call_list)
                final_report = finalize_run_node._assemble_video(ctx, timing,
                                                                 {**run_input, "presenterStage": presenter_stage.FINAL})
    finally:
        for module, name, original in saved:
            setattr(module, name, original)
        config.settings.image.hosts, config.settings.presenter.hosts = previous_hosts, previous_nvidia
    harness.check("the draft report says the presenter is a still photo and the final's that it is animated",
                  draft_report["presenterStage"] == presenter_stage.DRAFT
                  and final_report["presenterStage"] == presenter_stage.FINAL,
                  f"{draft_report['presenterStage']} {final_report['presenterStage']}")
    harness.check("the draft called no talking-clip maker", "clip maker" not in draft_calls, str(draft_calls))
    harness.check("the final made exactly one talking clip, for the one scene", watch.call_list.count("clip maker") == 1,
                  str(watch.call_list))
    harness.check("the scenes were laid and the final critic asked once, in the draft only",
                  seen["lay"] == 1 and seen["review"] == 1, str(seen))
    draft_clip, final_clip = seen["assembled"][0]["s02-a"], seen["assembled"][1]["s02-a"]
    harness.check("the final replaced the still clip by the talking one and left the still clip on disk",
                  draft_clip.endswith("-still.mp4") and not final_clip.endswith("-still.mp4")
                  and Path(draft_clip).is_file() and Path(final_clip).is_file(), f"{draft_clip} {final_clip}")


def test_a_new_run_is_a_draft_and_presenter_final_makes_the_final_version_from_the_same_folder():
    root = Path(tempfile.mkdtemp())
    args = _parse("--topic", "how a queue works", "--output", str(root / "a.mp4"))
    paths = run_command.resolve_paths(args)
    run_input, _reason = run_command._resolve_run_input(paths, args)
    harness.check("a new video with a presenter is a draft by the setting presenter.defaultStage",
                  run_input["presenterStage"] == presenter_stage.DRAFT
                  and config.settings.presenter.default_stage == presenter_stage.DRAFT, str(run_input))
    args = _parse("--topic", "how a queue works", "--output", str(root / "b.mp4"), "--presenter-final")
    run_input, _reason = run_command._resolve_run_input(run_command.resolve_paths(args), args)
    harness.check("a new run with --presenter-final skips the draft", run_input["presenterStage"] == presenter_stage.FINAL,
                  str(run_input))

    # the draft's assembly is on disk: phase 6 is complete and its report says draft
    ctx = _load_run_context(Path(tempfile.mkdtemp()))
    phase_file_service.write_phase_file(ctx.paths, finalize_run_node.PHASE_NUMBER,
                                        {"presenterStage": presenter_stage.DRAFT, "video": "talk.mp4"})
    ctx.store.set_phase("finalize", "complete")
    harness.check("a plain resume leaves the finished draft alone", ctx.store.get_phase("finalize") == "complete")
    args = _parse("--output", str(root / "a.mp4"), "--resume", "--presenter-final")
    resumed_input, _reason = run_command._resolve_run_input(paths, args)
    harness.check("--presenter-final on a resume makes the folder's run final",
                  resumed_input["presenterStage"] == presenter_stage.FINAL
                  and run_input_service.read_run_input(paths.output_root)["presenterStage"] == presenter_stage.FINAL,
                  str(resumed_input))
    harness.check("it makes only the assembly due again", run_command._reset_assembly_for_final(ctx.paths, ctx.store)
                  and ctx.store.get_phase("finalize") == "pending", ctx.store.get_phase("finalize"))
    ctx.store.set_phase("finalize", "complete")
    phase_file_service.write_phase_file(ctx.paths, finalize_run_node.PHASE_NUMBER,
                                        {"presenterStage": presenter_stage.FINAL, "video": "talk.mp4"})
    harness.check("a finished final video is not made again", not run_command._reset_assembly_for_final(ctx.paths, ctx.store)
                  and ctx.store.get_phase("finalize") == "complete")


def test_the_runs_last_line_says_which_version_it_made_and_how_to_get_the_final():
    root = Path(tempfile.mkdtemp())
    ctx = _load_run_context(root)
    video = ctx.paths.output_root / "talk.mp4"
    for stage in (presenter_stage.DRAFT, presenter_stage.FINAL):
        phase_file_service.write_phase_file(ctx.paths, finalize_run_node.PHASE_NUMBER,
                                            {"presenterStage": stage, "video": str(video), "notWhole": []})
        lines = _RecordList()
        ctx.log.addHandler(lines)
        ctx.log.setLevel(logging.INFO)
        try:
            run_command._report_run(ctx, ctx.store, {"phases": {"finalize": "complete"}, "written": []})
        finally:
            ctx.log.removeHandler(lines)
        stage_lines = [line for line in lines.line_list if line.startswith(("draft:", "final:"))]
        expected = presenter_stage.DRAFT_LINE if stage == presenter_stage.DRAFT else presenter_stage.FINAL_LINE
        harness.check(f"a {stage} run says '{expected}'", len(stage_lines) == 1 and stage_lines[0].startswith(expected),
                      str(lines.line_list[-3:]))
        if stage == presenter_stage.DRAFT:
            harness.check("and the command that makes the final version", "--resume --presenter-final" in stage_lines[0],
                          stage_lines[0])


class _RecordList(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.line_list: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.line_list.append(record.getMessage())
