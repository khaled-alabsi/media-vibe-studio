"""The views of the videos YouTube shows for a search are read as YouTube writes them, for a Short and a long video."""

import contextlib
import importlib.util
import io
from pathlib import Path

from support import harness

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "youtube_topic_views.py"


def _load_script():
    """Give me the script loaded as a module."""

    spec = importlib.util.spec_from_file_location("youtube_topic_views_under_test", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


def test_the_age_of_a_short_is_not_read_as_its_views_defect():
    # Defect: a Short with 461 views that was "5 months ago" old was listed with 5 million views, "m" read as million.
    # Fix: only the number before the word "views" is read.
    script = _load_script()
    short = script.parse_shorts_label("The DJ Who Promised, 461 views, 5 months ago - play Short")
    harness.check("the views are the number before 'views'", short.views == 461)
    harness.check("the title keeps its own comma-free words", short.title == "The DJ Who Promised")

    popular = script.parse_shorts_label("Mary, the friend, 5.9 million views, 2 years ago - play Short")
    harness.check("a number in millions is written out", popular.views == 5_900_000)
    harness.check("a comma inside the title stays in the title", popular.title == "Mary, the friend")


def test_a_page_gives_its_shorts_and_its_long_videos():
    script = _load_script()
    page_data = {"contents": [
        {"videoRenderer": {"title": {"runs": [{"text": "The story of "}, {"text": "a song"}]},
                           "viewCountText": {"simpleText": "6,219,428 views"}, "lengthText": {"simpleText": "10:39"},
                           "ownerText": {"runs": [{"text": "A channel"}]}}},
        {"shelf": {"items": [{"shortsLockupViewModel": {"accessibilityText": "A Short, 1.2 thousand views - play Short"}}]}},
        {"shelf": {"items": [{"shortsLockupViewModel": {"accessibilityText": "A label with no number"}}]}},
    ]}
    videos = list(script.find_videos(page_data))
    harness.check("both videos are found and the label without views is left out", videos == [
        script.VideoViews(views=6_219_428, length="10:39", channel="A channel", title="The story of a song"),
        script.VideoViews(views=1_200, length="Short", channel="", title="A Short"),
    ])


def test_the_middle_value_is_not_pulled_up_by_one_famous_video():
    script = _load_script()
    videos = [script.VideoViews(views=views, length="Short", channel="", title=str(views)) for views in (34_000_000, 900, 500)]
    harness.check("the middle of three is the second", script.find_middle_views(videos) == 900)
    harness.check("no video gives 0", script.find_middle_views([]) == 0)


def test_songs_and_concerts_do_not_raise_the_usual_views_of_stories_defect():
    # Defect: the middle value of a singer's long videos was that of official songs and concerts, so no told story reached it.
    # Fix: a second middle value leaves out the videos whose title names a performance, a clip or a song's own video.
    script = _load_script()
    titles_left_out = ["A Band - A Song (Official Video)", "A Song (Live at a Stadium, 1981)", "A Song - Piano Cover", "A Song (lyrics)",
                       "A Singer interview 1984", "A Band: Full Concert"]
    for title in titles_left_out:
        harness.check(f"'{title}' is no story", not script.is_story_title(title))
    titles_kept = ["The Story Of A Band At Live Aid", "Why a singer never fixed his teeth", "How they recovered a lost song"]
    for title in titles_kept:
        harness.check(f"'{title}' is a story", script.is_story_title(title))

    page = "".join(['<script>var ytInitialData = {"items": [',
                    '{"shortsLockupViewModel": {"accessibilityText": "A Song (Official Video), 9 million views - play Short"}},',
                    '{"shortsLockupViewModel": {"accessibilityText": "Why he sang, 900 views - play Short"}}',
                    ']};</script>'])
    script._fetch_page = lambda address: page
    printed_text = io.StringIO()
    with contextlib.redirect_stdout(printed_text):
        script.main(["search", "a singer"])
    harness.check("both middle values are printed",
                  "a singer: 2 Shorts, middle value 4,500,450 views; 1 stories by title, middle value 900 views"
                  in printed_text.getvalue().splitlines())


def test_one_video_of_two_searches_is_counted_once_defect():
    # Defect: YouTube gave one video 900 views in one search and 899 in the next, and it was counted as two videos.
    # Fix: a video is known by its id, and its highest number is kept.
    script = _load_script()

    def fake_fetch_page(address: str) -> str:
        views = "900" if "first" in address else "899"
        short = ('{"shortsLockupViewModel": {"accessibilityText": "A Short, ' + views + ' views - play Short", "onTap": {"innertubeCommand": '
                 '{"reelWatchEndpoint": {"videoId": "short-1"}}}}}')
        long_video = ('{"videoRenderer": {"videoId": "long-1", "title": {"runs": [{"text": "A story"}]}, "viewCountText": '
                      '{"simpleText": "' + views + ' views"}, "lengthText": {"simpleText": "10:39"}}}')

        return '<script>var ytInitialData = {"items": [' + short + ", " + long_video + "]};</script>"

    script._fetch_page = fake_fetch_page
    printed_text = io.StringIO()
    with contextlib.redirect_stdout(printed_text):
        script.main(["search", "first", "second"])
    lines = printed_text.getvalue().splitlines()
    for kind in ("Shorts", "long videos"):
        is_counted_once = any(line.startswith(f"all together: 1 {kind}, middle value 900 views") for line in lines)
        harness.check(f"the {kind} found twice are one video with its highest number", is_counted_once)
    is_link_printed = any("https://youtu.be/long-1" in line and line.endswith("A story") for line in lines)
    harness.check("a video is printed with its link", is_link_printed)


def test_one_failed_search_keeps_the_views_of_the_others_defect():
    # Defect: YouTube sent one page of 36 without its list of videos, and the views of all other searches were lost.
    # Fix: a page is asked for up to three times, and a search that still fails is named after the others are printed.
    script = _load_script()
    page = ('<script>var ytInitialData = {"shortsLockupViewModel": {"accessibilityText": "A Short, 900 views - play Short"}};'
            '</script>')
    asked_addresses = []

    def fake_fetch_page(address: str) -> str:
        asked_addresses.append(address)
        is_late_page = "late" in address and asked_addresses.count(address) == 2

        return page if "good" in address or is_late_page else "<html></html>"

    script._fetch_page = fake_fetch_page
    printed_text = io.StringIO()
    with contextlib.redirect_stdout(printed_text):
        exit_code = script.main(["search", "good", "late", "broken"])

    lines = printed_text.getvalue().splitlines()
    harness.check("the good search is printed", any(line.startswith("good: 1 Shorts, middle value 900 views") for line in lines))
    harness.check("a page that comes at the second try counts", any(line.startswith("late: 1 Shorts, middle value 900 views") for line in lines))
    harness.check("the failed search is named", any(line.startswith("FAILED broken:") for line in lines))
    broken_requests = [address for address in asked_addresses if "broken" in address]
    harness.check("the failed search was asked for three times", len(broken_requests) == 3)
    harness.check("the command ends with 1", exit_code == 1)


def test_a_command_it_does_not_know_prints_its_usage():
    script = _load_script()
    harness.check("an unknown command ends with 2", script.main(["views", "a song"]) == 2)
