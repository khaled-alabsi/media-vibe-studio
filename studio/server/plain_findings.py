"""A checker's findings as the Studio shows them. The checker writes for whoever sets the program up: it names settings
keys, the settings file and full folder paths. The person making a video reads what is missing and what to do instead."""

import re

# a folder path, Windows' or POSIX, cut to its file's name; a web address ("http://host/v1") is left as it is
FOLDER_PATH = re.compile(r"(?<![\w:/\\.])(?:[A-Za-z]:)?[\\/](?:[^\\/\s'\"`:]+[\\/])+([^\\/\s'\"`:]+)")
WORDS_ASKED_FOR = re.compile(r"`([^`]+)`")


# a tool that works only in part without a model server: its server's kind, and what the tool list says without one
TOOL_SERVERS = {"svg_drawing": ("svg_drawing", "A new picture needs a drawing server, which is not set up on this "
                                               "computer. Only the example's drawing works here.")}


def add_server_notices(template_list: list[dict]) -> list[dict]:
    """Give me the tool list with a `notice` on each tool whose model server is not set up on this computer, so the
    person reads it before choosing the tool."""

    from services import model_endpoint_client  # noqa: PLC0415  the program's source is on the path by the time this runs

    marked_list = []
    for entry in template_list:
        kind, notice = TOOL_SERVERS.get(entry["name"], ("", ""))
        marked_list.append({**entry, "notice": notice} if kind and not model_endpoint_client.find_endpoints(kind=kind)
                           else entry)

    return marked_list


def say_for_the_studio(finding_list: list[dict]) -> list[dict]:
    """Give me the findings with each one's sentence and fix in the words of a person who uses the Studio."""

    return [_say_one(finding) for finding in finding_list]


def _say_one(finding: dict) -> dict:
    detail = str(finding.get("detail", ""))
    if "no server is set for drawings" in detail:
        return {**finding,
                "detail": "This picture cannot be redrawn here: no drawing server is set up on this computer.",
                "fix": "Use the example's drawing (t-rex, from the library), or show the picture with another tool."}
    if finding.get("code") == "DRAWING_PICTURE_UNKNOWN":
        return {**finding,
                "detail": "The picture to redraw is not chosen yet.",
                "fix": "Choose one from the library, or upload one of your own."}
    if "no image model server is named" in detail:
        asked = WORDS_ASKED_FOR.search(detail)
        words = f' "{asked.group(1)}"' if asked else ""
        return {**finding,
                "detail": f"A picture cannot be made from the words{words}: no picture server is set up on this computer.",
                "fix": "Choose a picture from the library or a photo, or leave the thing as its name alone."}

    return {**finding, "detail": FOLDER_PATH.sub(r"\1", detail)}
