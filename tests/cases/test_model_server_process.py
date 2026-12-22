"""The program starts the model server from the repository mvs-sp, which the settings name; it holds no model server to
start of its own. A stand-in replaces the process, so nothing runs here."""

import tempfile
from pathlib import Path

from support import harness

import config
from services import model_server_process_service


def _name_model_server(directory: str,
                       python: str = "") -> config.ModelServerSettings:
    """Put a model server's folder and Python into the settings; give back the settings they replaced."""

    replaced = config.settings.model_server
    config.settings.model_server = config.ModelServerSettings.model_validate({"directory": directory, "python": python})

    return replaced


def test_the_model_server_starts_from_the_folder_and_the_python_the_settings_name():
    start_list = []

    def start_stand_in(command: list[str], **options) -> str:
        start_list.append((command, options["cwd"], options["start_new_session"]))
        return "the process"

    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "main.py").write_text("", encoding="utf-8")
        log_path = Path(folder) / "logs" / "server.log"
        replaced_settings = _name_model_server(directory=folder, python="/envs/mvs-sp/bin/python")
        replaced_popen = model_server_process_service.set_process_starter(start_stand_in)
        try:
            process = model_server_process_service.start_model_server(host="127.0.0.1", port=8899, log_path=log_path,
                                                                      should_outlive_program=True)
        finally:
            model_server_process_service.set_process_starter(replaced_popen)
            config.settings.model_server = replaced_settings
        harness.check("its process is given back", process == "the process", str(process))
        harness.check("mvs-sp's own program is started with the Python named, in its folder, and stays after this program ends",
                      start_list == [(["/envs/mvs-sp/bin/python", str(Path(folder) / "main.py"), "serve-models",
                                       "--host", "127.0.0.1", "--port", "8899"], Path(folder), True)], str(start_list))
        harness.check("its output has a file", log_path.is_file(), str(log_path))


def test_with_no_python_named_the_model_server_runs_with_its_own_environment():
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "main.py").write_text("", encoding="utf-8")
        replaced_settings = _name_model_server(directory=folder)
        try:
            command = model_server_process_service.build_start_command(host="0.0.0.0", port=8791)
        finally:
            config.settings.model_server = replaced_settings
        harness.check("the Python is the one of the folder's .venv", Path(command[0]).is_relative_to(Path(folder) / ".venv"), command[0])


def test_a_program_with_no_model_server_to_start_says_which_setting_names_it():
    with tempfile.TemporaryDirectory() as empty_folder:
        for directory, expected in (("", "modelServer.directory"), (empty_folder, "main.py")):
            replaced_settings = _name_model_server(directory=directory)
            try:
                reason = model_server_process_service.find_missing_reason()
            finally:
                config.settings.model_server = replaced_settings
            harness.check(f"with the folder {directory!r} the reason names {expected}", reason is not None and expected in reason, str(reason))
            harness.check("it says where mvs-sp comes from", "github.com/khaled-alabsi/mvs-sp" in str(reason), str(reason))
