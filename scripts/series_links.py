"""The links between the videos of one film or series on a YouTube channel.

Each upload of a style of the playbook `film-and-series-character` (Star Trek, Stargate) saves its link in the series' own list,
`internal/works/series-links/<style>.json`, one list for each channel in the order of the uploads. The next upload's description names every video
before it, so a viewer who starts at video ten finds the nine before it. `youtube_upload.py` calls this by itself.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK_FOLDER = ROOT / "internal" / "works" / "series-links"
STYLE_FOLDER = ROOT / "agent-context" / "styles"
SERIES_PLAYBOOK = "film-and-series-character"
HEADING = "EARLIER VIDEOS OF THIS SERIES, FROM THE FIRST ONE"
PLAYLIST_NOTE = "All of them are in the playlist \"{name}\" on this channel."
HEADING_DICT = {"ar": "الفيديوهات السابقة من هذه السلسلة، من الأول",          # a channel's language, when it is not English
                "tr": "BU SERİNİN ÖNCEKİ VİDEOLARI, İLKİNDEN BAŞLAYARAK"}
PLAYLIST_NOTE_DICT = {"ar": "كل الفيديوهات في قائمة التشغيل \"{name}\" على هذه القناة.",
                      "tr": "Hepsi bu kanaldaki \"{name}\" oynatma listesinde."}
LONGEST_BYTES = 4900                                                # YouTube takes 5000 bytes of description
CREDITS_LINE = re.compile(r"^CREDITS\b", re.MULTILINE)


def is_series_style(style: str,
                    style_folder: Path = STYLE_FOLDER) -> bool:
    """Say whether this style belongs to the playbook of films and series, read from the style's own file."""

    style_file = style_folder / f"{style}.md"

    return bool(style) and style_file.is_file() and f"Playbook: `{SERIES_PLAYBOOK}`" in style_file.read_text(encoding="utf-8")


def find_series_playlist(channel: str,
                         style: str,
                         channel_file: Path,
                         style_folder: Path = STYLE_FOLDER) -> str:
    """Give me the name of the series' own playlist on this channel, "" for a video of no series. A series with no playlist is refused."""

    if not is_series_style(style=style, style_folder=style_folder):
        return ""
    name = (json.loads(channel_file.read_text(encoding="utf-8"))[channel].get("series_playlists") or {}).get(style, "")
    if not name:
        raise SystemExit(f"refused: the series {style!r} has no playlist on the channel {channel!r}; name it under `series_playlists` in {channel_file.name}")

    return name


def load_links(channel: str,
               style: str,
               link_folder: Path = LINK_FOLDER) -> list[dict]:
    """Give me the series' videos on this channel, `{"id", "title"}` each, the first upload first."""

    link_file = link_folder / f"{style}.json"

    return json.loads(link_file.read_text(encoding="utf-8")).get(channel, []) if link_file.is_file() else []


def find_style_of_video(video_id: str,
                        link_folder: Path = LINK_FOLDER) -> str:
    """Give me the style of the series whose list holds this video, "" when none does."""

    for link_file in sorted(link_folder.glob("*.json")):
        if any(link["id"] == video_id for link_list in json.loads(link_file.read_text(encoding="utf-8")).values() for link in link_list):
            return link_file.stem

    return ""


def save_link(channel: str,
              style: str,
              video_id: str,
              title: str,
              link_folder: Path = LINK_FOLDER) -> Path:
    """Add an uploaded video at the end of its series' list and give me the list's file. A video that is there already gets the new title."""

    link_file = link_folder / f"{style}.json"
    channel_dict = json.loads(link_file.read_text(encoding="utf-8")) if link_file.is_file() else {}
    link_list = channel_dict.setdefault(channel, [])
    known = next((link for link in link_list if link["id"] == video_id), None)
    if known is None:
        link_list.append({"id": video_id, "title": title})
    else:
        known["title"] = title
    link_folder.mkdir(parents=True, exist_ok=True)
    link_file.write_text(json.dumps(channel_dict, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return link_file


def add_earlier_links(description: str,
                      link_list: list[dict],
                      playlist_name: str,
                      video_id: str = "",
                      language: str = "") -> str:
    """Give me the description with the links of the series' earlier videos before its credits, their heading in the channel's `language`.
    `video_id` is a video that is up already: only those before it are named. Where all of them do not fit, the first and the newest ones
    stay and a line sends the viewer to the playlist."""

    heading = HEADING_DICT.get(language, HEADING)
    playlist_note = PLAYLIST_NOTE_DICT.get(language, PLAYLIST_NOTE)
    id_list = [link["id"] for link in link_list]
    earlier_list = link_list[:id_list.index(video_id)] if video_id in id_list else link_list
    if not earlier_list or heading in description:
        return description

    credits_at = CREDITS_LINE.search(description)
    place = credits_at.start() if credits_at else len(description)
    before, after = description[:place].rstrip(), description[place:]
    row_list = [f"{number}. {link['title']}\nhttps://www.youtube.com/watch?v={link['id']}" for number, link in enumerate(earlier_list, start=1)]
    note = ""
    while True:
        block = "\n".join([heading, *row_list]) + note
        full_text = f"{before}\n\n{block}\n\n{after}".rstrip() + "\n"
        if len(full_text.encode("utf-8")) <= LONGEST_BYTES or len(row_list) <= 1:
            return full_text
        note = f"\n{playlist_note.format(name=playlist_name)}"
        row_list.pop(1)
