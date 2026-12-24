"""What the director returns: the cast every scene draws, and for each scene its template and one shot per animation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from schemas.outline_record import VisualKind
from schemas.visual_spec import NodeStyle

CastShape = Literal["box", "round", "cylinder", "circle", "diamond"]  # the diagram shapes the parser draws
ScreenFilter = Literal["", "old_screen", "off"]                        # what is laid over a scene's picture
SoundSet = Literal["", "standard", "none", "arcade", "game", "fight"]  # the sets of sound_effect_service.SOUND_SETS, or "" for the standard one


class CastMember(BaseModel):
    """One thing the video draws, with the one name, colour and shape it keeps in every scene."""

    id: str = Field(description="letters, digits and `_`, starting with a letter; every scene uses it as the part's id")
    label: str = Field(description="the name shown on screen, the narration's word for it, at most 28 characters")
    style: NodeStyle = Field(description="its colour, the same in every scene")
    shape: CastShape = Field(description="its shape in a diagram: box, round, cylinder (storage), circle, diamond")
    stands_for: str = Field(description="what it is, in a few words")
    icon: str = Field(default="", description="always \"\": the video draws no icons")


class Shot(BaseModel):
    """What the viewer sees at the end of one animation, and what happens during it."""

    animation: int = Field(description="the animation number, from 1, as numbered in the request")
    on_screen: list[str] = Field(default_factory=list,
                                 description="cast ids visible when the animation ends; empty for title, bullets, "
                                             "equation and plot scenes")
    action: str = Field(description="what changes during the animation, at most 15 words")
    layout: Literal["small", "full", "swipe-left", "swipe-right", "swipe-up", "swipe-down", "split", "half"] = Field(
        default="small",
        description="always `small`: the face stays in its round window (the owner allows no big face); any other "
                    "value is drawn as `small`")
    partner: str = Field(default="", description="for `split` only: the other face on the screen, `narrator` or a "
                                                 "character's id; \"\" for every other layout")


class SceneDirection(BaseModel):
    id: str = Field(description="the scene id from the outline, unchanged")
    template: VisualKind = Field(description="the template that draws this scene")
    shots: list[Shot]
    screen_filter: ScreenFilter = Field(default="", description="`old_screen` draws this scene on an old tube "
                                                                "television, `off` keeps it plain, \"\" follows the "
                                                                "video's own `screen_filter`")
    music_in_pauses: Literal["same", "up"] = Field(default="same",
                                                   description="`up` raises the music where nobody speaks in this "
                                                               "scene (before its first word, between its sentences, "
                                                               "after its last word) and lowers it again before the "
                                                               "next word; `same` keeps it at its level under the voice")


class DirectionRecord(BaseModel):
    """The director's whole answer: the video's look, the cast, then one entry per outline scene, in outline order."""

    style: Literal["dark", "black", "whiteboard", "chalkboard", "blueprint", "neon", "arcade"] = Field(
        default="dark", description="the look of the whole video: `dark` (navy, bright lines), `black` (a film's black "
                                    "with no blue, white lines, old gold: for a video told in photos and film, such as "
                                    "a person's life, so cards and screens match its film reel), `whiteboard` (cream "
                                    "paper, marker lines), `chalkboard` (green slate, chalk lines), `blueprint` "
                                    "(deep blue grid paper, white lines), `neon` (near-black blue, cyan and magenta "
                                    "lines, a retro arcade) or `arcade` (a light candy arcade for a video about "
                                    "games: pale page, violet, pixel titles)")
    sound_set: SoundSet = Field(default="", description="the set of sound effects laid on what moves: `standard` (soft "
                                                        "dings and pin drops), `none` (no sound effect), `arcade` (retro bleeps) or `game` (the "
                                                        "bleeps, a level-up fanfare for a good result, a falling drop "
                                                        "for a bad one) or `fight` (the bleeps, a ring bell opening each "
                                                        "scene, a cymbal crash for a won round, a slam for a lost one); "
                                                        "`` keeps the standard set")
    screen_filter: ScreenFilter = Field(default="", description="`old_screen` draws every scene on an old tube "
                                                                "television (scanlines, colour bleed, a fine grille, "
                                                                "darker corners); `` draws them as they are")
    music: str = Field(default="", description="the id of the one music track laid under the narration, from the music "
                                               "list in the instruction, or \"\" for none")
    cast: list[CastMember]
    scenes: list[SceneDirection]
