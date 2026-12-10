"""A test run never reads this machine's own settings, so no test can reach a real model server named there."""

import sys

import repo_paths


def test_the_run_reads_no_machine_settings():
    """`playbook.local.json` names real model servers on a machine that makes videos; a test must not see them."""

    sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
    import config

    assert not config.LOCAL_CONFIG_FILE.exists(), f"the run reads {config.LOCAL_CONFIG_FILE}"
