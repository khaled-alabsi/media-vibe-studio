"""The empty light look's web template (`dust_steps`), read off the drawn page: the dancer comes with the light and leaves steps, she goes and both stay, smaller
steps follow, the curtain rises on the empty light, and a plan the stage cannot follow is refused by name. The contract and list cases need no page."""

import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from support import harness
from support import page_probe

import config
from graph.nodes import finalize_run_node
from models.validation_report import ValidationReport
from services import web_template_contract_service

TOOL = "dust_steps"
READ_STATE = "return window.dustState;"
FOOT_START = {"second": 0, "x": 0.4, "y": 0.9}
FOOT_END = {"second": 8, "x": 0.6, "y": 0.9}


@lru_cache(maxsize=None)
def _write_clip(seconds: int) -> str:
    """Give me the path of a film of a pale figure before plain black."""

    path = Path(tempfile.mkdtemp()) / f"dancer-{seconds}.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s=480x640:r=25:d={seconds}",
                    "-vf", "drawbox=x=200:y=160:w=80:h=420:color=white:t=fill", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "5", str(path)], check=True)

    return str(path)


def _event(animation: int, action: str, at: float = 0.0) -> tuple[int, dict]:
    return animation, {"action": action, "targets": [], "at": at}


def _make_dance(seconds: int = 8) -> dict:
    return {"clip": {"src": _write_clip(seconds), "track": [FOOT_START, FOOT_END]}}


def _make_case(data: dict, event_list: list[tuple[int, dict]], time: float = page_probe.LATE) -> dict:
    """Give me a probe case of the tall frame, drawn in the quick way the layout checks use."""

    case = page_probe.make_case(TOOL, data, event_list, READ_STATE, time=time, resolution=page_probe.TALL)
    case["timeline"]["layoutOnly"] = True

    return case


def test_the_contract_holds_and_every_list_knows_the_tool():
    contract = web_template_contract_service.load_web_template_contracts()[TOOL]
    render = config.settings.render
    report = ValidationReport(subject=TOOL)
    web_template_contract_service.check_scene(template=TOOL, scene_data=contract.example["data"], events=contract.example["events"], report=report)
    harness.check("the example passes its own contract", report.ok, str(report.as_dict()))
    harness.check("it is offered in a tall video alone and with no headline",
                  TOOL in render.tall_templates and TOOL in render.tall_only_templates and TOOL in render.no_headline_templates)
    harness.check("it writes no words, so the subtitles stay on", TOOL not in finalize_run_node.WORD_WRITING_TEMPLATES)


def test_the_dancer_goes_and_the_light_and_smaller_steps_stay():
    event_list = [_event(1, "dance"), _event(2, "vanish"), _event(3, "follow")]
    [dancing, gone, followed] = page_probe.probe([_make_case(_make_dance(), event_list, time=time) for time in (2.8, 5.5, 9.5)])
    harness.check("she dances in the light", dancing["there"] == 1 and dancing["lamp"] == 1, str(dancing))
    harness.check("her steps lie in the dust", dancing["stepCount"] >= 3, str(dancing))
    harness.check("she is gone, and the light is still on", gone["there"] == 0 and gone["lamp"] == 1, str(gone))
    harness.check("her steps stay when she is gone", gone["stepCount"] >= dancing["stepCount"], f"{dancing} {gone}")
    harness.check("somebody's steps come after hers", followed["there"] == 0 and followed["stepCount"] >= 3, str(followed))
    for state in (dancing, gone, followed):
        harness.check("the light stands whole on the boards in the picture", 0 < state["pool"]["x"] < 1080 and 0 < state["pool"]["y"] < 1920, str(state))


def test_the_curtain_rises_on_a_light_with_nobody_in_it():
    event_list = [_event(1, "light"), _event(2, "rise"), _event(3, "near")]
    [shut, rising, open_state] = page_probe.probe([_make_case({"curtain": True}, event_list, time=time) for time in (2.8, 5.5, 9.5)])
    harness.check("the curtain is shut at first", shut["lifted"] == 0, str(shut))
    harness.check("it rises slowly", 0 < rising["lifted"] < 1, str(rising))
    harness.check("it is up at the end, on the light with nobody in it", open_state["lifted"] == 1 and open_state["lamp"] == 1 and open_state["there"] == 0, str(open_state))


def test_a_plan_the_stage_cannot_follow_is_refused_by_name():
    dance = _make_dance()
    refused_dict = {"a dance with no film": ({}, [_event(1, "dance")], "no `clip`"),
                    "a dancer behind the curtain": ({**dance, "curtain": True}, [_event(1, "dance"), _event(2, "rise")], "behind the shut curtain"),
                    "a dancer who goes before she came": (dance, [_event(1, "vanish"), _event(1, "dance", at=0.3)], "vanishes before she is there"),
                    "a film that ends too early": (_make_dance(3), [_event(1, "dance"), _event(3, "vanish")], "her clip has"),
                    "steps after hers while she dances": (dance, [_event(1, "dance"), _event(1, "follow", at=0.6), _event(2, "vanish")], "while she still dances"),
                    "a curtain that is not there": ({}, [_event(1, "light"), _event(2, "rise")], "a curtain rises that the scene does not have"),
                    "a curtain that stays shut": ({"curtain": True}, [_event(1, "light")], "never rises")}
    result_list = page_probe.probe_results([_make_case(data, event_list) for data, event_list, _ in refused_dict.values()])
    for (name, (_, _, word)), result in zip(refused_dict.items(), result_list):
        harness.check(f"{name}: refused by name", word in result.get("error", ""), str(result)[:400])
