# <!-- sync: seed/cases.test_injected_context v2 -->
"""What `agent-context/context_map.json` declares must ARRIVE in the rendered system prompt.

The defect these were written for: the layer model and the cross-repository lookup rules were both in
the knowledge catalogue, both scoped to the tracer role, and the tracer never called `read_knowledge`
for either. Chains were traced to the service layer and stopped one hop short of their terminals -
with every section of the artifact filled in, so nothing looked wrong. The same shape was then found
in the read order: `trace-contract.md` and the template were named as paths and opened only if the
worker chose to. The whole suite was green throughout, because reachability was asserted and arrival
never was.

So every assertion here is on the RENDERED prompt, in the strongest available form: the document's
full text, byte for byte. A test that only checks `context_map.json` parses asserts that a mapping
exists, never that a worker received anything.
"""

from __future__ import annotations

import ast
import json
import re
import shutil
import tempfile
from pathlib import Path

from support import pipeline_fakes
from support import prompt_requests
from support.harness import check
import config
from models import output_contract
from models import output_kind
from prompts import system_prompt_builder
from prompts.system_prompt_builder import PromptBuildError
from models.run_paths import RunPaths
from services import run_paths_service

_ROOT = config.AGENT_CONTEXT_DIR
_PHASES = json.loads((_ROOT / config.CONTEXT_MAPPING_FILE).read_text(encoding="utf-8"))["phases"]

# Every phase, and both sides of every per-item condition. Asserting only the matching side would
# pass on a rule that injects unconditionally, which charges every item for what one kind needs.
# TODO: every phase key in context_map.json, and BOTH sides of every per-item condition. Asserting only
# the matching side passes on a rule that injects unconditionally.
CASES = tuple((phase, None) for phase in _PHASES) + tuple((phase, {"outputKind": kind})
                                                          for phase in _PHASES for kind in output_kind.OUTPUT_KINDS)

KINDS = system_prompt_builder.KINDS
# The item field each `when` rule may read, and the closed set of values it may name.
CONDITION_VALUES = {"kind": output_contract.ITEM_KINDS, "outputKind": output_kind.OUTPUT_KINDS}


def _label(phase: str,
           item: dict | None) -> str:
    return f"{phase}[{(item or {}).get('kind', '-')},{(item or {}).get('outputKind', '-')}]"


def _declared(phase: str,
              spec: dict,
              kind: str) -> list[str]:
    """Everything a phase can inject of one kind, unconditional and conditional alike."""

    out = list(spec.get(kind, []))
    for rule in spec.get("when", []):
        out.extend(rule.get(kind, []))

    return out


def test_every_declared_file_exists():
    """A renamed file with a stale declaration is a phase that renders without it - except the
    builder raises instead, which is what this proves is still wired up."""

    for phase, spec in _PHASES.items():
        instruction = _ROOT / "instructions" / spec["instruction"]
        check(f"{phase}: instruction {spec['instruction']} exists", instruction.is_file(),
              f"declared in {config.CONTEXT_MAPPING_FILE}, absent from {_ROOT}/instructions")
        for kind in KINDS:
            for entry in _declared(phase, spec, kind):
                check(f"{phase}: {kind}/{entry} exists", (_ROOT / kind / entry).is_file(),
                      f"declared in {config.CONTEXT_MAPPING_FILE}, absent from {_ROOT}/{kind}")


def test_every_file_on_disk_is_declared_by_some_phase():
    """The mirror. A document nobody declares is staged, shipped and read by nobody - the same dead
    weight as an unreferenced knowledge tree, minus even the tool that could have opened it."""

    for kind in KINDS:
        declared = {e for phase, spec in _PHASES.items() for e in _declared(phase, spec, kind)}
        for path in sorted((_ROOT / kind).glob("*.md")):
            if path.name == "README.md":
                continue
            check(f"{kind}/{path.name} is declared by at least one phase", path.name in declared,
                  "it reaches no worker; declare it or delete it")

    used = {spec["instruction"] for spec in _PHASES.values()}
    for path in sorted((_ROOT / "instructions").glob("*.md")):
        check(f"instructions/{path.name} is used by some phase", path.name in used,
              "no phase names it, so nothing renders it")


def test_each_phase_prompt_carries_every_document_it_declares():
    """Arrival, asserted on the rendered prompt as each document's own full text."""

    for phase, item in CASES:
        entries_field = _PHASES[phase].get(system_prompt_builder.CONTRACTS_ENTRIES_KEY, {}).get("field")
        if entries_field is not None:               # a phase given only the entries its item names gets every file whole when the item names them all
            item = {**(item or {}), entries_field: _find_catalogue_entry_names()}
        is_without_json = _PHASES[phase].get(system_prompt_builder.CONTRACTS_ENTRIES_KEY, {}).get("withoutJson", False)
        prompt = system_prompt_builder.build_system_prompt(phase, item)
        for kind in KINDS:
            for entry in system_prompt_builder.list_files_for(phase, item, kind, _ROOT):
                body = system_prompt_builder.substitute((_ROOT / kind / entry).read_text(encoding="utf-8").strip(), entry)
                if kind == "contracts" and is_without_json:     # its entries arrive without their JSON blocks
                    heading_list = system_prompt_builder.ENTRY_HEADING.findall(body)
                    opening = system_prompt_builder.ENTRY_HEADING.split(body)[0].strip()
                    check(f"{_label(phase, item)}: {kind}/{entry}'s opening and every entry heading are in the prompt",
                          opening in prompt and all(f"## `{name}`" in prompt for name in heading_list),
                          "declared for this phase and not delivered to the worker")
                    continue
                check(f"{_label(phase, item)}: {kind}/{entry} is in the rendered prompt",
                      body in prompt, "declared for this phase and not delivered to the worker")


def test_every_shared_fragment_referenced_is_expanded():
    """`{{SHARED:x}}` left unexpanded would reach the worker as literal text, and the rule it names
    would reach it not at all."""

    for phase, item in CASES:
        prompt = system_prompt_builder.build_system_prompt(phase, item)
        check(f"{_label(phase, item)}: no unexpanded template markers",
              not re.search(r"\{\{[A-Za-z_:-]+\}\}", prompt),
              str(re.findall(r"\{\{[A-Za-z_:-]+\}\}", prompt)[:5]))


def test_the_conditional_context_is_injected_only_for_its_kind():
    """Both sides of every condition, in every phase that declares one."""

    for phase, spec in _PHASES.items():
        for rule in spec.get("when", []):
            if not rule.get("in"):
                check(f"{phase}: the `when` rule names at least one value of `{rule.get('field')}`", False,
                      "a rule with an empty `in` list selects nothing - fill it in or delete the rule")
                continue
            for value in rule["in"]:
                selected = {entry for kind in KINDS
                            for entry in system_prompt_builder.list_files_for(phase, {rule["field"]: value}, kind,
                                                                              _ROOT)}
                other = {entry for kind in KINDS
                         for entry in system_prompt_builder.list_files_for(phase,
                                                                           {rule["field"]: "\x00not-a-real-value"},
                                                                           kind, _ROOT)}
                conditional = selected - other
                check(f"{phase}: the condition on {rule['field']}={value} injects something", bool(conditional),
                      "a `when` block that adds nothing is a rule with no effect")
                for entry in sorted(conditional):
                    check(f"{phase}: {entry} is NOT injected for an item the rule does not match", entry not in other,
                          "irrelevant context charged to every item in the phase")


def test_a_condition_selects_on_a_real_item_kind():
    """A condition naming a kind that does not exist never matches, and never says so: the phase
    renders, the worker runs, and the document it needed was silently never injected."""

    for phase, spec in _PHASES.items():
        for rule in spec.get("when", []):
            values = CONDITION_VALUES.get(rule["field"])
            check(f"{phase}: a condition reads the field {rule['field']!r}, one whose values are known",
                  values is not None, f"the fields a condition may read are {sorted(CONDITION_VALUES)}")
            for value in rule["in"]:
                check(f"{phase}: condition {rule['field']} {value!r} is a real value",
                      values is not None and value in values,
                      f"never matches any item; the values are {values}")


def _list_output_files_for(phase: str,
                           kind: str) -> list[str]:
    return system_prompt_builder.list_files_for(phase, {"outputKind": kind}, "output", _ROOT)


def test_each_kind_is_told_its_own_output_text_and_no_other_kinds():
    """Each phase's prompt for a kind carries the output file declared for it, whole, and none of the other files."""

    every_file = sorted(path.name for path in (_ROOT / "output").glob("*.md") if path.name != "README.md")
    for phase in _PHASES:
        for kind in output_kind.OUTPUT_KINDS:
            prompt = system_prompt_builder.build_system_prompt(phase, {"outputKind": kind})
            declared = _list_output_files_for(phase, kind)
            for entry in every_file:
                body = (_ROOT / "output" / entry).read_text(encoding="utf-8").strip()
                check(f"{phase}[{kind}]: output/{entry} {'is' if entry in declared else 'is not'} in the prompt",
                      (body in prompt) == (entry in declared), "a kind told another kind's job, or not its own")
            check(f"{phase}[{kind}]: the output header appears exactly when a file is injected",
                  (system_prompt_builder.INJECTION_HEADERS["output"] in prompt) == bool(declared), prompt[:400])


def test_the_kinds_that_need_a_text_get_one_in_every_phase_they_reach():
    """A silent video, an animation and an image are each told how their job differs in every phase they run."""

    reached_dict = {"silent": tuple(_PHASES), "animation": tuple(p for p in _PHASES if p != "final-review"),
                    "image": tuple(p for p in _PHASES if p != "final-review")}
    for kind, phases in reached_dict.items():
        for phase in phases:
            check(f"{phase}[{kind}] is told what this run makes", bool(_list_output_files_for(phase, kind)))
    for phase in _PHASES:
        check(f"{phase}[video] is told nothing extra", _list_output_files_for(phase, "video") == [])


def _strip_output_anchors(root: Path) -> None:
    """The instruction files as they were before output kinds: the anchor line and the blank line after it gone."""

    for path in (root / "instructions").glob("*.md"):
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace("{{INJECT:output}}\n\n", ""), encoding="utf-8")


def test_a_narrated_video_prompt_is_byte_for_byte_the_one_without_output_kinds():
    """The anchor renders as nothing for a video: its prompt equals the one built from instructions with no anchor."""

    with tempfile.TemporaryDirectory() as handle:
        bare_root = Path(handle) / "agent-context"
        shutil.copytree(_ROOT, bare_root)
        _strip_output_anchors(bare_root)
        for phase in _PHASES:
            instruction = (_ROOT / "instructions" / _PHASES[phase]["instruction"]).read_text(encoding="utf-8")
            check(f"{phase}: its instruction carries the output anchor on a line of its own",
                  "\n\n{{INJECT:output}}\n\n" in instruction)
            for item in (None, {}, {"outputKind": "video"}):
                prompt = system_prompt_builder.build_system_prompt(phase, item)
                bare = system_prompt_builder.build_system_prompt(phase, item, bare_root)
                check(f"{phase}[{item}]: the video prompt is the prompt without the anchor", prompt == bare,
                      f"{len(prompt)} vs {len(bare)} characters")
                check(f"{phase}[{item}]: no output header", "WHAT THIS RUN MAKES" not in prompt)


def test_every_instruction_opens_the_same_way_for_every_kind():
    """The skill tells the workers apart by each instruction's first sentence, so the block comes after the first
    paragraph and never changes it."""

    for phase, spec in _PHASES.items():
        instruction = (_ROOT / "instructions" / spec["instruction"]).read_text(encoding="utf-8")
        opening = instruction.split("\n\n")[1]
        marker = next((sentence for sentence in pipeline_fakes.INSTRUCTION_MARKERS if sentence in opening), None)
        check(f"{phase}: its first paragraph holds the sentence it is known by", marker is not None, opening[:120])
        for kind in output_kind.OUTPUT_KINDS:
            prompt = system_prompt_builder.build_system_prompt(phase, {"outputKind": kind})
            check(f"{phase}[{kind}]: the prompt opens with the instruction's first paragraph",
                  prompt.split("\n\n")[1] == opening, prompt.split("\n\n")[1][:120])


def test_no_instruction_or_contract_restates_a_config_value():
    """The anti-drift assertion, and the one that would have caught the incident that cost a full
    retry budget: a prompt requiring `- **[external] — …` against a validator requiring
    `- **external — …`, both "correct", neither checked against the other."""

    # A rule a validator enforces is defined ONCE in `output_contract.PROMPT_PLACEHOLDERS`. Instructions and
    # contracts render it through `{{NAME}}`; writing the value out again creates a second statement
    # one edit away from disagreeing, invisibly.
    #
    # `templates/` and `base/` are exempt, deliberately. A template's markers and section headings ARE
    # the artifact's shape - that is the file's whole job - and `base/` is domain prose that describes
    # the system under analysis, not this playbook's output contract.

    # Every placeholder whose value is a literal a document might be tempted to write out. Names
    # and markers, not prose.
    watched = {name: value for name, value in output_contract.PROMPT_PLACEHOLDERS.items()
               if isinstance(value, str) and "\n" not in value and len(value) > 3}
    for folder in ("instructions", "contracts"):
        for path in sorted((_ROOT / folder).rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for name, value in watched.items():
                check(f"{folder}/{path.name} uses {{{{{name}}}}} rather than the literal {value!r}",
                      value not in text,
                      "a second statement of a config value; render it through the placeholder")


def test_every_contract_is_named_by_a_validator():
    """Enforces the taxonomy mechanically instead of by intent: `contracts/` is for rules a program
    checks. A file in there that no validator mentions is an instruction or a fact wearing the word
    "contract", and it was that misfiling which kept 276 lines of instruction text sitting behind an
    optional read order for the life of the package."""

    claimed = set()
    validators = Path(config.PLAYBOOK_ROOT) / "src" / "validators"
    for source in sorted(validators.glob("*.py")):
        tree = ast.parse(source.read_text(encoding="utf-8"))
        for node in tree.body:
            if not (isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "ENFORCES" for t in node.targets)):
                continue
            if isinstance(node.value, ast.Constant):
                claimed.add(node.value.value)
            elif isinstance(node.value, ast.Tuple):               # one validator enforcing several contracts
                claimed.update(element.value for element in node.value.elts if isinstance(element, ast.Constant))

    for path in sorted((_ROOT / "contracts").glob("*.md")):
        if path.name == "README.md":
            continue
        check(f"contracts/{path.name} is claimed by a validator's ENFORCES", path.name in claimed,
              "no validator enforces it, so it is not a contract - move it to instructions/ or base/")
    for name in sorted(claimed):
        check(f"the contract {name} a validator claims to enforce exists",
              (_ROOT / "contracts" / name).is_file(),
              "a validator names a contract that is not in contracts/")


def test_an_unknown_placeholder_raises():
    """A misspelling must fail loudly. Rendered as itself, `{{TERMNAL_TOKENS}}` reaches the worker as
    literal text inside a prompt that still looks well-formed."""

    try:
        system_prompt_builder.substitute("write only {{TERMNAL_TOKENS}} here", "fixture")
        check("an unknown placeholder raises", False, "it rendered as itself instead")
    except PromptBuildError as exc:
        check("an unknown placeholder raises PromptBuildError", True)
        check("the error names the placeholder", "TERMNAL_TOKENS" in str(exc), str(exc))


def test_a_missing_declared_file_raises_rather_than_rendering_without_it():
    """The failure this whole folder exists to prevent, one level down: a builder that skipped an
    unresolvable entry would render a prompt that looks complete and is missing the one document the
    phase cannot work without - silently, on every item, forever."""

    with tempfile.TemporaryDirectory() as handle:
        root = Path(handle)
        (root / "instructions").mkdir()
        (root / "base").mkdir()
        (root / "instructions" / "x.md").write_text("job\n{{INJECT:base}}", encoding="utf-8")
        (root / config.CONTEXT_MAPPING_FILE).write_text(
            '{"phases": {"trace": {"instruction": "x.md", "base": ["gone.md"]}}}', encoding="utf-8")
        try:
            system_prompt_builder.build_system_prompt("trace", None, root)
            check("a declared-but-missing file raises", False,
                  "it rendered a prompt without the document instead")
        except PromptBuildError as exc:
            check("a declared-but-missing file raises PromptBuildError", True)
            check("the error names the missing entry", "gone.md" in str(exc), str(exc))


def test_an_undeclared_phase_raises():
    """Every phase that runs a worker declares what that worker receives. A phase missing from the
    manifest must not quietly produce an empty prompt."""

    try:
        system_prompt_builder.build_system_prompt("no-such-phase")
        check("an undeclared phase raises", False, "it rendered something instead")
    except PromptBuildError:
        check("an undeclared phase raises PromptBuildError", True)


# Measured 2026-08-16 against the served window. Ceilings are ~1.6x the current size: enough that
# ordinary edits do not trip them, tight enough that adding a whole document to `always` does.
# Injection is charged on EVERY attempt of EVERY item, before the worker reads a line of source, so
# this is the number that decides whether a phase can still do its job in its context window.
# TODO: measure each phase once, then set its ceiling ~1.6x that - loose enough that ordinary edits
# do not trip it, tight enough that adding a whole document to `always` does.
# The director is measured with the 12 longest catalogue entries (the most a run sends: its request holds the index and
# the entries of the templates its scenes use), the scene designer and the enhancer with each template's own entry.
# Raised from 42000 to 46000 when every tool's moving actions gained their two timing settings (about 110 lines of the
# catalogue): the director's request, measured with the 12 longest entries, grew by about 1,000 tokens.
# Raised from 46000 to 48000 when four new tools (face-off, board path, duel rows, split title) joined the index and the
# catalogue: the director's request grew by about 200 tokens.
SIZE_CEILING_TOKENS = {phase: 48000 for phase in _PHASES}


def _find_catalogue_entry_names() -> list[str]:
    entry_name_set = set()
    for path in sorted((_ROOT / "contracts").glob("*.md")):
        entry_name_set.update(re.findall(r"^## `([a-z0-9_]+)`", path.read_text(encoding="utf-8"), flags=re.M))

    return sorted(entry_name_set)


LARGEST_ENTRY_COUNT = 12                                   # a video's scenes use a handful of templates; this is the worst a run sends


def _find_largest_entry_names(count: int) -> list[str]:
    """The `count` templates whose catalogue entries are the longest."""
    size_by_name: dict[str, int] = {}
    for path in sorted((_ROOT / "contracts").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        start_list = [(match.group(1), match.start()) for match in system_prompt_builder.ENTRY_HEADING.finditer(text)]
        end_list = [start for _, start in start_list[1:]] + [len(text)]
        for (name, start), end in zip(start_list, end_list):
            size_by_name[name] = max(size_by_name.get(name, 0), end - start)       # an entry stands in a catalogue and in the design notes

    return sorted(size_by_name, key=lambda name: -size_by_name[name])[:count]


def _list_size_cases() -> list[tuple[str, dict | None]]:
    """A phase that is given only its item's catalogue entry is measured with each entry, as a run sends it: with no
    template named it would be given every entry, a prompt no run ever sends. A phase given the entries of a list is
    measured with the longest entries of the catalogues, the most a run sends."""
    case_list = []
    for phase, item in CASES:
        section_field = _PHASES[phase].get(system_prompt_builder.CONTRACTS_SECTION_KEY, {}).get("field")
        entries_field = _PHASES[phase].get(system_prompt_builder.CONTRACTS_ENTRIES_KEY, {}).get("field")
        if entries_field is not None:
            case_list.append((phase, {**(item or {}), entries_field: _find_largest_entry_names(LARGEST_ENTRY_COUNT)}))
        if section_field is None:
            case_list.append((phase, item))
            continue
        for entry_name in _find_catalogue_entry_names():
            case_list.append((phase, {**(item or {}), section_field: entry_name}))

    return case_list


def test_no_phase_prompt_exceeds_its_size_ceiling():
    """A budget nobody measures is a budget that grows until a run degrades for reasons nobody can
    name. Roughly 4 characters per token, which is close enough to catch a doubling."""

    for phase, item in _list_size_cases():
        tokens = len(system_prompt_builder.build_system_prompt(phase, item)) // 4
        ceiling = SIZE_CEILING_TOKENS[phase]
        template_name = (item or {}).get("template", "-")
        check(f"{_label(phase, item)}[{template_name}]: ~{tokens} tokens is within its {ceiling} ceiling",
              tokens <= ceiling,
              "raise the ceiling deliberately, or take something out of `always`")


# TODO: add the regression test for YOUR domain here, stated as the FACTS a worker must have
# rather than as a filename. The reference implementation asserts that its tracer prompt states what
# its intermediate layer is called and where shared code lives - the two facts whose absence made it
# stop every chain one hop short. Write the equivalent for the failure your playbook has seen; a
# named file can be moved without breaking a test, a fact cannot.

def _list_entry_names(prompt: str) -> list[str]:
    return system_prompt_builder.ENTRY_HEADING.findall(prompt)


def test_the_director_gets_each_templates_actions_without_its_data_shape_or_example_defect():
    # Defect: the director's request was 52,000 tokens, over its 48,000 limit, two thirds of the entries it was given
    # being data shapes and example scenes, though the director writes shots in words and the designer writes the data.
    item = {"outputKind": "video", "templates": ["chalkboard", "hosts", "diagram"]}
    prompt = system_prompt_builder.build_system_prompt("direct", item)
    check("direct: each chosen template's entry is there", ["chalkboard", "diagram", "hosts"]
          == sorted(set(_list_entry_names(prompt)) - {"motion"}), str(_list_entry_names(prompt)))
    for fact in ("Actions:", "Use for: the video's two hosts", "Extra actions: `connect`"):
        check(f"direct: the director is still told {fact!r}", fact in prompt)
    for leftover in ("```json", "`web_data` shape:", "Where the shape shows"):
        check(f"direct: no {leftover!r} is left in the director's entries", leftover not in prompt)
    designer_prompt = system_prompt_builder.build_system_prompt("work", {"outputKind": "video", "template": "chalkboard"})
    check("work: the scene designer still gets the chalkboard's data shape and example",
          "`web_data` shape:" in designer_prompt and "```json" in designer_prompt)


def test_the_scene_designer_and_enhancer_get_only_the_directors_template_from_the_catalogue_defect():
    # Defect: the scene designer's request was 160 KB, 110 KB of it the catalogue of all 58 templates, though the
    # director had already chosen the one template the scene may use. Fix: the designer and the enhancer get the
    # catalogue's shared opening part and that template's entry; the director still gets every entry.
    rendered = prompt_requests.render_requests(output_kind.VIDEO)
    template_name = re.search(r"Template: (\w+) \(the director's choice\)", rendered["visualize"][1]).group(1)
    for phase in ("visualize", "enhance"):
        check(f"{phase}: the system message holds the director's template's entry and no other",
              _list_entry_names(rendered[phase][0]) == [template_name], str(_list_entry_names(rendered[phase][0])))
    check("direct: the director is given the index of every tool and the entries of the templates its scenes use, not all of them",
          "# Tools by use case" in rendered["direct"][0] and 0 < len(_list_entry_names(rendered["direct"][0])) < 12,
          str(_list_entry_names(rendered["direct"][0])))

    # a web template keeps the shared opening part of both catalogues, and the two lines only a motion scene uses
    motion_prompt = system_prompt_builder.build_system_prompt("work", {"outputKind": "video", "template": "motion"})
    for fact in ("When events start, in every template, web templates too", "Its field is `web_data`",
                 "`CUTOUT_FAILED`", "searched on Wikimedia Commons first"):
        check(f"motion: the designer is told {fact!r}", fact in motion_prompt)
    # 63 KB: the constitution every worker reads gained the owner's rules for narration, numbers, labels, Shorts, critics,
    # what is shown before it is said, the spoken number's frame, whole cuts, icons and the draft voice; 92 KB: then its
    # rules for drawn pictures, clips under the voice, quotes and scenes with their context, and what goes in it at all
    # (86 KB measured)
    check("motion: a request of under 92 KB", len(motion_prompt.encode("utf-8")) < 92_000, str(len(motion_prompt)))

    # a built-in template gets no part of the web templates' catalogue; a custom scene its own entry
    for phase in ("work", "enhance"):
        for built_in_name in ("diagram", "custom"):
            prompt = system_prompt_builder.build_system_prompt(phase, {"outputKind": "video", "template": built_in_name})
            check(f"{phase}[{built_in_name}]: its entry, the shared opening part, and no web catalogue",
                  _list_entry_names(prompt) == [built_in_name] and "Every template takes the common actions" in prompt
                  and "web-template-catalogue.md" not in prompt)

    # a template no catalogue holds is never sent as a request with no entry
    try:
        system_prompt_builder.build_system_prompt("work", {"outputKind": "video", "template": "no_such_template"})
        check("an unknown template raises", False, "built a prompt with no entry to follow")
    except PromptBuildError as raised:
        check("an unknown template raises, naming it", "no_such_template" in str(raised), str(raised))


def test_a_run_folder_holds_no_copy_of_the_instructions():
    """The instructions are part of the program: a run's folder gets no `agent-context/`, and every
    phase's prompt is built from the program's own folder."""

    with tempfile.TemporaryDirectory() as handle:
        base = Path(handle)
        repository = base / "repo"
        repository.mkdir()
        paths = RunPaths(repository=repository, module="m", output_root_override=base / "out")
        run_paths_service.ensure_run_paths(paths)

        copied_root = paths.output_root / config.AGENT_CONTEXT_DIR.name
        check("ensure() copies no agent-context/ into the run folder", not copied_root.exists())
        for phase, spec in _PHASES.items():
            rendered = system_prompt_builder.build_system_prompt(phase=phase, item={})
            instruction = (_ROOT / "instructions" / spec["instruction"]).read_text(encoding="utf-8")
            first_line = next((line for line in instruction.splitlines() if line.strip()), "")
            check(f"{phase}: the builder renders from the program's agent-context/",
                  bool(first_line) and first_line.strip("# ").strip() in rendered, first_line)
