"""The design playbook's rows get the links of a song's videos once both are uploaded, and no other row changes."""

import sys
from pathlib import Path

from support import harness

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "song-videos"))

import fill_design_links  # noqa: E402  (the scripts folder is on the search path only now)


def _build_entry(title: str,
                 shape: str,
                 link: str,
                 channel: str = "media-vibe-studios") -> dict:
    """Give me an entry as the upload calendar writes it."""

    return {"platform": "youtube", "channel": channel, "title": title, "state": "scheduled", "shape": shape, "link": link}


def test_a_song_with_both_videos_gets_its_links_whatever_its_title_ends_on():
    link_dict = fill_design_links.list_links(entry_list=[_build_entry(title="Bad Day, Good Legs - PJ ABSI | Focus Music", shape="long", link="L"),
                                                         _build_entry(title="Bad Day, Good Legs - PJ ABSI", shape="short", link="S")])
    line = fill_design_links.fill_line(line="| Bad Day Good Legs | long video 1920 x 1080 and a Short 1080 x 1920 | in work |", link_dict=link_dict)
    index_line = fill_design_links.fill_line(line="| [Up the car park](a.md) | He runs | Bad Day Good Legs, in work |", link_dict=link_dict)
    harness.check("the row holds both links", line == "| Bad Day Good Legs | long video 1920 x 1080 and a Short 1080 x 1920 | [long video](L), [Short](S) |", line)
    harness.check("the index says in work no more", index_line == "| [Up the car park](a.md) | He runs | Bad Day Good Legs |", index_line)


def test_a_song_whose_short_is_missing_or_on_another_channel_stays_in_work():
    link_dict = fill_design_links.list_links(entry_list=[_build_entry(title="Last Lap - PJ ABSI", shape="long", link="L"),
                                                         _build_entry(title="Last Lap - PJ ABSI", shape="short", link="S", channel="pj-absi")])
    old_line = "| Last Lap | 2:54, 1920 x 1080, and a Short 1080 x 1920 | in work |"
    line = fill_design_links.fill_line(line=old_line, link_dict=link_dict)
    harness.check("the row stays as it is", line == old_line, line)
