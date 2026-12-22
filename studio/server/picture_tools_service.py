"""What a kept picture of a project can be asked, from the Picture part: its subject cut out of the background, and the places a
few words name on it.

The cut-out is the program's own (`image_cutout_service.build_cutout`): the model server's BEN3 when
`providers.background_removal.url` names one that answers, else the program's small silueta model; the result is kept in the
project's `media/` folder as a new picture. The places are the model server's Molmo 3 (`providers.pointing.url`,
`POST /v1/images/points`), asked as the program asks it for a `picture` scene's marks: the picture and the sentence
"Point to <words>."; every point it answers is given back as shares of the picture's width and height, so the page can draw
them on any size. Turning a picture into a drawing needs no call here: the scene is made on the page, and the drawing is made
when the video is built.
"""

from __future__ import annotations

import io
import sys
import tempfile
from pathlib import Path

from PIL import Image

import maker_service
import repo_paths
from studio_errors import StudioHostError, StudioRequestError

MAX_POINTS = 4                                            # a `picture` scene's marks are at most 4: the dots stop there
MAX_WORDS_CHARS = 80                                      # the program's limit on the words of one mark (`find`)
PICTURE_EXTENSIONS = (".png", ".jpg")                     # a recording is no picture to cut out or point at
CUT_OUT_NAME = "photo.png"                                # the name the picture has in the copy the cut-out reads


def _import_program_services() -> None:
    """Make the program's services importable; they are imported at the first call, never at the server's start."""

    program_source = str(repo_paths.D2V_DIR / "src")
    if program_source not in sys.path:
        sys.path.insert(0, program_source)


def _find_picture(project_dir: Path,
                  file_name: str) -> Path:
    """Give me the kept picture `file_name` of the project; a recording or an unknown name is refused in plain words."""

    picture = maker_service.find_media_file(project_dir=project_dir, file_name=file_name)
    if picture.suffix not in PICTURE_EXTENSIONS:
        raise StudioRequestError("This is a recording. Choose a picture (a .png or .jpg) to cut out or point at.")

    return picture


def cut_out_picture(project_dir: Path,
                    file_name: str,
                    title: str) -> dict:
    """Give me the kept picture's subject on a clear background, cropped to it, kept as a new picture of the project named
    "Cut out of <title>" (the picture's title on the page, its file name when it has none): {file, prompt, url}.
    StudioHostError saying why when neither BEN3 nor silueta can cut it out."""

    picture = _find_picture(project_dir=project_dir, file_name=file_name)
    _import_program_services()
    from services import image_cutout_service, model_endpoint_client   # imported at the first cut-out, not at server start

    if not image_cutout_service.is_server_named() and not image_cutout_service.is_available():
        raise StudioHostError("No cut-out model is set. "
                              + model_endpoint_client.describe_missing_url(kind=image_cutout_service.BACKGROUND_REMOVAL_KIND))
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / CUT_OUT_NAME
        with Image.open(picture) as photo:
            photo.convert("RGB").save(copy, format="PNG")
        try:
            cutout_path = image_cutout_service.build_cutout(str(copy))
        except Exception as failed:   # the cut-out reads a picture and a model; whatever broke is said on the page, never a crash
            raise StudioHostError(f"The cut-out could not be made: {failed}") from failed
        if cutout_path is None:
            raise StudioHostError("No cut-out could be made of this picture: the model server did not answer or found no clear "
                                  "subject, so the picture stays as it is.")
        cutout_bytes = Path(cutout_path).read_bytes()
    shown_title = title.strip() or picture.name

    return maker_service.keep_made_picture(project_dir=project_dir, prompt=f"Cut out of {shown_title}", picture_bytes=cutout_bytes)


def find_faces(project_dir: Path,
               file_name: str) -> dict:
    """Give me the faces of the kept picture, the largest first: {faces: [{x, y, w, h}]} in shares of its width and height; the
    list is empty when it shows none. The program's own small model finds them (`photo_face_service`): no server is asked."""

    picture = _find_picture(project_dir=project_dir, file_name=file_name)
    _import_program_services()
    from services import photo_face_service   # imported at the first search, not at server start

    return {"faces": photo_face_service.find_photo_faces(photo=picture)}


def find_points(project_dir: Path,
                file_name: str,
                words: str) -> dict:
    """Give me the places the pointing model finds for "Point to <words>." on the kept picture: {words, points: [{number,
    x, y}]}, x and y as shares of the picture's width and height, at most `MAX_POINTS`. StudioHostError saying why when no
    server is named or it does not answer or finds nothing."""

    words = words.strip().rstrip(".")
    if not words:
        raise StudioRequestError("Write what to point at first, for example: each engine.")
    if len(words) > MAX_WORDS_CHARS:
        raise StudioRequestError(f"Use at most {MAX_WORDS_CHARS} characters to say what to point at.")
    picture = _find_picture(project_dir=project_dir, file_name=file_name)
    _import_program_services()
    from models.model_endpoint import MultipartFileSpec
    from models.model_endpoint_errors import ModelEndpointError
    from services import mark_pointing_service, model_endpoint_client

    endpoint_list = model_endpoint_client.find_endpoints(kind=mark_pointing_service.POINTING_KIND)
    if not endpoint_list:
        raise StudioHostError("No pointing model is set. "
                              + model_endpoint_client.describe_missing_url(kind=mark_pointing_service.POINTING_KIND))
    endpoint = endpoint_list[0]
    with Image.open(picture) as photo:
        rgb = photo.convert("RGB")
    buffer = io.BytesIO()
    rgb.save(buffer, format="PNG")
    field_dict = {"prompt": f"Point to {words}."}
    if endpoint.model:
        field_dict["model"] = endpoint.model
    file_dict = {"image": MultipartFileSpec(file_name=mark_pointing_service.FRAME_FILE_NAME, content=buffer.getvalue(),
                                            media_type="image/png")}
    try:
        answer = model_endpoint_client.send_multipart(endpoint=endpoint, path=mark_pointing_service.POINTING_PATH,
                                                      field_dict=field_dict, file_dict=file_dict)
    except ModelEndpointError as failed:
        raise StudioHostError(f"The pointing model did not answer: {failed}") from failed
    item_list = answer.get("data") if isinstance(answer, dict) else None
    point_list = [{"x": float(item["x"]), "y": float(item["y"])} for item in item_list or []
                  if isinstance(item, dict) and _is_number(item.get("x")) and _is_number(item.get("y"))]
    if not point_list:
        raise StudioHostError(f"The pointing model found nothing for \"{words}\" in this picture. Say it another way.")

    return {"words": words, "points": [{"number": number,
                                        "x": round(min(max(point["x"] / rgb.width, 0.0), 1.0), 4),
                                        "y": round(min(max(point["y"] / rgb.height, 0.0), 1.0), 4)}
                                       for number, point in enumerate(point_list[:MAX_POINTS], start=1)]}


def _is_number(candidate: object) -> bool:
    return isinstance(candidate, (int, float)) and not isinstance(candidate, bool)
