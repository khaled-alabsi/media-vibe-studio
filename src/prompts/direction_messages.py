"""The director's one call: every scene with its suggested template and its spoken animations, words, cues and lengths."""

from __future__ import annotations

from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.prompts import PromptTemplate

from models import output_kind
from models import request_sections
from models.attempt_request import AttemptRequest
from prompts import creative_messages
from prompts import owner_request_messages
from prompts import retry_messages
from prompts import system_prompt_builder

PHASE = "direct"                                              # the `context_map.json` key of the director's instruction

DIRECTION_HUMAN_MESSAGE = PromptTemplate.from_template("""\
Plan the pictures of the video "{title}" for {audience}.
Allowed templates: {allowed}.

Characters who talk besides the narrator (each needs a cast entry and one look, except one shown by a talking face: its face is its look, laid over every scene it speaks in, so it gets no cast entry and is never drawn in a picture): {characters}

Scenes, in order, each with its animations {animations_as}:
{scenes}
{ideas}{owner}{previous_findings}""")
# the creative worker's design and position ideas; the block is empty when there are none
IDEAS_HEADING = "IDEAS FROM THE CREATIVE WORKER FOR THE DESIGN AND THE POSITIONS"
IDEAS_MESSAGE = PromptTemplate.from_template("""
{heading}
A creative worker read the script and proposes the ideas below for the pictures and for where things sit on the frame. \
Decide each one: use each one or leave it. An idea you leave out needs no reason. An idea you use stays inside your own \
choices: a template from the allowed list, a place on the frame, one look per character.
{ideas}
""")
NO_CHARACTERS = "none; only the narrator speaks"               # the script named no characters
SPOKEN_ANIMATIONS = "as spoken"                                    # a narrated video's animations are timed by the voice
TIMED_ANIMATIONS = "and how long each lasts; nothing is spoken"    # every other kind's animations are timed by a rule
__all__ = ["build_direction_messages", "PHASE", "IDEAS_HEADING"]


def _render_scene(item: dict,
                  scene_timing: dict) -> str:
    # a character's line names its speaker, so the director knows who must be on screen to say it
    animations = [f"  animation {animation['index']} ({animation['seconds']:.1f} s)"
             f"{'' if animation.get('speaker', 'narrator') == 'narrator' else ', said by ' + animation['speaker']}: "
             f"\"{animation['text']}\"\n      cue: {animation['cue']}"
             for animation in scene_timing["animations"]]
    heading = (f"- {item['slug']} \"{item['title']}\" ({item['role']}; suggested template: {item['kind']})\n"
               f"  Goal: {item['goal']}")

    return "\n".join([heading, *animations])


def _render_ideas(proposal_list: list[dict]) -> str:
    """The block of the creative worker's ideas for the director, or nothing when there are none."""

    if not proposal_list:
        return ""

    return IDEAS_MESSAGE.format(heading=IDEAS_HEADING, ideas=creative_messages.render_proposals(proposal_list))


def build_direction_messages(request: AttemptRequest) -> list[BaseMessage]:
    """The system message and the human message of the director's call."""

    outline = request.inputs["outline"]
    timing_dict = {scene["slug"]: scene for scene in request.inputs["timing"]["scenes"]}
    scene_blocks = [_render_scene(item, timing_dict[item["slug"]]) for item in outline["items"]]
    animations_as = SPOKEN_ANIMATIONS if request.inputs["output_kind"] in output_kind.VOICED_KINDS else TIMED_ANIMATIONS
    # the director is given the catalogue's entries of the templates the planner chose for its scenes, and the index of all
    suggested_template_list = [item["kind"] for item in outline["items"]]
    system_text = system_prompt_builder.build_system_prompt(phase=PHASE,
                                                            item={"outputKind": request.inputs["output_kind"],
                                                                  "templates": suggested_template_list})
    owner_text = owner_request_messages.render_owner_instructions(owner_request=request.inputs.get("owner_request"),
                                                                  worker=request_sections.DIRECTOR_WORKER)
    human_text = DIRECTION_HUMAN_MESSAGE.format(title=outline["title"], audience=outline.get("audience", "newcomers"),
                                                allowed=", ".join(request.inputs["allowed"]),
                                                animations_as=animations_as,
                                                characters=", ".join(f"{character['id']} ({character['name']}, "
                                                                     f"{character['voice']}"
                                                                     + (f", speaks {character['language']}"
                                                                        if character.get("language") else "")
                                                                     + (f", shown by the talking face "
                                                                        f"{character['face']}"
                                                                        if character.get("face") else "")
                                                                     + ")"
                                                                     for character in request.inputs.get("characters")
                                                                     or []) or NO_CHARACTERS,
                                                scenes="\n".join(scene_blocks),
                                                ideas=_render_ideas(request.inputs.get("ideas") or []),
                                                owner=owner_text,
                                                previous_findings=retry_messages.render_previous_findings(request))

    return [SystemMessage(content=system_text), HumanMessage(content=human_text)]
