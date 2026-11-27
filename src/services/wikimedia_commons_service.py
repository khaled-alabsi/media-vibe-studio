"""Photos of a named place searched on Wikimedia Commons (no key): Commons sorts its photos into categories by place
("Reyhanlı", "İskenderun"), where Openverse returned photos from other countries for the same words.

Only JPEG photos under a licence that allows use with credit (CC0, public domain, CC BY, CC BY-SA) are given, each in
the shape an Openverse result has, so one ranking reads both.
"""

from __future__ import annotations

import html
import json
import re
import ssl
import urllib.parse
import urllib.request

import certifi

__all__ = ["API_URL", "find_images"]

API_URL = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "d2v-video-generator/1.0"
FETCH_TIMEOUT_S = 20
PAGE_SIZE = 12                                                 # results asked for, ranked afterwards
THUMB_WIDTH_PX = 1600                                          # the width Commons scales each photo to
# drawings filed under a place's category beside its photos: a map, a flag, a logo is no background
NOT_A_PHOTO_WORDS = frozenset({"map", "maps", "locator", "logo", "logos", "flag", "flags", "diagram", "diagrams"})
FREE_LICENSE_PATTERN = re.compile(r"^(cc0|pd|public domain|cc[- ]by(-sa)?[- ]\d|cc[- ]by(-sa)?$)")


def _fetch_json(url: str) -> dict:
    # certifi's bundle: a python.org Python on macOS refuses every HTTPS download without it
    context = ssl.create_default_context(cafile=certifi.where())
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT_S, context=context) as response:
        return json.loads(response.read().decode("utf-8"))


def _read_field(metadata: dict,
                name: str) -> str:
    """Give me one field of a file's description as plain text: Commons writes the author as an HTML link."""

    raw_text = str((metadata.get(name) or {}).get("value") or "")

    return html.unescape(re.sub(r"<[^>]+>", "", raw_text)).strip()


def _is_free_license(license_code: str,
                     license_name: str) -> bool:
    """True when the licence allows use in a video with credit: CC0, public domain, CC BY or CC BY-SA."""

    return any(FREE_LICENSE_PATTERN.match(text.lower()) for text in (license_code, license_name) if text)


def _build_result(page: dict) -> dict | None:
    """Give me one Commons file as an Openverse-shaped result, or None when it is no free JPEG photo."""

    info = (page.get("imageinfo") or [{}])[0]
    metadata = info.get("extmetadata") or {}
    license_name = _read_field(metadata=metadata, name="LicenseShortName")
    if info.get("mime") != "image/jpeg" or not info.get("thumburl"):
        return None
    if not _is_free_license(license_code=_read_field(metadata=metadata, name="License"), license_name=license_name):
        return None
    title = re.sub(r"\.[a-z0-9]+$", "", str(page.get("title") or "").removeprefix("File:"), flags=re.IGNORECASE)
    category_list = [name for name in _read_field(metadata=metadata, name="Categories").split("|") if name]
    words = set(re.findall(r"[a-z0-9]+", " ".join([title, *category_list]).lower()))
    if NOT_A_PHOTO_WORDS & words:
        return None

    return {"url": info["thumburl"], "title": title, "creator": _read_field(metadata=metadata, name="Artist") or "unknown",
            "license_name": license_name, "license_url": _read_field(metadata=metadata, name="LicenseUrl"),
            "foreign_landing_url": str(info.get("descriptionurl") or ""), "width": info.get("width") or 0,
            "height": info.get("height") or 0, "tags": [{"name": name} for name in category_list]}


def find_images(query: str) -> list[dict]:
    """Give me the free JPEG photos Commons finds for `query`, in its own order, each with its title, author, licence
    and categories (as `tags`). Raises OSError or ValueError when Commons does not answer."""

    params = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search",
                                     "gsrsearch": f"{query} filetype:bitmap", "gsrnamespace": 6,
                                     "gsrlimit": PAGE_SIZE, "prop": "imageinfo",
                                     "iiprop": "url|size|mime|extmetadata", "iiurlwidth": THUMB_WIDTH_PX,
                                     "iiextmetadatafilter": "Artist|LicenseShortName|License|LicenseUrl|Categories"})
    page_list = list(((_fetch_json(f"{API_URL}?{params}").get("query") or {}).get("pages") or {}).values())
    page_list.sort(key=lambda page: page.get("index") or 0)
    result_list = [_build_result(page) for page in page_list]

    return [result for result in result_list if result is not None]
