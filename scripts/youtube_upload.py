"""Uploads a video to the owner's YouTube channel.

First run (once): .venv/Scripts/python scripts/youtube_upload.py login
  Opens Google's own page in the browser; the owner signs in and allows the upload. The refresh token is saved
  in temp/youtube/youtube-token.json, which git ignores, so it is never pushed.
Another channel: set YT_CHANNEL=<name> for `login` and for every later command of that channel; its token is
  temp/youtube/youtube-token-<name>.json (docs/youtube-token.md).
Upload: .venv/Scripts/python scripts/youtube_upload.py upload <video.mp4> "<title>" <description text or a .txt file> [public|unlisted|private] [publish time, UTC, 2026-12-07T17:00:00Z]
  A video on another machine is given as <ssh host>:<path> and read over SSH, with no copy on this disk (scripts/remote_file.py).
Thumbnail: .venv/Scripts/python scripts/youtube_upload.py thumbnail <video id> <image.png or .jpg>
  A picture over YouTube's 2 MB goes up as a JPG copy of the same width and height; the file stays as it is.
Playlist: .venv/Scripts/python scripts/youtube_upload.py playlist <video id> "<playlist name>" ["<its description>"]
  Puts the video into the channel's playlist of that name, and makes the playlist, public, when the channel has none.
  Give a video id that begins with "-" as it is, with no "--" before it: each word after the command counts by its place.
Edit:   .venv/Scripts/python scripts/youtube_upload.py update<video id> "<title>" <description text or a .txt file>
Privacy: .venv/Scripts/python scripts/youtube_upload.py privacy <video id> public|unlisted|private [publish time, UTC]
  With a publish time the video stays private and YouTube makes it public then: it moves a scheduled video to another day.
Sound test: .venv/Scripts/python scripts/youtube_upload.py test-sound <song.mp3>
  Puts the song alone on the channel as a private black video, before any video is made with it; `blocked` then says
  whether a company claims it.
Blocked: .venv/Scripts/python scripts/youtube_upload.py blocked <video id> [<video id> ...]
  Says for each video whether YouTube blocks it, in how many countries, most often for a song a company claims.
Archive: .venv/Scripts/python scripts/youtube_upload.py archive <video id> <video.mp4>
  Every upload also copies the video, with a metadata.json (id, link, title, description, tags, privacy, publish
  time), to the owner's video drive, plugged in or mounted over the network, one folder named <date>-<title words>-<id>
  (scripts/video_drive_copy.py); `archive` does the same for a video already on YouTube. With no drive there it prints a
  WARNING, and the video must stay on this machine until `archive` has stored it.
An upload goes only to a channel in agent-context/youtube/channels.json and is refused when the video's language
  (YT_LANGUAGE, "ar") or style (YT_STYLE, "who-is-place") is not one that channel takes: arabic-atlas takes only
  Arabic videos of the styles who-is-place, who-is-place_long_15, quotation, star-trek and stargate, each ending with the channel's end logo
  (YT_END_LOGO="yes" says it was added). A video of another style goes there when the owner asked for that very video
  (YT_ASKED_FOR="yes"), and is Arabic with the end logo too.
A Short goes into the playlist its channel keeps for its style (`shorts_playlists` in the same file: "Actor shorts" for
  who-is-actor) right after the upload, and is refused when YT_STYLE is missing. A style with no playlist goes into none.
A video about a film or a series (a style of the playbook film-and-series-character) goes into that series' own playlist
  (`series_playlists`), its description links every earlier video of the series on that channel, and its own link is saved
  for the next one (scripts/series_links.py).
An upload takes the video's tags from YT_TAGS ("word, word", or two, speed or old for the lists in
scripts/youtube_description.py) and is refused when YT_TAGS is missing or empty.
An upload and an update tell YouTube the language of the text and the sound: YT_LANGUAGE, else the channel's own language, else
  the one the video has already.
The description file comes from scripts/youtube_description.py. A video goes up private until the owner says public.
A song on another channel than the music channel gets that channel's `advertising_line` (channels.json) as its text's first line.
A song (YT_STYLE=song) is refused when the channel already has it in the same shape, public or planned.
An 8K video is refused when its title or its tags do not say 8K ("Endless Door - PJ ABSI (8K)").
A sport film, a song's video of generated pictures that look like photos, goes up with YouTube's label for AI-generated content on
  every channel: it is known by the picture's name in its file name ("<song>-nightsprint-tall-mvs.mp4").
  `youtube_upload.py is-sport-film <file name>` says yes or no, for the script that posts on TikTok.
A video made for children is declared as one with YT_MADE_FOR_KIDS="yes".
An upload or an update is refused when its credits hold a name of agent-context/youtube/never-credited.json.
A list of chapters is refused when YouTube would not show it: not from 0:00 on, a chapter under 10 seconds, fewer than three.
An upload or an update is refused when its title or description holds "#Shorts" or its tags hold "Shorts". The owner:
"when we want to publish a video we add tags. But one of the tags is short, which I find is stupid. Because if we're
publishing the video as a short, why we need to tag it as a short? It takes a place." YouTube makes a tall video under
3 minutes a Short by itself.

The OAuth client file (downloaded from the Google Cloud console) is read from temp/youtube/client_secret.json.
"""

import io
import json
import mimetypes
import random
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import Resource, build
from googleapiclient.errors import HttpError
from googleapiclient.http import HttpRequest, MediaFileUpload, MediaIoBaseUpload
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import os  # noqa: E402

import remote_file  # noqa: E402
import series_links  # noqa: E402
import video_drive_copy  # noqa: E402
from youtube_description import SPEED_TAGS, TAGS as OLD_TAGS, TWO_TAGS  # noqa: E402
from utils import ffmpeg_path_utils  # noqa: E402

# YT_TAGS=two: the two-local-models video's search words; YT_TAGS=speed: the speed research video's;
# YT_TAGS="word, word": the video's own search words, for a video of another subject.
# The owner: "Make the upload script reject upload without tags, for short or long video or any video."
# An upload with no YT_TAGS is refused, never sent with another video's words.
_CHOSEN = os.environ.get("YT_TAGS", "")
TAGS = ({"two": TWO_TAGS, "speed": SPEED_TAGS, "old": OLD_TAGS}.get(_CHOSEN)
        or [word.strip() for word in _CHOSEN.split(",") if word.strip()])
ARCHIVE_WORDS_MAX = 80                                  # so much of a title goes into its folder's name on the video drive

SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube"]  # the second one lets a video's title and description be edited
CLIENT_FILE = Path(__file__).resolve().parent.parent / "temp" / "youtube" / "client_secret.json"
CHANNEL = os.environ.get("YT_CHANNEL", "")                          # which channel's token; empty means the first one
TOKEN_NAME = f"youtube-token-{CHANNEL}.json" if CHANNEL else "youtube-token.json"
TOKEN_FILE = Path(__file__).resolve().parent.parent / "temp" / "youtube" / TOKEN_NAME  # temp/ is git-ignored: never pushed

# The channels the owner uploads to, each with the language and the styles it takes (agent-context/youtube/channels.json).
CHANNEL_LIST_FILE = Path(__file__).resolve().parent.parent / "agent-context" / "youtube" / "channels.json"
FIRST_CHANNEL_NAME = "media-vibe-studios"                           # the channel an upload with no YT_CHANNEL goes to
VIDEO_LANGUAGE = os.environ.get("YT_LANGUAGE", "")                  # the language the video is spoken in, "ar" or "en"
VIDEO_STYLE = os.environ.get("YT_STYLE", "")                        # the video's style, as its project names it in videoStyle
VIDEO_LOCATION = os.environ.get("YT_LOCATION", "")                  # the place the video is tagged with; empty means one of the channel's `video_locations`, picked at random
VIDEO_END_LOGO = os.environ.get("YT_END_LOGO", "")                 # "yes" once the channel's end logo was added to the video
IS_ASKED_FOR = os.environ.get("YT_ASKED_FOR", "") == "yes"          # the owner asked for this very video on a channel that does not take its style by itself
IS_MADE_FOR_KIDS = os.environ.get("YT_MADE_FOR_KIDS", "") == "yes"  # the video is made for children, which YouTube asks every uploader to say
SPORT_FILM_FOLDER = Path(__file__).resolve().parent.parent / "internal/works/song-visualizer"  # its folders sport-style and sport-giant hold the picture lists of the sport films


def login() -> None:
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_FILE), SCOPES)
    credentials = flow.run_local_server(port=0, open_browser=False)  # prints the Google address to open
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")
    print(f"saved {TOKEN_FILE}")


def read_credentials() -> Credentials:
    credentials = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if not credentials.valid:
        credentials.refresh(Request())
        TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")

    return credentials


# the disclaimer a description with none of its own gets: one that fits every video, or the file YT_DISCLAIMER names
# (`agent-context/youtube/blender-animation-disclaimer.txt` for a Blender animation sent on Telegram)
DEFAULT_DISCLAIMER = Path(__file__).resolve().parent.parent / "agent-context" / "youtube" / "default-disclaimer.txt"


def read_description(text: str) -> str:
    """The description to send. Every video carries a disclaimer (the owner's rule): one that has none yet gets the
    file YT_DISCLAIMER names, or the default one, added at its end; the benchmark videos' descriptions end with their
    own."""

    path = Path(text)
    if path.suffix == ".txt":
        if not path.exists():                                 # a mistyped file name is never sent to the channel as the description
            raise FileNotFoundError(f"the description file {path} does not exist")
        text = path.read_text(encoding="utf-8")
    if "DISCLAIMER" not in text:
        disclaimer = Path(os.environ.get("YT_DISCLAIMER", DEFAULT_DISCLAIMER))
        text = f"{text.rstrip()}\n\n{disclaimer.read_text(encoding='utf-8').strip()}"

    return text


NEVER_CREDITED_FILE = Path(__file__).resolve().parent.parent / "agent-context" / "youtube" / "never-credited.json"  # the names no credits hold; tiktok_post.mjs reads it too
CREDITS_HEADING_PATTERN = re.compile(r"^credits\b", re.IGNORECASE | re.MULTILINE)                                     # the line the credits begin at


def require_no_unwanted_credit(text: str) -> None:
    """Refuse a text whose credits hold a name of `never-credited.json`; one with no CREDITS heading is read whole."""

    heading = CREDITS_HEADING_PATTERN.search(text)
    credit_text = text[heading.start():] if heading else text
    name_list = json.loads(NEVER_CREDITED_FILE.read_text(encoding="utf-8"))["names"]
    found_list = [name for name in name_list if name.lower() in credit_text.lower()]
    if found_list:
        raise SystemExit(f"refused: the credits name {', '.join(found_list)}, which stands in no credits ({NEVER_CREDITED_FILE.name}). "
                         'Write "an AI picture model" or "an AI video model" instead, with no maker, licence or "Powered by" line, '
                         "and leave a line on the cut-out of a background out.")


CHECK_LIST = """Before it goes out, read the title and the whole description above and check:
1. CREDITS names every voice, music, font, picture and film the video uses, each with its licence, and no name of never-credited.json.
2. The disclaimer is written for this kind of video (a test, a game, an animation), not for another one.
3. Nothing legal is missing: a licence that asks for credit, a name or a brand that needs its owner named.
Then run the same command again with YT_CHECKED=yes in front of it."""


DESCRIPTION_MAX_CHARS = 5000                                       # YouTube's limit for a video's description
TITLE_MAX_CHARS = 100                                              # YouTube's limit for a video's title
SHORTS_HASHTAG_PATTERN = re.compile(r"#shorts?\b", re.IGNORECASE)  # "#Shorts" or "#short" in a title or a description, any capitals
SHORTS_TAG_WORD_LIST = ["short", "shorts"]                         # a tag that says only this, with or without "#", in any capitals


def require_no_shorts_label(title: str,
                            description: str,
                            tag_list: list[str]) -> None:
    """Refuse a title or a description with "#Shorts" in it, and a tag list with the tag "Shorts" in it."""

    place_list = []
    if SHORTS_HASHTAG_PATTERN.search(title):
        place_list.append("the title")
    if SHORTS_HASHTAG_PATTERN.search(description):
        place_list.append("the description")
    clean_tag_list = [tag.strip().lstrip("#").lower() for tag in tag_list]
    if any(tag in SHORTS_TAG_WORD_LIST for tag in clean_tag_list):
        place_list.append("the tags")
    if place_list:
        raise SystemExit(f'refused: "Shorts" is in {" and ".join(place_list)}. YouTube makes a tall video under '
                         "3 minutes a Short by itself, so the label only takes space; take it out.")


SHORT_MAX_SECONDS = 180.0                                          # YouTube makes a tall video a Short only under 3 minutes


def _read_video_shape(video: Path | remote_file.RemoteFile) -> tuple[int, int, float]:
    """Give me the video's width, height and length in seconds."""

    arguments = ["-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
                 "-of", "csv=p=0:s=,"]
    command = ["ffprobe", *arguments, str(video)]
    if isinstance(video, remote_file.RemoteFile):
        command = video.build_ffprobe_command(arguments=arguments)
    output = subprocess.run(command, capture_output=True, text=True, check=True).stdout.split()
    width, height = (int(value) for value in output[0].split(",")[:2])

    return width, height, float(output[-1].split(",")[-1])


def require_short_length(width: int,
                         height: int,
                         seconds: float) -> None:
    """Refuse a tall video of 3 minutes or more: YouTube puts it up as a normal video, not a Short. The owner, after a
    Short went up at 182 s: "Useless shit. So how the fuck should I test it"."""

    if height > width and seconds >= SHORT_MAX_SECONDS:
        raise SystemExit(f"refused: the tall video lasts {seconds:.1f} s; YouTube makes it a Short only under "
                         f"{SHORT_MAX_SECONDS:.0f} s, so it would go up as a normal video. Make it shorter.")


FULL_8K_WIDTH = 7680                                               # a wide 8K video; YouTube offers a smaller one in no 8K
LABEL_8K_PATTERN = re.compile(r"\b8k\b", re.IGNORECASE)            # "8K" as a word of its own, in a title or a tag


def require_8k_label(width: int,
                     height: int,
                     title: str,
                     tag_list: list[str]) -> None:
    """Refuse an 8K video whose title or tags do not say 8K, and a smaller one whose title or tags do. The owner: "When you
    upload an 8K video, please add it also as a tag and in the title. Some people are searching [especially] for 8K video"."""

    is_in_title = bool(LABEL_8K_PATTERN.search(title))
    is_in_tags = any(LABEL_8K_PATTERN.search(tag) for tag in tag_list)
    if max(width, height) >= FULL_8K_WIDTH and not (is_in_title and is_in_tags):
        raise SystemExit(f'refused: the video is 8K ({width} x {height}). End its title on "(8K)" and add the tag 8K, so that '
                         "people who search for 8K videos find it.")
    if max(width, height) < FULL_8K_WIDTH and (is_in_title or is_in_tags):
        raise SystemExit(f"refused: the title or a tag says 8K, and the video is {width} x {height}. Take 8K out, or upload the 8K file.")


CHAPTER_PATTERN = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d\d)\s", re.MULTILINE)   # a line that opens on a time, "1:04 The storm"
CHAPTER_MIN_SECONDS = 10                                                        # YouTube's shortest chapter
CHAPTER_MIN_COUNT = 3                                                           # YouTube's fewest chapters


def require_chapters_youtube_shows(description: str) -> None:
    """Refuse a list of times YouTube would show as no chapters at all: one that does not start at 0:00, has a step
    under 10 seconds or fewer than three times."""

    start_list = [int(hours or 0) * 3600 + int(minutes) * 60 + int(seconds)
                  for hours, minutes, seconds in CHAPTER_PATTERN.findall(description)]
    if not start_list:
        return
    if start_list[0] != 0:
        raise SystemExit("refused: the first chapter does not start at 0:00, so YouTube shows no chapters. Begin the list at 0:00.")
    if len(start_list) < CHAPTER_MIN_COUNT:
        raise SystemExit(f"refused: the description lists {len(start_list)} times; YouTube shows chapters only from {CHAPTER_MIN_COUNT} on.")
    for start, following in zip(start_list, start_list[1:]):
        if following - start < CHAPTER_MIN_SECONDS:
            raise SystemExit(f"refused: the chapter at {start // 60}:{start % 60:02d} lasts {following - start} seconds; YouTube shows no "
                             f"chapters when one lasts under {CHAPTER_MIN_SECONDS} seconds. Join it with the next one.")


def _require_checked_description(title: str,
                                 description: str) -> None:
    """The owner's rule: nothing goes up before its description, disclaimer and legal lines were read. Without
    YT_CHECKED=yes, print what would go out and the check list, and stop."""

    if len(title) > TITLE_MAX_CHARS:                        # YouTube answers only "invalid or empty video title", after the upload
        raise SystemExit(f"refused: the title is {len(title)} characters; YouTube takes at most {TITLE_MAX_CHARS}. "
                         "Shorten it, and send the owner the new title before the upload.")
    if len(description) > DESCRIPTION_MAX_CHARS:            # YouTube answers only "invalid video description", after the upload
        raise SystemExit(f"refused: the description, disclaimer included, is {len(description)} characters; YouTube "
                         f"takes at most {DESCRIPTION_MAX_CHARS}. Shorten it (credits by file name, not by full link).")
    require_chapters_youtube_shows(description=description)
    require_no_unwanted_credit(text=description)
    if os.environ.get("YT_CHECKED") != "yes":
        raise SystemExit(f"TITLE\n{title}\n\nDESCRIPTION\n{description}\n\n{CHECK_LIST}")


def add_advertising_line(channel: str,
                         style: str,
                         description: str,
                         description_before: str = "",
                         channel_file: Path = CHANNEL_LIST_FILE) -> str:
    """Give me the description opened with the `advertising_line` of each other channel that takes this style. A new text for
    a video whose text had the line (`description_before`) keeps it, whatever the style."""

    channel_dict = json.loads(channel_file.read_text(encoding="utf-8"))
    for other_channel, setting_dict in channel_dict.items():
        line = setting_dict.get("advertising_line")
        if other_channel == channel or not line or line in description:
            continue
        if style in (setting_dict.get("styles") or []) or line in description_before:
            description = f"{line}\n\n{description}"

    return description


def add_series_links(channel: str,
                     style: str,
                     description: str,
                     video_id: str = "") -> str:
    """Give me the description with the links of the earlier videos of its film or series on this channel; any other video's stays as it is."""

    playlist_name = series_links.find_series_playlist(channel=channel, style=style, channel_file=CHANNEL_LIST_FILE)
    if not playlist_name:
        return description

    channel_language = json.loads(CHANNEL_LIST_FILE.read_text(encoding="utf-8"))[channel]["language"] or ""

    return series_links.add_earlier_links(description=description,
                                          link_list=series_links.load_links(channel=channel, style=style),
                                          playlist_name=playlist_name,
                                          video_id=video_id,
                                          language=channel_language)


def build_language_fields(channel: str,
                          requested: str,
                          current: dict,
                          channel_file: Path = CHANNEL_LIST_FILE) -> dict:
    """Give me the fields that tell YouTube the language of a video's text and of its sound: `requested` (YT_LANGUAGE) when
    given, else the one language the channel takes, else what the video has in `current`, its snippet on YouTube. A language
    nobody knows is left out."""

    channel_language = json.loads(channel_file.read_text(encoding="utf-8")).get(channel, {}).get("language")
    known_language = requested or channel_language
    language_dict = {field: known_language or current.get(field) for field in ("defaultLanguage", "defaultAudioLanguage")}

    return {field: language for field, language in language_dict.items() if language}


def update(video_id: str, title: str, description: str) -> None:
    youtube = build("youtube", "v3", credentials=read_credentials())
    current = youtube.videos().list(part="snippet", id=video_id).execute()["items"][0]["snippet"]
    # the video's own tags are kept unless YT_TAGS names new ones: the default list belongs to an older video
    tags = TAGS if os.environ.get("YT_TAGS") else current.get("tags", [])
    full_description = add_advertising_line(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                            style=VIDEO_STYLE,
                                            description=read_description(description),
                                            description_before=current["description"])
    full_description = add_series_links(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                        style=VIDEO_STYLE or series_links.find_style_of_video(video_id=video_id),
                                        description=full_description,
                                        video_id=video_id)
    require_no_shorts_label(title=title,
                            description=full_description,
                            tag_list=tags)
    _require_checked_description(title=title,
                                 description=full_description)
    # a change that names no language makes YouTube call the sound English, also of an Arabic video
    language_dict = build_language_fields(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                          requested=VIDEO_LANGUAGE,
                                          current=current,
                                          channel_file=CHANNEL_LIST_FILE)
    snippet = {"title": title, "description": full_description, "categoryId": current["categoryId"], "tags": tags, **language_dict}
    youtube.videos().update(part="snippet", body={"id": video_id, "snippet": snippet}).execute()
    print(f"updated https://www.youtube.com/watch?v={video_id}")


def build_archive_folder_name(video_id: str,
                              title: str,
                              published_at: str) -> str:
    """Give me the video's own folder on the video drive: its upload day, its title's words and its YouTube id,
    since the same film can go up on two channels under one title."""

    words = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:ARCHIVE_WORDS_MAX].strip("-")

    return "-".join(part for part in (published_at[:10], words, video_id) if part)


def archive(video_id: str, video: Path | remote_file.RemoteFile) -> None:
    """Copy the video and its metadata (read back from YouTube) to the owner's video drive, one folder per video."""

    youtube = build("youtube", "v3", credentials=read_credentials())
    item = youtube.videos().list(part="snippet,status", id=video_id).execute()["items"][0]
    snippet, status = item["snippet"], item["status"]
    folder_name = build_archive_folder_name(video_id=video_id,
                                            title=snippet["title"],
                                            published_at=snippet["publishedAt"])
    metadata = {"youtube_id": video_id, "link": f"https://www.youtube.com/watch?v={video_id}",
                "title": snippet["title"], "description": snippet["description"], "tags": snippet.get("tags", []),
                "privacy": status["privacyStatus"], "publish_at": status.get("publishAt"),
                "uploaded_at": snippet["publishedAt"], "video_file": video.name}
    with tempfile.TemporaryDirectory() as scratch:
        metadata_file = Path(scratch) / "metadata.json"
        metadata_file.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")
        folder = video_drive_copy.store_files(folder_name=f"uploaded/{folder_name}",
                                              file_dict={video.name: video, "metadata.json": metadata_file},
                                              replaceable_name_set=frozenset({"metadata.json"}))   # its publish time can change
    print(f"archived to the video drive: {folder} ({video.name}, metadata.json)")


def build_privacy_status(status: dict, privacy: str, publish_at: str = "") -> dict:
    """Give me the video's status with its new privacy, or private with the time YouTube makes it public."""

    new_status = dict(status)
    if publish_at:
        new_status["privacyStatus"] = "private"
        new_status["publishAt"] = publish_at
    else:
        new_status["privacyStatus"] = privacy
        new_status.pop("publishAt", None)               # a video made public now has no publish time left

    return new_status


def set_privacy(video_id: str, privacy: str, publish_at: str = "") -> None:
    """Make a video public, unlisted or private, or private until a publish time; its other status fields are kept."""

    youtube = build("youtube", "v3", credentials=read_credentials())
    status = youtube.videos().list(part="status", id=video_id).execute()["items"][0]["status"]
    new_status = build_privacy_status(status=status,
                                      privacy=privacy,
                                      publish_at=publish_at)
    youtube.videos().update(part="status", body={"id": video_id, "status": new_status}).execute()
    print(f"{new_status['privacyStatus']}{' until ' + publish_at if publish_at else ''}: "
          f"https://www.youtube.com/watch?v={video_id}")


def describe_block(video: dict) -> str:
    """Give me in one line whether YouTube lets viewers play the video, from its `status` and `contentDetails`."""

    upload_status = video["status"]["uploadStatus"]
    if upload_status == "rejected":
        return f"REJECTED: {video['status'].get('rejectionReason', 'no reason given')}"
    if upload_status != "processed":
        return f"not checked yet: YouTube still says {upload_status!r}, ask again in some minutes"
    restriction = video["contentDetails"].get("regionRestriction", {})
    if "allowed" in restriction:
        return f"BLOCKED everywhere but in {len(restriction['allowed'])} countries"
    if restriction.get("blocked"):
        return f"BLOCKED in {len(restriction['blocked'])} countries"

    return "not blocked"


def print_blocks(video_id_list: list[str]) -> None:
    """Say for each of the channel's videos whether YouTube blocks it, most often for a song somebody claims."""

    youtube = build("youtube", "v3", credentials=read_credentials())
    video_list = youtube.videos().list(part="status,contentDetails", id=",".join(video_id_list)).execute()["items"]
    video_dict = {video["id"]: video for video in video_list}
    for video_id in video_id_list:
        answer = describe_block(video=video_dict[video_id]) if video_id in video_dict else "not found on this channel"
        print(f"{answer}: https://www.youtube.com/watch?v={video_id}")


THUMBNAIL_LIMIT_BYTES = 2_097_152             # YouTube's documented limit for a thumbnail: 2 MB
JPG_QUALITY_LIST = [95, 90, 85, 80, 70, 60]   # our choice: the best one whose copy is under the limit goes up


def read_thumbnail(image: Path) -> tuple[bytes, str]:
    """The picture's bytes and their type as YouTube takes them: the file itself, or a JPG copy of the same width and height when it is over 2 MB."""

    picture_bytes = image.read_bytes()
    picture_type = mimetypes.guess_type(image.name)[0]
    if len(picture_bytes) < THUMBNAIL_LIMIT_BYTES:
        return picture_bytes, picture_type

    picture = Image.open(image).convert("RGB")
    for quality in JPG_QUALITY_LIST:
        copy = io.BytesIO()
        picture.save(copy, format="JPEG", quality=quality)
        if copy.tell() < THUMBNAIL_LIMIT_BYTES:
            return copy.getvalue(), "image/jpeg"

    raise ValueError(f"{image} is over 2 MB even as a JPG of quality {JPG_QUALITY_LIST[-1]}: give a picture of fewer points")


def set_thumbnail(video_id: str, image: Path) -> None:
    """The picture that stands for the video in lists (the thumbnail): a JPG or PNG; the channel must be verified."""

    picture_bytes, picture_type = read_thumbnail(image=image)
    media = MediaIoBaseUpload(io.BytesIO(picture_bytes), mimetype=picture_type)
    youtube = build("youtube", "v3", credentials=read_credentials())
    youtube.thumbnails().set(videoId=video_id, media_body=media).execute()
    print(f"thumbnail set on https://www.youtube.com/watch?v={video_id}")


def _list_all(collection: Resource, **arguments: str) -> list[dict]:
    """Every item of a list YouTube gives in pages of 50."""

    item_list = []
    page_token = None
    while True:
        answer = collection.list(part="snippet", maxResults=50, pageToken=page_token, **arguments).execute()
        item_list += answer["items"]
        page_token = answer.get("nextPageToken")
        if not page_token:
            return item_list


def add_to_playlist(youtube: Resource,
                    video_id: str,
                    title: str,
                    description: str = "") -> str:
    """Put a video into the channel's playlist of this name, made for everyone to see when there is none; gives its id."""

    playlist_list = _list_all(youtube.playlists(), mine=True)
    playlist_id = next((item["id"] for item in playlist_list if item["snippet"]["title"] == title), None)
    entry_list = []
    if playlist_id is None:
        body = {"snippet": {"title": title, "description": description}, "status": {"privacyStatus": "public"}}
        playlist_id = youtube.playlists().insert(part="snippet,status", body=body).execute()["id"]
    else:
        entry_list = _list_all(youtube.playlistItems(), playlistId=playlist_id)
    if all(entry["snippet"]["resourceId"].get("videoId") != video_id for entry in entry_list):
        resource = {"kind": "youtube#video", "videoId": video_id}
        youtube.playlistItems().insert(part="snippet",
                                       body={"snippet": {"playlistId": playlist_id, "resourceId": resource}}).execute()

    return playlist_id


def require_channel_accepts(channel: str,
                            language: str,
                            style: str,
                            end_logo: str = "",
                            is_asked_for: bool = False,
                            channel_file: Path = CHANNEL_LIST_FILE) -> None:
    """Refuse a video the channel does not take: a channel missing from the list, one with a language or styles that
    the video's language or style is not among, or one that ends every video with its logo when this video was not
    given it (`end_logo` is "yes" once the logo was added; a style in `no_end_logo_styles` goes without, since a logo with its
    sound would wake somebody who sleeps). `is_asked_for` says that the owner asked for this very video on this channel: then
    its style may be another one, and all the rest still holds."""

    channel_dict = json.loads(channel_file.read_text(encoding="utf-8"))
    if channel not in channel_dict:
        raise SystemExit(f"refused: the channel {channel!r} is not in {channel_file.name}; add it there with its "
                         "language and styles (null for no limit)")
    allowed_language = channel_dict[channel]["language"]
    allowed_style_list = channel_dict[channel]["styles"]
    if allowed_language and language != allowed_language:
        raise SystemExit(f"refused: the channel {channel!r} takes only videos in the language {allowed_language!r}, "
                         f'and this one is {language!r}; give its language as YT_LANGUAGE="{allowed_language}"')
    if allowed_style_list and style not in allowed_style_list and not is_asked_for:
        raise SystemExit(f"refused: the channel {channel!r} takes only the styles {', '.join(allowed_style_list)}, "
                         f'and this video is {style!r}; give its style as YT_STYLE="<style>", or YT_ASKED_FOR="yes" when the '
                         "owner asked for this very video on this channel")
    end_logo_rule = channel_dict[channel]["end_logo"]
    if end_logo_rule and end_logo != "yes" and style not in channel_dict[channel].get("no_end_logo_styles", []):
        raise SystemExit(f"refused: every video of the channel {channel!r} ends with its end logo "
                         f"({end_logo_rule['wide']} for a long video, {end_logo_rule['short']} for a Short, added with "
                         f'{end_logo_rule["tool"]}); add it, then give YT_END_LOGO="yes"')


def require_video_free_for_channel(channel: str,
                                   title: str,
                                   channel_file: Path = CHANNEL_LIST_FILE,
                                   private_folder: Path = Path(__file__).resolve().parent.parent / "internal") -> None:
    """Refuse a song's video that belongs to another channel alone: that channel's `videos_only_here` names its list. Its
    `is_videos_only_here_on` set to false switches this off."""

    for other_channel, setting_dict in json.loads(channel_file.read_text(encoding="utf-8")).items():
        list_name = setting_dict.get("videos_only_here")
        if other_channel == channel or not list_name or not (private_folder / list_name).is_file():
            continue
        if not setting_dict.get("is_videos_only_here_on", True):
            continue
        for row in json.loads((private_folder / list_name).read_text(encoding="utf-8")):
            if title.lower().startswith((f"{row['song']} - ".lower(), f"{row['song']} by ".lower())):
                raise SystemExit(f"refused: {row['song']!r} belongs to the channel {other_channel!r} and goes to no other YouTube channel")


UPLOAD_PAGE_SIZE_LIST = [50, 47, 43, 41, 37, 31, 29, 23, 20]  # YouTube leaves some videos out of a list read with one page size, so it is read with others until all are there


def _list_uploads(youtube: Resource) -> list[dict]:
    """Every video of the channel, planned and private ones included, each once."""

    channel = youtube.channels().list(part="contentDetails", mine=True).execute()["items"][0]
    uploads_id = channel["contentDetails"]["relatedPlaylists"]["uploads"]
    upload_dict = {}
    for page_size in UPLOAD_PAGE_SIZE_LIST:
        page_token = None
        while True:
            answer = youtube.playlistItems().list(part="snippet",
                                                  playlistId=uploads_id,
                                                  maxResults=page_size,
                                                  pageToken=page_token).execute()
            upload_dict.update({item["snippet"]["resourceId"]["videoId"]: item for item in answer["items"]})
            page_token = answer.get("nextPageToken")
            if not page_token:
                break
        if len(upload_dict) >= answer["pageInfo"]["totalResults"]:
            return list(upload_dict.values())

    raise SystemExit(f"refused: YouTube says the channel has {answer['pageInfo']['totalResults']} videos and lists only "
                     f"{len(upload_dict)}, so the song may be there already; run it again later")


def find_own_list(channel: str,
                  channel_file: Path = CHANNEL_LIST_FILE,
                  private_folder: Path = Path(__file__).resolve().parent.parent / "internal") -> Path | None:
    """The file that holds every video of the channel with its link (`videos_only_here`), or every song it has by name
    (`song_list`); None for a channel that keeps neither."""

    channel_dict = json.loads(channel_file.read_text(encoding="utf-8"))[channel]
    list_name = channel_dict.get("videos_only_here") or channel_dict.get("song_list")
    if not list_name or not (private_folder / list_name).is_file():
        return None

    return private_folder / list_name


UMLAUT_TABLE = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})   # as the song files are called


def _require_song_new_in_list(own_list: Path,
                              song_name: str,
                              is_tall: bool) -> None:
    """Refuse a song's video whose row in the channel's own list has a link, or that has no row there. A list of names,
    "<song as its file is called>|<long or short>", holds every song of the channel: it refuses the ones it names."""

    shape = "short" if is_tall else "long"
    whole_list = json.loads(own_list.read_text(encoding="utf-8"))
    if whole_list and isinstance(whole_list[0], str):
        spoken_name = re.sub(r"['.]", "", song_name.translate(UMLAUT_TABLE))     # a file name has neither an apostrophe nor a full stop
        song_key = f"{re.sub(r'[^a-z0-9]+', '-', spoken_name).strip('-')}|{shape}"
        if song_key in whole_list:
            raise SystemExit(f"refused: the channel already has this song: {own_list.name} names {song_key}")
        print(f"YouTube's allowance for reading the channel is used up; {own_list.name} says this song is not there yet")
        return
    row_list = [row
                for row in whole_list
                if row["song"].lower() == song_name and row["shape"] == shape]
    if not row_list:
        raise SystemExit(f"refused: YouTube's allowance for reading the channel is used up, and {own_list.name} has no {shape} video "
                         f"of {song_name!r}, so nothing says whether it is there already; run it again after 09:00 German time")
    for row in row_list:
        if row["video_id"]:
            raise SystemExit(f"refused: the channel already has this song: https://www.youtube.com/watch?v={row['video_id']}")
    print(f"YouTube's allowance for reading the channel is used up; {own_list.name} says this song is not there yet")


def require_song_new_on_channel(youtube: Resource,
                                title: str,
                                width: int,
                                height: int,
                                own_list: Path | None = None) -> None:
    """Refuse a song's video when the channel already has that song in the same shape, public or planned. The owner: "as i
    asked for 8k videos, i never asked for remake". To replace a video he wants made again, set the first one private.
    YouTube still takes uploads once its daily allowance for reading is used up: the channel's own list is read then."""

    # 1. "Dead or Free - PJ ABSI (8K)" is the same song as "Dead or Free - PJ ABSI", "Dead or Free by PJ ABSI: marbles race"
    #    and "Dead or Free - PJ ABSI | Working Music", whose search words stand behind the line.
    #    A title with no artist ("Rain on the Roof: 5 Hours of Soft Rain for Baby Sleep") is compared whole
    plain_title = title.lower().removesuffix(" (8k)").partition(" | ")[0]
    song_name, dash, artist_name = plain_title.rpartition(" - ")
    if dash:
        same_title_tuple = (f"{song_name} - {artist_name}", f"{song_name} by {artist_name}")
    else:
        song_name = plain_title
        same_title_tuple = (plain_title,)
    try:
        upload_list = _list_uploads(youtube=youtube)
    except HttpError as error:
        if own_list is None or b"quotaExceeded" not in error.content:
            raise
        _require_song_new_in_list(own_list=own_list, song_name=song_name, is_tall=height > width)
        return
    same_id_list = [item["snippet"]["resourceId"]["videoId"]
                    for item in upload_list
                    if item["snippet"]["title"].lower().startswith(same_title_tuple)]
    if not same_id_list:
        return

    # 2. The Short of a long video is another video, and one that was taken back leaves its place free
    answer = youtube.videos().list(part="status,fileDetails", id=",".join(same_id_list[:50])).execute()
    for video in answer["items"]:
        is_shown = video["status"]["privacyStatus"] != "private" or "publishAt" in video["status"]
        stream_list = video.get("fileDetails", {}).get("videoStreams", [])
        if is_shown and stream_list and (int(stream_list[0]["heightPixels"]) > int(stream_list[0]["widthPixels"])) == (height > width):
            raise SystemExit(f"refused: the channel already has this song: https://www.youtube.com/watch?v={video['id']}")


def choose_video_location(channel: str,
                          requested: str = "",
                          channel_file: Path = CHANNEL_LIST_FILE) -> str:
    """Give me the place the video is tagged with: `requested` (YT_LOCATION) when given, else one place picked at random from
    the channel's `video_locations` in the channel file, else an empty text for a channel with no places. YouTube takes one
    place for a video."""

    if requested:
        return requested
    place_list = json.loads(channel_file.read_text(encoding="utf-8")).get(channel, {}).get("video_locations") or []

    return random.choice(place_list) if place_list else ""


def build_upload_body(title: str,
                      description: str,
                      tag_list: list[str],
                      status: dict,
                      location: str) -> tuple[str, dict]:
    """Give me the parts and the body `videos.insert` is called with; with a `location` the video's recording details carry it."""

    body = {"snippet": {"title": title, "description": description, "tags": tag_list}, "status": status}
    if not location:
        return "snippet,status", body
    body["recordingDetails"] = {"locationDescription": location}

    return "snippet,status,recordingDetails", body


def is_sport_film(video_name: str,
                  film_folder: Path = SPORT_FILM_FOLDER) -> bool:
    """Tell me whether this file is a sport film: its name holds the `pack` effect of one of the picture lists in the
    `sport-` folders of `film_folder`."""

    list_text_list = [list_path.read_text(encoding="utf-8") for list_path in film_folder.glob("sport-*/*.json")]
    effect_list = [picture_list["pack"]["effect"] for picture_list in map(json.loads, list_text_list) if "pack" in picture_list]

    return any(re.search(rf"-{re.escape(effect)}[-.]", video_name) for effect in effect_list)


def build_upload_status(privacy: str,
                        publish_at: str,
                        has_ai_label: bool,
                        is_made_for_kids: bool = False) -> dict:
    """Give me the status a video goes up with: its privacy or its publish time, the label for AI-generated content, and
    that it is made for children."""

    status = {"privacyStatus": "private", "publishAt": publish_at} if publish_at else {"privacyStatus": privacy}
    if has_ai_label:
        status["containsSyntheticMedia"] = True
    if is_made_for_kids:
        status["selfDeclaredMadeForKids"] = True

    return status


def find_shorts_playlist(channel: str,
                         style: str,
                         width: int,
                         height: int,
                         channel_file: Path = CHANNEL_LIST_FILE) -> str:
    """The name of the channel's playlist for Shorts of this style, "" for a wide video and for a style with no
    playlist. A Short with no style is refused, since nobody could tell which playlist it belongs to."""

    playlist_name_dict = json.loads(channel_file.read_text(encoding="utf-8"))[channel].get("shorts_playlists") or {}
    if not playlist_name_dict or width >= height:
        return ""
    if not style:
        raise SystemExit(f"refused: a Short of the channel {channel!r} goes into the playlist of its style "
                         f'({", ".join(playlist_name_dict)}); give its style as YT_STYLE="<style>", for a song '
                         '"song", for any other kind its own word')

    return playlist_name_dict.get(style, "")


MOMENTARY_STATUS_LIST = [500, 502, 503, 504]   # YouTube's answers that say "try again", never a refusal
MOST_TRIES_IN_A_ROW = 10                       # with the waits below about half an hour with no byte taken
FIRST_WAIT_SECONDS = 5
LONGEST_WAIT_SECONDS = 300


def send_in_pieces(request: HttpRequest,
                   wait: Callable[[float], None] = time.sleep) -> dict:
    """Send the video piece by piece and give me YouTube's answer about it. When YouTube or the line breaks off for a moment, wait and go on
    where it stopped; a refusal ends the upload at once."""

    response, tries = None, 0
    while response is None:
        try:
            status, response = request.next_chunk()        # after an error it asks YouTube first how much it has
        except (HttpError, ConnectionError, TimeoutError) as error:
            is_refusal = isinstance(error, HttpError) and error.resp.status not in MOMENTARY_STATUS_LIST
            if is_refusal or tries == MOST_TRIES_IN_A_ROW:
                raise
            seconds = min(FIRST_WAIT_SECONDS * 2 ** tries, LONGEST_WAIT_SECONDS)
            tries += 1
            print(f"the upload was interrupted ({type(error).__name__}); it goes on in {seconds} s")
            wait(seconds)
            continue
        tries = 0
        if status:
            print(f"uploaded {int(status.progress() * 100)} %")

    return response


def upload(video: Path | remote_file.RemoteFile, title: str, description: str, privacy: str, publish_at: str = "") -> None:
    """With `publish_at` (an ISO time in UTC, "2026-12-07T17:00:00Z") the video stays private and YouTube makes it
    public at that time by itself."""

    require_channel_accepts(channel=CHANNEL or FIRST_CHANNEL_NAME,
                            language=VIDEO_LANGUAGE,
                            style=VIDEO_STYLE,
                            end_logo=VIDEO_END_LOGO,
                            is_asked_for=IS_ASKED_FOR)
    require_video_free_for_channel(channel=CHANNEL or FIRST_CHANNEL_NAME, title=title)
    if not TAGS:
        raise SystemExit('refused: the video has no tags; give its own search words as YT_TAGS="word, word"')
    description = add_advertising_line(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                       style=VIDEO_STYLE,
                                       description=read_description(description))
    description = add_series_links(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                   style=VIDEO_STYLE,
                                   description=description)
    # The owner: "Have you added a credit for the voice engine? If not, that is very bad. You need also to make it
    # to make a rule for that, to make a check." A video with no narrator writes "Narrator voice: none".
    if "Narrator voice:" not in description:
        raise SystemExit("refused: the description has no 'Narrator voice:' line naming the voice engine, its maker "
                         "and its licence")
    require_no_shorts_label(title=title,
                            description=description,
                            tag_list=TAGS)
    width, height, seconds = _read_video_shape(video)
    require_short_length(width, height, seconds)
    require_8k_label(width=width,
                     height=height,
                     title=title,
                     tag_list=TAGS)
    series_playlist_name = series_links.find_series_playlist(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                                             style=VIDEO_STYLE,
                                                             channel_file=CHANNEL_LIST_FILE)
    playlist_name = series_playlist_name or find_shorts_playlist(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                                                 style=VIDEO_STYLE,
                                                                 width=width,
                                                                 height=height)
    _require_checked_description(title=title,
                                 description=description)
    youtube = build("youtube", "v3", credentials=read_credentials())
    if VIDEO_STYLE == "song":
        require_song_new_on_channel(youtube=youtube,
                                    title=title,
                                    width=width,
                                    height=height,
                                    own_list=find_own_list(channel=CHANNEL or FIRST_CHANNEL_NAME))
    has_ai_label = is_sport_film(video_name=video.name)
    status = build_upload_status(privacy=privacy,
                                 publish_at=publish_at,
                                 has_ai_label=has_ai_label,
                                 is_made_for_kids=IS_MADE_FOR_KIDS)
    if has_ai_label:
        print("the label for AI-generated content: on")
    if IS_MADE_FOR_KIDS:
        print("made for kids: yes")
    location = choose_video_location(channel=CHANNEL or FIRST_CHANNEL_NAME, requested=VIDEO_LOCATION)
    parts, body = build_upload_body(title=title, description=description, tag_list=TAGS, status=status, location=location)
    language_dict = build_language_fields(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                          requested=VIDEO_LANGUAGE,
                                          current={},
                                          channel_file=CHANNEL_LIST_FILE)
    body["snippet"].update(language_dict)
    if location:
        print(f"the video's location: {location}")
    if isinstance(video, remote_file.RemoteFile):           # read over SSH piece by piece, nothing saved here
        media = MediaIoBaseUpload(video.open("rb"), mimetype="video/mp4", resumable=True)
    else:
        media = MediaFileUpload(str(video), resumable=True)
    request = youtube.videos().insert(part=parts, body=body, media_body=media)
    response = send_in_pieces(request=request)
    print(f"https://www.youtube.com/watch?v={response['id']}")
    if series_playlist_name:
        link_file = series_links.save_link(channel=CHANNEL or FIRST_CHANNEL_NAME,
                                           style=VIDEO_STYLE,
                                           video_id=response["id"],
                                           title=title)
        print(f"its link is saved for the next video of the series: commit and push {link_file}")
    # The upload is done here: a playlist that fails must not fail this command, or a caller uploads the video twice
    if playlist_name:
        try:
            playlist_id = add_to_playlist(youtube=youtube, video_id=response["id"], title=playlist_name)
            print(f"in the playlist {playlist_name}: https://www.youtube.com/playlist?list={playlist_id}")
        except (OSError, HttpError) as error:
            print(f"uploaded, but not put into the playlist ({error}); do it later with: "
                  f'youtube_upload.py playlist {response["id"]} "{playlist_name}"')
    # The owner's rule: every uploaded video is kept on the video drive too. The upload itself is done here, so a
    # drive that is not there must not fail this command: a caller retrying on the failure uploaded the same video
    # twice. YT_ARCHIVE=no leaves the copy out, for a video whose same file is stored there under another channel's upload.
    if os.environ.get("YT_ARCHIVE") == "no":
        return
    try:
        archive(response["id"], video)
    except (OSError, LookupError, KeyError, ValueError) as error:  # urllib's errors are OSError too
        print(f"WARNING: uploaded, but not stored on the video drive ({error}). Keep {video}; store it later with: "
              f"youtube_upload.py archive {response['id']} {video}")


def build_sound_test_command(sound: Path,
                             video: Path) -> list[str]:
    """Give me the FFmpeg command that turns a song into a black wide video, the only way YouTube takes a sound."""

    return ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=1280x720:r=10", "-i", str(sound), "-map", "0:v",
            "-map", "1:a", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", str(video)]


def upload_sound_test(sound: Path) -> None:
    """Put a song alone on YouTube as a private video, so its answer says whether somebody claims the song before a video is made with it."""

    with tempfile.TemporaryDirectory() as folder:
        video = Path(folder) / "sound-test.mp4"
        subprocess.run(build_sound_test_command(sound=sound, video=video), check=True, stdin=subprocess.DEVNULL)
        youtube = build("youtube", "v3", credentials=read_credentials())
        body = {"snippet": {"title": f"Private sound test {sound.stem}"[:100], "description": "A private test of one sound. Never made public."},
                "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": False}}
        media = MediaFileUpload(str(video), resumable=True)
        response = send_in_pieces(request=youtube.videos().insert(part="snippet,status", body=body, media_body=media))
        media.stream().close()                              # Windows deletes the folder only when nobody holds the file
    print(f"private test of {sound.name}: https://www.youtube.com/watch?v={response['id']}")
    print(f"ask in 20 minutes: youtube_upload.py blocked {response['id']}")


if __name__ == "__main__":
    # the length check reads the video with ffprobe, also from a shell without Homebrew's folder on its search path
    ffmpeg_path_utils.add_ffmpeg_folder_to_search_path()
    if len(sys.argv) < 2:
        raise SystemExit("usage: youtube_upload.py login | upload | thumbnail | update")
    if sys.argv[1] == "login":
        login()
    elif sys.argv[1] == "thumbnail":
        set_thumbnail(sys.argv[2], Path(sys.argv[3]))
    elif sys.argv[1] == "playlist":
        made_id = add_to_playlist(youtube=build("youtube", "v3", credentials=read_credentials()),
                                  video_id=sys.argv[2],
                                  title=sys.argv[3],
                                  description=sys.argv[4] if len(sys.argv) > 4 else "")
        print(f"in the playlist {sys.argv[3]}: https://www.youtube.com/playlist?list={made_id}")
    elif sys.argv[1] == "update":
        update(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == "is-sport-film":
        print("yes" if is_sport_film(video_name=sys.argv[2]) else "no")
    elif sys.argv[1] == "archive":
        archive(sys.argv[2], remote_file.build_file(text=sys.argv[3]))
    elif sys.argv[1] == "privacy":
        if sys.argv[3] not in ("public", "unlisted", "private"):
            raise SystemExit(f"privacy is public, unlisted or private, not {sys.argv[3]!r}")
        set_privacy(video_id=sys.argv[2],
                    privacy=sys.argv[3],
                    publish_at=sys.argv[4] if len(sys.argv) > 4 else "")
    elif sys.argv[1] == "test-sound":
        upload_sound_test(sound=Path(sys.argv[2]))
    elif sys.argv[1] == "blocked":
        print_blocks(video_id_list=sys.argv[2:])
    elif sys.argv[1] == "upload":
        upload_privacy = sys.argv[5] if len(sys.argv) > 5 else "private"
        if upload_privacy not in ("public", "unlisted", "private"):
            raise SystemExit(f"privacy is public, unlisted or private, not {upload_privacy!r}")
        upload(remote_file.build_file(text=sys.argv[2]), sys.argv[3], sys.argv[4], upload_privacy, sys.argv[6] if len(sys.argv) > 6 else "")
    else:
        raise SystemExit("usage: youtube_upload.py login | upload <video> <title> <description or .txt file> [privacy] | "
                         "thumbnail <video id> <image> | update <video id> <title> <description or .txt file>")
