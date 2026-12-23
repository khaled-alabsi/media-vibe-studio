"""The voice split of the model server, the host side: Demucs `htdemucs` splits a song into its voice, drums, bass and the rest in a
program of its own. Here that program is a stand-in script that writes a WAV, so no model is loaded and nothing is downloaded.
A test checks the command it is given, the part that comes back, and why Demucs cannot run on a machine that lacks it."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from support import harness

import config
from models.video_generation_errors import VoiceNotSplitError
from services import voice_split_service

# a stand-in for `model_server/demucs_entry.py`: it keeps the arguments it was started with and writes the part's name as the
# part's bytes, or fails when its folder holds `fail-run`
STAND_IN_ENTRY_TEXT = """import json, sys
from pathlib import Path
arguments = sys.argv[1:]
folder = Path(__file__).parent
(folder / "calls.json").write_text(json.dumps({"arguments": arguments, "song": Path(arguments[arguments.index("--song") + 1]).read_bytes().decode()}))
if (folder / "fail-run").exists():
    print("RuntimeError: no checkpoint", file=sys.stderr)
    sys.exit(1)
Path(arguments[arguments.index("--output") + 1]).write_bytes(("PART:" + arguments[arguments.index("--stem") + 1]).encode())
"""


class _Seams:
    """The voice split settings, the entry script and the models folder a test replaces, put back by `restore`."""

    def __init__(self,
                 is_set_up: bool = True,
                 has_checkpoint: bool = True) -> None:
        self.saved_settings = config.settings.voice_split
        self.saved_entry = voice_split_service.ENTRY_PATH
        self.saved_models_dir = config.MODELS_DIR
        self.entry_dir = Path(tempfile.mkdtemp())
        (self.entry_dir / "entry.py").write_text(STAND_IN_ENTRY_TEXT, encoding="utf-8")
        config.settings.voice_split = self.saved_settings.model_copy(update={"python": sys.executable if is_set_up else ""})
        voice_split_service.ENTRY_PATH = self.entry_dir / "entry.py"
        config.MODELS_DIR = Path(tempfile.mkdtemp())
        if has_checkpoint:
            (config.MODELS_DIR / "demucs").mkdir()
            (config.MODELS_DIR / "demucs" / voice_split_service.CHECKPOINT_FILE).write_bytes(b"CHECKPOINT")

    def restore(self) -> None:
        config.settings.voice_split = self.saved_settings
        voice_split_service.ENTRY_PATH = self.saved_entry
        config.MODELS_DIR = self.saved_models_dir


def test_a_song_is_split_by_demucs_with_the_checkpoint_of_the_models_folder_and_the_part_comes_back():
    seams = _Seams()
    try:
        voice = voice_split_service.split_voice(song_bytes=b"THE SONG", stem="vocals")
        drums = voice_split_service.split_voice(song_bytes=b"THE SONG", stem="drums")
        call = json.loads((seams.entry_dir / "calls.json").read_text(encoding="utf-8"))
        checkpoint_dir = voice_split_service.find_checkpoint_dir()
    finally:
        seams.restore()
    harness.check("the part asked for comes back as the program wrote it", voice == b"PART:vocals" and drums == b"PART:drums",
                  str((voice, drums)))
    arguments = call["arguments"]
    harness.check("the program was given the models folder's Demucs folder, the checkpoint's signature and the song's bytes",
                  arguments[arguments.index("--checkpoints") + 1] == str(checkpoint_dir) and "--signature" in arguments
                  and arguments[arguments.index("--signature") + 1] == "955717e8" and call["song"] == "THE SONG", str(call))


def test_a_part_demucs_does_not_give_is_a_value_error_and_a_machine_without_demucs_says_which_setting_or_command():
    seams = _Seams(is_set_up=False)
    try:
        try:
            voice_split_service.split_voice(song_bytes=b"S", stem="guitar")
            harness.check("a part that is not one of the four is refused", False, "a part was made")
        except ValueError as refused:
            harness.check("the refusal lists the four parts", "'guitar'" in str(refused) and "vocals" in str(refused), str(refused))
        reason = voice_split_service.find_unavailable_reason()
        try:
            voice_split_service.split_voice(song_bytes=b"S", stem="vocals")
            harness.check("a machine without Demucs raises", False, "a part was made")
        except VoiceNotSplitError as refused:
            harness.check("the refusal is the reason the list gives, naming the setting",
                          str(refused) == reason and "voiceSplit.python" in reason, str(refused))
    finally:
        seams.restore()
    no_checkpoint = _Seams(has_checkpoint=False)
    try:
        try:
            voice_split_service.split_voice(song_bytes=b"S", stem="vocals")
            harness.check("a models folder with no checkpoint raises", False, "a part was made")
        except VoiceNotSplitError as refused:
            harness.check("the refusal names Demucs and the setup command", "htdemucs" in str(refused)
                          and "mvs-sp setup-model-server" in str(refused), str(refused))
    finally:
        no_checkpoint.restore()


def test_a_demucs_that_fails_is_a_voice_not_split_with_its_last_words():
    seams = _Seams()
    (seams.entry_dir / "fail-run").write_text("", encoding="utf-8")
    try:
        try:
            voice_split_service.split_voice(song_bytes=b"S", stem="vocals")
            harness.check("a failed Demucs raises", False, "a part was made")
        except VoiceNotSplitError as refused:
            harness.check("the refusal carries Demucs's last words", "Demucs failed" in str(refused) and "no checkpoint" in str(refused),
                          str(refused))
    finally:
        seams.restore()


def test_demucs_is_an_audio_separation_model_with_one_file_and_no_hugging_face_repository():
    spec = voice_split_service.DEMUCS_MODEL
    harness.check("it is an audio separation model", spec.kind == "audio-separation", str(spec.kind))
    harness.check("its one file comes from Meta's file server into the models folder's demucs folder",
                  spec.helper_file_list == ((voice_split_service.CHECKPOINT_ADDRESS, f"demucs/{voice_split_service.CHECKPOINT_FILE}"),)
                  and spec.repository == "" and voice_split_service.CHECKPOINT_ADDRESS.startswith("https://dl.fbaipublicfiles.com/demucs/"),
                  str(spec.helper_file_list))
