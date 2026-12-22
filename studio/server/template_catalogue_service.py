"""The tools the studio offers: d2v's web templates, read from their contract files."""

from __future__ import annotations

import json
import sys

import repo_paths

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))

import config  # noqa: E402  which templates show no headline
from services import video_format_service  # noqa: E402  which frame each template is drawn for, as the build checks it

CONTRACT_SUFFIX = ".contract.json"                        # a web template's contract sits beside its page


def load_template_catalogue() -> list[dict]:
    """Give me every web template the studio offers: its name, what it is for (`useFor` for the models, `hint` in everyday words for the page), the one frame it is made for
    ("tall", "wide" or "" for both), whether it shows the scene's headline, its data's schema, its ids, its actions and its example."""

    catalogue_list = []
    for contract_path in sorted(repo_paths.TEMPLATES_DIR.glob(f"*{CONTRACT_SUFFIX}")):
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        catalogue_list.append({"name": contract["template"],
                               "useFor": contract["use_for"],
                               "hint": contract.get("hint", ""),
                               "madeFor": video_format_service.find_made_for(template=contract["template"]),
                               "showsHeadline": contract["template"] not in config.settings.render.no_headline_templates,
                               "dataSchema": contract["data_schema"],
                               "ids": contract.get("ids", {}),
                               "actions": contract["actions"],
                               "example": contract["example"]})

    return catalogue_list
