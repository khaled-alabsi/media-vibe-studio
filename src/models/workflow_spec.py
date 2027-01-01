"""A step of the packet (`agent-context/steps/<step>/step.json`), the changes a playbook, a style or a type makes to its
parent's workflow (`<name>.workflow.json` beside its `.md`), and the compiled workflow of one video."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator
from pydantic.alias_generators import to_camel

RUNNERS = ("program", "worker", "tools")                     # who runs a step: code, a model (the agent in skill mode), a model with tools
LEVELS = ("base", "playbook", "style", "type")               # the levels a workflow is built from, parent first


class _WorkflowFile(BaseModel):
    """The shape every workflow file has: camelCase keys, and a misspelled key is an error."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class StepSpec(_WorkflowFile):
    """One step of the packet: what it does, who runs it, what it may use, what it reads and writes, its settings."""

    id: str = ""                                              # the step's folder name, filled in when it is read
    short: str = ""                                           # a few words a person reads in the list of all steps
    does: str                                                 # one line a person reads
    runner: str                                               # one of RUNNERS
    node: str = ""                                            # the program's graph node that runs it; "" while no node does
    workers: list[str] = Field(default_factory=list)          # the `context_map.json` entries the step asks
    tools: list[str] = Field(default_factory=list)            # the tools its worker may use
    reads: list[str] = Field(default_factory=list)            # the run files it takes
    writes: list[str] = Field(default_factory=list)           # the run files it gives
    parts: list[str] = Field(default_factory=list)            # the headings of its part in a playbook, style or type file
    settings: dict[str, Any] = Field(default_factory=dict)    # its settings with their defaults

    @model_validator(mode="after")
    def _check_runner(self) -> "StepSpec":
        if self.runner not in RUNNERS:
            raise ValueError(f"runner {self.runner!r} is not one of {', '.join(RUNNERS)}")

        return self


class BaseWorkflowSpec(_WorkflowFile):
    """The workflow every video starts from: the shared steps in order, the files a run starts with, the known tools."""

    first: str = ""                                           # the owner's sentence on top of every step's instructions
    steps: list[str]
    inputs: list[str]                                         # what a run is given before its first step (the request)
    tools: list[str]                                          # every tool a step may name
    settings: dict[str, dict[str, Any]] = Field(default_factory=dict)


class WorkflowChangeSpec(_WorkflowFile):
    """One change to the parent's list of steps: add, remove, replace or move one step."""

    add: str = ""
    remove: str = ""
    replace: str = ""
    move: str = ""
    with_step: str = Field(default="", alias="with")          # the step that takes a replaced step's place
    before: str = ""
    after: str = ""

    @model_validator(mode="after")
    def _check_one_verb(self) -> "WorkflowChangeSpec":
        verb_list = [verb for verb in ("add", "remove", "replace", "move") if getattr(self, verb)]
        if len(verb_list) != 1:
            raise ValueError("a change names exactly one of add, remove, replace, move")
        if self.before and self.after:
            raise ValueError("a change names before or after, not both")
        if (self.before or self.after) and verb_list[0] not in ("add", "move"):
            raise ValueError("before and after go only with add and move")
        if bool(self.with_step) != (verb_list[0] == "replace"):
            raise ValueError("with goes with replace, and replace needs with")

        return self

    @property
    def verb(self) -> str:
        return next(verb for verb in ("add", "remove", "replace", "move") if getattr(self, verb))

    @property
    def step(self) -> str:
        return getattr(self, self.verb)


class LevelWorkflowSpec(_WorkflowFile):
    """What a playbook, a style or a type changes in its parent's workflow; its parent comes from its `.md` file."""

    steps: list[WorkflowChangeSpec] = Field(default_factory=list)
    settings: dict[str, dict[str, Any]] = Field(default_factory=dict)
    reads: dict[str, list[str]] = Field(default_factory=dict)  # run files this level adds to a step's own reads, by step


class InstructionPartSpec(_WorkflowFile):
    """A part of a level's `.md` file given to a step: where it comes from and its text."""

    source: str                                               # the file, relative to `agent-context/`
    heading: str                                              # "" for the text before the first heading
    text: str


class CompiledStepSpec(_WorkflowFile):
    """One step of a video's workflow, with everything it is given."""

    first: str = ""                                           # read before anything else of the step (the base workflow's `first`)
    map: list[str] = Field(default_factory=list)              # every step of the workflow with its short line, this one marked
    id: str
    short: str = ""
    does: str
    runner: str
    node: str
    workers: list[str]
    tools: list[str]
    reads: list[str]
    writes: list[str]
    settings: dict[str, Any]
    shared: list[InstructionPartSpec]                             # every level's shared parts, parent first
    parts: list[InstructionPartSpec]                              # every level's part for this step, parent first


class CompiledWorkflowSpec(_WorkflowFile):
    """The workflow of one video: the levels it was built from, its steps in order and the settings every step shares."""

    playbook: str
    style: str
    video_type: str
    levels: list[str]                                         # the files read, parent first
    steps: list[CompiledStepSpec]
    design: dict[str, Any]                                    # the settings of the look every step shares (colours, voice, music)
