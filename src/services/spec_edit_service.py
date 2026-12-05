"""Apply the enhancer's edits to a scene's last spec. Pure: a spec and edits in, the edited spec or the findings out.

Every line and animation number an edit names is a number of the spec AS IT WAS SENT, so edits never shift each other's
targets. One edit that names something the spec lacks refuses the whole answer: half an answer applied is a spec
nobody asked for.
"""

from __future__ import annotations

from pydantic import ValidationError

from schemas.visual_spec import VisualSpec

EDIT_REPORT_FILE = "edit-report.json"                         # in the scene's folder: edits refused, read by its check

EDIT_OPS = ("replace_animation", "replace_source_line", "delete_source_line", "insert_source_line", "set_field")

__all__ = ["apply_spec_edits", "EDIT_REPORT_FILE"]


def _is_whole_number(written: object) -> bool:
    """Whether the edit's `animation` or `line` can be read as one whole number (a digit-only text counts)."""

    if isinstance(written, bool):
        return False
    if isinstance(written, int):
        return True

    return isinstance(written, str) and written.strip().isdigit()


def _refuse(findings: list[dict],
            code: str,
            detail: str,
            fix: str) -> None:
    findings.append({"code": code, "detail": detail, "fix": fix})


def _check_targets(spec: dict,
                   edits: list[dict],
                   animation_count: int,
                   findings: list[dict]) -> None:
    """Refuse every edit naming an animation the script does not have, or a source line the spec does not have."""

    source_lines = spec["diagram_source"].split("\n") if spec.get("diagram_source") else []
    for position, edit in enumerate(edits, start=1):
        op = edit.get("op")
        if op not in EDIT_OPS:
            _refuse(findings, "EDIT_INVALID", f"edit {position} has the op {op!r}, which is not an edit",
                    f"write `op` as one of {', '.join(EDIT_OPS)}")
            continue
        bad_number = next((key for key in ("animation", "line")
                           if edit.get(key) is not None and not _is_whole_number(edit[key])), None)
        if bad_number:
            _refuse(findings, "EDIT_INVALID", f"edit {position} ({op}) writes `{bad_number}` as {edit[bad_number]!r}",
                    f"write `{bad_number}` as a whole number")
            continue
        if op == "replace_animation" and not 1 <= int(edit.get("animation") or 0) <= animation_count:
            _refuse(findings, "EDIT_TARGET_UNKNOWN", f"edit {position} replaces animation {edit.get('animation')}",
                    f"name an animation from 1 to {animation_count}")
        elif op in ("replace_source_line", "delete_source_line", "insert_source_line"):
            lowest = 0 if op == "insert_source_line" else 1
            if not source_lines:
                _refuse(findings, "EDIT_TARGET_UNKNOWN", f"edit {position} ({op}) edits a source line, and this "
                        f"`{spec.get('template')}` scene has no `diagram_source`", "use `set_field` or `replace_animation`")
            elif not lowest <= int(edit.get("line") if edit.get("line") is not None else -1) <= len(source_lines):
                _refuse(findings, "EDIT_TARGET_UNKNOWN", f"edit {position} ({op}) names line {edit.get('line')}",
                        f"name a line from {lowest} to {len(source_lines)} of the source as sent")
        elif op == "set_field" and (not edit.get("field") or edit.get("field_content") is None):
            # a `set_field` without its content emptied the field: the answer then failed as "`title_card` is empty"
            # and "animation 1 shows nothing", which named neither the edit nor the missing key
            missing = "`field`" if not edit.get("field") else "`field_content`"
            _refuse(findings, "EDIT_INVALID", f"edit {position} (set_field) has no {missing}",
                    "give `field` and the field's whole new content as `field_content`")


def _rewrite_source(source: str,
                 edits: list[dict]) -> str:
    """The source with every line edit applied, each by its number in the source as sent."""

    replaced = {int(edit["line"]): edit.get("text") or "" for edit in edits if edit["op"] == "replace_source_line"}
    deleted = {int(edit["line"]) for edit in edits if edit["op"] == "delete_source_line"}
    inserted: dict[int, list[str]] = {}
    for edit in edits:
        if edit["op"] == "insert_source_line":
            inserted.setdefault(int(edit["line"]), []).append(edit.get("text") or "")
    lines = list(inserted.get(0, []))
    for number, line in enumerate(source.split("\n"), start=1):
        if number not in deleted:
            lines.append(replaced.get(number, line))
        lines.extend(inserted.get(number, []))

    return "\n".join(lines)


def apply_spec_edits(spec: dict,
                     edits: list[dict],
                     animation_count: int) -> tuple[dict | None, list[dict]]:
    """Give me the spec with `edits` applied and no findings, or None and the findings that refused them.
    `animation_count` is the script's: a `replace_animation` may name an animation the spec left out, and adds it in its place."""

    findings: list[dict] = []
    if not edits:
        _refuse(findings, "EDIT_EMPTY", "the answer holds no edit", "give at least one edit that fixes a finding")
        return None, findings
    _check_targets(spec, edits, animation_count, findings)
    if findings:
        return None, findings
    edited = dict(spec)
    if any(edit["op"].endswith("_source_line") for edit in edits):
        edited["diagram_source"] = _rewrite_source(spec["diagram_source"], edits)
    for edit in edits:
        if edit["op"] == "replace_animation":
            kept = [entry for entry in edited.get("animations", []) if entry["animation"] != int(edit["animation"])]
            edited["animations"] = sorted([*kept, {"animation": int(edit["animation"]), "events": edit.get("events") or []}],
                                     key=lambda entry: entry["animation"])
        elif edit["op"] == "set_field":
            edited[edit["field"]] = edit.get("field_content")
    try:
        VisualSpec.model_validate(edited)
    except ValidationError as refused:
        _refuse(findings, "EDIT_INVALID", f"the edited spec does not parse: {str(refused)[:300]}",
                "give each field the shape the template catalogue shows")
        return None, findings

    return edited, findings
