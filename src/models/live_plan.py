"""The carriers of a tall video's live moves: which talking faces a scene has, where a face's window stands at one moment,
and the pieces of the video (one per animation) the director gave a layout to."""

from __future__ import annotations

from dataclasses import dataclass, field

NARRATOR = "narrator"                                         # the speaker id of the presenter: the narrator's animations
LAYOUT_SMALL = "small"                                        # the drawing, the faces small where they stand today
LAYOUT_FULL = "full"                                          # the animation's speaker fills the screen
LAYOUT_SPLIT = "split"                                        # the animation's speaker on the top half, a partner below
SWIPE_PREFIX = "swipe-"                                       # `swipe-left`, `swipe-right`, `swipe-up`, `swipe-down`
SWIPE_DIRECTIONS = {"swipe-left": (-1, 0), "swipe-right": (1, 0), "swipe-up": (0, -1), "swipe-down": (0, 1)}
LAYOUT_HALF = "half"                                          # the drawing on the top half, the animation's speaker below
LAYOUTS = (LAYOUT_SMALL, LAYOUT_FULL, *SWIPE_DIRECTIONS, LAYOUT_SPLIT, LAYOUT_HALF)   # every value the director's `layout` may hold


@dataclass(frozen=True)
class AvatarSpec:
    """One face that talks in a scene: who it is, its talking clip, and the square it stands in when it is small."""

    speaker: str                                              # `narrator` for the presenter, else the character's id
    clip: str                                                 # the talking clip, as long as the scene
    place: tuple[int, int, int]                               # left, top and side of its small round face
    listening_clip: str = ""                                  # the face listening, played forward and back while another speaks; "" for none


@dataclass(frozen=True)
class WindowState:
    """Where one face's window is on the screen and how it looks: its rectangle, how round its corners are (half its
    side makes a circle), how visible it is, and how big the face shows in it (a window's width over `zoom` is the part
    of the face's picture it shows)."""

    left: float
    top: float
    width: float
    height: float
    radius: float
    alpha: float
    zoom: float


@dataclass(frozen=True)
class LiveSegmentSpec:
    """One animation's stretch of the video: from `start` to `end` seconds, in one scene, shown in one layout."""

    start: float
    end: float
    scene_start: float                                        # where the scene's own clock starts in the video
    layout: str                                               # what the screen shows, after a fallback to `small`
    speaker: str
    swipe: tuple[int, int]                                    # the way the old picture leaves, (0, 0) for no swipe
    avatar_dict: dict[str, AvatarSpec]                        # the faces that talk in this scene, by speaker
    state_dict: dict[str, WindowState]                        # each face's window while this segment holds
    # for each face that does not speak in this segment, the second its stretch of listening began: the start of the
    # first animation of the run of animations in this scene where it did not speak
    listen_start_dict: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class LiveStageSpec:
    """The screen the moves happen on: its size in pixels, and how long a move lasts."""

    screen: tuple[int, int]
    move_seconds: float


@dataclass(frozen=True)
class LivePlanSpec:
    """Every segment of the video in order, how long a move lasts, and the screen's size in pixels."""

    segment_list: list[LiveSegmentSpec]
    move_seconds: float
    screen: tuple[int, int]


@dataclass(frozen=True)
class DrawItem:
    """One window to draw at one moment: which clip, how far into it, and the window's state. A clip that is
    `is_listening` is a loop: it plays forward and back for as long as the face listens, `clip_seconds` counted from the
    start of that listening."""

    speaker: str
    clip: str
    clip_seconds: float
    state: WindowState
    is_listening: bool = False


@dataclass(frozen=True)
class ScreenSpec:
    """One whole picture of the screen: the drawing under the windows, moved by `offset` pixels, and the windows."""

    offset: tuple[int, int]
    item_list: list[DrawItem]


@dataclass(frozen=True)
class FrameSpec:
    """What one frame of the video shows: one screen, or two while a swipe moves one over the other (the old one first)."""

    screen_list: list[ScreenSpec]
