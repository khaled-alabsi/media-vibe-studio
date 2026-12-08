"""A request folder's names: its files, the sections of `request.md` in the order the workers run, the hint under each,
and which worker reads which section."""

from __future__ import annotations

REQUEST_FILE = "request.md"                                   # the owner's markdown, one section per worker
RESOURCES_DIR = "resources"                                   # the owner's pictures, beside `request.md`
RESOURCES_NOTE_FILE = "README.md"                             # the note `new-request` leaves in `resources/`
RUN_RESOURCES_DIR = "00_resources"                            # the run folder's copy of those pictures
PICTURE_SUFFIXES = (".png", ".jpg", ".jpeg", ".svg")          # the pictures a page can draw as they are
CLIP_SUFFIXES = (".mp4",)                                     # the screen recordings a `motion` object plays in its box
SOUND_SUFFIXES = (".m4a", ".mp3", ".wav", ".ogg")             # real voices a script line plays as its `recording`
RESOURCE_SUFFIXES = PICTURE_SUFFIXES + CLIP_SUFFIXES + SOUND_SUFFIXES  # every file of `resources/` a worker is told by name
DRAFT_RUN_NAME = ".draft-run"                                 # `new-request --draft`'s working run folder, removed after
CONTENT_FILE = "content.md"                                   # the book the video teaches; a run reads it as its document
CONTEXT_FILE = "context.md"                                   # the owner's context, which the author writes the book from
PROJECT_FILE = "project.json"                                 # a project made step by step: each step's state
BEFORE_DRAFT_STEM = "request.before-draft"                    # a `request.md` the draft replaced, kept under this name

# The keys `00_input.json` keeps each section under.
VIDEO = "video"
PLANNER = "planner"
SCRIPTWRITER = "scriptwriter"
DIRECTOR = "director"
SCENE_DESIGNER = "sceneDesigner"
NOTES = "notes"

# Each section's heading in `request.md`, in the order the workers run.
SECTION_HEADINGS = {VIDEO: "The video", PLANNER: "Planner", SCRIPTWRITER: "Scriptwriter", DIRECTOR: "Director",
                    SCENE_DESIGNER: "Scene designer", NOTES: "Notes"}
# The hint `new-request` writes under each heading, between `<!--` and `-->`, so it never reaches a worker.
SECTION_HINTS = {
    VIDEO: "What the video is about. Only the idea is needed; the length and the language here are used when the "
           "command line does not give them (the language is en, de or tr).",
    PLANNER: "The scenes in the order you want them, each with what it must show or teach. Leave it empty and the "
             "planner chooses the scenes.",
    SCRIPTWRITER: "The tone, words to use or to avoid, and characters who speak besides the narrator (a name, a "
                  "woman's or a man's voice).",
    DIRECTOR: "The look (dark, whiteboard, chalkboard, blueprint, neon or arcade), the cast and how each part looks. A picture of "
              "yours is named resource:<file name>.",
    SCENE_DESIGNER: "Scene by scene, what each picture shows; a heading such as ### Scene 1 per scene helps. A picture "
                    "of yours is named resource:<file name>, such as resource:logo.png.",
    NOTES: "Anything else. Every worker above reads it.",
}
# The labels of the video section's lines; text before the first label belongs to the idea.
IDEA_LABEL = "Idea"
AUDIENCE_LABEL = "Audience"
LENGTH_LABEL = "Length in seconds"
LANGUAGE_LABEL = "Language"
VIDEO_LABELS = (IDEA_LABEL, AUDIENCE_LABEL, LENGTH_LABEL, LANGUAGE_LABEL)

# The workers whose message carries the owner's words, with the sections each reads; every one also reads NOTES.
PLANNER_WORKER = "planner"
SCRIPTWRITER_WORKER = "scriptwriter"
DIRECTOR_WORKER = "director"
SCENE_DESIGNER_WORKER = "scene designer"
CREATIVE_WORKER = "creative"                                  # reads what the scriptwriter and the director read, and the files
WORKER_SECTIONS = {PLANNER_WORKER: (VIDEO, PLANNER), SCRIPTWRITER_WORKER: (SCRIPTWRITER,),
                   DIRECTOR_WORKER: (DIRECTOR,), SCENE_DESIGNER_WORKER: (SCENE_DESIGNER,),
                   CREATIVE_WORKER: (VIDEO, SCRIPTWRITER, DIRECTOR)}
RESOURCE_WORKERS = (DIRECTOR_WORKER, SCENE_DESIGNER_WORKER, CREATIVE_WORKER)  # the workers told the owner's pictures by name
SOUND_WORKERS = (SCRIPTWRITER_WORKER, CREATIVE_WORKER)        # the workers told the owner's sound files by name
