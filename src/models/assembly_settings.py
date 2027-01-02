"""How the joined video shows its picture: the animations' text burned in or not, and the shape of the canvas."""

from __future__ import annotations

from dataclasses import dataclass, field

from models import video_format


@dataclass(frozen=True)
class AssemblySettings:
    """The choices the assembly makes about the picture, read from the run's input."""

    is_burning_captions: bool                                 # each animation's text is written on the picture
    video_format_name: str = video_format.LANDSCAPE           # shorts puts the picture on a 1080 x 1920 canvas
    # `--presenter`: each scene's slug and the clip of the presenter speaking its narration; a scene with none (a
    # title, the hosts, a fallback card) shows no presenter
    presenter_clips: dict[str, str] = field(default_factory=dict)
    # the slugs of the scenes she opens the video on, standing big in the middle (a tall video's title); every other
    # scene shows her small in the corner
    presenter_opening_slugs: list[str] = field(default_factory=list)
    # the presenter's listening clip, played while a character speaks and she is on the screen; "" for none
    presenter_listening_clip: str = ""
    # the script characters a face shows: each scene's slug and, for every character who speaks in it, the clip of its
    # face speaking only its own animations, who it is and the face's place on the screen as
    # `{"speaker": character id, "clip": path, "place": (left, top, side), "listening": path}`; "listening" is the
    # face's listening clip, played while another speaks, and may be left out
    character_clips: dict[str, list[dict]] = field(default_factory=dict)
    # a studio project's avatars: each scene's slug and `{"shape": "circle", "place": (left, top, side)}`, the place
    # the owner chose for its round face; a scene with none uses the presenter's own round face and place
    avatar_looks: dict[str, dict] = field(default_factory=dict)
    # the slugs of the scenes whose picture writes their spoken words itself (a quote card): no subtitles are burned
    # over them, so the same words never stand twice on the screen; a subtitle in another language is burned, and the
    # subtitle file holds both
    word_writing_slugs: list[str] = field(default_factory=list)
    # the same for single spoken lines: each scene's slug and the numbers of its animations whose words a quote on the picture writes
    written_animation_dict: dict[str, list[int]] = field(default_factory=dict)
    # the lines in which the next line's quote comes in already: each scene's slug and, by the number of such a line, the second of the
    # scene its quote comes in, where the line's burned subtitle ends
    quote_start_dict: dict[str, dict[int, float]] = field(default_factory=dict)
    has_caption_box: bool = True                              # false: the burned words stand on the picture with a shadow and no dark box
