"""Pictures found and fetched during a run: one search on Openverse (openly licensed images, no key), the first result
that downloads, kept in the cache with its title, author and licence beside it, so the scene's data carries its credit
for the video's description (no credit is ever drawn on the screen).
A place (a background) is searched on Wikimedia Commons first, which files photos by place name, and on Openverse only
when Commons gives no usable photo. A source that does not answer falls through to the other one.

A query asked again is read from the cache; a second run with the same words makes no network call.
"""

from __future__ import annotations

import hashlib
import http.client
import io
import json
import math
import re
import ssl
import sys
import unicodedata
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from pathlib import Path

import certifi
from PIL import Image

import config
from services import wikimedia_commons_service
from utils import word_form_utils

__all__ = ["CACHE_DIR", "PictureResult", "PictureSearchError", "build_credit", "find_picture"]

CACHE_DIR = config.PLAYBOOK_ROOT / ".cache" / "pictures"       # <key>.jpg and <key>.json per distinct query
SEARCH_URL = "https://api.openverse.org/v1/images/"
# Licences that allow use in a video, changed (scaled, cropped) and shown with a credit.
LICENSE_TYPES = "commercial,modification"
PART_WORDS = frozenset({"closeup", "close", "macro", "detail", "details", "toy", "miniature", "handle", "part",
                        "parts", "inside", "interior"})  # in a title or a tag: the photo shows less than the object
# in a title or a tag: the photo shows a person; a background of a place ranks it last, as a border-gate search
# returned a boy on a crutch, and the scene's jokes then stood over him
PEOPLE_WORDS = frozenset({"person", "people", "man", "men", "woman", "women", "boy", "girl", "child", "children", "kid",
                          "kids", "portrait", "selfie", "refugee", "refugees", "face", "baby", "family"})
# in a title or a tag: not a photo of the thing but a drawing about it; a title photo for cocoa pods was a cocoa-trade
# infographic full of numbers. It ranks after every real photo, unless the query asks for one
GRAPHIC_WORDS = frozenset({"infographic", "chart", "graph", "diagram", "map", "logo", "poster", "advertisement",
                           "advert", "flyer", "brochure", "screenshot", "illustration", "clipart", "icon", "banner",
                           "statistics", "table", "slide", "cartoon", "drawing",
                           # a museum background was its floor plan ("Plan permanent exhibition", "Grundriss")
                           "plan", "plans", "floorplan", "grundriss", "lageplan", "stadtplan", "karte"})
OPEN_PLAN_PATTERN = re.compile(r"\bopen[\s-]+plan\b", re.IGNORECASE)   # a kind of room, never a drawing of one
# in a title or a tag, or a Commons category: a work of art standing in the place, not the place; "Halle Neustadt"
# brought a stone pig sculpture for a town of apartment blocks, and a salt works a steel sculpture. A background
# ranks it after every other photo, unless the query asks for one
ARTWORK_WORDS = frozenset({"sculpture", "sculptures", "statue", "statues", "skulptur", "skulpturen", "plastik",
                           "denkmal", "monument", "memorial", "fountain", "brunnen", "relief", "artwork",
                           "installation", "mosaic", "mosaics", "mosaik", "mural", "murals"})
# a Commons category that files an artwork under its maker and place, "Wildschwein (Otto Leibe, Halle (Saale))": the
# boar's title and other categories named no art at all
ARTWORK_CATEGORY = re.compile(r"\([^,()]+, [^()]*(\([^()]*\))?[^()]*\)\s*$|^public art\b", re.IGNORECASE)
# in a title, a tag or a Commons category: a printed card, a page or a print, mostly with words printed on it, not a
# photo of the place; "sunny lake shore" brought a 1930s postcard of water skiers with its caption across the top
PRINTED_WORDS = frozenset({"postcard", "postcards", "postkarte", "postkarten", "ansichtskarte", "ansichtskarten",
                           "lithograph", "lithographs", "chromolithograph", "photochrom", "photochroms", "engraving",
                           "engravings", "etching", "etchings", "woodcut", "woodcuts", "caption", "captions",
                           "captioned", "newspaper", "newspapers", "magazine", "magazines", "stamp", "stamps"})
# a Commons category that files the asked scenery as another subject's backdrop, "Plants with blue sky background":
# "clear blue sky" brought half a tree, a house corner and a pigeon
BACKDROP_CATEGORY = re.compile(r"\bwith\b.*\bbackgrounds?\s*$", re.IGNORECASE)
# a Commons category that files a photo as a view of the place itself: it ranks first for a background
VIEW_CATEGORY = re.compile(r"^(views of|aerial photographs of|panoramics of|skylines of)\b", re.IGNORECASE)
# part of a title or tag word ("Stadtmuseum", "museum"): an exhibit kept in a museum, not the place; "Halle Saale
# skyline" brought a souvenir cup painted with the skyline, titled "Stadtmuseum, Ansichtstasse ...". It ranks with art,
# unless the query itself names a museum
MUSEUM_PART = "museum"
RANKING_VERSION = 13                                       # raise it whenever _sort_by_match or a filter changes
# results ranked, then tried in order until one downloads: Openverse's most without an account. At 8, a search for
# hazelnuts held no photo of hazelnuts alone (a salad, an ice cream, an orchard)
PAGE_SIZE = 20
MIN_SIDE_PX = 400                                              # a smaller image looks blurred at 1080p
MAX_SIDE_PX = 1600                                             # larger is scaled down before it is kept
FETCH_TIMEOUT_S = 20
# tries before a search counts as down: two tries failed three scene attempts in a row on Openverse's gateway errors
# (HTTP 504), each attempt lost to the network rather than the answer, while the same search answered minutes later
SEARCH_TRIES = 4
USER_AGENT = "d2v-video-generator/1.0"


class PictureSearchError(Exception):
    """The photo search did not answer (a timeout, a refusal for too many searches), as opposed to finding nothing."""


@dataclass(frozen=True)
class PictureResult:
    path: str
    title: str
    creator: str
    license: str
    license_url: str
    landing_url: str


def _fetch_bytes(url: str) -> bytes:
    # certifi's bundle: a python.org Python on macOS refuses every HTTPS download without it
    context = ssl.create_default_context(cafile=certifi.where())
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=FETCH_TIMEOUT_S, context=context) as response:
        return response.read()


def _build_key(query: str,
               source: str) -> str:
    # the ranking's version is part of the key: a photo a worse ranking picked is not served again after a fix
    words = " ".join(query.lower().split())

    return hashlib.sha256(f"{RANKING_VERSION}:{source}:{words}".encode("utf-8")).hexdigest()[:24]


def _search(query: str) -> list[dict]:
    """Give me Openverse's results for `query`, each with the licence its credit line names in `license_name`."""

    params = urllib.parse.urlencode({"q": query, "license_type": LICENSE_TYPES, "page_size": PAGE_SIZE})
    result_list = json.loads(_fetch_bytes(f"{SEARCH_URL}?{params}").decode("utf-8")).get("results") or []
    for result in result_list:
        result["license_name"] = _name_licence(code=str(result.get("license", "")),
                                               version=str(result.get("license_version") or ""))

    return result_list


def _name_licence(code: str,
                  version: str) -> str:
    """Give me how a credit line writes Openverse's licence `code`: `by-sa` 2.0 is "CC BY-SA 2.0", `cc0` is "CC0 1.0",
    and the public domain mark is "Public domain"."""

    if code.lower() == "pdm":
        return "Public domain"
    upper_code = code.upper()
    name = upper_code if upper_code.startswith("CC") else f"CC {upper_code}"

    return f"{name} {version}".strip()


def _split_words(text: str) -> list[str]:
    # letters compared without their marks: "İskenderun" was split into "i" and "skenderun" and never matched
    # "Iskenderun"; the dotless "ı" has no mark to drop, so it is written as "i"
    plain_text = "".join(letter for letter in unicodedata.normalize("NFKD", text.lower().replace("ı", "i"))
                         if not unicodedata.combining(letter))

    return re.findall(r"[a-z0-9]+", plain_text)


def _is_artwork(query_words: set[str],
                result: dict) -> bool:
    """Whether a result is a work of art or a museum's exhibit rather than the place: by an art word in its title or
    tags, its Commons category ("Wildschwein (Otto Leibe, Halle (Saale))"), or a museum it names when the query names
    none ("Stadtmuseum, Ansichtstasse ..." for a city's skyline)."""

    found_words = set(_split_words(str(result.get("title") or ""))) | {
        word for tag in (result.get("tags") or []) for word in _split_words(str(tag.get("name") or ""))}
    is_asking_museum = any(MUSEUM_PART in word for word in query_words)
    is_exhibit = not is_asking_museum and any(MUSEUM_PART in word for word in found_words)

    return (bool(ARTWORK_WORDS & found_words) or is_exhibit
            or any(ARTWORK_CATEGORY.search(str(tag.get("name") or "")) for tag in (result.get("tags") or [])))


def _is_other_subject(query_words: set[str],
                      result: dict) -> bool:
    """Whether a result is not a photo of the asked scenery itself: a printed card, a print or a captioned page (by a
    word in its title, tags or categories), or a photo of another subject filed with the scenery as its background."""

    found_words = set(_split_words(str(result.get("title") or ""))) | {
        word for tag in (result.get("tags") or []) for word in _split_words(str(tag.get("name") or ""))}
    # a query that asks for a postcard keeps one filed under "Postcards"
    asked_words = {word_form_utils.make_singular(word) for word in query_words}
    is_printed = any(word_form_utils.make_singular(word) not in asked_words for word in PRINTED_WORDS & found_words)

    return is_printed or any(BACKDROP_CATEGORY.search(str(tag.get("name") or "")) for tag in (result.get("tags") or []))


def _find_name_words(query: str) -> set[str]:
    """The query's names: each capitalised word (a country, a city, a brand), as plain lowercase words."""

    return {word for token in re.findall(r"\w+", query) if token[:1].isupper() for word in _split_words(token)}


def _measure_name_share(name_words: set[str],
                        result: dict) -> float:
    """The share of the query's names a result's title or tags hold; "German" counts for a tag "Germany", since a name
    counts when a title or tag word shares its first five letters."""

    if not name_words:
        return 0.0
    found_words = set(_split_words(str(result.get("title") or ""))) | {
        word for tag in (result.get("tags") or []) for word in _split_words(str(tag.get("name") or ""))}

    return sum(any(found[:5] == name[:5] for found in found_words) for name in name_words) / len(name_words)


def _drop_wrong_places(query: str,
                       result_list: list[dict],
                       is_naming_required: bool) -> list[dict]:
    """A background's results without the art its words did not ask for and, when `is_naming_required` (Commons, which
    files a photo under its place's name), without a photo that names none of the query's names. "Halle Saale
    skyline" had two Commons answers, a museum's souvenir cup and an album cover filed under another city, and one
    Openverse answer, the same cup, which became the scene's whole background: no picture, and a finding that asks for
    other words, is better than a wrong one."""

    query_words = set(_split_words(query))
    name_words = _find_name_words(query)
    is_asking_art = bool(ARTWORK_WORDS & query_words)

    return [result for result in result_list
            if (is_asking_art or not _is_artwork(query_words=query_words, result=result))
            and not _is_other_subject(query_words=query_words, result=result)
            and not (is_naming_required and name_words
                     and _measure_name_share(name_words=name_words, result=result) == 0)]


def _sort_by_match(query: str,
                  results: list[dict],
                  is_place: bool = False) -> list[dict]:
    """Results whose title is mostly the query's words first, then wide ones (the frame is wide); the search's own
    order breaks ties. Words are compared without punctuation ("bank," is "bank"), and a long title counts less: an
    advert that names every word among twenty others ("...empty the piggy bank $119.49...") lost to "Empty piggy
    bank, hungry cat." only once the title's length was weighed. For a place (`is_place`), photos of people come
    last, unless the query itself asks for people, and then the photos whose title or tags hold most of the query's
    words come first."""

    words = set(_split_words(query))
    singular_words = {word_form_utils.make_singular(word) for word in words}
    is_avoiding_people = is_place and not (PEOPLE_WORDS & words)
    is_avoiding_artwork = is_place and not (ARTWORK_WORDS & words)
    # "open plan office" asks for an open-plan room, not a plan: read as asking for a drawing, it ranked an office's
    # floor plan first
    is_avoiding_graphics = not (GRAPHIC_WORDS & set(_split_words(OPEN_PLAN_PATTERN.sub("open", query))))
    # the query's names (a capitalised word: a country, a city, a brand) must be in the photo's title or tags: "German
    # supermarket shelf" brought a Japanese shop with yen prices, matched on "supermarket shelf" alone
    name_words = _find_name_words(query)

    def score(result: dict) -> tuple[float, int, int, int, int, float, int, float, int]:
        title_words = _split_words(str(result.get("title") or ""))
        tag_words = {word for tag in (result.get("tags") or []) for word in _split_words(str(tag.get("name") or ""))}
        name_share = _measure_name_share(name_words=name_words, result=result)
        is_photo = int(not (is_avoiding_graphics and GRAPHIC_WORDS & (set(title_words) | tag_words)))
        tag_names = [str(tag.get("name") or "") for tag in (result.get("tags") or [])]
        is_artwork = _is_artwork(query_words=words, result=result)
        is_free_of_people = int(not (is_avoiding_people and PEOPLE_WORDS & (set(title_words) | tag_words)))
        # for a place: art when the words ask for art, otherwise anything but art, and then a view of the place
        is_art_as_asked = int(not is_place or is_artwork != is_avoiding_artwork)
        is_view = int(is_place and is_avoiding_artwork and any(VIEW_CATEGORY.search(name) for name in tag_names))
        # a place's photo is filed under the place's name (a Commons category "Port of İskenderun"), often not titled
        # with it: "İskenderun port" picked "Hatay Airport" while title words alone were counted
        place_share = len(words & (set(title_words) | tag_words)) / max(1, len(words)) if is_place else 0.0
        # a close-up, a detail or a toy is titled with the thing's name but shows a part of it, or not the real one
        # ("Espresso machine" was a portafilter handle): it ranks after every photo of the whole object
        is_whole = int(not (PART_WORDS & (set(title_words) | tag_words)))
        is_wide = int((result.get("width") or 0) >= (result.get("height") or 0))
        # a plural in the query matches its singular in the title: "hazelnuts" matched no title "Hazelnut ...", so a
        # salad that names hazelnuts among its other things came first, by the search's own order
        title_share = (len(singular_words & {word_form_utils.make_singular(word) for word in title_words})
                       / math.sqrt(max(1, len(title_words))))

        return (name_share, is_photo, is_free_of_people, is_art_as_asked, is_view, place_share, is_whole, title_share,
                is_wide)

    return sorted(results, key=score, reverse=True)


def _keep_image(image_bytes: bytes,
                target: Path) -> bool:
    """Write the image as a JPEG no larger than MAX_SIDE_PX; False when it is not an image or too small."""

    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except (OSError, SyntaxError, Image.DecompressionBombError):   # a cut-off, corrupt or huge-pixel file is a result to skip
        return False
    if min(image.size) < MIN_SIDE_PX:
        return False
    image.thumbnail((MAX_SIDE_PX, MAX_SIDE_PX))
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, "JPEG", quality=88)

    return True


def _load_cached_picture(key: str) -> PictureResult | None:
    record_path = CACHE_DIR / f"{key}.json"
    if record_path.is_file() and (CACHE_DIR / f"{key}.jpg").is_file():
        try:
            stored = json.loads(record_path.read_text(encoding="utf-8"))
            # the stored path is where the picture was once kept: the cache folder may have moved since
            return PictureResult(**{**stored, "path": str(CACHE_DIR / f"{key}.jpg")})
        except (OSError, ValueError, TypeError):          # an unreadable record is a miss: the picture is fetched again
            return None

    return None


def _search_with_tries(search_function,
                       query: str) -> list[dict]:
    """Give me the search's results; PictureSearchError when it cannot be reached SEARCH_TRIES times in a row."""

    for search_try in range(1, SEARCH_TRIES + 1):
        try:
            return search_function(query)
        except (OSError, ValueError) as failed:
            if search_try == SEARCH_TRIES:
                raise PictureSearchError(f"the photo search could not be reached {SEARCH_TRIES} times in a row: "
                                         f"{failed}") from failed

    return []


def _keep_first_picture(query: str,
                        result_list: list[dict],
                        is_place: bool,
                        key: str) -> PictureResult | None:
    """Give me the best-ranked result that downloads and is large enough, kept in the cache under `key`."""

    for result in _sort_by_match(query=query, results=result_list, is_place=is_place):
        if not result.get("url"):
            continue
        try:
            image_bytes = _fetch_bytes(result["url"])
        except (OSError, ValueError, http.client.HTTPException):   # a cut-off body or an odd address: try the next result
            continue
        if not _keep_image(image_bytes=image_bytes, target=CACHE_DIR / f"{key}.jpg"):
            continue
        picture = PictureResult(path=str(CACHE_DIR / f"{key}.jpg"), title=str(result.get("title") or ""),
                                creator=str(result.get("creator") or "unknown"),
                                license=str(result.get("license_name") or ""),
                                license_url=str(result.get("license_url") or ""),
                                landing_url=str(result.get("foreign_landing_url") or ""))
        (CACHE_DIR / f"{key}.json").write_text(json.dumps(asdict(picture), indent=2), encoding="utf-8")
        return picture

    return None


def _has_name(query: str) -> bool:
    """Whether the words hold a name (a capitalised word after the first: a town, a building, a firm); a word all in
    capitals is shouting, not a name ("Espresso MACHINE")."""

    return any(token[:1].isupper() and not token.isupper() for token in re.findall(r"\w+", query)[1:])


def _find_on_commons(query: str,
                     is_place: bool) -> PictureResult | None:
    """Give me Wikimedia Commons' best photo for `query`, cached; PictureSearchError when Commons does not answer."""

    # a named thing's photo is ranked as an object, not as a place, so it is kept apart from a background's
    key = _build_key(query=query if is_place else f"named:{query}", source="commons")
    cached = _load_cached_picture(key)
    if cached is not None:
        return cached
    result_list = _search_with_tries(search_function=wikimedia_commons_service.find_images, query=query)
    if is_place:
        result_list = _drop_wrong_places(query=query, result_list=result_list, is_naming_required=True)

    return _keep_first_picture(query=query, result_list=result_list, is_place=is_place, key=key)


def _find_on_openverse(query: str,
                       is_place: bool) -> PictureResult | None:
    """Give me Openverse's best photo for `query`, cached; PictureSearchError when Openverse does not answer."""

    key = _build_key(query=f"place:{query}" if is_place else query, source="openverse")
    cached = _load_cached_picture(key)
    if cached is not None:
        return cached
    result_list = _search_with_tries(search_function=_search, query=query)
    if is_place:
        result_list = _drop_wrong_places(query=query, result_list=result_list, is_naming_required=False)

    return _keep_first_picture(query=query, result_list=result_list, is_place=is_place, key=key)


def find_picture(query: str,
                 is_place: bool = False) -> PictureResult | None:
    """Give me a cached or newly fetched picture for `query`, or None when every source answered and none had a
    usable photo; for a place (a background), Wikimedia Commons is searched first and photos of people are tried last.
    A source that does not answer falls through to the other one; PictureSearchError only when a source did not answer
    and no other had a photo: that is no reason to change the words."""

    # 1. the sources in order: a place, or a thing named by its own name, on Commons first, which files photos under
    #    that name ("Halloren chocolate factory Halle" asked of Openverse alone brought another town's old building); a
    #    plain thing on Openverse, with Commons standing in only when Openverse does not answer (round 8's title photo
    #    failed its scene on one Openverse gateway error while Commons was there)
    is_commons_first = is_place or _has_name(query)
    source_list = ([("Wikimedia Commons", _find_on_commons), ("Openverse", _find_on_openverse)] if is_commons_first
                   else [("Openverse", _find_on_openverse), ("Wikimedia Commons", _find_on_commons)])

    # 2. each source in turn until one gives a photo; a plain thing asks the second only when the first is down
    down_list: list[str] = []
    for source_name, find_on_source in source_list:
        if not is_commons_first and source_name == "Wikimedia Commons" and not down_list:
            break
        try:
            picture = find_on_source(query=query, is_place=is_place)
        except PictureSearchError as failed:
            down_list.append(f"{source_name}: {failed}")
            print(f"note: {source_name} did not answer for `{query}`, the next source is asked: {failed}",
                  file=sys.stderr)
            continue
        if picture is not None:
            return picture

    # 3. no photo: a source that did not answer may have held one, so the words are not blamed
    if down_list:
        raise PictureSearchError(f"no source that answered had a photo, and {len(down_list)} did not answer: "
                                 + "; ".join(down_list))

    return None


def build_credit(picture: PictureResult) -> str:
    """The line shown under the picture: its author and licence, as the licence asks."""

    return f"Photo: {picture.creator}, {picture.license}"
