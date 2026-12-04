"""Every frame of a web template depends only on its time and a fixed seed: no page reads the clock or an unseeded random
source, and the one seeded random source is the kit's (`D2V.makeRandom`), so two renders of a scene draw the same frames."""

import re

from support import harness

import config

WEB_DIR = config.PLAYBOOK_ROOT / "renderer_web"
PAGE_FOLDER_NAMES = ("kit", "templates")                      # the page code every scene draws with
PAGE_SUFFIXES = {".html", ".js", ".mjs"}
KIT_FILE = WEB_DIR / "kit" / "page_kit.js"
FACE_KIT_FILE = WEB_DIR / "kit" / "hosts" / "face_kit.mjs"    # a standalone module with its own copy of the generator
UNSEEDED_SOURCE = re.compile(r"Math\.random\s*\(|Date\.now\s*\(|new\s+Date\b|performance\.now\s*\(|getRandomValues\s*\(")
GENERATOR_CONSTANT = re.compile(r"0x6d2b79f5", re.IGNORECASE)  # mulberry32's step: every copy of the generator holds it
BLOCK_COMMENT = re.compile(r"/\*.*?\*/|<!--.*?-->", re.DOTALL)
LINE_COMMENT = re.compile(r"(?<![:\"'])//[^\n]*")


def _list_page_files() -> list:
    return sorted(path for folder in PAGE_FOLDER_NAMES for path in (WEB_DIR / folder).rglob("*")
                  if path.is_file() and path.suffix in PAGE_SUFFIXES)


def _find_unseeded_sources(source: str) -> list[str]:
    """Give me every call in `source` that reads the clock or an unseeded random source, comments left out."""

    code = LINE_COMMENT.sub("", BLOCK_COMMENT.sub("", source))

    return UNSEEDED_SOURCE.findall(code)


def test_no_page_reads_the_clock_or_an_unseeded_random_source():
    harness.check("a call in code is found", _find_unseeded_sources("const x = Math.random() * 3;") == ["Math.random("])
    harness.check("a word in a comment is not", _find_unseeded_sources("// never Math.random() here\n/* Date.now() */") == [])
    page_file_list = _list_page_files()
    harness.check("the scan reads the kit and the templates", len(page_file_list) > 60, str(len(page_file_list)))
    found = {str(path.relative_to(WEB_DIR)): _find_unseeded_sources(path.read_text(encoding="utf-8"))
             for path in page_file_list}
    found = {name: calls for name, calls in found.items() if calls}
    harness.check("no kit file and no template reads the clock or an unseeded random source", found == {}, str(found))


def test_the_kit_holds_the_one_seeded_random_source_and_the_pages_that_need_one_use_it():
    kit_source = KIT_FILE.read_text(encoding="utf-8")
    harness.check("the kit gives every page a seeded random source and a seed from words",
                  "makeRandom," in kit_source and "hashText," in kit_source)
    own_copy_list = [str(path.relative_to(WEB_DIR)) for path in _list_page_files()
                     if GENERATOR_CONSTANT.search(path.read_text(encoding="utf-8")) and path not in (KIT_FILE, FACE_KIT_FILE)]
    harness.check("no template keeps its own copy of the generator", own_copy_list == [], str(own_copy_list))
    hosts_source = (WEB_DIR / "templates" / "hosts.html").read_text(encoding="utf-8")
    harness.check("the hosts page draws its stars and skyline from the kit's source",
                  hosts_source.count("D2V.makeRandom(") == 3, str(hosts_source.count("D2V.makeRandom(")))
    chalkboard_source = (WEB_DIR / "templates" / "chalkboard.html").read_text(encoding="utf-8")
    harness.check("the chalkboard seeds its board, its dust and its pen from the kit's source",
                  "kit.makeRandom" in chalkboard_source and "kit.hashText(" in chalkboard_source)
