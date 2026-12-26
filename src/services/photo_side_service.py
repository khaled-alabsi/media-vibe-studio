"""Finds the tall photos whose main face stands too near the left or right side of a tall video: a phone's player enlarges such a
video to fill its screen and cuts about 100 px off each side (constitution rule 8), and the face's edge goes with it."""

from pathlib import Path

from PIL import Image

from services import photo_face_service

PHOTO_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp")   # the picture files a face is searched in
CUT_SIDE_SHARE = 100 / 1080                           # what a phone's player cuts off each side of a tall video, as a share of its width
MAX_TALL_ASPECT = 0.6                                 # a photo wider than this against its height is wider than the frame, and the tool chooses its part


def _find_side_fault(photo: Path,
                     frame_aspect: float) -> str:
    """Give me the side ("left", "right") at which the photo's largest face reaches into the cut band, with the face's distance
    from it, or an empty text when the face is free of both bands."""

    # 1. Only a photo about as tall as the frame fills it whole, so its face stands where the photo has it.
    with Image.open(photo) as image:
        photo_aspect = image.width / image.height
    if photo_aspect > MAX_TALL_ASPECT:
        return ""
    face_list = photo_face_service.find_photo_faces(photo=photo)
    if not face_list:
        return ""

    # 2. The face's distance from each side of the frame, once the frame has cut off what the photo is wider than it.
    shown_share = min(1.0, frame_aspect / photo_aspect)
    hidden_share = (1 - shown_share) / 2
    main_face = face_list[0]
    distance_dict = {"left": (main_face["x"] - hidden_share) / shown_share,
                     "right": (1 - hidden_share - main_face["x"] - main_face["w"]) / shown_share}
    side = min(distance_dict, key=distance_dict.get)
    if distance_dict[side] >= CUT_SIDE_SHARE:
        return ""

    return f"{max(0, round(distance_dict[side] * 1080))} px from the {side} side"


def list_notes(scene_file_dict: dict[str, list[str]],
               media_dir: Path,
               frame_aspect: float) -> list[str]:
    """Give me one console line for each photo of a scene whose main face a phone cuts; `scene_file_dict` holds the files each
    scene shows over the whole frame, `media_dir` the project's files."""

    note_list = []
    for scene_id, file_list in scene_file_dict.items():
        for name in dict.fromkeys(file_list):
            photo = media_dir / name
            if not name.lower().endswith(PHOTO_SUFFIXES) or not photo.is_file():
                continue
            fault = _find_side_fault(photo=photo, frame_aspect=frame_aspect)
            if fault:
                note_list.append(f"  {scene_id}: the main face of the photo {name!r} stands {fault}, and phones cut 100 px off "
                                 "each side: cut the photo again with the face nearer its middle")

    return note_list
