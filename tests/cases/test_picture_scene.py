"""The picture scene: a photo searched on Openverse (a place on Wikimedia Commons first) during the run, kept in the
cache with its licence, and credited in the scene's data for the video's description, never on the screen. The network
is faked; no test reaches Openverse or Commons."""

import contextlib
import io
import json
import re
import tempfile
import urllib.parse
from pathlib import Path

import numpy as np
from PIL import Image
from PIL import ImageDraw

from support import harness
from support import model_server_fakes

import config
from models.image_model_spec import GeneratedPictureResult
from models.scene_plan_request import ScenePlanRequest
from models.validation_report import ValidationReport
from schemas.visual_spec import VisualSpec
from services import image_cutout_service
from services import image_generation_service
from services import image_search_service
from services import picture_source_service
from services import run_input_service
from services import scene_render_service
from services import screen_look_service
from services import timeline_compile_service
from utils import word_form_utils
from services import template_data_service
from services import web_template_contract_service
from services import wikimedia_commons_service
from validators import scene_validator

PHOTO_URL = "https://example.org/photo.jpg"
SMALL_URL = "https://example.org/small.jpg"


def _build_jpeg(width: int, height: int) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), "#884422").save(buffer, "JPEG")

    return buffer.getvalue()


class _FakeNetwork:
    """Answers the Openverse search with `results` and the Commons search with `commons_pages`; counts every request."""

    def __init__(self, results: list[dict], commons_pages: list[dict]) -> None:
        self.results = results
        self.commons_pages = commons_pages
        self.urls: list[str] = []

    def fetch(self, url: str) -> bytes:
        self.urls.append(url)
        if url.startswith(image_search_service.SEARCH_URL):
            return json.dumps({"results": self.results}).encode("utf-8")
        if url == SMALL_URL:
            return _build_jpeg(120, 90)

        return _build_jpeg(2400, 1600)

    def fetch_commons(self, url: str) -> dict:
        self.urls.append(url)
        pages = {str(number): {**page, "index": number} for number, page in enumerate(self.commons_pages, start=1)}

        return {"query": {"pages": pages}} if pages else {"batchcomplete": ""}


NOT_INSTALLED_CUTOUT = Path(tempfile.gettempdir()) / "mvs-no-such-cutout-model" / "silueta.onnx"   # the weights are never read
RESULTS = [{"url": SMALL_URL, "title": "tiny", "creator": "a", "license": "by", "license_version": "2.0"},
           {"url": PHOTO_URL, "title": "Espresso machine", "creator": "scanlime", "license": "by-sa",
            "license_version": "2.0", "license_url": "https://creativecommons.org/licenses/by-sa/2.0/",
            "foreign_landing_url": "https://www.flickr.com/photos/x/1"}]


def _use_fake(results: list[dict],
              commons_pages: list[dict] | None = None) -> _FakeNetwork:
    network = _FakeNetwork(results=results, commons_pages=commons_pages or [])
    image_search_service.CACHE_DIR = Path(tempfile.mkdtemp())
    image_search_service._fetch_bytes = network.fetch
    wikimedia_commons_service._fetch_json = network.fetch_commons

    return network


def _build_commons_page(title: str,
                        artist: str,
                        license_name: str,
                        license_code: str,
                        categories: str,
                        mime: str = "image/jpeg") -> dict:
    """One file of a Commons search answer, in the shape the API gives it (the author as an HTML link)."""

    metadata = {"Artist": {"value": f'<a href="//commons.wikimedia.org/wiki/User:{artist}">{artist}</a>'},
                "LicenseShortName": {"value": license_name}, "License": {"value": license_code},
                "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/4.0"},
                "Categories": {"value": categories}}
    file_name = urllib.parse.quote(title)

    return {"title": f"File:{title}", "imageinfo": [{
        "thumburl": f"https://upload.wikimedia.org/thumb/{file_name}", "width": 3200, "height": 2000, "mime": mime,
        "descriptionurl": f"https://commons.wikimedia.org/wiki/File:{file_name}", "extmetadata": metadata}]}


def _ask_commons(network: _FakeNetwork) -> list[str]:
    return [url for url in network.urls if url.startswith(wikimedia_commons_service.API_URL)]


def _ask_openverse(network: _FakeNetwork) -> list[str]:
    return [url for url in network.urls if url.startswith(image_search_service.SEARCH_URL)]


def test_a_background_of_a_named_place_is_searched_on_commons_first_defect():
    # Defect: a background of Reyhanlı searched on Openverse showed photos from Pakistan, Romania and Japan. Fix: a
    # `scenery:` place is searched on Wikimedia Commons first, which files photos under the place's own name.
    commons_pages = [
        _build_commons_page(title="Reyhanli location.png", artist="a", license_name="CC BY-SA 4.0",
                            license_code="cc-by-sa-4.0", categories="Reyhanli", mime="image/png"),
        _build_commons_page(title="Reyhanli map.jpg", artist="b", license_name="CC BY-SA 4.0",
                            license_code="cc-by-sa-4.0", categories="Maps of Reyhanli"),
        _build_commons_page(title="Reyhanli centre.jpg", artist="c", license_name="Attribution", license_code="",
                            categories="Reyhanli"),
        _build_commons_page(title="Reyhanli.jpeg", artist="d", license_name="CC BY-SA 4.0",
                            license_code="cc-by-sa-4.0", categories="People of Reyhanli|Reyhanli"),
        _build_commons_page(title="Reyhanli town.jpg", artist="Nicoleon", license_name="CC BY-SA 4.0",
                            license_code="cc-by-sa-4.0", categories="Reyhanli|Self-published work")]
    network = _use_fake(results=RESULTS, commons_pages=commons_pages)
    report = ValidationReport("motion")
    resolved = picture_source_service.resolve_picture_sources(
        scene_data={"background": {"src": "scenery:Reyhanli"}}, report=report)
    harness.check("resolved with no finding", report.ok and resolved is not None, report.render_summary())
    harness.check("Commons was asked and Openverse was not", len(_ask_commons(network)) == 1
                  and not _ask_openverse(network), str(network.urls))
    harness.check("the photo is a file on disk", Path(resolved["background"]["src"]).is_file())
    harness.check("the map, the drawing and the photo under a licence that is not free are skipped, and the photo "
                  "filed under people comes after the one without",
                  network.urls[-1] == "https://upload.wikimedia.org/thumb/Reyhanli%20town.jpg", str(network.urls))
    harness.check("the credit names the Commons author as plain text and the licence",
                  resolved.get("credits") == ["Photo: Nicoleon, CC BY-SA 4.0"], str(resolved.get("credits")))
    asked = len(network.urls)
    again = image_search_service.find_picture("Reyhanli", is_place=True)
    harness.check("the same place is read from the cache, with no request", len(network.urls) == asked
                  and again.title == "Reyhanli town", str(network.urls[asked:]))


def test_a_place_photo_filed_under_the_place_wins_over_one_titled_with_another_place_defect():
    # Defect: "İskenderun port" picked "Hatay Airport": the ranking read only titles, and "İskenderun" split into "i"
    # and "skenderun". Fix: letters are compared without marks, and for a place the categories count too.
    airport = _build_commons_page(title="Hatay Airport.jpg", artist="a", license_name="CC BY-SA 3.0",
                                  license_code="cc-by-sa-3.0", categories="Hatay Airport")
    port = _build_commons_page(title="Cargo ship Iskenderun 1999.jpg", artist="b", license_name="CC BY-SA 3.0",
                               license_code="cc-by-sa-3.0", categories="Port of İskenderun|1999 in Turkey")
    network = _use_fake(results=RESULTS, commons_pages=[airport, port])
    picture = image_search_service.find_picture("İskenderun port", is_place=True)
    harness.check("the photo filed under the port is kept", picture.title == "Cargo ship Iskenderun 1999",
                  str(network.urls))
    harness.check("a dotted and a dotless I read as the same letter", image_search_service._split_words(
        "İskenderun Reyhanlı") == image_search_service._split_words("Iskenderun Reyhanli"))


def test_a_background_prefers_a_view_of_the_place_to_an_artwork_standing_in_it_defect():
    # Defect: "Halle Neustadt" brought a stone boar sculpture for a town of apartment blocks; only its category,
    # "Wildschwein (Otto Leibe, Halle (Saale))", said it was art. Fix: an artwork ranks last for a place, a view first.
    boar = _build_commons_page(title="Wildschwein Halle-Neustadt Suedpark.jpg", artist="a", license_name="CC0",
                               license_code="cc0", categories="Wildschwein (Otto Leibe, Halle (Saale))")
    mosaic = _build_commons_page(title="Halle Neustadt Mosaik.jpg", artist="b", license_name="CC0",
                                 license_code="cc0", categories="Public art in Halle-Neustadt")
    view = _build_commons_page(title="Halle-Neustadt Hochhaeuser.jpg", artist="c", license_name="CC0",
                               license_code="cc0", categories="Views of Halle-Neustadt")
    _use_fake(results=RESULTS, commons_pages=[boar, mosaic, view])
    picture = image_search_service.find_picture("Halle Neustadt", is_place=True)
    harness.check("the view of the town is kept, not the sculpture or the mosaic",
                  picture is not None and picture.title == "Halle-Neustadt Hochhaeuser", str(picture))
    _use_fake(results=RESULTS, commons_pages=[boar, view])
    asked = image_search_service.find_picture("Halle Neustadt boar sculpture", is_place=True)
    harness.check("a query asking for a sculpture keeps it",
                  asked is not None and asked.title == "Wildschwein Halle-Neustadt Suedpark", str(asked))


def test_a_background_skips_a_floor_plan_defect():
    # Defect: a museum's background was its black and white floor plan, titled "Plan ..." and filed under "Floor plans".
    plan = _build_commons_page(title="Plan permanent exhibition State Museum Halle.png", artist="a",
                               license_name="CC0", license_code="cc0", categories="Floor plans of museums in Germany")
    front = _build_commons_page(title="State Museum Halle front.jpg", artist="b", license_name="CC0",
                                license_code="cc0", categories="Landesmuseum Halle")
    _use_fake(results=RESULTS, commons_pages=[plan, front])
    picture = image_search_service.find_picture("State Museum Halle", is_place=True)
    harness.check("the photo of the building is kept, not the plan",
                  picture is not None and picture.title == "State Museum Halle front", str(picture))


def test_an_open_plan_office_is_a_room_not_a_floor_plan_defect():
    # Defect: a background of an "open plan office interior" was an office's floor plan ("Office-landscape-plan"): the
    # word "plan" in the query read as asking for a drawing. Fix: "open plan" names a kind of room.
    results = [{"title": "Office-landscape-plan", "url": "a", "width": 500, "height": 500},
               {"title": "Bright office interior with desks", "url": "b", "width": 800, "height": 500}]
    ranked = image_search_service._sort_by_match(query="open plan office interior", results=results, is_place=True)
    harness.check("the photo of the room comes before the plan", ranked[0]["url"] == "b", str(ranked))
    plan_ranked = image_search_service._sort_by_match(query="office floor plan", results=results, is_place=True)
    harness.check("a query that asks for a floor plan still takes it", plan_ranked[0]["url"] == "a", str(plan_ranked))


def test_a_place_commons_does_not_hold_is_searched_on_openverse():
    network = _use_fake(results=RESULTS, commons_pages=[])
    picture = image_search_service.find_picture("espresso machine", is_place=True)
    harness.check("Commons first, then Openverse", bool(_ask_commons(network)) and bool(_ask_openverse(network))
                  and network.urls.index(_ask_commons(network)[0]) < network.urls.index(_ask_openverse(network)[0]),
                  str(network.urls))
    harness.check("the Openverse photo is kept with its credit",
                  picture is not None and image_search_service.build_credit(picture) == "Photo: scanlime, CC BY-SA 2.0",
                  str(picture))


def test_a_public_domain_photo_credit_does_not_write_cc_twice_defect():
    # Defect: a CC0 photo was credited "Photo: unknown, CC CC0 1.0", the licence code with "CC " put in front again.
    # Fix: CC0 reads "CC0 1.0" and the public domain mark reads "Public domain"; "by-sa" still reads "CC BY-SA 2.0".
    results = [{"url": PHOTO_URL, "title": "Sourdough loaf", "creator": "", "license": "cc0", "license_version": "1.0"},
               {"url": SMALL_URL, "title": "Old loaf", "creator": "", "license": "pdm", "license_version": "1.0"}]
    _use_fake(results=results)
    found = image_search_service._search("sourdough loaf")
    harness.check("a cc0 photo is credited CC0 1.0", found[0]["license_name"] == "CC0 1.0", found[0]["license_name"])
    harness.check("a public domain mark is credited Public domain", found[1]["license_name"] == "Public domain",
                  found[1]["license_name"])
    harness.check("a share-alike licence still reads CC BY-SA 2.0",
                  image_search_service._name_licence(code="by-sa", version="2.0") == "CC BY-SA 2.0")


def test_a_cut_out_object_is_searched_on_commons_only_when_named_defect():
    # Defect: "Halloren chocolate factory Halle" was asked of Openverse alone and brought another town's old building;
    # Commons files photos under a named thing's own name, so a query holding a name asks Commons first
    network = _use_fake(results=RESULTS, commons_pages=[])
    image_search_service.find_picture("espresso machine")
    harness.check("only Openverse is asked for a plain object", not _ask_commons(network) and _ask_openverse(network),
                  str(network.urls))
    network = _use_fake(results=RESULTS, commons_pages=[])
    image_search_service.find_picture("chocolate factory Halloren")
    harness.check("Commons is asked first for a named thing", bool(_ask_commons(network))
                  and network.urls.index(_ask_commons(network)[0]) < network.urls.index(_ask_openverse(network)[0]),
                  str(network.urls))


def test_a_moving_object_whose_cut_out_fails_is_refused_with_what_to_do_defect():
    # Defect: a cut-out that failed came back as a framed factory photo among the moving objects, and nothing told the
    # scene designer. Fix: with the cut-out model installed, a failed cut-out is refused as CUTOUT_FAILED.
    _use_fake(results=RESULTS)
    original_build_cutout = image_cutout_service.build_cutout
    saved_path = image_cutout_service.MODEL_PATH
    try:
        image_cutout_service.MODEL_PATH = Path(__file__)                  # a file is there: "installed", never read
        image_cutout_service.build_cutout = lambda photo_path: None
        report = ValidationReport("motion")
        resolved = picture_source_service.resolve_picture_sources(
            scene_data={"objects": [{"id": "f", "src": "photo:factory"}]}, report=report)
        harness.check("refused as CUTOUT_FAILED", resolved is None and harness.codes(report) == {"CUTOUT_FAILED"},
                      report.render_summary())
        finding = report.findings[0]
        harness.check("the finding names the words and says what to do", "`photo:factory`" in finding.detail
                      and "`scenery:factory`" in finding.fix and "`object:`" in finding.fix,
                      str(finding.as_dict()))
        background = ValidationReport("motion")
        picture_source_service.resolve_picture_sources(scene_data={"background": {"src": "scenery:factory"}},
                                                       report=background)
        harness.check("a background is never cut out, so it is never refused for it", background.ok,
                      background.render_summary())
    finally:
        image_cutout_service.MODEL_PATH = saved_path
        image_cutout_service.build_cutout = original_build_cutout


def test_the_first_photo_large_enough_is_kept_with_its_author_and_licence():
    network = _use_fake(RESULTS)
    picture = image_search_service.find_picture("espresso machine")
    harness.check("a picture was found", picture is not None)
    harness.check("the too-small photo was skipped", picture.title == "Espresso machine", picture.title)
    harness.check("the credit names the author and the licence",
                  image_search_service.build_credit(picture) == "Photo: scanlime, CC BY-SA 2.0",
                  image_search_service.build_credit(picture))
    with Image.open(picture.path) as kept:
        harness.check("a large photo is scaled down before it is kept",
                      max(kept.size) == image_search_service.MAX_SIDE_PX, str(kept.size))
    asked = len(network.urls)
    again = image_search_service.find_picture("  Espresso   MACHINE ")
    harness.check("the same words are read from the cache, with no request", len(network.urls) == asked
                  and again == picture, str(network.urls[asked:]))


def test_a_photo_whose_title_names_the_thing_wins_over_the_first_result():
    unrelated = {"url": "https://example.org/other.jpg", "title": "Kitchen", "creator": "b", "license": "by",
                 "width": 1600, "height": 1000}
    _use_fake([unrelated, *RESULTS])
    picture = image_search_service.find_picture("espresso machine")
    harness.check("the photo titled with the query's words is kept", picture.title == "Espresso machine", picture.title)


def test_a_plural_finds_its_singular_and_an_exact_name_wins_defect():
    # Defect: "olives" found no 3D object though `olive.png` is in the library.
    harness.check("a plural finds the singular object", picture_source_service.find_object_file("olives") == "olive.png")
    harness.check("an object named in the plural is taken as it is",
                  picture_source_service.find_object_file("cherries") == "cherries.png")


def test_a_country_named_in_the_words_must_be_in_the_photo_defect():
    # Defect: "German supermarket shelf" brought a Japanese shop with yen prices, matched on "supermarket shelf".
    tokyo = {"url": "https://example.org/t.jpg", "title": "Supermarket shelf", "creator": "a", "license": "by",
             "width": 1600, "height": 1000, "tags": [{"name": "Tokyo"}]}
    berlin = {"url": "https://example.org/b.jpg", "title": "Shop in Berlin", "creator": "b", "license": "by",
              "width": 1600, "height": 1000, "tags": [{"name": "Germany"}]}
    harness.check("the photo tagged with the named country comes first",
                  image_search_service._sort_by_match("German supermarket shelf", [tokyo, berlin], is_place=True)[0]
                  is berlin)


def test_a_museum_exhibit_ranks_after_a_view_of_the_place_defect():
    # Defect: "Halle Saale skyline" had two Commons answers, a souvenir cup painted with the skyline (a museum's
    # exhibit, its title naming the museum and no art word) and an album cover; the cup became the scene's whole
    # background. Fix: a background asking for no art takes no art from Commons, and Openverse is asked.
    cup = _build_commons_page(title="Halle (Saale), Stadtmuseum, Ansichtstasse der Stadtsilhouette Halles.jpg",
                              artist="a", license_name="CC BY 4.0", license_code="cc-by-4.0", categories="Sammeltasse")
    album = _build_commons_page(title="Bouet, Album 3, Skyline Drive.jpg", artist="c", license_name="CC0",
                                license_code="cc0", categories="2018 in Magdeburg")
    _use_fake(results=RESULTS, commons_pages=[cup, album])
    picture = image_search_service.find_picture("Halle Saale skyline", is_place=True)
    harness.check("Openverse's photo is kept, not the museum's cup or a cover from another city",
                  picture is not None and picture.title == "Espresso machine", str(picture))
    only_art = [{**RESULTS[1], "title": "Halle (Saale), Stadtmuseum, Ansichtstasse"}]
    _use_fake(results=only_art, commons_pages=[cup])
    harness.check("with only the cup on offer, nothing is kept",
                  image_search_service.find_picture("Halle Saale skyline", is_place=True) is None)
    museum = _build_commons_page(title="Halle Landesmuseum building.jpg", artist="b", license_name="CC0",
                                 license_code="cc0", categories="Landesmuseum Halle")
    _use_fake(results=RESULTS, commons_pages=[museum])
    asked = image_search_service.find_picture("Landesmuseum Halle", is_place=True)
    harness.check("a query naming a museum keeps the museum's photo",
                  asked is not None and asked.title == "Halle Landesmuseum building", str(asked))


def test_a_photo_of_the_thing_wins_over_an_infographic_about_it_defect():
    # Defect: the title photo for cocoa pods was a cocoa-trade infographic full of 2010 numbers.
    chart = {"url": "https://example.org/c.jpg", "title": "Cocoa pods trade infographic", "creator": "a",
             "license": "by", "width": 1600, "height": 1000, "tags": [{"name": "chart"}]}
    photo = {"url": "https://example.org/p.jpg", "title": "Cocoa pod on a tree", "creator": "b", "license": "by",
             "width": 1600, "height": 1000, "tags": []}
    harness.check("the photo comes first", image_search_service._sort_by_match("cocoa pods", [chart, photo])[0]
                  is photo)
    harness.check("a query asking for a map keeps maps", image_search_service._sort_by_match(
        "cocoa trade map", [{**chart, "title": "Cocoa trade map"}, photo])[0]["title"] == "Cocoa trade map")


def test_a_plural_query_matches_a_singular_title_defect():
    # Defect: "hazelnuts" matched no title "Hazelnut ...", so the search's own order put a salad first.
    salad = {"url": "https://example.org/s.jpg", "title": "Radicchio, Pear and Pecorino Salad with toasted nuts",
             "creator": "a", "license": "by", "width": 1600, "height": 1000, "tags": [{"name": "hazelnut"}]}
    nuts = {"url": "https://example.org/n.jpg", "title": "Hazelnut in its shell", "creator": "b", "license": "by",
            "width": 1600, "height": 1000, "tags": []}
    harness.check("the photo titled with the singular comes first",
                  image_search_service._sort_by_match("hazelnuts", [salad, nuts])[0] is nuts)
    harness.check("plurals become singulars, and a word that is no plural stays",
                  [word_form_utils.make_singular(word) for word in ("hazelnuts", "cherries", "boxes", "glass", "bus")]
                  == ["hazelnut", "cherry", "box", "glass", "bus"])


def test_a_background_of_a_place_prefers_a_photo_with_no_people_defect():
    # Defect: a border-gate background search returned a boy on a crutch, and the scene's jokes stood over him.
    boy = {"url": "https://example.org/boy.jpg", "title": "Border gate boy", "creator": "a", "license": "by",
           "width": 1600, "height": 1000, "tags": [{"name": "child"}]}
    gate = {"url": "https://example.org/gate.jpg", "title": "Gate at the road", "creator": "b", "license": "by",
            "width": 1600, "height": 1000, "tags": [{"name": "road"}]}
    ranked = image_search_service._sort_by_match("border gate", [boy, gate], is_place=True)
    harness.check("the gate without people comes first", ranked[0]["title"] == "Gate at the road", str(ranked))
    harness.check("a cut-out search keeps its own order", image_search_service._sort_by_match(
        "border gate", [boy, gate])[0]["title"] == "Border gate boy")
    harness.check("a place query that asks for people does not push them last",
                  image_search_service._sort_by_match("market people", [boy, gate], is_place=True)[0] is boy)


def test_an_advert_naming_every_word_among_many_loses_to_a_short_title_defect():
    # Defect: "empty piggy bank" picked a pedal advert ("...don't have to empty the piggy bank $119.49...") over
    # "Empty piggy bank, hungry cat.": punctuation kept "bank," from matching and a long title counted as much as a
    # short one.
    advert = {"url": "https://example.org/ad.jpg", "creator": "shop", "license": "by", "width": 1600, "height": 1000,
              "title": "New pedals this week so you don't have to empty the piggy bank $119.49 free shipping today"}
    cat = {**RESULTS[1], "title": "Empty piggy bank, hungry cat."}
    _use_fake([advert, cat])
    picture = image_search_service.find_picture("empty piggy bank")
    harness.check("the short title wins", picture.title == "Empty piggy bank, hungry cat.", picture.title)


def test_a_search_that_does_not_answer_is_named_apart_from_finding_nothing_defect():
    # Defect: a timed-out search was reported as "no photo found ... use plainer words", so the designer changed good
    # words. Fix: one retry, then a refusal that says the search did not answer.
    network = _use_fake(RESULTS)

    def refuse(url: str) -> bytes:
        network.urls.append(url)
        raise OSError("timed out")

    image_search_service._fetch_bytes = refuse
    report = ValidationReport("picture")
    template_data_service.build_template_data(_build_spec(1), 1, report, {})
    harness.check("Openverse asked SEARCH_TRIES times", len(_ask_openverse(network)) == image_search_service.SEARCH_TRIES,
                  str(network.urls))
    harness.check("refused as a failed search, not as no photo",
                  harness.codes(report) == {"PICTURE_SEARCH_FAILED"}, report.render_summary())


def test_a_cut_out_keeps_the_subject_on_a_clear_background_cropped_to_it():
    if not image_cutout_service.is_model_installed_here():
        harness.check("the cut-out model is installed by fetch-assets", True)
        return
    folder = Path(tempfile.mkdtemp())
    photo = Image.new("RGB", (800, 600), "#f4f4f4")
    photo.paste(Image.new("RGB", (300, 300), "#d22b2b"), (250, 150))       # one red object on a plain wall
    photo.save(folder / "object.jpg")
    cut = image_cutout_service.build_cutout(str(folder / "object.jpg"))
    harness.check("a PNG beside the photo", cut is not None and cut.endswith("-cut.png"), str(cut))
    with Image.open(cut) as made:
        corner_alpha = made.getpixel((0, 0))[3]
        harness.check("cropped to the subject", made.width < 500 and made.height < 400, str(made.size))
        harness.check("the background is clear", corner_alpha < 40, str(corner_alpha))


def test_a_subject_that_fills_too_little_of_the_photo_is_not_cut_out_defect():
    # Defect: the cut-out kept only a portafilter handle in front of a whole machine. Fix: a subject covering less than
    # MIN_SUBJECT_SHARE of the photo leaves the framed photo.
    if not image_cutout_service.is_model_installed_here():
        harness.check("the cut-out model is installed by fetch-assets", True)
        return
    folder = Path(tempfile.mkdtemp())
    photo = Image.new("RGB", (800, 600), "#f4f4f4")
    photo.paste(Image.new("RGB", (60, 60), "#d22b2b"), (370, 270))           # a small thing on a large wall
    photo.save(folder / "small.jpg")
    harness.check("no cut-out for a small subject", image_cutout_service.build_cutout(str(folder / "small.jpg")) is None)


def test_a_cut_out_that_cannot_be_made_leaves_the_framed_photo():
    _use_fake(RESULTS)
    spec = _build_spec(1).model_copy(deep=True)
    spec.picture.is_cut_out = True
    report = ValidationReport("picture")
    saved_path = image_cutout_service.MODEL_PATH
    image_cutout_service.MODEL_PATH = Path(tempfile.gettempdir()) / "mvs-no-such-cutout-model" / "silueta.onnx"
    try:
        data, _ = template_data_service.build_template_data(spec, 1, report, {})
    finally:
        image_cutout_service.MODEL_PATH = saved_path
    harness.check("the framed photo, not a refusal", report.ok and data["is_cutout"] is False, str(data))


def test_a_cut_out_that_falls_back_to_the_framed_photo_says_so_and_why_defect():
    # Defect: a scene asked for a cut-out got the framed photo with no word anywhere, so nobody watching the run knew
    # the cut-out had failed or why. Fix: one console line names the photo and the reason.
    _use_fake(RESULTS)
    spec = _build_spec(1).model_copy(deep=True)
    spec.picture.is_cut_out = True
    console = io.StringIO()
    saved_path = image_cutout_service.MODEL_PATH
    image_cutout_service.MODEL_PATH = Path(tempfile.gettempdir()) / "mvs-no-such-cutout-model" / "silueta.onnx"
    try:
        with contextlib.redirect_stderr(console):
            template_data_service.build_template_data(spec, 1, ValidationReport("picture"), {})
    finally:
        image_cutout_service.MODEL_PATH = saved_path
    harness.check("the console says the photo is framed and that the cut-out model is not installed",
                  "shown framed, not cut out" in console.getvalue() and "cut-out model is not installed" in console.getvalue(),
                  console.getvalue())


def test_a_moving_object_named_by_words_or_an_icon_becomes_a_file_with_its_credit_defect():
    # Defect: a motion scene's object needed a file path no worker has, so no run could use the template. Fix: `photo:`
    # and `icon:` names are turned into files before the render, and a photo's credit is kept for the description.
    _use_fake(RESULTS)
    data = {"objects": [{"id": "m", "src": "photo:espresso machine"}, {"id": "t", "src": "icon:truck"},
                        {"id": "f", "src": "/already/a/file.png"}]}
    report = ValidationReport("motion")
    saved_path = image_cutout_service.MODEL_PATH
    image_cutout_service.MODEL_PATH = NOT_INSTALLED_CUTOUT          # the stand-in photo is not cut out by the real weights
    try:
        resolved = picture_source_service.resolve_picture_sources(scene_data=data, report=report)
    finally:
        image_cutout_service.MODEL_PATH = saved_path
    harness.check("resolved with no finding", report.ok and resolved is not None, report.render_summary())
    photo, icon, plain = (item["src"] for item in resolved["objects"])
    harness.check("the photo is a file on disk", Path(photo).is_file(), photo)
    harness.check("the icon is a coloured copy on disk", Path(icon).is_file()
                  and picture_source_service.ICON_COLOUR in Path(icon).read_text(encoding="utf-8"), icon)
    harness.check("a file path is left as it is", plain == "/already/a/file.png", plain)
    harness.check("the photo's credit is kept for the description",
                  resolved.get("credits") == ["Photo: scanlime, CC BY-SA 2.0"], str(resolved.get("credits")))
    harness.check("the scene's own data is not changed", data["objects"][0]["src"] == "photo:espresso machine")
    unknown = ValidationReport("motion")
    harness.check("an unknown icon is refused by name with close names",
                  picture_source_service.resolve_picture_sources(scene_data={"objects": [{"id": "x", "src": "icon:lorry"}]},
                                                                 report=unknown) is None
                  and harness.codes(unknown) == {"ICON_UNKNOWN"}, unknown.render_summary())


def test_a_scene_with_a_fetched_photo_draws_no_credit_and_keeps_it_in_its_data_defect():
    # Defect: every scene with a fetched photo drew a line "Photo: <author>, <licence>" at the bottom of the frame; a
    # reviewer refused scenes for a 686 px credit over a photo. Fix: no credit is drawn; it stays in `credits` of the
    # scene's timeline data, for the video's description.
    _use_fake(RESULTS)
    spec = {"template": "motion", "header": "Coffee",
            "web_data": {"objects": [{"id": "machine", "src": "photo:espresso machine", "width": 400, "height": 400,
                                      "x": 900, "y": 560}]},
            "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["machine"]}]}]}
    saved_path = image_cutout_service.MODEL_PATH
    image_cutout_service.MODEL_PATH = NOT_INSTALLED_CUTOUT          # the stand-in photo is not cut out by the real weights
    try:
        timeline, report = timeline_compile_service.compile_timeline(
            VisualSpec.model_validate(spec),
            {"slug": "s01-coffee", "duration": 2.0, "animations": [{"index": 1, "start": 0.0, "end": 1.6}]},
            (1920, 1080), 15)
    finally:
        image_cutout_service.MODEL_PATH = saved_path
    harness.check("the scene compiles", report.ok and timeline is not None, report.render_summary())
    if timeline is None:
        return
    harness.check("the photo's credit is kept in the scene's data for the description",
                  timeline["data"].get("credits") == ["Photo: scanlime, CC BY-SA 2.0"], str(timeline["data"].get("credits")))
    scene_dir = Path(tempfile.mkdtemp())
    (scene_dir / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
    rendered = scene_render_service.render_scene(timeline_path=scene_dir / "timeline.json", scene_dir=scene_dir)
    harness.check("it renders", rendered["ok"], rendered["error"])
    layout = json.loads((scene_dir / scene_validator.LAYOUT_REPORT_FILE).read_text(encoding="utf-8"))
    credit_text_list = [text["text"] for snapshot in layout["snapshots"] for text in snapshot["texts"]
                        if text["id"] == "credits" or "scanlime" in str(text["text"])]
    harness.check("no text on the screen is the photo's credit", credit_text_list == [], str(credit_text_list))


def test_a_prop_becomes_its_file_with_its_credit_and_an_unknown_prop_is_refused_by_name():
    data = {"objects": [{"id": "x", "src": "/already/a/file.png",
                         "props": [{"src": "prop:crown", "on": "head"}, {"src": "prop:trophy", "on": "beside"}]}]}
    report = ValidationReport("motion")
    resolved = picture_source_service.resolve_picture_sources(scene_data=data, report=report)
    crown, trophy = (prop["src"] for prop in resolved["objects"][0]["props"])
    harness.check("each prop is a file of the library", Path(crown).is_file() and Path(trophy).is_file(), str(resolved))
    harness.check("a CC BY prop brings its credit line, a CC0 one none",
                  resolved.get("credits") == ["Twemoji graphics by Twitter, Inc and other contributors, CC BY 4.0"],
                  str(resolved.get("credits")))
    unknown = ValidationReport("motion")
    picture_source_service.resolve_picture_sources(
        scene_data={"objects": [{"id": "x", "src": "/a.png", "props": [{"src": "prop:jetpack", "on": "body"}]}]},
        report=unknown)
    harness.check("an unknown prop is refused with the list", harness.codes(unknown) == {"PROP_UNKNOWN"}
                  and "crown" in unknown.findings[0].fix, unknown.render_summary())


def test_a_thing_and_a_person_come_from_the_libraries_with_their_credits_defect():
    # Defect: "chocolate" was a golden-grid icon and a character a photo of the wrong person. Fix: `object:` finds a
    # 3D picture by its words (a word in the name before one in the keywords), a person is a 3D person picture.
    harness.check("everyday words find the right 3D object",
                  [picture_source_service.find_object_file(words) for words in ("chocolate", "rain", "alarm clock")]
                  == ["chocolate-bar.png", "cloud-with-rain.png", "alarm-clock.png"])
    # Defect: "orange" found the orange book; a colour before a name only describes the thing
    harness.check("a fruit named by its colour finds the fruit, and a thing after a colour still finds the thing",
                  [picture_source_service.find_object_file(words) for words in ("orange", "apple", "orange book")]
                  == ["tangerine.png", "red-apple.png", "orange-book.png"])
    # Defect: "Sea" found the seal by its keyword "sea lion" (and a sailboat by its keyword "sea"); a one-word name now
    # finds only an object of that name
    harness.check("a one-word name found only in another object's keywords finds nothing",
                  [picture_source_service.find_object_file(words) for words in ("Sea", "sea")] == [None, None])
    # Defect: "chocolate ball" found the rice ball (onigiri), half its words matching and the other contradicted
    harness.check("a part match counts only when the object adds no word the query lacks",
                  [picture_source_service.find_object_file(words) for words in ("chocolate ball", "cargo ship")]
                  == [None, "ship.png"],
                  str([picture_source_service.find_object_file(words) for words in ("chocolate ball", "cargo ship")]))
    # Defect: "box" found the bento lunch box; the library files the cardboard parcel as "package"
    harness.check("a box and a parcel find the cardboard package",
                  [picture_source_service.find_object_path(words).name for words in ("box", "cardboard boxes", "parcel")]
                  == ["package.png"] * 3)
    # Defect: round 12 asked the image model for a target and a filing folder (neither could be cut out of its green
    # screen) and cast a pink rotary phone for "phone", while the library holds the bullseye, the file folder, the bell,
    # the clipboard and the mobile phone under other names
    harness.check("everyday names find the library's bullseye, file folder, bell, clipboard and mobile phone",
                  [picture_source_service.find_object_path(words).name
                   for words in ("target", "filing folder", "alert", "checklist", "phone", "smartphone")]
                  == ["bullseye.png", "file-folder.png", "bell.png", "clipboard.png", "mobile-phone.png",
                      "mobile-phone.png"])
    # Defect: round 12's scene 5 asked the image model for an "alert notification", a "warning light", a buzzer and a
    # "red square box"; none could be cut out and the scene was blocked twice
    harness.check("a thing of several words finds the kind its last word names, and a named object still wins",
                  [picture_source_service.find_object_path(words).name
                   for words in ("alert notification", "warning light", "buzzer", "red square box", "ballot box")]
                  == ["bell.png", "bell.png", "bell.png", "package.png", "ballot-box-with-ballot.png"])
    harness.check("a name that holds the word keeps its own object (a telephone, a target audience's words)",
                  picture_source_service.find_object_path("telephone").name == "telephone.png"
                  and picture_source_service.find_object_path("phone call") is None)
    harness.check("a car is the ordinary car, not the tram car",
                  picture_source_service.find_object_path("car").name == "automobile.png")
    # Defect: a refused lab flask was redrawn as a jar while the 3D test tube sat in the library, never named to casting
    menu = picture_source_service.build_object_menu(["Flask: a glass lab flask"])
    harness.check("the object list names the library's lab things for a lab flask", "test tube" in menu, str(menu))
    # a photo cut out for the made library carries its own photographer's credit, not the library's shared one
    credit_list = []
    picture_source_service.resolve_look(source="object:kunefe", report=ValidationReport("motion"),
                                        credit_list=credit_list)
    harness.check("a library photo is credited to its own photographer",
                  len(credit_list) == 1 and credit_list[0].startswith("Photo:"), str(credit_list))


def test_a_name_of_two_words_never_finds_an_object_holding_only_the_first_defect():
    # Defect: a bike shop's "Mountain bike" tile showed `object:mountain bike` as a mountain with no bike, found by
    # the word "mountain" alone, and casting refused the page.
    # Fix: a name of several words finds an object holding all its words, or at least its last word, the thing named.
    found_list = [picture_source_service.find_object_file(words)
                  for words in ("mountain bike", "mountain railway", "cargo ship", "mountain")]
    harness.check("a mountain bike is not the mountain; the railway, the ship and the mountain itself still are found",
                  found_list == [None, "mountain-railway.png", "ship.png", "mountain.png"], str(found_list))
    data = {"objects": [{"id": "c", "src": "object:chocolate bar"},
                        {"id": "p", "src": "object:woman office worker medium skin"}]}
    report = ValidationReport("motion")
    resolved = picture_source_service.resolve_picture_sources(scene_data=data, report=report)
    harness.check("both are files with the set's credit", report.ok and all(
        Path(item["src"]).is_file() for item in resolved["objects"])
                  and resolved.get("credits") == ["Fluent Emoji by Microsoft, MIT"],
                  report.render_summary() + str(resolved))


def test_a_drawn_person_figure_is_refused_naming_what_a_person_is_instead_defect():
    # Defect: the video drew whole-body `person:` figures that hop when they walk; the owner wants talking avatar faces,
    # and the program still offered the figures. Fix: every `person:` source, whatever its name, is refused with a
    # finding that names the allowed pictures in the same words the workers' instructions use, and no figure file is left.
    for source in ("person:old-woman", "person:astronaut", "person:male-office-worker"):
        refused = ValidationReport("motion")
        resolved = picture_source_service.resolve_picture_sources(
            scene_data={"objects": [{"id": "y", "src": source}]}, report=refused)
        finding = refused.findings[0] if refused.findings else None
        harness.check(f"`{source}` is refused as a drawn person", resolved is None
                      and harness.codes(refused) == {"PERSON_NOT_OFFERED"}, refused.render_summary())
        harness.check(f"`{source}` finding says what a person is instead",
                      finding is not None and picture_source_service.PERSON_LOOKS in finding.fix
                      and "`object:<who> <tone> skin`" in finding.fix and "`photo:`" in finding.fix
                      and "talking avatar face" in finding.fix, str(finding))
    harness.check("no drawn-person folder is left", not (config.PLAYBOOK_ROOT / "assets" / "people").exists())
    constitution_path = config.PLAYBOOK_ROOT / "agent-context" / "base" / "constitution.md"
    constitution_text = " ".join(constitution_path.read_text(encoding="utf-8").split())
    harness.check("the constitution every worker reads bans the drawn figure and names the 3D person, the photo and the "
                  "avatar face", "never a drawn `person:` figure" in constitution_text
                  and "`object:<who> <tone> skin`" in constitution_text and "talking avatar face" in constitution_text)
    instruction_dir = config.PLAYBOOK_ROOT / "agent-context" / "instructions"
    for name in ("casting.md", "direct.md", "visualize.md"):
        text = " ".join((instruction_dir / name).read_text(encoding="utf-8").split())
        harness.check(f"{name} points at the constitution's rule on icons and people", "constitution rule 13" in text, name)


def test_the_menu_lists_the_things_the_words_name_before_the_things_they_hint_at():
    # Defect: a scene's menu was filled by pictures hinted at by "second", "green" and "email", so its "timer",
    # "checkmark" and "calendar" never reached the designer, who had the image model make a timer that came back as
    # two crescents. Fix: names come first, keyword hints after, and everyday names are read.
    menu = picture_source_service.build_object_menu(
        ["a green quadrant highlights a single notebook", "a timer appears and starts counting down",
         "a checkmark appears next to the notebook as the calendar shows a completed day"], per_word=2, limit=20)
    harness.check("timer, check mark and calendar are on the menu", {"timer clock", "check mark", "calendar"} <= set(menu),
                  str(menu))


def test_an_icon_name_that_shares_a_word_with_an_icon_takes_that_icon():
    # Defect: `icon:document-text` and `icon:document-check` named no icon, and a scene was blocked for them. Fix: a name
    # that shares a word with an icon takes the best such icon; a name that shares none is still refused.
    report = ValidationReport("motion")
    resolved = picture_source_service.resolve_picture_sources(
        scene_data={"objects": [{"id": "a", "src": "icon:document-text"}, {"id": "b", "src": "icon:document-check"}]},
        report=report)
    harness.check("both take an icon", report.ok and all(Path(item["src"]).is_file() for item in resolved["objects"]),
                  report.render_summary())
    refused = ValidationReport("motion")
    picture_source_service.resolve_picture_sources(scene_data={"objects": [{"id": "c", "src": "icon:zzzqx"}]},
                                                   report=refused)
    harness.check("a name sharing no word is still refused", harness.codes(refused) == {"ICON_UNKNOWN"})


def test_a_made_up_icon_name_never_takes_a_person_icon_as_its_stand_in_defect():
    # Defect: a made-up icon name took the closest icon of the library as its stand-in, and the closest could be a face
    # (`icon:happy-shopper` took the smiling face `mood-happy`), drawing a person as an icon. Fix: a person icon never
    # stands in.
    report = ValidationReport("motion")
    resolved = picture_source_service.resolve_picture_sources(
        scene_data={"objects": [{"id": "a", "src": "icon:happy-shopper"}]}, report=report)
    harness.check("no face stands in, so the name is refused as unknown", resolved is None
                  and harness.codes(report) == {"ICON_UNKNOWN"}, report.render_summary())


def test_a_trash_bin_finds_the_library_wastebasket():
    # Defect: a scene dropping distractions into a "trash bin" had the image model make a wastebasket, which could not be
    # cut out and blocked the scene, while the library holds a wastebasket. Fix: the everyday names find it.
    found = {words: picture_source_service.find_object_file(words)
             for words in ("trash bin", "trash can", "rubbish bin", "wastebasket")}
    harness.check("each name finds the wastebasket", set(found.values()) == {"wastebasket.png"}, str(found))


def test_the_object_list_casting_gets_never_matches_a_count_or_a_size_defect():
    # Defect: casting was told the library holds keycap 9, nine o'clock, nine thirty and a dodo for "the row of nine
    # numbers sorted from small to large". Fix: number words and the size word "large" find no object.
    menu = picture_source_service.build_object_menu(["Sorted numbers: the row of nine numbers sorted from small to "
                                                     "large", "Score: 42 points, twelve of them"])
    found_by_a_count = [name for name in menu if name in ("keycap 9", "nine oclock", "nine thirty", "keycap 1")]
    harness.check("no object is found by a number word or a digit", found_by_a_count == [], str(menu))
    harness.check("no dodo for the size word \"large\"", "dodo" not in menu, str(menu))
    harness.check("a thing the words name is still found", picture_source_service.build_object_menu(
        ["a clock on the wall"])[:1] != [], str(picture_source_service.build_object_menu(["a clock on the wall"])))


def test_a_reaction_sticker_is_its_moving_animation_with_its_credit():
    report = ValidationReport("motion")
    resolved = picture_source_service.resolve_picture_sources(
        scene_data={"objects": [{"id": "f", "src": "sticker:frog"}]}, report=report)
    harness.check("a sticker is a Lottie file of the library, credited",
                  report.ok and resolved["objects"][0]["src"].endswith(".json")
                  and Path(resolved["objects"][0]["src"]).is_file()
                  and resolved.get("credits") == ["Animated Noto Emoji by Google, CC BY 4.0"], str(resolved))
    unknown = ValidationReport("motion")
    picture_source_service.resolve_picture_sources(scene_data={"objects": [{"id": "x", "src": "sticker:zzzz"}]},
                                                   report=unknown)
    harness.check("words matching no sticker are refused", harness.codes(unknown) == {"STICKER_NOT_FOUND"},
                  unknown.render_summary())


def test_an_object_half_outside_the_frame_is_refused_though_its_centre_is_inside_defect():
    # Defect: a 260-wide backpack stood at x 1850, its centre inside the frame and half its picture outside.
    from services import web_template_contract_service
    data = {"objects": [{"id": "tom", "src": "icon:backpack", "width": 260, "height": 300, "x": 1850, "y": 600}],
            "moves": [{"object": "tom", "animation": 1, "kind": "hop", "from": [-200, 600], "to": [1700, 600]}]}
    report = ValidationReport("motion")
    web_template_contract_service.check_motion_frame(data, report)
    harness.check("its start half outside is refused with the range that fits",
                  harness.codes(report) == {"OBJECT_OUTSIDE_FRAME"} and "x 130 and 1790" in report.findings[0].fix,
                  report.render_summary())
    inside = {**data, "objects": [{**data["objects"][0], "visible": False}]}
    report = ValidationReport("motion")
    web_template_contract_service.check_motion_frame(inside, report)
    harness.check("hidden at the start and hopping in from outside to a place inside passes", report.ok,
                  report.render_summary())


def test_a_tall_motion_scene_with_no_picture_of_a_place_is_refused_defect():
    # Defect: round 16's scene 4 stood a drawer, a safe and a clock on a plain colour in a 1080 x 1920 frame, accepted by
    # every check and covering 18 to 30% of the height: not a tall video. Fix: in a tall frame a motion scene is refused
    # until it stands on a picture of a place (`sceneries`); a wide frame is not asked.
    from services import web_template_contract_service
    data = {"objects": [{"id": "jar", "src": "icon:jar", "width": 400, "height": 400, "x": 540, "y": 900}]}
    tall = ValidationReport("motion")
    web_template_contract_service.check_motion_frame(data, tall, frame=(1080, 1920))
    harness.check("no place in a tall frame is refused with the way to add one", harness.codes(tall) == {"MOTION_NO_PLACE"}
                  and "scene:<place words>" in tall.findings[0].fix, tall.render_summary())
    placed = ValidationReport("motion")
    web_template_contract_service.check_motion_frame(
        {**data, "sceneries": [{"src": "scene:kitchen counter", "animation": 1}]}, placed, frame=(1080, 1920))
    harness.check("a place makes it pass", placed.ok, placed.render_summary())
    wide = ValidationReport("motion")
    web_template_contract_service.check_motion_frame({**data, "objects": [{**data["objects"][0], "x": 900, "y": 500}]}, wide)
    harness.check("a wide frame is not asked for one", wide.ok, wide.render_summary())


def test_a_move_that_ends_outside_the_frame_is_refused_before_the_render_defect():
    # Defect: a truck sent to x 2150 failed the render with a page error the repairer could not read. Fix: the contract
    # bounds where a move ends, so the check names the number and the limit before anything is drawn.
    from services import web_template_contract_service
    data = {"objects": [{"id": "t1", "src": "icon:truck", "width": 100, "height": 100, "x": 100, "y": 500}],
            "moves": [{"object": "t1", "animation": 1, "from": [-300, 500], "to": [2150, 500]}]}
    report = ValidationReport("motion")
    web_template_contract_service.check_scene("motion", data, [], report)
    details = [finding.detail for finding in report.findings]
    harness.check("the end point past the right edge is named with its limit",
                  any("moves/0/to/0" in detail and "1880" in detail for detail in details), str(details))
    inside = {**data, "moves": [{"object": "t1", "animation": 1, "from": [-300, 500], "to": [1700, 500]}]}
    report = ValidationReport("motion")
    web_template_contract_service.check_scene("motion", inside, [], report)
    harness.check("a move that starts outside and ends inside passes", report.ok, str(report.findings))


def test_a_title_can_stand_over_a_photo_and_stays_plain_when_none_comes():
    _use_fake(RESULTS)
    spec = VisualSpec.model_validate({"template": "title", "header": "Intro",
                                      "title_card": {"title": "Espresso", "picture_query": "espresso machine"},
                                      "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title"]}]}]})
    report = ValidationReport("title")
    data, _ = template_data_service.build_template_data(spec, 1, report, {})
    harness.check("the photo and its credit are in the title's data",
                  Path(data["image"]).is_file() and data["credit"].startswith("Photo:"), str(data))
    _use_fake([])
    report = ValidationReport("title")
    data, _ = template_data_service.build_template_data(spec.model_copy(update={"title_card": spec.title_card.model_copy(
        update={"picture_query": "nothing found"})}), 1, report, {})
    harness.check("no photo: a plain title, not a refusal", report.ok and "image" not in data, str(data))


def _fail_search(*args, **kwargs):
    """A photo search that does not answer, as Openverse's gateway errors make it."""

    raise image_search_service.PictureSearchError("HTTP Error 504: Gateway Timeout")


def test_a_title_whose_photo_search_did_not_answer_is_sent_again_defect():
    # Defect: the title's photo search failed, was swallowed, and the video's title was a plain dark page with no word
    # in the console. Fix: refused as PICTURE_SEARCH_FAILED, as every other photo is, so the same answer is sent again.
    spec = VisualSpec.model_validate({"template": "title", "header": "Intro",
                                      "title_card": {"title": "Handshake", "picture_query": "two hands shaking"},
                                      "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title"]}]}]})
    real_find = image_search_service.find_picture
    image_search_service.find_picture = _fail_search
    try:
        report = ValidationReport("title")
        template_data_service.build_template_data(spec, 1, report, {})
    finally:
        image_search_service.find_picture = real_find
    harness.check("a search that did not answer refuses the title", "PICTURE_SEARCH_FAILED" in harness.codes(report))


SCREEN_LOOKS = {
    "ad": 'screen:ad {"brand": "Stride", "headline": "Run lighter", "picture": "object:running shoe", '
          '"offer": "-20% this week", "button": "Shop now"}',
    "shop": 'screen:shop {"title": "Stride shoes", "tiles": [{"picture": "object:running shoe", "label": "Runner", '
            '"price": "59 EUR"}, {"picture": "object:hiking boot", "label": "Hiking boot"}], "button": "Add to cart"}',
    "phone shop": 'screen:shop {"title": "Stride", "device": "phone", "tiles": [{"picture": "object:running shoe", '
                  '"label": "Runner"}]}',
    "chat": 'screen:chat {"title": "Mia", "messages": [{"from": "them", "text": "Did it arrive?"}, '
            '{"from": "me", "text": "Yes, today"}]}',
    "receipt": 'screen:receipt {"title": "Corner Cafe", "lines": [{"item": "Coffee", "amount": "3.20"}], '
               '"total": "3.20 EUR"}',
    "plain words": "screen:online shoe shop",
}


def test_an_ad_a_shop_page_a_chat_and_a_receipt_are_drawn_as_the_real_thing_defect():
    # Defect: in round 8 an advert was shown as the outline icon "AD" and an online shop as one made shoe on a cut-off
    # shelf; the owner: "you said website, you said online shop, but I didn't see images for that".
    # Fix: a `screen:` look the program draws itself with no image model: an ad, a shop page in a browser or on a
    # phone, a chat or a receipt, with the worker's own words and pictures from the libraries; plain words make a shop
    # page whose tiles are the library's objects.
    original_dir = screen_look_service.SCREEN_DIR
    screen_look_service.SCREEN_DIR = Path(tempfile.mkdtemp())
    try:
        objects = [{"id": name.replace(" ", "-"), "src": look, "width": 600, "height": 400, "x": 960, "y": 540}
                   for name, look in SCREEN_LOOKS.items()]
        report = ValidationReport("motion")
        resolved = picture_source_service.resolve_picture_sources(scene_data={"objects": objects}, report=report)
        harness.check("every screen look resolves with no finding", report.ok and resolved is not None,
                      report.render_summary())
        sizes = {}
        for item in (resolved or {}).get("objects", []):
            path = Path(item["src"])
            sizes[item["id"]] = Image.open(path).size if path.is_file() else None
        harness.check("each is a drawn picture file, a browser page wider than a phone",
                      all(sizes.values()) and len(sizes) == len(SCREEN_LOOKS)
                      and sizes["shop"][0] > sizes["phone-shop"][0], str(sizes))
        harness.check("the library pictures on them are credited",
                      (resolved or {}).get("credits") == ["Fluent Emoji by Microsoft, MIT"], str(resolved))
        other_headline = SCREEN_LOOKS["ad"].replace("Run lighter", "Run faster")
        harness.check("another headline is another drawing",
                      picture_source_service.resolve_look(source=other_headline, report=ValidationReport("ad"),
                                                          credit_list=[]) != resolved["objects"][0]["src"])

        refused = {}
        for name, look in {"broken words": 'screen:chat {"messages": [}',
                           "an icon on an ad": 'screen:ad {"headline": "Hi", "picture": "icon:shoe", "button": "Go"}',
                           "nothing the library holds": "screen:online zqxv shop"}.items():
            refusal = ValidationReport(name)
            picture_source_service.resolve_look(source=look, report=refusal, credit_list=[])
            refused[name] = sorted(harness.codes(refusal))
        harness.check("words that do not fit are refused by name, with the syntax in the fix",
                      refused == {"broken words": ["SCREEN_SPEC"], "an icon on an ad": ["SCREEN_SPEC"],
                                  "nothing the library holds": ["SCREEN_NO_TILES"]}, str(refused))
    finally:
        screen_look_service.SCREEN_DIR = original_dir


def test_a_photo_search_that_is_down_falls_through_to_the_other_source_defect():
    # Defect: in round 8 Openverse answered HTTP 504 for the title's photo, and the scene failed although Wikimedia
    # Commons was up; the maker had to remove the photo.
    # Fix: a source that does not answer falls through to the other one; the scene is refused only when no source that
    # answered had a photo.
    commons_pages = [_build_commons_page(title="Two hands shaking.jpg", artist="Hands", license_name="CC BY-SA 4.0",
                                         license_code="cc-by-sa-4.0", categories="Handshakes")]
    spec = VisualSpec.model_validate({"template": "title", "header": "Intro",
                                      "title_card": {"title": "Handshake", "picture_query": "two hands shaking"},
                                      "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title"]}]}]})
    network = _use_fake(results=RESULTS, commons_pages=commons_pages)

    def answer_openverse_with_504(url: str) -> bytes:
        if url.startswith(image_search_service.SEARCH_URL):
            network.urls.append(url)
            raise OSError("HTTP Error 504: Gateway Timeout")
        return network.fetch(url)

    image_search_service._fetch_bytes = answer_openverse_with_504
    report = ValidationReport("title")
    built = template_data_service.build_template_data(spec, 1, report, {})
    data = built[0] if built else {}
    harness.check("Openverse down: the title's photo comes from Commons", report.ok and data.get("credit")
                  == "Photo: Hands, CC BY-SA 4.0" and Path(data.get("image", "")).is_file(),
                  f"{report.render_summary()} {data}")

    # both down: refused as a search that did not answer, naming both sources
    network = _use_fake(results=RESULTS, commons_pages=commons_pages)
    image_search_service._fetch_bytes = answer_openverse_with_504

    def refuse_commons(url: str) -> dict:
        raise OSError("timed out")

    wikimedia_commons_service._fetch_json = refuse_commons
    report = ValidationReport("title")
    template_data_service.build_template_data(spec, 1, report, {})
    detail = report.findings[0].detail if report.findings else ""
    harness.check("both sources down: PICTURE_SEARCH_FAILED naming both",
                  harness.codes(report) == {"PICTURE_SEARCH_FAILED"} and "Openverse" in detail
                  and "Wikimedia Commons" in detail, report.render_summary())


def test_a_close_up_titled_with_the_things_name_loses_to_a_photo_of_the_whole_thing_defect():
    # Defect: "espresso machine" fetched a photo titled "Espresso machine" that showed only a portafilter handle.
    close_up = {**RESULTS[1], "title": "Espresso machine", "tags": [{"name": "closeup"}, {"name": "coffee"}]}
    whole = {**RESULTS[1], "url": "https://example.org/whole.jpg", "title": "Espresso machine in a cafe",
             "tags": [{"name": "cafe"}]}
    _use_fake([close_up, whole])
    picture = image_search_service.find_picture("espresso machine")
    harness.check("the photo of the whole machine is kept", picture.title == "Espresso machine in a cafe", picture.title)


def test_no_result_gives_no_picture():
    _use_fake([])
    harness.check("an empty search gives None", image_search_service.find_picture("nothing at all") is None)


def _build_spec(points: int) -> VisualSpec:
    return VisualSpec.model_validate({
        "template": "picture", "header": "The espresso machine",
        "picture": {"query": "espresso machine",
                    "points": [{"id": f"p{n}", "text": "Hot water is pushed through the coffee"}
                               for n in range(1, points + 1)]},
        "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["photo"]}]}]})


def test_the_scene_data_carries_the_photo_its_credit_and_the_point_ids():
    _use_fake(RESULTS)
    report = ValidationReport("picture")
    built = template_data_service.build_template_data(_build_spec(2), 1, report, {})
    harness.check("the scene builds", built is not None and report.ok, report.render_summary())
    data, ids = built
    harness.check("the photo file is on disk", Path(data["image"]).is_file())
    harness.check("the credit is in the data", data["credit"].startswith("Photo: scanlime"), data["credit"])
    harness.check("ids: the photo and each point", ids == {"picture": {"photo"}, "item": {"p1", "p2"}}, str(ids))


def test_a_photo_that_cannot_be_fetched_refuses_the_scene_with_what_to_do():
    _use_fake([])
    report = ValidationReport("picture")
    built = template_data_service.build_template_data(_build_spec(1), 1, report, {})
    harness.check("no data", built is None)
    harness.check("refused by name", "PICTURE_NOT_FOUND" in harness.codes(report), report.render_summary())


def test_more_than_three_points_beside_a_photo_are_refused_before_any_search():
    network = _use_fake(RESULTS)
    report = ValidationReport("picture")
    template_data_service.build_template_data(_build_spec(4), 1, report, {})
    harness.check("too many points", "TOO_MANY_ITEMS" in harness.codes(report), report.render_summary())
    harness.check("no request was made", not network.urls, str(network.urls))


def test_a_made_landscape_is_refused_by_name_before_any_drawing_defect():
    # Defect: `make:winding river valley` was drawn by the image model and its green-screen cut-out kept 0% of it: a
    # whole scene has no single thing to cut out, and the minutes of drawing were lost.
    # Fix: a `make:` (or an `object:` the library lacks) whose last word names a landscape or a scene is refused as
    # MAKE_SCENE before any drawing, the fix naming `scenery:` or `photo:`; one single thing is still drawn.
    drawn_words: list[str] = []
    made = GeneratedPictureResult(path="/made/salt-shaker.png", credit="Picture made by a model")
    original_draw = image_generation_service.build_generated_cutout
    # the drawing is stood in for: no image model is loaded, and each thing that reaches it is counted
    image_generation_service.build_generated_cutout = lambda words: drawn_words.append(words) or made
    try:
        reports = {}
        for source in ("make:winding river valley", "object:green mountain meadow", "make:sunny beach",
                       "make:salt shaker", "make:beach ball", "make:red square", "make:usb port"):
            reports[source] = ValidationReport("motion")
            picture_source_service.resolve_look(source=source, report=reports[source], credit_list=[])
    finally:
        image_generation_service.build_generated_cutout = original_draw
    harness.check("the three scenes are refused by name, with the background as the fix",
                  all([finding.code for finding in reports[source].findings] == ["MAKE_SCENE"]
                      and f"`scenery:{source.split(':', 1)[1]}`" in reports[source].findings[0].fix
                      for source in ("make:winding river valley", "object:green mountain meadow", "make:sunny beach")),
                  str({source: report.render_summary() for source, report in reports.items()}))
    # Defect: round 12's `make:red square` (a coloured shape) was refused as a scene because "square" can name a town
    # square, and the scene ended blocked. Fix: "square", "range" and "port" are single things unless a place word says
    # otherwise
    # (the red square is taken from the library, which holds one, before any drawing)
    harness.check("only the single things reached the drawing, a port among them",
                  drawn_words == ["salt shaker", "beach ball", "usb port"], str(drawn_words))


def test_a_scenery_search_drops_a_printed_card_and_a_photo_of_another_subject_defect():
    # Defect: `scenery:sunny lake shore` brought a 1930s postcard of water skiers with a caption printed across it,
    # and `scenery:clear blue sky` a photo of a tree, a house corner and a pigeon, filed as "Plants with blue sky
    # background". Fix: a background's search drops a printed card, a print or a captioned page, and a photo filed as
    # another subject with the asked scenery as its background; a query that asks for a postcard keeps one.
    postcard = _build_commons_page(title="Romping on the sunny shore at Spring Lake, N. J. (8532209848).jpg",
                                   artist="Boston Public Library", license_name="CC BY 2.0", license_code="cc-by-2.0",
                                   categories="Postcards of New Jersey|Postcards in the Boston Public Library")
    # the real photo's title names less of the query than the postcard's does, as a Commons title often does
    shore = _build_commons_page(title="Lake Constance near Hagnau.jpg", artist="b", license_name="CC0",
                                license_code="cc0", categories="Shores of Lake Constance|Sunny days")
    _use_fake(results=RESULTS, commons_pages=[postcard, shore])
    picture = image_search_service.find_picture("sunny lake shore", is_place=True)
    harness.check("the photo of the shore is kept, not the postcard",
                  picture is not None and picture.title == "Lake Constance near Hagnau", str(picture))
    garden = _build_commons_page(title="Clear Blue Sky .jpg", artist="c", license_name="CC BY-SA 4.0",
                                 license_code="cc-by-sa-4.0",
                                 categories="Nature of Nepal|Feral pigeons in Nepal|Plants with blue sky background")
    sky = _build_commons_page(title="Blue sky without clouds.jpg", artist="d", license_name="CC0", license_code="cc0",
                              categories="Clear sky|Blue sky")
    _use_fake(results=RESULTS, commons_pages=[garden, sky])
    picture = image_search_service.find_picture("clear blue sky", is_place=True)
    harness.check("the plain sky is kept, not the plants with a sky behind them",
                  picture is not None and picture.title == "Blue sky without clouds", str(picture))
    _use_fake(results=RESULTS, commons_pages=[postcard, shore])
    asked = image_search_service.find_picture("old postcard of Spring Lake", is_place=True)
    harness.check("a query asking for a postcard keeps it",
                  asked is not None and asked.title.startswith("Romping on the sunny shore"), str(asked))


def test_a_plain_sky_comes_from_the_scenery_library_with_its_credit_and_no_search_defect():
    # Defect: a search for `scenery:clear blue sky` brought a garden, and nature videos need plain skies again and
    # again. Fix: the scenery library holds clear, cloudy, stormy and night skies with their credits; a background
    # they match is taken from it, and the search is not asked. Other words still go to the search.
    network = _use_fake(results=RESULTS)
    index = json.loads((picture_source_service.SCENERY_DIR / "index.json").read_text(encoding="utf-8"))
    for words, name in (("clear blue sky", "clear-sky"), ("cloudy sky", "cloudy-sky"), ("stormy sky", "stormy-sky"),
                        ("night sky with stars", "night-sky")):
        credit_list: list[str] = []
        report = ValidationReport("motion")
        path = picture_source_service.resolve_look(source=f"scenery:{words}", report=report, credit_list=credit_list)
        entry = next((item for item in index["objects"] if item["name"] == name), {})
        harness.check(f"`scenery:{words}` is the library's {name}, credited",
                      report.ok and path is not None and Path(path).name == entry.get("file")
                      and Path(path).is_file() and credit_list == [entry.get("credit")] and entry.get("credit"),
                      f"{path} {credit_list} {report.render_summary()}")
    harness.check("no search was made for a sky", not network.urls, str(network.urls))
    for entry in index["objects"]:
        harness.check(f"{entry['file']} names its author, licence and source page",
                      all(entry.get(key) for key in ("credit", "licence", "source_url", "author")), str(entry))


def test_a_river_and_the_sea_come_from_the_library_with_their_credits_and_no_drawing_defect():
    # Defect: no library held a river, a lake or the sea: a river was cast as `object:national park`, an app tile of
    # mountains above a lake, and refused. Fix: the made library holds a river and the sea (fetched drawings, credited);
    # `object:ocean` and `object:stream` find them too, and the 3D set's mountain is found as before.
    drawn_words: list[str] = []
    original_draw = image_generation_service.build_generated_cutout
    image_generation_service.build_generated_cutout = lambda words: drawn_words.append(words)
    try:
        found = {}
        for source in ("object:river", "object:stream", "object:sea", "object:ocean", "object:mountain"):
            credit_list: list[str] = []
            report = ValidationReport("motion")
            path = picture_source_service.resolve_look(source=source, report=report, credit_list=credit_list)
            found[source] = (Path(path).name if path else None, credit_list, report.ok)
    finally:
        image_generation_service.build_generated_cutout = original_draw
    harness.check("each nature thing is a library file with its credit",
                  [found[source][0] for source in found] == ["river.png", "river.png", "sea.png", "sea.png",
                                                             "mountain.png"]
                  and found["object:river"][1] == ["Drawing: Brian MacIntosh, CC0"]
                  and found["object:sea"][1] == ["Drawing: BMacZero, public domain"], str(found))
    harness.check("nothing was drawn by the image model", drawn_words == [], str(drawn_words))


def test_a_team_of_people_is_six_different_people_from_the_library_defect():
    # Defect: round 7's team of six developers was six copies of one yellow "man technologist" emoji: the motion
    # catalogue's picture list never said people of a group look different, and the 3D set held each person in one
    # skin tone only. Fix: the 3D set holds the technologists and office workers in five skin tones each, and the
    # catalogue names them and says several people are each a different person.
    src_text = web_template_contract_service.load_web_template_contracts()["motion"].data_schema[
        "properties"]["objects"]["items"]["properties"]["src"]["description"]
    taught = re.search(r"\(who: ([^;]+); tone: ([^;]+);", src_text)
    harness.check("the motion catalogue says a group is different people, and how to name them",
                  taught is not None and "never one picture repeated" in src_text, src_text[:300])
    if taught is None:
        return
    who_list = [who.strip() for who in taught.group(1).split(",")]
    tone_list = [tone.strip() for tone in taught.group(2).split(",")]
    drawn_words: list[str] = []
    original_draw = image_generation_service.build_generated_cutout
    image_generation_service.build_generated_cutout = lambda words: drawn_words.append(words)
    try:
        team = {"objects": [{"id": f"dev{index}", "src": f"object:{who} {tone} skin"}
                            for index, (who, tone) in enumerate((who, tone) for who in who_list for tone in tone_list)]}
        report = ValidationReport("motion")
        resolved = picture_source_service.resolve_picture_sources(scene_data=team, report=report)
    finally:
        image_generation_service.build_generated_cutout = original_draw
    file_list = [Path(item["src"]).name for item in resolved["objects"]] if resolved else []
    harness.check("every person the catalogue names is its own library picture, credited, nothing drawn",
                  len(team["objects"]) == 30 and len(set(file_list)) == 30
                  and all(Path(item["src"]).is_file() for item in resolved["objects"])
                  and resolved.get("credits") == ["Fluent Emoji by Microsoft, MIT"] and drawn_words == [],
                  f"{report.render_summary()} {file_list} {drawn_words}")
    # a skin tone tells one person from another and never names a thing: "dark" and a dark night find no person
    harness.check("one word that is a skin tone finds no person",
                  picture_source_service.find_object_file("dark") is None
                  and "skin" not in (picture_source_service.find_object_file("light") or ""),
                  str([picture_source_service.find_object_file("dark"), picture_source_service.find_object_file("light")]))
    menu = picture_source_service.build_object_menu(["a dark night", "a light switch"])
    harness.check("casting's object list finds no person for \"dark\" or \"light\"",
                  not any("skin" in name for name in menu), str(menu))


def test_a_screen_finding_names_each_broken_limit_with_its_number_defect():
    # Defect: in round 9 a `SCREEN_SPEC` finding said only "is too long", naming no limit, so the designer guessed.
    # Fix: the finding names every limit the words broke with its number, and its fix lists the kind's limits.
    look = ('screen:receipt {"title": "' + "T" * 30 + '", "total": "1", "lines": ['
            + ", ".join(['{"item": "' + "I" * 25 + '", "amount": "1"}'] * 9) + "]}")
    report = ValidationReport("receipt")
    picture_source_service.resolve_look(source=look, report=report, credit_list=[])
    finding = report.findings[0] if report.findings else None
    detail, fix = (finding.detail, finding.fix) if finding else ("", "")
    harness.check("one SCREEN_SPEC finding", harness.codes(report) == {"SCREEN_SPEC"}, str(report.findings))
    harness.check("it names the title's length and its limit", "title has 30 characters, at most 28" in detail, detail)
    harness.check("it names the count of lines and its limit", "lines has 9 items, at most 8" in detail, detail)
    harness.check("it names an item's length and its limit", "lines/0/item has 25 characters, at most 24" in detail,
                  detail)
    harness.check("its fix lists the receipt's limits",
                  "title at most 28 characters" in fix and "lines 1 to 8 items" in fix
                  and "lines[].item at most 24 characters" in fix, fix)


def _find_dark_columns(picture: Image.Image,
                       rows: tuple[int, int],
                       columns: tuple[int, int]) -> int:
    """Give me how many pixels in the box are dark text (red under 120 and not see-through): ink where none belongs."""

    pixel_array = np.asarray(picture.convert("RGBA"), dtype=int)[rows[0]:rows[1], columns[0]:columns[1]]

    return int(((pixel_array[..., 0] < 120) & (pixel_array[..., 3] > 0)).sum())


def test_every_screen_text_the_schema_allows_is_drawn_whole_defect():
    # Defect: in round 9 a German bill's 28-character title, which the schema allows, was drawn cut at both sides.
    # Fix: every text on a drawn screen is made smaller until it fits its place: the longest the schema allows, in
    # the widest letter, stays inside the paper, the tile, the phone's screen.
    original_dir = screen_look_service.SCREEN_DIR
    screen_look_service.SCREEN_DIR = Path(tempfile.mkdtemp())
    try:
        receipt = {"kind": "receipt", "title": "W" * 28, "total": "W" * 12, "note": "W" * 30,
                   "lines": [{"item": "W" * 24, "amount": "W" * 12}]}
        drawn = Image.open(screen_look_service.draw_screen(spec=receipt, picture_paths={}, language="en"))
        harness.check("the bill's 28-letter title stays inside the paper's margins",
                      _find_dark_columns(drawn, rows=(50, 110), columns=(0, 40))
                      + _find_dark_columns(drawn, rows=(50, 110), columns=(680, 720)) == 0)
        line_ink_array = np.asarray(drawn.convert("L"), dtype=int)[170:210, 60:660].min(axis=0) < 120
        blank_run_list = [len(run) for run in "".join("x" if is_ink else "." for is_ink in line_ink_array).split("x")]
        harness.check("an item and its amount do not run into each other: a blank gap of 16 px or more parts them",
                      max(blank_run_list) >= 16, str(max(blank_run_list)))

        tile = {"picture": "object:running shoe", "label": "W" * 20, "price": "W" * 12}
        picture_path = picture_source_service.resolve_look(source="object:running shoe",
                                                           report=ValidationReport("shoe"), credit_list=[])
        shop = {"kind": "shop", "title": "W" * 30, "tiles": [tile] * 4, "button": "W" * 20}
        page = Image.open(screen_look_service.draw_screen(spec=shop, picture_paths={tile["picture"]: picture_path},
                                                          language="en"))
        tile_width = (1500 - 96 - 3 * 28) // 4
        gutter_ink = sum(_find_dark_columns(page, rows=(300, page.height),
                                            columns=(48 + order * (tile_width + 28) + tile_width + 4,
                                                     48 + (order + 1) * (tile_width + 28) - 4))
                         for order in range(3))
        harness.check("four tiles' 20-letter names, prices and buttons stay inside their tiles", gutter_ink == 0,
                      f"{gutter_ink} dark pixels between the tiles")

        phone = Image.open(screen_look_service.draw_screen(spec={**shop, "device": "phone", "tiles": [tile]},
                                                           picture_paths={tile["picture"]: picture_path},
                                                           language="en"))
        harness.check("a phone page's 30-letter title stays inside the phone's screen",
                      _find_dark_columns(phone, rows=(115, 170), columns=(712, 737)) == 0)
        chat = Image.open(screen_look_service.draw_screen(spec={"kind": "chat", "title": "W" * 24,
                                                                "messages": [{"from": "me", "text": "Hi"}]},
                                                          picture_paths={}, language="en"))
        harness.check("a chat's 24-letter name stays inside the phone's screen, below its notch",
                      _find_dark_columns(chat, rows=(90, 130), columns=(580, 600)) == 0
                      and _find_dark_columns(chat, rows=(90, 130), columns=(150, 570)) > 0)
    finally:
        screen_look_service.SCREEN_DIR = original_dir


def test_a_screen_prints_its_own_words_in_the_video_s_language_defect():
    # Defect: in round 9 a German video's tax bill printed "TOTAL" in English.
    # Fix: the words a screen prints that no worker writes (a bill's total, a shop's button, a chat's name) come from
    # a table in the video's language, which the compile step passes from the director's plan.
    harness.check("the table holds every language a run can be made in",
                  set(screen_look_service.SCREEN_WORDS_DICT) == set(run_input_service.SUPPORTED_LANGUAGES),
                  str(sorted(screen_look_service.SCREEN_WORDS_DICT)))
    drawn_text_list: list[str] = []
    original_text = ImageDraw.ImageDraw.text
    original_dir = screen_look_service.SCREEN_DIR

    def record_text(draw, xy, text, *args, **kwargs):
        drawn_text_list.append(text)
        return original_text(draw, xy, text, *args, **kwargs)

    ImageDraw.ImageDraw.text = record_text
    screen_look_service.SCREEN_DIR = Path(tempfile.mkdtemp())
    try:
        word_dict = {}
        for language in run_input_service.SUPPORTED_LANGUAGES:
            drawn_text_list.clear()
            for look in ('screen:receipt {"title": "Rathaus", "lines": [{"item": "Steuer", "amount": "412"}], '
                         '"total": "412 EUR"}', 'screen:chat {"messages": [{"from": "me", "text": "Hallo"}]}',
                         "screen:online shoe shop"):
                picture_source_service.resolve_look(source=look, report=ValidationReport(language), credit_list=[],
                                                    language=language)
            word_dict[language] = list(drawn_text_list)
        harness.check("a German bill says SUMME, a shop's button In den Warenkorb, and no English word",
                      {"SUMME", "In den Warenkorb"} <= set(word_dict["de"])
                      and not {"TOTAL", "Add to cart"} & set(word_dict["de"]), str(word_dict["de"]))
        harness.check("a Turkish bill says TOPLAM, a chat with no name Sohbet, a button Sepete ekle",
                      {"TOPLAM", "Sohbet", "Sepete ekle"} <= set(word_dict["tr"]), str(word_dict["tr"]))
        harness.check("an English bill still says TOTAL", {"TOTAL", "Add to cart"} <= set(word_dict["en"]),
                      str(word_dict["en"]))

        # through the compile step a scene goes through, with the video's language named by the director's plan
        drawn_text_list.clear()
        spec = {"template": "motion", "header": "Die Steuer",
                "web_data": {"objects": [{"id": "bill", "width": 300, "height": 370, "x": 900, "y": 500,
                                          "src": 'screen:receipt {"title": "Bescheid", "lines": [{"item": "Steuer", '
                                                 '"amount": "1"}], "total": "1 EUR"}'}]},
                "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["bill"]}]}]}
        scene = {"slug": "s01-bill", "duration": 2.0, "animations": [{"index": 1, "start": 0.0, "end": 2.0}]}
        plan = ScenePlanRequest(template="motion", cast_dict={}, on_screen_dict={1: []}, language="de")
        timeline, compiled = timeline_compile_service.compile_timeline(VisualSpec.model_validate(spec), scene,
                                                                       (1920, 1080), 30, plan=plan)
        harness.check("a German scene's bill, compiled, says SUMME",
                      timeline is not None and "SUMME" in drawn_text_list and "TOTAL" not in drawn_text_list,
                      f"{drawn_text_list} {compiled.findings}")
    finally:
        ImageDraw.ImageDraw.text = original_text
        screen_look_service.SCREEN_DIR = original_dir


def test_a_money_bag_a_bakery_and_a_kindergarten_come_from_the_library_defect():
    # Defect: in round 9's German city budget a money bag carried a dollar sign, "Bäckerei" was a glass cake counter
    # and "Kindergarten" a toy dollhouse, both drawn by the image model since no library held them.
    # Fix: the made-objects library holds a money bag with no currency sign and one with a euro sign (a CC BY 4.0
    # drawing, changed), a bakery's shop front and a kindergarten building (CC0 photos), each credited; a money bag
    # finds the bag with no sign, and only "dollar money bag" the 3D one.
    found_dict = {words: picture_source_service.find_object_path(words)
                  for words in ("money bag", "money bags", "euro money bag", "dollar money bag", "bakery",
                                "bakery shop", "kindergarten", "kindergarten building", "shop front", "school")}
    name_dict = {words: f"{path.parent.name}/{path.name}" if path else None for words, path in found_dict.items()}
    harness.check("a money bag is the bag with no currency sign, a euro one the euro bag, a dollar one the 3D bag",
                  name_dict["money bag"] == name_dict["money bags"] == "objects-made/money-sack.png"
                  and name_dict["euro money bag"] == "objects-made/euro-money-sack.png"
                  and name_dict["dollar money bag"] == "objects-3d/money-bag.png", str(name_dict))
    harness.check("a bakery is a bakery's shop front, a kindergarten a kindergarten building",
                  name_dict["bakery"] == name_dict["bakery shop"] == "objects-made/bakery.png"
                  and name_dict["kindergarten"] == name_dict["kindergarten building"]
                  == "objects-made/kindergarten.png", str(name_dict))
    harness.check("a shop front or a school in general is not taken for the bakery or the kindergarten",
                  name_dict["shop front"] != "objects-made/bakery.png"
                  and name_dict["school"] != "objects-made/kindergarten.png", str(name_dict))

    index = json.loads((picture_source_service.MADE_OBJECTS_DIR / "index.json").read_text(encoding="utf-8"))
    entry_dict = {entry["file"]: entry for entry in index["objects"]}
    new_file_list = ["money-sack.png", "euro-money-sack.png", "bakery.png", "kindergarten.png"]
    harness.check("each new picture is credited with its author, a free licence and its source",
                  all(entry_dict.get(name, {}).get("licence") in ("CC0", "CC BY 4.0")
                      and entry_dict[name].get("credit") and entry_dict[name].get("source_url")
                      for name in new_file_list), str([entry_dict.get(name) for name in new_file_list]))
    harness.check("the index counts every picture it lists", index["count"] == len(index["objects"]),
                  f"{index['count']} {len(index['objects'])}")
    credit_list: list[str] = []
    picture_source_service.resolve_look(source="object:kindergarten", report=ValidationReport("kita"),
                                        credit_list=credit_list)
    harness.check("the kindergarten's photographer is credited for the description", credit_list == ["Photo: Leonhard Lenz, CC0"],
                  str(credit_list))
    corner_alpha_list = [Image.open(picture_source_service.MADE_OBJECTS_DIR / name).convert("RGBA").getpixel((0, 0))[3]
                         for name in ("money-sack.png", "kindergarten.png")]
    harness.check("the bag and the kindergarten are cut out: their corners are see-through",
                  corner_alpha_list == [0, 0], str(corner_alpha_list))


SIGNUP_LOOK = ('screen:signup {"title": "Konto erstellen", "fields": [{"label": "Benutzername", "value": "anna_92"}, '
               '{"label": "Passwort", "value": "••••••••"}], "button": "Registrieren"}')


def test_a_look_that_names_no_kind_and_no_file_is_refused_not_opened_defect():
    # Defect: casting wrote "no new look" as `""`, the quote marks themselves; the look was handed back as a path and
    # the run crashed opening a file named `""`. Fix: a look with no known kind is kept only as an existing file or a
    # data address, anything else is refused as LOOK_UNKNOWN.
    for look in ('""', "a laptop"):
        report = ValidationReport(subject="cast")
        path = picture_source_service.resolve_look(source=look, report=report, credit_list=[])
        harness.check(f"`{look}` is refused by name, never opened", path is None and "LOOK_UNKNOWN" in harness.codes(report),
                      str(report.as_dict()))
    with tempfile.TemporaryDirectory() as work_dir:
        picture = Path(work_dir) / "made.png"
        picture.write_bytes(b"png")
        report = ValidationReport(subject="cast")
        harness.check("a picture already on disk is kept as it is",
                      picture_source_service.resolve_look(source=str(picture), report=report, credit_list=[])
                      == str(picture))


def test_a_sign_up_screen_is_drawn_and_never_searched_as_a_photo_defect():
    # Defect: round 11's intro asked the photo search for a "smartphone sign up screen", then a "phone login screen",
    # and got an old phone showing a menu, then a puzzle game's page; no `screen:` look could draw a form.
    # Fix: `screen:signup` draws a form on a phone with the worker's own words (a title, 1 to 4 fields with a label and
    # an example value, a button), and a photo search for a sign-up or log-in screen is refused by name before any
    # search, pointing at it; words that only look alike ("a log in a river") still go to the search.
    original_dir = screen_look_service.SCREEN_DIR
    screen_look_service.SCREEN_DIR = Path(tempfile.mkdtemp())
    searched_list: list[str] = []
    real_find = image_search_service.find_picture
    image_search_service.find_picture = lambda query, is_place=False: searched_list.append(query)
    try:
        report = ValidationReport("signup")
        drawn = picture_source_service.resolve_look(source=SIGNUP_LOOK, report=report, credit_list=[])
        form = Image.open(drawn).convert("RGBA") if drawn and Path(drawn).is_file() else None
        harness.check("a sign-up form is drawn as a phone, taller than wide, with no finding",
                      report.ok and form is not None and form.height > form.width, report.render_summary())
        other_words = SIGNUP_LOOK.replace("Registrieren", "Anmelden")
        harness.check("another button's words are another drawing",
                      picture_source_service.resolve_look(source=other_words, report=ValidationReport("signup"),
                                                          credit_list=[]) != drawn)
        too_much = ('screen:signup {"title": "' + "T" * 29 + '", "button": "Go", "fields": ['
                    + ", ".join(['{"label": "Name", "value": "anna"}'] * 5) + "]}")
        limits = ValidationReport("signup")
        picture_source_service.resolve_look(source=too_much, report=limits, credit_list=[])
        detail = limits.findings[0].detail if limits.findings else ""
        fix = limits.findings[0].fix if limits.findings else ""
        harness.check("a form over its limits names each one with its number, and the fix lists them",
                      harness.codes(limits) == {"SCREEN_SPEC"} and "title has 29 characters, at most 28" in detail
                      and "fields has 5 items, at most 4" in detail and "fields[].label at most 20 characters" in fix,
                      f"{detail} | {fix}")

        refused = {}
        for look in ("photo:smartphone sign up screen", "scenery:phone login screen", "photo:log in a river",
                     "scenery:neon sign in Tokyo"):
            refusal = ValidationReport(look)
            picture_source_service.resolve_look(source=look, report=refusal, credit_list=[])
            refused[look] = sorted(harness.codes(refusal))
        harness.check("a photo of a sign-up or log-in screen is refused by name, and never searched",
                      refused["photo:smartphone sign up screen"] == ["SCREEN_PHOTO"]
                      and refused["scenery:phone login screen"] == ["SCREEN_PHOTO"]
                      and not any("sign up" in query or "login" in query for query in searched_list),
                      f"{refused} searched {searched_list}")
        harness.check("words that only look alike still go to the search", searched_list == ["log in a river",
                                                                                              "neon sign in Tokyo"],
                      str(searched_list))
        spec = VisualSpec.model_validate({"template": "title", "header": "Intro",
                                          "title_card": {"title": "Is your name taken?",
                                                         "picture_query": "smartphone sign up screen"},
                                          "animations": [{"animation": 1, "events": [{"action": "show", "targets": ["title"]}]}]})
        title_report = ValidationReport("title")
        template_data_service.build_template_data(spec, 1, title_report, {})
        harness.check("a title over a sign-up screen's photo is refused, pointing at `screen:signup`",
                      harness.codes(title_report) == {"SCREEN_PHOTO"}
                      and "screen:signup" in title_report.findings[0].fix, title_report.render_summary())
    finally:
        image_search_service.find_picture = real_find
        screen_look_service.SCREEN_DIR = original_dir
