"""Set up OBS to record a game, its sound, your face and your voice as separate synced tracks, and split a recording.

Usage (OBS must be open, with its remote control on at port 4455):
    .venv/bin/python scripts/game_recorder_obs.py setup --game-app Firefox
    .venv/bin/python scripts/game_recorder_obs.py split "<folder>/game 2026-12-08 11-30-00.mkv"

What `setup` builds in OBS:
    scene "Game recording" (the main recording): the screen, the game's sound, your microphone
    scene "Face camera" (not shown, recorded to its own file by the Source Record plugin): your camera
    main recording: MKV with track 1 = game sound + voice, track 2 = game sound only, track 3 = voice only
"""

import argparse
import ctypes
import ctypes.util
import json
import subprocess
import sys
import time
import uuid
from pathlib import Path

from websockets.sync.client import ClientConnection, connect

OBS_ADDRESS = "ws://127.0.0.1:4455"
GAME_SCENE = "Game recording"
FACE_SCENE = "Face only"           # OBS refuses a scene and a source with the same name
SCREEN_INPUT = "Game screen"
GAME_SOUND_INPUT = "Game sound"
VOICE_INPUT = "My voice"
CAMERA_INPUT = "Face camera"
FACE_FILTER = "Face recorder"
DEFAULT_RECORDING_FOLDER = Path.home() / "Movies" / "game-recorder"
GAME_FILE_FORMAT = "game %CCYY-%MM-%DD %hh-%mm-%ss"
FACE_FILE_FORMAT = "face %CCYY-%MM-%DD %hh-%mm-%ss"
# Track numbers in the main recording: 1 = mix, 2 = game sound, 3 = voice.
GAME_SOUND_TRACKS = {"1": True, "2": True, "3": False, "4": False, "5": False, "6": False}
VOICE_TRACKS = {"1": True, "2": False, "3": True, "4": False, "5": False, "6": False}
NO_TRACKS = {"1": False, "2": False, "3": False, "4": False, "5": False, "6": False}
SOURCE_RECORD_WHEN_RECORDING = 3  # OUTPUT_MODE_RECORDING in the Source Record plugin
# The Mac's hardware H.264 encoder: the face recorder with x264 crashed OBS 33 on an M1 Pro the moment it started.
MAC_VIDEO_ENCODER = "com.apple.videotoolbox.videoencoder.ave.avc"
UTF8_ENCODING = 0x08000100        # kCFStringEncodingUTF8
SCK_SOUND_OF_ONE_APP = 1          # the macOS audio capture's "application" mode


class ObsConnection:
    """One open connection to OBS's remote control (obs-websocket, protocol version 5)."""

    def __init__(self, socket: ClientConnection):
        self.socket = socket
        hello = json.loads(self.socket.recv())
        if hello["d"].get("authentication"):
            raise SystemExit("OBS asks for a password: turn it off in OBS, Tools, WebSocket Server Settings")
        self.socket.send(json.dumps({"op": 1, "d": {"rpcVersion": 1}}))
        json.loads(self.socket.recv())

    def call(self,
             request_type: str,
             request_data: dict | None = None) -> dict:

        request_id = str(uuid.uuid4())
        message = {"op": 6, "d": {"requestType": request_type, "requestId": request_id, "requestData": request_data or {}}}
        self.socket.send(json.dumps(message))
        while True:
            reply = json.loads(self.socket.recv())
            if reply["op"] == 7 and reply["d"]["requestId"] == request_id:
                break
        status = reply["d"]["requestStatus"]
        if not status["result"]:
            raise RuntimeError(f"OBS refused {request_type}: {status.get('comment', status['code'])}")

        return reply["d"].get("responseData", {})


def _find_app_bundle_id(app_name: str) -> str:
    result = subprocess.run(args=["osascript", "-e", f'id of app "{app_name}"'],
                            capture_output=True,
                            text=True,
                            check=False)
    if result.returncode != 0:
        raise SystemExit(f'No app named "{app_name}" on this Mac: give the name shown in the Applications folder')

    return result.stdout.strip()


def _find_main_display_uuid() -> str:
    # Read from macOS itself: asking OBS for its display list over the remote control crashed OBS 33.
    graphics = ctypes.cdll.LoadLibrary(ctypes.util.find_library("ApplicationServices"))
    core_foundation = ctypes.cdll.LoadLibrary(ctypes.util.find_library("CoreFoundation"))
    graphics.CGMainDisplayID.restype = ctypes.c_uint32
    graphics.CGDisplayCreateUUIDFromDisplayID.restype = ctypes.c_void_p
    graphics.CGDisplayCreateUUIDFromDisplayID.argtypes = [ctypes.c_uint32]
    core_foundation.CFUUIDCreateString.restype = ctypes.c_void_p
    core_foundation.CFUUIDCreateString.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    core_foundation.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
    display_uuid = graphics.CGDisplayCreateUUIDFromDisplayID(graphics.CGMainDisplayID())
    uuid_text = core_foundation.CFUUIDCreateString(None, display_uuid)
    text_buffer = ctypes.create_string_buffer(64)
    core_foundation.CFStringGetCString(uuid_text, text_buffer, 64, UTF8_ENCODING)

    return text_buffer.value.decode()


def _has_scene(obs: ObsConnection,
               scene_name: str) -> bool:

    scene_list = obs.call(request_type="GetSceneList")["scenes"]

    return any(scene["sceneName"] == scene_name for scene in scene_list)


def _has_input(obs: ObsConnection,
               input_name: str) -> bool:

    input_list = obs.call(request_type="GetInputList")["inputs"]

    return any(one_input["inputName"] == input_name for one_input in input_list)


def _make_scene(obs: ObsConnection,
                scene_name: str) -> None:

    if not _has_scene(obs=obs, scene_name=scene_name):
        obs.call(request_type="CreateScene", request_data={"sceneName": scene_name})


def _make_input(obs: ObsConnection,
                scene_name: str,
                input_name: str,
                input_kind: str,
                input_settings: dict) -> None:

    if _has_input(obs=obs, input_name=input_name):
        obs.call(request_type="SetInputSettings",
                 request_data={"inputName": input_name, "inputSettings": input_settings, "overlay": True})
        return
    obs.call(request_type="CreateInput",
             request_data={"sceneName": scene_name,
                           "inputName": input_name,
                           "inputKind": input_kind,
                           "inputSettings": input_settings,
                           "sceneItemEnabled": True})


def _fit_to_canvas(obs: ObsConnection,
                   scene_name: str,
                   source_name: str) -> None:

    video_settings = obs.call(request_type="GetVideoSettings")
    item_id = obs.call(request_type="GetSceneItemId",
                       request_data={"sceneName": scene_name, "sourceName": source_name})["sceneItemId"]
    fitted_transform = {"positionX": 0,
                        "positionY": 0,
                        "boundsType": "OBS_BOUNDS_SCALE_INNER",
                        "boundsWidth": video_settings["baseWidth"],
                        "boundsHeight": video_settings["baseHeight"]}
    obs.call(request_type="SetSceneItemTransform",
             request_data={"sceneName": scene_name, "sceneItemId": item_id, "sceneItemTransform": fitted_transform})


def _find_camera_device(obs: ObsConnection,
                        camera_name: str | None) -> str:

    camera_list = obs.call(request_type="GetInputPropertiesListPropertyItems",
                           request_data={"inputName": CAMERA_INPUT, "propertyName": "device"})["propertyItems"]
    usable_camera_list = [camera for camera in camera_list if camera["itemEnabled"] and camera["itemValue"]]
    if not usable_camera_list:
        raise SystemExit("OBS sees no camera: check that OBS may use the camera in System Settings, Privacy")
    if camera_name is None:
        return usable_camera_list[0]["itemValue"]
    matching_camera_list = [camera for camera in usable_camera_list if camera_name.lower() in camera["itemName"].lower()]
    if not matching_camera_list:
        camera_names = ", ".join(camera["itemName"] for camera in usable_camera_list)
        raise SystemExit(f'No camera named "{camera_name}". OBS sees: {camera_names}')

    return matching_camera_list[0]["itemValue"]


def _silence_global_audio(obs: ObsConnection) -> None:
    special_input_dict = obs.call(request_type="GetSpecialInputs")
    for input_name in special_input_dict.values():
        if input_name:
            obs.call(request_type="SetInputAudioTracks",
                     request_data={"inputName": input_name, "inputAudioTracks": NO_TRACKS})


def _set_recording_output(obs: ObsConnection,
                          recording_folder: Path) -> None:

    profile_value_list = [("Output", "Mode", "Advanced"),
                          ("Output", "FilenameFormatting", GAME_FILE_FORMAT),
                          ("AdvOut", "RecType", "Standard"),
                          ("AdvOut", "RecFormat2", "mkv"),
                          ("AdvOut", "RecTracks", "7"),
                          ("AdvOut", "RecEncoder", MAC_VIDEO_ENCODER),
                          ("AdvOut", "RecFilePath", str(recording_folder))]
    for category, name, value in profile_value_list:
        obs.call(request_type="SetProfileParameter",
                 request_data={"parameterCategory": category, "parameterName": name, "parameterValue": value})
    obs.call(request_type="SetRecordDirectory", request_data={"recordDirectory": str(recording_folder)})
    print("output settings saved: they apply after OBS is quit and opened again")


def _add_face_recorder(obs: ObsConnection,
                       recording_folder: Path) -> None:

    filter_settings = {"record_mode": SOURCE_RECORD_WHEN_RECORDING,
                       "path": str(recording_folder),
                       "rec_format": "mkv",
                       "encoder": MAC_VIDEO_ENCODER,
                       "filename_formatting": FACE_FILE_FORMAT}
    filter_list = obs.call(request_type="GetSourceFilterList", request_data={"sourceName": CAMERA_INPUT})["filters"]
    if any(one_filter["filterName"] == FACE_FILTER for one_filter in filter_list):
        obs.call(request_type="SetSourceFilterSettings",
                 request_data={"sourceName": CAMERA_INPUT, "filterName": FACE_FILTER, "filterSettings": filter_settings})
        return
    obs.call(request_type="CreateSourceFilter",
             request_data={"sourceName": CAMERA_INPUT,
                           "filterName": FACE_FILTER,
                           "filterKind": "source_record_filter",
                           "filterSettings": filter_settings})


def _print_setup(obs: ObsConnection,
                 recording_folder: Path) -> None:

    for input_name in (GAME_SOUND_INPUT, VOICE_INPUT):
        track_dict = obs.call(request_type="GetInputAudioTracks", request_data={"inputName": input_name})["inputAudioTracks"]
        track_numbers = ", ".join(number for number, is_on in track_dict.items() if is_on)
        print(f"{input_name}: tracks {track_numbers}")
    record_tracks = obs.call(request_type="GetProfileParameter",
                             request_data={"parameterCategory": "AdvOut", "parameterName": "RecTracks"})
    print(f"main recording tracks (1 2 3 = 7): {record_tracks['parameterValue']}")
    print(f"recordings go to: {obs.call(request_type='GetRecordDirectory')['recordDirectory']}")
    print(f"face file: from the {FACE_FILTER} filter on {CAMERA_INPUT}, into {recording_folder}")


def _list_streams(recording: Path) -> list[dict]:
    result = subprocess.run(args=["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(recording)],
                            capture_output=True,
                            text=True,
                            check=True)

    return json.loads(result.stdout)["streams"]


def _build_scenes(obs: ObsConnection,
                  game_app: str,
                  camera_name: str | None,
                  recording_folder: Path) -> None:

    # 1. The game: the whole screen, and the sound of the game's app only (track 2).
    _make_scene(obs=obs, scene_name=GAME_SCENE)
    _make_input(obs=obs,
                scene_name=GAME_SCENE,
                input_name=SCREEN_INPUT,
                input_kind="screen_capture",
                input_settings={"type": 0, "display_uuid": _find_main_display_uuid(), "show_cursor": True})
    _fit_to_canvas(obs=obs, scene_name=GAME_SCENE, source_name=SCREEN_INPUT)
    _make_input(obs=obs,
                scene_name=GAME_SCENE,
                input_name=GAME_SOUND_INPUT,
                input_kind="sck_audio_capture",
                input_settings={"type": SCK_SOUND_OF_ONE_APP, "application": _find_app_bundle_id(app_name=game_app)})
    obs.call(request_type="SetInputAudioTracks",
             request_data={"inputName": GAME_SOUND_INPUT, "inputAudioTracks": GAME_SOUND_TRACKS})

    # 2. Your voice: the default microphone (track 3). OBS's global desktop and microphone sounds go to no track.
    _make_input(obs=obs,
                scene_name=GAME_SCENE,
                input_name=VOICE_INPUT,
                input_kind="coreaudio_input_capture",
                input_settings={"device_id": "default"})
    obs.call(request_type="SetInputAudioTracks",
             request_data={"inputName": VOICE_INPUT, "inputAudioTracks": VOICE_TRACKS})
    _silence_global_audio(obs=obs)

    # 3. Your face: the camera in its own scene, so it stays out of the game picture, recorded to its own file.
    _make_scene(obs=obs, scene_name=FACE_SCENE)
    _make_input(obs=obs,
                scene_name=FACE_SCENE,
                input_name=CAMERA_INPUT,
                input_kind="av_capture_input_v2",
                input_settings={})
    camera_device = _find_camera_device(obs=obs, camera_name=camera_name)
    obs.call(request_type="SetInputSettings",
             request_data={"inputName": CAMERA_INPUT, "inputSettings": {"device": camera_device}, "overlay": True})
    _add_face_recorder(obs=obs, recording_folder=recording_folder)

    # 4. The main recording: MKV with three sound tracks, shown scene = the game.
    _set_recording_output(obs=obs, recording_folder=recording_folder)
    obs.call(request_type="SetCurrentProgramScene", request_data={"sceneName": GAME_SCENE})
    _print_setup(obs=obs, recording_folder=recording_folder)


def set_up_obs(game_app: str,
               camera_name: str | None,
               recording_folder: Path) -> None:
    """Build the OBS scenes so game, game sound, face and voice are recorded as separate synced tracks."""
    recording_folder.mkdir(parents=True, exist_ok=True)
    with connect(OBS_ADDRESS) as socket:
        obs = ObsConnection(socket=socket)
        _build_scenes(obs=obs,
                      game_app=game_app,
                      camera_name=camera_name,
                      recording_folder=recording_folder)


def start_recording(countdown_seconds: int) -> None:
    """Say the countdown aloud, one number a second, then start the recording, so you know when it begins."""
    # Spoken numbers: a short system beep was too quiet to notice while playing.
    for seconds_left in range(countdown_seconds, 0, -1):
        print(f"recording starts in {seconds_left}")
        spoken_started = time.monotonic()
        subprocess.run(args=["say", str(seconds_left)], check=True)
        time.sleep(max(0.0, 1.0 - (time.monotonic() - spoken_started)))
    with connect(OBS_ADDRESS) as socket:
        obs = ObsConnection(socket=socket)
        obs.call(request_type="StartRecord")
    subprocess.run(args=["say", "recording"], check=True)
    print("recording started")


def stop_recording() -> None:
    """Stop the recording and say where the game file went."""
    with connect(OBS_ADDRESS) as socket:
        obs = ObsConnection(socket=socket)
        output_path = obs.call(request_type="StopRecord")["outputPath"]
    print(f"recording stopped: {output_path}")


def split_recording(recording: Path) -> None:
    """Write the game picture, the game sound and your voice of one recording as three separate files beside it."""
    stream_list = _list_streams(recording=recording)
    audio_stream_count = sum(1 for stream in stream_list if stream["codec_type"] == "audio")
    print(f"{recording.name}: {len(stream_list)} streams, {audio_stream_count} sound tracks")
    if audio_stream_count < 3:
        raise SystemExit("The recording has fewer than 3 sound tracks: run setup again, then record again")
    base_name = recording.with_suffix("")
    output_list = [(["-map", "0:v:0", "-c", "copy"], f"{base_name} - game picture.mp4"),
                   (["-map", "0:a:1", "-c:a", "pcm_s16le"], f"{base_name} - game sound.wav"),
                   (["-map", "0:a:2", "-c:a", "pcm_s16le"], f"{base_name} - my voice.wav")]
    for map_arguments, output_path in output_list:
        ffmpeg_command = ["ffmpeg", "-v", "error", "-y", "-i", str(recording), *map_arguments, output_path]
        subprocess.run(args=ffmpeg_command, check=True)
        print(f"written: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    command_parsers = parser.add_subparsers(dest="command", required=True)
    setup_parser = command_parsers.add_parser("setup", help="build the OBS scenes and the recording settings")
    setup_parser.add_argument("--game-app", required=True, help='the app whose sound is the game sound, e.g. "Firefox"')
    setup_parser.add_argument("--camera", default=None, help="part of the camera's name; the first camera if left out")
    setup_parser.add_argument("--folder", type=Path, default=DEFAULT_RECORDING_FOLDER, help="where recordings go")
    start_parser = command_parsers.add_parser("start", help="say a countdown aloud, then start recording")
    start_parser.add_argument("--countdown", type=int, default=3, help="seconds counted aloud before the recording starts")
    command_parsers.add_parser("stop", help="stop recording")
    split_parser = command_parsers.add_parser("split", help="split one recording into picture, game sound and voice")
    split_parser.add_argument("recording", type=Path, help="the game .mkv file OBS wrote")
    arguments = parser.parse_args()
    if arguments.command == "setup":
        set_up_obs(game_app=arguments.game_app, camera_name=arguments.camera, recording_folder=arguments.folder)
    elif arguments.command == "start":
        start_recording(countdown_seconds=arguments.countdown)
    elif arguments.command == "stop":
        stop_recording()
    else:
        split_recording(recording=arguments.recording)


if __name__ == "__main__":
    sys.exit(main())
