"""The fade at the end of a scene: every web scene fades out over its last half second, and a scene that is a full-screen
film (a screen recording filling the video, the arcade machine) fades to black, so that a cut between two dark scenes
never shows the look's light page between them. Each case opens the tool's page in a browser through the page probe
(`support/page_probe.py`), seeks to a second and reads what is behind the scene's content at that second."""

from support import harness
from support.page_probe import make_case, probe, rgb, theme

from services import web_template_contract_service

LAST_SECOND = 9.58                                            # page_probe.SCENE_SECONDS is 9.6: the last frame of the scene, its fade started half a second before
MID_SCENE_SECOND = 5.0
BLACK = "rgb(0, 0, 0)"
MAX_DARK_CHANNEL = 20                                         # a colour whose red, green and blue are all under this reads as black on a screen
ARCADE_STYLE = {**theme.STYLES["arcade"], "NAME": "arcade", "HEADER": theme.STYLES["arcade"]["TEXT"]}
READ_BACKDROP = """
  const bodyStyle = getComputedStyle(document.body);
  return {background: bodyStyle.backgroundColor, grid: bodyStyle.backgroundImage,
          stage: parseFloat(getComputedStyle(document.getElementById("stage")).opacity)};
"""


def _read_backdrop(template: str,
                   data: dict,
                   event_list: list[tuple[int, dict]],
                   second: float) -> dict:
    """Give me the body's colour, its grid and the stage's opacity of `template`'s scene at `second`, in the arcade look."""

    case = make_case(template=template, data=data, event_list=event_list, script=READ_BACKDROP, time=second, style=ARCADE_STYLE)
    backdrop = probe([case])[0]
    assert backdrop is not None, "the page was not built"

    return backdrop


def _read_recording_data(layout: str) -> dict:
    example = web_template_contract_service.load_web_template_contracts()["screen_recording"].example

    return {"src": example["data"]["src"], "layout": layout}


def test_a_full_screen_recording_fades_to_black_and_not_to_the_looks_light_page_defect() -> None:
    # The defect: the last half second of a game film faded to the arcade look's pale lavender page with its faint grid,
    # and the next scene's dark film then cut in on it, a flash of about half a second between two dark scenes.
    # The fix: a scene that is a full-screen film fades to black, which the next dark scene starts from.
    page_colour = rgb(ARCADE_STYLE["BACKGROUND"])
    event_list = [(1, {"action": "play"})]
    data = _read_recording_data(layout="full")

    middle = _read_backdrop(template="screen_recording", data=data, event_list=event_list, second=MID_SCENE_SECOND)
    last = _read_backdrop(template="screen_recording", data=data, event_list=event_list, second=LAST_SECOND)

    harness.check("a film in the middle of its scene stands on the look's page", middle["background"] == page_colour, str(middle))
    harness.check("the last frame of the film has faded out", last["stage"] < 0.05, str(last))
    harness.check("what is behind the film's last frame is black", last["background"] == BLACK, str(last))
    harness.check("the look's faint grid is gone from behind the film's last frame", last["grid"] == "none", str(last))


def test_the_arcade_machine_fades_into_its_own_dark_room_and_not_the_looks_light_page() -> None:
    # The machine paints its own near-black room on the page, so its fade needs no change; this keeps it that way.
    data = web_template_contract_service.load_web_template_contracts()["arcade_machine"].example["data"]

    last = _read_backdrop(template="arcade_machine", data=data, event_list=[(1, {"action": "show"})], second=LAST_SECOND)
    channel_list = [int(value) for value in last["background"].removeprefix("rgb(").removesuffix(")").split(",")]

    harness.check("the last frame of the machine has faded out", last["stage"] < 0.05, str(last))
    harness.check("what is behind the machine's last frame is dark", max(channel_list) < MAX_DARK_CHANNEL, str(last))


def test_a_recording_in_a_frame_still_fades_to_the_looks_page() -> None:
    # A recording that does not fill the video stands on the look's page, so its fade is a fade into that page.
    page_colour = rgb(ARCADE_STYLE["BACKGROUND"])
    data = _read_recording_data(layout="framed")

    last = _read_backdrop(template="screen_recording", data=data, event_list=[(1, {"action": "play"})], second=LAST_SECOND)

    harness.check("a framed recording fades into the look's page", last["background"] == page_colour and last["stage"] < 0.05, str(last))
