"""A quotation video whose maker skipped a step of the workflow is refused before the build: each step leaves its file beside the
project, and the words check ends on no broken rule."""

import json
import tempfile
from pathlib import Path

from support import harness

import cli
import config
from services import studio_project_service

SPOKEN_SCENE = {"id": "s01-farm", "animations": [{"words": "A saw cut Jack, and he died."}, {"words": ""}]}
PROJECT = {"playbook": "who-is", "videoStyle": "quotation", "scenes": [SPOKEN_SCENE]}
STEPS_BEFORE_THE_VOICE = ("quote-hunt", "select-quotation", "timeline-research", "rank-events", "research-enhancement", "write-story",
                          "script", "validate-script", "script-quality-gate", "script-entertainment", "words-rule-check")
SEARCHED_IN_VAIN = "Recording of the person: none, searched Wikimedia Commons and the Internet Archive for the name"
STEPS_BEFORE_THE_DRAWING =("scene-plan", "words-against-plan", "draw-sketches")
HEARING = ("Script faults: 0\n\n## Last hearing\n\n| Line | What leads here | Follows |\n| --- | --- | --- |\n"
           "| 1. A saw cut Jack, and he died. | the opening | yes |\n")
FIVE_TURNS = "## Improvement 1\n\na\n\n## Critic 1\n\nb\n\n## Improvement 2\n\nc\n\n## Critic 2\n\nd\n\n## Improvement 3\n\ne\n"


def _write_step_files(step_list: tuple[str, ...],
                      words_check: str = "Rules broken: 0",
                      script_gate: str = HEARING,
                      entertainment: str = FIVE_TURNS) -> Path:
    """Give me a project folder that holds a file of each named step."""

    project_dir = Path(tempfile.mkdtemp())
    (project_dir / "flow").mkdir()
    text_dict = {"words-rule-check": words_check, "research-enhancement": SEARCHED_IN_VAIN, "script-quality-gate": script_gate,
                 "script-entertainment": entertainment}
    for step in step_list:
        text = text_dict.get(step, "done")
        (project_dir / "flow" / f"{step}.md").write_text(text, encoding="utf-8")

    return project_dir


def _list_refusals(project_dir: Path,
                   is_voice_only: bool = False,
                   project: dict = PROJECT) -> list[str]:
    return studio_project_service.list_step_file_refusals(project=project, project_dir=project_dir, is_voice_only=is_voice_only)


def test_a_skipped_step_is_refused_by_name_defect():
    # Defect: a quotation video went to the owner with four steps skipped (the event scores, the story, the scene plan and its
    # check), and nothing in the project showed it. Fix: each step leaves its file, and the build refuses a missing one.
    refusal_list = _list_refusals(_write_step_files(("quote-hunt", "script")))
    harness.check("one refusal names every skipped step", len(refusal_list) == 1 and "rank-events" in refusal_list[0]
                  and "write-story" in refusal_list[0] and "words-against-plan" in refusal_list[0], str(refusal_list))
    harness.check("a step that was done is not named", "quote-hunt" not in refusal_list[0], str(refusal_list))


def test_a_video_with_every_step_passes():
    refusal_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE + STEPS_BEFORE_THE_DRAWING))
    harness.check("nothing is refused", refusal_list == [], str(refusal_list))


def test_a_step_may_leave_the_file_its_text_names_defect():
    # Defect: the steps of a discovery video say which file to write (`chosen-discovery.md`), and the build refused all of them, since it
    # looked only for files named after the steps (`choose-discovery.md`).
    step_list = ("quote-note", "select-quotation", "timeline-research", "ranked-events", "research-enhancement", "outline", "script",
                 "script-validation", "script-quality-gate", "script-entertainment", "words-rule-check")
    refusal_list = _list_refusals(_write_step_files(step_list), is_voice_only=True)
    harness.check("a file the workflow says the step writes counts", refusal_list == [], str(refusal_list))
    shared_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE + ("direction", "usable-media")))
    harness.check("a file that several steps write proves none of them", len(shared_list) == 1 and "scene-plan" in shared_list[0]
                  and "words-against-plan" in shared_list[0], str(shared_list))


def test_the_voice_needs_only_the_steps_before_it():
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    harness.check("the voice may be made before the scene plan", _list_refusals(project_dir, is_voice_only=True) == [])
    drawing_list = _list_refusals(project_dir)
    harness.check("the drawing may not", len(drawing_list) == 1 and "scene-plan" in drawing_list[0], str(drawing_list))


def test_a_words_check_with_a_broken_rule_stops_the_voice_defect():
    # Defect: the last words check of a video found 5 broken rules; they were mended and the voice was made with no new check.
    broken_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE, "Round 1. Rules broken: 0\nRules broken: 5 (2 major)"),
                                 is_voice_only=True)
    harness.check("the last count is the one that holds", len(broken_list) == 1 and "5 broken" in broken_list[0], str(broken_list))
    silent_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE, "all good"), is_voice_only=True)
    harness.check("a check with no count is refused", len(silent_list) == 1 and "Rules broken" in silent_list[0], str(silent_list))


def test_a_line_that_nothing_leads_to_stops_the_voice_defect():
    # Defect: a checker wrote three jumps of a script down as warnings ("no link", "follows only loosely") and ended on 0 broken rules, so
    # the voice was made; the owner: "No natural smooth transition / No logical sequence of sentences".
    # Fix: a step of its own hears each final line, and one line that nothing leads to refuses the voice.
    project = {**PROJECT, "scenes": [SPOKEN_SCENE, {"id": "s02-force", "animations": [{"words": "Johnny joined the Air Force."}]}]}

    def list_for(script_gate: str) -> list[str]:
        project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE, script_gate=script_gate)

        return _list_refusals(project_dir, is_voice_only=True, project=project)

    missing_list = list_for("- warning · scene 2 · no link\n\nScript faults: 0")
    harness.check("a gate with no hearing is refused", len(missing_list) == 1 and "Last hearing" in missing_list[0], str(missing_list))
    short_list = list_for(HEARING)
    harness.check("a line nobody heard is named", len(short_list) == 1 and "Johnny joined" in short_list[0], str(short_list))
    jump_list = list_for(f"{HEARING}| 2. Johnny joined the Air Force. | nothing, he is suddenly a soldier | no |\n")
    harness.check("the jump is named", len(jump_list) == 1 and "leads to line(s) 2" in jump_list[0], str(jump_list))
    loose_list = list_for(f"{HEARING}| 2. Johnny joined the Air Force. | only his name | loosely |\n")
    harness.check("a loose link is a jump", len(loose_list) == 1 and "leads to line(s) 2" in loose_list[0], str(loose_list))
    heard_text = f"{HEARING}| 2. Johnny joined the Air Force. | nothing | no |\n\n{HEARING}| 2. Johnny joined the Air Force. | his guilt | yes |\n"
    harness.check("the last hearing is the one that holds", list_for(heard_text) == [], str(list_for(heard_text)))


def test_the_gate_counts_its_faults_and_the_last_count_holds():
    faulty_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE, script_gate=f"{HEARING}\nScript faults: 3"), is_voice_only=True)
    harness.check("three faults refuse the voice", len(faulty_list) == 1 and "3 script fault" in faulty_list[0], str(faulty_list))
    silent_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE, script_gate="all good"), is_voice_only=True)
    harness.check("a gate with no count is refused", len(silent_list) == 1 and "Script faults" in silent_list[0], str(silent_list))


def test_words_changed_after_the_hearing_refuse_the_voice():
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    changed_project = {**PROJECT, "scenes": [{"id": "s01-farm", "animations": [{"words": "A saw hurt Jack, and he died."}]}]}
    changed_list = _list_refusals(project_dir, is_voice_only=True, project=changed_project)
    harness.check("one changed word is named with its line", len(changed_list) == 1 and "A saw hurt Jack" in changed_list[0], str(changed_list))
    cut_project = {**PROJECT, "scenes": [{"id": "s01-farm", "animations": [{"words": "A saw cut Jack,"}]}]}
    cut_list = _list_refusals(project_dir, is_voice_only=True, project=cut_project)
    harness.check("a line cut after the hearing is named", len(cut_list) == 1 and "and he died" in cut_list[0], str(cut_list))
    split_project = {**PROJECT, "scenes": [{"id": "s01-farm", "animations": [{"words": "\"A saw cut Jack,"}, {"words": "and he died.\""}]}]}
    split_list = _list_refusals(project_dir, is_voice_only=True, project=split_project)
    harness.check("the same words over two animations were heard", split_list == [], str(split_list))


def test_a_script_no_critic_heard_twice_is_refused():
    one_round = _write_step_files(STEPS_BEFORE_THE_VOICE, entertainment="## Improvement 1\n\na\n\n## Critic 1\n\nb\n\n## Improvement 2\n\nc")
    one_round_list = _list_refusals(one_round, is_voice_only=True)
    harness.check("the missing turns are named", len(one_round_list) == 1 and "Critic 2, Improvement 3" in one_round_list[0], str(one_round_list))
    turned_text = "## Critic 1\n\n## Improvement 1\n\n## Improvement 2\n\n## Critic 2\n\n## Improvement 3\n"
    turned_list = _list_refusals(_write_step_files(STEPS_BEFORE_THE_VOICE, entertainment=turned_text), is_voice_only=True)
    harness.check("a critic before the first improvement is refused", len(turned_list) == 1 and "another order" in turned_list[0], str(turned_list))


def test_an_empty_file_is_a_skipped_step():
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    (project_dir / "flow" / "rank-events.md").write_text(" \n", encoding="utf-8")
    refusal_list = _list_refusals(project_dir, is_voice_only=True)
    harness.check("the empty file's step is named", len(refusal_list) == 1 and "rank-events" in refusal_list[0], str(refusal_list))


def test_every_style_of_the_playbook_keeps_its_step_files():
    for video_style in ("who-is-actor", "who-is-singer", "who-is-place", "who-is-politician"):
        refusal_list = _list_refusals(Path(tempfile.mkdtemp()), project={**PROJECT, "videoStyle": video_style})
        harness.check(f"a skipped step of a {video_style} video is refused", len(refusal_list) == 1 and "rank-events" in refusal_list[0],
                      str(refusal_list))


def test_a_new_version_of_a_finished_video_needs_no_step_files():
    project_dir = _write_step_files(())
    version_file = project_dir / "flow" / "version-of.md"
    version_file.write_text("full/video-1.mp4\n", encoding="utf-8")
    harness.check("a finished video that is not there frees nothing", len(_list_refusals(project_dir)) == 1)
    (project_dir / "full").mkdir()
    (project_dir / "full" / "video-1.mp4").write_bytes(b"video")
    harness.check("a version of a video that is there passes", _list_refusals(project_dir) == [], str(_list_refusals(project_dir)))


def test_the_voice_of_a_version_waits_for_the_first_voice_only_defect():
    # Defect: the voice of a video's second version was refused until the first video was drawn and joined, so the machine that
    # speaks stood idle for the whole drawing.
    # Fix: with only the voice asked for, a first video whose narration is spoken is enough; the drawing still needs its file.
    project_dir = _write_step_files(())
    (project_dir / "flow" / "version-of.md").write_text("full/video-1.mp4\n", encoding="utf-8")
    run_folder = project_dir / "full" / "video-1"
    run_folder.mkdir(parents=True)
    harness.check("a first video with no spoken narration frees nothing", len(_list_refusals(project_dir, is_voice_only=True)) == 1)
    (run_folder / "03_timing.json").write_text("{}", encoding="utf-8")
    voice_refusal_list = _list_refusals(project_dir, is_voice_only=True)
    harness.check("the voice may be made once the first one is spoken", voice_refusal_list == [], str(voice_refusal_list))
    harness.check("the drawing still waits for the finished video", len(_list_refusals(project_dir)) == 1)


def test_a_quotation_video_plays_a_free_recording_of_its_person_defect():
    # Defect: a quotation video held no sound and no film of the actor, and nobody had written down whether one was searched;
    # the owner: when an audio or video clip of the person is available, it must be in the video.
    # Fix: the research step's file names the recording found or where it was searched, and the build refuses a video without it.
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    research_file = project_dir / "flow" / "research-enhancement.md"
    research_file.write_text("Ten photos found.", encoding="utf-8")
    harness.check("a search nobody wrote down is refused", any("Recording of the person" in line
                                                                for line in _list_refusals(project_dir, is_voice_only=True)))
    research_file.write_text("- Recording of the person: none", encoding="utf-8")
    harness.check("\"none\" with no place searched is refused", any("not where" in line for line in _list_refusals(project_dir, is_voice_only=True)))
    research_file.write_text("- Recording of the person: none, searched Commons and DVIDS for his name", encoding="utf-8")
    harness.check("a search that found none passes", _list_refusals(project_dir, is_voice_only=True) == [])
    research_file.write_text("Recording of the person: `media/2014-panel.mp4`, CC BY", encoding="utf-8")
    refusal_list = _list_refusals(project_dir, is_voice_only=True)
    harness.check("a recording left out of the video is refused by name", len(refusal_list) == 1 and "2014-panel.mp4" in refusal_list[0],
                  str(refusal_list))
    playing_project = {**PROJECT, "scenes": [SPOKEN_SCENE, {"data": {"src": "resource:2014-panel.mp4@3-9"}}]}
    harness.check("a recording in a scene passes", _list_refusals(project_dir, is_voice_only=True, project=playing_project) == [])


def test_a_singers_free_song_goes_on_as_the_background_music_defect():
    # Defect: a tenor's video played his own aria for one scene, then went back to music made for the video; the owner: "the first
    # time you play it in the video, just leave it and make it converted to background music".
    # Fix: the research step's file names the person's free music, and the build refuses a video that does not play it as its music.
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    research_file = project_dir / "flow" / "research-enhancement.md"
    research_file.write_text("Recording of the person: media/aria.mp3\n- Music of the person: `media/aria.mp3`, 1920, free · YouTube test: "
                             "not blocked https://www.youtube.com/watch?v=abc", encoding="utf-8")
    project = {**PROJECT, "scenes": [SPOKEN_SCENE, {"animations": [{"recording": "resource:aria.mp3@10-20"}]}]}
    refusal_list = _list_refusals(project_dir, is_voice_only=True, project=project)
    harness.check("a song played once and left is refused by name", len(refusal_list) == 1 and "aria.mp3" in refusal_list[0]
                  and "musicRecordings" in refusal_list[0], str(refusal_list))
    going_on = {**project, "musicRecordings": ["resource:aria.mp3"]}
    harness.check("a song that goes on passes", _list_refusals(project_dir, is_voice_only=True, project=going_on) == [],
                  str(_list_refusals(project_dir, is_voice_only=True, project=going_on)))


def test_a_song_nobody_tested_on_youtube_is_refused_defect():
    # Defect: a singer's record from the 1920s was free by its age, and a company claims it on YouTube: both uploads of the video were
    # blocked in every country, and nobody had asked YouTube about the song before.
    # Fix: the song's line says that a private test of it was not blocked, and the build refuses a song with no such test.
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    research_file = project_dir / "flow" / "research-enhancement.md"
    project = {**PROJECT, "musicRecordings": ["resource:aria.mp3"], "scenes": [SPOKEN_SCENE, {"animations": [{"recording": "resource:aria.mp3@10-20"}]}]}
    research_file.write_text("Recording of the person: media/aria.mp3\nMusic of the person: media/aria.mp3, 1920, free by age", encoding="utf-8")
    refusal_list = _list_refusals(project_dir, is_voice_only=True, project=project)
    harness.check("an untested song is refused by name, with the command", len(refusal_list) == 1 and "aria.mp3" in refusal_list[0]
                  and "test-sound" in refusal_list[0], str(refusal_list))
    research_file.write_text("Recording of the person: none, searched Commons for her name\n"
                             "Music of the person: none, aria.mp3 is blocked on YouTube", encoding="utf-8")
    harness.check("a blocked song left out passes", _list_refusals(project_dir, is_voice_only=True) == [],
                  str(_list_refusals(project_dir, is_voice_only=True)))


def test_every_style_about_a_person_plays_a_free_recording_of_them_defect():
    # Defect: only a quotation video was refused without a film of its person; an actor's or a singer's video was built with
    # photos alone, and nobody had to say where a film was searched. The owner: "Try to embed videos from the main character".
    # Fix: the playbook asks for it, so every style about a person does, and only a video about a place does not.
    project_dir = _write_step_files(STEPS_BEFORE_THE_VOICE)
    (project_dir / "flow" / "research-enhancement.md").write_text("Ten photos found.", encoding="utf-8")
    for video_style in ("quotation", "who-is-actor", "who-is-actor_long_15", "who-is-singer", "who-is-politician"):
        refusal_list = _list_refusals(project_dir, is_voice_only=True, project={**PROJECT, "videoStyle": video_style})
        harness.check(f"a {video_style} video with no word on a film is refused",
                      any("Recording of the person" in line for line in refusal_list), str(refusal_list))
    for video_style in ("who-is-place", "who-is-place_long_15"):
        refusal_list = _list_refusals(project_dir, is_voice_only=True, project={**PROJECT, "videoStyle": video_style})
        harness.check(f"a {video_style} video has no person to film",
                      not any("Recording of the person" in line for line in refusal_list), str(refusal_list))


def test_an_agents_video_with_a_newspaper_clipping_is_refused_defect():
    # Defect: five quotation videos went to the owner with a newspaper clipping laid on a photo, a picture on a picture; the planner
    # was never offered that tool, but a project an agent wrote by hand was built with it.
    # Fix: an agent's build names each scene made with a tool only a person picks. The page's build, a person's, asks nothing.
    project = {**PROJECT, "scenes": [{"id": "s01-words", "template": "transcript_quote"}, {"id": "s05-critic", "template": "clipping_photo"}]}
    refusal_list = studio_project_service.list_worker_tool_refusals(project)
    harness.check("the clipping's scene is refused by name", len(refusal_list) == 1 and "s05-critic" in refusal_list[0]
                  and "clipping_photo" in refusal_list[0], str(refusal_list))
    harness.check("the refusal says what to use", "year_ruler" in "".join(refusal_list), str(refusal_list))
    plain_project = {**PROJECT, "scenes": project["scenes"][:1]}
    harness.check("a video without it passes", studio_project_service.list_worker_tool_refusals(plain_project) == [])


def test_an_agents_video_with_the_brush_is_refused_defect():
    # Defect: a quotation Short circled things with the brush though the owner had sent the brush back in earlier videos; the rule still
    # allowed it for a tenth of a video.
    # Fix: the brush is a tool only a person picks: an agent's build names its scene and says what to use in its place.
    project = {**PROJECT, "scenes": [{"id": "s01-words", "template": "transcript_quote"}, {"id": "s06-years", "template": "brush_photo"}]}
    refusal_list = studio_project_service.list_worker_tool_refusals(project)
    harness.check("the brush's scene is refused by name", len(refusal_list) == 1 and "s06-years" in refusal_list[0]
                  and "brush_photo" in refusal_list[0], str(refusal_list))
    harness.check("the refusal says what to use", "spotlight_photo" in "".join(refusal_list), str(refusal_list))


def test_no_style_template_holds_a_brush_scene_defect():
    # Defect: six templates a new video starts from held a brush scene, so each new video of the style took the brush along.
    template_file_list = sorted((config.AGENT_CONTEXT_DIR / "styles" / "examples").rglob("template/project.json"))
    harness.check("the templates are found", len(template_file_list) >= 6, str(len(template_file_list)))
    for template_file in template_file_list:
        scene_list = json.loads(template_file.read_text(encoding="utf-8"))["scenes"]
        harness.check(f"no brush in {template_file.relative_to(config.AGENT_CONTEXT_DIR)}",
                      [scene["id"] for scene in scene_list if scene["template"] == "brush_photo"] == [])


def test_other_playbooks_and_the_page_ask_for_no_step_files():
    empty_dir = Path(tempfile.mkdtemp())
    harness.check("a project with no playbook passes", _list_refusals(empty_dir, project={}) == [])
    harness.check("a playbook that keeps none passes", _list_refusals(empty_dir, project={"playbook": "teaching"}) == [])
    parser = cli.build_parser()
    harness.check("the page's build says so", parser.parse_args(["build", "--project", "p.json", "--from-page"]).is_from_page is True)
    harness.check("an agent's build does not", parser.parse_args(["build", "--project", "p.json"]).is_from_page is False)
