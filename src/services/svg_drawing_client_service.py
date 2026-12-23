"""A scene's picture redrawn as an SVG drawing in named parts (a mouth, teeth, an arm), for the `svg_drawing` tool, whose
parts appear and move one by one. The model server's Unlimited SVG draws it (`providers.svg_drawing.url`,
`POST /v1/images/svg`), which takes one to two and a half minutes, so each drawing is kept in `DRAWINGS_DIR` under the
picture's content and made once. A scene names the parts it moves in its own words; each is matched to a part of the
drawing here, and a word that matches none is refused with the list of the drawing's parts."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from xml.etree import ElementTree

import config
from models.model_endpoint import ModelEndpointSpec
from models.model_endpoint import MultipartFileSpec
from models.model_endpoint_errors import ModelEndpointError
from models.validation_report import ValidationReport
from services import model_endpoint_client

__all__ = ["DRAWINGS_DIR", "SVG_DRAWING_KIND", "build_drawing_data", "find_part_id", "list_part_ids",
           "list_ready_pictures"]

TEMPLATE = "svg_drawing"                                      # the web template whose picture becomes a drawing
SVG_DRAWING_KIND = "svg_drawing"                              # the kind of `providers.svg_drawing`
SVG_DRAWING_PATH = "images/svg"                               # where a model server is asked for a drawing, under its `/v1`
DRAWINGS_DIR = config.PLAYBOOK_ROOT / "assets" / "drawings-made"  # `<picture hash>.svg`: each drawing made once and kept
HASH_LENGTH = 16
SVG_NAMESPACE = "{http://www.w3.org/2000/svg}"
BACKGROUND_PART_ID = "background"                             # the white sheet Unlimited SVG draws first: never a part
PART_WORD_SPLIT = re.compile(r"[-_\s]+")


def list_part_ids(svg_text: str) -> list[str]:
    """Give me the names of the drawing's parts, in the order they are painted: its top-level named groups, the
    background sheet left out."""

    root = ElementTree.fromstring(svg_text)
    group_list = [child for child in root if child.tag == f"{SVG_NAMESPACE}g" and child.get("id")]

    return [group.get("id") for group in group_list if group.get("id") != BACKGROUND_PART_ID]


def find_part_id(words: str,
                 part_id_list: list[str]) -> str | None:
    """Give me the drawing's part that `words` name ("jaw" may be the part `mouth` only when the drawing says so): the
    part of that name, else the one part whose name holds every word, else None."""

    wanted = words.strip().lower()
    if wanted in part_id_list:
        return wanted
    wanted_word_set = set(PART_WORD_SPLIT.split(wanted)) - {""}
    holding_list = [part_id for part_id in part_id_list if wanted_word_set <= set(PART_WORD_SPLIT.split(part_id))]

    return holding_list[0] if len(holding_list) == 1 else None


def _ask_server_for_drawing(endpoint: ModelEndpointSpec,
                            picture_bytes: bytes) -> str:
    """Give me the picture redrawn by the model server at `endpoint`; ModelEndpointError naming it when it gives none."""

    field_dict = {"model": endpoint.model} if endpoint.model else {}
    file_dict = {"image": MultipartFileSpec(file_name="picture.png", content=picture_bytes,
                                            media_type="application/octet-stream")}
    answer = model_endpoint_client.send_multipart(endpoint=endpoint, path=SVG_DRAWING_PATH, field_dict=field_dict,
                                                  file_dict=file_dict)
    item = model_endpoint_client.read_first_data_item(endpoint=endpoint, path=SVG_DRAWING_PATH, answer=answer)
    svg_text = item.get("svg")
    if not isinstance(svg_text, str) or not svg_text.strip():
        raise ModelEndpointError(url=endpoint.base_url, status=200, detail="its drawing has no SVG text")

    return svg_text


def _find_drawing_path(picture_bytes: bytes) -> Path:

    return DRAWINGS_DIR / f"{hashlib.sha256(picture_bytes).hexdigest()[:HASH_LENGTH]}.svg"


def list_ready_pictures(picture_path_list: list[Path]) -> list[Path]:
    """Give me the pictures of the list whose drawing is kept, so they need no server."""

    if not DRAWINGS_DIR.is_dir():
        return []

    return [picture_path for picture_path in picture_path_list if _find_drawing_path(picture_bytes=picture_path.read_bytes()).is_file()]


def _load_drawing(picture_path: Path) -> str | None:
    """Give me the drawing of the picture at `picture_path`: the kept one, else a new one from the server, kept; None
    when it is not kept and no server is set for drawings."""

    picture_bytes = picture_path.read_bytes()
    drawing_path = _find_drawing_path(picture_bytes=picture_bytes)
    if drawing_path.is_file():
        return drawing_path.read_text(encoding="utf-8")
    endpoint_list = model_endpoint_client.find_endpoints(kind=SVG_DRAWING_KIND)
    if not endpoint_list:
        return None
    svg_text = _ask_server_for_drawing(endpoint=endpoint_list[0], picture_bytes=picture_bytes)
    DRAWINGS_DIR.mkdir(parents=True, exist_ok=True)
    drawing_path.write_text(svg_text, encoding="utf-8")

    return svg_text


def build_drawing_data(template_data: dict,
                       report: ValidationReport,
                       used_id_set: set[str] | None = None) -> dict | None:
    """Give me an `svg_drawing` scene's data with its drawing (`svg`) and each named part's group in the drawing
    (`parts[].group`), or None after adding to `report` why there is none. `template_data["src"]` is the picture's file,
    as the picture sources were resolved. `used_id_set` holds the parts the actions name: a part none names (one just added, its
    word not typed yet) is left out when the drawing lacks it, since it changes nothing on the picture."""

    if not Path(template_data["src"]).is_file():      # words that name no kind of picture ("a rocket")
        report.add("DRAWING_PICTURE_UNKNOWN", f"the words {template_data['src']!r} name no picture",
                   fix="name the picture by its kind: `object:t-rex`, `make:salt shaker` or `resource:<file name>`")
        return None
    try:
        svg_text = _load_drawing(picture_path=Path(template_data["src"]))
        reason = "no server is set for drawings: `providers.svg_drawing.url` is empty" if svg_text is None else ""
    except ModelEndpointError as failed:
        svg_text, reason = None, str(failed)
    if svg_text is None:
        report.add("DRAWING_NOT_MADE", f"the picture {template_data['src']} could not be redrawn: {reason}",
                   fix="set `providers.svg_drawing.url` to a model server with unlimited-svg (`mvs-sp serve-models` on a "
                       "Mac), or show the picture with another tool")
        return None
    part_id_list = list_part_ids(svg_text=svg_text)
    part_list = []
    for part in template_data.get("parts", []):
        group = find_part_id(words=part["name"], part_id_list=part_id_list)
        if group is None and used_id_set is not None and part["id"] not in used_id_set:
            continue
        if group is None:
            report.add("DRAWING_PART_UNKNOWN", f"the drawing has no part {part['name']!r}",
                       fix=f"name one of the drawing's parts: {', '.join(part_id_list)}")
            continue
        part_list.append({**part, "group": group})
    if not report.ok:
        return None

    return {**template_data, "svg": svg_text, "parts": part_list, "part_order": part_id_list}
