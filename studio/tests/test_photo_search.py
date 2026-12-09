"""Feature: a free photo found on the internet for a scene. Commons' answer is turned into the page's photo list, each
photo's credit says what it shows, who made it, its licence and its page, and only Commons' own photo addresses are kept.
Commons itself is the stand-in `find_images` here."""

import pytest

import photo_search_service
from studio_errors import StudioHostError, StudioRequestError

COMMONS_RESULT = {"url": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Stewart.jpg/1600px-Stewart.jpg",
                  "title": "Patrick Stewart by Gage Skidmore 2", "creator": "Gage Skidmore", "license_name": "CC BY-SA 3.0",
                  "license_url": "", "foreign_landing_url": "https://commons.wikimedia.org/wiki/File:Stewart.jpg",
                  "width": 1600, "height": 2000, "tags": []}


def test_the_photos_commons_finds_come_with_their_author_licence_and_page(monkeypatch):
    monkeypatch.setattr(photo_search_service.wikimedia_commons_service, "find_images", lambda query: [COMMONS_RESULT])

    photo_list = photo_search_service.find_photos(query="Patrick Stewart")

    assert photo_list == [{"url": COMMONS_RESULT["url"],
                           "preview": "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ab/Stewart.jpg/330px-Stewart.jpg",
                           "title": "Patrick Stewart by Gage Skidmore 2",
                           "author": "Gage Skidmore", "licence": "CC BY-SA 3.0",
                           "page": "https://commons.wikimedia.org/wiki/File:Stewart.jpg", "width": 1600, "height": 2000}]
    assert photo_search_service.build_credit(photo=photo_list[0]) == (
        "Patrick Stewart by Gage Skidmore 2 | Gage Skidmore | CC BY-SA 3.0 | https://commons.wikimedia.org/wiki/File:Stewart.jpg")


def test_an_empty_search_is_refused_with_what_to_type():
    with pytest.raises(StudioRequestError, match="Type who or what"):
        photo_search_service.find_photos(query="  ")


def test_a_sized_copy_on_commons_thumb_address_is_downloaded_defect(tmp_path, monkeypatch):
    """Defect: Commons' search gives thumb.wikimedia.org addresses, and "Keep in this scene" refused every found photo."""
    asked = []

    def stand_in_download(request, **_):
        asked.append(request.full_url)
        raise OSError("stand-in: no network in the test")

    monkeypatch.setattr(photo_search_service.urllib.request, "urlopen", stand_in_download)
    url = "https://thumb.wikimedia.org/wikipedia/commons/thumb/4/4d/Novi7.jpg/1920px-Novi7.jpg"

    with pytest.raises(StudioHostError, match="Commons did not give the photo"):
        photo_search_service.keep_photo(project_dir=tmp_path, photo={"url": url})

    assert asked == [url]


def test_a_photo_from_another_address_than_commons_is_never_downloaded(tmp_path):
    with pytest.raises(StudioRequestError, match="only photos found on Wikimedia Commons"):
        photo_search_service.keep_photo(project_dir=tmp_path, photo={"url": "https://example.com/photo.jpg"})
