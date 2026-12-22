# <!-- sync: seed/cases.test_settings_files v2 -->
"""The settings files: `playbook.default.json`, shared through git, read first; `playbook.local.json`, this machine's,
read on top of it, key by key. A machine without its local file runs on the default settings, not on the code's bare
ones."""

import contextlib
import io
import json
import tempfile
from pathlib import Path

from support import harness

import config


def test_the_local_file_is_read_on_top_of_the_default_file():
    folder = Path(tempfile.mkdtemp())
    default, local = folder / "playbook.default.json", folder / "playbook.local.json"
    default.write_text(json.dumps({"_comment": ["notes"], "budgets": {"maxAttempts": 4, "recursionLimit": 60},
                                   "lmstudioBaseUrl": "http://localhost:1234/v1"}), encoding="utf-8")
    harness.check("with no local file the default file's values apply, its notes dropped",
                  config.read_settings_files(default, local) == {"budgets": {"maxAttempts": 4, "recursionLimit": 60},
                                                                 "lmstudioBaseUrl": "http://localhost:1234/v1"})
    local.write_text(json.dumps({"budgets": {"maxAttempts": 2}}), encoding="utf-8")
    harness.check("a local value replaces the default's, and the default's other values stay",
                  config.read_settings_files(default, local) == {"budgets": {"maxAttempts": 2, "recursionLimit": 60},
                                                                 "lmstudioBaseUrl": "http://localhost:1234/v1"})
    harness.check("with neither file the code's own defaults apply",
                  config.read_settings_files(folder / "none.json", folder / "none-local.json") == {})
    default.write_text("{ not json", encoding="utf-8")
    harness.check("a malformed default file adds nothing and the local file still applies",
                  config.read_settings_files(default, local) == {"budgets": {"maxAttempts": 2}})


def test_a_local_file_saved_by_windows_powershell_with_a_byte_order_mark_is_read_defect():
    folder = Path(tempfile.mkdtemp())
    local = folder / "playbook.local.json"
    local.write_text(json.dumps({"lmstudioBaseUrl": "http://host.containers.internal:1234/v1"}), encoding="utf-8-sig")
    harness.check("the file's settings apply, not the warning that ignores it",
                  config.read_settings_file(local) == {"lmstudioBaseUrl": "http://host.containers.internal:1234/v1"},
                  str(config.read_settings_file(local)))


def test_a_local_file_saved_with_the_removed_qwen3_tts_setting_still_loads_and_warns_that_it_is_ignored():
    # Qwen3-TTS was removed: it is not recommended and is never used. A playbook.local.json an earlier machine saved holds
    # `narration.qwen3Tts`, and the settings refuse an unknown key; the file's other settings must still apply.
    folder = Path(tempfile.mkdtemp())
    local = folder / "playbook.local.json"
    local.write_text(json.dumps({"narration": {"qwen3Tts": {"modelDir": "/old/qwen3-tts"}, "speed": 1.1},
                                 "budgets": {"maxAttempts": 3}}), encoding="utf-8")
    stderr_buffer = io.StringIO()
    with contextlib.redirect_stderr(stderr_buffer):
        read = config.read_settings_file(local)
    harness.check("the removed setting is dropped and every other setting of the file is kept",
                  read == {"narration": {"speed": 1.1}, "budgets": {"maxAttempts": 3}}, str(read))
    harness.check("one warning names the setting, the file and the reason",
                  "playbook.local.json" in stderr_buffer.getvalue() and "narration.qwen3Tts" in stderr_buffer.getvalue()
                  and "never used" in stderr_buffer.getvalue(), stderr_buffer.getvalue())
    accepted = config.Settings(**read)
    harness.check("the settings accept what is left", accepted.narration.speed == 1.1 and accepted.budgets.max_attempts == 3)


def test_a_settings_file_left_in_the_main_folder_stops_the_program_by_its_name():
    # The settings files moved from the main folder into `settings/`. Git moves only the shared ones: a machine's own
    # file stays behind, and without this stop its voice engine and model servers would be dropped with no word.
    folder = Path(tempfile.mkdtemp())
    (folder / "playbook.local.json").write_text("{}", encoding="utf-8")
    (folder / "playbook.studio-full.local.json").write_text("{}", encoding="utf-8")
    try:
        config.refuse_settings_left_in(folder)
        refusal = ""
    except SystemExit as exc:
        refusal = str(exc)
    harness.check("the refusal names each file and the folder it belongs in",
                  "playbook.local.json" in refusal and "playbook.studio-full.local.json" in refusal
                  and str(folder / "settings") in refusal, refusal)
    harness.check("a main folder with no settings file is accepted",
                  config.refuse_settings_left_in(Path(tempfile.mkdtemp())) is None)


def test_the_shipped_default_file_is_a_settings_object_the_settings_accept():
    shipped = json.loads(config.DEFAULT_CONFIG_FILE.read_text(encoding="utf-8"))
    harness.check("the default file is there and is a settings object", isinstance(shipped, dict), str(shipped)[:200])
    accepted = config.Settings(**config.read_settings_files(config.DEFAULT_CONFIG_FILE,
                                                            config.DEFAULT_CONFIG_FILE.parent / "no-such-local.json"))
    harness.check("every key it holds is a setting", accepted is not None)


def test_a_named_profile_is_read_on_top_of_both_files_and_a_missing_one_is_refused_by_name():
    folder = Path(tempfile.mkdtemp())
    default, local, profile = (folder / "playbook.default.json", folder / "playbook.local.json",
                               folder / "playbook.strict.json")
    default.write_text(json.dumps({"budgets": {"maxAttempts": 4, "recursionLimit": 60}}), encoding="utf-8")
    local.write_text(json.dumps({"budgets": {"maxAttempts": 3}}), encoding="utf-8")
    profile.write_text(json.dumps({"_comment": "zero repair", "budgets": {"_why": "watched runs", "maxAttempts": 1}}),
                       encoding="utf-8")
    harness.check("the profile wins over this machine's file, the default's other values stay, its notes dropped at "
                  "every depth",
                  config.read_settings_files(default, local, profile) == {"budgets": {"maxAttempts": 1,
                                                                                      "recursionLimit": 60}},
                  str(config.read_settings_files(default, local, profile)))
    harness.check("with no profile named the two default settings files alone apply",
                  config.read_settings_files(default, local) == {"budgets": {"maxAttempts": 3, "recursionLimit": 60}})
    try:
        config.load_profile("no-such-profile")
        refusal = ""
    except FileNotFoundError as exc:
        refusal = str(exc)
    harness.check("a profile with no file is refused, naming the file it looked for",
                  "playbook.no-such-profile.json" in refusal and config.PROFILE_NAME == "", refusal)
    harness.check("the default settings and the generator's spec are never listed as profiles",
                  not {"default", "local", "spec"} & set(config.list_profile_names()), str(config.list_profile_names()))
