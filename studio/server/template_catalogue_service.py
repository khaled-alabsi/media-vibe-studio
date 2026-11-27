"""The tools the studio offers: d2v's web templates, read from their contract files."""

from __future__ import annotations

import json

import repo_paths

CONTRACT_SUFFIX = ".contract.json"                        # a web template's contract sits beside its page


def load_template_catalogue() -> list[dict]:
    """Give me every web template the studio offers: its name, what it is for (`useFor` for the models, `hint` in everyday words for the page), its data's schema, its ids, its
    actions and its example."""

    catalogue_list = []
    for contract_path in sorted(repo_paths.TEMPLATES_DIR.glob(f"*{CONTRACT_SUFFIX}")):
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        catalogue_list.append({"name": contract["template"],
                               "useFor": contract["use_for"],
                               "hint": contract.get("hint", ""),
                               "dataSchema": contract["data_schema"],
                               "ids": contract.get("ids", {}),
                               "actions": contract["actions"],
                               "example": contract["example"]})

    return catalogue_list
