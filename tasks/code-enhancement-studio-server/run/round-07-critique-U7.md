Read: src/graph/graph_assembly.py, src/graph/graph_state.py, src/graph/routing.py, src/graph/nodes/choose_shots_node.py, src/graph/nodes/enumerate_items_node.py, src/graph/nodes/narrate_node.py, src/graph/nodes/write_script_node.py, src/graph/nodes/work_one_node.py, src/graph/nodes/finalize_run_node.py, src/graph/nodes/chain_attempt_loop/chain_attempt_loop_graph.py, src/graph/nodes/chain_attempt_loop/chain_attempt_loop_runner.py, src/graph/nodes/chain_attempt_loop/nodes/invoke_chain_node.py, src/graph/nodes/chain_attempt_loop/nodes/render_scene_node.py, src/graph/nodes/retry_loop/attempt_request_builder.py, src/graph/nodes/retry_loop/nodes/capture_node.py, src/graph/nodes/retry_loop/nodes/record_node.py, src/graph/nodes/retry_loop/nodes/snapshot_node.py, src/graph/nodes/retry_loop/nodes/validate_node.py, src/agent_client/agent_errors.py, src/agent_client/agent_result.py, src/agent_client/attempt_budget.py, src/agent_client/path_sandbox.py, plus the package __init__.py files; for context: src/models/job_retry_context.py, src/services/phase_file_service.py, src/services/chain_dispatch_service.py (invoke_chain), src/services/validation_service.py (CRASH_CODE), src/cli/run_command.py (budget construction), src/models/run_context.py

## U7-F1 — The "read from disk / dry run / failed" gate of a phase is written out four times and must change together
- Where: src/graph/nodes/write_script_node.py:193-237; src/graph/nodes/choose_shots_node.py:69-120; src/graph/nodes/narrate_node.py:60-131 (and :37-57); src/graph/nodes/enumerate_items_node.py:48-54,133-168
- Chain or concern: None.
- Severity: high
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Logic duplicated in places that must change together"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "A fix of a behaviour every phase has is checked in every phase and workflow before it is reported"
- Evidence: `if not is_asked_for or ctx.store.get_phase(PHASE) == "complete":` (write_script_node.py:200; the same line is at choose_shots_node.py:78 and narrate_node.py:67)
- Cause: Each phase node repeats its own `_end` (identical bodies in script, direct and narrate; `_mark_failed` in enumerate), the `is_asked_for`/`is_needed` pair, the "not asked and not needed returns complete" branch, the "validate the file on disk, log, `_end`" branch and the dry-run branch. `{**state.get("phases", {}), PHASE: ...}` is spelled out 17 times across these files. A fix to one phase's gate (a stop signal, a new status, the dry-run rule) has to be found and made in four places, and the copies have already drifted (see U7-F4).
- Fix: Add one small module in graph/nodes (for example `phase_gate.py`) with `end_phase(ctx, state, phase, status)`, `is_asked_for(state, number)`, `is_needed(state, numbers)` and `read_from_disk(ctx, state, phase, number, file_kind, file_name)`, and let the four nodes call it. Keep each node's own STEP 3 (the real work) where it is. Behaviour is unchanged. Other places that would need changing: none outside these files (finalize_run_node.py:450-457 uses the same shapes and can follow later).

## U7-F2 — The refused plan or script is moved aside in the loop runner, so the node's "kept as ..." message can never print
- Where: src/graph/nodes/chain_attempt_loop/chain_attempt_loop_runner.py:97-102; src/graph/nodes/enumerate_items_node.py:114-117; src/graph/nodes/write_script_node.py:230-234
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug" and "Unreachable branch"
- Evidence: `phase_file_service.set_aside_refused(ctx.paths, output_contract.PHASE_NUMBERS[job.phase])` (runner:100)
- Cause: For phases "enumerate" and "script" the runner calls `set_aside_refused` after every rejected attempt, including the last one, before it returns "exhausted". `set_aside_refused` returns `None` when the numbered file is already gone (phase_file_service.py:61-63). The node then calls it a second time, always gets `None`, and so `refused is not None` is never true: "the refused outline is kept as ..." and "the refused script is kept as ..." are never printed. The operator never learns where the refused answer went. Only "direct" (not in `WHOLE_FILE_PHASES`) still gets its message. The same side effect lives in two layers.
- Fix: In the runner, keep the call and log `refused.name` there when the decision is "exhausted" (or have the nodes read the `.refused` path from `phase_file_service` instead of calling `set_aside_refused` again). Delete the second `set_aside_refused` call in enumerate_items_node.py and write_script_node.py. For "direct" keep the node's call or add "direct" to `WHOLE_FILE_PHASES` and drop it from choose_shots_node.py:115 so all three phases behave the same. Other places that would need changing: none.

## U7-F3 — A validator that crashed is retried with paid model calls; the comment says it is not
- Where: src/graph/nodes/retry_loop/nodes/validate_node.py:1-8; src/graph/nodes/chain_attempt_loop/chain_attempt_loop_runner.py:29-39
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Comment that is now wrong"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Give every outcome its own state"
- Evidence: `` `retry_loop_runner._UNREPAIRABLE` carries that code: no amount of repairing the artifact fixes a broken check. `` (validate_node.py:6)
- Cause: There is no `retry_loop_runner` and no `_UNREPAIRABLE` in the project (grep over src finds only comments). `_decide_next_action` answers "retry" for any finding, including `validation_service.CRASH_CODE` ("ITEMS_VALIDATOR_CRASHED"). A crashing check therefore burns every attempt of the budget, one paid model call each, and a scene is marked blocked for a fault in the program, not in the answer. The comment tells the next maintainer the opposite.
- Fix: In `_decide_next_action`, return "exhausted" at once when any finding has `code == validation_service.CRASH_CODE` (import the module, qualified call), and say so in the docstring; correct the validate_node.py docstring to point at this function. If the owner wants the old behaviour, delete the false sentence in validate_node.py instead. Other places that would need changing: services/validation_service.py:191 carries the same stale `retry_loop_runner._UNREPAIRABLE` comment.

## U7-F4 — Phase nodes handle a missing input differently: only enumerate turns it into a failed phase
- Where: src/graph/nodes/enumerate_items_node.py:107-110; src/graph/nodes/write_script_node.py:182-190,225-227; src/graph/nodes/choose_shots_node.py:54-66,105-108
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "A concern handled differently by two chains"; C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Resource not released on failure"
- Evidence: `except BadTarget as missing:` (enumerate_items_node.py:109) against `inputs=_build_script_job(ctx).inputs` / `_build_direction_job(ctx)` with no handler
- Cause: `_build_outline_job`, `_build_script_job` and `_build_direction_job` all call `run_input_service.read_run_input` and `json.loads(ctx.paths.loop_items.read_text(...))`. Enumerate catches `BadTarget`, writes a clear line, sets the phase "failed" and records its time. Script and direct do not: a missing or invalid input raises out of the node after `performance_log_service.start_unit` was called, so the unit is never closed and the phase stays unset in the store. The `OSError`/`JSONDecodeError` of the outline read is unhandled in all three, including enumerate's `_render_outline_request`.
- Fix: Build the job inside the same `try/except (BadTarget, OSError, ValueError)` in write_script_node.py and choose_shots_node.py, and end the phase "failed" with the message, as enumerate does. Best done together with U7-F1 so the failure path exists once.

## U7-F5 — `next(...)` with no default raises a bare StopIteration naming nothing
- Where: src/graph/nodes/work_one_node.py:151,154
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Error without the context to act on it"
- Evidence: `scene_timing = next(scene for scene in timing["scenes"] if scene["slug"] == slug)`
- Cause: When a scene is in the queue but missing from `03_timing.json` or from the direction's scenes (a resume after the outline changed, `--item` on a stale slug), the node raises `StopIteration` with no slug, no file and no phase. Inside a generator-driven runner that becomes an even less readable error. The operator cannot tell which file is stale.
- Fix: Use `next(..., None)` and, when it is `None`, raise the project's missing-input error (`MissingPhaseInput`, as finalize_run_node.py:191 uses) with the slug and the numbered file name. The same for `scene_direction` on line 154.

## U7-F6 — `_list_earlier_accepted_slugs` re-reads the outline, the store and the phase file on every call, twice per scene
- Where: src/graph/nodes/work_one_node.py:81-96,99-105,108-128,182-184
- Chain or concern: None.
- Severity: medium
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop"
- Evidence: `outline = json.loads(ctx.paths.loop_items.read_text(encoding="utf-8"))`
- Cause: `_build_inputs` reads the outline itself (line 152), then `_find_previous_spec` and, for motion scenes, `_list_earlier_places` each call `_list_earlier_accepted_slugs`, which parses the outline again, lists the store and reads the work phase file. `_list_earlier_places` then reads a record and a timeline per earlier scene. For an n-scene video this is O(n) file reads per scene, repeated. Also `order.index(slug)` (line 96) raises a bare `ValueError` when the slug is not in the outline.
- Fix: Compute `earlier = _list_earlier_accepted_slugs(ctx, slug)` once in `_build_inputs` (passing the already-read `outline`) and pass it to `_find_previous_spec` and `_list_earlier_places`; in the helper guard `slug not in order` with a named error. Behaviour is unchanged.

## U7-F7 — Fields of the attempt state, a type and a constant are written or declared and never read
- Where: src/graph/graph_state.py:14-15,52-69; src/graph/nodes/chain_attempt_loop/nodes/invoke_chain_node.py:22-23,73-74; src/graph/nodes/chain_attempt_loop/chain_attempt_loop_runner.py:78-82
- Chain or concern: None.
- Severity: medium
- Category: dead-code
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Unused function, parameter, variable or import"; the file's own docstring: "The test for a field: does a LATER node or routing function read it?"
- Evidence: `return {"model_calls": 1, "tool_calls": 0, "duration_s": result.duration_s,` (invoke_chain_node.py:73)
- Cause: A search over src and tests/cases finds no reader of `limit_hit`, `duration_s`, `model_calls`, `tool_calls`, `decision`, `phase`, `label` or `max_attempts` of `AttemptState`, nor of `ItemStatus` and `Decision`. The runner seeds `phase`, `label` and `max_attempts` into the state and `was_rolled_back=False`, which nothing sets to true. `_LIMIT_FINISHES` exists only to compute the unread `limit_hit`. Every reader has to wonder what consumes them.
- Fix: Delete the unread fields from `AttemptState`, the types `ItemStatus` and `Decision`, `_LIMIT_FINISHES`, and the matching keys in `invoke_chain_node` and `run_chain_attempt_loop`. Keep `slug`, `attempt`, `findings`, `checks_run`, `summary`, `is_repairing`, `was_rolled_back` (read by attempt_request_builder.py:51-52; drop it only together with `AttemptRequest.was_rolled_back` in models/). Other places that would need changing: models/attempt_request.py if `was_rolled_back` goes.

## U7-F8 — The portable toolkit holds code nothing in the project calls, and one builder drops a field
- Where: src/agent_client/agent_errors.py:21-27; src/agent_client/attempt_budget.py:20-44; src/agent_client/path_sandbox.py:53-95; src/agent_client/agent_result.py:40-43
- Chain or concern: None.
- Severity: medium
- Category: dead-code
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Unused function, parameter, variable or import"; "Speculative generality"
- Evidence: `class RepeatLimitExceeded(Exception):` (agent_errors.py:25, absent from `__all__` at line 14)
- Cause: In src, `DeadlineExceeded` and `RepeatLimitExceeded` are never raised or caught; `resolve_in_roots` and `check_root_names` have no caller (only `resolve_within` is used, by call_log_service.py:92); `AttemptBudget` is built in cli/run_command.py:401 and stored on the context, but no code reads `ctx.budget`, and `from_budgets` is unused. If it were used it would silently drop `repeat_limit` (default 6 instead of the configured value). `AgentRunResult` is used only as a type annotation in `JobRetryHandles.result`, which is filled with a `ChainCallResult`. The files carry `sync: seed` headers, so the owner may keep them as a template.
- Fix: If the seed headers mean "keep as a template", leave them and add one line to each module saying it is toolkit surface not used by this program. Otherwise delete the unused classes and functions and the `budget` field of `RunContext` (models/run_context.py, cli/run_command.py:401-405 would change). Do not edit the seed copy without the sync registry.

## U7-F9 — The runner and the record node decide "accepted" separately: a soft-accepted attempt is stored as not accepted
- Where: src/graph/nodes/chain_attempt_loop/chain_attempt_loop_runner.py:34-39,90-93; src/graph/nodes/retry_loop/nodes/record_node.py:18-26
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Logic duplicated in places that must change together"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Give every outcome its own state"
- Evidence: `is_accepted = not state.get("findings")` (record_node.py:18)
- Cause: The runner accepts a last attempt whose findings are all `soft`, and returns `JobRetryOutcome(True, ...)`. The record node, which runs before the runner decides, writes `"accepted": False` and `validation.ok: False` into `decision.json` and the store's attempt list for that same attempt. The scene is then marked "written" while its last attempt record says it was rejected; a later `--item` redo starts from those soft findings (runner lines 66-68).
- Fix: Put the rule in one function, for example `accepts(findings, attempt, max_attempts)` in the runner or a shared helper, and have `record_node` read it from state (the node already has `attempt` and `max_attempts`; if the unread `max_attempts` is deleted in U7-F7, keep that one), so the stored decision equals the outcome. Other places that would need changing: validate_node.py or the retry_loop shared nodes if the helper lives there.

## U7-F10 — The final `return` of the runner can never run, and the attempt arithmetic hides why
- Where: src/graph/nodes/chain_attempt_loop/chain_attempt_loop_runner.py:73,86,104
- Chain or concern: None.
- Severity: medium
- Category: dead-code
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Unreachable branch"
- Evidence: `return JobRetryOutcome(False, max_attempts, findings, summary, "exhausted")`
- Cause: The loop runs `max_attempts - used` times; the last iteration has `used + attempt - total == max_attempts`, for which `_decide_next_action` returns "accept", "accept_soft" or "exhausted", all of which return. So line 104 is unreachable, and its `max_attempts` as attempt number would be wrong if it ever ran (the attempt number is `attempt`, counted from the run's total). The argument `used + attempt - total` is "this life's attempt number" computed in the call.
- Fix: Name it before the call (`life_attempt = used + attempt - total`), and replace line 104 with `raise AssertionError("the last attempt always decides")`, or delete it and let the loop end. Behaviour is unchanged.

## U7-F11 — A failure of the casting step loses the phase's performance record and leaves the phase unset
- Where: src/graph/nodes/choose_shots_node.py:105-120
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Resource not released on failure"
- Evidence: `casting_service.choose_cast_looks(ctx)`
- Cause: `status = "complete"` and `start_unit` come before the casting call; `record_phase` and `_end` come after it. If the casting agent raises (picture missing, host down), no phase line is written and `ctx.store.set_phase("direct", ...)` is never called. A resume then finds the direction phase not complete and asks the director again with a fresh budget although a valid plan is already on disk. The same shape exists in narrate_node.py:90-109 (`narrate_script` raising anything other than `NarrationUnavailable`).
- Fix: Wrap the casting call (and the narrate call) in `try/finally` that records the phase with the status reached so far, or set the phase "complete" right after the plan is accepted and record casting as its own step. Decide which with the owner's resume wish; the minimal change is the `finally` that calls `performance_log_service.record_phase`.

## U7-F12 — `_assemble_video` is one 90-line function that reads the same settings repeatedly
- Where: src/graph/nodes/finalize_run_node.py:309-401 (and :197-242, :245-297)
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Long function"; C:/Users/Khale/.agents/skills/_usecases/programming.md / "Mark meaningful steps inside long functions"
- Evidence: `video_format_name = video_format_service.read_format(run_input)` (line 342; the same call is made at 333 and, per clip, at 220 and 262)
- Cause: The function critiques the cuts, inserts agenda returns, decides captions, makes presenter clips, character clips, the listening clip, the opening faces and builds the settings. It has no numbered step markers, calls `read_format` three times, spells `output_root / WORK_DIR_NAME / PRESENTER_DIR_NAME` three times (lines 215, 264, 364, 380) and `_build_presenter_clips` recomputes `is_tall` inside its loop (line 220) though it does not change.
- Fix: Read the format once at the top (`video_format_name`), compute `is_tall` and `presenter_cache_dir` once and pass them; extract `_decide_captions(kind, run_input, video_format_name)` (lines 338-346) and `_open_with_face(presenter_clips, ...)` (lines 374-385). Behaviour is unchanged. Not touched: the voice release and status fixes decided in round 3.

## U7-F13 — The render report path is rebuilt by hand instead of using the scene-directory helper
- Where: src/graph/nodes/chain_attempt_loop/nodes/render_scene_node.py:34-41
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Logic duplicated in places that must change together"; "Untrusted input reaching a command, query or path"
- Evidence: `report_path = (Path(ctx.paths.output_root) / output_contract.SCENES_DIR_NAME / slug`
- Cause: `scene_build_service.build_scene_dir(ctx, slug)` (used 9 times in work_one_node.py and finalize_run_node.py) is the one definition of where a scene lives. Here the same path is rebuilt, so a layout change misses this write, and the write is the one that tells the repair why the scene failed. The slug comes from the outline and is checked by `is_legal_slug` today, but unlike `call_log_service`, which goes through `path_sandbox.resolve_within`, this path has no containment check of its own. The call `attempt_request_builder.build_attempt_request(ctx, job, state)` is also repeated in the invoke, render and validate nodes; it is cheap but is rebuilt three times per attempt.
- Fix: Replace the expression with `scene_build_service.build_scene_dir(ctx, slug) / scene_validator.RENDER_REPORT_FILE`, and drop the `Path(...)` wrapper and the `output_contract` import. Other places that would need changing: none.

## U7-F14 — `_send_scene_back` copies the accepted scene aside but restores it only when the repair is refused, not when it raises
- Where: src/graph/nodes/finalize_run_node.py:122-152
- Chain or concern: None.
- Severity: medium
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Resource not released on failure"
- Evidence: `outcome = chain_attempt_loop_runner.run_chain_attempt_loop(ctx, job, slug=slug, label=slug, max_attempts=used + 1)`
- Cause: The docstring promises "put back when the repair is refused, so the video never loses a picture it had". If the repair attempt raises (a host failure outside the caught call errors, a disk error, an unexpected `RuntimeError`), the scene folder is left half-overwritten, the item stays "written", and the next run assembles the broken scene. The restore also does `shutil.rmtree(scene_dir)` and then `copytree`, so a failure between the two leaves no scene at all. The set-status line (142) runs before the restore, so the item is "written" with `sentBackByFinalReview=True` even for the refused case, and the `sentBackByFinalReview` check in `_review_and_repair` is the only guard against a second attempt.
- Fix: Put lines 138-143 in `try/except Exception` that restores from `aside_dir` and re-raises; do the restore first and the status write after, in one place. (A restore on `ControlStop` is not needed because the runner stops before touching files.)

## U7-F15 — The "inspection" graph factory is unused and leaves a temp folder every call
- Where: src/graph/graph_assembly.py:61-74
- Chain or concern: None.
- Severity: low
- Category: dead-code
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Unused function, parameter, variable or import"; "Resource not released on failure"
- Evidence: `tmp = Path(tempfile.mkdtemp())`
- Cause: A search over src and tests/cases finds no caller of `build_graph_for_inspection`. It builds a `RunStore` (which writes `run.json`) in a temp folder that is never deleted, and imports six modules only for this function.
- Fix: Delete the function, its `__all__` entry and the now unused imports (`logging`, `tempfile`, `Path`, `AttemptBudget`, `RunIdentity`, `RunPaths`, `IgnoreList`, `RunStore`) , or keep it and use `tempfile.TemporaryDirectory()` so the folder goes away.

## U7-F16 — A sandbox root name with a backslash can never be reached on Windows, and a name is checked case-sensitively
- Where: src/agent_client/path_sandbox.py:70-72,89-95
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `if not name or "/" in name or name in (".", ".."):`
- Cause: `resolve_in_roots` turns `\` into `/` before it splits off the first segment, but `check_root_names` rejects only `/`. A root named `a\b` passes the check and is never matched. On Windows, `(primary / name).exists()` ignores case while `head in extra_roots` is case-sensitive, so `Docs/x` and `docs/x` mean two different things for one root. Currently no caller (see U7-F8), so no one has hit it.
- Fix: Reject `\` in `check_root_names` (`"/" in name or "\\" in name`), and compare `head.casefold()` with the root names on both sides, or document that root names are lower case.

## U7-F17 — The narration phase reads the asked length twice and keeps a variable alive across two branches
- Where: src/graph/nodes/narrate_node.py:77-131
- Chain or concern: None.
- Severity: low
- Category: structure
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Function doing several jobs at different levels"; "Magic value repeated"
- Evidence: `float(run_input["durationSeconds"])` (lines 108 and 122)
- Cause: `narrator_voice` is bound inside `try` in the voiced branch and read at line 112 under a second `if is_voiced`, so it only works because both guards are the same flag. The pace record (line 112) is written before the file is judged on line 128, so an invalid timing file still records a pace. `narrate_node` is a 70-line function with four jobs: gate, speak, write, report.
- Fix: Read `asked_seconds` once at the top of STEP 3, move the pace record after the judged-on-disk step (inside `if update["phases"][PHASE] == "complete"`), and extract `_speak_script(...)` returning `(timing, narrator_voice)` so the variable has one scope.

## U7-F18 — Comments name a round and a retired history; one helper handles two outline shapes
- Where: src/graph/nodes/work_one_node.py:131-141,92-94; src/graph/nodes/chain_attempt_loop/chain_attempt_loop_runner.py:97-98
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming.md / "Write every docstring in the owner's plain words" ("No history and no defence")
- Evidence: `title (round 17)."""`
- Cause: The docstring of the public `fill_planned_fields` tells a story ("crashed on its missing title (round 17)") instead of saying what the function gives. The same function accepts `outline.get("items") or outline.get("scenes")` while every other reader in this file and in finalize_run_node.py uses `outline["items"]`; one of the two shapes is dead or the others are wrong. `_list_earlier_accepted_slugs` and the runner carry incident stories in comments.
- Fix: Reduce the docstring to "Give me `item` with the planner's entry for the scene under it." and move the incident to a one-line comment on the `{**planned, **item}` line, only if the code cannot say it. Drop `outline.get("scenes")` if no outline file in tests or runs uses it (check tests/cases first).

## U7-F19 — Two ways to build a request for the same thing in the scene phase
- Where: src/graph/nodes/work_one_node.py:237-249; src/graph/nodes/retry_loop/attempt_request_builder.py:18-30
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Two ways to do one thing"
- Evidence: `request = AttemptRequest(job_kind=WORK_KIND, attempt=0, repository=ctx.repository, module=ctx.module,`
- Cause: `_render_owner_spec` builds an `AttemptRequest` by hand (attempt 0) although `build_standalone_request` exists "so no caller pairs one job's kind with another's inputs" (its docstring), and it uses attempt 1. A new field of `AttemptRequest` has to be added in both. Also `_record_outcome` leaves `outcome` untyped although `JobRetryOutcome` is imported in the module.
- Fix: Call `attempt_request_builder.build_standalone_request(ctx, WORK_KIND, inputs=job.inputs)` if nothing reads `attempt == 0`; check `scene_build_service.render_scene_from_record` and `validate_rerendered_scene` for that first. Annotate `outcome: JobRetryOutcome`.

## U7-F20 — Subgraph compiled again on every attempt
- Where: src/graph/nodes/chain_attempt_loop/chain_attempt_loop_runner.py:78
- Chain or concern: None.
- Severity: low
- Category: performance
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop"
- Evidence: `result = chain_attempt_loop_graph.build_chain_attempt_graph(ctx, job).invoke({`
- Cause: The graph for the same `ctx` and `job` is built and compiled in every iteration of the attempt loop; nothing in the compiled graph changes between attempts (the per-attempt state goes in the `invoke` payload and `job.handles` is mutated in place).
- Fix: Compile once before the `for` loop and invoke the same graph object in it.
