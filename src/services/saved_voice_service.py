"""The sounds a person uploaded to copy a voice from, kept in one local folder so the same sound is never uploaded twice: the
voice `clone:<name>` is the sound saved under `<name>`. The folder is `voices/` of the program (git ignores it) or
`narration.savedVoicesDir`, on the computer that runs the voice server."""

from __future__ import annotations

import re
from pathlib import Path

import config

CLONE_PREFIX = "clone:"                                       # a voice that copies a saved sound: `clone:<name>`
SOUND_SUFFIX_SET = frozenset({".wav", ".mp3", ".ogg", ".flac", ".m4a"})
UNSAFE_NAME_CHARACTERS = re.compile(r"[^A-Za-z0-9_-]+")       # anything else in a name would leave the folder or hide in a path
DEFAULT_SUFFIX = ".wav"


class SavedVoiceError(RuntimeError):
    """A sound could not be saved or found; the message says what is wrong in plain words."""


def find_saved_voices_dir() -> Path:
    """Give me the folder the uploaded sounds are saved in."""

    configured = config.settings.narration.saved_voices_dir

    return Path(configured) if configured else config.PLAYBOOK_ROOT / "voices"


def is_clone_voice(voice: str) -> bool:
    """Is `voice` a copy of a saved sound (`clone:<name>`)?"""

    return voice.startswith(CLONE_PREFIX)


def build_voice_name(text: str) -> str:
    """Give me `text` as a name a saved sound can have: letters, digits, `-` and `_`, the rest written as `-`."""

    return UNSAFE_NAME_CHARACTERS.sub(repl="-", string=text.strip()).strip("-")


def save_voice(name: str,
               file_name: str,
               content: bytes) -> str:
    """Save the sound in `content` (the upload named `file_name`) as the voice `name` and give me the voice `clone:<name>`; a
    sound saved under the same name before is replaced."""

    voice_name = build_voice_name(text=name)
    if not voice_name:
        raise SavedVoiceError("the sound needs a name: letters, digits, - and _")
    if not content:
        raise SavedVoiceError("the sound is empty")
    suffix = Path(file_name).suffix.lower()
    if suffix not in SOUND_SUFFIX_SET:
        suffix = DEFAULT_SUFFIX
    voices_dir = find_saved_voices_dir()
    voices_dir.mkdir(parents=True, exist_ok=True)
    for old_path in voices_dir.glob(f"{voice_name}.*"):
        old_path.unlink()
    (voices_dir / f"{voice_name}{suffix}").write_bytes(content)

    return CLONE_PREFIX + voice_name


def list_saved_voices() -> list[str]:
    """Give me every saved sound as its voice `clone:<name>`, by name."""

    voices_dir = find_saved_voices_dir()
    if not voices_dir.is_dir():
        return []
    name_list = sorted(path.stem for path in voices_dir.iterdir() if path.suffix.lower() in SOUND_SUFFIX_SET)

    return [CLONE_PREFIX + name for name in name_list]


def find_saved_voice_path(voice: str) -> Path:
    """Give me the file of the saved sound the voice `clone:<name>` copies."""

    voice_name = build_voice_name(text=voice.removeprefix(CLONE_PREFIX))
    for path in find_saved_voices_dir().glob(f"{voice_name}.*"):
        if path.suffix.lower() in SOUND_SUFFIX_SET:
            return path

    raise SavedVoiceError(f"no sound is saved as {voice!r}: upload it first; saved: {list_saved_voices()}")
