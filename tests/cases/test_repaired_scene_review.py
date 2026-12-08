"""The reviewer of a repaired scene is told the faults the scene was sent back for. No model host, no render: the stills
are tiny pictures and the reviewer's call is a stand-in that keeps the messages it was sent."""

import logging
import tempfile
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

from support import harness

from graph.nodes.retry_loop import attempt_request_builder
from models.attempt_request import AttemptRequest
from models.job_retry_context import JobRetryContext
from services import call_log_service
from services import chain_dispatch_service
from services import media_probe_service
from services import presenter_service
from services import run_input_service
from services import scene_build_service

SLUG = "s02-order-path"
TIMING = {"slug": SLUG, "duration": 6.0,
          "animations": [{"index": 1, "start": 0.0, "end": 3.0, "seconds": 3.0, "text": "The order arrives."},
                         {"index": 2, "start": 3.0, "end": 6.0, "seconds": 3.0, "text": "The cook takes it."}]}
SENT_BACK_FINDINGS = [
    {"code": "CUT_ISSUE", "detail": "the final review (major): the cup is drawn over the till's label",
     "fix": "move the cup left of the till"},
    {"code": "REDO_REQUEST", "detail": "the cook's hat is missing", "fix": "change the scene so that: the cook wears a hat"}]


class _FakeResult:
    """What the reviewer's call returns: an answer that parsed to no faults."""

    parsed = {"issues": [], "summary": "clear"}
    duration_s = 0.1
    finish_reason = "stop"

    def as_speed_dict(self) -> dict:
        return {}

    def as_call_log(self) -> dict:
        return {"parsed": self.parsed}


def _job(first_findings: list[dict]) -> JobRetryContext:
    return JobRetryContext(role="worker", phase="work", job_kind="visualize", snapshot_targets=[],
                           inputs={"slug": SLUG, "output_kind": "video", "timing": TIMING,
                                   "plan": {"template": "motion", "shots": []}, "item": {"role": "body"}},
                           first_findings=first_findings)


def _build_request(first_findings: list[dict]) -> AttemptRequest:
    ctx = SimpleNamespace(repository=Path("."), module="m", paths=None, ignore=None)
    state = {"attempt": 1, "findings": first_findings, "is_repairing": bool(first_findings)}

    return attempt_request_builder.build_attempt_request(ctx, _job(first_findings), state)


def _ask_reviewer(request: AttemptRequest) -> str:
    """Review the scene as the program does, and give me the reviewer's human message as one text."""

    root = Path(tempfile.mkdtemp())
    (root / "05_scenes" / SLUG).mkdir(parents=True)
    ctx = SimpleNamespace(paths=SimpleNamespace(output_root=root), run_dir=root, model=None,
                          log=logging.getLogger("repaired-review-test"))
    kept: list[list] = []

    def cut_frames(video: Path, seconds: list[float], out_dir: Path, width: int = 960) -> list[Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        path_list = []
        for second in seconds:
            path = out_dir / f"t{second:07.2f}.png"
            Image.new("RGB", (8, 8), "#203040").save(path)
            path_list.append(path)

        return path_list

    def keep_call(model, role: str, job_kind: str, messages: list, attempt_dir: Path) -> _FakeResult:
        kept.append(messages)

        return _FakeResult()

    stand_in_list = [(media_probe_service, "extract_frames", cut_frames),
                     (presenter_service, "read_video_face", lambda output_root, run_input: ""),
                     (run_input_service, "read_run_input", lambda output_root: {}),
                     (chain_dispatch_service, "invoke_chain", keep_call),
                     (call_log_service, "append_sub_call_metrics", lambda run_dir, where, result: None)]
    original_list = [getattr(module, name) for module, name, _stand_in in stand_in_list]
    for module, name, stand_in in stand_in_list:
        setattr(module, name, stand_in)
    try:
        scene_build_service._review_scene(ctx, root / "05_scenes" / SLUG, TIMING, request)
    finally:
        for (module, name, _stand_in), original in zip(stand_in_list, original_list):
            setattr(module, name, original)
    human = kept[0][1]

    return "\n".join(part["text"] for part in human.content if part["type"] == "text")


def test_a_reviewer_of_a_repaired_scene_is_told_every_fault_it_was_sent_back_for_defect():
    # Defect: a scene the final review (or a redo with a reason) sent back was repaired by an enhancer told the faults, but
    # the reviewer that judged the repaired render was told none of them, so it could not check each one was fixed.
    # Fix: the job's first findings reach the reviewer's request, listed (code, detail, fix) under a heading that says to
    # refuse the render while any of them still shows.
    text = _ask_reviewer(_build_request(SENT_BACK_FINDINGS))
    note_part = text.split("Animation 1.")[0]
    for finding in SENT_BACK_FINDINGS:
        harness.check(f"the request lists {finding['code']} with its detail and its fix",
                      f"{finding['code']}: {finding['detail']}" in note_part and finding["fix"] in note_part, note_part)
    harness.check("under a heading that sends the scene back and says to refuse a render that still shows one",
                  "sent back" in note_part and "refuse" in note_part.lower() and "still visible" in note_part, note_part)
    harness.check("and says to judge the rest as usual", "as usual" in note_part, note_part)
    harness.check("the scene's own animations and stills follow as before",
                  "Animation 1." in text and "Animation 2." in text and "Halfway through the animation:" in text, text)


def test_a_first_render_is_reviewed_with_no_sent_back_heading():
    # Without first findings the reviewer's request holds no sent-back heading and no finding code.
    request = _build_request([])
    harness.check("the request carries no sent-back findings", request.sent_back_findings == [], str(request.sent_back_findings))
    text = _ask_reviewer(request)
    harness.check("the request does not mention a sent-back scene", "sent back" not in text and "refuse" not in text.lower(), text)


def test_the_faults_a_scene_was_sent_back_for_reach_the_reviewer_in_every_attempt_of_the_repair_defect():
    # Defect: the later attempts of a repair are asked with the checks' own refusals as their findings, so the faults the
    # scene was sent back for are no longer in the attempt's findings. Fix: the request carries the job's first findings
    # on every attempt.
    later = attempt_request_builder.build_attempt_request(
        SimpleNamespace(repository=Path("."), module="m", paths=None, ignore=None), _job(SENT_BACK_FINDINGS),
        {"attempt": 2, "findings": [{"code": "TEXT_OVERLAP", "detail": "x", "fix": "y"}], "is_repairing": True})
    harness.check("a later attempt's findings are the checks' own", [f["code"] for f in later.findings] == ["TEXT_OVERLAP"],
                  str(later.findings))
    harness.check("and the sent-back findings are still carried", later.sent_back_findings == SENT_BACK_FINDINGS,
                  str(later.sent_back_findings))
    text = _ask_reviewer(later)
    harness.check("the reviewer is told them on that attempt too",
                  all(finding["code"] in text for finding in SENT_BACK_FINDINGS), text)
    harness.check("and is not given the enhancer's retry note", "YOUR PREVIOUS ANSWER" not in text, text)
