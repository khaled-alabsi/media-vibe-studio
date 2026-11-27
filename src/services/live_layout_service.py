"""The live moves of a tall video, worked out as numbers: for each animation the director gave a layout, which faces are on the
screen and where their windows stand, and for any moment of the video the windows to draw, halfway through a move too.
A pure calculation: `live_compositor_service` draws what this one gives."""

from __future__ import annotations

from dataclasses import replace

from models import live_plan
from models.live_plan import (AvatarSpec, DrawItem, FrameSpec, LivePlanSpec, LiveSegmentSpec, LiveStageSpec,
                              ScreenSpec, WindowState)
from services import presenter_place_service

NO_SWIPE = (0, 0)
ALLOW_BIG_FACE = False                                     # a face filling the screen or half of it is never drawn


def _read_small_state(avatar: AvatarSpec,
                      screen_width: int) -> WindowState:
    """Give me the window of a face standing small: its round frame at the place the scene gives it."""

    left, top, side = avatar.place

    return WindowState(left=left, top=top, width=side, height=side, radius=side / 2, alpha=1.0,
                       zoom=side / screen_width)


def find_real_layout(layout: str,
                     speaker: str,
                     partner: str,
                     face_speaker_list: list[str]) -> str:
    """Give me the layout an animation really gets: always `small`, the face in its round window. A face that fills the
    screen, half of it or a split is never shown: the owner's standing choice, since a big face shows the generated
    face's flaws and looks cheap ("no full screen avatar no more ... make it smaller to hide the detail")."""

    if not ALLOW_BIG_FACE:
        return live_plan.LAYOUT_SMALL
    is_full = layout in (live_plan.LAYOUT_FULL, live_plan.LAYOUT_HALF) or layout in live_plan.SWIPE_DIRECTIONS
    if is_full and speaker in face_speaker_list:
        return layout
    if (layout == live_plan.LAYOUT_SPLIT and speaker in face_speaker_list and partner in face_speaker_list
            and speaker != partner):
        return layout

    return live_plan.LAYOUT_SMALL


def _build_state_dict(layout: str,
                      speaker: str,
                      partner: str,
                      avatar_dict: dict[str, AvatarSpec],
                      screen: tuple[int, int]) -> tuple[str, dict[str, WindowState]]:
    """Give me the layout an animation really gets and each face's window in it."""

    width, height = screen
    small_dict = {name: _read_small_state(avatar, width) for name, avatar in avatar_dict.items()}
    hidden_dict = {name: replace(state, alpha=0.0) for name, state in small_dict.items()}
    real_layout = find_real_layout(layout=layout, speaker=speaker, partner=partner,
                                   face_speaker_list=list(avatar_dict))
    if real_layout == live_plan.LAYOUT_SPLIT:
        half = height // 2
        state_dict = {**hidden_dict,
                      speaker: WindowState(left=0, top=0, width=width, height=half, radius=0, alpha=1.0, zoom=1.0),
                      partner: WindowState(left=0, top=half, width=width, height=half, radius=0, alpha=1.0,
                                           zoom=1.0)}

        return real_layout, state_dict
    if real_layout == live_plan.LAYOUT_HALF:
        # the drawing keeps the top half, the speaker's face the bottom half: a smaller face than a full screen, which
        # the owner asked for at the opening ("split the start screen between the presenter and the title")
        half = height // 2
        state_dict = {**hidden_dict, speaker: WindowState(left=0, top=half, width=width, height=height - half, radius=0,
                                                          alpha=1.0, zoom=1.0)}

        return real_layout, state_dict
    if real_layout != live_plan.LAYOUT_SMALL:
        state_dict = {**hidden_dict, speaker: WindowState(left=0, top=0, width=width, height=height, radius=0,
                                                          alpha=1.0, zoom=1.0)}

        return real_layout, state_dict

    return real_layout, small_dict


def _find_shot_dict(direction: dict,
                    slug: str) -> dict[int, dict]:
    """Give me the director's shots of the scene `slug`, by their animation number."""

    for scene in direction.get("scenes") or []:
        if scene.get("id") == slug:
            return {shot["animation"]: shot for shot in scene.get("shots") or []}

    return {}


def _read_layout(shot: dict) -> str:
    layout = shot.get("layout") or live_plan.LAYOUT_SMALL
    if layout not in live_plan.LAYOUTS:
        raise ValueError(f"the layout {layout!r} is not one of {', '.join(live_plan.LAYOUTS)}")

    return layout


def _find_listen_start_dict(avatar_dict: dict[str, AvatarSpec],
                            speaker: str,
                            start: float,
                            scene_start: float,
                            previous: LiveSegmentSpec | None) -> dict[str, float]:
    """Give me, for each face of the scene that does not speak in the animation starting at `start`, the second its listening
    began: the animation's own start, or the earlier one when the animation before it, in the same scene, had the face listening
    too."""

    listen_start_dict = {}
    for name in avatar_dict:
        if name == speaker:
            continue
        is_listening_before = (previous is not None and previous.scene_start == scene_start
                               and name in previous.listen_start_dict)
        listen_start_dict[name] = previous.listen_start_dict[name] if is_listening_before else start

    return listen_start_dict


def _is_face_listening(segment: LiveSegmentSpec) -> bool:
    """Is a face with a listening clip on the screen while another speaks, in this animation's layout?"""

    for name, avatar in segment.avatar_dict.items():
        if avatar.listening_clip and name != segment.speaker and segment.state_dict[name].alpha > 0:
            return True

    return False


def build_live_plan(placed_list: list[dict],
                    timing_by_slug: dict[str, dict],
                    direction: dict,
                    avatar_dict_by_slug: dict[str, dict[str, AvatarSpec]],
                    stage: LiveStageSpec) -> LivePlanSpec | None:
    """Give me the plan of the video's live moves on `stage`: one segment per animation of every scene in `placed_list` (each
    scene's slug, start and length in the video), with the layout the director's shot gives the animation; None when no
    animation gets a layout other than `small` and no face with a listening clip is on the screen while another speaks, so a
    video with no live move is put together as before."""

    segment_list: list[LiveSegmentSpec] = []
    for scene in placed_list:
        scene_timing = timing_by_slug.get(scene["slug"])
        if "agendaReturn" in scene or scene_timing is None:
            continue
        shot_dict = _find_shot_dict(direction=direction, slug=scene["slug"])
        avatar_dict = avatar_dict_by_slug.get(scene["slug"], {})
        scene_end = scene["start"] + scene["seconds"]
        animation_list = scene_timing["animations"]
        for number, animation in enumerate(animation_list):
            start = scene["start"] if number == 0 else scene["start"] + animation["start"]
            end = scene_end if number == len(animation_list) - 1 else scene["start"] + animation_list[number + 1]["start"]
            shot = shot_dict.get(animation["index"], {})
            speaker = animation.get("speaker") or live_plan.NARRATOR
            layout, state_dict = _build_state_dict(layout=_read_layout(shot), speaker=speaker,
                                                   partner=shot.get("partner") or "", avatar_dict=avatar_dict,
                                                   screen=stage.screen)
            swipe = live_plan.SWIPE_DIRECTIONS.get(layout, NO_SWIPE)
            listen_start_dict = _find_listen_start_dict(avatar_dict=avatar_dict, speaker=speaker, start=start,
                                                        scene_start=scene["start"],
                                                        previous=segment_list[-1] if segment_list else None)
            segment_list.append(LiveSegmentSpec(start=start, end=end, scene_start=scene["start"], layout=layout,
                                                speaker=speaker, swipe=swipe, avatar_dict=avatar_dict,
                                                state_dict=state_dict, listen_start_dict=listen_start_dict))
    if all(segment.layout == live_plan.LAYOUT_SMALL and not _is_face_listening(segment) for segment in segment_list):
        return None

    return LivePlanSpec(segment_list=segment_list, move_seconds=stage.move_seconds, screen=stage.screen)


def find_face_speakers(template: str,
                       is_tall: bool,
                       has_presenter: bool,
                       character_id_list: list[str]) -> list[str]:
    """Give me who has a talking face over a scene of `template`: the narrator when the run asks for the presenter and the
    template shows her, and each of `character_id_list` (the characters with a face who speak in the scene) when the
    template shows characters' faces."""

    speaker_list = []
    if has_presenter and presenter_place_service.is_presenter_shown(template=template, is_tall=is_tall):
        speaker_list.append(live_plan.NARRATOR)
    if presenter_place_service.is_character_face_shown(template=template):
        speaker_list += character_id_list

    return speaker_list


def build_face_animation_list(scene_timing: dict,
                         shot_list: list[dict],
                         face_speaker_list: list[str]) -> list[dict]:
    """Give me the animations of a scene that a face fills (the screen, or a half of it), each as {animation, start, end, layout,
    speaker, partner} with its seconds on the scene's own clock: the layout the director's shots in `shot_list` give the
    animation, after the fallback to `small` for a speaker with no face in the scene. An animation shows from the start of the scene
    when it is the first, and to the start of the next animation."""

    shot_dict = {shot["animation"]: shot for shot in shot_list}
    animation_list = scene_timing["animations"]
    face_animation_list = []
    for number, animation in enumerate(animation_list):
        shot = shot_dict.get(animation["index"], {})
        speaker = animation.get("speaker") or live_plan.NARRATOR
        partner = shot.get("partner") or ""
        layout = find_real_layout(layout=_read_layout(shot), speaker=speaker, partner=partner,
                                  face_speaker_list=face_speaker_list)
        if layout == live_plan.LAYOUT_SMALL:
            continue
        start = 0.0 if number == 0 else animation["start"]
        end = animation["end"] if number == len(animation_list) - 1 else animation_list[number + 1]["start"]
        face_animation_list.append({"animation": animation["index"], "start": start, "end": end, "layout": layout,
                               "speaker": speaker, "partner": partner})

    return face_animation_list


def _find_segment_index(plan: LivePlanSpec,
                        seconds: float) -> int | None:
    for index, segment in enumerate(plan.segment_list):
        if segment.start <= seconds < segment.end:
            return index

    return None


def _calculate_eased_progress(progress: float) -> float:
    """A move starts and ends gently: 0 to 1 along a smooth step."""

    return progress * progress * (3 - 2 * progress)


def _calculate_blended_state(before: WindowState,
                 after: WindowState,
                 eased: float) -> WindowState:
    return WindowState(**{name: getattr(before, name) + (getattr(after, name) - getattr(before, name)) * eased
                          for name in WindowState.__dataclass_fields__})


def _build_item_list(state_dict: dict[str, WindowState],
                     source_list: list[LiveSegmentSpec],
                     current: LiveSegmentSpec,
                     seconds: float) -> list[DrawItem]:
    """Give me the windows that show, the biggest first so a small face lies over a big one. A face's clip comes from
    the first segment of `source_list` whose scene has it, and is played from that scene's start. A face that does not
    speak in `current`, the animation the video is in, plays its listening clip from the start of its listening when its scene
    has one, and its talking clip (which stands still while it is silent) when it has none."""

    item_list = []
    for speaker, state in state_dict.items():
        if state.alpha <= 0:
            continue
        for source in source_list:
            avatar = source.avatar_dict.get(speaker)
            if avatar is None:
                continue
            if avatar.listening_clip and speaker != current.speaker:
                listen_seconds = seconds - current.listen_start_dict.get(speaker, current.start)
                item_list.append(DrawItem(speaker=speaker, clip=avatar.listening_clip, clip_seconds=listen_seconds,
                                          state=state, is_listening=True))
            else:
                item_list.append(DrawItem(speaker=speaker, clip=avatar.clip, clip_seconds=seconds - source.scene_start,
                                          state=state))
            break

    return sorted(item_list, key=lambda item: item.state.width * item.state.height, reverse=True)


def find_frame_layout(plan: LivePlanSpec,
                      seconds: float) -> FrameSpec:
    """Give me what the video shows `seconds` into it: for the first moments of an animation whose layout differs from the
    animation before, the windows halfway between the two layouts (a swipe: both whole screens, moved), else the animation's
    windows standing still."""

    index = _find_segment_index(plan=plan, seconds=seconds)
    if index is None:
        return FrameSpec(screen_list=[ScreenSpec(offset=(0, 0), item_list=[])])
    segment = plan.segment_list[index]
    elapsed = seconds - segment.start
    move_length = min(plan.move_seconds, segment.end - segment.start)
    if index == 0 or elapsed >= move_length:
        return FrameSpec(screen_list=[ScreenSpec(offset=(0, 0), item_list=_build_item_list(
            state_dict=segment.state_dict, source_list=[segment], current=segment, seconds=seconds))])
    previous = plan.segment_list[index - 1]
    eased = _calculate_eased_progress(elapsed / move_length)
    if segment.swipe != NO_SWIPE:
        width, height = plan.screen
        swipe_x, swipe_y = segment.swipe
        old_offset = (round(swipe_x * width * eased), round(swipe_y * height * eased))
        new_offset = (round(-swipe_x * width * (1 - eased)), round(-swipe_y * height * (1 - eased)))

        return FrameSpec(screen_list=[
            ScreenSpec(offset=old_offset, item_list=_build_item_list(state_dict=previous.state_dict,
                                                                       source_list=[previous, segment],
                                                                       current=segment, seconds=seconds)),
            ScreenSpec(offset=new_offset, item_list=_build_item_list(state_dict=segment.state_dict,
                                                                       source_list=[segment, previous],
                                                                       current=segment, seconds=seconds))])
    blended_dict = {}
    for speaker in {*previous.state_dict, *segment.state_dict}:
        after = segment.state_dict.get(speaker)
        before = previous.state_dict.get(speaker)
        before = before if before is not None else replace(after, alpha=0.0)
        after = after if after is not None else replace(before, alpha=0.0)
        blended_dict[speaker] = _calculate_blended_state(before=before, after=after, eased=eased)

    return FrameSpec(screen_list=[ScreenSpec(offset=(0, 0), item_list=_build_item_list(
        state_dict=blended_dict, source_list=[segment, previous], current=segment, seconds=seconds))])
