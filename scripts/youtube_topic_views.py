"""Prints how often the videos YouTube shows for a search were viewed, Shorts and long videos apart, from its public pages.

Usage: .venv/bin/python scripts/youtube_topic_views.py search "<wording>" ["<wording>" ...]
       .venv/bin/python scripts/youtube_topic_views.py channel <a video's id> [...]     the Shorts of that video's channel
`agent-context/base/entertainment-protocol.md` says how the numbers are read when a list of videos is planned.
"""

import json
import re
import ssl
import statistics
import sys
import urllib.parse
import urllib.request
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from typing import NamedTuple

import certifi

REQUEST_HEADERS = {"User-Agent": "Mozilla/5.0", "Accept-Language": "en-US,en", "Cookie": "SOCS=CAI"}
UNIT_FACTORS = {"": 1, "thousand": 1_000, "k": 1_000, "million": 1_000_000, "m": 1_000_000, "billion": 1_000_000_000,
                "b": 1_000_000_000}
SHORTS_LABEL_PATTERN = re.compile(r"(.*), ([\d.,]+(?: (?:thousand|million|billion))?) views?\b", re.S)
# "Live Aid" is the name of a concert people tell stories about, so "live" counts only before a place or in brackets.
PERFORMANCE_TITLE_PATTERN = re.compile(r"\b(official|lyrics?|live (at|in|from|on)\b|remaster(ed)?|remix|cover|karaoke|full concert|"
                                       r"interview|tutorial|reaction|reacts|trailer|instrumental|isolated|vocals only)\b|\(live|live\)",
                                       re.I)
ROWS_PER_KIND = 20
SEARCHES_AT_ONCE = 6
TRIES_PER_PAGE = 3


class PageWithoutVideosError(RuntimeError):
    """YouTube answered with a page that names no list of videos or no channel."""


class VideoViews(NamedTuple):
    """One video of a YouTube page with its number of views."""

    views: int
    length: str
    channel: str
    title: str
    video_id: str = ""


def parse_view_count(text: str) -> int:
    """Give me the number in a text such as `5.9 million` or `1,294 views`, 0 when it holds none."""

    match = re.match(r"\s*([\d.,]+)\s*(thousand|million|billion|[KMB]\b)?", text, re.I)
    if match is None:
        return 0

    unit = (match.group(2) or "").lower()

    return round(float(match.group(1).replace(",", "")) * UNIT_FACTORS[unit])


def parse_shorts_label(label: str) -> VideoViews | None:
    """Give me a Short from the label YouTube reads aloud for it, `None` when the label names no views."""

    # The label goes on after the views ("5.9 million views, 5 months ago - play Short"), so only the number before
    # "views" is read: "5 months" was once read as 5 million.
    match = SHORTS_LABEL_PATTERN.match(label)
    if match is None:
        return None

    return VideoViews(views=parse_view_count(match.group(2)), length="Short", channel="", title=match.group(1))


def _join_runs(field: dict) -> str:
    """Give me the text YouTube keeps in pieces."""

    return "".join(run["text"] for run in field.get("runs", []))


def find_videos(node: object) -> Iterator[VideoViews]:
    """Give me every video in the data of a YouTube page."""

    if isinstance(node, list):
        for value in node:
            yield from find_videos(value)
    elif isinstance(node, dict) and "videoRenderer" in node:
        video = node["videoRenderer"]
        yield VideoViews(views=parse_view_count(video.get("viewCountText", {}).get("simpleText", "")),
                         length=video.get("lengthText", {}).get("simpleText", ""),
                         channel=_join_runs(video.get("ownerText", {})),
                         title=_join_runs(video.get("title", {})),
                         video_id=video.get("videoId", ""))
    elif isinstance(node, dict) and "shortsLockupViewModel" in node:
        lockup = node["shortsLockupViewModel"]
        short = parse_shorts_label(lockup.get("accessibilityText", ""))
        if short is not None:
            tap_command = lockup.get("onTap", {}).get("innertubeCommand", {})
            yield short._replace(video_id=tap_command.get("reelWatchEndpoint", {}).get("videoId", ""))
    elif isinstance(node, dict):
        for value in node.values():
            yield from find_videos(value)


def keep_each_video_once(videos: Iterable[VideoViews]) -> list[VideoViews]:
    """Give me each video once with its highest number of views, the most viewed first."""

    # YouTube gives one video a slightly different number in each search, so its id says that it is the same one.
    video_by_key = {}
    for video in sorted(videos, reverse=True):
        video_by_key.setdefault(video.video_id or video, video)

    return list(video_by_key.values())


def _fetch_page(address: str) -> str:
    """Give me the text of a page."""

    request = urllib.request.Request(address, headers=REQUEST_HEADERS)
    certificates = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(request, timeout=30, context=certificates) as response:
        return response.read().decode("utf-8", "ignore")


def _read_videos(address: str) -> list[VideoViews]:
    """Give me the videos of a YouTube page, the most viewed first."""

    # YouTube now and then sends a page without its list, and sends it whole when asked again.
    for _ in range(TRIES_PER_PAGE):
        match = re.search(r"var ytInitialData = (\{.*?\});</script>", _fetch_page(address), re.S)
        if match is not None:
            return keep_each_video_once(find_videos(json.loads(match.group(1))))

    raise PageWithoutVideosError(f"YouTube sent a page without its list of videos {TRIES_PER_PAGE} times: {address}")


def search_videos(wording: str) -> list[VideoViews]:
    """Give me the videos YouTube shows for a search, the most viewed first."""

    return _read_videos("https://www.youtube.com/results?search_query=" + urllib.parse.quote(wording))


def list_channel_shorts(video_id: str) -> list[VideoViews]:
    """Give me the Shorts of the channel a video stands on, the most viewed first."""

    match = re.search(r'"channelId":"(UC[\w-]+)"', _fetch_page(f"https://www.youtube.com/watch?v={video_id}"))
    if match is None:
        raise PageWithoutVideosError(f"YouTube names no channel for the video {video_id}")

    return _read_videos(f"https://www.youtube.com/channel/{match.group(1)}/shorts")


def find_middle_views(videos: list[VideoViews]) -> int:
    """Give me the views half of the videos lie above and half below, 0 when there are none."""

    if not videos:
        return 0

    return round(statistics.median(video.views for video in videos))


def is_story_title(title: str) -> bool:
    """Tell me whether a title may tell a story, so it names no performance, interview, cover or song's own video."""

    return PERFORMANCE_TITLE_PATTERN.search(title) is None


def main(arguments: list[str]) -> int:
    """Print the videos of each search or channel; 1 when one could not be read, 2 when the command is not one of the two."""

    readers = {"search": search_videos, "channel": list_channel_shorts}
    if len(arguments) < 2 or arguments[0] not in readers:
        print(__doc__)
        return 2

    with ThreadPoolExecutor(max_workers=SEARCHES_AT_ONCE) as pool:
        waiting_results = {name: pool.submit(readers[arguments[0]], name) for name in arguments[1:]}

    named_results = []
    failure_lines = []
    for name, waiting_result in waiting_results.items():
        try:
            named_results.append((name, waiting_result.result()))
        except PageWithoutVideosError as error:
            # The other searches are still right, so only this one is named as failed.
            failure_lines.append(f"FAILED {name}: {error}")

    if len(named_results) > 1:
        found_videos = [video for _, videos in named_results for video in videos]
        named_results.append(("all together", keep_each_video_once(found_videos)))

    for name, videos in named_results:
        shorts = [video for video in videos if video.length == "Short"]
        long_videos = [video for video in videos if video.length != "Short"]
        for kind, found in (("Shorts", shorts), ("long videos", long_videos)):
            stories = [video for video in found if is_story_title(video.title)]
            print(f"\n{name}: {len(found)} {kind}, middle value {find_middle_views(found):,} views; "
                  f"{len(stories)} stories by title, middle value {find_middle_views(stories):,} views")
            for video in found[:ROWS_PER_KIND]:
                print(f"{video.views:>13,}  {video.length:>8}  {video.channel[:28]:<28}  "
                      f"{f'https://youtu.be/{video.video_id}' if video.video_id else '':<28}  {video.title}")

    for line in failure_lines:
        print(f"\n{line}")

    return 1 if failure_lines else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
