"""The results table tool: a ranking or score card in rows and columns. Each case builds the scene a teacher's form would
save, opens the tool's page in a browser through the page probe (`support/web_page_probe.mjs`), seeks to a second and
reads what the page shows."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from schemas.visual_spec import VisualSpec
from services import timeline_compile_service

sys.path.insert(0, str(config.PLAYBOOK_ROOT / "renderer"))
import event_timing  # noqa: E402  the renderer's own placing of each event's start second
import theme  # noqa: E402  the looks' colours

PROBE = Path(__file__).resolve().parent.parent / "support" / "web_page_probe.mjs"
ANIMATION_S = 3.0
RESOLUTION = (1920, 1080)
NAME_LINE_COUNTS = ("() => [...document.querySelectorAll('.results-cell.is-name')].map((cell) => "
                    "Math.round(cell.getBoundingClientRect().height / parseFloat(getComputedStyle(cell).lineHeight)))")


def _build_job(data: dict, seek: float, expression: str) -> dict:
    spec = {"template": "results_table", "header": "Two agents, one bill app", "web_data": data,
            "animations": [{"animation": 1, "events": [{"action": "show"}]}]}
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s01-results-table", "animations": [{"index": 1, "start": 0, "end": ANIMATION_S}],
                                          "duration": ANIMATION_S + 0.5}, RESOLUTION, 15)
    assert timeline is not None and report.ok, report.render_summary()
    timeline = event_timing.place_event_starts(timeline=timeline)
    theme.apply_style("dark")
    style = dict(theme.STYLES["dark"])
    style["NAME"] = "dark"
    style["HEADER"] = theme.find_header_colour()

    return {"templatesDir": str(config.WEB_TEMPLATES_DIR), "timeline": timeline, "style": style, "seek": seek,
            "expression": expression}


def _probe(job_list: list[dict]) -> list:
    with tempfile.TemporaryDirectory() as folder:
        jobs_path = Path(folder) / "jobs.json"
        output_path = Path(folder) / "results.json"
        jobs_path.write_text(json.dumps(job_list), encoding="utf-8")
        run = subprocess.run(["node", str(PROBE), "--jobs", str(jobs_path), "--output", str(output_path)],
                             capture_output=True, text=True, timeout=300, cwd=str(config.PLAYBOOK_ROOT))
        assert run.returncode == 0, run.stderr[-600:]
        answer_list = json.loads(output_path.read_text(encoding="utf-8"))
    for answer in answer_list:
        assert "error" not in answer, answer["error"]

    return [answer["value"] for answer in answer_list]


def test_a_model_name_stays_on_one_line_when_the_words_are_large_defect() -> None:
    # The defect: the table kept the width it has at normal words, so at large words "Model Alpha" broke over two lines.
    data = {"columns": ["Model", "Checks passed", "Checks failed"], "text_size": "large",
            "rows": [{"id": "alpha", "cells": ["Model Alpha", "2 of 2", "0"]},
                     {"id": "beta", "cells": ["Model Beta", "0 of 2", "2"], "flagged": True}],
            "note": "Checks: the tip is in each share; zero people gives a warning"}

    # five columns: the name column got only its share of the spare width and broke "Qwen3.6 IQ3_XXS" while there was room
    ranking = {"columns": ["Model", "Works", "Partly", "Broken", "Build time"], "text_size": "large",
               "rows": [{"id": "haiku", "cells": ["Claude Haiku", "13", "1", "0", "10.7 minutes"]},
                        {"id": "q2", "cells": ["HotRod Q2", "12", "2", "0", "113.8 minutes"]},
                        {"id": "xxs", "cells": ["Qwen3.6 IQ3_XXS", "0", "7", "7", "55.1 minutes"], "flagged": True}],
            "note": "Branches of the app out of 14 that work after the build"}

    line_counts, ranking_line_counts = _probe([_build_job(data=data, seek=2.9, expression=NAME_LINE_COUNTS),
                                               _build_job(data=ranking, seek=2.9, expression=NAME_LINE_COUNTS)])

    assert line_counts == [1, 1], f"each model's name is one line, not {line_counts}"
    assert ranking_line_counts == [1, 1, 1], f"each model's name is one line in five columns, not {ranking_line_counts}"


def test_a_table_of_words_keeps_each_row_on_one_line_defect() -> None:
    # The defect: a column of words ("16 → 48 GB: writing up to +108%") took its whole width, squeezed the names column to
    # one word a line, and each row kept its one-line height, so a name broken over three lines ran into the rows under it.
    rules = {"columns": ["Rule of thumb", "From my numbers"],
             "rows": [{"id": "memory", "cells": ["Buy memory first", "16 → 48 GB: writing up to +108%"]},
                      {"id": "fit", "cells": ["Experts must fit in RAM", "Q2_0: 34 GB in 48 GB, fastest"]},
                      {"id": "double", "cells": ["Prompt ×2: writing −3.5%", "1 page → 249K tokens: −25%"]},
                      {"id": "short", "cells": ["Short prompts read slower", "387 against 1,387 tokens/s"]},
                      {"id": "card", "cells": ["Skip a slower 2nd card", "reading −26% to −46%"]}],
             "note": "Qwen Flash with HotRod on my PC: 5060 Ti 16 GB, 48 GB of main memory unless named"}
    every_cell = ("() => [...document.querySelectorAll('.is-body .results-cell')].map((cell) => "
                  "Math.round(cell.getBoundingClientRect().height / parseFloat(getComputedStyle(cell).lineHeight)))")
    (line_counts,) = _probe([_build_job(data=rules, seek=2.9, expression=every_cell)])

    assert line_counts == [1] * 10, f"every cell of the rules table is one line, not {line_counts}"


def test_an_arcade_table_writes_in_8_bit_letters_and_keeps_rows_on_one_line_defect() -> None:
    # The defect: a retro arcade video's tables were the plain grey table of every other look, beside charts drawn in
    # 8-bit letters with hard shadows. With `arcade` the table takes the same letters, and its wider letters still fit
    # each row on one line.
    rules = {"columns": ["Rule of thumb", "From my numbers"],
             "rows": [{"id": "memory", "cells": ["Buy memory first", "16 → 48 GB: writing up to +108%"]},
                      {"id": "fit", "cells": ["Experts must fit in RAM", "Q2_0: 34 GB in 48 GB, fastest"]},
                      {"id": "double", "cells": ["Prompt ×2: writing −3.5%", "1 page → 249K tokens: −25%"]}],
             "arcade": True}
    probe = ("() => ({font: getComputedStyle(document.querySelector('.results-cell')).fontFamily, "
             "lines: [...document.querySelectorAll('.is-body .results-cell')].map((cell) => "
             "Math.round(cell.getBoundingClientRect().height / parseFloat(getComputedStyle(cell).lineHeight)))})")
    (found,) = _probe([_build_job(data=rules, seek=2.9, expression=probe)])

    assert "Press Start 2P" in found["font"], f"the arcade table writes in 8-bit letters, not {found['font']}"
    assert found["lines"] == [1] * 6, f"every cell of the arcade table is one line, not {found['lines']}"


if __name__ == "__main__":
    harness.run_module(sys.modules[__name__])
