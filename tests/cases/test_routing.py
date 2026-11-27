"""Every branch of every routing function. Pure functions of state, so each is one line.

The video pipeline routes outline -> script -> narration -> the director's plan -> the scene loop -> assembly. A failed
phase leaves the graph; the scene loop is entered only with scenes queued and the scene phase selected, and left when
the queue is spent or drained.
"""

from support import harness

from graph import routing
from graph.nodes.chain_attempt_loop import chain_attempt_loop_runner
from models import output_contract

ENUMERATE, NARRATE, DIRECT, WORK, FINALIZE = (output_contract.PHASE_NUMBERS[name]
                                              for name in ("enumerate", "narrate", "direct", "work", "finalize"))
DONE_PHASES = {"enumerate": "complete", "script": "complete", "narrate": "complete", "direct": "complete"}


def _build_state(**changes) -> dict:
    state = {"phases": dict(DONE_PHASES), "queue": ["a", "b"], "cursor": 0, "is_drained": False,
             "first_phase": ENUMERATE, "last_phase": FINALIZE}
    state.update(changes)

    return state


def test_a_failed_phase_before_the_loop_stops_the_run():
    harness.check("failed outline", routing.route_after_enumerate(_build_state(phases={"enumerate": "failed"})) == "failed")
    harness.check("no outline status", routing.route_after_enumerate(_build_state(phases={})) == "failed")
    harness.check("failed script", routing.route_after_script(_build_state(phases={"script": "failed"})) == "failed")
    harness.check("failed narration", routing.route_after_narrate(_build_state(phases={"narrate": "failed"})) == "failed")
    harness.check("failed plan", routing.route_after_direct(_build_state(phases={"direct": "failed"})) == "failed")


def test_the_phases_before_the_loop_run_in_order():
    harness.check("outline -> script", routing.route_after_enumerate(_build_state()) == "script")
    harness.check("script -> narrate", routing.route_after_script(_build_state()) == "narrate")
    harness.check("narrate -> direct", routing.route_after_narrate(_build_state()) == "direct")


def test_a_queue_with_scenes_enters_the_loop():
    harness.check("scenes and a selected scene phase enter the loop",
                  routing.route_after_direct(_build_state()) == "work_one")
    harness.check("the loop-back edge keeps going", routing.route_queue(_build_state(cursor=1)) == "work_one")


def test_both_edges_into_the_loop_agree_on_an_empty_queue():
    empty = _build_state(queue=[])
    harness.check("an empty queue skips the loop on the way in", routing.route_after_direct(empty) == "finalize")
    harness.check("and on the way round", routing.route_queue(empty) == "finalize")


def test_a_spent_or_drained_queue_leaves_the_loop():
    harness.check("spent", routing.route_queue(_build_state(cursor=2)) == "finalize")
    harness.check("drained", routing.route_queue(_build_state(is_drained=True)) == "finalize")


def test_a_run_told_to_stop_early_leaves_the_graph():
    harness.check("a run that stops at narration leaves after the plan's pass",
                  routing.route_after_direct(_build_state(last_phase=NARRATE)) == "done")
    harness.check("a run that stops at the plan leaves after it",
                  routing.route_after_direct(_build_state(last_phase=DIRECT)) == "done")
    harness.check("a run that stops at the scenes leaves after the loop",
                  routing.route_queue(_build_state(cursor=2, last_phase=WORK)) == "done")
    harness.check("and so does a drain under it",
                  routing.route_queue(_build_state(is_drained=True, last_phase=WORK)) == "done")


def test_a_run_that_starts_after_the_loop_never_enters_it():
    late = _build_state(first_phase=FINALIZE)
    harness.check("a run of the assembly alone goes straight to it", routing.route_after_direct(late) == "finalize")
    harness.check("and the loop-back edge agrees", routing.route_queue(late) == "finalize")


def test_the_chain_loop_asks_again_until_the_budget_is_spent():
    decide = chain_attempt_loop_runner._decide_next_action
    harness.check("no findings is an acceptance", decide([], 1, 3) == "accept")
    harness.check("findings with budget left is a retry", decide([{"code": "X"}], 1, 3) == "retry")
    harness.check("findings on the last attempt exhaust the item", decide([{"code": "X"}], 3, 3) == "exhausted")


def test_the_last_attempt_with_only_soft_findings_is_accepted_and_one_hard_finding_still_exhausts_defect():
    # Defect: a plan or a script refused six times for a matter of taste (a length, a slide count, a short intro) ended
    # the whole run as failed and lost its video. Fix: findings marked soft refuse an attempt while the budget lasts,
    # and the last attempt is accepted when every finding left is soft.
    decide = chain_attempt_loop_runner._decide_next_action
    soft, hard = {"code": "OUTLINE_SLIDES", "soft": True}, {"code": "C_MISSING"}
    harness.check("soft findings with budget left are a retry", decide([soft], 1, 3) == "retry")
    harness.check("soft findings on the last attempt are accepted", decide([soft, soft], 3, 3) == "accept_soft")
    harness.check("a hard finding beside a soft one still exhausts", decide([soft, hard], 3, 3) == "exhausted")
