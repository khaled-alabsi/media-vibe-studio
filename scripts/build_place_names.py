"""Writes assets/geo/place-names.json: the cities, islands and capes the Studio finds by name (globe, map, place_dive), from Natural Earth 1:10m
(public domain). Run it again only for a newer Natural Earth: .venv/bin/python scripts/build_place_names.py"""

from __future__ import annotations

import json
import ssl
import sys
import urllib.request
from pathlib import Path

import certifi

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.services import asset_fetch_service  # noqa: E402

PLACE_FILE = ROOT_DIR / "assets" / "geo" / "place-names.json"
CITY_URL = f"{asset_fetch_service.NATURAL_EARTH}/ne_10m_populated_places.geojson"
LANDMARK_URL = f"{asset_fetch_service.NATURAL_EARTH}/ne_10m_geography_regions_points.geojson"
NAME_KEYS = ("nameascii", "name_en", "name_de", "name_fr", "name_es", "name_it", "name_tr", "name_ar")     # the languages the Studio's videos are made in, and their neighbours'
COORDINATE_DIGITS = 3             # 0.001 degrees is about 100 m, finer than a pin on any map here
DOWNLOAD_LIMIT_SECONDS = 300      # 19 MB on a slow line


def read_features(url: str) -> list[dict]:
    """Give me the places of one Natural Earth file, each as its properties in small letters with its point."""

    # certifi's certificates: a python.org Python on macOS has none of its own
    context = ssl.create_default_context(cafile=certifi.where())
    with urllib.request.urlopen(url, timeout=DOWNLOAD_LIMIT_SECONDS, context=context) as answer:
        feature_list = json.load(answer)["features"]

    return [{**{key.lower(): value for key, value in feature["properties"].items()}, "point": feature["geometry"]["coordinates"]}
            for feature in feature_list]


def build_row(place: dict, country: str) -> list:
    """Give me one place as [name, country, latitude, longitude, its other names ...]."""

    name = place["name"]
    other_name_list = list(dict.fromkeys(str(place[key]) for key in NAME_KEYS if place.get(key) and str(place[key]) != name))
    longitude, latitude = place["point"][:2]

    return [name, country, round(latitude, COORDINATE_DIGITS), round(longitude, COORDINATE_DIGITS), *other_name_list]


def build_rows(city_list: list[dict], landmark_list: list[dict]) -> list[list]:
    """Give me every place as a row, the largest city first, so the first place of a name is the one most people mean."""

    sorted_city_list = sorted((city for city in city_list if city.get("name")), key=lambda city: -(city.get("pop_max") or 0))
    city_row_list = [build_row(place=city, country=city.get("adm0name") or "") for city in sorted_city_list]
    landmark_row_list = [build_row(place=place, country=place.get("subregion") or place.get("region") or "") for place in landmark_list if place.get("name")]

    return city_row_list + landmark_row_list


def main() -> None:
    """Fetch the two files and write the list, one place a line."""

    row_list = build_rows(city_list=read_features(url=CITY_URL), landmark_list=read_features(url=LANDMARK_URL))
    line_list = [json.dumps(row, ensure_ascii=False, separators=(",", ":")) for row in row_list]
    PLACE_FILE.parent.mkdir(parents=True, exist_ok=True)
    PLACE_FILE.write_text("[\n" + ",\n".join(line_list) + "\n]\n", encoding="utf-8")
    print(f"{len(row_list)} places in {PLACE_FILE.relative_to(ROOT_DIR)}, {PLACE_FILE.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
