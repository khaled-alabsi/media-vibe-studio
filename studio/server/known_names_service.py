"""The names a map's boxes take, read from the files the map's own page draws from: the countries, the rivers and the things that
can travel a route. The scene's form checks a typed country or river against them, so a name the map does not know is red at once
and not only when the page fails to draw it."""

from __future__ import annotations

import json
from pathlib import Path

import repo_paths

COUNTRIES_FILE = repo_paths.NODE_MODULES_DIR / "world-atlas" / "countries-50m.json"   # the file the map page draws its land from
RIVER_FILE_LIST = [repo_paths.D2V_DIR / "assets" / "downloaded" / "geo" / "ne_10m_rivers_lake_centerlines.geojson",
                   repo_paths.D2V_DIR / "assets" / "downloaded" / "geo" / "ne_10m_rivers_europe.geojson"]
PLACE_FILE = repo_paths.D2V_DIR / "assets" / "geo" / "place-names.json"   # made by scripts/build_place_names.py
TIME_UNIT_NAMES = ("day", "week", "month", "quarter", "year")   # a gantt's unit of time, offered as suggestions; any other word stays allowed
OBJECT_DIR_LIST = [repo_paths.D2V_DIR / "assets" / "objects-3d",
                   repo_paths.D2V_DIR / "assets" / "objects-made",
                   repo_paths.D2V_DIR / "assets" / "props"]


def read_country_names(countries_file: Path = COUNTRIES_FILE) -> list[str]:
    """Give me the name of every country the map can colour, sorted; none when the file was not fetched."""

    if not countries_file.is_file():
        return []
    world = json.loads(countries_file.read_text(encoding="utf-8"))
    geometry_list = world.get("objects", {}).get("countries", {}).get("geometries", [])

    return sorted({geometry["properties"]["name"] for geometry in geometry_list if geometry.get("properties", {}).get("name")})


def read_river_names(river_file_list: list[Path] = RIVER_FILE_LIST) -> list[str]:
    """Give me the name of every river the map can draw, as Natural Earth names it (its own name and its English one), sorted;
    none when the files were not fetched."""

    name_set: set[str] = set()
    for river_file in river_file_list:
        if not river_file.is_file():
            continue
        for feature in json.loads(river_file.read_text(encoding="utf-8")).get("features", []):
            for key in ("name", "name_en"):
                name = (feature.get("properties") or {}).get(key)
                if name:
                    name_set.add(name)

    return sorted(name_set)


def read_place_rows(place_file: Path = PLACE_FILE) -> list[list]:
    """Give me the cities, islands and capes of the earth as [name, country, latitude, longitude, other names ...], the largest city
    first; none when the file is not there."""

    return json.loads(place_file.read_text(encoding="utf-8")) if place_file.is_file() else []


def read_object_names(object_dir_list: list[Path] = OBJECT_DIR_LIST) -> list[str]:
    """Give me the name of every picture of a thing that can travel a route (`object:ship`): each picture's file name with its
    hyphens as spaces, sorted; none for a folder that is not there."""

    name_set = {picture.stem.replace("-", " ") for folder in object_dir_list if folder.is_dir() for picture in folder.glob("*.png")}

    return sorted(name_set)


def read_drawing_names(object_dir_list: list[Path] = OBJECT_DIR_LIST) -> list[str]:
    """Give me the name of every library picture that can become a drawing whose parts move here: all of them with a drawing server, else
    those whose drawing is kept already."""

    from services import model_endpoint_client, svg_drawing_client_service  # noqa: PLC0415  the program's source is on the path by the time this runs

    if model_endpoint_client.find_endpoints(kind=svg_drawing_client_service.SVG_DRAWING_KIND):
        return read_object_names(object_dir_list=object_dir_list)
    picture_path_list = [picture for folder in object_dir_list if folder.is_dir() for picture in folder.glob("*.png")]
    ready_list = svg_drawing_client_service.list_ready_pictures(picture_path_list=picture_path_list)

    return sorted({picture.stem.replace("-", " ") for picture in ready_list})


def load_known_names() -> dict:
    """Give me the lists the scene's boxes suggest or check against, each as {names, isCaseSensitive}: the map's countries (the page
    matches them by case), its rivers (matched without case), the things that travel a route and the pictures that can become a drawing. A list
    with no names is left out."""

    list_dict = {"countries": {"names": read_country_names(), "isCaseSensitive": True},
                 "rivers": {"names": read_river_names(), "isCaseSensitive": False},
                 "objects": {"names": read_object_names(), "isCaseSensitive": False},
                 "drawings": {"names": read_drawing_names(), "isCaseSensitive": False},
                 "time_units": {"names": list(TIME_UNIT_NAMES), "isCaseSensitive": False}}

    return {name: known for name, known in list_dict.items() if known["names"]}
