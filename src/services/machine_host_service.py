"""Another machine of the owner's network that does GPU work for this one over SSH: it draws a picture, or makes the
presenter's clip, by the same code a run uses there. The machines are `image.hosts` in `playbook.local.json`, tried in
order. SSH runs with `BatchMode`, so no password is ever asked, and only the files a job needs are copied.

Both sides of the work are here: this machine runs `main.py <command>` on a host and copies files to and from it; the
host, asked to do the work, says whether a run of its own may be using its GPU.
"""

from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
import tempfile
import urllib.parse
from collections.abc import Callable
from pathlib import Path

import config
from services import language_model_host_service

__all__ = ["copy_from_host", "copy_into_host_folder", "copy_to_host", "does_program_use_host_models", "find_reason",
           "find_reason_to_keep_gpu", "find_run_on_this_machine", "is_this_machine", "run_main_command", "run_program_on_host",
           "set_command_runner"]

SSH_BASE_OPTIONS = ("-o", "BatchMode=yes", "-o", "ConnectTimeout=10")  # never a password prompt, a dead host in 10 s
FOLDER_TIMEOUT_S = 60                            # `mkdir -p` on the host before files are copied there
# an SSH command's search path holds only the system folders, so a Mac's Homebrew tools (ffmpeg) were not found
HOST_SEARCH_PATH = 'PATH=/opt/homebrew/bin:/usr/local/bin:"$PATH"'
LOCAL_HOST = "local"                             # a host entry's `ssh` for this machine itself
# a run on this machine, started as `mvs run` or `python main.py run`: its workers call this machine's LM Studio
RUN_PROCESS_PATTERN = r"(main\.py|mvs) run"


def _run_command(arguments: list[str],
                 timeout_s: int) -> subprocess.CompletedProcess:
    # stdin is closed, and stdout and stderr go to files: with a Windows SSH session's open pipe as its standard input,
    # or a pipe as its standard output, ssh stayed open after its remote command had ended, and the run waited for ever
    with tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as out_file, \
            tempfile.TemporaryFile("w+", encoding="utf-8", errors="replace") as err_file:
        finished = subprocess.run(arguments, stdout=out_file, stderr=err_file, timeout=timeout_s,
                                  stdin=subprocess.DEVNULL)
        out_file.seek(0)
        err_file.seek(0)

        return subprocess.CompletedProcess(arguments, finished.returncode, out_file.read(), err_file.read())


_command_runner: Callable[..., subprocess.CompletedProcess] = _run_command


def set_command_runner(runner: Callable[..., subprocess.CompletedProcess]) -> Callable[..., subprocess.CompletedProcess]:
    """Run `ssh` and `scp` through `runner(arguments, timeout_s)` from now on (a test's fake); give me the one it
    replaces."""

    global _command_runner
    previous, _command_runner = _command_runner, runner

    return previous


def does_program_use_host_models(host: config.ImageHostSettings) -> bool:
    """True when this machine's workers call the LM Studio of the machine `host` names: the model it holds is then this
    program's, and it may be unloaded there for the work."""

    worker_address = urllib.parse.urlparse(config.settings.lmstudio_base_url).hostname

    return worker_address == host.ssh.rsplit("@", 1)[-1]


def is_this_machine(host: config.ImageHostSettings | config.PresenterHostSettings) -> bool:
    """True when the host entry is this machine itself (its `ssh` is `local`): its programs are started here and its
    files copied here, with no `ssh` or `scp`. A Windows laptop with an NVIDIA card makes its own presenter clips so."""

    return host.ssh == LOCAL_HOST


def _copy_files_here(source_list: list[Path],
                     target_dir: Path,
                     target_name: str | None = None) -> subprocess.CompletedProcess:
    """Copy each of `source_list` into `target_dir` (made when missing), under `target_name` when it is given; a
    CompletedProcess saying why when a file could not be copied."""

    arguments = ["copy", *(str(path) for path in source_list), str(target_dir)]
    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        for source in source_list:
            shutil.copy2(source, target_dir / (target_name or Path(source).name))
    except OSError as error:
        return subprocess.CompletedProcess(arguments, 1, "", f"not copied: {error}")

    return subprocess.CompletedProcess(arguments, 0, "", "")


def _build_quoted_path(path: str) -> str:
    """A path for the host's shell, quoted, with a leading `~/` still read as that machine's home folder."""

    if path.startswith("~/"):
        return '"$HOME"/' + shlex.quote(path[2:])

    return shlex.quote(path)


def _build_ssh_options(host: config.ImageHostSettings | config.PresenterHostSettings) -> list[str]:
    return [*SSH_BASE_OPTIONS, *(os.path.expanduser(option) for option in host.ssh_options)]


def _build_remote_command(host: config.ImageHostSettings,
                          argument_list: list[str]) -> str:
    env_list = [f"{name}={_build_quoted_path(value)}" for name, value in host.env.items()]
    command_list = ["env", *env_list, HOST_SEARCH_PATH]
    command_list += [_build_quoted_path(host.python), "main.py", *(shlex.quote(argument) for argument in argument_list)]

    return f"cd {_build_quoted_path(host.repo)} && {' '.join(command_list)}"


def find_reason(finished: subprocess.CompletedProcess) -> str:
    """The last line a host's command printed, which says why it did not do the work."""

    last_lines = (finished.stdout or "").strip().splitlines()[-1:] or (finished.stderr or "").strip().splitlines()[-1:]

    return last_lines[0] if last_lines else f"ended with code {finished.returncode} and no output"


def run_main_command(host: config.ImageHostSettings,
                     argument_list: list[str],
                     timeout_s: int) -> subprocess.CompletedProcess:
    """Run `main.py <argument_list>` in the host's d2v with its Python and environment; subprocess.TimeoutExpired when
    it gives no answer in `timeout_s`."""

    remote_command = _build_remote_command(host=host, argument_list=argument_list)

    return _command_runner(["ssh", *_build_ssh_options(host), host.ssh, remote_command], timeout_s)


def copy_from_host(host: config.ImageHostSettings | config.PresenterHostSettings,
                   remote_path: str,
                   local_path: Path,
                   timeout_s: int) -> subprocess.CompletedProcess:
    """Copy the host's file `remote_path` to `local_path` here; subprocess.TimeoutExpired past `timeout_s`."""

    if is_this_machine(host):
        return _copy_files_here(source_list=[Path(remote_path)], target_dir=local_path.parent,
                                target_name=local_path.name)

    return _command_runner(["scp", "-q", *_build_ssh_options(host), f"{host.ssh}:{remote_path}", str(local_path)],
                           timeout_s)


def copy_to_host(host: config.ImageHostSettings,
                 local_path_list: list[Path],
                 remote_dir: str,
                 timeout_s: int) -> subprocess.CompletedProcess:
    """Copy the files `local_path_list` into the host's folder `remote_dir`, made first when it is not there;
    subprocess.TimeoutExpired past `timeout_s`."""

    ssh_options = _build_ssh_options(host)
    made = _command_runner(["ssh", *ssh_options, host.ssh, f"mkdir -p {_build_quoted_path(remote_dir)}"],
                           FOLDER_TIMEOUT_S)
    if made.returncode != 0:
        return made
    # scp reads a `~/` in the destination as the host's home folder, as the quoted path above does for mkdir
    local_name_list = [str(path) for path in local_path_list]

    return _command_runner(["scp", "-q", *ssh_options, *local_name_list, f"{host.ssh}:{remote_dir}/"], timeout_s)


def _build_word_for_any_shell(word: str) -> str:
    """`word` as Windows' cmd and a POSIX shell both read it: as it is when it holds only plain characters, else in
    double quotes. The program's own path is never quoted, since cmd drops a command line's first and last quote."""

    if re.fullmatch(r"[\w./:\\=+@-]+", word):
        return word

    return f'"{word}"'


def run_program_on_host(host: config.ImageHostSettings | config.PresenterHostSettings,
                        argument_list: list[str],
                        timeout_s: int) -> subprocess.CompletedProcess:
    """Run `argument_list`, the program first, on the host in whatever shell it has (Windows' cmd too);
    subprocess.TimeoutExpired when it gives no answer in `timeout_s`."""

    if is_this_machine(host):
        try:
            return _command_runner(argument_list, timeout_s)
        except OSError as error:                            # the program is not there
            return subprocess.CompletedProcess(argument_list, 127, "", str(error))
    quoted_list = [_build_word_for_any_shell(argument) for argument in argument_list[1:]]
    remote_command = " ".join([argument_list[0], *quoted_list])

    return _command_runner(["ssh", *_build_ssh_options(host), host.ssh, remote_command], timeout_s)


def copy_into_host_folder(host: config.ImageHostSettings | config.PresenterHostSettings,
                          local_path_list: list[Path],
                          remote_dir: str,
                          timeout_s: int) -> subprocess.CompletedProcess:
    """Copy the files `local_path_list` into the host's folder `remote_dir`, which must exist there already;
    subprocess.TimeoutExpired past `timeout_s`."""

    if is_this_machine(host):
        return _copy_files_here(source_list=local_path_list, target_dir=Path(remote_dir))
    local_name_list = [str(path) for path in local_path_list]

    return _command_runner(["scp", "-q", *_build_ssh_options(host), *local_name_list, f"{host.ssh}:{remote_dir}/"],
                           timeout_s)


def find_run_on_this_machine() -> str | None:
    """Why a d2v run on this machine may be using its GPU now (its workers call this machine's LM Studio, and its next
    call loads the model again); None when no run goes on here."""

    try:
        runs = subprocess.run(["pgrep", "-f", RUN_PROCESS_PATTERN], capture_output=True, text=True, timeout=60)
    except FileNotFoundError:                     # no `pgrep` (Windows): a run here cannot be ruled out
        return "this machine cannot list its processes, so a run of its own may be using its model"
    if runs.returncode == 0:
        return f"a run (`{RUN_PROCESS_PATTERN}`) on this machine may be using its model (process " \
               f"{', '.join(runs.stdout.split())})"

    return None


def find_reason_to_keep_gpu() -> str | None:
    """Why the language model this machine holds stays loaded although the caller may unload it: a d2v run here calls
    it, or LM Studio is answering with it now; None when nothing uses it."""

    run_reason = find_run_on_this_machine()
    if run_reason:
        return run_reason
    in_use = language_model_host_service.find_models_in_use()
    if in_use:
        return f"LM Studio is answering with {', '.join(in_use)} now"

    return None
