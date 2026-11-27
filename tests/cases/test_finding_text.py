"""One shape for a rejected finding, for the operator's console and for the model's retry message."""

from support import harness

from utils import finding_text_utils


def test_the_console_names_the_code_and_the_detail_and_counts_what_it_left_out():
    findings = [{"code": "A", "detail": "one", "fix": "do one"}, {"code": "B", "detail": "two"},
                {"code": "C", "detail": "three"}]
    line = finding_text_utils.render_for_console(findings)
    harness.check("the first two findings are named with their reason", line.startswith("A: one; B: two"), line)
    harness.check("the rest are counted", line.endswith("(+1 more)"), line)
    harness.check("the fix is not on the console line", "do one" not in line, line)


def test_the_model_is_told_the_fix():
    line = finding_text_utils.render_for_model([{"code": "A", "detail": "one", "fix": "do one"}])
    harness.check("the retry text carries the fix", "do one" in line, line)
