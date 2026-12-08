"""Phase 2: the messages of the scriptwriter's one call: every outline scene with its word budget."""

from __future__ import annotations

import json

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate

from models import output_kind
from models import request_sections
from models.attempt_request import AttemptRequest
from models.narration_pace import NarrationPaceSettings
from prompts import creative_messages
from prompts import outline_messages
from prompts import owner_request_messages
from prompts import retry_messages
from prompts import system_prompt_builder
from services import presenter_service
from validators import script_validator

PHASE = "script"                                              # the `context_map.json` key of the scriptwriter's instruction

SCRIPT_HUMAN_MESSAGE = PromptTemplate.from_template("""\
Write the {text_name} of the {product} "{title}" for {audience}, in {language}.
{pace_line}{animation_count_line}an animation is one or two sentences of at most {max_animation_words} words; a cue is at most \
{max_cue_words} words.

{scenes}
{introduction}{faces}{document}{owner}{revision}
{previous_findings}""")
# the one revision round: the creative worker's ideas for the content and structure of a script that was accepted
REVISION_HEADING = "THE ACCEPTED SCRIPT AND THE CREATIVE WORKER'S IDEAS FOR IT"
REVISION_MESSAGE = PromptTemplate.from_template("""
{heading}
You wrote the script below and it was accepted: its code checks and the fact critic passed it. A creative worker read it \
and proposes the ideas after it. Write the whole script again: use each idea or leave it, your choice, and keep every \
other animation as it is. An idea changes only the animations it is about. The same checks apply to the new script, so it \
keeps every scene, every character and the word budgets above, and it adds no fact that the idea's source line does not \
hold.

The accepted script, as you wrote it:
{script}

The ideas:
{ideas}
""")
# the faces a character may be shown by in a narrated video: it talks on screen in its own clip while it speaks
CHARACTER_FACES = ("\nA character who speaks on screen may be given one of these faces as its `face`: the face talks in "
                   "a round frame of its own while the character speaks, and speaks in the face's own voice or, "
                   "when the character talks another language, in a voice of the face's sex. Give the face whose "
                   "sex, age and look fit the character; the `voice` you give the character is that face's sex. "
                   "Leave `face` empty for a character who is only heard.\n{face_lines}\n"
                   "{presenter_line}")
PRESENTER_FACE_LINE = ("The presenter's face `{presenter}` belongs to the narrator: never give it to a character.\n")
# How many animations a scene has: a hard count only where the check counts them (an image), a guide everywhere else, since
# a style can need more (a lesson's word takes nine: the word, three examples in two animations each, a sum-up).
ANIMATION_COUNT_LINES = {output_kind.IMAGE: "Each scene has 1 to {max_animations} animations; "}
GUIDE_ANIMATION_COUNT_LINE = ("Each scene usually has 1 to {max_animations} animations, more when the style or the owner's "
                              "instructions ask for them; ")
# What the animations' text is and what it is the text of, named by the run's kind.
TEXT_NAMES = {output_kind.VIDEO: ("narration", "video"), output_kind.SILENT: ("captions", "video"),
              output_kind.ANIMATION: ("animations", "animation"), output_kind.IMAGE: ("animations", "picture")}
# Why each scene's budget sets its length, for the kinds whose animations last as long as their text takes.
PACE_LINES = {output_kind.VIDEO: "The voice speaks at a fixed pace, so each scene's word budget below sets its length; "
                                 "keep close to it.\n",
              output_kind.SILENT: "The captions are read at a fixed pace, so each scene's word budget below sets its "
                                  "length; keep close to it.\n"}
# the same, for a length that is only a wish (`--about-duration`): the budget is a guide and nothing refuses a script
SOFT_PACE_LINES = {output_kind.VIDEO: "The voice speaks at a fixed pace, so each scene's word budget below is about "
                                      "how long it runs; a guide, never exact.\n",
                   output_kind.SILENT: "The captions are read at a fixed pace, so each scene's word budget below is "
                                       "about how long it runs; a guide, never exact.\n"}

# An animation's or a picture's text is read by the designer only: without this line the worker wrote spoken narration
# ("When you ask for a reset link, ...") and the fact check refused its loose claims.
STORYBOARD_LINES = {output_kind.ANIMATION: "Nobody speaks and nobody reads these animations: write a storyboard. Each animation's "
                                           "text is one step saying what moves from where to where, in the present "
                                           "tense, and never talks to the viewer.\n",
                    output_kind.IMAGE: "Nobody speaks and nobody reads these animations: write a storyboard. Each animation's "
                                       "text says what the picture shows, in the present tense, and never talks to the "
                                       "viewer.\n"}

__all__ = ["build_script_messages", "PHASE", "REVISION_HEADING"]


def _render_scenes(items: list[dict],
                   pace: NarrationPaceSettings,
                   kind: str) -> str:
    blocks = []
    for item in items:
        budget = script_validator.calculate_word_budget(float(item["targetSeconds"]), pace)
        chars = script_validator.calculate_char_budget(float(item["targetSeconds"]), pace)
        # an animation's or an image's animations are timed by its length, so their text has no budget
        length = f", about {budget} words, {chars} characters" if kind in PACE_LINES else ""
        # named "Key terms", the list read as terms to mark with the echo voice, one a scene, against the rule that
        # the echo is for the video's one frightening term
        terms = (f" Terms this scene names and explains, in the normal voice: {', '.join(item['keyTerms'])}."
                 if item.get("keyTerms") else "")
        refs = f" Draws on {', '.join(item['sourceRefs'])}." if item.get("sourceRefs") else ""
        blocks.append(f"- {item['slug']} \"{item['title']}\" ({item['role']}, {item['kind']}{length}): "
                      f"{item['goal']}{terms}{refs}")

    return "Scenes, in order:\n" + "\n".join(blocks)


def _render_introduction(outline: dict) -> str:
    """The planner's introduction plan, for the intro scene's first three animations; nothing when there is none."""

    plan = outline.get("introduction")
    intro_slug = next((item["slug"] for item in outline["items"] if item.get("role") == "intro"), None)
    if not plan or intro_slug is None:
        return ""

    stops = [stop["label"] for stop in (outline.get("agenda") or {}).get("stops") or []]

    return (f"\nThe introduction the planner planned, for {intro_slug}: say each part as its own animation, in this order, "
            f"in your own spoken words.\n- The question to the viewer: {plan['question']}\n"
            f"- The everyday situation: {plan['situation']}\n"
            f"- The field and the thing, named: {plan.get('topic') or ''}\n"
            f"- What this video will show: {plan['promise']}\n"
            + ("- What the viewer will be able to do at the end, as its own fifth animation, one short spoken sentence that "
               "never names the stops: the agenda scene right after it names them\n"
               if stops else ""))


def _render_agenda(outline: dict) -> str:
    """The planner's agenda, for the agenda scene's words; nothing when there is none."""

    agenda = outline.get("agenda")
    agenda_slug = next((item["slug"] for item in outline["items"] if item.get("role") == "agenda"), None)
    if not agenda or agenda_slug is None:
        return ""
    stop_lines = [f"- Stop {position}: {stop['label']} ({', '.join(stop['scenes'])})"
                  for position, stop in enumerate(agenda["stops"], start=1)]

    return (f"\nThe agenda the planner planned, for {agenda_slug}: one animation per stop, in this order, each with the mood "
            f"`excited`, naming the stop and adding a few words on what the viewer gets there.\n"
            + "\n".join(stop_lines) + "\n")


def _render_character_faces(run_input: dict,
                            outline: dict) -> str:
    """The faces a character may be given, each with its line and its sex, and which face is the presenter's own;
    nothing for a video that no voice speaks over a picture (a silent video, an animation, an image)."""

    if run_input["outputKind"] != output_kind.VIDEO:
        return ""
    presenter = presenter_service.choose_video_face(run_input=run_input, outline=outline, direction={})
    face_lines = "\n".join(f"  - {name}: {fits}"
                           for name, fits in presenter_service.list_character_face_menu(excluded_face=presenter))
    presenter_line = PRESENTER_FACE_LINE.format(presenter=presenter) if presenter else ""

    return CHARACTER_FACES.format(face_lines=face_lines, presenter_line=presenter_line)


def _render_revision(request: AttemptRequest) -> str:
    """The accepted script and the creative worker's ideas for it, in a request that asks for the one revision; nothing in any
    other request."""

    revision = request.inputs.get("revision")
    if not revision:
        return ""
    script_text = json.dumps(revision["script"], ensure_ascii=False, separators=(",", ":"))

    return REVISION_MESSAGE.format(heading=REVISION_HEADING, script=script_text,
                                   ideas=creative_messages.render_proposals(revision["proposals"]))


def build_script_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of the scriptwriter's call."""

    run_input = request.inputs["run_input"]
    outline = request.inputs["outline"]
    pace = NarrationPaceSettings(**request.inputs["pace"])
    kind = run_input["outputKind"]
    text_name, product = TEXT_NAMES[kind]
    pace_lines = PACE_LINES if run_input.get("isDurationHard") else SOFT_PACE_LINES
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE, item={"outputKind": kind})
    document = outline_messages.render_document(run_input)
    animation_count_template = ANIMATION_COUNT_LINES.get(kind, GUIDE_ANIMATION_COUNT_LINE)
    animation_count_line = animation_count_template.format(max_animations=script_validator.find_max_animations(kind))
    owner_text = owner_request_messages.render_owner_instructions(owner_request=run_input.get("request"),
                                                                  worker=request_sections.SCRIPTWRITER_WORKER)
    human_text = SCRIPT_HUMAN_MESSAGE.format(text_name=text_name, product=product, title=outline["title"],
                                             audience=outline.get("audience", "newcomers"),
                                             language=outline_messages.LANGUAGE_NAMES[run_input["language"]],
                                             pace_line=pace_lines.get(kind) or STORYBOARD_LINES.get(kind, ""),
                                             animation_count_line=animation_count_line,
                                             max_animation_words=script_validator.MAX_ANIMATION_WORDS,
                                             max_cue_words=script_validator.MAX_CUE_WORDS,
                                             scenes=_render_scenes(outline["items"], pace, kind),
                                             introduction=_render_introduction(outline) + _render_agenda(outline),
                                             faces=_render_character_faces(run_input=run_input, outline=outline),
                                             document=document,
                                             owner=owner_text,
                                             revision=_render_revision(request),
                                             previous_findings=retry_messages.render_previous_findings(request))

    return [SystemMessage(content=system_text), HumanMessage(content=human_text)]
