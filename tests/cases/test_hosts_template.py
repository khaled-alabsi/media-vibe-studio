"""The `hosts` template: Ada and Milo in their studio, the speaker's mouth following the voice, and holograms."""

import copy
import json
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from support import harness
from support import page_probe

import config
from models.scene_plan_request import ScenePlanRequest
from schemas.visual_spec import VisualSpec
from services import host_voice_service
from services import scene_render_service
from services import timeline_compile_service
from services import web_template_contract_service
from validators import scene_validator

HOSTS_PAGE = config.WEB_TEMPLATES_DIR / "hosts.html"
SAMPLE_RATE = 24000                                           # the rate d2v's voices write


def _build_hosts_spec(data: dict,
                      events: list[dict]) -> dict:
    """Give me a three-animation `hosts` spec around `data`, its events placed by their `animation`."""

    animation_list = [{"animation": animation, "events": [{key: value for key, value in event.items() if key != "animation"}
                                           for event in events if event["animation"] == animation]}
                 for animation in (1, 2, 3)]

    return {"template": "hosts", "header": "Getting to Mars", "web_data": data, "animations": animation_list}


def _build_animations(speaker_list: list[str],
                 audio_list: list[str | None]) -> list[dict]:
    animations = []
    for index, (speaker, audio) in enumerate(zip(speaker_list, audio_list), start=1):
        animation = {"index": index, "start": 2.0 * (index - 1), "end": 2.0 * index - 0.2, "speaker": speaker}
        if audio:
            animation["audio"] = audio
        animations.append(animation)

    return animations


def _compile_hosts(spec: dict,
                   speaker_list: list[str],
                   audio_list: list[str | None] | None = None,
                   run_dir: Path | None = None):
    animations = _build_animations(speaker_list=speaker_list, audio_list=audio_list or [None] * len(speaker_list))
    scene = {"slug": "s01-hosts", "duration": 6.0, "animations": animations}
    plan = ScenePlanRequest(template="hosts", cast_dict={}, on_screen_dict={}, run_dir=run_dir)

    return timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene, (1920, 1080), 30,
                                                     plan=plan)


def _example() -> tuple[dict, list[dict]]:
    example = web_template_contract_service.load_web_template_contracts()["hosts"].example

    return copy.deepcopy(example["data"]), copy.deepcopy(example["events"])


def _write_tone(path: Path,
                part_list: list[tuple[float, float]]) -> None:
    """Write a mono 16-bit WAV of parts (seconds, loudness from 0 to 1) of a 220 Hz tone."""

    sample_list = []
    for seconds, loudness in part_list:
        time_array = np.arange(int(seconds * SAMPLE_RATE)) / SAMPLE_RATE
        sample_list.append(loudness * 0.6 * np.sin(2 * np.pi * 220 * time_array))
    samples = (np.concatenate(sample_list) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(SAMPLE_RATE)
        audio.writeframes(samples.tobytes())


def test_the_hosts_contract_names_exactly_the_catalogs_hosts_moves_feelings_and_shows():
    contract = web_template_contract_service.load_web_template_contracts()["hosts"]
    catalog = web_template_contract_service.load_hosts_catalog()
    properties = contract.data_schema["properties"]
    step_properties = properties["steps"]["items"]["properties"]
    named_by_contract = {"hosts": set(properties["cast"]["items"]["enum"]),
                         "moves": set(step_properties["move"]["enum"]),
                         "feelings": set(step_properties["feeling"]["enum"])}
    named_by_catalog = {"hosts": set(catalog["characters"]), "moves": set(catalog["animations"]),
                        "feelings": set(catalog["feelings"])}
    for part, name_set in named_by_contract.items():
        harness.check(f"the contract's {part} are the catalog's", name_set == named_by_catalog[part],
                      f"contract {sorted(name_set)}; catalog {sorted(named_by_catalog[part])}")
    missing_from_action = [name for name in catalog["holograms"] if name not in contract.actions["hologram"]["does"]]
    harness.check("the hologram action names every show of the catalog", not missing_from_action,
                  str(missing_from_action))
    page_text = HOSTS_PAGE.read_text(encoding="utf-8")
    builder_text = page_text.split("const SHOW_BUILDERS = {", 1)[1].split("\n  };", 1)[0]
    page_show_set = set(re.findall(r"^    (\w+)\(\) \{", builder_text, flags=re.MULTILINE))
    harness.check("the page builds exactly the catalog's shows", page_show_set == set(catalog["holograms"]),
                  f"page {sorted(page_show_set)}; catalog {sorted(catalog['holograms'])}")
    host_dir = web_template_contract_service.HOSTS_CATALOG_FILE.parent
    file_list = [*catalog["characters"].values(), *catalog["moves_files"]]
    for character_file in catalog["characters"].values():
        file_list.append(json.loads((host_dir / character_file).read_text(encoding="utf-8"))["body"]["file"])
    missing_list = [file for file in file_list if not (host_dir / file).is_file()]
    harness.check("every file the hosts need is in the program", not missing_list, str(missing_list))
    licence_list = [source["folder"] for source in catalog["sources"]
                    if not (host_dir / source["folder"] / "License.txt").is_file()]
    harness.check("every downloaded folder keeps its licence file", not licence_list, str(licence_list))


def test_the_example_compiles_and_gives_each_speaking_host_its_animations():
    data, events = _example()
    timeline, report = _compile_hosts(spec=_build_hosts_spec(data=data, events=events),
                                      speaker_list=["milo", "ada", "narrator"])
    harness.check("the example compiles", report.ok, [finding.as_dict() for finding in report.findings])
    voice_list = timeline["data"]["voice"]
    harness.check("each animation a host speaks gets one voice entry, the narrator's none",
                  [(voice["animation"], voice["who"]) for voice in voice_list] == [(1, "milo"), (2, "ada")],
                  str(voice_list))
    harness.check("an animation with no audio yet has no loudness, so the page talks at a steady rhythm",
                  all(voice["values"] == [] for voice in voice_list), str(voice_list))


def test_a_hosts_scene_names_an_unknown_host_or_show_by_name():
    data, events = _example()
    spec = _build_hosts_spec(data=data, events=events)

    # 1. Refused, each naming what is wrong.
    unknown_host = copy.deepcopy(spec)
    unknown_host["web_data"]["cast"] = ["ada", "zoe"]
    _, report = _compile_hosts(spec=unknown_host, speaker_list=["ada", "ada", "ada"])
    harness.check("a host the catalog lacks is refused, naming it",
                  harness.codes(report) == {"SPEC_SCHEMA"} and "zoe" in report.findings[0].detail, report.findings)
    case_list = [
        ("a show the catalog lacks",
         [{"animation": 1, "action": "show"}, {"animation": 2, "action": "hologram", "targets": ["warp_drive"], "from": "ada"}],
         ["ada", "milo"], ["ada", "ada", "ada"], {"EVENT_TARGET_UNKNOWN"}, "warp_drive"),
        ("a hologram from a host who is not in the studio",
         [{"animation": 1, "action": "show"}, {"animation": 2, "action": "hologram", "targets": ["trip"], "from": "milo"}],
         ["ada"], ["ada", "ada", "ada"], {"EVENT_TARGET_UNKNOWN"}, "milo"),
        ("a hologram closed while none is open",
         [{"animation": 1, "action": "show"}, {"animation": 2, "action": "hologram_off"}],
         ["ada", "milo"], ["ada", "ada", "ada"], {"HOLOGRAM_NOT_OPEN"}, "hologram_off"),
        ("an animation spoken by a host who is not in the studio",
         [{"animation": 1, "action": "show"}],
         ["ada"], ["ada", "milo", "ada"], {"HOST_SPEAKER_ABSENT"}, "milo"),
        ("a label longer than its line",
         [{"animation": 1, "action": "show"},
          {"animation": 2, "action": "hologram", "targets": ["trip"], "from": "ada", "text": "x" * 40}],
         ["ada", "milo"], ["ada", "ada", "ada"], {"LABEL_TOO_LONG"}, "40"),
        # 2. Kept: the lookalikes of the refusals above.
        ("a known show from a host in the studio, moved to the middle and closed",
         [{"animation": 1, "action": "show"}, {"animation": 2, "action": "hologram", "targets": ["trip"], "from": "ada"},
          {"animation": 3, "action": "hologram_move", "to": "middle"}, {"animation": 3, "action": "hologram_off", "at": 0.5}],
         ["ada", "milo"], ["ada", "milo", "ada"], set(), ""),
        ("an animation the narrator speaks while only Ada stands in the studio",
         [{"animation": 1, "action": "show"}], ["ada"], ["narrator", "ada", "ada"], set(), ""),
    ]
    for name, event_list, cast, speaker_list, expected_codes, named in case_list:
        case_data = {"cast": cast, "shots": [{"animation": 1, "size": "two-shot"}]}
        _, report = _compile_hosts(spec=_build_hosts_spec(data=case_data, events=event_list), speaker_list=speaker_list)
        detail_text = " ".join(finding.detail for finding in report.findings)
        harness.check(f"{name}: {'refused naming ' + named if expected_codes else 'kept'}",
                      harness.codes(report) == expected_codes and named in detail_text, report.findings)
    no_subject = copy.deepcopy(spec)
    no_subject["web_data"]["shots"] = [{"animation": 1, "size": "close"}]
    _, report = _compile_hosts(spec=no_subject, speaker_list=["ada", "ada", "ada"])
    harness.check("a close shot that frames no one is refused", harness.codes(report) == {"SPEC_SCHEMA"}, report.findings)
    no_subject["web_data"]["shots"] = [{"animation": 1, "size": "close", "on": "vex"}]
    _, report = _compile_hosts(spec=no_subject, speaker_list=["ada", "ada", "ada"])
    harness.check("a close shot of a host outside the cast is refused", harness.codes(report) == {"EVENT_TARGET_UNKNOWN"}, report.findings)


def test_the_robot_hosts_dance_and_hold_holograms_and_a_too_fast_beat_is_refused():
    data = {"cast": ["bit", "byte"],
            "steps": [{"animation": 1, "who": "bit", "move": "dance", "feeling": "happy", "look": "byte"},
                      {"animation": 2, "who": "byte", "move": "robot-dance", "feeling": "surprised", "look": "camera"}],
            "shots": [{"animation": 3, "size": "close", "on": "byte"}],
            "dance_beat_seconds": 0.59}
    events = [{"animation": 1, "action": "show"},
              {"animation": 2, "action": "hologram", "targets": ["earth"], "from": "bit", "text": "Home"},
              {"animation": 3, "action": "hologram_move", "to": "byte"}]
    timeline, report = _compile_hosts(spec=_build_hosts_spec(data=data, events=events),
                                      speaker_list=["bit", "byte", "narrator"])
    harness.check("the robots compile with both dances, a hologram moved to Byte and a close shot on him", report.ok,
                  [finding.as_dict() for finding in report.findings])
    harness.check("each robot speaks its own animation",
                  [(voice["animation"], voice["who"]) for voice in timeline["data"]["voice"]] == [(1, "bit"), (2, "byte")],
                  str(timeline["data"]["voice"]))
    harness.check("the dance's beat reaches the page", timeline["data"]["dance_beat_seconds"] == 0.59,
                  str(timeline["data"].get("dance_beat_seconds")))
    too_fast = copy.deepcopy(data)
    too_fast["dance_beat_seconds"] = 0.1
    _, report = _compile_hosts(spec=_build_hosts_spec(data=too_fast, events=events),
                               speaker_list=["bit", "byte", "narrator"])
    detail_text = " ".join(finding.detail for finding in report.findings)
    harness.check("a beat faster than the arms can snap is refused, naming the setting",
                  harness.codes(report) == {"SPEC_SCHEMA"} and "dance_beat_seconds" in detail_text, report.findings)


def test_every_studio_look_reaches_the_page_and_an_unknown_look_is_refused():
    contract = web_template_contract_service.load_web_template_contracts()["hosts"]
    look_list = contract.data_schema["properties"]["studio_look"]["enum"]
    harness.check("the looks offered are the studio, synthwave, arcade and comic",
                  look_list == ["studio", "synthwave", "arcade", "comic"], str(look_list))
    for look in look_list:
        data = {"cast": ["bit", "byte"], "studio_look": look}
        timeline, report = _compile_hosts(spec=_build_hosts_spec(data=data, events=[{"animation": 1, "action": "show"}]),
                                          speaker_list=["bit", "byte", "narrator"])
        harness.check(f"{look}: compiles and reaches the page", report.ok and timeline["data"]["studio_look"] == look,
                      [finding.as_dict() for finding in report.findings])
    unknown = {"cast": ["bit", "byte"], "studio_look": "vaporwave"}
    _, report = _compile_hosts(spec=_build_hosts_spec(data=unknown, events=[{"animation": 1, "action": "show"}]),
                               speaker_list=["bit", "byte", "narrator"])
    detail_text = " ".join(finding.detail for finding in report.findings)
    harness.check("a look the page does not have is refused, naming the setting",
                  harness.codes(report) == {"SPEC_SCHEMA"} and "studio_look" in detail_text, report.findings)


def test_three_hosts_compile_and_a_fourth_is_refused():
    three = {"cast": ["vex", "pixel", "nova"], "studio_look": "synthwave"}
    timeline, report = _compile_hosts(spec=_build_hosts_spec(data=three, events=[{"animation": 1, "action": "show"}]),
                                      speaker_list=["vex", "pixel", "nova", "narrator"])
    harness.check("a cast of three compiles and reaches the page in its order",
                  report.ok and timeline["data"]["cast"] == ["vex", "pixel", "nova"],
                  [finding.as_dict() for finding in report.findings])
    four = {"cast": ["vex", "pixel", "nova", "bit"]}
    _, report = _compile_hosts(spec=_build_hosts_spec(data=four, events=[{"animation": 1, "action": "show"}]),
                               speaker_list=["vex", "pixel", "nova", "bit", "narrator"])
    detail_text = " ".join(finding.detail for finding in report.findings)
    harness.check("a cast of four is refused, naming the cast",
                  harness.codes(report) == {"SPEC_SCHEMA"} and "cast" in detail_text, report.findings)


def test_each_studio_look_builds_its_stage_with_both_robots_on_it():
    # The comic look first hid both robots and the floor (an outline effect drew nothing); the page now checks that each
    # look's stage carries its class, both robots are built, comic robots are in flat cartoon materials and the arcade
    # picture is drawn at a sixth of the frame's size.
    script = """
      const stage = document.getElementById("stage");
      const canvas = document.getElementById("scene3d");
      const kinds = new Set();
      for (const character of Object.values(window.D2V_HOSTS)) {
        character.holder.traverse((part) => { if (part.isMesh && part.visible) kinds.add(part.material.type); });
      }
      return {look: [...stage.classList].find((name) => name.startsWith("look-")),
              hosts: Object.keys(window.D2V_HOSTS).length, toon: kinds.has("MeshToonMaterial"),
              drawnWidth: canvas.width, shownWidth: canvas.getBoundingClientRect().width};"""
    case_list = [page_probe.make_case(template="hosts", data={"cast": ["bit", "byte"], "studio_look": look},
                                      event_list=[(1, {"action": "show"})], script=script, time=3.0,
                                      resolution=page_probe.TALL)
                 for look in ["studio", "synthwave", "arcade", "comic"]]
    result_list = page_probe.probe(case_list)
    for look, result in zip(["studio", "synthwave", "arcade", "comic"], result_list):
        harness.check(f"{look}: the stage carries its look and both robots", result["look"] == f"look-{look}"
                      and result["hosts"] == 2, str(result))
        harness.check(f"{look}: cartoon materials only in the comic look", result["toon"] == (look == "comic"),
                      str(result))
        expected_width = round(result["shownWidth"] / 6) if look == "arcade" else result["shownWidth"]
        harness.check(f"{look}: drawn at {'a sixth of' if look == 'arcade' else ''} the frame's width",
                      result["drawnWidth"] == expected_width, str(result))


def test_a_robot_dancers_hands_stay_clear_of_its_head_in_every_robot_pose_defect():
    # Defect: in the robot dance's "goalpost" and "hands up" poses the robots' hands landed on their big heads, so they
    # looked as if they held their heads. Fix: those poses hold the upper arm out and a little down and lean the forearm
    # out, and pointing ahead goes out to the side, past the screen.
    data = {"cast": ["bit", "byte"], "dance_beat_seconds": 0.5,
            "steps": [{"animation": 1, "who": who, "move": "robot-dance", "look": "camera"} for who in ("bit", "byte")]}
    # each beat from 2 to 9 is one of the eight poses; the hand is measured in the head's own units, 0.25 units of room
    script = """
      const kit = window.D2V_HOSTS_KIT;
      const touchList = [];
      for (const [hostId, character] of Object.entries(window.D2V_HOSTS)) {
        for (let beat = 2; beat < 10; beat += 1) {
          const time = beat * 0.5 + 0.3;
          kit.poseBody(character, time);
          character.holder.updateMatrixWorld(true);
          const saved = kit.poseGroove(character, time);
          character.holder.updateMatrixWorld(true);
          const shape = character.head.shape;
          for (const side of [1, -1]) {
            const hand = character.head.group.worldToLocal(kit.findHandPoint(character, side));
            if (Math.abs(hand.x) < shape.width / 2 + 0.25 && Math.abs(hand.y) < shape.height / 2 + 0.25
                && Math.abs(hand.z) < shape.depth / 2 + 0.25) {
              touchList.push(`${hostId} pose ${beat % 8} ${side > 0 ? "left" : "right"} hand`);
            }
          }
          kit.lowerHand([...saved].reverse());
        }
      }
      return touchList;"""
    case = page_probe.make_case(template="hosts", data=data, event_list=[(1, {"action": "show"})], script=script,
                                time=4.0, resolution=page_probe.TALL)
    [touch_list] = page_probe.probe([case])
    harness.check("no hand of either robot is inside its head in any of the eight poses", touch_list == [],
                  str(touch_list))


def test_a_robots_waving_and_dancing_hands_swing_out_beside_its_big_head_defect():
    # Defect: the library's wave and dance moves are made for a person's small head; on the robots the raised hand went
    # into the big screen head, so the goodbye wave looked like a robot holding its head. Fix: a robot waves its own
    # way (the "big-head-wave" groove: the arm up and wide, the forearm swinging above the ear), and after every move
    # an arm whose hand is still in the head swings out to its side. A swing that went too far had turned the wave
    # into an arm held straight out, so the waving hand must also stay above the shoulder. The probe counts the
    # touches with the clip alone too, so it shows the moves really reach the head.
    data = {"cast": ["bit", "byte"],
            "steps": [{"animation": 1, "who": "bit", "move": "wave", "look": "camera"},
                      {"animation": 1, "who": "byte", "move": "wave", "look": "camera"},
                      {"animation": 2, "who": "bit", "move": "dance", "look": "camera"},
                      {"animation": 2, "who": "byte", "move": "dance", "look": "camera"}]}
    script = """
      const kit = window.D2V_HOSTS_KIT;
      const result = {before: [], after: [], low: [], toward: []};
      for (const [hostId, character] of Object.entries(window.D2V_HOSTS)) {
        for (let time = 0.5; time < 8; time += 0.2) {
          kit.poseBody(character, time);
          character.holder.updateMatrixWorld(true);
          for (const side of [1, -1]) {
            if (kit.isHandInHead(character, side)) { result.before.push(`${hostId} ${time.toFixed(1)} s`); }
          }
          const saved = [...kit.poseGroove(character, time), ...kit.keepHandsClearOfHead(character)];
          character.holder.updateMatrixWorld(true);
          for (const side of [1, -1]) {
            if (kit.isHandInHead(character, side)) { result.after.push(`${hostId} ${time.toFixed(1)} s`); }
          }
          if (time > 0.6 && time < 2.9) {
            // while waving (animation 1 ends at 3 s, then the dance takes over), the higher hand is above its shoulder
            const heightList = [1, -1].map((side) => {
              const hand = kit.findHandPoint(character, side);
              const shoulderBone = character.model.getObjectByName(side > 0 ? "UpperArmL" : "UpperArmR");
              return hand.y - shoulderBone.getWorldPosition(hand.clone()).y;
            });
            if (Math.max(...heightList) < 0.15) { result.low.push(`${hostId} ${time.toFixed(1)} s`); }
            // and it is the hand on the side away from the partner, so the wave goes to the camera
            const higherSide = heightList[0] >= heightList[1] ? 1 : -1;
            const handX = kit.findHandPoint(character, higherSide).x;
            const middleX = character.holder.position.x;
            if (Math.sign(handX - middleX) !== Math.sign(middleX)) { result.toward.push(`${hostId} ${time.toFixed(1)} s`); }
          }
          kit.lowerHand([...saved].reverse());
        }
      }
      return result;"""
    case = page_probe.make_case(template="hosts", data=data, event_list=[(1, {"action": "show"})], script=script,
                                time=4.0, resolution=page_probe.TALL)
    [result] = page_probe.probe([case])
    harness.check("the wave or the dance puts a robot's hand in its head when nothing moves it out",
                  len(result["before"]) > 0, str(result["before"]))
    harness.check("with the robot wave and the swing out, no hand of either robot is in its head",
                  result["after"] == [], str(result["after"]))
    harness.check("a waving robot's hand stays well above its shoulder, never straight out", result["low"] == [],
                  str(result["low"]))
    harness.check("a robot waves with the hand away from its partner, never toward it", result["toward"] == [],
                  str(result["toward"]))


def test_a_robot_looking_at_its_partner_keeps_its_screen_face_to_the_camera_defect():
    # Defect: a robot that looked at its partner turned its head like a person, so far that its flat screen face showed
    # only its side and the feeling could not be read. Fix: a robot turns its head a quarter of the way
    # (`head_turn_share`), its screen eyes do the rest, and it stands turned less toward its partner
    # (`stand_turn_share`). The probe measures the old head share too.
    data = {"cast": ["bit", "byte"],
            "steps": [{"animation": 1, "who": "bit", "look": "byte"}, {"animation": 1, "who": "byte", "look": "bit"}]}
    script = """
      const kit = window.D2V_HOSTS_KIT;
      const result = {};
      for (const share of [0.6, null]) {
        for (const [hostId, character] of Object.entries(window.D2V_HOSTS)) {
          const look = character.description.look;
          const kept = look.head_turn_share;
          if (share !== null) { look.head_turn_share = share; }
          const eyes = {};
          for (const [otherId, other] of Object.entries(window.D2V_HOSTS)) {
            kit.poseBody(other, 3);
            other.holder.updateMatrixWorld(true);
            eyes[otherId] = kit.calculateEyeMidpoint(other);
          }
          const camera = eyes[hostId].clone().set(0, 1.5, 3);
          kit.poseFace(character, 3, (target) => (eyes[target] ?? camera).clone(), null);
          character.holder.updateMatrixWorld(true);
          const forward = character.head.group.getWorldDirection(camera.clone());
          const degrees = Math.round(Math.atan2(forward.x, forward.z) * 180 / Math.PI);
          result[`${hostId} ${share === null ? "now" : "old"}`] = Math.abs(degrees);
          look.head_turn_share = kept;
        }
      }
      return result;"""
    case = page_probe.make_case(template="hosts", data=data, event_list=[(1, {"action": "show"})], script=script,
                                time=3.0, resolution=page_probe.TALL)
    [result] = page_probe.probe([case])
    harness.check("with a person's head turn, a robot's screen turns more than 40 degrees from the camera",
                  max(result["bit old"], result["byte old"]) > 40, str(result))
    harness.check("a robot's screen now stays within 35 degrees of the camera", max(result["bit now"],
                                                                                    result["byte now"]) <= 35,
                  str(result))


def test_the_speaking_hosts_mouth_follows_the_loudness_of_its_voice():
    run_dir = Path(tempfile.mkdtemp())
    (run_dir / "03_audio").mkdir()
    # half a second of silence, half a second of loud speech, half a second of quiet speech
    _write_tone(path=run_dir / "03_audio" / "animation-01.wav", part_list=[(0.5, 0.0), (0.5, 1.0), (0.5, 0.08)])
    data, events = _example()
    timeline, report = _compile_hosts(spec=_build_hosts_spec(data=data, events=events),
                                      speaker_list=["ada", "milo", "ada"],
                                      audio_list=["03_audio/animation-01.wav", None, None], run_dir=run_dir)
    harness.check("the scene compiles with its audio", report.ok, report.findings)
    voice = timeline["data"]["voice"][0]
    rate = host_voice_service.LOUDNESS_RATE
    silent, loud, quiet = (voice["values"][rate * part // 2 + 2: rate * (part + 1) // 2 - 2] for part in (0, 1, 2))
    harness.check("the loudness is sampled once a frame over the whole animation", voice["rate"] == 30
                  and len(voice["values"]) == 45, f"{voice['rate']} a second, {len(voice['values'])} samples")
    harness.check("the mouth stays shut while the voice is silent", max(silent) == 0.0, str(silent))
    harness.check("the mouth opens wide while the voice is loud", min(loud) > 0.85, str(loud))
    harness.check("a quiet voice opens it only a little", max(quiet) < 0.1, str(quiet))
    harness.check("the voice belongs to the animation's speaker and starts with the animation",
                  (voice["who"], voice["start"]) == ("ada", 0.0), str(voice))


def test_a_web_clip_is_written_in_the_colour_format_the_final_video_needs_defect():
    # Defect: every web template's clip came out as full-range yuvj420p (JPEG frames under FFmpeg 9), so a video made
    # only of web scenes, the hosts demo, failed phase 6's VIDEO_FORMAT check. The renderer now converts the frames to
    # limited range before encoding, and the clip is yuv420p.
    example = web_template_contract_service.load_web_template_contracts()["linked_list"].example
    spec = {"template": "linked_list", "header": "A list", "web_data": example["data"],
            "animations": [{"animation": 1, "events": [{key: value for key, value in event.items() if key != "animation"}
                                             for event in example["events"] if event["animation"] == 1]}]}
    timeline, report = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec),
                                                                 {"slug": "s01-web", "duration": 1.5,
                                                                  "animations": [{"index": 1, "start": 0.0, "end": 1.2}]},
                                                                 (1920, 1080), 15)
    harness.check("the small web scene compiles", report.ok, report.findings)
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("the small web scene renders", rendered["ok"], rendered["error"])
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries",
                            "stream=pix_fmt,color_range", "-of", "csv=p=0", str(scene_dir / "video.mp4")],
                           capture_output=True, text=True, check=True)
    harness.check("the clip is yuv420p in limited range", probe.stdout.strip().startswith("yuv420p,tv"),
                  probe.stdout.strip())


TALL_ROW_SCRIPT = """
  const boxes = [...document.querySelectorAll('[data-field^="cast."]')].map((element) => element.getBoundingClientRect());
  return {left: Math.min(...boxes.map((box) => box.left)), right: Math.max(...boxes.map((box) => box.right)), height: Math.max(...boxes.map((box) => box.height))};
"""


def test_the_hosts_stand_large_and_whole_in_a_tall_frame_defect():
    # Defect: a tall frame kept the whole sideways view of a wide one, so the hosts took a small part of it. Fix: it sees only as far to the sides as the row needs.
    for cast in (["ada", "milo"], ["vex", "nova", "pixel"]):
        found = page_probe.probe([page_probe.make_case("hosts", {"cast": cast}, [(1, {"action": "show"})], TALL_ROW_SCRIPT, time=1.5, resolution=page_probe.TALL)])[0]
        harness.check(f"{len(cast)} hosts stand between the bands a phone cuts off", found["left"] >= 116 and found["right"] <= 964, str(found))
        harness.check(f"{len(cast)} hosts fill at least 700 px of the width", found["right"] - found["left"] >= 700, str(found))


def test_a_picture_of_ones_own_opens_over_a_hosts_hand_defect():
    # Defect: a hologram showed the program's rockets and planets only. Fix: a picture of the scene's `pictures` is a show too, drawn whole in its own colours.
    photo = str(config.PLAYBOOK_ROOT / "assets" / "samples" / "example-photo.jpg")
    script = """
      const canvas = document.getElementById("scene3d");
      const copy = Object.assign(document.createElement("canvas"), {width: canvas.width, height: canvas.height});
      const pen = copy.getContext("2d");
      pen.drawImage(canvas, 0, 0);
      const mark = document.querySelector('[data-field^="animations.1.events"]')?.getBoundingClientRect();
      const pixels = mark ? pen.getImageData(mark.left + mark.width * 0.3, mark.top + mark.height * 0.3, mark.width * 0.4, mark.height * 0.4).data : [];
      return {isMarked: Boolean(mark), colourCount: new Set(Array.from({length: pixels.length / 4}, (_, at) => pixels.slice(at * 4, at * 4 + 3).join())).size};
    """
    data = {"cast": ["ada", "milo"], "pictures": [{"id": "own", "src": photo}], "shots": [{"animation": 1, "size": "medium", "on": "ada"}]}
    events = [(1, {"action": "show"}), (2, {"action": "hologram", "targets": ["own"], "from": "ada"})]
    found = page_probe.probe([page_probe.make_case("hosts", data, events, script, time=5)])[0]
    harness.check("the picture is open and drawn in many colours", found["isMarked"] and found["colourCount"] > 300, str(found))


def test_a_hosts_scene_renders_with_its_hologram_label_in_frame():
    data, events = _example()
    animations = _build_animations(speaker_list=["milo", "ada", "milo"], audio_list=[None, None, None])
    timeline, report = timeline_compile_service.compile_timeline(
        VisualSpec.model_validate(_build_hosts_spec(data=data, events=events)),
        {"slug": "s01-hosts", "duration": 6.0, "animations": animations}, (1920, 1080), 15)
    harness.check("the example compiles for the render", report.ok, report.findings)
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("the hosts scene renders", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    label_list = [[text["text"] for text in snapshot["texts"] if text["id"] == "hologram"]
                  for snapshot in layout["snapshots"]]
    harness.check("the hologram's label is measured while it is open, and gone once it closes",
                  label_list == [[], ["Starship"], []], str(label_list))
    layout_report = scene_validator.validate_layout_file(scene_dir, config.settings.render.min_text_px)
    harness.check("no text is cut by the frame, too small or on another text", layout_report.ok,
                  layout_report.render_summary())
