"""`mvs music-video ACTION`: the tools that build a music video, one at a time, and the whole path from a song to the clip.

  beats        read a song's beats, loudness and drops into a beats file
  split-voice  split the song's voice from its music on the model server (`providers.voice_split.url`, Demucs)
  sing         make the singer's face sing the voice (Vidu S3 Avatar, `providers.presenter.urls`); `--listening` makes her
               listen with her mouth closed over a silent voice
  mouth        close the singer's mouth wherever the voice is silent
  mask         cut the singer out of a picture as a mask (the background remover: BEN3 on a model server, else silueta)
  shot         make a video shot from words and, for VACE, a reference picture of the singer (`providers.video.url`)
  join         join video shots into one tall clip under the song, cut from shot to shot on the song's strong beats
  plan         write a first clip spec from a song's beats and the singer's clips
  render       render a clip spec: every frame of the music clip page, the song under it unchanged
  check        render a short check of a clip spec before the whole clip: a few seconds at the start, the middle and the
               end of every scene and at every drop, one after another, with a list of what each stretch shows
  make         the whole path: beats, the voice split, the mouths closed, the spec, the render

Each action prints one line saying what it wrote."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from models.model_endpoint_errors import ModelEndpointError
from models.music_clip_errors import MusicClipRenderError
from models.music_clip_errors import MusicClipSpecError
from models.video_generation_errors import VideoNotMadeError
from models.video_shot_request import VideoShotRequest
from PIL import Image
from services import image_cutout_service
from services import music_clip_render_service
from services import music_clip_spec_service
from services import singer_clip_service
from services import singer_mask_service
from services import shot_join_service
from services import singer_mouth_service
from services import song_beats_service
from services import video_generation_service
from services import video_generation_wire_service
from services import voice_split_wire_service

ACTION_LIST = ["beats", "split-voice", "sing", "mouth", "mask", "shot", "join", "plan", "render", "check", "make"]
VOICE_FILE_NAME = "voice.wav"
BEATS_FILE_NAME = "song-beats.json"
SPEC_FILE_NAME = "clip-spec.json"
LISTENING_SECONDS = 12.0                                      # the listening clip's length, looped forward and backward


def add_music_video_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("action", choices=ACTION_LIST, help="what to do; see `mvs music-video --help`")
    parser.add_argument("--song", type=Path, help="the song's sound file (beats, split-voice, join, plan, make)")
    parser.add_argument("--output", type=Path, help="the file to write (every action but make's folder)")
    parser.add_argument("--work-dir", dest="work_dir", type=Path,
                        help="the folder the work is kept in (render, check, make); default: beside the output")
    parser.add_argument("--voice", type=Path, help="the song's voice alone, a WAV (sing, mouth, make)")
    parser.add_argument("--face", type=Path, help="the singer's picture (sing, shot)")
    parser.add_argument("--listening", action="store_true",
                        help="sing: make her listen with her mouth closed over a silent voice (no --voice)")
    parser.add_argument("--singing", type=Path, help="mouth: the face singing the whole song")
    parser.add_argument("--listening-clip", dest="listening_clip", type=Path,
                        help="mouth, make: the same face with her mouth closed, a short clip")
    parser.add_argument("--score", type=Path,
                        help="mouth, make: the song's ABC score (ACE Music's --abc); her mouth also closes wherever its "
                             "singing voice rests 1.5 s or more, where no words are sung")
    parser.add_argument("--picture", type=Path, help="mask: the picture her clip was made from, for a still mask")
    parser.add_argument("--clip", type=Path,
                        help="mask: her singing clip, for a mask clip that follows her (an .mp4; no ring of the clip's backdrop)")
    parser.add_argument("--grow", type=int, default=None,
                        help=f"mask: pixels the mask reaches past her (default {singer_mask_service.GROW_PIXELS} for a picture, "
                             f"{singer_mask_service.CLIP_GROW_PIXELS} for a clip)")
    parser.add_argument("--soften", type=int, default=singer_mask_service.SOFTEN_PIXELS,
                        help="mask: pixels its edge fades over")
    parser.add_argument("--model", default=video_generation_service.VACE_MODEL.name,
                        help="shot: the video model, by the name `GET /v1/models` lists")
    parser.add_argument("--prompt", help="shot: what the shot shows, in words")
    parser.add_argument("--negative-prompt", dest="negative_prompt", default="", help="shot: what it must not show")
    parser.add_argument("--seconds", type=float, default=video_generation_service.MAX_SECONDS, help="shot: its length")
    parser.add_argument("--size", default=video_generation_service.DEFAULT_SIZE, help="shot: its size, `480x832`")
    parser.add_argument("--seed", type=int, default=video_generation_service.DEFAULT_SEED, help="shot: its seed")
    parser.add_argument("--model-path", dest="model_path", type=Path,
                        help="shot: a file or folder of the model's weights ON THE SERVER'S MACHINE, used instead of "
                             "the models folder's")
    parser.add_argument("--shots", type=Path, nargs="+", help="join: the video shots, in the order they play")
    parser.add_argument("--song-start", dest="song_start", type=float, default=0.0,
                        help="join: the second of the song the clip starts at (default the song's start)")
    parser.add_argument("--max-seconds", dest="max_seconds", type=float, default=None,
                        help="join: the longest the clip may last (default as long as the shots and the song allow)")
    parser.add_argument("--faces", type=Path, nargs="+", help="plan, make: the singer's clips, one to a scene in turn")
    parser.add_argument("--tints", nargs="+", help="plan, make: the colour of each face's glass, `#ff2d95`")
    parser.add_argument("--beats", type=Path, help="plan, join: a beats file `beats` wrote (else the song is read)")
    parser.add_argument("--picture-bar", dest="picture_bar", type=Path, help="plan, make: a real bar behind the bar scene")
    parser.add_argument("--picture-street", dest="picture_street", type=Path, help="plan, make: a real street behind the roll")
    parser.add_argument("--drops", type=int, default=music_clip_spec_service.MAX_DROP_COUNT,
                        help="beats, plan, make: how many of the song's loudest jumps get an effect")
    parser.add_argument("--spec", type=Path, help="render, check, make: a clip spec to use instead of a planned one")
    parser.add_argument("--stills", type=float, nargs="*", default=[], help="render, make: seconds to also write a picture of")


def _require(args: argparse.Namespace,
             name_list: list[str]) -> str | None:
    """Give me what is missing from the command line for the action, in words, or None when nothing is."""

    missing_list = [f"--{name.replace('_', '-')}" for name in name_list if not getattr(args, name)]

    return f"`music-video {args.action}` needs {', '.join(missing_list)}" if missing_list else None


def _write_json(path: Path,
                content: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent=1), encoding="utf-8")


def _run_beats(args: argparse.Namespace) -> int:
    song_dict = song_beats_service.read_song(song_path=args.song)
    song_dict["drops"] = song_beats_service.build_drop_effects(
        drop_second_list=song_beats_service.find_drops(song_dict=song_dict, count=args.drops))
    _write_json(path=args.output, content=song_dict)
    args.logger.info(f"{len(song_dict['beats'])} beats at {song_dict['tempo']} a minute over {song_dict['seconds']} s, "
                     f"{len(song_dict['drops'])} drops -> {args.output}")

    return 0


def _run_split_voice(args: argparse.Namespace) -> int:
    voice_split_wire_service.split_voice(song_path=args.song, part_path=args.output)
    args.logger.info(f"the voice of {args.song.name} -> {args.output}")

    return 0


def _run_sing(args: argparse.Namespace) -> int:
    args.logger.warning(f"Vidu S3 Avatar's licence: {singer_clip_service.VIDU_CONDITIONS}")
    if args.listening:
        singer_clip_service.make_listening_clip(face_path=args.face, clip_path=args.output, seconds=LISTENING_SECONDS)
        args.logger.info(f"her listening, {LISTENING_SECONDS:g} s -> {args.output}")
    else:
        singer_clip_service.make_singing_clip(face_path=args.face, voice_path=args.voice, clip_path=args.output)
        args.logger.info(f"her singing {args.voice.name} -> {args.output}")

    return 0


def _run_mouth(args: argparse.Namespace) -> int:
    result = singer_mouth_service.close_mouths(singing_path=args.singing,
                                               listening_path=args.listening_clip,
                                               voice_path=args.voice,
                                               output_path=args.output,
                                               score_path=args.score)
    args.logger.info(f"{result['silent_spans']} silent stretches, {result['silent_seconds']} s, closed over "
                     f"{result['frames']} frames -> {args.output}")

    return 0


def _cut_out_whole(picture: Image.Image) -> Image.Image | None:
    return image_cutout_service.build_server_cutout(image=picture.convert("RGB"))


def _run_mask(args: argparse.Namespace) -> int:
    # silueta cut the singer's black clothes away on her dark backdrop (her head alone in a car, a wall through her body),
    # so a singer's mask is cut by BEN3 only
    if not image_cutout_service.is_server_named():
        args.logger.error("music-video mask: a singer's mask needs the background remover BEN3: name its model server in "
                          "`providers.background_removal.url` (`mvs-sp serve-models` serves it); silueta cuts dark clothes away")

        return 1
    if args.clip:
        grow_pixels = singer_mask_service.CLIP_GROW_PIXELS if args.grow is None else args.grow
        try:
            mask_count = singer_mask_service.build_singer_mask_clip(clip_path=args.clip,
                                                                    output_path=args.output,
                                                                    cut_out=_cut_out_whole,
                                                                    grow_pixels=grow_pixels,
                                                                    soften_pixels=args.soften)
        except ValueError as refused:                        # a picture nothing could cut out, or no picture at all
            args.logger.error(f"music-video mask: {refused}")

            return 1
        args.logger.info(f"mask clip of {mask_count} masks -> {args.output}")

        return 0
    with Image.open(args.picture) as picture:
        cutout = _cut_out_whole(picture=picture)
    if cutout is None:
        args.logger.error("music-video mask: the background remover BEN3 gave no cut-out of the picture")

        return 1
    grow_pixels = singer_mask_service.GROW_PIXELS if args.grow is None else args.grow
    mask = singer_mask_service.build_singer_mask(cutout=cutout, grow_pixels=grow_pixels, soften_pixels=args.soften)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    mask.save(args.output)
    args.logger.info(f"mask {mask.width} x {mask.height} -> {args.output}")

    return 0


def _run_shot(args: argparse.Namespace) -> int:
    width, height = video_generation_service.parse_size(size=args.size)
    shot = VideoShotRequest(model=args.model, prompt=args.prompt, negative_prompt=args.negative_prompt, seconds=args.seconds,
                            width=width, height=height, seed=args.seed, reference_path=args.face, model_path=args.model_path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    video_generation_wire_service.make_shot(shot=shot, clip_path=args.output)
    args.logger.info(f"a {args.seconds:g} s shot of {args.model} -> {args.output}")

    return 0


def _run_join(args: argparse.Namespace) -> int:
    song_dict = (music_clip_spec_service.read_beats_file(path=args.beats) if args.beats
                 else song_beats_service.read_song(song_path=args.song))
    result = shot_join_service.join_shots(shot_path_list=args.shots, song_path=args.song,
                                          strong_beat_list=song_dict["strong_beats"], output_path=args.output,
                                          start_second=args.song_start, max_seconds=args.max_seconds)
    args.logger.info(f"{result['shots_used']} shots joined on the strong beats at {result['cut_list']} s, "
                     f"{result['seconds']} s -> {args.output}")

    return 0


def _read_face_list(args: argparse.Namespace) -> list[dict]:
    tint_list = args.tints or []
    face_list = []
    for number, face_path in enumerate(args.faces):
        face = {"video": str(face_path.resolve())}
        if number < len(tint_list):
            face["tint"] = tint_list[number]
        face_list.append(face)

    return face_list


def _read_picture_dict(args: argparse.Namespace) -> dict[str, str]:
    picture_dict = {"bar": args.picture_bar, "street": args.picture_street}

    return {name: str(path.resolve()) for name, path in picture_dict.items() if path is not None}


def _write_plan(args: argparse.Namespace,
               song_dict: dict,
               work_dir: Path,
               spec_name: str) -> Path:
    """Write the beats file and a planned spec named `spec_name` into `work_dir` and give me the spec's path."""

    beats_path = work_dir / BEATS_FILE_NAME
    _write_json(path=beats_path, content=song_dict)
    spec = music_clip_spec_service.build_spec(song_dict=song_dict, song_name=str(args.song.resolve()),
                                             beats_file_name=BEATS_FILE_NAME, face_dict_list=_read_face_list(args=args),
                                             picture_dict=_read_picture_dict(args=args), drop_count=args.drops)
    spec_path = work_dir / spec_name
    _write_json(path=spec_path, content=spec)

    return spec_path


def _run_plan(args: argparse.Namespace) -> int:
    song_dict = (music_clip_spec_service.read_beats_file(path=args.beats) if args.beats
                 else song_beats_service.read_song(song_path=args.song))
    spec_path = _write_plan(args=args, song_dict=song_dict, work_dir=args.output.parent, spec_name=args.output.name)
    scene_count = len(json.loads(spec_path.read_text(encoding="utf-8"))["scenes"])
    args.logger.info(f"a spec of {scene_count} scenes -> {spec_path}, with the song's beats beside it in {BEATS_FILE_NAME}")

    return 0


def _run_render(args: argparse.Namespace) -> int:
    spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    work_dir = args.work_dir or args.output.with_name(f"{args.output.stem}-work")
    record = music_clip_render_service.render_clip(spec=spec, spec_dir=args.spec.resolve().parent, output_path=args.output,
                                                  work_dir=work_dir, still_second_list=args.stills)
    args.logger.info(f"{record['frames']} frames in {record['frame_seconds']} s -> {args.output}")

    return 0


def _run_check(args: argparse.Namespace) -> int:
    spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
    check_spec = music_clip_spec_service.build_check_spec(spec=spec)
    work_dir = args.work_dir or args.output.with_name(f"{args.output.stem}-work")
    record = music_clip_render_service.render_clip(spec=check_spec, spec_dir=args.spec.resolve().parent,
                                                   output_path=args.output, work_dir=work_dir)

    # 1. Where each stretch sits in the check, for whoever looks at it: its second there, the clip's second, what it shows.
    place_list = []
    check_second = 0.0
    for window in check_spec["windows"]:
        place_list.append({"check_second": round(check_second, 2), "clip_second": window["at"],
                           "seconds": window["seconds"], "about": window["about"]})
        check_second += round(window["seconds"] * check_spec["fps"]) / check_spec["fps"]
    windows_path = args.output.with_name(f"{args.output.stem}-windows.json")
    _write_json(path=windows_path, content={"check": args.output.name, "windows": place_list})
    args.logger.info(f"{len(place_list)} stretches, {record['frames']} frames in {record['frame_seconds']} s -> {args.output}; "
                     f"what each shows -> {windows_path}")

    return 0


def _run_make(args: argparse.Namespace) -> int:
    """The whole path, in its order: the song's beats, the voice split from the music (unless `--voice` is given), each
    face's mouth closed over the voice's silences (when `--listening-clip` is given), the spec (planned unless `--spec` is
    given), and the render."""

    work_dir = args.work_dir or args.output.with_name(f"{args.output.stem}-work")
    work_dir.mkdir(parents=True, exist_ok=True)
    song_dict = song_beats_service.read_song(song_path=args.song)
    args.logger.info(f"1. {len(song_dict['beats'])} beats at {song_dict['tempo']} a minute over {song_dict['seconds']} s")
    if args.listening_clip:
        voice_path = args.voice
        if voice_path is None:
            voice_path = work_dir / VOICE_FILE_NAME
            voice_split_wire_service.split_voice(song_path=args.song, part_path=voice_path)
            args.logger.info(f"2. the voice split from the music -> {voice_path}")
        closed_list = []
        for number, face_path in enumerate(args.faces):
            closed_path = work_dir / f"face-{number}-closed.mp4"
            result = singer_mouth_service.close_mouths(singing_path=face_path,
                                                       listening_path=args.listening_clip,
                                                       voice_path=voice_path,
                                                       output_path=closed_path,
                                                       score_path=args.score)
            closed_list.append(closed_path)
            args.logger.info(f"3. face {number + 1}: {result['silent_spans']} silent stretches closed -> {closed_path}")
        args.faces = closed_list
    if args.spec:
        spec_path = args.spec
    else:
        spec_path = _write_plan(args=args, song_dict=song_dict, work_dir=work_dir, spec_name=SPEC_FILE_NAME)
        args.logger.info(f"4. a spec of scenes and drops -> {spec_path}")
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    record = music_clip_render_service.render_clip(spec=spec, spec_dir=spec_path.resolve().parent, output_path=args.output,
                                                   work_dir=work_dir, still_second_list=args.stills)
    args.logger.info(f"5. {record['frames']} frames in {record['frame_seconds']} s -> {args.output}")

    return 0


ACTION_NEED_DICT = {"beats": ["song", "output"], "split-voice": ["song", "output"], "sing": ["face", "output"],
                    "mouth": ["singing", "listening_clip", "voice", "output"], "mask": ["output"],
                    "shot": ["prompt", "output"], "join": ["song", "shots", "output"], "plan": ["song", "faces", "output"],
                    "render": ["spec", "output"], "check": ["spec", "output"], "make": ["song", "faces", "output"]}
ACTION_RUN_DICT = {"beats": _run_beats, "split-voice": _run_split_voice, "sing": _run_sing, "mouth": _run_mouth,
                   "mask": _run_mask, "shot": _run_shot, "join": _run_join, "plan": _run_plan, "render": _run_render,
                   "check": _run_check, "make": _run_make}


def cmd_music_video(args: argparse.Namespace) -> int:
    """Run the action; exit 0 when it wrote its file, 1 when something it needs is missing or a server, a model or the
    renderer refused, with the reason on one line."""

    missing = _require(args=args, name_list=ACTION_NEED_DICT[args.action])
    if missing is None and args.action == "sing" and not args.listening and not args.voice:
        missing = "`music-video sing` needs --voice, or --listening for her listening"
    if missing is None and args.action == "mask" and not args.picture and not args.clip:
        missing = "`music-video mask` needs --picture, or --clip for a mask clip that follows her"
    if missing is not None:
        args.logger.error(f"music-video: {missing}")

        return 1
    try:
        return ACTION_RUN_DICT[args.action](args)
    except (ModelEndpointError, VideoNotMadeError, MusicClipSpecError, MusicClipRenderError, ValueError, OSError) as refused:
        # an OSError here is a file the command line names that is not there or cannot be read
        args.logger.error(f"music-video {args.action}: {refused}")

        return 1
