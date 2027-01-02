"""Turn the picture names a web scene's objects carry (`photo:<words>`, `scenery:<words>`, `icon:<name>`,
`object:<words>`, `make:<words>` and the rest) into files the page can show.

A worker cannot hand a web template a file path: it has no files. It names what it wants, and the program takes it
from a library, searches the photo and cuts its subject out, or has an image model make it, before the scene is
rendered. A thing no library holds is made: `object:` words that match no 3D object are made as `make:` would.
"""

from __future__ import annotations

import copy
import json
import logging
import re
from pathlib import Path

import config
from models.image_generation_errors import PictureNotMadeError, PictureRefusedError
from models.validation_report import ValidationReport
from services import icon_library_service
from services import image_cutout_service
from services import image_generation_service
from services import image_search_service
from services import media_probe_service
from services import screen_look_service
from services import web_template_contract_service
from utils import word_form_utils

PHOTO_PREFIX = "photo:"                                       # `photo:camel in the desert`: searched, subject cut out
SCENERY_PREFIX = "scenery:"                                   # `scenery:busy market street`: a whole photo, a background
PROP_PREFIX = "prop:"                                         # `prop:crown`: a comic prop an object wears
PERSON_PREFIX = "person:"                                     # `person:old-man`: a drawn figure; no video draws one now
OBJECT_PREFIX = "object:"                                     # `object:chocolate bar`: a 3D picture of the object library
STICKER_PREFIX = "sticker:"                                   # `sticker:face with tears of joy`: a moving emoji sticker
MAKE_PREFIX = "make:"                                         # `make:salt shaker`: made by an image model, cut out
SCENE_PREFIX = "scene:"                                       # `scene:kitchen counter`: a place an image model draws whole
RESOURCE_PREFIX = "resource:"                                 # `resource:logo.png`: the owner's own picture, as it is
PICTURE_FIELD_NAMES = ("src", "photo", "board", "figure", "thing")   # the data fields that name a picture to turn into a file
CLIP_SUFFIX = ".mp4"                                          # `resource:step-pc.mp4`: the owner's screen recording
SCREEN_PREFIX = "screen:"                                     # `screen:ad {...}`: an ad, a shop page, a chat or a receipt
SAMPLE_PREFIX = "sample:"                                     # `sample:screen-recording.mp4`: a file the program ships for a tool's example
MAKE_MAX_WORDS = 4                                           # a made thing is named in 1 to 4 plain words
# the last word of a `make:` that names a whole landscape or scene, not one thing: the made picture is cut out of its
# green screen, and a scene has no single thing to keep ("winding river valley" kept 0% of its picture)
SCENE_WORDS = frozenset({"landscape", "scenery", "scene", "view", "vista", "panorama", "valley", "canyon", "gorge",
                         "countryside", "skyline", "cityscape", "seascape", "coast", "coastline", "shore", "beach",
                         "horizon", "forest", "jungle", "woodland", "meadow", "field", "plain", "hill", "mountains",
                         "desert", "street", "market", "village", "town", "city", "harbour", "harbor",
                         "background", "sky", "skies"})
# "square", "range" and "port" are left out: a red square, a cooking range and a USB port are one thing each, and a
# town square the image model cannot cut out is shown by the icon library's stand-in instead of blocking the scene
STICKERS_DIR = config.PLAYBOOK_ROOT / "assets" / "stickers"   # Lottie animations and `index.json` (names, keywords)
MADE_OBJECTS_DIR = config.PLAYBOOK_ROOT / "assets" / "objects-made"  # things the 3D set lacks, drawn once by the model
# whole photos behind a scene that every weather or nature video needs (a clear, a cloudy, a stormy and a night sky),
# fetched once with their credits: a search for "clear blue sky" brought a garden
SCENERY_DIR = config.PLAYBOOK_ROOT / "assets" / "sceneries"
SAMPLES_DIR = config.PLAYBOOK_ROOT / "assets" / "samples"     # a recording a tool's example plays when no owner gave one
NAME_KEYWORD_WEIGHT = 0.5                                    # a word found only in an object's keywords counts half
NAME_COLOUR_WEIGHT = 0.3                                     # a colour before a name ("orange book") counts less still
# everyday names of library things the library files under another name: "box" found the bento lunch box, and the
# library's cardboard parcel is "package"
OBJECT_OTHER_NAMES = {"box": "package", "boxes": "package", "cardboard box": "package", "cardboard boxes": "package",
                      "parcel": "package", "parcels": "package", "carton": "package", "cartons": "package",
                      "delivery box": "package", "shipping box": "package",
                      # a car on a map's road route showed as a tram: "car" matched the tram car's name first
                      "car": "automobile", "cars": "automobile", "auto": "automobile",
                      # one word found by a keyword alone no longer counts ("sea" found the seal by its "sea lion"),
                      # and the tangerine was found that way for "orange"
                      "orange": "tangerine", "oranges": "tangerine",
                      # a river cast as `object:national park` showed an app tile of a lake; the made library's river
                      # and sea are found by their other everyday names too
                      "ocean": "sea", "the sea": "sea", "stream": "river", "creek": "river", "brook": "river",
                      # round 9's German city budget showed the 3D set's money bag with a dollar sign: a money bag
                      # names no currency unless its words do ("dollar money bag" still finds the 3D one)
                      "money bag": "money sack", "money bags": "money sack", "moneybag": "money sack",
                      "bag of money": "money sack", "sack of money": "money sack",
                      "euro money bag": "euro money sack", "money bag euro": "euro money sack",
                      "euro bag": "euro money sack",
                      # round 12's scene about busy work asked an image model for a target, a filing folder and a
                      # notification while the library files them as the bullseye, the file folder and the bell; the
                      # drawn target and folder could not be cut out, and the 3D phone was a pink rotary one
                      "target": "bullseye", "targets": "bullseye", "dartboard": "bullseye", "dart board": "bullseye",
                      "filing folder": "file folder", "document folder": "file folder",
                      "notification": "bell", "notifications": "bell", "alert": "bell", "alerts": "bell",
                      "notification bell": "bell", "checklist": "clipboard", "to do list": "clipboard",
                      "task list": "clipboard", "todo list": "clipboard",
                      "phone": "mobile phone", "smartphone": "mobile phone", "cell phone": "mobile phone",
                      "cellphone": "mobile phone", "mobile": "mobile phone",
                      # round 12's scene about urgent work asked the image model for an "alert notification", a "warning
                      # light" and a buzzer (nothing could be cut out); the library's bell is the picture for all three
                      "buzzer": "bell", "siren": "bell", "warning light": "bell", "alert notification": "bell",
                      "alarm bell": "bell",
                      "checkmark": "check mark", "tick": "check mark", "tick mark": "check mark",
                      "digital timer": "timer clock", "countdown": "timer clock", "calendar page": "calendar",
                      # round 12's scene about dropping distractions asked the image model for a wastebasket (nothing
                      # could be cut out) while the library holds one under that name
                      "trash bin": "wastebasket", "trash can": "wastebasket", "rubbish bin": "wastebasket",
                      "garbage can": "wastebasket", "dustbin": "wastebasket", "bin": "wastebasket",
                      "trash": "wastebasket", "rubbish": "wastebasket", "waste bin": "wastebasket",
                      "waste basket": "wastebasket"}
# words too common to look an object up by ("lab" finds the test tube; "the" and "its" find nothing worth naming;
# "large", a keyword of the dodo, listed the dodo for "sorted from small to large")
MENU_SKIP_WORDS = frozenset({"the", "and", "for", "with", "its", "his", "her", "that", "this", "from", "into", "who",
                             "what", "are", "was", "has", "not", "but", "all", "out", "very", "big", "small", "large",
                             "round", "new", "old"})
# a count says how many, never what a thing is: "a row of nine numbers" listed keycap 9, nine o'clock and nine thirty
# (digits never reach the list: it reads words of letters only)
NUMBER_WORDS = frozenset({"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
                          "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen",
                          "nineteen", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
                          "hundred", "thousand", "million", "billion", "dozen"})
COLOUR_WORDS = frozenset({"red", "orange", "yellow", "green", "blue", "purple", "brown", "black", "white", "pink"})
# a 3D person in another skin tone ("woman-technologist-dark-skin"): the tone tells one person of a team from another,
# never what a thing is, so a one-word look-up or a casting menu never finds a person by it ("dark" found a technologist)
SKIN_TONE_SUFFIX = re.compile(r"-(?:light|medium-light|medium|medium-dark|dark)-skin$")
OBJECTS_DIR = config.PLAYBOOK_ROOT / "assets" / "objects-3d"  # 3D objects and `index.json` (names, keywords, credit)
PROP_DIR = config.PLAYBOOK_ROOT / "assets" / "props"          # the props' pictures and `credits.json`
ICON_PREFIX = "icon:"                                         # `icon:truck`: one of the icon library's outline icons
ICON_DIR = config.PLAYBOOK_ROOT / ".cache" / "icons"          # icons coloured for a page, one file per icon
ICON_COLOUR = "#f5a524"                                       # an amber that reads on the dark and the light looks
ICON_STROKE_WIDTH = "1.6"                                     # a little heavier than the library's 2 at 24 px, scaled up
# a thing the image model could not draw cut-out ready, shown as the library's icon of it: names the icon set files
# under other words
ICON_OTHER_NAMES = {"warning": "alert-triangle", "warning triangle": "alert-triangle", "warning sign": "alert-triangle",
                    "caution": "alert-triangle", "alert": "alert-triangle", "notification badge": "notification"}
log = logging.getLogger(__name__)

# What a person in a scene is instead of a drawn `person:` figure. The finding's `fix` and every worker instruction
# that names people say these same words.
PERSON_LOOKS = ("a 3D person picture (`object:<who> <tone> skin`, such as `object:woman office worker medium skin`), "
                "a `photo:` of a person, or a talking avatar face")


def _find_objects(node) -> list[dict]:
    """Every dict in a scene's data, from `node` down, that carries a `src`, at any depth."""

    if isinstance(node, dict):
        found = [node] if isinstance(node.get("src"), str) else []
        return found + [item for value in node.values() for item in _find_objects(value)]
    if isinstance(node, list):
        return [item for value in node for item in _find_objects(value)]

    return []


def _find_picture_fields(node) -> list[tuple[dict, str]]:
    """Every dict in a scene's data, from `node` down, with the name of its field that names a picture: its `src`, or its
    `photo` (a film shelf's portrait and each can's still)."""

    if isinstance(node, dict):
        found = [(node, key) for key in PICTURE_FIELD_NAMES if isinstance(node.get(key), str)]
        return found + [item for value in node.values() for item in _find_picture_fields(value)]
    if isinstance(node, list):
        return [item for value in node for item in _find_picture_fields(value)]

    return []


def _build_icon_file(name: str) -> Path:
    """Give me the icon drawn in ICON_COLOUR: the library draws in `currentColor`, which a page shows as black."""

    target = ICON_DIR / f"{name}.svg"
    if not target.is_file():
        svg = icon_library_service.build_icon_path(name).read_text(encoding="utf-8")
        svg = svg.replace("currentColor", ICON_COLOUR).replace('stroke-width="2"', f'stroke-width="{ICON_STROKE_WIDTH}"')
        ICON_DIR.mkdir(parents=True, exist_ok=True)
        target.write_text(svg, encoding="utf-8")

    return target


def _resolve_library_scenery(words: str,
                             credit_list: list[str]) -> str | None:
    """Give me the scenery library's photo that `words` names, with its credit, or None when it holds none."""

    index_path = SCENERY_DIR / "index.json"
    if not index_path.is_file():
        return None
    index = json.loads(index_path.read_text(encoding="utf-8"))
    found = _find_in_index(index, words)
    if found is None:
        return None
    entry = next(item for item in index["objects"] if item["file"] == found)
    _add_credit(entry.get("credit"), credit_list)

    return str(SCENERY_DIR / found)


def _resolve_photo(words: str,
                   report: ValidationReport,
                   credit_list: list[str],
                   is_cut_out: bool = True) -> str | None:
    # a sign-up or log-in screen is words the program draws; a photo search for one brings any phone or page
    if screen_look_service.is_form_screen_words(words):
        kind_prefix = PHOTO_PREFIX if is_cut_out else SCENERY_PREFIX
        report.add("SCREEN_PHOTO", f"`{kind_prefix}{words}` asks a photo search for a sign-up or log-in screen, which "
                                   f"finds any phone or web page",
                   fix=f"draw the form with your own words in the video's language, as in "
                       f"{screen_look_service.SIGNUP_SYNTAX} ({screen_look_service.describe_screen_limits('signup')})")
        return None
    # a background the scenery library holds is taken from it: the search is not asked
    if not is_cut_out:
        library_path = _resolve_library_scenery(words=words, credit_list=credit_list)
        if library_path is not None:
            return library_path
    try:
        # a background is a place: a photo of people there is tried last
        picture = image_search_service.find_picture(words, is_place=not is_cut_out)
    except image_search_service.PictureSearchError as failed:
        report.add("PICTURE_SEARCH_FAILED", str(failed),
                   fix="send the same answer again; the words are not the problem, the photo search did not answer")
        return None
    if picture is None:
        # a background's search keeps no art its words did not ask for, so its fix names the place another way
        fix = ("name the place another way: its best-known square, street or building with the town's name "
               "(`Old Town square Brno`), or the town alone"
               if not is_cut_out else
               "name the thing with fewer, plainer words (`camel`, `cargo ship`), or use an `icon:` instead")
        report.add("PICTURE_NOT_FOUND", f"no openly licensed photo could be fetched for `{words}`", fix=fix)
        return None
    credit = image_search_service.build_credit(picture)
    if credit not in credit_list:
        credit_list.append(credit)

    if not is_cut_out:
        return picture.path
    cutout = image_cutout_service.build_cutout(picture.path)
    # a cut-out the model could not make shows a framed rectangle (a framed factory photo among cut-out objects); with
    # the cut-out model installed that is the photo's fault, so the designer is told; without it, no words would help
    if cutout is None and image_cutout_service.is_available():
        report.add("CUTOUT_FAILED",
                   f"the photo found for `{PHOTO_PREFIX}{words}` could not be cut out of its background (its subject "
                   f"covers too little of the photo), so it would show as a framed rectangle",
                   # a building fills its photo and never cuts out: the Halloren factory, the university and the
                   # Leopoldina were all found right on Commons and all refused here
                   fix=f"a building or a place: show it as the scene's background, `{SCENERY_PREFIX}{words}`; a thing: "
                       f"name it with other plain words, or use `{OBJECT_PREFIX}` or an `icon:` instead")
        return None

    return cutout or picture.path


def _resolve_prop(name: str,
                  report: ValidationReport,
                  credit_list: list[str]) -> str | None:
    """Give me the prop's file, with its credit added when its licence asks for one."""

    path = PROP_DIR / f"{name}.png"
    if not path.is_file():
        known = sorted(prop.stem for prop in PROP_DIR.glob("*.png"))
        report.add("PROP_UNKNOWN", f"`{PROP_PREFIX}{name}` names no prop of the library",
                   fix=f"pick one of: {', '.join(known)}")
        return None
    credits = json.loads((PROP_DIR / "credits.json").read_text(encoding="utf-8"))
    entry = credits.get(path.name) if isinstance(credits, dict) else None
    credit = (entry or {}).get("credit") if isinstance(entry, dict) else None
    if credit and credit not in credit_list:
        credit_list.append(credit)

    return str(path)


def _add_credit(credit: str | None,
                credit_list: list[str]) -> None:
    if credit and credit not in credit_list:
        credit_list.append(credit)


def refuse_drawn_person(source: str,
                        report: ValidationReport) -> None:
    """Say, in `report`, that a `person:` figure is no picture the video draws, and what a person is instead."""

    report.add("PERSON_NOT_OFFERED", f"`{source}` is a drawn person figure, which no video draws",
               fix=f"show a person as {PERSON_LOOKS}; never a drawn `{PERSON_PREFIX}` figure")


def _find_own_words(entry: dict) -> tuple[set[str], set[str]]:
    """Give me the words of a library object's name and of its keywords, less a person's skin tone."""

    name_word_set = set(SKIN_TONE_SUFFIX.sub("", entry["name"]).split("-"))
    keyword_word_set = {word for keyword in entry["keywords"] if not keyword.endswith("skin tone")
                        for word in re.findall(r"[a-z]+", keyword.lower())}

    return name_word_set, keyword_word_set


def find_object_file(words: str) -> str | None:
    """Give me the 3D object library's file that best matches `words` (its name, then its keywords), or None when
    no object holds at least half of the words."""

    return _find_in_index(json.loads((OBJECTS_DIR / "index.json").read_text(encoding="utf-8")), words)


def build_object_menu(texts: list[str],
                      per_word: int = 3,
                      limit: int = 30) -> list[str]:
    """The library objects the words of `texts` find (by a name or keyword word), in the order the words come: the
    names a casting worker may give as `object:<name>`. A refused lab flask was redrawn by the image model as a jar
    while the 3D test tube sat in the library unnamed."""

    entries = [entry for library in (OBJECTS_DIR, MADE_OBJECTS_DIR) if (library / "index.json").is_file()
               for entry in json.loads((library / "index.json").read_text(encoding="utf-8"))["objects"]]
    word_list = list(dict.fromkeys(word_form_utils.make_singular(word)
                                   for word in re.findall(r"[a-z]{3,}", " ".join(texts).lower())
                                   if word not in MENU_SKIP_WORDS and word not in NUMBER_WORDS))
    menu: list[str] = []
    # three passes, so the things a scene's words name come before the things they only hint at: round 12's scene 8
    # listed 20 pictures hinted by "second", "green" and "email" and never reached its "timer", "checkmark" and
    # "calendar", which the library holds
    for word in word_list:
        other_name = OBJECT_OTHER_NAMES.get(word)
        if other_name and other_name.replace("-", " ") not in menu:
            menu.append(other_name.replace("-", " "))
    for word in word_list:
        found = [entry["name"] for entry in entries if word in _find_own_words(entry)[0]]
        menu.extend(name.replace("-", " ") for name in found[:per_word] if name.replace("-", " ") not in menu)
    for word in word_list:
        found = [entry["name"] for entry in entries if word in _find_own_words(entry)[1]]
        menu.extend(name.replace("-", " ") for name in found[:per_word] if name.replace("-", " ") not in menu)

    return menu[:limit]


def find_object_path(words: str) -> Path | None:
    """Give me the picture of a thing from the libraries: the 3D object set first, then the pictures made for the
    things it lacks (`objects-made/`, drawn once by the image model: a cocoa pod, a shipping container)."""

    for library in (OBJECTS_DIR, MADE_OBJECTS_DIR):
        index_path = library / "index.json"
        if index_path.is_file():
            found = _find_in_index(json.loads(index_path.read_text(encoding="utf-8")), words)
            if found:
                return library / found

    return None


def _find_in_index(index: dict,
                   words: str) -> str | None:
    """Give me the file of `index` whose object best matches `words`, or None when none holds half of them."""

    # every lookup first reads the names a library files under another word ("parcel" is the package)
    words = OBJECT_OTHER_NAMES.get(" ".join(re.findall(r"[a-z0-9]+", words.lower())), words)
    raw_words = [word for word in re.findall(r"[a-z0-9]+", words.lower()) if word]
    # an object named exactly so wins first ("cherries" is a file of its own), then a plural finds its singular:
    # "olives" found nothing while `olive.png` was there
    exact = next((entry["file"] for entry in index["objects"] if entry["name"] == "-".join(raw_words)), None)
    if exact:
        return exact
    wanted = [word_form_utils.make_singular(word) for word in raw_words]
    if not wanted:
        return None
    best, best_score = None, (0.0, 0)
    for entry in index["objects"]:
        if entry["name"] == "-".join(wanted):
            return entry["file"]
        name_list = entry["name"].split("-")
        # a colour in front of the name only describes the thing: "orange" found the orange book before the tangerine
        name_words = {word for word in name_list if word not in COLOUR_WORDS or word == name_list[-1]}
        colour_words = set(name_list) - name_words
        # a one-word name must be in the object's own name: a keyword names something related, and "sea" found the
        # seal by its keyword "sea lion", and a sailboat by "sea"
        if len(wanted) == 1 and wanted[0] not in name_words & _find_own_words(entry)[0]:
            continue
        keyword_words = {word for keyword in entry["keywords"] for word in re.findall(r"[a-z0-9]+", keyword.lower())}
        # a name of several words finds an object that holds all of them, or at least the thing it names (its last
        # word): `object:mountain bike` found the mountain, half of the words and the wrong half
        own_words = name_words | colour_words | keyword_words
        if len(wanted) > 1 and not set(wanted) <= own_words and wanted[-1] not in own_words:
            continue
        # a word in the object's own name counts more than one in its keywords: "chocolate" found fondue (its keyword)
        # before the chocolate bar, "rain" a rainbow; a shorter name wins a tie, and only a tie: the tangerine, found by
        # its keyword "orange" alone, scored just under half when the name's length was taken off the share itself
        share = sum(1.0 if word in name_words else NAME_KEYWORD_WEIGHT if word in keyword_words
                    else NAME_COLOUR_WEIGHT if word in colour_words else 0.0
                    for word in wanted) / len(wanted)
        # a part match of several words counts only when the object adds no word of its own: "ship" may stand for a
        # cargo ship, but "chocolate ball" found the rice ball (onigiri), a thing the words contradict
        if len(wanted) > 1 and share < 1.0 and name_words - set(wanted):
            continue
        score = (share, -len(entry["name"]))
        if score > best_score:
            best, best_score = entry["file"], score

    if best_score[0] >= 0.5:
        return best
    # a thing of several words the library lacks is the kind its last word names, when the library files that word
    # under another name: a "red square box" is a package, a "server alert" a bell
    if len(raw_words) > 1 and raw_words[-1] in OBJECT_OTHER_NAMES:
        return _find_in_index(index, OBJECT_OTHER_NAMES[raw_words[-1]])

    return None


def _find_icon_stand_in(word_list: list[str]) -> str | None:
    """Give me the name of the icon that shows the thing `word_list` names: the icon set's other name for it, else the
    first icon that shares a word with it; None when no icon does."""

    other = ICON_OTHER_NAMES.get(" ".join(word_list))
    if other and icon_library_service.is_icon_known(other):
        return other
    wanted = {word_form_utils.make_singular(word) for word in word_list}
    for name in icon_library_service.find_icons(" ".join(word_list))[:8]:
        if wanted & {word_form_utils.make_singular(word) for word in name.split("-")}:
            return name

    return None


def _resolve_made(words: str,
                  report: ValidationReport,
                  credit_list: list[str]) -> str | None:
    """Give me the cut-out an image model makes of `words`, with the model's credit."""

    word_list = re.findall(r"[a-z0-9]+", words.lower())
    if not 1 <= len(word_list) <= MAKE_MAX_WORDS:
        report.add("MAKE_WORDS", f"`{MAKE_PREFIX}{words}` names the thing in {len(word_list)} words",
                   fix=f"name the thing in 1 to {MAKE_MAX_WORDS} plain words (`salt shaker`, `container ship`)")
        return None
    # refused before any drawing: the made picture is cut out of a green screen, which keeps one thing and nothing
    # of a whole scene ("winding river valley" kept 0% and was refused only after the image model's minutes)
    if word_form_utils.make_singular(word_list[-1]) in SCENE_WORDS or word_list[-1] in SCENE_WORDS:
        report.add("MAKE_SCENE", f"`{MAKE_PREFIX}{words}` names a landscape or a whole scene, not one thing: a made "
                                 f"picture is cut out of its background, and a scene keeps nothing",
                   fix=f"show the place behind the objects as `{SCENERY_PREFIX}{words}` (a whole photo), or name one "
                       f"real thing in it as `{PHOTO_PREFIX}<words>`; `{MAKE_PREFIX}` suits one single thing "
                       f"(`salt shaker`, `container ship`)")
        return None
    # a library picture comes before a drawn one: `make:price tag` was drawn by the small model as a white disc and
    # refused, while the library held a price tag
    # only a picture whose name holds every word asked for: by half the words, `make:salt shaker` took a picture of salt
    found = find_object_path(words)
    if found is not None and set(word_list) <= set(found.stem.split("-")):
        return _resolve_object(words=words, report=report, credit_list=credit_list)
    try:
        made = image_generation_service.build_generated_cutout(words=" ".join(word_list))
    except PictureRefusedError as refused:
        # the picture critic, reading the whole video, found the picture does not belong: no stand-in, the designer
        # chooses another
        report.add("PICTURE_REFUSED", refused.detail, fix=refused.fix)
        return None
    except PictureNotMadeError as failed:
        # the small image model often paints its green screen into the thing itself; the scene is not blocked for it
        # when the icon library holds the thing, and an icon of it stands in
        stand_in = _find_icon_stand_in(word_list)
        if stand_in is None:
            report.add("PICTURE_NOT_MADE", failed.detail, fix=failed.fix)
            return None
        log.warning(f"      picture   the image model could not make `{words}` cut-out ready: the icon `{stand_in}` "
                    f"stands in")
        return str(_build_icon_file(stand_in))
    # a picture the image model drew carries no credit: its model's licence (Apache 2.0, OpenRAIL++) asks
    # nothing of the pictures it makes, and the owner asked for no "Picture made by ..." line

    return made.path


def _resolve_generated_scene(words: str,
                             report: ValidationReport) -> str | None:
    """Give me the whole picture of a place an image model draws for `words`, filling the screen behind the objects: for
    a place with no name of its own (a kitchen, a bank hall) that no photo search finds right (it brought a food court
    for a kitchen counter)."""

    word_list = re.findall(r"[a-z0-9]+", words.lower())
    if not word_list:
        report.add("SCENE_WORDS", f"`{SCENE_PREFIX}` names no place", fix=f"name the place: `{SCENE_PREFIX}kitchen counter`")
        return None
    # a map the image model draws has invented coasts and spells names wrong: pins for Ankara and İzmir stood in the Black
    # Sea of round 17's summary, and İzmir read "Inmir" on its map. Where places lie is the `map` template's job
    if "map" in word_list or "maps" in word_list:
        report.add("SCENE_MAP", f"`{SCENE_PREFIX}{words}` asks the image model to draw a map, whose coasts and names it "
                                f"invents",
                   fix="show where cities lie with the `map` template, which draws the real country; in a motion scene "
                       f"stand the things in a place that is not a map (`{SCENE_PREFIX}busy street`, "
                       f"`{SCENE_PREFIX}crowded station`) and name the cities by labels")
        return None
    try:
        made = image_generation_service.build_generated_scene(words=" ".join(word_list))
    except PictureRefusedError as refused:
        report.add("PICTURE_REFUSED", refused.detail, fix=refused.fix)
        return None
    except PictureNotMadeError as failed:
        report.add("PICTURE_NOT_MADE", failed.detail, fix=failed.fix)
        return None

    return made.path


def _resolve_object(words: str,
                    report: ValidationReport,
                    credit_list: list[str]) -> str | None:
    """Give me the 3D object picture that `words` names, with the set's credit; a thing the library does not hold is
    made by an image model instead."""

    found = find_object_path(words)
    if found is None:
        return _resolve_made(words=words, report=report, credit_list=credit_list)
    index = json.loads((found.parent / "index.json").read_text(encoding="utf-8"))
    # a picture of its own author (a photo cut out for the made library) carries its own credit; the rest share the set's
    entry = next((item for item in index["objects"] if item["file"] == found.name), {})
    _add_credit(entry.get("credit") or index.get("credit"), credit_list)

    return str(found)


def _resolve_sticker(words: str,
                     report: ValidationReport,
                     credit_list: list[str]) -> str | None:
    """Give me the moving sticker's Lottie file that `words` names (its name, then its keywords), with its credit."""

    index = json.loads((STICKERS_DIR / "index.json").read_text(encoding="utf-8"))
    wanted = re.findall(r"[a-z0-9]+", words.lower())
    best, best_score = None, 0.0
    for entry in index["stickers"]:
        name_words = set(entry["name"].split("-"))
        keyword_words = {word for keyword in entry["keywords"] for word in re.findall(r"[a-z0-9]+", keyword.lower())}
        score = (sum(1.0 if word in name_words else NAME_KEYWORD_WEIGHT if word in keyword_words else 0.0
                     for word in wanted) / max(1, len(wanted)) - len(entry["name"]) / 1000)
        if score > best_score:
            best, best_score = entry, score
    if best is None or best_score < 0.5:
        report.add("STICKER_NOT_FOUND", f"`{STICKER_PREFIX}{words}` matches no moving sticker of the library",
                   fix="name the reaction with one or two words (`laughing`, `frog`, `mind blown`), or use `object:`")
        return None
    _add_credit(index.get("credit"), credit_list)

    return str(STICKERS_DIR / best["lottie"])


def _resolve_resource(name: str,
                      resource_dir: Path | None,
                      report: ValidationReport) -> str | None:
    """Give me the run's copy of the owner's picture `name`, from the request folder's `resources/`; a name that is
    not one of those pictures is refused, its fix listing the ones there are."""

    known: list[str] = []
    if resource_dir is not None and resource_dir.is_dir():
        known = sorted(path.name for path in resource_dir.iterdir() if path.is_file())
    if name in known:
        return str(resource_dir / name)
    fix = (f"name one of the owner's pictures exactly: {', '.join(RESOURCE_PREFIX + item for item in known)}"
           if known else "this video has no pictures of the owner's: name the picture another way, such as `object:`")
    report.add("RESOURCE_UNKNOWN", f"`{RESOURCE_PREFIX}{name}` names no picture the owner gave for this video", fix=fix)

    return None


def _resolve_sample(name: str,
                    report: ValidationReport) -> str | None:
    """Give me the program's own sample file `name` (a tool's example recording); a name it does not ship is refused,
    its fix listing the ones it does."""

    known = sorted(path.name for path in SAMPLES_DIR.iterdir() if path.is_file()) if SAMPLES_DIR.is_dir() else []
    if name in known:
        return str(SAMPLES_DIR / name)
    report.add("SAMPLE_UNKNOWN", f"`{SAMPLE_PREFIX}{name}` names no sample the program ships; for your own recording, add it under "
                                 f"Picture, Add your own pictures and recordings, and choose A recording you added",
               fix=f"name one exactly: {', '.join(SAMPLE_PREFIX + item for item in known)}")

    return None


def _resolve_screen(words: str,
                    report: ValidationReport,
                    credit_list: list[str],
                    resource_dir: Path | None,
                    language: str) -> str | None:
    """Give me the screen the program draws for `words` (`ad {...}`, `shop {...}`, `chat {...}`, `receipt {...}`, or
    plain words for a shop page filled from the object library), its pictures' credits added, the words it prints
    itself ("TOTAL") in the video's `language`."""

    # 1. the screen's kind and words: given, or a shop page whose tiles are the library objects the words name
    if screen_look_service.is_kind_spec(words):
        spec = screen_look_service.read_screen_spec(words=words, report=report)
        if spec is None:
            return None
    else:
        sold_words = screen_look_service.find_plain_shop_words(words)
        tile_name_list = build_object_menu(texts=[" ".join(sold_words)], per_word=3) if sold_words else []
        if not tile_name_list:
            report.add("SCREEN_NO_TILES", f"`{SCREEN_PREFIX}{words}` names nothing the object library holds to put "
                                          f"on the shop page",
                       fix=f"give the page's words and pictures yourself: {screen_look_service.SCREEN_SYNTAX}")
            return None
        spec = screen_look_service.build_plain_shop_spec(words=words, tile_name_list=tile_name_list, language=language)

    # 2. each picture on it, from the libraries, with its credit
    picture_paths: dict[str, str] = {}
    for name in screen_look_service.list_picture_names(spec):
        path = resolve_look(source=name, report=report, credit_list=credit_list, resource_dir=resource_dir,
                            language=language)
        if path is None:
            return None
        picture_paths[name] = path

    return str(screen_look_service.draw_screen(spec=spec, picture_paths=picture_paths, language=language))


def is_picture_name(source: str) -> bool:
    """Say whether a `src` names a picture the program makes or the owner gave (`photo:`, `scenery:`, `prop:`,
    `icon:`, `person:`, `object:`, `sticker:`, `make:`, `resource:`, `screen:`, `sample:`), not a file."""

    return source.startswith((PHOTO_PREFIX, SCENERY_PREFIX, SCENE_PREFIX, PROP_PREFIX, ICON_PREFIX, PERSON_PREFIX,
                              OBJECT_PREFIX, STICKER_PREFIX, MAKE_PREFIX, RESOURCE_PREFIX, SCREEN_PREFIX, SAMPLE_PREFIX))


def resolve_look(source: str,
                 report: ValidationReport,
                 credit_list: list[str],
                 resource_dir: Path | None = None,
                 language: str = "en") -> str | None:
    """Give me the file one picture name stands for, its credit added to `credit_list`; None, with the finding in
    `report`, when it cannot be made, and `source` itself when it names no picture. `resource_dir` is the run's copy
    of the owner's pictures, None for a run with none; `language` the video's, for the words a drawn screen prints."""

    if source.startswith(RESOURCE_PREFIX):
        return _resolve_resource(name=source[len(RESOURCE_PREFIX):].strip(), resource_dir=resource_dir, report=report)
    if source.startswith(SAMPLE_PREFIX):
        return _resolve_sample(name=source[len(SAMPLE_PREFIX):].strip(), report=report)
    if source.startswith(SCREEN_PREFIX):
        return _resolve_screen(words=source[len(SCREEN_PREFIX):].strip(), report=report, credit_list=credit_list,
                               resource_dir=resource_dir, language=language)
    if source.startswith(PHOTO_PREFIX):
        return _resolve_photo(words=source[len(PHOTO_PREFIX):].strip(), report=report, credit_list=credit_list)
    if source.startswith(PROP_PREFIX):
        return _resolve_prop(name=source[len(PROP_PREFIX):].strip(), report=report, credit_list=credit_list)
    if source.startswith(PERSON_PREFIX):
        refuse_drawn_person(source=source, report=report)
        return None
    if source.startswith(OBJECT_PREFIX):
        return _resolve_object(words=source[len(OBJECT_PREFIX):].strip(), report=report, credit_list=credit_list)
    if source.startswith(STICKER_PREFIX):
        return _resolve_sticker(words=source[len(STICKER_PREFIX):].strip(), report=report, credit_list=credit_list)
    if source.startswith(MAKE_PREFIX):
        return _resolve_made(words=source[len(MAKE_PREFIX):].strip(), report=report, credit_list=credit_list)
    if source.startswith(SCENE_PREFIX):
        return _resolve_generated_scene(words=source[len(SCENE_PREFIX):].strip(), report=report)
    if source.startswith(SCENERY_PREFIX):
        return _resolve_photo(words=source[len(SCENERY_PREFIX):].strip(), report=report, credit_list=credit_list,
                              is_cut_out=False)
    if source.startswith(ICON_PREFIX):
        name = source[len(ICON_PREFIX):].strip()
        if not icon_library_service.is_icon_known(name):
            # a made-up name that shares a word with an icon (`document-text`, `document-check`) takes that icon: round 13's
            # scene was blocked for three such names, and a near icon is better than none
            # a person icon never stands in for a made-up name: no video draws a person as an icon
            close_list = [icon for icon in icon_library_service.find_icons(name, limit=16)
                          if not icon_library_service.is_person_icon(icon)]
            query_parts = set(re.findall(r"[a-z0-9]+", name.lower()))
            if close_list and query_parts & set(close_list[0].split("-")):
                log.warning("`%s%s` is no icon of the library; `%s` stands in", ICON_PREFIX, name, close_list[0])
                return str(_build_icon_file(close_list[0]))
            report.add("ICON_UNKNOWN", f"`{source}` names no icon of the library",
                       fix="draw the thing as its 3D picture (`object:<1 or 2 everyday words>`), a photo or a `make:` "
                           "drawing: the video draws no icons")
            return None
        return str(_build_icon_file(name))
    # a look with no known kind is a picture already made (a file on disk, or a data address); anything else was handed
    # back as a path and crashed later: casting's `""` for "no new look" was opened as a file
    if source.startswith("data:") or Path(source).is_file():
        return source
    report.add("LOOK_UNKNOWN", f"`{source}` is no picture: it names no kind (`object:`, `icon:`, `photo:` ...) and no "
                               "file", fix="write the look as one of the kinds the request lists, such as `object:laptop`")

    return None


def check_clip_places(scene_data: dict,
                      template: str,
                      report: ValidationReport) -> None:
    """Add to `report` every `resource:` recording named anywhere but a `motion` scene's `objects[].src`: a scenery,
    a prop, a thought's picture or another template would draw the file as a broken picture."""

    if template in web_template_contract_service.list_recording_templates():
        return
    allowed_id_set = {id(item) for item in scene_data.get("objects") or []} if template == "motion" else set()
    for item in _find_objects(scene_data):
        source = item["src"]
        if not (source.startswith(RESOURCE_PREFIX) and source.lower().endswith(CLIP_SUFFIX)):
            continue
        if id(item) not in allowed_id_set:
            report.add("CLIP_PLACE", f"`{source}` is a screen recording, and only a `motion` scene's object plays one "
                                     f"(here it stands in a `{template}` scene or as a scenery, a prop or a thought's picture)",
                       fix="use it as the `src` of an object of a `motion` scene, placed like a screenshot; draw "
                           "this place with a screenshot (`resource:<name>.png`) when the step has one")


def _attach_clip_facts(item: dict,
                       path: str,
                       report: ValidationReport) -> None:
    """Give the object that plays the recording at `path` its `clip` facts: the recording's length, and its size in
    bytes, which also changes the render's cache key when the file is replaced."""

    facts = media_probe_service.read_clip_facts(Path(path))
    if facts is None:
        report.add("CLIP_UNREADABLE", f"`{item['src']}` cannot be read as a video",
                   fix="name another recording of the owner's, or a screenshot of the step")
        return
    item["clip"] = {"seconds": facts["seconds"], "bytes": Path(path).stat().st_size}


def resolve_picture_sources(scene_data: dict,
                            report: ValidationReport,
                            resource_dir: Path | None = None,
                            language: str = "en") -> dict | None:
    """Give me the scene's data with every `photo:` and `icon:` source turned into a file, and the photos' credits in
    `credits`; None, with the findings in `report`, when one cannot be made. `resource_dir` is the run's copy of the
    owner's pictures, None for a run with none; `language` the video's, for the words a drawn screen prints."""

    resolved = copy.deepcopy(scene_data)
    credit_list: list[str] = []
    for item, field_name in _find_picture_fields(resolved):
        if not is_picture_name(item[field_name]):
            continue
        path = resolve_look(source=item[field_name], report=report, credit_list=credit_list, resource_dir=resource_dir,
                            language=language)
        if path is not None:
            is_clip = item[field_name].startswith(RESOURCE_PREFIX) and path.lower().endswith(CLIP_SUFFIX)
            if field_name == "src" and is_clip:
                _attach_clip_facts(item=item, path=path, report=report)
            item[field_name] = path
    if not report.ok:
        return None
    if credit_list:
        resolved["credits"] = credit_list

    return resolved
