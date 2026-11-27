"""A script character can be shown by one of the presenter faces: it talks in a round clip of its own while the character
speaks, in the face's own voice, at a place the drawing leaves free. The face model (FlashHead) is faked: no test loads
it. The owner asked for "talking real-person avatars" for a language lesson's native speaker, and no bouncing drawn
people."""

import json
import logging
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from PIL import Image

from support import fixtures as fx
from support import harness

import config
from agent_client.attempt_budget import AttemptBudget
from cases import test_presenter
from cases import test_presenter_layout
from cases import test_video_validators
from graph.nodes import finalize_run_node
from models import output_contract
from models import video_format
from models.assembly_settings import AssemblySettings
from models.image_model_spec import MachineStateSnapshot
from models.run_context import RunContext
from models.run_identity import RunIdentity
from prompts import final_review_messages
from prompts import script_messages
from prompts import visual_messages
from schemas.script_record import ScriptCharacter
from schemas.visual_spec import VisualSpec
from services import character_face_service
from services import image_generation_service
from services import media_probe_service
from services import presenter_place_service
from services import presenter_service
from services import run_input_service
from services import scene_render_service
from services import timeline_compile_service
from services import tts_service
from services import video_assembly_service
from services import video_format_service
from services.ignore_list_service import IgnoreList
from services.run_store_service import RunStore
from validators import script_validator

RATE = 24000
SCENE_S = 2.0
MAN = {"id": "jonas", "name": "Jonas", "voice": "male", "language": "de", "face": "young-man-finn"}
WOMAN = {"id": "mia", "name": "Mia", "voice": "female", "face": "young-woman-zoe"}
ANIMATION_SAMPLES = {1: 0.5, 2: 0.25}                              # an animation's value in its WAV, by the animation's number


def _build_scene_timing(root: Path,
                        slug: str = "s02-a") -> dict:
    """A 2 s scene of three animations: the narrator, Jonas and Mia, each animation a WAV of its own value, laid in the scene's
    WAV with silence between."""

    audio_dir = root / "03_audio" / slug
    audio_dir.mkdir(parents=True)
    scene = np.zeros(int(RATE * SCENE_S), dtype=np.float32)
    animations = []
    for index, (speaker, start, value) in enumerate((("narrator", 0.0, 0.5), ("jonas", 0.7, 0.25), ("mia", 1.4, 0.125)),
                                                    start=1):
        samples = np.full(int(RATE * 0.5), value, dtype=np.float32)
        soundfile.write(audio_dir / f"animation-{index:02d}.wav", samples, RATE)
        scene[int(RATE * start):int(RATE * start) + len(samples)] = samples
        animations.append({"index": index, "start": start, "end": start + 0.5, "text": f"Animation {index}.", "speaker": speaker,
                      "audio": f"03_audio/{slug}/animation-{index:02d}.wav"})
    soundfile.write(audio_dir / "scene.wav", scene, RATE)

    return {"slug": slug, "duration": SCENE_S, "sampleRate": RATE, "audio": f"03_audio/{slug}/scene.wav",
            "animations": animations}


def test_a_character_with_a_face_speaks_in_that_face_s_voice_defect():
    # Defect: a script character's voice was the next free voice of its `voice` kind, whatever picture showed it, so a
    # man's face would have spoken with a woman's voice. Fix: an English character speaks in its face's own Kokoro
    # voice, and a character of another language in that language's voice of the face's sex.
    looks = presenter_service.find_face_looks([MAN, WOMAN])
    harness.check("the faces' looks name their sex and voice",
                  looks == {"young-man-finn": {"sex": "male", "voice_id": "bm_lewis"},
                            "young-woman-zoe": {"sex": "female", "voice_id": "af_nova"}}, str(looks))
    english = tts_service.find_speaker_voices(characters=[{**MAN, "language": ""}, WOMAN], language="en",
                                              face_looks=looks)
    harness.check("an English man and woman speak with Finn's and Zoe's own voices",
                  english["jonas"] == "bm_lewis" and english["mia"] == "af_nova", str(english))
    german = tts_service.find_speaker_voices(characters=[{**WOMAN, "language": "de"}], language="en", face_looks=looks)
    harness.check("a German character with a woman's face speaks in the German woman's voice",
                  german["mia"] == config.settings.narration.character_voices["de"]["female"][0], str(german))
    german_man = tts_service.find_speaker_voices(characters=[MAN], language="en", face_looks=looks)
    harness.check("a German character with a man's face speaks in the German man's voice, not the woman's",
                  german_man["jonas"] == tts_service.find_voice("de")[1]
                  and german_man["jonas"] != config.settings.narration.character_voices["de"]["female"][0],
                  str(german_man))
    unseen = tts_service.find_speaker_voices(characters=[{"id": "x", "name": "X", "voice": "male"}], language="en")
    harness.check("a character with no face keeps the voice of its kind, and the narrator's voice is its own",
                  unseen["x"] == config.settings.narration.character_voices["en"]["male"][0], str(unseen))


def test_a_scene_names_the_characters_who_speak_in_it_and_cuts_each_one_s_sound_defect():
    # Defect: a face clip made from the whole scene's audio would move the lips on the narrator's words too. Fix: each
    # character's clip is made from a copy of the scene's audio that is silent except where that character speaks.
    root = Path(tempfile.mkdtemp())
    timing = _build_scene_timing(root)
    speaking = character_face_service.list_scene_characters(character_list=[MAN, WOMAN, {"id": "ayse", "name": "Ayse",
                                                                                         "voice": "female"}],
                                                            scene_timing=timing)
    harness.check("the speaking characters with a face are named in the script's order",
                  [(entry["id"], entry["face"]) for entry in speaking]
                  == [("jonas", "young-man-finn"), ("mia", "young-woman-zoe")], str(speaking))
    harness.check("a character with a face who says no animation of the scene is not named",
                  character_face_service.list_scene_characters(character_list=[WOMAN],
                                                               scene_timing={**timing, "animations": timing["animations"][:2]})
                  == [], "")
    target = character_face_service.build_character_audio(scene_timing=timing, character_id="jonas",
                                                          output_root=root, target=root / "audio" / "jonas.wav")
    samples, rate = soundfile.read(target, dtype="float32")
    scene_samples, _ = soundfile.read(root / timing["audio"], dtype="float32")
    spoken = slice(int(RATE * 0.7), int(RATE * 1.2))
    harness.check("the character's sound is as long as the scene's", len(samples) == len(scene_samples) and rate == RATE,
                  f"{len(samples)} {len(scene_samples)}")
    harness.check("the character's own animation is there unchanged", np.allclose(samples[spoken], 0.25), str(samples[spoken][:3]))
    silent = np.concatenate([samples[:spoken.start], samples[spoken.stop:]])
    harness.check("every other moment, the narrator's and Mia's words included, is silent", not silent.any(),
                  f"loudest {abs(silent).max()}")


def test_a_script_face_that_is_unknown_the_presenter_s_shared_or_of_the_other_sex_is_refused_defect():
    # Defect: the script had no field for a character's face, so no character could talk on screen. Fix: a character's
    # `face` must name a face of the library, not the presenter's, not another character's, and of the sex its
    # `voice` says.
    lines = ["Say it.", "Ich.", "Du."]
    speakers = ["narrator", "jonas", "mia"]

    def judge(characters: list[dict]) -> set[str]:
        return test_video_validators._judge_script("video", lines, characters, speakers)

    harness.check("a man with a man's face and a woman with a woman's pass", judge([MAN, WOMAN]) == set(),
                  str(judge([MAN, WOMAN])))
    harness.check("a face that is no face of the library is refused",
                  judge([{**MAN, "face": "nobody"}, WOMAN]) == {"SCRIPT_FACE"}, str(judge([{**MAN, "face": "nobody"}])))
    harness.check("two characters with one face are refused", judge([MAN, {**WOMAN, "face": "young-man-finn"}])
                  == {"SCRIPT_FACE"}, "")
    harness.check("a man's voice on a woman's face is refused", judge([{**MAN, "face": "young-woman-zoe"}, WOMAN])
                  == {"SCRIPT_FACE"}, "")
    paths = test_video_validators._build_outline_folder("video", [test_video_validators._build_scene(1, "body", 10)],
                                                        10.0)
    outline_path = Path(paths.loop_items)
    outline = json.loads(outline_path.read_text(encoding="utf-8"))
    outline["presenter"] = "young-man-finn"
    outline_path.write_text(json.dumps(outline), encoding="utf-8")
    (Path(paths.output_root) / output_contract.INPUT_FILE).write_text(
        json.dumps({**json.loads((Path(paths.output_root) / output_contract.INPUT_FILE).read_text(encoding="utf-8")),
                    "presenter": "young-woman", "isPresenterGiven": False}), encoding="utf-8")
    (Path(paths.output_root) / output_contract.SCRIPT_FILE).write_text(json.dumps(
        {"characters": [MAN], "scenes": [{"id": "s01-order-path", "animations": [
            {"text": "Say it now.", "cue": "a card", "speaker": "narrator"}]}]}), encoding="utf-8")
    report =script_validator.validate_script_file(paths, run_input_service.read_run_input(paths.output_root))
    harness.check("the face the planner chose for the presenter is refused for a character",
                  harness.codes(report) == {"SCRIPT_FACE"}, report.render_summary())


def test_the_scriptwriter_is_offered_the_faces_but_never_the_presenter_s_own_defect():
    # Defect: the scriptwriter was never told which faces exist, so it could not give a character one. Fix: its
    # request lists every face with its line and sex, and names the presenter's own face as the narrator's.
    menu = presenter_service.list_character_face_menu(excluded_face="young-woman")
    names = [name for name, _line in menu]
    harness.check("the presenter's face is not offered, every other face on the menu is",
                  "young-woman" not in names and "young-man-finn" in names and len(names) == len(
                      presenter_service.list_face_menu()) - 1, str(names))
    harness.check("each line says the face's sex", all(line.endswith("[male]") or line.endswith("[female]")
                                                       for _name, line in menu), str(menu))
    run_input = {"outputKind": "video", "presenter": "young-woman", "isPresenterGiven": True}
    text = script_messages._render_character_faces(run_input=run_input, outline={})
    harness.check("the request lists a face and names the presenter's face as the narrator's",
                  "  - young-man-finn: " in text and "`young-woman` belongs to the narrator" in text, text[-300:])
    harness.check("a silent video's request lists no faces",
                  script_messages._render_character_faces(run_input={**run_input, "outputKind": "silent"}, outline={})
                  == "", "")
    harness.check("the schema carries the face", "face" in ScriptCharacter.model_fields, str(ScriptCharacter.model_fields))


def test_a_face_the_owner_marked_for_enhancement_is_offered_to_no_worker_defect():
    # Defect: the owner found Malik too AI-made, and every worker could still choose him (he was drawn again and the
    # mark taken off; the test marks Finn instead). Fix: a face whose credits
    # carry `needs_enhancement` is left out of the planner's and the scriptwriter's menus; `--presenter` still takes it.
    real_read_face_credit = presenter_service._read_face_credit

    def read_with_finn_marked(name: str) -> dict:
        credit = real_read_face_credit(name)
        return {**credit, "needs_enhancement": "looks too AI-made"} if name == "young-man-finn" else credit

    presenter_service._read_face_credit = read_with_finn_marked
    try:
        planner_names = [name for name, _line in presenter_service.list_face_menu()]
        character_names = [name for name, _line in
                           presenter_service.list_character_face_menu(excluded_face="young-woman")]
    finally:
        presenter_service._read_face_credit = real_read_face_credit
    harness.check("a marked face is not on the planner's menu", "young-man-finn" not in planner_names
                  and "young-man-kenji" in planner_names, str(planner_names))
    harness.check("a marked face is not on the scriptwriter's menu", "young-man-finn" not in character_names,
                  str(character_names))
    harness.check("a marked face can still be named", "young-man-finn" in presenter_service.list_face_names(), "")


def test_the_character_faces_stand_big_under_the_title_row_clear_of_the_presenter_in_a_tall_scene():
    video = config.settings.video
    settings = config.settings.presenter
    one = presenter_place_service.find_character_face_places(video=video, is_tall=True, face_count=1, has_presenter=True)
    harness.check("one face is centred and as big as the setting says",
                  one == [((video.shorts_width - settings.shorts_character_side_px) // 2,
                           settings.shorts_character_top_px, settings.shorts_character_side_px)], str(one))
    three = presenter_place_service.find_character_face_places(video=video, is_tall=True, face_count=3,
                                                               has_presenter=True)
    harness.check("three faces stand side by side inside the screen without touching",
                  all(a[0] + a[2] + settings.shorts_character_gap_px <= b[0] for a, b in zip(three, three[1:]))
                  and three[0][0] >= 0 and three[-1][0] + three[-1][2] <= video.shorts_width, str(three))
    arguments = dict(format_name=video_format.SHORTS, kind_name="video", template="funnel",
                     character_list=[{"id": "jonas", "face": "young-man-finn"}])
    faces = presenter_place_service.find_scene_character_faces(**arguments)
    presenter_face = presenter_place_service.find_scene_presenter_face(presenter="young-woman", format_name="shorts",
                                                                       kind_name="video", template="funnel")
    face = faces["faces"][0]
    harness.check("the face is under the presenter's small face and the title row, and the drawing starts under it",
                  face["top"] >= presenter_face["bottom"] and faces["contentTop"] > face["bottom"]
                  and face["bottom"] - face["top"] >= 360, str(faces))
    for template in ("title", "hosts"):
        harness.check(f"a tall `{template}` scene gets no character face",
                      presenter_place_service.find_scene_character_faces(**{**arguments, "template": template}) is None)
    harness.check("a wide scene gets none of its own (its faces join the presenter's box)",
                  presenter_place_service.find_scene_character_faces(**{**arguments, "format_name": "landscape"})
                  is None)


def test_a_wide_scene_keeps_a_box_for_the_presenter_and_the_character_faces_beside_her():
    arguments = dict(presenter="young-woman", format_name=video_format.LANDSCAPE, kind_name="video", template="bars")
    alone = presenter_place_service.find_scene_presenter_box(**arguments)
    two = presenter_place_service.find_scene_presenter_box(**arguments, character_count=2)
    harness.check("two faces widen the presenter's box to the left, on the same bottom", two["left"] < alone["left"]
                  and two["right"] == alone["right"] and two["bottom"] == alone["bottom"], f"{alone} {two}")
    places = presenter_place_service.find_character_face_places(video=config.settings.video, is_tall=False, face_count=2,
                                                                has_presenter=True)
    presenter_left, _top, _side = presenter_place_service.find_presenter_place(video=config.settings.video,
                                                                               is_tall=False)
    harness.check("the faces stand left of the presenter and do not overlap",
                  places[0][0] + places[0][2] <= places[1][0] and places[1][0] + places[1][2] <= presenter_left,
                  f"{places} {presenter_left}")
    no_presenter = presenter_place_service.find_scene_presenter_box(**{**arguments, "presenter": ""},
                                                                    character_count=1)
    harness.check("with no presenter a character face alone still gets a box",
                  no_presenter is not None and no_presenter["right"] > 1800, str(no_presenter))
    harness.check("a wide title gets none for a character",
                  presenter_place_service.find_scene_presenter_box(**{**arguments, "presenter": "", "template": "title"},
                                                                   character_count=1) is None)


def _make_request(template: str,
                  video_format_name: str,
                  characters: list[dict]):
    request = type("R", (), {})()
    request.inputs = {"slug": "s02-a", "item": {"title": "Shops", "role": "body", "goal": "g"},
                      "plan": {"template": template, "cast": [], "shots": [{"animation": 1, "on_screen": [], "action": "a"}],
                               "agenda_stops": []},
                      "timing": {"slug": "s02-a", "animations": [{"index": 1, "start": 0.0, "end": 3.0, "seconds": 3.0,
                                                             "text": "Words."}], "duration": 3.5},
                      "output_kind": "video", "video_title": "Shops", "video_format": video_format_name,
                      "presenter": "young-woman", "character_faces": characters}
    return request


def test_the_designer_and_the_final_critic_are_told_about_the_character_faces():
    speaking = [{"id": "jonas", "name": "Jonas", "face": "young-man-finn"}]
    faces = presenter_place_service.find_scene_character_faces(format_name="shorts", kind_name="video",
                                                               template="motion", character_list=speaking)
    brief = visual_messages.render_scene_brief(_make_request("motion", "shorts", speaking))
    harness.check("a tall motion designer is told the faces' rows and to start every picture under them",
                  f"Jonas speak in this scene" in brief and f"starts under y {faces['contentTop']}" in brief
                  and f"between y {faces['contentTop']} and y" in brief, brief[-1400:])
    other = visual_messages.render_scene_brief(_make_request("funnel", "shorts", speaking))
    harness.check("a designer of a template the renderer lays out is told only who is a face",
                  "Jonas speak in this scene, each as a big round talking face" in other, other[-500:])
    wide = visual_messages.render_scene_brief(_make_request("motion", "landscape", speaking))
    harness.check("a wide motion designer's box also holds the face",
                  "The box also holds the big round talking face of Jonas" in wide, wide[-700:])
    none = visual_messages.render_scene_brief(_make_request("motion", "shorts", []))
    harness.check("with no character face the brief names none", "talking face" not in none, none[-300:])
    review = type("R", (), {})()
    review.inputs = {"output_kind": "video", "presenter": "young-woman", "cuts": [],
                     "characters": [{"id": "jonas", "name": "Jonas", "voice": "male", "language": "de",
                                     "face": "young-man-finn"}]}
    text = final_review_messages.build_final_review_messages(review)[1].content[0]["text"]
    harness.check("the final critic is told which face shows which character and what it can and cannot see",
                  "Jonas (male, speaks de) is shown by young-man-finn" in text and "No still shows it" in text, text)


def _build_run_context(root: Path) -> RunContext:
    paths = fx.make_paths(root)
    run_dir = root / "run"
    run_dir.mkdir(parents=True, exist_ok=True)
    store = RunStore.create(run_dir / "run.json",
                            RunIdentity(run_id="t", repository=str(paths.repository), module=paths.module,
                                        output_root=str(paths.output_root)),
                            budgets={"maxAttempts": 2}, models=[])

    return RunContext(repository=paths.repository, module=paths.module, paths=paths, store=store, run_dir=run_dir,
                      log=logging.getLogger("character-faces"), budget=AttemptBudget(10, 30, 40, 60), ignore=IgnoreList(),
                      is_dry_run=True)


def _make_clips(ctx: RunContext,
                timing: dict) -> list[dict]:
    """The scene clip, with the timeline beside it that names its template."""

    scene_dir = ctx.paths.output_root / "05_scenes" / timing["slug"]
    scene_dir.mkdir(parents=True)
    (scene_dir / "timeline.json").write_text(json.dumps({"template": "funnel"}), encoding="utf-8")
    test_presenter._make_clip(scene_dir / "video.mp4", SCENE_S, "black", "1080x1920")

    return [{"slug": timing["slug"], "path": str(scene_dir / "video.mp4"), "isFallback": False}]


def test_phase_6_makes_one_clip_per_speaking_character_from_that_character_s_animations_only_defect():
    # Defect: a script character had no face, so no clip was made for it and the native speaker of a lesson was never
    # seen talking. Fix: phase 6 makes, for every character with a face who speaks in a scene, one clip of that face
    # from the scene's audio with only that character's animations audible, and tells the assembly where it stands.
    root = Path(tempfile.mkdtemp())
    ctx = _build_run_context(root)
    timing = _build_scene_timing(ctx.paths.output_root)
    (ctx.paths.output_root / output_contract.SCRIPT_FILE).write_text(json.dumps(
        {"characters": [MAN, WOMAN, {"id": "ayse", "name": "Ayse", "voice": "female"}], "scenes": []}), encoding="utf-8")
    clips = _make_clips(ctx, timing)
    run_input = {"videoFormat": "shorts", "presenter": "young-woman", "isPresenterGiven": True}
    made = []

    def maker(face_path, audio_path, output_path):
        samples, _rate = soundfile.read(audio_path, dtype="float32")
        made.append((face_path.stem, float(abs(samples).max()), float(abs(samples[int(RATE * 0.7):int(RATE * 1.2)]).max())))
        test_presenter._make_clip(output_path, len(samples) / RATE, "0xFF0000", "64x64")

    free = MachineStateSnapshot(is_language_model_loaded=False, unused_memory_gb=20.0, installed_model_names=frozenset())
    previous_maker = presenter_service.set_clip_maker(maker)
    previous_reader, image_generation_service.read_machine_state = image_generation_service.read_machine_state, lambda: free
    previous_hosts, config.settings.image.hosts = config.settings.image.hosts, []
    previous_nvidia, config.settings.presenter.hosts = config.settings.presenter.hosts, []
    try:
        character_clips, reason = finalize_run_node._build_character_clips(
            ctx=ctx, clips=clips, timing={"scenes": [timing]}, run_input=run_input)
    finally:
        presenter_service.set_clip_maker(previous_maker)
        image_generation_service.read_machine_state = previous_reader
        config.settings.image.hosts = previous_hosts
        config.settings.presenter.hosts = previous_nvidia
    harness.check("no reason is given and the scene has two clips", reason == "" and len(character_clips["s02-a"]) == 2,
                  f"{reason} {character_clips}")
    harness.check("Jonas's face is made from audio that is silent outside his animation, Mia's the same",
                  made == [("young-man-finn", 0.25, 0.25), ("young-woman-zoe", 0.125, 0.0)], str(made))
    places = presenter_place_service.find_character_face_places(video=config.settings.video, is_tall=True, face_count=2,
                                                               has_presenter=True)
    harness.check("each clip's place is the character face place, side by side",
                  [tuple(entry["place"]) for entry in character_clips["s02-a"]] == places, str(character_clips))
    harness.check("each clip comes with its face's own listening clip from the library, to play while another speaks",
                  [Path(entry["listening"]).name for entry in character_clips["s02-a"]]
                  == ["young-man-finn-listening.mp4", "young-woman-zoe-listening.mp4"], str(character_clips))

    # a scene whose template shows no character face, and a script with no face at all, make no clip
    (Path(clips[0]["path"]).parent / "timeline.json").write_text(json.dumps({"template": "title"}), encoding="utf-8")
    harness.check("a title scene gets none", finalize_run_node._build_character_clips(
        ctx=ctx, clips=clips, timing={"scenes": [timing]}, run_input=run_input) == ({}, ""), "")
    (ctx.paths.output_root / output_contract.SCRIPT_FILE).write_text(json.dumps(
        {"characters": [{**MAN, "face": ""}], "scenes": []}), encoding="utf-8")
    harness.check("a script whose characters have no face makes no clip", finalize_run_node._build_character_clips(
        ctx=ctx, clips=clips, timing={"scenes": [timing]}, run_input=run_input) == ({}, ""), "")


def test_a_character_face_is_laid_over_its_scene_only_while_its_scene_plays_defect():
    # Defect: the assembly laid only the presenter's clip over a scene, so a character's talking clip, made in phase 6,
    # never reached the video. Fix: each scene's character clips are laid in round frames at their places, for that
    # scene's length.
    root = Path(tempfile.mkdtemp())
    scenes = []
    for index, seconds in enumerate((1.0, 1.5), start=1):
        slug = f"s0{index}-a"
        test_presenter._make_clip(root / f"{slug}.mp4", seconds, "black", "640x360")
        audio_dir = root / "03_audio" / slug
        audio_dir.mkdir(parents=True)
        soundfile.write(audio_dir / "scene.wav", np.zeros(int(24000 * seconds), dtype=np.float32), 24000)
        scenes.append({"slug": slug, "duration": seconds, "sampleRate": 24000, "audio": f"03_audio/{slug}/scene.wav",
                       "animations": [{"index": 1, "start": 0.0, "end": seconds - 0.2, "text": f"Scene {index}."}]})
    test_presenter._make_clip(root / "face.mp4", 1.5, "0xFF0000", "64x64")
    clips = [{"slug": scene["slug"], "path": str(root / f"{scene['slug']}.mp4")} for scene in scenes]
    saved = config.settings.video
    config.settings.video = saved.model_copy(update={"width": 640, "height": 360})
    try:
        place = presenter_place_service.find_character_face_places(video=config.settings.video, is_tall=False,
                                                                   face_count=1, has_presenter=False)[0]
        for file_name, character_clips in (("on.mp4", {"s02-a": [{"clip": str(root / "face.mp4"), "place": place}]}),
                                           ("off.mp4", {})):                  # off: the face clip is switched off
            video_assembly_service.assemble_video(clips, {"language": "en", "scenes": scenes}, root,
                                                  root / file_name,
                                                  AssemblySettings(is_burning_captions=False,
                                                                   character_clips=character_clips))
    finally:
        config.settings.video = saved
    x, y, side = place
    middle = (x + side // 2, y + side // 2)
    corner = (x + 2, y + 2)
    on_frames = media_probe_service.extract_frames(root / "on.mp4", [0.5, 1.8], root / "on", width=640)
    off_frames = media_probe_service.extract_frames(root / "off.mp4", [1.8], root / "off", width=640)
    first, second = (Image.open(frame).convert("RGB").getpixel(middle) for frame in on_frames)
    harness.check("scene 1 has no face: its place stays black", max(first) < 40, str(first))
    harness.check("scene 2 shows the character's face at its place", second[0] > 200 and second[1] < 60, f"{second}")
    harness.check("the face is round: the corner of its square shows the scene",
                  max(Image.open(on_frames[1]).convert("RGB").getpixel(corner)) < 40, "")
    harness.check("switched off, the clip is nowhere in the video",
                  max(Image.open(off_frames[0]).convert("RGB").getpixel(middle)) < 40, "")


def test_a_tall_drawing_starts_under_the_character_faces_defect():
    # Defect: a tall scene's drawing was laid out from row 400, under the presenter's small face only, so a character's
    # big face laid over it would have covered the drawing. Fix: the timeline carries the faces' places and
    # `contentTop`, and both renderers start the drawing under them.
    faces = presenter_place_service.find_scene_character_faces(
        format_name=video_format.SHORTS, kind_name="video", template="funnel",
        character_list=[{"id": "jonas", "face": "young-man-finn"}])
    spec = test_presenter_layout._build_full_spec("funnel")
    work_dir = Path(tempfile.mkdtemp())
    animations = [{"index": number, "start": 1.5 * (number - 1), "end": 1.5 * number}
             for number in range(1, len(spec["animations"]) + 1)]
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(spec), {"slug": "s02-a", "animations": animations, "duration": 1.5 * len(animations) + 0.5},
        video_format_service.read_scene_canvas(video_format.SHORTS), 15)
    harness.check("the funnel compiles", report.ok, report.render_summary())
    timeline["characterFaces"] = faces
    (work_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=work_dir / "timeline.json", scene_dir=work_dir)
    harness.check("the funnel renders", rendered["ok"], (rendered.get("error") or "")[-300:])
    still = work_dir / "last.png"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{1.5 * len(animations) - 0.2:.2f}", "-i",
                    str(work_dir / "video.mp4"), "-frames:v", "1", str(still)], check=True)
    face = faces["faces"][0]
    first_row, last_row = test_presenter_layout._find_drawn_rows(
        still=Image.open(still).convert("RGB"), first_row=face["top"], last_row=test_presenter_layout.TALL_CONTENT_BOTTOM_ROW)
    harness.check(f"nothing is drawn in the faces' band; the drawing starts at row {faces['contentTop']}",
                  first_row >= faces["contentTop"] - 5 and last_row > test_presenter_layout.TALL_MIDDLE_ROW,
                  f"drawn rows {first_row} to {last_row}; {work_dir}")
