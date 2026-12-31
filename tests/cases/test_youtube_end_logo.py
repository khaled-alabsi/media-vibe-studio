"""A channel that ends its videos with a logo refuses one without it, except a style the channel names: the logo's sound would wake a sleeper."""

import importlib.util
import json
import tempfile
from pathlib import Path

from support import harness

UPLOAD_SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "youtube_upload.py"


def _read_refusal(style: str,
                  end_logo: str = "",
                  channel_file: Path | None = None,
                  channel: str = "arabic-atlas",
                  language: str = "ar",
                  is_asked_for: bool = True) -> str:
    """Give me the refusal of a video, an Arabic one the owner asked for by default, or nothing when the channel takes it."""

    spec = importlib.util.spec_from_file_location("youtube_upload_end_logo_under_test", UPLOAD_SCRIPT)
    upload = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(upload)
    try:
        upload.require_channel_accepts(channel=channel,
                                       language=language,
                                       style=style,
                                       end_logo=end_logo,
                                       is_asked_for=is_asked_for,
                                       channel_file=channel_file or upload.CHANNEL_LIST_FILE)
    except SystemExit as refusal:
        return str(refusal)

    return ""


def test_a_sleep_video_goes_without_the_end_logo_and_every_other_needs_it():
    harness.check("a sleep video is taken with no end logo", _read_refusal(style="sleep-loop") == "", _read_refusal(style="sleep-loop"))
    harness.check("a quotation with no end logo is refused", "end logo" in _read_refusal(style="quotation"), _read_refusal(style="quotation"))
    harness.check("a quotation with its end logo is taken", _read_refusal(style="quotation", end_logo="yes") == "", "")


def test_every_quotation_goes_to_the_arabic_and_the_turkish_channel_in_their_language():
    arabic = _read_refusal(style="quotation", end_logo="yes", is_asked_for=False)
    turkish = _read_refusal(style="quotation", channel="media-vibe-studios-tr", language="tr", is_asked_for=False)
    english = _read_refusal(style="quotation", channel="media-vibe-studios-tr", language="en", is_asked_for=False)
    actor = _read_refusal(style="who-is-actor", end_logo="yes", is_asked_for=False)

    harness.check("an Arabic quotation is taken without being asked for", arabic == "", arabic)
    harness.check("a Turkish quotation is taken without an end logo", turkish == "", turkish)
    harness.check("an English quotation is refused on the Turkish channel", english != "", "it was taken")
    harness.check("an actor video still needs the owner's request", actor != "", "it was taken")


def test_a_channel_that_names_no_style_wants_the_logo_on_every_video():
    channel_file = Path(tempfile.mkdtemp()) / "channels.json"
    logo = {"wide": "wide.mp4", "short": "short.mp4", "tool": "tool.py"}
    channel_file.write_text(json.dumps({"arabic-atlas": {"language": "ar", "styles": None, "end_logo": logo}}), encoding="utf-8")

    refusal = _read_refusal(style="sleep-loop", channel_file=channel_file)

    harness.check("a sleep video is refused there", "end logo" in refusal, refusal)
