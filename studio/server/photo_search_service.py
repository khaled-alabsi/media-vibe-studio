"""Photos found on the internet for a scene: free photos Wikimedia Commons has for the words typed (a person, a place, a
film), and one of them kept in the project's media with its credit (what it shows, author, licence, its Commons page),
so the video's description can name it."""

from __future__ import annotations

import re
import ssl
import sys
import urllib.error
import urllib.request
from pathlib import Path

import certifi

import maker_service
import repo_paths
from studio_errors import StudioHostError, StudioRequestError

sys.path.insert(0, str(repo_paths.D2V_DIR / "src"))
from services import wikimedia_commons_service  # noqa: E402  (found through the program's `src/` folder added just above)

COMMONS_FILE_HOSTS = ("https://upload.wikimedia.org/",    # the only addresses a kept photo is downloaded from: Commons'
                      "https://thumb.wikimedia.org/")     # files, and its sized copies, which its search now gives
DOWNLOAD_TIMEOUT_S = 60
MAX_QUERY_CHARS = 200
PREVIEW_WIDTH_PX = 330                                    # one of Commons' standard widths, which it serves to a browser
PREVIEW_WIDTH_PATTERN = re.compile(r"/\d+px-")            # the width part of a Commons copy's address


def _build_preview_url(url: str) -> str:
    """Give me the address of the photo's small copy for the page's list: Commons serves a browser only its standard
    widths, and the 1600 px copy kept in a project is not one of them."""

    return PREVIEW_WIDTH_PATTERN.sub(f"/{PREVIEW_WIDTH_PX}px-", url, count=1)


def find_photos(query: str) -> list[dict]:
    """Give me the free photos Commons finds for `query`: each with its address, what it shows, author, licence, page
    and size."""

    query = query.strip()[:MAX_QUERY_CHARS]
    if not query:
        raise StudioRequestError("Type who or what the photo should show first, such as \"Patrick Stewart 1990\".")
    try:
        result_list = wikimedia_commons_service.find_images(query=query)
    except (OSError, ValueError) as error:              # Commons did not answer or answered with no JSON: the page says so
        raise StudioHostError(f"Wikimedia Commons did not answer ({error}). Try again in a minute.") from error

    return [{"url": result["url"], "preview": _build_preview_url(url=result["url"]), "title": result["title"], "author": result["creator"],
             "licence": result["license_name"], "page": result["foreign_landing_url"],
             "width": result["width"], "height": result["height"]} for result in result_list]


def build_credit(photo: dict) -> str:
    """Give me a photo's credit line: what it shows | author | licence | its Commons page."""

    return " | ".join(str(photo.get(key) or "unknown").strip() for key in ("title", "author", "licence", "page"))


def keep_photo(project_dir: Path,
               photo: dict) -> dict:
    """Give me the photo `photo` (one `find_photos` gave) kept in the project's media folder, with its credit."""

    url = str(photo.get("url") or "")
    if not url.startswith(COMMONS_FILE_HOSTS):
        raise StudioRequestError("The studio keeps only photos found on Wikimedia Commons. Search again and pick one of them.")
    context = ssl.create_default_context(cafile=certifi.where())
    request = urllib.request.Request(url, headers={"User-Agent": wikimedia_commons_service.USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT_S, context=context) as response:
            photo_bytes = response.read()
    except (urllib.error.URLError, OSError) as error:   # Commons refused or broke off: the owner tries again
        raise StudioHostError(f"Wikimedia Commons did not give the photo ({error}). Try again in a minute.") from error
    kept = maker_service.keep_made_picture(project_dir=project_dir, prompt=str(photo.get("title") or "photo"),
                                           picture_bytes=photo_bytes)

    return {**kept, "credit": build_credit(photo=photo)}
