Read: C:/Users/Khale/projects/media-vibe-studio/src/validators/scene_validator.py, C:/Users/Khale/projects/media-vibe-studio/src/validators/script_validator.py, C:/Users/Khale/projects/media-vibe-studio/src/validators/outline_validator.py, C:/Users/Khale/projects/media-vibe-studio/src/chains/structured_chain_runner.py, C:/Users/Khale/projects/media-vibe-studio/src/utils/spoken_number_utils.py, C:/Users/Khale/projects/media-vibe-studio/src/utils/mermaid_parse_utils.py, C:/Users/Khale/projects/media-vibe-studio/src/models/validation_report.py (grep only), critic-brief.md, critic-rubric.md, stacks/python.md, stacks/generic-project.md, C:/Users/Khale/.claude/CLAUDE.md, _usecases/programming/python.md

## U6-F1 — A node whose id is `note`, `style`, `class`, `click` or `direction` is silently dropped from a Mermaid diagram
- Where: C:/Users/Khale/projects/media-vibe-studio/src/utils/mermaid_parse_utils.py:12, 200
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `IGNORED_PREFIXES = ("classDef ", "class ", "style ", "linkStyle ", "click ", "direction ", "note ")  # styling only`
- Cause: The test is `statement.startswith(IGNORED_PREFIXES)`, so the flowchart line `note --> B` or `style --> done` (a node id followed by a space) is treated as a styling line and skipped. The diagram then loses the node and edge with no error, and the video shows a wrong picture.
- Fix: Keep the prefixes but ignore a statement only when the keyword is followed by something that is not a link. For example, test `re.match(r"(?:classDef|class|style|linkStyle|click|direction|note)\s", statement)` and skip it only when `LINK.match` does not find an arrow in the rest of the line. Alternatively, ignore these keywords only for flowcharts or only for state diagrams, as the keyword applies.

## U6-F2 — A number token that starts with a digit but holds a letter ("5g", "3d", "21st") is read as 0
- Where: C:/Users/Khale/projects/media-vibe-studio/src/utils/spoken_number_utils.py:133-136, 205-207
- Chain or concern: None.
- Severity: high
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Swallowed error"
- Evidence: `except InvalidOperation:` followed by `return Decimal(0)`
- Cause: `_read_number` decides a word is digits with `word[0].isdigit()` only. `5g`, `4k`, `3d` and `21st` reach `Decimal("5g")`, which raises, and the swallowed error turns every one of them into the word "0". Two different words ("5g" and "9g") then compare as equal when a spoken line is matched against the script, so a wrong line can pass. `word[0]` also raises IndexError for an empty word in `word_list`.
- Fix: Decide digits with a full match, for example `re.fullmatch(r"\d[\d.,]*", word)`, and let any other word fall through to `_find_word_kind`, which returns None. Drop the `except InvalidOperation` fallback to 0, or return None from `_read_digit_token` and let the caller treat the word as no number. Guard `word` being empty. Callers do not change.

## U6-F3 — A `;` inside a quoted label or a `%%` comment breaks a Mermaid statement
- Where: C:/Users/Khale/projects/media-vibe-studio/src/utils/mermaid_parse_utils.py:199-200
- Chain or concern: None.
- Severity: high
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `for statement in (part.strip() for part in line.split(";")):`
- Cause: The line is cut at every `;`, quotes ignored. `A["load; save"] --> B` becomes `A["load` and `save"] --> B`, giving a syntax error. A comment line `%% a; b` becomes the statement `b`, which is then parsed as a node and can add one. State-diagram labels (`A --> B : go; stop`) break the same way. `_keep_quoted_breaks` already handles quotes by hand, so the quote handling is half done.
- Fix: Split on `;` only outside double quotes (walk the line toggling an `in_quote` flag), and skip a whole line that starts with `%%` before splitting. Do both in one helper next to `_keep_quoted_breaks`, and call it from `parse_mermaid`.

## U6-F4 — `all_text` raises TypeError when a scene or an animation has a null field, while the rest of the file tolerates it
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/script_validator.py:263-264 (also 282)
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `all_text = " ".join(animation.get("text", "") for scene in script["scenes"] for animation in scene.get("animations", [])`
- Cause: Every other loop in this file writes `scene.get("animations") or []` and `str(animation.get("text", ""))`. Here `"animations": null` makes `for animation in None` fail, and `"text": null` makes `" ".join` fail. The scriptwriter's model output can hold a null, so the validator crashes instead of reporting `SCRIPT_ANIMATIONS` and `SCRIPT_ANIMATION_LENGTH`, which already handle it. The same happens in `validate_script_facts` at line 282: `.get("issues", [])` returns None for `"issues": null` and then `any(... for issue in None)` fails.
- Fix: Use `scene.get("animations") or []` and `str(animation.get("text") or "")` in `all_text`, and `(... .get("issues") or [])` at line 282. Better, read the scene's animations once in a small helper used by all three loops.

## U6-F5 — `_check_lengths` reads `item["targetSeconds"]` directly after tolerating a missing one a few lines above
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/script_validator.py:116 and 127, 129
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `planned = sum(float(item["targetSeconds"]) for item in items)`
- Cause: Line 116 writes `float(item.get("targetSeconds") or 0)` (a missing or null target means "no target"), but the total-length branch reads `item["targetSeconds"]` and `float(None)`. A scene with no target raises KeyError or TypeError only when the whole length is off, so the crash shows up on the hardest case. `outline_validator._check_duration` also tolerates it with `or 0`.
- Fix: Compute `target_list = [float(item.get("targetSeconds") or 0) for item in items]` once before the loop, and use it at lines 116, 127 and 129.

## U6-F6 — The check that every code of the script validator "ran" leaves out `SCRIPT_DIGITS` and `FACT_MINOR`
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/script_validator.py:211-213, 166, 288
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `for code in ("C_MISSING", "SCRIPT_SCENES", "SCRIPT_ANIMATIONS", "SCRIPT_ANIMATION_LENGTH", "SCRIPT_MARKUP", "SCRIPT_CUE",`
- Cause: `SCRIPT_DIGITS` is added in `_check_scene` but never passed to `mark_ran`, so the report's "N checks passed" line counts one check fewer than it runs and `checks_run` omits a check that can refuse the script. `SCRIPT_TERM` and `SCRIPT_INTRO` are listed, so this is an omission, not a policy. The same list is the only place a new check must be registered, which is easy to forget.
- Fix: Add `"SCRIPT_DIGITS"` to the tuple. Check whether `FACT_MINOR` should be marked in `validate_script_facts` next to `FACT_ISSUE`; if its soft findings count as a check, mark it there.

## U6-F7 — `_check_scene` never limits animations of a video, and its fix message names a limit of 6 that is not enforced
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/script_validator.py:36-39, 145-148
- Chain or concern: None.
- Severity: medium
- Category: naming
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Name that says the opposite of what the code does"
- Evidence: `max_animations = MAX_ANIMATIONS_BY_KIND.get(kind, len(animations))`
- Cause: For every kind but the image the maximum equals the scene's own count, so only an empty scene fails. The fix then says `give each scene 1 to {find_max_animations(kind)} animations` (6 for a video), and a scene with 7 animations passes. `MAX_ANIMATIONS = 6` is read only by `find_max_animations`, which feeds that message. A scriptwriter told "1 to 6" is told a rule the program does not apply.
- Fix: Either say the real rule in the fix ("give each scene at least 1 animation; an image at most 3") and mark `MAX_ANIMATIONS` as a guide in its comment like `MAX_ANIMATION_WORDS`, or enforce the limit. Choose the first, since the comment records that the owner decided not to check it. Name any prompt that reads `find_max_animations` before changing it.

## U6-F8 — Every `[*]` in a state diagram becomes the same node `start` or `end`, and so collides with real states and with other composites
- Where: C:/Users/Khale/projects/media-vibe-studio/src/utils/mermaid_parse_utils.py:174-181
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `state_id = raw if raw != "[*]" else ("start" if position == 0 else "end")`
- Cause: A user state named `start` or `end` is merged with the initial or final mark. Two composites that each hold `[*] --> X` share one `start` node that belongs to the first composite only, so edges cross groups. `start` is also a normal name (`Start --> Run` differs, but `start --> Run` does not).
- Fix: Name the marks per group and with a character that cannot be an id, for example `f"[*]start:{group_id or ''}"`, keeping `lines=[""]` or the old label so the rendering stays. Check what downstream code reads `node_id` for these nodes before changing the id.

## U6-F9 — State-diagram aliases and composites skip the group bookkeeping the other paths do
- Where: C:/Users/Khale/projects/media-vibe-studio/src/utils/mermaid_parse_utils.py:161-166, 210-213
- Chain or concern: None.
- Severity: medium
- Category: consistency
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Two ways to do one thing"
- Evidence: `graph.nodes.setdefault(state_id, GraphNodeSpec(node_id=state_id, lines=[name], shape="round", group_id=group_id))`
- Cause: `state "Name" as A` inside a composite sets the node's `group_id` but never appends to `graph.groups[group_id].child_ids` (the edge path at 179-180 and the flowchart path at 85-86 do). `state Group {` at 212 overwrites an existing group of the same id and ignores a node of the same id, which `_open_group` refuses at line 150. Code that walks `child_ids` loses the aliased state, and a duplicate composite replaces the first one.
- Fix: Use one helper, for example `_register_node(graph, node_id, lines, shape, group_id)`, that creates the node and adds it to `child_ids`, and call it from the three places. Route `state Group {` through the same duplicate check as `_open_group` (the `group_id in graph.groups or group_id in graph.nodes` test).

## U6-F10 — Any statement starting with `subgraph` opens a subgraph, including a node called `subgraph_a`
- Where: C:/Users/Khale/projects/media-vibe-studio/src/utils/mermaid_parse_utils.py:208
- Chain or concern: None.
- Severity: medium
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `elif statement.startswith("subgraph"):`
- Cause: `subgraph_a --> B` or `subgraphs --> X` is read as a subgraph whose title is `_a --> B`, pushed on the group stack, and the file then fails with "never closed" or silently makes a group with a garbage id. `_open_group` also uses `statement[len("subgraph"):]`, so it inherits the mistake.
- Fix: Test with `re.match(r"subgraph(?:\s|$)", statement)` in `parse_mermaid`.

## U6-F11 — The overlap arithmetic is written out twice, and texts-on-pictures a third time
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/scene_validator.py:180-184, 225-229, 202-204
- Chain or concern: None.
- Severity: medium
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Logic duplicated in places that must change together"
- Evidence: `shared = max(0.0, min(ax1, bx1) - max(ax0, bx0)) * max(0.0, min(ay1, by1) - max(ay0, by0))`
- Cause: `_add_overlaps` and `_add_effects_overlaps` copy the same box intersection and "smaller box" lines, differing only in the share constant, the code and the message. `_add_texts_on_pictures` repeats the intersection with other names. A fix to one (for example a box that has a negative size) is easy to leave out of the others.
- Fix: Add two private helpers, `_shared_area(first_box, second_box)` and `_find_smaller_area(first_box, second_box)` (or one `_overlap_share`), and call them from the three functions. Behaviour stays the same.

## U6-F12 — `_check_layout` is one long function that reads, judges and words findings for five kinds of fault
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/scene_validator.py:295-386
- Chain or concern: None.
- Severity: medium
- Category: structure
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Long function"
- Evidence: `def _check_layout(report: ValidationReport,`
- Cause: About 90 lines hold frame faults, text size, three overlap passes, event snapshots, crossings (with a speech-bubble branch and a rest-versus-pass branch) and reading time, with five levels of detail. The crossing loop alone is 35 lines with its own wording. A maintainer changing one rule must read all of it. `validate_scene` also calls it with positional arguments (`_check_layout(report, ..., check.min_text_px, ...)`), which breaks the owner's named-argument rule.
- Fix: Extract `_check_snapshot_texts(...)` (lines 303-333), `_check_event_snapshots(...)` (336-345) and `_add_crossing_findings(...)` (348-382) with the `seen` set passed in, and call `_check_layout` by name at 403 and 460.

## U6-F13 — Public functions sit in the middle or at the top of the module, with private helpers below them
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/outline_validator.py:171-185 (`validate_outline_file` above `_check_agenda_stops`, `_check_agenda`, `_check_introduction`); C:/Users/Khale/projects/media-vibe-studio/src/validators/script_validator.py:36-52; C:/Users/Khale/projects/media-vibe-studio/src/validators/scene_validator.py:389-405
- Chain or concern: None.
- Severity: medium
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Put public entry functions after private helpers"
- Evidence: `def validate_outline_file(paths,` (line 171, calling `_check_introduction`, defined at line 242)
- Cause: The owner rule puts private helpers above the public functions that use them. In `outline_validator.py` `validate_outline_file` calls three helpers defined after it. In `script_validator.py` `find_max_animations`, `calculate_word_budget` and `calculate_char_budget` are public yet come before the private checks, and the constants `MARKUP`, `EMOJI`, `DIGIT` and `LANGUAGE_WORDS` start at line 55 directly under a function with no blank lines. A reader cannot tell where the constants end and the code begins.
- Fix: In `outline_validator.py` move `validate_outline_file` below `_check_introduction`. In `script_validator.py` move the three budget functions down to just above `validate_script_file`, or keep them (other modules import them) and move the regex and language constants above them with two blank lines. Move names, not behaviour; `validate_outline_file` and the budget functions stay importable from the same modules.

## U6-F14 — `SCENE_ID.match` with `$` accepts an id that ends in a newline
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/outline_validator.py:25, 140
- Chain or concern: None.
- Severity: low
- Category: defect
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Suspected bug"
- Evidence: `SCENE_ID = re.compile(r"^s\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*$")   # `s01-intro``
- Cause: `$` also matches before a final `\n`, so the slug `s01-intro\n` passes, and the slug is later used in file and folder names (a trailing newline in a path on Windows). The model writes the slug, so the input is not trusted.
- Fix: Use `SCENE_ID.fullmatch(slug)` at line 140 and drop the `^` and `$`.

## U6-F15 — A prompted reply that needed repair writes a `print` to stderr from library code
- Where: C:/Users/Khale/projects/media-vibe-studio/src/chains/structured_chain_runner.py:253-256
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/stacks/python.md / "print used for diagnostics in library code"
- Evidence: `print(f"note: the reply's JSON did not parse ({broken}); it was repaired before it was read", file=sys.stderr)`
- Cause: The caller cannot choose where this goes, and the repair never reaches the call log, which is where this module says "the reason reaches the call log in words". Also, when `json_repair` returns a non-dict (a list), the message `the reply's JSON does not parse: {broken}` blames the original error, though the text parsed once repaired. Check whether the project's other modules log with `logging` or `print` before changing it; if `print` is the convention (consistency with neighbours), report only the missing call-log note.
- Fix: Use `logging.getLogger(__name__).warning(...)`, or return the repair note in the tuple so the caller writes it to the call log. Then `sys` can be dropped from the imports.

## U6-F16 — The live thinking file never receives the last part of the reply, and the stream is left open on a loop break
- Where: C:/Users/Khale/projects/media-vibe-studio/src/chains/structured_chain_runner.py:177-205
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Resource not released on failure"
- Evidence: `for piece in model.stream(messages):`
- Cause: `live_path` is written only when 2,000 new characters have come, so the final thinking and answer under that size are missing from `thinking-live.md` when the call ends, and a short answer is never written at all. The `break` on a loop leaves `model.stream` to be closed by garbage collection; its HTTP connection stays open until then. On Windows a watcher reading the file while `write_text` truncates it may also see an empty file.
- Fix: After the loop, write the final `_render_live_text(...)` once (when `live_path` is set and `reply` exists). Wrap the stream with `contextlib.closing(model.stream(messages))` in a `with`, or call `.close()` after the `break`. Write the file through a temporary name and `Path.replace` if watchers read it.

## U6-F17 — `_detect_language` runs twice on the same text, and the outline is read from disk in two different ways
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/script_validator.py:265-266, 223; C:/Users/Khale/projects/media-vibe-studio/src/validators/outline_validator.py:179
- Chain or concern: None.
- Severity: low
- Category: duplication
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Repeated work in a loop"
- Evidence: `if _detect_language(all_text) != run_input["language"]:` then `f"the narration reads as {_detect_language(all_text)!r}"`
- Cause: The whole script text is split and counted twice for one decision. Separately, `json.loads(Path(paths.loop_items).read_text(encoding="utf-8"))` is written out in both validators while the script file is read with `json_store_utils.read_json`, so there are two ways to read a JSON file in one module. In addition, `_detect_language` only knows `en`, `de` and `tr`: a run language outside them always yields `SCRIPT_LANGUAGE`.
- Fix: Assign `detected = _detect_language(all_text)` once and use it in both places. Use `json_store_utils.read_json(Path(paths.loop_items))` in both validators if that helper has the same error behaviour (check it first). Skip the language check when `run_input["language"]` is not a key of `LANGUAGE_WORDS`.

## U6-F18 — Arguments are passed by position in wrapped calls, against the owner's rule
- Where: C:/Users/Khale/projects/media-vibe-studio/src/chains/structured_chain_runner.py:215, 270, 295-296; C:/Users/Khale/projects/media-vibe-studio/src/validators/scene_validator.py:403, 416, 429, 460; C:/Users/Khale/projects/media-vibe-studio/src/utils/mermaid_parse_utils.py:105, 117, 209
- Chain or concern: None.
- Severity: low
- Category: consistency
- Rule: C:/Users/Khale/.agents/skills/_usecases/programming/python.md / "Pass every argument by name, one per line when the call wraps"
- Evidence: `raw = read_streamed_reply(model.bind_tools([schema], tool_choice=schema.__name__), messages, live_path)`
- Cause: The owner's rule asks for `name=value` in every call with more than one argument, and these calls hand over three or four values by position (`_read_streamed_answer(model, schema, messages, live_path)`, `_check_layout(report, layout, min_text_px, template)`). The rest of these files already name them, so the positional calls stand out and invite a swapped pair (`messages` and `live_path` have no type distinction at the call).
- Fix: Name the arguments at these places, building `bound_model = model.bind_tools(...)` on the line above at line 215.

## U6-F19 — A comment sits above the wrong constant, and a fix text repeats numbers kept in constants
- Where: C:/Users/Khale/projects/media-vibe-studio/src/validators/scene_validator.py:34-37, 45-46
- Chain or concern: None.
- Severity: low
- Category: comments
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Comment that is now wrong"
- Evidence: `# a moving picture that covers words this long or longer hides them; shorter is a picture passing by. Every refusal of`
- Cause: This comment describes `CROSSING_MIN_S` but is placed above `TEXT_SIZE_TOLERANCE`, with `CROSSING_MIN_S` two lines later. A reader changing the tolerance reads a comment about crossings. `READING_TEXT_FIX` also writes "1.5 s plus 1 s for every 15 characters" by hand while `READING_FIND_S` and `READING_CHARACTERS_PER_SECOND` hold those numbers; changing one constant leaves the model told the old rule. Lines 207-209 (the f-string continuation in `_add_texts_on_pictures`) are also misaligned.
- Fix: Move the comment directly above `CROSSING_MIN_S`, and build `READING_TEXT_FIX` with an f-string from the two constants.

## U6-F20 — `A : text` description lines in a state diagram are skipped without a word, and an error line number can be wrong
- Where: C:/Users/Khale/projects/media-vibe-studio/src/utils/mermaid_parse_utils.py:168-170, 188
- Chain or concern: None.
- Severity: low
- Category: error-handling
- Rule: C:/Users/Khale/.claude/skills/code-enhancement/references/critic-rubric.md / "Swallowed error"
- Evidence: `if re.match(r"^[A-Za-z_]\w*\s*:", statement):`
- Cause: In Mermaid, `Idle : waiting for input` gives the state a description. The parser returns without using it, so the node shows only its id with no error, unlike every other unsupported line, which raises with a line number. Also `source.strip()` and the quoted-label rewrite change the number of lines before `splitlines()`, so the line number in `DiagramSyntaxError` can be off by the leading blank lines or by each multi-line quoted label above the faulty line.
- Fix: Set `graph.nodes[state_id].lines = _split_label(description)` for a known state (create it if missing), or say in the docstring that descriptions are ignored. Keep the line numbers by not stripping leading newlines (strip only trailing ones) and by replacing a quoted `\n` with `<br/>` plus keeping a count of removed newlines, or number lines from the original source.
