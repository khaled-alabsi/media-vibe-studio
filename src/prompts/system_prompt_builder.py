# <!-- sync: seed/prompts.system_prompt_builder v1 -->
"""Assembles a worker's system prompt from `agent-context/`. It renders; it never instructs.

Instruction text is DATA, in `agent-context/instructions/*.md`. It is not in this file and not in any
other `.py`, for a reason that only shows up later: a playbook's instruction text always turns out to
be split across a Python prompt and a prose "contract" file, and a `.py` cannot be merged with a
`.md`. Keeping the prompt in code makes that duplication permanent.

Four things happen here, in order:

1. the phase's instruction file is loaded;
2. `{{PLACEHOLDER}}` is substituted from `output_contract.PROMPT_PLACEHOLDERS` - so a rule a validator checks
   has ONE definition, in config, and the prompt, the contract and the template all render it;
3. `{{SHARED:<name>}}` pulls a fragment from `instructions/_shared/`;
4. `{{INJECT:base|contracts|templates|output}}` inlines the documents `context_map.json` declares for this
   phase and this item, AT THE ANCHOR - the diagram rules next to the diagram instruction, because a
   rule stated far from where it applies is not followed.

Every failure here RAISES. A builder that skips an unresolvable entry and returns the rest renders a
prompt that looks complete and is missing the one document the phase cannot work without - silently,
on every item, forever. That is the defect this whole folder exists to prevent, one level down.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import config
from models import output_contract
from models.run_errors import PromptBuildError

INJECTION_HEADERS = {
    "base": ("CONTEXT YOU HAVE ALREADY BEEN GIVEN\n"
             "  Reproduced IN FULL below. Not optional background - this is what the work MEANS.\n"
             "  Do not go looking for these; they are not in the knowledge catalogue.\n"
             "  Read every rule of the constitution below now, as if you never read it, and check your work against\n"
             "  each numbered rule, one by one, before you answer (the owner: \"Force every step to read the\n"
             "  constitution as if it never done\")."),
    "contracts": ("THE RULES YOUR OUTPUT IS CHECKED AGAINST\n"
                  "  Reproduced IN FULL below, at the point where they apply. A validator enforces\n"
                  "  every one of them against the bytes you write."),
    "templates": ("THE EXACT SHAPE TO PRODUCE\n"
                  "  Reproduced IN FULL below. Follow it section for section."),
    "output": ("WHAT THIS RUN MAKES: NOT A NARRATED VIDEO\n"
               "  Reproduced IN FULL below. Where it differs from the rest of your instruction, it wins."),
}

PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")
SHARED = re.compile(r"\{\{SHARED:([a-z0-9-]+)\}\}")
INJECT = re.compile(r"\{\{INJECT:([a-z]+)\}\}")
# An anchor alone on its line, with the blank line after it: when nothing is injected there, both go, so an
# instruction renders exactly as it would with no anchor at all.
INJECT_LINE = re.compile(r"^\{\{INJECT:([a-z]+)\}\}\n(\n?)", re.MULTILINE)
# The roster of the OTHER phases, for a role that may be asked to do any of their jobs. It is
# rendered rather than written down because a second list of phases is a second thing to keep in
# step with context_map.json, which is already the single answer to what each phase is for.
PHASE_CATALOGUE = re.compile(r"\{\{PHASE_CATALOGUE\}\}")

CATALOGUE_PREAMBLE = (
    "You may be asked for any of the jobs below. `read_instruction(phase, kind)` renders that "
    "phase's own\ninstruction in full - the name in backticks is the `phase` argument. Read one "
    "only when you are\nactually doing that phase's job.")

KINDS = ("base", "contracts", "templates", "output")
# A phase whose worker works on one entry of a catalogue (one template) declares it under this key, and is given that
# entry instead of the whole catalogue: the scene designer was sent all 58 templates, 110 KB, to use the one the
# director chose
CONTRACTS_SECTION_KEY = "contractsSection"
# A phase whose worker chooses among the entries of a catalogue (the director chooses each scene's template) declares
# it under this key, and is given the catalogue's opening part and the entries of the item's list field plus the
# `always` ones, beside an index of every entry: the director was sent all 59 templates, 176 KB, to use the few its
# scenes were planned with
CONTRACTS_ENTRIES_KEY = "contractsEntries"
ENTRY_HEADING = re.compile(r"^## `([a-z0-9_]+)`[ \t]*$", re.MULTILINE)   # an entry of a catalogue: "## `motion`"
# A phase that writes no scene's data (the director writes its shots in words) says `"withoutJson": true` in its
# `contractsEntries`, and each entry it is given leaves out its JSON blocks (the data shape and the example scene) and
# the lines that only explain the shape: they were two thirds of the director's 52,000-token request
JSON_BLOCK = re.compile(r"^```json\n.*?^```[ \t]*\n?", re.MULTILINE | re.DOTALL)
SHAPE_LINES = re.compile(r"^`web_data` shape:[ \t]*\n\n?|^Where the shape shows .*\n\n?(?:^- `<[^>]+>`: .*\n)*\n?",
                         re.MULTILINE)


def _read(path: Path,
          what: str) -> str:
    """Read a file that something declared, or say precisely which declaration is wrong."""

    if not path.is_file():
        raise PromptBuildError(f"{what} names {path}, which is not on disk")

    return path.read_text(encoding="utf-8").strip()


def _get_context_map(root: Path) -> dict:
    """The phase -> material mapping. One answer to 'what does this worker receive?'."""

    index = root / config.CONTEXT_MAPPING_FILE
    if not index.is_file():
        raise PromptBuildError(f"no delivery manifest at {index} - ensure() did not stage "
                               f"{root.name}/, or it is missing from the package")
    try:
        return json.loads(index.read_text(encoding="utf-8")).get("phases", {})
    except json.JSONDecodeError as exc:
        raise PromptBuildError(f"{index} is not valid JSON: {exc}") from exc


def list_phase_specifications(context_directory: Path) -> dict[str, dict]:
    """Every phase the map declares, keyed by name - what a catalogue of instructions is built from."""

    return _get_context_map(context_directory)


def substitute(text: str,
               where: str) -> str:
    """Replace every `{{NAME}}` from the config whitelist. An unknown one raises."""

    # Never leaves a placeholder rendered as itself: a worker handed a literal `{{TERMINAL_TOKENS}}`
    # has been given a rule it cannot follow, and the prompt still looks well-formed.

    def resolve_one_placeholder(match: re.Match) -> str:
        name = match.group(1)
        if name not in output_contract.PROMPT_PLACEHOLDERS:
            raise PromptBuildError(f"{where}: unknown placeholder {{{{{name}}}}} - add it to "
                                   f"output_contract.PROMPT_PLACEHOLDERS or fix the spelling")

        return output_contract.PROMPT_PLACEHOLDERS[name]

    return PLACEHOLDER.sub(resolve_one_placeholder, text)


def _list_matching_rules(spec: dict,
                         item: dict | None) -> list[dict]:
    """The `when` rules this item satisfies, in declaration order. A condition reads an item FIELD against a closed set of values the orchestrator already holds - never a judgement the model makes."""

    return [rule for rule in spec.get("when", [])
            if str((item or {}).get(rule["field"], "")) in rule["in"]]


def _select_instruction(spec: dict,
                        item: dict | None) -> str:
    """The instruction file this item's prompt is built on: the phase's own, unless a matching `when` rule names one - a role whose whole job differs by kind of item gets its own file, not a fragment gated by prose the other kind is told to skip. Last matching rule wins, as with the injected lists."""

    chosen = spec["instruction"]
    for rule in _list_matching_rules(spec, item):
        chosen = rule.get("instruction", chosen)

    return chosen


def list_files_for(phase: str,
                   item: dict | None,
                   kind: str,
                   root: Path) -> list[str]:
    """The ordered, de-duplicated files of one kind this phase gives this item."""

    # `always` first, then each matching `when` block in declaration order; first occurrence wins.
    # A condition selects on an item FIELD against a closed set of values the orchestrator already
    # holds - never on anything the model decides - so material that matters to one kind of item is
    # charged only to that kind, and the phase's unconditional set stays down to what the phase itself
    # cannot work without.

    spec = _get_context_map(root).get(phase)
    if spec is None:
        return []

    declared = spec.get(kind, [])
    ordered = [declared] if isinstance(declared, str) else list(declared)
    for rule in _list_matching_rules(spec, item):
        extra = rule.get(kind, [])
        ordered.extend([extra] if isinstance(extra, str) else extra)

    seen: set[str] = set()
    unique = []
    for entry in ordered:
        if entry not in seen:
            seen.add(entry)
            unique.append(entry)

    return unique


def _render_phase_entry(phase: str,
                        context_map: dict) -> str:
    """One catalogue line: the name a worker passes as `phase`, and what that phase's worker is for."""

    identity = context_map.get("identity")
    if not identity:
        raise PromptBuildError(
            f"phase {phase!r} in {config.CONTEXT_MAPPING_FILE} declares no identity, so the "
            f"catalogue cannot say what its worker does - and a bare name is a legal argument with "
            f"nothing said about when to pass it, which is the silence the catalogue removes")

    # De-duplicated in declaration order: two `when` rules may select the same kind, and a kind
    # listed twice reads as two different arguments.
    kinds: list[str] = []
    for rule in context_map.get("when", []):
        kinds.extend(value for value in rule.get("in", []) if value not in kinds)
    entry = f"- `{phase}` - {identity['doing']}."
    if kinds:
        entry += ("\n  Its instruction differs by the item's kind, so pass one of: "
                  + ", ".join(f"`{kind}`" for kind in kinds) + ".")

    return entry


def _render_phase_catalogue(root: Path,
                            current_phase: str) -> str:
    """Every OTHER phase this run declares, so a worker that may take any of their jobs knows which
    instruction to ask for BEFORE it asks. Without it the roster is reachable only through
    `list_instructions()` - a call the worker has no basis to make, because what would prompt the
    call is exactly what the call returns."""

    entries = [_render_phase_entry(name, context_map)
               for name, context_map in _get_context_map(root).items()
               if name != current_phase]

    return "\n".join([CATALOGUE_PREAMBLE, ""] + entries)


def _split_catalogue(text: str) -> tuple[str, dict[str, str]]:
    """A catalogue file as its opening part (the text before its first entry) and its entries by name, each with its
    heading; a file with no entries is all opening part."""

    heading_list = list(ENTRY_HEADING.finditer(text))
    if not heading_list:
        return text, {}
    opening = text[:heading_list[0].start()].rstrip()
    entry_dict = {}
    for position, heading in enumerate(heading_list):
        end = heading_list[position + 1].start() if position + 1 < len(heading_list) else len(text)
        entry_dict[heading.group(1)] = text[heading.start():end].rstrip()

    return opening, entry_dict


def _strip_json_blocks(entry_text: str) -> str:
    """Give me a catalogue entry without its data shape, its example scene and the lines that explain the shape."""

    stripped_text = SHAPE_LINES.sub("", JSON_BLOCK.sub("", entry_text))

    return re.sub(r"\n{3,}", "\n\n", stripped_text).rstrip()


def _narrow_contracts_to_entry_list(phase: str,
                                    item: dict | None,
                                    text_by_entry: dict[str, str],
                                    entries_spec: dict) -> dict[str, str]:
    """Each catalogue cut to its opening part and the entries the item names in its list field, plus the `always` ones;
    a file with no entries (the index) stays whole. A file none of the wanted entries is in is left out, its opening part
    kept only when `keepOpening` names it."""

    # STEP 1: the entry names this item is owed, each once, in the order the item gives them
    named_list = [str(name) for name in (item or {}).get(entries_spec["field"], [])]
    wanted_list = list(dict.fromkeys([*named_list, *entries_spec.get("always", [])]))

    # STEP 2: cut each catalogue to its opening part and the wanted entries, in the catalogue's own order
    narrowed_dict = {}
    found_set: set[str] = set()
    for entry, text in text_by_entry.items():
        opening, entry_dict = _split_catalogue(text)
        if not entry_dict:
            narrowed_dict[entry] = text
            continue
        kept_list = [part for name, part in entry_dict.items() if name in wanted_list]
        if entries_spec.get("withoutJson"):
            kept_list = [_strip_json_blocks(entry_text=part) for part in kept_list]
        found_set.update(name for name in entry_dict if name in wanted_list)
        if kept_list or entry in entries_spec.get("keepOpening", []):
            narrowed_dict[entry] = "\n\n".join([opening, *kept_list])

    # STEP 3: a name no catalogue holds would send a request that promises an entry it does not carry
    missing_list = [name for name in wanted_list if name not in found_set]
    if missing_list:
        raise PromptBuildError(f"{phase}: no file of its contracts ({', '.join(text_by_entry)}) holds an entry for "
                               f"{', '.join(missing_list)}, named by the item's `{entries_spec['field']}` or `always`")

    return narrowed_dict


def _narrow_contracts(phase: str,
                      item: dict | None,
                      text_by_entry: dict[str, str],
                      root: Path) -> dict[str, str]:
    """The phase's contract files as this item is owed them: each catalogue cut to its opening part and the item's own
    entry, when the phase declares `contractsSection` and the item holds its field; cut to the entries of the item's
    list when it declares `contractsEntries`; every file whole otherwise."""

    # STEP 0: a phase that chooses among entries is given the entries its item names
    entries_spec = _get_context_map(root).get(phase, {}).get(CONTRACTS_ENTRIES_KEY)
    if entries_spec:
        return _narrow_contracts_to_entry_list(phase=phase, item=item, text_by_entry=text_by_entry,
                                               entries_spec=entries_spec)

    # STEP 1: the entry this item works on, if the phase gives one entry at all
    section = _get_context_map(root).get(phase, {}).get(CONTRACTS_SECTION_KEY)
    entry_name = str((item or {}).get(section["field"], "")) if section else ""
    if not entry_name:
        return text_by_entry

    # STEP 2: each file's opening part and that entry; a file without it is left out, or keeps its opening part when
    # `keepOpening` names it (the built-in catalogue's opening part holds the rules of every template)
    narrowed_dict = {}
    is_entry_found = False
    for entry, text in text_by_entry.items():
        opening, entry_dict = _split_catalogue(text)
        if not entry_dict:
            narrowed_dict[entry] = text
        elif entry_name in entry_dict:
            is_entry_found = True
            narrowed_dict[entry] = opening + "\n\n" + entry_dict[entry_name]
        elif entry in section.get("keepOpening", []):
            narrowed_dict[entry] = opening

    # STEP 3: a value no catalogue holds would send a request with no entry to follow
    if not is_entry_found:
        raise PromptBuildError(f"{phase}: no file of its contracts ({', '.join(text_by_entry)}) holds an entry "
                               f"`{entry_name}` for the item's `{section['field']}`")

    return narrowed_dict


def _render_block(phase: str,
                  item: dict | None,
                  kind: str,
                  root: Path) -> str:
    """One injected block: a header saying it is already given, then the documents in full."""

    entries = list_files_for(phase, item, kind, root)
    if not entries:
        return ""

    text_by_entry = {entry: substitute(_read(root / kind / entry, f"context_map.json {phase}.{kind}"), entry)
                     for entry in entries}
    if kind == "contracts":
        text_by_entry = _narrow_contracts(phase=phase, item=item, text_by_entry=text_by_entry, root=root)
    parts = [INJECTION_HEADERS[kind], ""]
    for entry, text in text_by_entry.items():
        parts.append(f"--- BEGIN {kind.upper()}: {entry}")
        parts.append(text)
        parts.append(f"--- END {kind.upper()}: {entry}")
        parts.append("")

    return "\n".join(parts).rstrip()


def _render_anchor_line(phase: str,
                        item: dict | None,
                        root: Path,
                        match: re.Match) -> str:
    """An anchor that stands on its own line: its block and the line's end, or nothing at all when it injects
    nothing."""

    block = _render_block(phase, item, match.group(1), root)
    if not block:
        return ""

    return block + "\n" + match.group(2)


def build_system_prompt(phase: str,
                        item: dict | None = None,
                        root: Path | None = None) -> str:
    """The system prompt for one phase and one item."""

    # STEP 1: find what this phase declares it gives its worker
    root = root or config.AGENT_CONTEXT_DIR
    context_map = _get_context_map(root).get(phase)
    if context_map is None:
        raise PromptBuildError(f"no phase {phase!r} in {config.CONTEXT_MAPPING_FILE} - every phase that "
                               f"runs a worker declares what that worker receives")

    # STEP 2: load the instruction file this item is owed - the phase's, or the one its `when` rule
    # names - which is the prompt's spine
    instruction = _select_instruction(context_map, item)
    text = _read(root / "instructions" / instruction,
                 f"context_map.json {phase}.instruction")

    # STEP 3: expand the fragments shared with the other phases
    text = SHARED.sub(
        lambda m: _read(root / "instructions" / "_shared" / f"{m.group(1)}.md",
                        f"{instruction} {{{{SHARED:{m.group(1)}}}}}"),
        text)

    # STEP 3b: list the other phases and what each one does, for a role that may take any of their
    # jobs. Before STEP 5 on purpose: the marker matches the {{NAME}} grammar, so one left unresolved
    # raises there as an unknown placeholder rather than reaching a worker as literal text.
    text = PHASE_CATALOGUE.sub(lambda _match: _render_phase_catalogue(root, phase), text)

    # STEP 4: inline the base documents, contracts, templates and output-kind texts this item is owed, at their
    # anchors; an anchor on a line of its own that injects nothing takes its line with it
    text = INJECT_LINE.sub(lambda m: _render_anchor_line(phase, item, root, m), text)
    text = INJECT.sub(lambda m: _render_block(phase, item, m.group(1), root), text)

    # STEP 5: resolve every {{PLACEHOLDER}} from config, so no rule reaches the worker unrendered

    return substitute(text, instruction)
