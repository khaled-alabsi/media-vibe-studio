"""The assembly: join the scene clips, lay the narration under them frame-exact (when there is a voice), add subtitles,
and write the MP4."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import numpy as np
import soundfile

import config
from models import live_plan
from models import output_contract
from models import output_kind
from models import request_sections
from models import video_format
from models.assembly_settings import AssemblySettings
from models.loudness_target_spec import LoudnessTargetSpec
from models.music_mix_request import MusicMixRequest
from services import film_sound_service
from services import live_compositor_service
from services import live_layout_service
from services import loudness_service
from services import media_probe_service
from services import music_bed_service
from services import placed_sound_service
from services import presenter_place_service
from services import record_player_sound_service
from services import recording_music_service
from services import route_map_service
from services import sound_effect_service
from services import subtitle_image_service
from services import video_format_service
from utils import ffmpeg_path_utils
from utils import json_store_utils
from utils import spoken_word_match_utils
from utils import srt_utils

WORK_DIR_NAME = output_contract.ASSEMBLY_DIR_NAME              # the joined video, the narration track, the cue list
FFMPEG_TIMEOUT_S = 3600                                       # joining two minutes of video takes seconds; laying a round talking face over a 4-minute 1080p video passed 600 s on a busy Mac
SUBTITLE_LANGUAGES = {"en": "eng", "de": "deu", "tr": "tur", "ar": "ara"}  # ISO 639-2 codes of the subtitle track
EDGE_ROWS = 6                                               # the scene's rows drawn out above and below it on a tall canvas
EDGE_BLUR = 100                                               # softens those rows, so a photo's edge reads as a glow, not stripes
# clips drawn on two machines can differ in a colour tag: FFmpeg then starts its filters again in the middle of the joined clips, and the
# held ending drops every later picture (a Short kept 1,588 of 5,374 with FFmpeg 9.1), so the filters are kept running
KEEP_FILTERS_RUNNING = ["-reinit_filter", "0"]
# a video never stops on its last word (constitution rule 36): its last picture holds, then fades to black with the sound
# (the owner, of a video that stopped 1.8 s after its last word: "The end of the video feel like hard cut off")
ENDING_HOLD_S = video_format.ENDING_HOLD_S                # the last picture held after the last scene ends
ENDING_FADE_S = 2.0                                           # the picture fades to black over the video's last seconds, and the sound with it
# every scene page fades its picture to black over its own last half second (`TAIL_FADE_SECONDS` in
# renderer_web/kit/page_kit.js, which a test keeps equal to this): the held picture is the last lit frame before that
# fade, never the black frame at the scene's very end (a place Short held 1.2 s of black, then faded black to black)
SCENE_TAIL_FADE_S = 0.5
# a scene that ends on black (a full-screen picture's closing fade) followed by one that starts on a light page jumped from
# black to pale in one frame (a Short's join measured mean brightness 0 then 226); such a scene fades in from black
ENDS_ON_BLACK_BELOW = 40                                      # a last frame darker than this on average is black: a half-second fade's last frame at 30 fps measured 31
STARTS_LIGHT_ABOVE = 96                                       # a first frame brighter than this on average is a light page


def _run_ffmpeg(arguments: list[str]) -> None:
    command = ffmpeg_path_utils.limit_threads(command=["ffmpeg", "-v", "error", "-y", *arguments],
                                              thread_count=config.settings.video.ffmpeg_threads)
    completed = subprocess.run(command, capture_output=True, text=True, timeout=FFMPEG_TIMEOUT_S)
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {completed.stderr.strip()[:600]}")


def build_tall_canvas_filter(video) -> str:
    """Give me the filter that puts a tall scene on the tall canvas: the scene (drawn for the tall frame, 1080 x 1400)
    under the route strip and above the bottom margin, its own top and bottom edges drawn out to the canvas's edges, so
    the screen is one picture from top to bottom. A wide clip (a fallback card) is fitted into the same box."""

    # A darkened, blurred copy of the scene once filled the space above and below it: on a phone the scene read as a
    # card stuck in the middle of another picture, and the owner called it the wrong format.
    width, height = video.shorts_width, video.shorts_height
    scene_width, scene_height = video_format_service.read_scene_canvas(video_format.SHORTS)
    if scene_height >= height:
        # a scene drawn on the whole screen is the screen; a wide clip (a fallback card of an older run) is fitted in
        return (f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2[base]")
    top = video_format_service.read_scene_top(height, scene_height)
    bottom = height - top - scene_height
    # ffmpeg refuses a blur wider than a quarter of a strip's colour plane, which a small canvas's strips are
    blur = max(1, min(EDGE_BLUR, min(top, bottom) // 4 - 1))

    # The strips are blurred in 4:4:4 and the screen goes back to 4:2:0 once stacked: blurred 4:2:0 strips of an odd
    # height (153 and 141 rows on a 360-wide canvas) made ffmpeg 9.1 on Windows crash with a heap corruption
    # (0xC0000374) and print nothing, and every tall video at that size failed to assemble.
    return (f"[0:v]scale={scene_width}:{scene_height}:force_original_aspect_ratio=decrease,"
            f"pad={scene_width}:{scene_height}:(ow-iw)/2:(oh-ih)/2,format=yuv444p,split=3[front][topedge][bottomedge];"
            f"[topedge]crop={scene_width}:{EDGE_ROWS}:0:0,scale={scene_width}:{top},boxblur={blur}:4[topfill];"
            f"[bottomedge]crop={scene_width}:{EDGE_ROWS}:0:{scene_height - EDGE_ROWS},scale={scene_width}:{bottom},"
            f"boxblur={blur}:4[bottomfill];"
            f"[topfill][front][bottomfill]vstack=inputs=3,format=yuv420p[base]")


def _match_audio_length(path: Path,
                        seconds: float,
                        rate: int) -> np.ndarray:
    """The scene's narration padded with silence or cut to exactly `seconds`, so no drift builds up across scenes."""

    samples, sample_rate = soundfile.read(path, dtype="float32")
    if sample_rate != rate:
        raise RuntimeError(f"{path} is {sample_rate} Hz, the other scenes {rate} Hz")
    wanted = int(round(seconds * rate))
    if len(samples) >= wanted:
        return samples[:wanted]

    return np.concatenate([samples, np.zeros(wanted - len(samples), dtype=np.float32)])


def _build_route(output_root: Path,
                 placed: list[dict],
                 video,
                 work_dir: Path) -> route_map_service.RouteOverlayResult | None:
    """Give me the route's pictures for a shorts video: the agenda's stops from the outline, over the placed scenes;
    None for a video with no agenda."""

    outline_file = output_root / output_contract.LOOP_ITEMS_FILE
    if not outline_file.is_file():
        return None
    stops = (json.loads(outline_file.read_text(encoding="utf-8")).get("agenda") or {}).get("stops") or []
    scene_height = video_format_service.read_scene_canvas(video_format.SHORTS)[1]
    scene_top = video_format_service.read_scene_top(video.shorts_height, scene_height)

    return route_map_service.build_route_overlay(stops=stops, placed=placed,
                                                 canvas=(video.shorts_width, video.shorts_height),
                                                 scene_top=scene_top, work_dir=work_dir)


def _add_round_face(steps: list[str],
                    input_files: list[Path],
                    last: str,
                    clip_path: Path,
                    place: tuple[int, int, int],
                    start: float,
                    end: float) -> str:
    """Add to the filter `steps` the talking clip `clip_path` cut to a round frame and laid over the picture `last` at
    `place` (left, top, side) from `start` to `end`, put the clip into `input_files`, and give me the picture's new
    name. A face is always in a circle."""

    x, y, side = place
    number = len(input_files)
    # cut to a round frame: the photo's own wall showed as a grey box over the scene
    steps.append(f"[{number}:v]scale={side}:{side},format=yuva420p,"
                 f"geq=lum='lum(X,Y)':cb='cb(X,Y)':cr='cr(X,Y)':"
                 f"a='if(lte(hypot(X-W/2,Y-H/2),W/2-1),255,0)',"
                 f"setpts=PTS-STARTPTS+{start:.3f}/TB[face{number}]")
    steps.append(f"[{last}][face{number}]overlay={x}:{y}:eof_action=pass:"
                 f"enable='between(t,{start:.3f},{end:.3f})'[presented{number}]")
    input_files.append(clip_path)

    return f"presented{number}"


def _build_input_options(input_files: list[Path],
                         input_prefix: dict[Path, list[str]]) -> list[str]:
    """Give me FFmpeg's `-i` options for `input_files`, each behind the options its path needs in `input_prefix`."""

    return [option for path in input_files for option in (*input_prefix.get(path, []), "-i", str(path))]


def _add_tall_canvas(steps: list[str],
                     input_files: list[Path],
                     input_prefix: dict[Path, list[str]],
                     output_root: Path,
                     placed: list[dict],
                     video,
                     work_dir: Path,
                     seconds: float) -> str:
    """Add to the filter `steps` the tall canvas under the clips joined as input 0 and the agenda's route strip with its
    sliding marker over it for `seconds`, put the route's pictures into `input_files`, and give me the picture's name."""

    steps.append(build_tall_canvas_filter(video))
    last = "base"
    route = _build_route(output_root, placed, video, work_dir)
    if route is not None:
        # the route's pictures last a little longer than the scenes (`shortest` ends them with the film), since a picture that
        # ends on the film's very last frame makes FFmpeg drop the held last picture; the marker slides from stop to stop
        first_number = len(input_files)
        label_path_list = [label.path for label in route.label_picture_list]
        for picture in (route.map_path, route.marker_path, *label_path_list):
            input_prefix[picture] = ["-loop", "1", "-framerate", str(video.fps), "-t", f"{seconds + ENDING_HOLD_S:.3f}"]
        steps.append(f"[{last}][{first_number}:v]overlay=0:{route.band_top}:"
                     f"enable='gte(t,{route.start_seconds:.3f})':shortest=1[mapped]")
        steps.append(f"[mapped][{first_number + 1}:v]overlay=x='{route.marker_x_expression}':"
                     f"y={route.marker_top}:enable='gte(t,{route.start_seconds:.3f})':shortest=1[marked]")
        last = "marked"
        # a stop's name is its own picture when the names do not all fit at a size a phone reads: shown while the video
        # is at that stop
        for number, label in enumerate(route.label_picture_list):
            end_seconds = seconds if label.end_seconds is None else label.end_seconds
            steps.append(f"[{last}][{first_number + 2 + number}:v]overlay=0:{route.band_top}:"
                         f"enable='between(t,{label.start_seconds:.3f},{end_seconds:.3f})':shortest=1"
                         f"[routelabel{number}]")
            last = f"routelabel{number}"
        input_files += [route.map_path, route.marker_path, *label_path_list]

    return last


def _find_scene_avatars(slug: str,
                        settings: AssemblySettings,
                        video) -> dict[str, live_plan.AvatarSpec]:
    """Give me the faces that talk in the scene `slug`, by speaker: the presenter as `narrator`, at her small place or,
    in the opening, her big one, and each character with a face at its own place."""

    avatar_dict = {}
    presenter_clip = settings.presenter_clips.get(slug)
    if presenter_clip is not None:
        place = presenter_place_service.find_presenter_place(video=video, is_tall=True,
                                                             is_opening=slug in settings.presenter_opening_slugs)
        avatar_dict[live_plan.NARRATOR] = live_plan.AvatarSpec(
            speaker=live_plan.NARRATOR, clip=presenter_clip, place=place,
            listening_clip=settings.presenter_listening_clip)
    for character_clip in settings.character_clips.get(slug, []):
        avatar_dict[character_clip["speaker"]] = live_plan.AvatarSpec(
            speaker=character_clip["speaker"], clip=character_clip["clip"], place=tuple(character_clip["place"]),
            listening_clip=character_clip.get("listening", ""))

    return avatar_dict


def _build_live_plan(settings: AssemblySettings,
                     placed: list[dict],
                     timing_by_slug: dict,
                     output_root: Path,
                     video) -> live_plan.LivePlanSpec | None:
    """Give me the plan of the live moves the director's shots ask for, or None when the video has no face to move or no
    shot names a layout other than `small`."""

    direction_file = output_root / output_contract.DIRECTION_FILE
    if not (settings.presenter_clips or settings.character_clips) or not direction_file.is_file():
        return None
    avatar_dict_by_slug = {scene["slug"]: _find_scene_avatars(slug=scene["slug"], settings=settings, video=video)
                           for scene in placed if "agendaReturn" not in scene}

    return live_layout_service.build_live_plan(
        placed_list=placed, timing_by_slug=timing_by_slug,
        direction=json_store_utils.read_json(direction_file), avatar_dict_by_slug=avatar_dict_by_slug,
        stage=live_plan.LiveStageSpec(screen=(video.shorts_width, video.shorts_height),
                                      move_seconds=config.settings.presenter.live_move_seconds))


def _draw_live_picture(joined: Path,
                          plan: live_plan.LivePlanSpec,
                          placed: list[dict],
                          output_root: Path,
                          work_dir: Path,
                          video,
                          seconds: float,
                          encode_options: list[str]) -> Path:
    """Write the picture of the whole tall video with the live moves in it and give me its file: the joined clips on the
    tall canvas under the route strip, with every face's window drawn over them, encoded like the finished video."""

    steps: list[str] = []
    input_files = [joined]
    input_prefix: dict[Path, list[str]] = {joined: KEEP_FILTERS_RUNNING}
    last = _add_tall_canvas(steps=steps, input_files=input_files, input_prefix=input_prefix, output_root=output_root,
                            placed=placed, video=video, work_dir=work_dir, seconds=seconds)
    picture_file = work_dir / "live-picture.mp4"
    reader_command = ["ffmpeg", "-v", "error", *_build_input_options(input_files=input_files,
                                                                   input_prefix=input_prefix),
                      "-filter_complex", ";".join(steps), "-map", f"[{last}]", *live_compositor_service.RAW_OPTIONS,
                      "-"]
    writer_command = ["ffmpeg", "-v", "error", "-y", *live_compositor_service.RAW_OPTIONS,
                      "-s", f"{video.shorts_width}x{video.shorts_height}", "-r", str(video.fps), "-i", "-",
                      *encode_options, str(picture_file)]
    live_compositor_service.draw_live_moves(
        reader_command=ffmpeg_path_utils.limit_threads(command=reader_command, thread_count=video.ffmpeg_threads),
        writer_command=ffmpeg_path_utils.limit_threads(command=writer_command, thread_count=video.ffmpeg_threads),
        plan=plan, fps=video.fps)

    return picture_file


def _build_pause_scene_list(placed: list[dict],
                            timing_by_slug: dict,
                            direction: dict) -> list[dict]:
    """Give me each scene's place in the video, its spoken timing and whether its direction asks for the music up in its
    pauses (`music_in_pauses` `up`), for `music_bed_service.find_pause_window_list`; an agenda return has no words and is
    left out."""

    music_up_slugs = {scene["id"] for scene in direction.get("scenes", []) if scene.get("music_in_pauses") == "up"}

    return [{"start": scene["start"], "seconds": scene["seconds"], "isMusicUp": scene["slug"] in music_up_slugs,
             "animations": timing_by_slug[scene["slug"]]["animations"]}
            for scene in placed if "agendaReturn" not in scene]


def _build_held_ending_filter(picture_seconds: float,
                              fade_start: float) -> str:
    """Give me the filter that ends a picture of `picture_seconds` on its last lit frame, held until ENDING_HOLD_S past
    its end, fading to black from `fade_start` (seconds of that picture)."""

    lit_seconds = max(0.0, picture_seconds - SCENE_TAIL_FADE_S)

    return (f"trim=end={lit_seconds:.3f},setpts=PTS-STARTPTS,"
            f"tpad=stop_mode=clone:stop_duration={picture_seconds - lit_seconds + ENDING_HOLD_S:.3f},"
            f"fade=t=out:st={fade_start:.3f}:d={ENDING_FADE_S}")


def _fade_in_after_black(scene_clips: list[dict],
                         work_dir: Path,
                         encode_options: list[str]) -> list[dict]:
    """Give me the clips to join, each clip that starts light right after one that ends on black encoded again so it
    fades in from black over SCENE_TAIL_FADE_S (constitution rule 36: no picture starts abruptly)."""

    joined_list = [scene_clips[0]] if scene_clips else []
    for before, clip in zip(scene_clips, scene_clips[1:]):
        ends_black = media_probe_service.measure_edge_brightness(Path(before["path"]), is_last_frame=True) < ENDS_ON_BLACK_BELOW
        if not ends_black or media_probe_service.measure_edge_brightness(Path(clip["path"]), is_last_frame=False) <= STARTS_LIGHT_ABOVE:
            joined_list.append(clip)
            continue
        faded = work_dir / f"{clip['slug']}-from-black.mp4"
        _run_ffmpeg(["-i", str(Path(clip["path"]).resolve()), "-map", "0", "-c:a", "copy",
                     "-vf", f"fade=t=in:st=0:d={SCENE_TAIL_FADE_S}:color=black", *encode_options, str(faded)])
        joined_list.append({**clip, "path": str(faded)})

    return joined_list


def _join_with_held_ending(scene_clips: list[dict],
                           last_start: float,
                           last_seconds: float,
                           ending_fade_start: float,
                           work_dir: Path,
                           encode_options: list[str]) -> Path:
    """Give me the scenes' picture joined as they were made, only the last scene encoded again with its last lit frame
    held ENDING_HOLD_S and faded to black."""

    ending = work_dir / "last-scene-ending.mp4"
    _run_ffmpeg(["-i", str(Path(scene_clips[-1]["path"]).resolve()), "-an",
                 "-vf", _build_held_ending_filter(picture_seconds=last_seconds,
                                                  fade_start=ending_fade_start - last_start),
                 *encode_options, str(ending)])
    part_list = [Path(clip["path"]).resolve() for clip in scene_clips[:-1]] + [ending.resolve()]
    list_file = work_dir / "clips-with-ending.txt"
    list_file.write_text("".join(f"file '{part}'\n" for part in part_list), encoding="utf-8")
    joined = work_dir / "video-with-ending.mp4"
    _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(joined)])

    return joined


def _is_translated(animation: dict,
                   language: str) -> bool:
    """Say whether a spoken line is read in other words than it is spoken in. A subtitle with the same words, only without
    the vowel marks an Arabic voice needs or with its numbers as digits, is no translation."""

    if not animation.get("subtitle"):
        return False

    spoken_word_list = spoken_word_match_utils.build_word_list(text=animation["text"], language=language)
    shown_word_list = spoken_word_match_utils.build_word_list(text=animation["subtitle"], language=language)

    return shown_word_list != spoken_word_list


def assemble_video(scene_clips: list[dict],
                   timing: dict,
                   output_root: Path,
                   output_file: Path,
                   settings: AssemblySettings) -> dict:
    """Give me what was assembled from `scene_clips` (each scene's slug and clip path, in order): starts, cues, files.
    A timing with no voice gets no sound track; `settings` says whether each animation's text is written on the picture and
    the canvas's shape."""

    is_burning_captions = settings.is_burning_captions
    video_format_name = settings.video_format_name

    # STEP 1: measure each clip, and lay its narration (when there is a voice) and its subtitles at its start
    work_dir = output_root / WORK_DIR_NAME
    work_dir.mkdir(parents=True, exist_ok=True)
    timing_by_slug = {scene["slug"]: scene for scene in timing["scenes"]}
    is_voiced = timing.get("voice") != output_kind.NO_VOICE
    rate = timing["scenes"][0]["sampleRate"] if is_voiced else 0
    narration, cues, burned_cue_list, placed, offset = [], [], [], [], 0.0
    for clip in scene_clips:
        facts = media_probe_service.probe_media(Path(clip["path"]))
        clip_seconds = facts["video"]["frames"] / facts["video"]["fps"]
        # an agenda return between two scenes is silent and has no words: the scenes keep their own timing
        if "agendaReturn" in clip:
            if is_voiced:
                narration.append(np.zeros(int(round(clip_seconds * rate)), dtype=np.float32))
            placed.append({"slug": clip["slug"], "start": round(offset, 3), "seconds": round(clip_seconds, 3),
                           "isFallback": False, "agendaReturn": clip["agendaReturn"]})
            offset += clip_seconds
            continue
        scene_timing = timing_by_slug[clip["slug"]]
        if is_voiced:
            narration.append(_match_audio_length(output_root / scene_timing["audio"], clip_seconds, rate))
        scene_cue_list = srt_utils.build_cues(scene_timing["animations"], offset)
        cues += scene_cue_list
        # words the picture writes itself, in a whole scene or in one quote, get no subtitles burned over them, only their
        # translation (`subtitle`: the words of an animation read in another language than it is spoken in)
        is_whole_scene_written = clip["slug"] in settings.word_writing_slugs
        written_index_list = settings.written_animation_dict.get(clip["slug"], [])
        burned_animation_list = [animation for animation in scene_timing["animations"]
                                 if _is_translated(animation=animation, language=timing.get("language", "en"))
                                 or not (is_whole_scene_written or animation["index"] in written_index_list)]
        quote_start_dict = settings.quote_start_dict.get(clip["slug"], {})
        for animation in burned_animation_list:
            line_cue_list = srt_utils.build_cues([animation], offset)
            if animation["index"] in quote_start_dict:        # the next line's quote comes in under this line's subtitle
                line_cue_list = srt_utils.end_cues_at(cues=line_cue_list,
                                                      end=offset + quote_start_dict[animation["index"]])
            burned_cue_list += line_cue_list
        placed.append({"slug": clip["slug"], "start": round(offset, 3), "seconds": round(clip_seconds, 3),
                       "isFallback": clip.get("isFallback", False)})
        offset += clip_seconds
    total_seconds = offset + ENDING_HOLD_S                    # the scenes, then the last picture held
    ending_fade_start = max(0.0, total_seconds - ENDING_FADE_S)

    # STEP 2: join the clips, and write the narration track and the subtitle file
    video = config.settings.video
    is_tall = video_format_name == video_format.SHORTS
    encode_options = ["-c:v", "libx264", "-crf", str(video.crf), "-pix_fmt", "yuv420p"]
    if is_tall:                                               # the feeds re-encode a file above about 15 Mbit/s
        encode_options += ["-maxrate", video.shorts_max_bitrate, "-bufsize", "20M"]
    scene_clips = _fade_in_after_black(scene_clips=scene_clips, work_dir=work_dir, encode_options=encode_options)
    list_file = work_dir / "clips.txt"
    list_file.write_text("".join(f"file '{Path(clip['path']).resolve()}'\n" for clip in scene_clips), encoding="utf-8")
    joined = work_dir / "video-only.mp4"
    _run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(joined)])
    subtitle_file = output_file.with_suffix(".srt")
    subtitle_file.write_text(srt_utils.render_srt(cues), encoding="utf-8")
    language = SUBTITLE_LANGUAGES.get(timing.get("language", "en"), "und")
    output_file.parent.mkdir(parents=True, exist_ok=True)

    # STEP 3: put the picture, the narration when there is one, and the subtitle track in one MP4; each input's
    # number is its place in the list
    input_files = [joined]
    audio_options: list[str] = []
    loudness_report: dict = {}                                # what the loudness step measured, for the report; none for a silent video
    if is_voiced:
        narration_file = work_dir / "narration.wav"
        # the held last picture has its sound too, so the music lasts until the picture is black
        voice_track = np.concatenate([*narration, np.zeros(int(ENDING_HOLD_S * rate), dtype=np.float32)])
        voice_only_track = voice_track                            # the narration alone: a recording's own sound ducks under it
        # the director's choices for this video: its music, its voice's treatment and its set of sound effects
        direction_file = output_root / output_contract.DIRECTION_FILE
        direction = json_store_utils.read_json(direction_file) if direction_file.is_file() else {}
        if video.sound_effects:
            timeline_list = [{"start": scene["start"],
                              "timeline": json_store_utils.read_json(Path(clip["path"]).parent / "timeline.json")
                              if (Path(clip["path"]).parent / "timeline.json").is_file() else {}}
                             for clip, scene in zip(scene_clips, placed)]
            sound_set = str(direction.get("soundSet") or sound_effect_service.DEFAULT_SOUND_SET)   # set in the Studio's Voice tab
            planned = sound_effect_service.build_effect_plan(scene_list=timeline_list, sound_set=sound_set)
            voice_track = sound_effect_service.add_effects(narration=voice_track, rate=rate, planned=planned)
            # the chalkboard's pen strokes each get a tap and friction of their own (what a scene shows before it
            # starts is not in the list); the video's name seeds each stroke's recording, pitch, pressure and tone
            pen_scenes = [{"start": scene["start"],
                           "penStrokes": sound_effect_service.read_pen_strokes(Path(clip["path"]).parent)}
                          for clip, scene in zip(scene_clips, placed)]
            voice_track = sound_effect_service.add_pen_sounds(
                narration=voice_track, rate=rate, strokes=sound_effect_service.build_pen_plan(pen_scenes),
                seed=output_root.name)
            # the brush_photo scenes' strokes each get the sound of dry bristles, from their start to their end
            brush_scenes = [{"start": scene["start"],
                             "brushStrokes": sound_effect_service.read_brush_strokes(Path(clip["path"]).parent)}
                            for clip, scene in zip(scene_clips, placed)]
            voice_track = sound_effect_service.add_brush_sounds(
                narration=voice_track, rate=rate, strokes=sound_effect_service.build_brush_plan(brush_scenes),
                seed=output_root.name)
            # the sounds the scenes name for themselves, such as cards put on a table
            sound_plan = placed_sound_service.build_sound_plan(placed=placed, timing_by_slug=timing_by_slug, direction=direction)
            voice_track = placed_sound_service.add_placed_sounds(narration=voice_track, rate=rate, planned=sound_plan,
                                                                 media_dir=output_root / request_sections.RUN_RESOURCES_DIR)
        soundfile.write(narration_file, voice_track, rate, subtype="PCM_16")
        # a plan made before the director chose music falls back to the setting
        music_track = direction["music"] if "music" in direction else video.music_track
        voice_effect = str(direction.get("voiceEffect") or "")       # a treatment on the voice, set in the Studio's Voice tab
        # the scenes that play their recording's own sound (`film_sound`): the music is off round them, their sound is laid in below
        sound_scene_list = film_sound_service.read_scene_list(scene_clips=scene_clips, placed=placed)
        film_sound_plan = film_sound_service.build_film_sound_plan(scene_list=sound_scene_list)
        # the person's own recordings as the background music; the library's track then plays at most until the first of them
        recording_music_list = direction.get("musicRecordings") or []
        if recording_music_list:
            placed_scene_list = [{"start": scene["start"], "animations": timing_by_slug[scene["slug"]]["animations"]}
                                 for scene in placed if "agendaReturn" not in scene]
            track_file = recording_music_service.build_track(file_name_list=recording_music_list,
                                                             media_dir=output_root / request_sections.RUN_RESOURCES_DIR,
                                                             library_track_id=music_track, scene_list=placed_scene_list,
                                                             seconds=total_seconds, output_file=work_dir / "recording-music.wav")
            # a gramophone in the picture plays the record: it is heard as such, and stops while its needle is lifted
            is_gramophone_video = record_player_sound_service.is_gramophone_video(scene_list=sound_scene_list)
            quiet_window_list = film_sound_plan.quiet_window_list if film_sound_plan else ()
            quiet_window_list += record_player_sound_service.find_quiet_window_list(scene_list=sound_scene_list, total_seconds=total_seconds)
            if len(recording_music_list) > 1:                    # one alone is silent there in its own track
                quiet_window_list += recording_music_service.find_line_window_list(scene_list=placed_scene_list)
            mix_request = MusicMixRequest(narration_file=narration_file, track_file=track_file, seconds=total_seconds,
                                          output_file=work_dir / "narration-music.wav", voice_effect=voice_effect,
                                          level_db=record_player_sound_service.RECORD_LEVEL_DB if is_gramophone_video else None,
                                          quiet_window_list=quiet_window_list)
            narration_file = music_bed_service.build_music_bed(request=mix_request)
        elif music_track:
            track_file = music_bed_service.find_music_track(music_track)
            # the scenes whose direction asks for the music up where nobody speaks (`music_in_pauses` `up`)
            pause_scene_list = _build_pause_scene_list(placed=placed, timing_by_slug=timing_by_slug, direction=direction)
            pause_window_list = music_bed_service.find_pause_window_list(scene_list=pause_scene_list)
            mix_request = MusicMixRequest(narration_file=narration_file, track_file=track_file, seconds=total_seconds,
                                          output_file=work_dir / "narration-music.wav",
                                          level_db=music_bed_service.find_music_level(music_track),
                                          settle_db=music_bed_service.find_music_settle(music_track),
                                          settle_seconds=music_bed_service.find_music_settle_seconds(music_track),
                                          voice_effect=voice_effect,
                                          bar_loop=music_bed_service.find_music_bar_loop(music_track),
                                          quiet_window_list=film_sound_plan.quiet_window_list if film_sound_plan else (),
                                          pause_window_list=pause_window_list)
            narration_file = music_bed_service.build_music_bed(request=mix_request)
        elif voice_effect:
            narration_file = music_bed_service.apply_voice_effect(narration_file=narration_file, effect_id=voice_effect,
                                                                  output_file=work_dir / "narration-effect.wav")
        if film_sound_plan is not None:
            narration_file = film_sound_service.add_film_sound(mix_file=narration_file, output_file=work_dir / "narration-film.wav",
                                                               plan=film_sound_plan, voice_samples=voice_only_track, voice_rate=rate)
        # one loudness for the whole sound, measured over the voice with its music and effects and set in a second pass;
        # a voice effect's own levelling (the -16 LUFS in its filters) shapes the voice before the music goes under it
        if video.normalise_loudness:
            measured = loudness_service.normalise_loudness(
                input_file=narration_file, output_file=work_dir / "narration-loud.wav",
                target=LoudnessTargetSpec(target_lufs=video.loudness_target_lufs,
                                          true_peak_db=video.loudness_true_peak_db, rate=video.audio_rate))
            narration_file = work_dir / "narration-loud.wav"
            is_silent = measured.integrated_lufs < loudness_service.SILENCE_LUFS      # a silent sound has no loudness to report
            loudness_report = {"beforeLufs": None if is_silent else measured.integrated_lufs,
                               "beforeTruePeakDb": None if is_silent else measured.true_peak_db,
                               "targetLufs": video.loudness_target_lufs, "truePeakLimitDb": video.loudness_true_peak_db}
        sound_ending = f"afade=t=out:st={ending_fade_start:.3f}:d={ENDING_FADE_S},apad=whole_dur={total_seconds:.3f}"
        audio_options = ["-map", f"{len(input_files)}:a", "-af", sound_ending, "-c:a", "aac", "-b:a", "160k",
                         "-ar", str(video.audio_rate)]
        input_files.append(narration_file)
    subtitle_options = ["-map", f"{len(input_files)}:s", "-c:s", "mov_text", "-metadata:s:s:0",
                        f"language={language}", "-movflags", "+faststart"]
    input_files.append(subtitle_file)
    input_prefix: dict[Path, list[str]] = {joined: KEEP_FILTERS_RUNNING}     # options an input needs before its `-i`
    overlay = None
    # a tall video whose director gave an animation a live layout is drawn by `live_compositor_service`: the picture it writes
    # already holds the canvas, the route and every face, so the steps below only burn the captions
    live_moves = _build_live_plan(settings=settings, placed=placed, timing_by_slug=timing_by_slug,
                                  output_root=output_root, video=video) if is_tall else None
    if live_moves is not None:
        input_files[0] = _draw_live_picture(joined=joined, plan=live_moves, placed=placed,
                                               output_root=output_root, work_dir=work_dir, video=video,
                                               seconds=offset, encode_options=encode_options)
    is_picture_ready = live_moves is not None
    steps, last = [], "0:v"
    if is_burning_captions or (not is_picture_ready
                               and (is_tall or settings.presenter_clips or settings.character_clips)):
        if is_tall and not is_picture_ready:
            last = _add_tall_canvas(steps=steps, input_files=input_files, input_prefix=input_prefix,
                                    output_root=output_root, placed=placed, video=video, work_dir=work_dir,
                                    seconds=offset)
        # the presenter and the characters' faces stand under the captions' layer, so a caption is never covered
        face_scene_list = [] if is_picture_ready else placed
        for scene in face_scene_list:
            if "agendaReturn" in scene:
                continue
            end = scene["start"] + scene["seconds"]
            clip_path = settings.presenter_clips.get(scene["slug"])
            if clip_path is not None:
                # a studio scene's avatar stands where its owner put it
                look = settings.avatar_looks.get(scene["slug"])
                x, y, side = tuple(look["place"]) if look else presenter_place_service.find_presenter_place(
                    video=video, is_tall=is_tall, is_opening=scene["slug"] in settings.presenter_opening_slugs)
                last = _add_round_face(steps=steps, input_files=input_files, last=last, clip_path=Path(clip_path),
                                       place=(x, y, side), start=scene["start"], end=end)
            # each character who speaks in the scene talks in a round frame of its own
            for character_clip in settings.character_clips.get(scene["slug"], []):
                last = _add_round_face(steps=steps, input_files=input_files, last=last,
                                       clip_path=Path(character_clip["clip"]), place=tuple(character_clip["place"]),
                                       start=scene["start"], end=end)
        if is_burning_captions:
            overlay = subtitle_image_service.build_subtitle_overlay(burned_cue_list, offset, work_dir, video_format_name,
                                                                    has_box=settings.has_caption_box)
            steps.append(f"[{last}][{len(input_files)}:v]overlay=0:0:format=auto[picture]")
            last = "picture"
            input_files.append(overlay)
    # STEP 4: the last picture holds and fades to black, so the video never stops on its last word. With nothing drawn
    # over the picture only the last scene is encoded with that end, and the scenes are joined as they were made: an
    # encode of a whole long video took minutes, so a fix to one scene waited for all of them
    if not steps and last == "0:v" and not is_picture_ready:
        input_files[0] = _join_with_held_ending(scene_clips=scene_clips, last_start=placed[-1]["start"],
                                                last_seconds=placed[-1]["seconds"],
                                                ending_fade_start=ending_fade_start, work_dir=work_dir,
                                                encode_options=encode_options)
        picture_options = ["-map", "0:v", "-c:v", "copy"]
    else:
        steps.append(f"[{last}]{_build_held_ending_filter(picture_seconds=offset, fade_start=ending_fade_start)}[ending]")
        picture_options = ["-filter_complex", ";".join(steps), "-map", "[ending]", *encode_options]
    input_options = _build_input_options(input_files=input_files, input_prefix=input_prefix)
    part_file = output_file.with_name(f"{output_file.stem}.part{output_file.suffix}")   # a failed run never leaves a half video at the final name
    try:
        _run_ffmpeg([*input_options, *picture_options, *audio_options, *subtitle_options, str(part_file)])
        os.replace(part_file, output_file)
    finally:
        part_file.unlink(missing_ok=True)
        if overlay is not None:
            overlay.unlink(missing_ok=True)       # the caption overlay is uncompressed (240 MB for 3 minutes): no use once the video exists, or once the run failed

    report = {"scenes": placed, "totalSeconds": round(total_seconds, 3), "cueCount": len(cues),
              "video": str(output_file), "subtitles": str(subtitle_file)}
    if loudness_report:
        report["loudness"] = loudness_report

    return report
