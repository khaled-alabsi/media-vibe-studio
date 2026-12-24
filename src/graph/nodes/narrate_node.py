"""Phase 3: speak every animation with the local voice and write each animation's measured start and end to `03_timing.json`.

Plain code: no model, no retry. A run that did not ask for it reads the file when a later phase needs it.
"""

from __future__ import annotations

from langchain_core.runnables import RunnableConfig

from graph.graph_state import RunState
from graph.nodes.retry_loop import attempt_request_builder
from models import output_contract
from models import output_kind
from run_state.run_context import RunContext
from services import animation_timing_service
from services import draft_pace_service
from services import narration_service
from services import performance_log_service
from services import phase_file_service
from services import presenter_service
from services import run_input_service
from services import tts_service
from services import unchanged_picture_service
from services import voice_line_check_service
from services import voice_pitch_service
from steps import mood_director_service
from steps import validation_service
from utils import json_store_utils

PHASE = "narrate"
PHASE_NUMBER = output_contract.PHASE_NUMBERS[PHASE]
# The later phases that read this phase's file: the director, the scene loop and the assembly.
READER_PHASE_NUMBERS = tuple(output_contract.PHASE_NUMBERS[name] for name in ("direct", "work", "finalize"))
# Which validator judges this phase's file.
TIMING_KIND = "timing"
# The asked length may be missed by this share before a warning line is printed.
LENGTH_WARNING_SHARE = 0.2


def _end(ctx: RunContext,
         state: RunState,
         status: str) -> dict:
    ctx.store.set_phase(PHASE, status)

    return {"phases": {**state.get("phases", {}), PHASE: status}}


def _judge_on_disk(ctx: RunContext,
                   state: RunState,
                   is_written_now: bool) -> dict:
    report = validation_service.validate_or_report_crash(
        ctx, attempt_request_builder.build_standalone_request(ctx, TIMING_KIND))
    if report.ok:
        if not is_written_now:
            ctx.log.info(f"phase {PHASE_NUMBER}: reading {output_contract.TIMING_FILE} from disk")
        return _end(ctx, state, "complete")
    # a Short over its limit says what to do instead: running phase 3 again never fixes it, so its finding is printed whole
    shorts_finding_list = [finding for finding in report.findings if finding.code == "TIMING_SHORTS_LENGTH"]
    if shorts_finding_list:
        ctx.log.error(f"phase {PHASE_NUMBER} failed: {shorts_finding_list[0].detail}; {shorts_finding_list[0].fix}")

        return _end(ctx, state, "failed")
    ctx.log.error(f"phase {PHASE_NUMBER} failed: {output_contract.TIMING_FILE} is missing or invalid "
                  f"({report.render_summary()}); run `--phase {PHASE_NUMBER}` first")

    return _end(ctx, state, "failed")


def narrate_node(state: RunState,
                 config: RunnableConfig) -> dict:
    ctx: RunContext = config["configurable"]["ctx"]
    is_asked_for = state["first_phase"] <= PHASE_NUMBER <= state["last_phase"]
    is_needed = any(state["first_phase"] <= number <= state["last_phase"] for number in READER_PHASE_NUMBERS)

    # STEP 1: not asked for, or done in this run: read from disk when needed
    if not is_asked_for or ctx.store.get_phase(PHASE) == "complete":
        if not is_asked_for and not is_needed:
            return {"phases": {**state.get("phases", {}), PHASE: "complete"}}
        return _judge_on_disk(ctx, state, is_written_now=False)

    # STEP 2: a dry run speaks nothing
    if state.get("is_dry_run"):
        ctx.log.info(f"phase {PHASE_NUMBER}: [dry-run] narration is local TTS and writes nothing here")
        return {"phases": {**state.get("phases", {}), PHASE: "complete"}}

    # STEP 3: speak every animation, or time it by the kind's rule when the run has no voice, and write the file
    run_input = run_input_service.read_run_input(ctx.paths.output_root)
    kind = run_input["outputKind"]
    is_voiced = kind in output_kind.VOICED_KINDS
    ctx.log.info("")
    ctx.log.info(f"phase {PHASE_NUMBER}: " + ("speaking the narration" if is_voiced
                                               else "timing the animations without a voice"))
    handles = performance_log_service.start_unit(ctx, PHASE, None)
    script_path = phase_file_service.build_phase_file_path(ctx.paths, output_contract.PHASE_NUMBERS["script"])
    script = json_store_utils.read_json(script_path)
    if is_voiced:
        # the narrator speaks with the voice a studio project chose, else the voice of the face that will say it on
        # screen: the planner chose the face in phase 1
        face = presenter_service.read_video_face(output_root=ctx.paths.output_root, run_input=run_input)
        face_voice = run_input.get("studioVoice") or (presenter_service.find_face_voice_id(face) if face else "")
        # a voice personality chosen: the mood director gives each line the mood that personality says it in (a line whose mood
        # the person set by hand keeps it)
        script = mood_director_service.choose_moods(ctx=ctx, script=script, personality=run_input.get("personality") or "")
        try:
            narrator_voice = tts_service.find_narrator_voice(language=run_input["language"], face_voice=face_voice)
            if face_voice and narrator_voice == face_voice:
                owner = "the project's chosen" if run_input.get("studioVoice") else f"{face}'s"
                ctx.log.info(f"  the narrator speaks with {owner} voice, {face_voice}")
            # a character with a face speaks with that face's voice, or the kind of voice its sex says
            timing = narration_service.narrate_script(script=script, language=run_input["language"],
                                                      output_root=ctx.paths.output_root, face_voice=face_voice,
                                                      face_looks=presenter_service.find_face_looks(
                                                          script.get("characters") or []),
                                                      personality=run_input.get("personality") or "",
                                                      lead_in_s=run_input_service.find_lead_in_seconds(run_input=run_input),
                                                      report_line=lambda line: ctx.log.info(f"  {line}"))
        except tts_service.NarrationUnavailable as missing:
            ctx.log.error(f"phase {PHASE_NUMBER} failed: {missing}")
            performance_log_service.record_phase(ctx, PHASE, "failed", handles)
            return _end(ctx, state, "failed")
    else:
        timing = animation_timing_service.time_script_without_voice(script, run_input["language"], kind,
                                                               float(run_input["durationSeconds"]))
    phase_file_service.write_phase_file(ctx.paths, PHASE_NUMBER, timing)
    if is_voiced:
        # a final voice the fast preview has no pace for yet is measured on this run's own lines, once
        draft_pace_service.record_pace_if_new(narrator_voice=narrator_voice, language=run_input["language"],
                                              run_dir=ctx.paths.output_root, log=ctx.log)
    # the voice-line check: one line for the whole pass, and one for each line still not heard right after being spoken again
    summary_line = voice_line_check_service.build_summary_line(timing)
    if summary_line:
        ctx.log.info(f"  {summary_line}")
    for failed_line in voice_line_check_service.find_failed_lines(timing):
        ctx.log.warning(failed_line)
    for unfinished_line in voice_line_check_service.find_unfinished_lines(timing):
        ctx.log.warning(unfinished_line)
    if is_voiced:
        for feeling_line in voice_pitch_service.find_feeling_lines(timing=timing, output_root=ctx.paths.output_root):
            ctx.log.warning(feeling_line)
    for unchanged_line in unchanged_picture_service.find_unchanged_stretches(timing=timing, output_root=ctx.paths.output_root):
        ctx.log.warning(unchanged_line)

    # STEP 4: judge the file, and say once when the animations miss the asked length; an image asks for none
    asked = float(run_input["durationSeconds"])
    what, lasts = ("narration", "lasts") if is_voiced else ("animations", "last")
    if kind != output_kind.IMAGE and abs(timing["totalSeconds"] - asked) > LENGTH_WARNING_SHARE * asked:
        ctx.log.warning(f"  the {what} {lasts} {timing['totalSeconds']:.0f} s; {asked:.0f} s was asked")
    else:
        ctx.log.info(f"  {what} {timing['totalSeconds']:.1f} s over {len(timing['scenes'])} scene(s)")
    update = _judge_on_disk(ctx, state, is_written_now=True)
    performance_log_service.record_phase(ctx, PHASE, update["phases"][PHASE], handles)

    return update
