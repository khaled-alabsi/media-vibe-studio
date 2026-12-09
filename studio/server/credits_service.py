"""The credits of a project's video, for its YouTube description: each photo the scenes show with its credit, and the
narrator voice's engine, maker, licence and voice name (`internal/_usecases/licence-credit.md`)."""

from __future__ import annotations

VOICE_ENGINE_CREDITS = {                                  # the engine named before a voice's `:`; a voice with none is Kokoro's
    "velvet": "VelvetVoice by Yatharth Sharma (CC BY 4.0)",
    "kokoro": "Kokoro by hexgrad (Apache 2.0)",
}
KOKORO_ENGINE = "kokoro"


def _build_voice_line(voice: str) -> str:
    """Give me the `Narrator voice:` line for the project's voice (`velvet:jane`, `bf_isabella`)."""

    engine, _, voice_name = voice.rpartition(":")
    engine = engine or KOKORO_ENGINE
    if engine not in VOICE_ENGINE_CREDITS:
        return f"- Narrator voice: {voice} (no credit known for this voice engine: write its maker and licence here)"

    return f"- Narrator voice: {VOICE_ENGINE_CREDITS[engine]}, voice \"{voice_name.capitalize()}\"."


def build_credits(project: dict) -> dict:
    """Give me the credits text for the video's description, and the names of the photos the scenes show that have no
    credit yet."""

    shown_file_set = {file for scene in project.get("scenes") or [] for file in scene.get("pictures") or []}
    photo_line_list = []
    missing_list = []
    for picture in project.get("pictures") or []:
        if picture.get("file") not in shown_file_set:
            continue
        if str(picture.get("credit") or "").strip():
            photo_line_list.append(f"- {picture['credit'].strip()}")
        else:
            missing_list.append(str(picture.get("prompt") or picture.get("file")))
    voice_line = _build_voice_line(voice=str(project.get("voice") or KOKORO_ENGINE + ":"))
    part_list = []
    if photo_line_list:
        part_list.append("PHOTOS\n" + "\n".join(photo_line_list) + "\nCC BY-SA photos are shared under the same licence; cropped photos are changed.")
    part_list.append("OTHER CREDITS\n" + voice_line)

    return {"text": "\n\n".join(part_list), "missing": missing_list}
