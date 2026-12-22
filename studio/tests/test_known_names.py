"""Feature: the map's boxes know the countries, the rivers and the things that can travel a route, read from the files the map's own page
draws from, so the scene's form can suggest them and mark a name the map does not know."""

import importlib.util
import json
from pathlib import Path

import known_names_service


def test_the_places_come_as_rows_with_the_largest_city_first_and_a_missing_file_gives_none(tmp_path):
    row_list = known_names_service.read_place_rows()

    assert row_list[0][:2] == ["Tokyo", "Japan"]
    assert [row for row in row_list if not (-90 <= row[2] <= 90 and -180 <= row[3] <= 180)] == []
    assert known_names_service.read_place_rows(place_file=tmp_path / "gone.json") == []


def test_the_place_list_is_built_with_the_largest_city_first_then_the_landmarks_each_with_its_other_names_once():
    script_file = Path(__file__).resolve().parents[2] / "scripts" / "build_place_names.py"
    spec = importlib.util.spec_from_file_location("build_place_names_under_test", script_file)
    build_place_names = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_place_names)
    city_list = [{"name": "Paris", "adm0name": "United States of America", "pop_max": 25000, "point": [-95.5555, 33.66]},
                 {"name": "Paris", "adm0name": "France", "pop_max": 9904000, "nameascii": "Paris", "name_it": "Parigi", "name_es": "París", "point": [2.33139, 48.86864]},
                 {"name": None, "point": [0, 0]}]
    landmark_list = [{"name": "Cape Horn", "subregion": None, "region": "South America", "name_de": "Kap Hoorn", "name_fr": "Kap Hoorn", "point": [-67.28, -55.98]}]

    assert build_place_names.build_rows(city_list=city_list, landmark_list=landmark_list) == [
        ["Paris", "France", 48.869, 2.331, "París", "Parigi"],
        ["Paris", "United States of America", 33.66, -95.555, ],
        ["Cape Horn", "South America", -55.98, -67.28, "Kap Hoorn"]]


def test_the_countries_are_the_names_in_the_land_file_sorted_and_a_missing_file_gives_none_defect(tmp_path):
    # Defect: a country was typed from memory and a wrong one stopped the scene at the page. Fix: the server reads the names the page draws.
    land_file = tmp_path / "countries.json"
    land_file.write_text(json.dumps({"objects": {"countries": {"geometries": [
        {"properties": {"name": "Germany"}}, {"properties": {"name": "France"}}, {"properties": {}}, {"type": "Polygon"}]}}}), encoding="utf-8")

    assert known_names_service.read_country_names(countries_file=land_file) == ["France", "Germany"]
    assert known_names_service.read_country_names(countries_file=tmp_path / "not-fetched.json") == []


def test_the_rivers_are_each_files_name_and_english_name_and_a_missing_file_is_skipped_defect(tmp_path):
    # Defect: a river was typed from memory; the page matches `name` and `name_en` without case. Fix: both are offered.
    river_file = tmp_path / "rivers.geojson"
    river_file.write_text(json.dumps({"features": [{"properties": {"name": "Saale", "name_en": "Saale"}},
                                                    {"properties": {"name": "Rhein", "name_en": "Rhine"}},
                                                    {"properties": {"name": None, "name_en": None}}, {"properties": None}]}), encoding="utf-8")

    assert known_names_service.read_river_names(river_file_list=[river_file, tmp_path / "not-fetched.geojson"]) == ["Rhein", "Rhine", "Saale"]
    assert known_names_service.read_river_names(river_file_list=[]) == []


def test_the_things_that_travel_are_the_picture_names_with_spaces_and_a_missing_folder_is_skipped_defect(tmp_path):
    # Defect: what travels a route had to be typed with the code word `object:`. Fix: the words are suggested from the pictures.
    (tmp_path / "objects-3d").mkdir()
    (tmp_path / "objects-3d" / "articulated-lorry.png").write_bytes(b"")
    (tmp_path / "objects-3d" / "credits.json").write_text("{}", encoding="utf-8")
    (tmp_path / "props").mkdir()
    (tmp_path / "props" / "ship.png").write_bytes(b"")

    assert known_names_service.read_object_names(object_dir_list=[tmp_path / "objects-3d", tmp_path / "props", tmp_path / "gone"]) == ["articulated lorry", "ship"]


def test_the_lists_the_page_gets_say_which_are_matched_by_case_and_leave_out_a_list_with_no_names():
    known = known_names_service.load_known_names()

    assert known["countries"]["isCaseSensitive"] is True and "Germany" in known["countries"]["names"]
    assert known["rivers"]["isCaseSensitive"] is False and "Saale" in known["rivers"]["names"]
    assert known["objects"]["isCaseSensitive"] is False and "ship" in known["objects"]["names"]
    assert all(entry["names"] for entry in known.values())


def test_a_gantts_unit_of_time_is_suggested_from_day_to_year_defect():
    # Defect: the gantt's "Unit of time" was a bare typing box, and a critic typed "days" and "wk" without knowing what draws.
    assert known_names_service.load_known_names()["time_units"] == {"names": ["day", "week", "month", "quarter", "year"], "isCaseSensitive": False}
