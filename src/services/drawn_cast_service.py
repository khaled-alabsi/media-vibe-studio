"""The people a video draws: one written look for each, said in every prompt that draws them, so they stay the same person."""

from __future__ import annotations

CAST_SETTING = "drawn_cast_named"                             # a concept's design setting: every drawing names the people in it
CAST_KEY = "drawnCast"                                        # in a project: the look of each person its drawings show, by name
SEEN_KEY = "cast"                                             # in a drawn picture: who is in it, and which parts of their look are seen
LOOK_PARTS = ("age", "hair", "build", "clothes")
NOBODY_ANSWERS = ("no real person", "no person")              # how a maker passed over the question whether the person is right


def _find_look_fault(name: str,
                     member: dict) -> str:
    """Give me what the written look of the drawn person `name` lacks, in one sentence; empty when it lacks nothing."""

    look = member.get("look") or {}
    missing_part_list = [part for part in LOOK_PARTS if not str(look.get(part) or "").strip()]
    if missing_part_list:
        return (f"the look of {name!r} in `{CAST_KEY}` says nothing of {', '.join(missing_part_list)}: write it from the research note, "
                "in the words every prompt that draws them will use")
    if not str(member.get("source") or "").strip():
        return f"the look of {name!r} in `{CAST_KEY}` has no `source`: name the line of the research note that says how they look"

    return ""


def _list_picture_faults(picture: dict,
                         cast: dict[str, dict]) -> list[str]:
    """Give me why the people in the drawn picture `picture` may not be the ones of the story, one sentence each."""

    file_name = picture.get("file")
    if SEEN_KEY not in picture:
        return [f"the drawn picture {file_name!r} does not say who is in it: write `{SEEN_KEY}`, one entry for each person seen, a hand "
                "alone included, or [] when it shows nobody of the story"]
    review = picture.get("review") or {}
    prompt = " ".join([str(picture.get("prompt") or ""), *[str(text) for text in (review.get("prompt_passes") or [])[-1:]]])   # what was drawn
    person_answer = next((str(line.get("answer") or "") for line in review.get("self_check") or [] if line.get("question") == "person"), "")
    fault_list = []
    for seen in picture[SEEN_KEY]:
        name = str(seen.get("who") or "")
        look = (cast.get(name) or {}).get("look")
        if look is None:
            fault_list.append(f"the drawn picture {file_name!r} shows {name!r}, who has no look in `{CAST_KEY}`")
            continue
        part_list = seen.get("seen") or []
        if "age" not in part_list:
            fault_list.append(f"the drawn picture {file_name!r} shows {name!r} without their age in `seen`: a hand has an age too")
        compared = seen.get("critic_compared") or {}           # a picture drawn before the look was written: what a fresh critic saw of a part
        unsaid_list = [part for part in part_list
                       if str(look.get(part) or "").casefold() not in prompt.casefold() and not str(compared.get(part) or "").strip()]
        if unsaid_list:
            fault_list.append(f"the prompt of {file_name!r} does not say {name!r}'s {', '.join(unsaid_list)} in the words of `{CAST_KEY}`: "
                              "copy them into the prompt, so the person looks the same in every picture, or, for a picture drawn before the "
                              "look was written, give a fresh critic's words on these parts in `critic_compared`")
    if picture[SEEN_KEY] and person_answer.casefold().startswith(NOBODY_ANSWERS):
        fault_list.append(f"the maker of {file_name!r} answered the question `person` with {person_answer!r}, and the picture shows somebody of "
                          "the story: compare them with their written look, part by part")

    return fault_list


def list_refusals(project: dict,
                  drawn_picture_list: list[dict]) -> list[str]:
    """Give me why the people of the project's drawings may not look like themselves, or the same in each picture, one
    sentence each; empty when every drawing keeps to its people's written looks."""

    cast = project.get(CAST_KEY) or {}
    fault_list = [fault for name, member in cast.items() if (fault := _find_look_fault(name=name, member=member))]
    picture_count_dict: dict[str, int] = {}
    for picture in drawn_picture_list:
        fault_list += _list_picture_faults(picture=picture, cast=cast)
        for name in {str(seen.get("who") or "") for seen in picture.get(SEEN_KEY) or []}:
            picture_count_dict[name] = picture_count_dict.get(name, 0) + 1

    for name, count in picture_count_dict.items():
        side_by_side = (cast.get(name) or {}).get("side_by_side") or {}
        if name in cast and count > 1 and (side_by_side.get("same_person") is not True or not str(side_by_side.get("critic_saw") or "").strip()):
            fault_list.append(f"{name!r} is drawn in {count} pictures, and no fresh critic saw them side by side: write its words into "
                              f"`side_by_side` (`critic_saw`, `same_person`), and draw again each picture that shows somebody else")

    return [f"{fault} (picture-protocol.md, part 4)" for fault in fault_list]
