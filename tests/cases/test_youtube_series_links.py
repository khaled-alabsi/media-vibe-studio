"""A film's or series' videos on YouTube name each other: each upload saves its link, and the next one's description links every video before it."""

import importlib.util
import json
import tempfile
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "series_links.py"
REAL_CHANNEL_FILE = Path(__file__).resolve().parents[2] / "agent-context" / "youtube" / "channels.json"
TEXT = "What makes this captain stay?\n\nCREDITS\nNarrator voice: a voice\n"
PLAYLIST = "Space Show shorts"

_spec = importlib.util.spec_from_file_location("series_links_under_test", SCRIPT_PATH)
series_links = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(series_links)


def _make_links(count: int) -> list[dict]:
    return [{"id": f"video{number:03d}xyz", "title": f"The captain, part {number}"} for number in range(1, count + 1)]


def test_the_first_video_links_none_and_the_third_links_the_two_before_it():
    folder = Path(tempfile.mkdtemp())
    harness.check("the first one's text stays as it is", series_links.add_earlier_links(description=TEXT, link_list=[], playlist_name=PLAYLIST) == TEXT)
    for link in _make_links(2):
        series_links.save_link(channel="mine", style="space-show", video_id=link["id"], title=link["title"], link_folder=folder)
    link_list = series_links.load_links(channel="mine", style="space-show", link_folder=folder)
    text = series_links.add_earlier_links(description=TEXT, link_list=link_list, playlist_name=PLAYLIST)
    harness.check("the third one links both, the first upload first",
                  -1 < text.find("watch?v=video001xyz") < text.find("watch?v=video002xyz") < text.find("CREDITS"), text)
    harness.check("the credits stay whole", text.rstrip().endswith("Narrator voice: a voice"), text)
    harness.check("another channel has links of its own", series_links.load_links(channel="other", style="space-show", link_folder=folder) == [])


def test_a_video_saved_twice_stands_once():
    folder = Path(tempfile.mkdtemp())
    for title in ("First title", "Second title"):
        series_links.save_link(channel="mine", style="space-show", video_id="abc", title=title, link_folder=folder)
    harness.check("one row, with the new title", series_links.load_links(channel="mine", style="space-show", link_folder=folder) == [{"id": "abc", "title": "Second title"}])


def test_a_new_text_for_a_video_links_only_those_before_it():
    text = series_links.add_earlier_links(description=TEXT, link_list=_make_links(4), playlist_name=PLAYLIST, video_id="video003xyz")
    harness.check("the two before it, not itself and not the next one", [f"video00{number}xyz" in text for number in (1, 2, 3, 4)] == [True, True, False, False], text)


def test_a_long_series_keeps_its_first_and_newest_links_and_names_the_playlist():
    text = series_links.add_earlier_links(description=TEXT, link_list=_make_links(200), playlist_name=PLAYLIST)
    harness.check("YouTube takes the text", len(text.encode("utf-8")) <= 5000, str(len(text)))
    harness.check("the first and the newest stay", "video001xyz" in text and "video200xyz" in text, text[-600:])
    harness.check("the viewer is sent to the playlist", PLAYLIST in text, text[-600:])


def test_a_series_with_no_playlist_is_refused_and_other_styles_have_none():
    folder = Path(tempfile.mkdtemp())
    (folder / "space-show.md").write_text("Playbook: `film-and-series-character` (a file).", encoding="utf-8")
    (folder / "quotation.md").write_text("Playbook: `who-is` (a file).", encoding="utf-8")
    channel_file = folder / "channels.json"
    channel_file.write_text(json.dumps({"mine": {"series_playlists": {"space-show": PLAYLIST}}, "bare": {}}), encoding="utf-8")
    harness.check("the series' own playlist", series_links.find_series_playlist(channel="mine", style="space-show", channel_file=channel_file, style_folder=folder) == PLAYLIST)
    harness.check("no series, no such playlist", series_links.find_series_playlist(channel="mine", style="quotation", channel_file=channel_file, style_folder=folder) == "")
    try:
        series_links.find_series_playlist(channel="bare", style="space-show", channel_file=channel_file, style_folder=folder)
        words = ""
    except SystemExit as refusal:
        words = str(refusal)
    harness.check("a series with no playlist is refused by name", "space-show" in words and "series_playlists" in words, words)


def test_an_arabic_series_video_names_the_earlier_ones_in_arabic():
    text = series_links.add_earlier_links(description=TEXT, link_list=_make_links(200), playlist_name="قائمة", language="ar")
    harness.check("the heading is Arabic", "الفيديوهات السابقة من هذه السلسلة" in text and series_links.HEADING not in text, text[:600])
    harness.check("the playlist line is Arabic", "قائمة التشغيل \"قائمة\"" in text, text[-900:])
    harness.check("a second pass adds nothing",
                  series_links.add_earlier_links(description=text, link_list=_make_links(200), playlist_name="قائمة", language="ar") == text)


def test_a_turkish_series_video_names_the_earlier_ones_in_turkish():
    text = series_links.add_earlier_links(description=TEXT, link_list=_make_links(200), playlist_name="kısa videolar", language="tr")
    harness.check("the heading is Turkish", "BU SERİNİN ÖNCEKİ VİDEOLARI" in text and series_links.HEADING not in text, text[:600])
    harness.check("the playlist line is Turkish", "\"kısa videolar\" oynatma listesinde" in text, text[-900:])


def test_star_trek_and_stargate_have_a_playlist_on_all_three_channels():
    # the owner: "I need this video to be uploaded in the [MVS] channel, in the Atlas of Everything channel, and in the Arabic channel".
    accepted_list = json.loads(REAL_CHANNEL_FILE.read_text(encoding="utf-8"))["arabic-atlas"]["styles"]
    harness.check("the Arabic channel takes both series", {"star-trek", "stargate"} <= set(accepted_list), str(accepted_list))
    for channel in ("media-vibe-studios", "culture-media-studios", "arabic-atlas"):
        for style in ("star-trek", "stargate"):
            harness.check(f"{style} on {channel}", bool(series_links.find_series_playlist(channel=channel, style=style, channel_file=REAL_CHANNEL_FILE)))
