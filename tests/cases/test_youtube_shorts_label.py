"""A video is never labelled "Shorts" in its title, its description or its tags: YouTube makes a tall video under 3
minutes a Short by itself. The upload script refuses an upload or an update that carries the label, and the Short
descriptions the program writes no longer carry it."""

import importlib.util
import os
from pathlib import Path
from unittest import mock

from support import harness

SCRIPTS_DIR = Path(__file__).resolve().parents[2] / "scripts"          # the upload script and the description script
DESCRIPTION_WITH_VOICE = "A test of two models.\n\nNarrator voice: none\n\n#LLM #AI\n"  # the line the upload script asks for


def _load_script(name: str):
    """Give me a script of `scripts/` loaded as a module; its Google libraries are the repository environment's."""

    spec = importlib.util.spec_from_file_location(f"{name}_under_test", SCRIPTS_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    return module


class FakeYouTube:
    """Stands in for the YouTube client: it holds the video's current snippet and keeps every update sent to it."""

    def __init__(self, current_tag_list: list[str]):
        self.current_snippet = {"title": "Old title", "description": "Old description", "categoryId": "28",
                                "tags": current_tag_list}
        self.update_call_list = []

    def videos(self):
        return self

    def list(self, **kwargs):
        return self

    def execute(self):
        return {"items": [{"snippet": self.current_snippet}]}

    def update(self, **kwargs):
        self.update_call_list.append(kwargs)

        return self


def _find_refusal(function, **kwargs) -> str:
    """Give me the refusal text the call ended with, or an empty text when it went through."""

    try:
        function(**kwargs)
    except SystemExit as stop:
        return str(stop.code)

    return ""


def test_a_shorts_label_is_found_in_the_title_the_description_and_the_tags():
    upload_script = _load_script("youtube_upload")
    label_case_list = (
        ("a title ending in #Shorts", {"title": "Which wins? #Shorts", "description": "text", "tag_list": ["LLM"]}),
        ("a title with #shorts in small letters", {"title": "#shorts Which wins?", "description": "text", "tag_list": []}),
        ("a description with #Shorts among other hashtags", {"title": "Which wins?", "description": "text\n\n#Shorts #LLM #AI",
                                                             "tag_list": ["LLM"]}),
        ("the tag Shorts", {"title": "Which wins?", "description": "text", "tag_list": ["Chuck Norris", "Shorts"]}),
        ("the tag shorts in small letters", {"title": "Which wins?", "description": "text", "tag_list": ["shorts"]}),
        ("the tag #Shorts", {"title": "Which wins?", "description": "text", "tag_list": ["#Shorts"]}),
        ("the tag Short", {"title": "Which wins?", "description": "text", "tag_list": [" Short "]}),
    )
    for name, call in label_case_list:
        refusal = _find_refusal(upload_script.require_no_shorts_label, **call)
        harness.check(f"{name} is refused", "Shorts" in refusal, refusal)
        harness.check(f"{name}: the refusal says YouTube makes the video a Short by itself",
                      "3 minutes" in refusal and "by itself" in refusal and "takes space" in refusal, refusal)

    # the lookalikes the rule must leave alone: the word in a sentence, another hashtag, another tag
    spared_case_list = (
        ("the word Shorts in a sentence", {"title": "How the YouTube Shorts player crops a video",
                                           "description": "The safe frame of the Shorts player.", "tag_list": ["LLM"]}),
        ("a hashtag that only starts with the word", {"title": "A video", "description": "#shortfilm #shortstop",
                                                      "tag_list": ["short film", "Shortcut", "LLM"]}),
        ("the tags and hashtags the Short descriptions keep", {"title": "A video", "description": "#LLM #AI",
                                                               "tag_list": ["HotRod", "Strata", "local LLM"]}),
    )
    for name, call in spared_case_list:
        refusal = _find_refusal(upload_script.require_no_shorts_label, **call)
        harness.check(f"{name} goes through", refusal == "", refusal)


def test_a_description_over_youtubes_limit_is_refused_before_it_is_sent_defect():
    # Defect: a 4,562-character description got the disclaimer added, passed 5,000 characters, and YouTube answered only
    # "invalid video description" after the whole upload.
    upload_script = _load_script("youtube_upload")
    with mock.patch.dict(os.environ, {"YT_CHECKED": "yes"}):
        too_long = _find_refusal(upload_script._require_checked_description, title="T", description="x" * 5001)
        at_limit = _find_refusal(upload_script._require_checked_description, title="T", description="x" * 5000)
    harness.check("a description of 5,001 characters is refused, naming the limit", "5000" in too_long, too_long)
    harness.check("a description of 5,000 characters goes through", at_limit == "", at_limit)


def test_a_title_over_youtubes_limit_is_refused_before_it_is_sent_defect():
    # Defect: a 113-character title went up with the whole video, and YouTube answered only "invalid or empty video
    # title" after the upload. The fix refuses a title over 100 characters on the first run, before anything is sent.
    upload_script = _load_script("youtube_upload")
    with mock.patch.dict(os.environ, {"YT_CHECKED": "yes"}):
        too_long = _find_refusal(upload_script._require_checked_description, title="x" * 101, description="D")
        at_limit = _find_refusal(upload_script._require_checked_description, title="x" * 100, description="D")
    harness.check("a title of 101 characters is refused, naming the limit", "100" in too_long, too_long)
    harness.check("a title of 100 characters goes through", at_limit == "", at_limit)


def test_a_tall_video_of_three_minutes_or_more_is_refused_since_it_would_not_be_a_short_defect():
    # Defect: a tall video of 182 s went up as a normal video; the owner wanted to see it as a Short.
    upload_script = _load_script("youtube_upload")
    long_tall = _find_refusal(upload_script.require_short_length, width=1080, height=1920, seconds=182.2)
    short_tall = _find_refusal(upload_script.require_short_length, width=1080, height=1920, seconds=177.7)
    long_wide = _find_refusal(upload_script.require_short_length, width=1920, height=1080, seconds=600.0)
    harness.check("a tall video of 182 s is refused", "182.2" in long_tall, long_tall)
    harness.check("a tall video of 177.7 s and a wide video of 10 minutes go through", short_tall == "" and long_wide == "",
                  short_tall + long_wide)


def test_an_upload_with_a_shorts_label_is_refused_before_it_reaches_youtube_defect():
    # The defect: an upload sent "#Shorts" in the title and the description and "Shorts" among the tags, which only takes
    # space. The fix: the upload is refused with a message before the script asks YouTube for anything.
    upload_script = _load_script("youtube_upload")
    reached_youtube = mock.Mock(side_effect=AssertionError("the upload reached YouTube"))
    with mock.patch.object(upload_script, "build", reached_youtube), \
            mock.patch.object(upload_script, "read_credentials", reached_youtube), \
            mock.patch.dict(os.environ, {"YT_CHECKED": "yes"}):
        for name, title, tag_list, description in (
                ("a title with #Shorts", "Which wins? #Shorts", ["LLM"], DESCRIPTION_WITH_VOICE),
                ("a description with #Shorts", "Which wins?", ["LLM"], DESCRIPTION_WITH_VOICE + "#Shorts\n"),
                ("the tag Shorts", "Which wins?", ["LLM", "Shorts"], DESCRIPTION_WITH_VOICE)):
            with mock.patch.object(upload_script, "TAGS", tag_list):
                refusal = _find_refusal(upload_script.upload, video=Path("video.mp4"), title=title,
                                        description=description, privacy="private")
            harness.check(f"an upload with {name} is refused", "by itself" in refusal and "Shorts" in refusal, refusal)
        with mock.patch.object(upload_script, "TAGS", ["LLM"]):
            try:
                upload_script.upload(video=Path("video.mp4"), title="Which wins?", description=DESCRIPTION_WITH_VOICE,
                                     privacy="private")
            except AssertionError as reached:          # the stand-in's stop: the upload went on to YouTube
                harness.check("an upload with no label goes on to YouTube", "reached YouTube" in str(reached), str(reached))
            else:
                harness.check("an upload with no label goes on to YouTube", False, "the upload did not reach YouTube")


def test_an_update_with_a_shorts_label_is_refused_before_it_changes_the_video_defect():
    # The defect: an update could put "#Shorts" back into a video's title, description or tags, or resend the "Shorts"
    # tag the video already had. The fix: the update is refused, and the video on YouTube is left as it is.
    upload_script = _load_script("youtube_upload")
    fake_youtube = FakeYouTube(current_tag_list=["Chuck Norris", "Shorts"])
    with mock.patch.object(upload_script, "build", lambda *args, **kwargs: fake_youtube), \
            mock.patch.object(upload_script, "read_credentials", lambda: None), \
            mock.patch.dict(os.environ, {"YT_CHECKED": "yes"}):
        os.environ.pop("YT_TAGS", None)
        refusal_of_kept_tags = _find_refusal(upload_script.update, video_id="abc", title="Who is Chuck Norris?",
                                             description=DESCRIPTION_WITH_VOICE)
        refusal_of_title = _find_refusal(upload_script.update, video_id="abc", title="Who is Chuck Norris? #Shorts",
                                         description=DESCRIPTION_WITH_VOICE)
        os.environ["YT_TAGS"] = "Chuck Norris, martial arts"
        with mock.patch.object(upload_script, "TAGS", ["Chuck Norris", "martial arts"]):
            refusal_of_new_tags = _find_refusal(upload_script.update, video_id="abc", title="Who is Chuck Norris?",
                                                description=DESCRIPTION_WITH_VOICE)
    harness.check("an update that would resend the video's own Shorts tag is refused",
                  "by itself" in refusal_of_kept_tags, refusal_of_kept_tags)
    harness.check("an update with #Shorts in the title is refused", "by itself" in refusal_of_title, refusal_of_title)
    harness.check("an update with new tags and no label is sent", refusal_of_new_tags == "", refusal_of_new_tags)
    harness.check("only the update with no label reached YouTube", len(fake_youtube.update_call_list) == 1,
                  str(fake_youtube.update_call_list))
    sent_snippet = fake_youtube.update_call_list[0]["body"]["snippet"]
    harness.check("the update sent the new tags, with no Shorts among them", sent_snippet["tags"] == ["Chuck Norris", "martial arts"],
                  str(sent_snippet))


def test_the_short_descriptions_and_titles_the_program_writes_carry_no_shorts_label_defect():
    # The defect: the Short titles ended in "#Shorts" and the Short descriptions in "#Shorts #LLM #AI", a label that
    # takes space on a video YouTube already shows as a Short. The fix: both are written without it, the other hashtags kept.
    upload_script = _load_script("youtube_upload")
    description_script = _load_script("youtube_description")
    project = {"scenes": [{"title": "The two models"}, {"title": "The results"}]}
    timing = [{"duration": 12.0}, {"duration": 20.0}]
    text_dict = {"the benchmarking Short's title": description_script.SHORT_TITLE,
                 "the two-model Short's title": description_script.TWO_SHORT_TITLE,
                 "the benchmarking Short's description": description_script.build_short(project=project, timing=timing),
                 "the two-model Short's description": description_script.build_two_short(project=project, timing=timing)}
    for name, text in text_dict.items():
        refusal = _find_refusal(upload_script.require_no_shorts_label, title=text, description=text, tag_list=[])
        harness.check(f"{name} carries no Shorts label", refusal == "", refusal)
    harness.check("the Short descriptions keep their other hashtags",
                  text_dict["the benchmarking Short's description"].rstrip().endswith("#LLM #AI")
                  and text_dict["the two-model Short's description"].rstrip().endswith("#LLM #AI"))
    all_tag_list = description_script.TAGS + description_script.TWO_TAGS + description_script.SPEED_TAGS
    harness.check("none of the tag lists the program holds names Shorts",
                  _find_refusal(upload_script.require_no_shorts_label, title="", description="", tag_list=all_tag_list) == "")
