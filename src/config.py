# <!-- sync: seed/config v7 -->
"""Settings, and the vocabularies that are contract rather than preference.

Two kinds of value live here and they are NOT interchangeable:

  * `Settings` - budgets, hosts, model choices. Overridable from the environment, and from the files of
    `settings/`: from `playbook.default.json` (shared, kept in git), from `playbook.local.json` (this machine's, read on
    top of it, key by key) and from `playbook.<name>.json` when a command line says `--profile <name>`,
    which is read on top of both. Change these freely.

  * The module-level constants - statuses, section names, markers. These are the OUTPUT CONTRACT.
    The template, the prompt and the validator all state them, and changing one alone produces a run
    where every item fails a check the artifacts actually satisfy.
"""

from __future__ import annotations

import os
import sys

import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel
from pydantic_settings import BaseSettings, SettingsConfigDict

PLAYBOOK_NAME = "mvs"
# `src/config.py` -> `src/` -> the playbook root. Two levels, because `src/` is FLAT: there is
# no package directory between this file and the source root.
PLAYBOOK_ROOT = Path(__file__).resolve().parent.parent
# Where a finished video, image or animation goes when its command line names no file; git-ignored.
OUTPUT_DIR = PLAYBOOK_ROOT / "output"
# Every settings file: the default, this machine's own, the profiles, the image models and the skill mode setups
SETTINGS_DIR = PLAYBOOK_ROOT / "settings"
# `MVS_LOCAL_SETTINGS_FILE` names another file in its place: the test runner names one that does not exist, so a
# machine's own settings (its voice engine, its model servers) never change what the tests expect
LOCAL_CONFIG_FILE = Path(os.environ.get("MVS_LOCAL_SETTINGS_FILE") or SETTINGS_DIR / "playbook.local.json")
# The default settings, kept in git and read first: a machine without its local file runs on them rather than on the
# code's bare defaults.
DEFAULT_CONFIG_FILE = SETTINGS_DIR / "playbook.default.json"
# A named set of settings on top of both, asked for by `--profile NAME`: `playbook.<name>.json` beside them. It is
# read LAST, so a profile asked for on the command line wins over this machine's own file - the whole point of asking
# for it. The name reaches a child process through this variable, so a queued job runs the profile its line named.
PROFILE_ENV_VAR = "PLAYBOOK_PROFILE"
# Where a role on the `harness` host leaves its request for the agent and reads the answer from; git-ignored. Two
# skill-mode runs at once each set their own folder in this variable, for the run and its `answer` calls alike, so
# neither writes over the other's request.
HARNESS_DIR_ENV_VAR = "MVS_HARNESS_DIR"
HARNESS_DIR = Path(os.environ.get(HARNESS_DIR_ENV_VAR) or PLAYBOOK_ROOT / ".harness")

# Everything the worker is given, sorted by HOW it must reach the worker. See
# prompts/system_prompt_builder.py and agent-context/context_map.json.
AGENT_CONTEXT_DIR = PLAYBOOK_ROOT / "agent-context"
# Read by `services/ignore_list_service.load_ignore_list`. A missing file means no rules, never a
# crash: an unreadable ignore list must not stop a run, and an empty one analyses everything rather
# than silently skipping everything.
DEFAULT_IGNORE_FILE = PLAYBOOK_ROOT / "ignore.json"
CONTEXT_MAPPING_FILE = "context_map.json"
# The on-demand half of agent-context/: a catalogue tool lists and reads it, nothing injects it.
KNOWLEDGE_SUBDIR = "knowledge"

# outline, narration, fact check and picture critique, picture plan, picture looks, scene visuals, picture descriptions,
# frame review, the book a project made step by step starts from, the mood of each spoken line, and the richer ideas for
# a video's content, design, structure and position
ROLES = ("planner", "scriptwriter", "critic", "director", "casting", "storyboarder", "illustrator", "reviewer",
         "author", "mood", "creative")

# The templates a scene can be drawn with: the Manim ones (renderer/templates/), then the web ones.
MANIM_TEMPLATE_NAMES = ("title", "bullets", "diagram", "sequence", "log", "equation", "plot", "picture", "number",
                        "compare", "table", "code", "headline", "bars", "timeline", "custom")
# The web templates: a page and a `<name>.contract.json` each. The names and actions are read from the contract files,
# so a new template needs no line of Python; services/web_template_contract_service.py reads the rest of each contract.
WEB_TEMPLATES_DIR = PLAYBOOK_ROOT / "renderer_web" / "templates"
WEB_CONTRACT_SUFFIX = ".contract.json"
WEB_TEMPLATE_NAMES = tuple(sorted(path.name.removesuffix(WEB_CONTRACT_SUFFIX)
                                  for path in WEB_TEMPLATES_DIR.glob(f"*{WEB_CONTRACT_SUFFIX}")))
WEB_TEMPLATE_ACTIONS = tuple(sorted({action
                                     for path in WEB_TEMPLATES_DIR.glob(f"*{WEB_CONTRACT_SUFFIX}")
                                     for action in json.loads(path.read_text(encoding="utf-8"))["actions"]}))
TEMPLATE_NAMES = MANIM_TEMPLATE_NAMES + WEB_TEMPLATE_NAMES
AGENDA_TEMPLATE = "agenda"                                    # the route of stops after the intro, and only there


class _Overlayable(BaseModel):
    """Base for anything `playbook.local.json` can set."""

    # Two settings, both load-bearing:
    #
    #   * `alias_generator=to_camel` + `populate_by_name` - the JSON overlay is camelCase, matching what
    #     the run store writes, while the Python fields stay snake_case. Without it, pydantic matches
    #     FIELD names only, so `{"budgets": {"maxAttempts": 3}}` is silently dropped.
    #
    #   * `extra="forbid"` - an unknown or misspelled key is an error, not silence. This was found the
    #     hard way: the whole camelCase `budgets` block was being ignored, and it looked correct because
    #     the values written happened to equal the defaults. A silently-ignored override is worse than a
    #     crash, because the run proceeds with settings nobody chose.

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid")


class ModelSettings(_Overlayable):
    """`spec` is `provider:model`. `structured_method` is per-provider, never the library default."""

    # Measured on a local model: `json_schema` returns prose for a flat schema and the bare inner array
    # for a list-wrapper schema. `function_calling` is the local default for a reason.

    spec: str = "lmstudio:qwen3.6-35b-a3b-mtp"
    temperature: float = 0.0
    num_ctx: int | None = 32768
    num_predict: int | None = None
    max_tokens: int | None = None
    # Sampling beyond the temperature, as the model's maker recommends it for the mode and the kind of task (its card
    # names the set). `top_p` is set on the client; `sampling` holds the rest (top_k, min_p, repeat_penalty,
    # presence_penalty, frequency_penalty, seed). Each provider is sent only what its client or host takes, and a key it
    # cannot take is refused by name (`chat_model_service`). Empty: the host decides, as before. Measured on a local
    # model: the host's defaults gave a 47-81% spread over seven runs of one test, the card's set 72-84% over five.
    top_p: float | None = None
    sampling: dict[str, float | int] = Field(default_factory=dict)
    # OPENAI-COMPATIBLE HOSTS: sent as `reasoning_effort` in the request body. `none` turns a thinking model's thinking
    # off where the host honours it (LM Studio does, per the creator's measurement); send the card's no-thinking
    # sampling with it. None: the host decides.
    reasoning_effort: Literal["none", "low", "medium", "high"] | None = None
    # Per HTTP request. Without it a hung host blocks the worker for as long as the process lives,
    # with no error and no log of why. A local model on a long transcript legitimately takes
    # minutes; `None` restores the unbounded wait.
    request_timeout_s: int | None = 900
    base_url: str | None = None
    api_key: str | None = None
    # The NAME of the environment variable that holds the key (`OPENROUTER_API_KEY`), so no file ever holds the key.
    # Unset: the provider's own variable (`chat_model_service`), and a local host needs none.
    api_key_env: str | None = None
    # `prompted`: the JSON Schema goes in the request and the program parses and validates the reply's JSON itself.
    # Measured on LM Studio with a 35B model: `prompted` and `json_schema` ran at ~41 tokens/s, a forced tool call at
    # 0.9-1.7 tokens/s.
    structured_method: Literal["function_calling", "json_schema", "json_mode", "prompted"] | None = None


class Budgets(_Overlayable):
    max_attempts: int = 5
    attempt_timeout_s: int = 1800
    model_calls: int = 40
    tool_calls: int = 120
    recursion_limit: int = 80
    # The WHOLE run's graph steps: one per item plus one per phase, so it grows with the work. It is a
    # guard against a route that never advances, and nothing else. Separate from `recursion_limit`,
    # which bounds ONE attempt's inner loop: handed that 80, every run over about 75 items stopped
    # before its first model call.
    # Refused at zero or below: a run with no steps stops before its first item and reports it as the limit.
    run_steps: int = Field(default=20000, gt=0)
    # Identical consecutive tool calls (name and arguments) that end the attempt in-band, as a
    # `limit`. A worker that has started repeating itself has stopped making progress, and the
    # budgets above only stop it once the whole attempt is spent.
    repeat_limit: int = 6
    restore_on_reject: bool = False
    max_read_chars: int = 24000
    max_grep_matches: int = 80


class VideoSettings(_Overlayable):
    """The picture and the sound of the finished video."""

    width: int = 1920                                         # requirement 2.7: 1920x1080
    height: int = 1080                                        # requirement 2.7
    fps: int = 30                                             # requirement 2.7: 30 FPS
    crf: int = 20                                             # x264 quality; 18-23 is visually clean for flat graphics
    # the processor threads each part of an ffmpeg command of the final step uses; 0 takes every core. A machine that other
    # work shares, or that overheats, sets a low number in playbook.local.json: joining a Short took 720 to 870 percent of
    # a 10-core Mac's processor
    ffmpeg_threads: int = Field(default=0, ge=0)
    audio_rate: int = 48000                                   # AAC sample rate of the final file
    burn_subtitles: bool = False                              # requirement 2.7: subtitles optional; soft track always
    # a music track of the sound library laid under the narration (its id in assets/sound/index.json); "" for none.
    # Background music is optional; pick the track that suits the video's mood and pace
    music_track: str = ""
    # a quiet effect on what the viewer sees happen (a scene arriving, a pin, something travelling), at most one per
    # animation; the owner asked for sound effects
    sound_effects: bool = True
    # the finished video's sound is brought to one loudness: the narration with its music and effects is measured, then
    # given the gain that makes it this loud overall (LUFS, the broadcast loudness unit), with a true peak no higher than
    # the limit (dBTP). -14 LUFS and -1.5 dBTP are what YouTube, Spotify and the feeds play at; a narrated video gets it
    # unless `normalise_loudness` is off
    normalise_loudness: bool = True
    loudness_target_lufs: float = -14.0
    loudness_true_peak_db: float = -1.5
    # the shape a new video or animation takes when its command line gives no `--format` (an image is always wide);
    # playbook.default.json sets the owner's standing choice, the tall shape, so a wide video is the `--format
    # landscape` a run asks for
    default_format: Literal["landscape", "shorts"] = "landscape"
    # `--format shorts`: the canvas of YouTube Shorts, TikTok and Reels is 1080 x 1920 (9:16), H.264, 30 fps, AAC. The
    # feeds cover the top and the bottom of the picture with their own buttons, names and titles, and the right edge
    # with the like and share column; the figures below keep every caption inside the part no feed covers (the sources
    # differ, the common cross-platform box is about 900 x 1400, so the margins are the middle of what they give).
    shorts_width: int = 1080
    shorts_height: int = 1920
    shorts_safe_top_px: int = 240
    shorts_safe_bottom_px: int = 420
    shorts_safe_side_px: int = 120
    # a caption's text height and the characters of a line at it: 60 px read as too big on a phone (the owner: "the
    # subtitle has a very big font. It can be less and it can be pushed down more")
    # the owner, a second time: the caption lower, the font a little smaller, a longer line before it breaks
    # and a third time: "I want a smaller font and wider text ... it's not using the whole space in widths". 50 letters of
    # 36 px Inter are about 825 px, inside the 840 px between the 120 px side margins of a Short
    shorts_caption_px: int = 36
    shorts_caption_chars: int = 50
    shorts_max_bitrate: str = "10M"                           # the feeds re-encode above about 15 Mbit/s
    # a tall video must last less than this many seconds: YouTube counts a tall video as a Short only up to three minutes.
    # A script whose estimated narration passes it is sent back in phase 2, and phase 3 fails when the spoken narration
    # passes it; a wished length ("--about-duration") never moves it
    shorts_max_seconds: float = 180.0
    # a tall video whose narration passes this many seconds is still built, with a warning that it is long for a Short.
    # The owner: "The video builder for short should return warning if the video time is more then 90 seconds"
    shorts_warning_seconds: float = 90.0
    # a tall video's scenes are drawn on the whole 1080 x 1920 screen: a photo or a background goes edge to edge, the
    # route strip and the captions lie over the scene, and each template keeps its title and words between them
    # (`theme.py`, `page_kit.js`). A smaller scene in the middle with its edges stretched and blurred to the screen's
    # top and bottom read on a phone as a band with filler around it, and the owner judged every such video not tall.
    shorts_scene_width: int = 1080
    shorts_scene_height: int = 1920
    shorts_route_band_px: int = 0
    # a caption's top row over the scene: the bottom of the picture. The owner, after captions were moved up to row 1364
    # to stay clear of the YouTube app's buttons: "The subtitles are always in the bottom, not in the middle ... this is
    # not the first time I say this instruction", and of row 1364: "It is number ten that I ask for fix it". Never move
    # them up for any reason; test_tall_burnt_captions.py keeps them in the bottom fifth
    shorts_caption_top_px: int = 1690
    # a tall video's narration written on the picture, line by line while it is spoken (a Short is watched with the
    # sound off); on by default; `--no-captions` leaves them out of a run either way
    shorts_burn_captions: bool = True


class PresenterSettings(_Overlayable):
    """The talking presenter `--presenter` adds: a person who speaks each scene's narration in a corner of the screen,
    made by SoulX-FlashHead-Lite on a model server (`providers.presenter.urls`)."""

    # FlashHead with its weights, set in the playbook.local.json of the computer that runs `mvs-sp serve-models`; without
    # it that server makes no clip and says so. On a Mac it is the Apple-GPU port (its `models/avatar`, about 8 GB); on
    # a computer with an NVIDIA card it is the upstream SoulX-FlashHead folder (its `models/SoulX-FlashHead-1_3B`)
    flashhead_dir: str = ""
    # the Python of the upstream folder's own environment, which holds FlashHead's CUDA packages: the NVIDIA FlashHead
    # runs in it, never in the program's own environment
    flashhead_python: str = ""
    # Wan2GP's folder (its `wgp.py`), which runs Vidu S3 Avatar, and the Python of its own environment, which holds its
    # CUDA packages; set on the computer that runs `mvs-sp serve-models`, whose models folder holds Vidu's weights
    wan2gp_dir: str = ""
    wan2gp_python: str = ""
    # the presenter's square as a share of the screen's width: in a wide video beside the diagram, and in a tall one in
    # a large round window at the top right of the opening title, where she starts the video (the owner's accepted
    # opening, demo 7: half the width, so the title has the middle of the screen); the row its top stands on
    landscape_width_share: float = 0.22
    shorts_opening_width_share: float = 0.5
    shorts_opening_top_px: int = 56
    margin_px: int = 36                                       # the gap between the square and the screen's edges
    # in a tall video after the opening she is a small round face at the top right, on the row of the scene's title
    # (the owner's choice, from the pictures of three places), so every drawing gets the middle of the screen: her
    # side, the row her top stands on, her gap to the right edge, the gap under her where a drawing may start, and the
    # gap between the title's end and her
    shorts_face_side_px: int = 220
    shorts_face_top_px: int = 150
    shorts_face_right_px: int = 60
    shorts_face_content_gap_px: int = 30
    shorts_face_title_gap_px: int = 40
    # a script character shown by a face (`ScriptCharacter.face`) talks in its own round clip. In a tall scene its face
    # is big enough to read as a person speaking, centred under the title row and the presenter's small face; several
    # faces stand side by side with a gap and shrink to fit the width. The drawing starts under it, the same way it
    # starts under the presenter's face. In a wide scene each stands, at this share of the screen's width, in a row to the
    # left of the presenter on her bottom row (at the right edge when the video has no presenter)
    landscape_character_width_share: float = 0.17
    shorts_character_side_px: int = 380
    shorts_character_top_px: int = 410
    shorts_character_gap_px: int = 40
    shorts_character_content_gap_px: int = 30
    # the live moves of a tall video (the director's `layout` of an animation): how long a face's window takes to grow, shrink,
    # split or swipe from the layout of the animation before to the new one
    live_move_seconds: float = 0.6
    # the face that speaks a new narrated video when its command line gives no `--presenter`; "" for none. A silent
    # video, an animation and an image have no voice and take none. playbook.default.json sets the owner's standing
    # choice, so a video without her is the `--presenter none` a run asks for
    default_face: str = ""
    # which version of a video with a presenter a new run makes: `draft` lays her still portrait where the talking clip
    # would be (no presenter model, no GPU, no waiting), `final` animates her. playbook.default.json sets the owner's
    # standing choice, draft first: most videos are changed several times before the animated one is worth its hours,
    # and `run --resume --presenter-final` makes the final version from the same run folder
    default_stage: Literal["draft", "final"] = "final"


class ChatterboxDeliverySettings(_Overlayable):
    """How Chatterbox speaks one mood: `exaggeration` (higher is livelier) and `cfg_weight` (lower follows the voice's
    own pace)."""

    exaggeration: float
    cfg_weight: float


class MingSettings(_Overlayable):
    """Where Ming-3.0-tts is installed on this machine, and the voices it designs from a written description."""

    # Ming runs in its own environment, so its pinned packages never meet this program's; both are this machine's
    # paths and belong in playbook.local.json
    python: str = ""                                          # the Python of Ming's environment
    repository_dir: str = ""                                  # Ming's repository, which holds `infer.py`
    # a Hugging Face model id, or the folder it was downloaded to (relative to the repository or absolute)
    model: str = "inclusionAI/Ming-3.0-tts-0.5b"
    # voice name -> the description Ming designs it from; Ming follows a Chinese description more closely
    voices: dict[str, str] = Field(default_factory=dict)


class PocketEnglishSettings(_Overlayable):
    """Kyutai's English Pocket TTS: the recording its voice `pocket-copy` copies."""

    # the path, on the computer that runs the voice server, of a WAV recording of the voice to copy; it is a person's
    # voice, so it belongs in playbook.local.json and never in a file the repository publishes. `MVS_POCKET_CLONE_WAV`
    # in the server's environment sets it too. Copying needs the model's cloning weights, which Hugging Face hands only to
    # a token that accepted the terms of kyutai/pocket-tts
    clone_recording: str = ""
    # how much faster the copied voice is spoken, the pitch kept (FFmpeg's atempo): the owner heard his own voice at 1.0, asked
    # for "a bit faster" (1.15) and then for "a bit more faster", so 1.25. A project's voice `pocket-copy@1.0` speaks it unchanged
    clone_speed: float = 1.25


class Zonos3SteerSettings(BaseModel):
    """How ZONOS3-Mini's emotion numbers are released over one line, Zyphra's "steer then hold": they run at full strength for
    `onset_seconds` of speech, fall in a straight line to `hold` times their strength over `ramp_seconds`, and stay there. A
    number left out is Zyphra's own default for it (onset 4 s, ramp 1 s, hold 0.35)."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, extra="forbid", frozen=True)

    hold: float | None = Field(default=None, ge=0, le=1)                   # the share of the emotion that stays; 1 is no release
    onset_seconds: float | None = Field(default=None, ge=0, le=600)        # seconds of speech at full strength
    ramp_seconds: float | None = Field(default=None, ge=0, le=600)         # seconds the fall to `hold` takes; 0 is a step


class Zonos3Settings(_Overlayable):
    """Zyphra's ZONOS3-Mini (Apache-2.0), spoken by mvs-sp: the emotion numbers each mood is asked for with, and each voice's own
    seed, mood and pace. Where its files are and how a voice is copied is read by mvs-sp, from the same settings file."""

    # the folder of the model's GGUF files (`backbone-ptq`, `zac-keep2`, `spk-encoder`, `steer`) that the Mac's server reads;
    # empty: `assets/downloaded/models/zonos3-mini/gguf`, where the first line spoken fetches them (1.2 GB) from `repository`
    model_dir: str = ""
    # an NVIDIA card's server reads the model's PyTorch files (10.3 GB) from a Hugging Face cache folder (its `HF_HOME`);
    # empty: `assets/downloaded/models/zonos3-mini/hf`, where the first line spoken fetches them from `repository`
    cuda_model_dir: str = ""
    # the Python that holds ZONOS3's packages for an NVIDIA card (mvs-sp's `scripts/setup_zonos3_cuda.py` makes one); empty:
    # the one that script makes in `assets/downloaded/models/zonos3-mini/venv`
    cuda_python: str = ""
    # Zyphra's server code and its 27 stock voices, a GitHub archive of one commit unpacked here; empty:
    # `assets/downloaded/models/zonos3-mini/src`
    source_dir: str = ""
    repository: str = "Zyphra/ZONOS3-Mini"                   # the Hugging Face repository the GGUF files come from
    source_url: str = ("https://github.com/Zyphra/ZONOS3-Mini/archive/"
                       "aaa1a9887046592759f950d60931141ff759a5ed.tar.gz")
    # how a voice is copied from a sound: `embedding` reads its speaker (the 45 MB `spk-encoder` file the model's own files
    # hold), `reference` lets the model continue the sound itself and copies it more closely, but needs two more files
    # (`zac-encoder` 4.0 GB and `ssl-teacher` 1.5 GB) that the first copy fetches
    clone_mode: Literal["embedding", "reference"] = "embedding"
    # the emotion numbers per mood, each a Zyphra control name and its dose (`{"emotions.sad": 5}`); a mood missing here is
    # refused by name. `neutral` has none
    moods: dict[str, dict[str, float]] = Field(default_factory=dict)
    # how the emotion numbers are released over a line (Zyphra's "steer then hold"): full strength for `onsetSeconds`, a ramp of
    # `rampSeconds` down to `hold` times the numbers, then that. A strong mood pushed at full strength over a whole line climbs
    # in pitch and loudness towards shouting. A voice personality's `zonos3Steer` and a controlled line's own replace it; empty:
    # nothing is sent, and the model speaks the numbers at full strength all through the line
    steer: Zonos3SteerSettings | None = None
    # the seed a voice's lines are spoken with when a line carries no take of its own: the same text, voice and seed give the
    # same saying, and one seed can sound better than another for a voice. A voice not named here gets the program's own
    voice_seeds: dict[str, int] = Field(default_factory=dict)
    # the mood (a name of `moods`) a voice's `neutral` lines are spoken in; a line with a mood of its own keeps that one
    voice_moods: dict[str, str] = Field(default_factory=dict)
    # the pace a voice is spoken at (1.0 is its own), in place of the profile's `speed` and `languageSpeeds`; a voice not
    # named here keeps the profile's
    voice_speeds: dict[str, float] = Field(default_factory=dict)


class VoiceLineCheckSettings(_Overlayable):
    """The check that writes down each spoken line with the speech-to-text server (`providers.transcription.url`) and
    speaks the line again when its words were skipped, repeated or garbled; `run --no-voice-check` switches it off."""

    is_on: bool = True
    # the share of the line's words that must be heard in order; the animation's `term`, a word of the pronunciation list
    # and a name written with a capital inside a sentence are never counted missed, since speech-to-text writes them in
    # many ways
    min_match_share: float = Field(default=0.85, ge=0.0, le=1.0)
    # the words heard beyond the line, as a share of its words; a line said twice is 1.0
    max_extra_share: float = Field(default=0.4, ge=0.0)
    max_respeak_count: int = Field(default=2, ge=0)           # how many times a line that failed is spoken again
    # languages the server's speech-to-text misreads, whose lines are not checked: Whisper-small wrote 3 of 5 Higgs Arabic lines
    # that Whisper large-v3 turbo read back right as other words (measured 2026-12-22, one line at 55% of its words)
    unreadable_languages: list[str] = Field(default_factory=lambda: ["ar"])


class NarrationSettings(_Overlayable):
    """Which local voice speaks each language, and the pauses around animations."""

    # Kokoro has no German and no Turkish. Turkish: EMA Lightning's one voice, chosen by ear over Pocket TTS, Chatterbox and
    # Higgs; the second voices of a Turkish video are Pocket TTS's, named with their engine. English: playbook.default.json sets
    # Chatterbox copying Kokoro's bf_emma as the default; these bare values are the Kokoro voice a machine without that file speaks in
    # Arabic: Higgs TTS 3 copying the Arabic reference recording (`mvs-sp serve-higgs`), the owner's choice of 2026-12-22
    engines: dict[str, str] = Field(default_factory=lambda: {"en": "kokoro", "de": "piper", "tr": "ema", "ar": "higgs"})
    voices: dict[str, str] = Field(default_factory=lambda: {"en": "af_heart", "de": "de_DE-thorsten-medium",
                                                            "tr": "lightning", "ar": "arabic-thaddeus"})
    # the voice a new technical term is said in, of the other sex than the narrator's: the owner heard the term in the
    # narrator's own voice and asked for "different voices for this terminology voice, not always the same female"
    # English men speak in Kokoro's Eric first: the owner's favourite male voice of the fast models ("set this voice as
    # my favourite male voice for quick model")
    term_voices: dict[str, str] = Field(default_factory=lambda: {"en": "am_eric", "de": "de_DE-kerstin-low",
                                                                 "tr": "pocket:male_1", "ar": "arabic-thaddeus"})
    # the voices a script's characters speak in, besides the narrator's, by language and kind; the owner asked for
    # "Multiple voices". A language with none of a kind gives that character the narrator's voice, with a console note
    character_voices: dict[str, dict[str, list[str]]] = Field(default_factory=lambda: {
        "tr": {"female": ["pocket:female_2", "pocket:female_3", "pocket:female_1"],
               "male": ["pocket:male_1", "pocket:male_2", "pocket:male_3"]},
        # af_heart last: Kokoro's narrator, free for a character when Chatterbox narrates in bf_emma
        "en": {"female": ["af_bella", "bf_emma", "af_heart"], "male": ["am_eric", "am_michael", "bm_george"]},
        # German: Kerstin (CC0); the other German men's voices are M-AILABS or non-commercial data, so a German man
        # speaks in the narrator's voice
        "de": {"female": ["de_DE-kerstin-low"], "male": []}})
    # a voice whose lines of one word are played from a native speaker's real recording on Lingua Libre (Wikimedia
    # Commons) instead of being spoken: the owner heard Kerstin, Eva K, Ramona and Chatterbox as broken or English on a
    # word said alone, and chose Natschoba's recordings ("This works")
    word_speakers: dict[str, str] = Field(default_factory=lambda: {"de_DE-kerstin-low": "Natschoba"})
    speed: float = 1.0                                        # 1.0 is the voice's own pace
    # a language whose voice speaks too fast for its listeners gets its own pace; the owner found the Turkish voice
    # "a bit fast" at 1.0
    # empty: the Turkish voice the owner chose was heard at its own pace (Piper's male voice had needed 0.9)
    language_speeds: dict[str, float] = Field(default_factory=dict)
    # Chatterbox's delivery per mood, set in playbook.default.json: one dial moved a little per mood put surprised and
    # angry both at 0.95, and the owner heard the moods as one; a mood missing here is refused by name
    chatterbox_moods: dict[str, ChatterboxDeliverySettings] = Field(default_factory=dict)
    ming: MingSettings = Field(default_factory=MingSettings)
    pocket_english: PocketEnglishSettings = Field(default_factory=PocketEnglishSettings)
    zonos3: Zonos3Settings = Field(default_factory=Zonos3Settings)
    # the folder the sounds a person uploaded to copy a voice from are saved in, on the computer that runs the voice server
    # (`mvs-sp serve-models`); empty: `voices/` of this program, which git ignores. A saved sound is a person's voice
    saved_voices_dir: str = ""
    voice_line_check: VoiceLineCheckSettings = Field(default_factory=VoiceLineCheckSettings)
    # the pauses: at 0.25 s between animations, 0.6 s between scenes and none before the first word, the owner could not
    # tell which part he was in, a question ran into its answer, and the video "started too quickly"
    # at 0.6 s between animations and 1.3 s between scenes, with an animation's sentences read as one text (0.16 to
    # 0.5 s between them), the owner heard a benchmark video as "one sentence": no pause between sentences or between
    # the parts it explained
    animation_gap_s: float = 0.9                                   # silence between two animations of one scene
    sentence_gap_s: float = 0.55                              # silence between two sentences of one animation, in the full video and the preview alike
    question_gap_s: float = 1.1                               # silence after an animation that ends on a question
    # an animation said again (`repeat`): the pause between the two sayings, long enough for a learner to say it along
    repeat_gap_s: float = 1.5
    # a line spoken in another language than the video's (a native in a language lesson) is raised by this much, held
    # under clipping: the owner heard the natives' German lines too quiet beside the teacher
    foreign_line_gain_db: float = 4.0
    tail_s: float = 1.8                                       # silence after a scene's last animation, between two parts
    # silence before the video's first word: at 1 s the owner still heard the video start "too quickly"
    lead_in_s: float = 2.0
    # Speaking pace in characters per second, steadier than words across short and long words. Measured after edge
    # trimming: Kokoro af_heart 17.2 and 19.2 on two short English test scripts, but 16.6 (Kafka), 15.25 and 14.7
    # (go-live twice) on whole 90 s videos, which came out 113 s and 115 s at 18 and 103 s at 16; Piper thorsten 20.4
    # on short German tests but 17.7 on a whole 90 s German video (a city budget, with slowed term lead-ins), which
    # came out 118 s at 20.4; Pocket TTS female_1 16.8 on four short Turkish sentences in calm and happy moods, set
    # lower as English's short tests ran faster than its whole videos. English's narrator animations on whole 90 s videos,
    # characters over the seconds the voice spoke them: 17.6 (water cycle), 17.4 (git branching) and 16.6 (sales
    # funnel) before a term's lead-in was slowed, and 15.66 (TCP handshake: 1340 characters in 85.6 s, its three term
    # animations at 12.7) with the slowed lead-in and the pause before the term, which every video has now. German's two whole
    # videos: 17.7 (the city budget above) and 15.77 (a 45 s ask that came out 53.3 s at 17.5), whose middle, 16.7, is
    # the pace set.
    # Arabic: 15.6, Higgs TTS 3 on the vowels text of the Lake Nyos lines, 2,990 characters in 191.2 s of speech (bench-lab
    # `experiments/voice-models/records.jsonl`, 34 lines)
    chars_per_second: dict[str, float] = Field(default_factory=lambda: {"en": 15.5, "de": 16.7, "tr": 15.5, "ar": 15.6})


class OutputKindSettings(_Overlayable):
    """How long an animation lasts when no voice times it, and the GIF an animation can be written as."""

    min_caption_animation_s: float = 1.5                      # a silent video's animation: its reading time, at least this
    min_animation_run_animation_s: float = 1.0                # an animation run's animation: its share of the length, at least this
    image_animation_s: float = 2.5                            # an image's animation: room for its events to finish
    # a run with no voice keeps the short pauses: the narration's longer ones (for a question and its answer, and
    # between parts) left a 10 s animation run of six animations no room
    animation_gap_s: float = 0.25                             # silence between two animations with no voice
    tail_s: float = 0.6                                       # after a scene's last animation with no voice
    gif_fps: int = 15                                         # an animation's GIF: frames a second
    gif_width: int = 960                                      # an animation's GIF: its width in pixels, height by ratio


class RenderSettings(_Overlayable):
    """How scenes are rendered and checked."""

    timeout_s: int = 300                                      # one scene renders in ~6 s per 10 s of video (measured)
    custom_code_timeout_s: int = 180                          # LLM-written Manim code gets less time
    is_review_on: bool = True                                 # the owner asked for the vision review in v1
    is_casting_on: bool = True                                # the owner asked for a casting agent that sees each picture
    min_text_px: float = 24.0                                 # a text line shorter than this at 1080p is too small
    # an event may start this long before or after its cue, or end this long after its animation's narration, before the
    # cue check refuses the scene; frame rounding alone is under half a frame (0.017 s at 30 fps)
    cue_tolerance_s: float = 0.1
    allowed_templates: list[str] = Field(default_factory=lambda: list(TEMPLATE_NAMES))
    # the templates a worker (the planner, the director) never chooses: only a person picks one, in the Studio or by
    # naming it in backticks in the owner's request (`title`). The owner, of the plain title card: "never use this in
    # any style ... Do not ever use by worker. If a human want to use it itself or ask for it, then be it"
    # `clipping_photo` lays a newspaper clipping over a photo, a picture on a picture (constitution rule 4): the owner,
    # on such a hook, "why you are putting images on top of another images. The constitution said never do that."
    # `brush_photo` draws rings and words on a photo: the owner, "Dont ever use the fucking bruch" (constitution rule 37).
    worker_blocked_templates: list[str] = Field(default_factory=lambda: ["title", "clipping_photo", "brush_photo"])
    # the templates that draw whole inside the tall frame (checked by rendering each one's own example at 1080 x 1040
    # and reading where its texts stand); a tall run offers the planner and the director only these. A template is
    # added here when it is made tall.
    tall_templates: list[str] = Field(default_factory=lambda: [
        "title", "bullets", "diagram", "sequence", "equation", "plot", "number", "headline", "card", "bars",
        "timeline", "table", "code", "compare", "motion", "agenda", "app_screen", "chapter", "flowchart", "gauge",
        "globe", "kinetic_text", "layer_stack", "physics", "state_machine", "terminal", "text_card", "atom", "bits",
        "clock", "conveyor", "cycle", "data_structure", "dialogue", "funnel", "gantt", "git_history", "graph_walk",
        "hash_table", "heat_map", "isometric", "linked_list", "map", "matrix", "memory", "mind_map", "pie",
        "racing_bars", "board_mock", "request_response", "sankey", "scatter", "scene_3d", "tree", "unit_chart", "venn", "log",
        "picture", "hosts", "chalkboard", "custom", "function_plot", "number_line", "geometry",
        "transform_plane", "versus", "duel_rows", "lineup", "results_table", "screen_recording", "process_path", "breakdown", "hardware_stack", "bar_panels", "score_screen", "pixel_fx", "face_off", "stat_blocks", "game_cabinet", "arcade_machine", "laptop_xray",
        "svg_drawing", "chalk_drawing", "stage_3d", "film_reel", "face_tour", "brush_photo", "spotlight_photo", "memorial_photo", "clipping_photo", "depth_photo", "sketch_strip", "split_title",
        "video_shelf", "lobby_wall", "film_cans", "film_archive", "place_dive", "footage_mix",
        "role_run", "set_take", "transcript_quote", "year_ruler", "memorial_fade", "stage_bar", "tour_photos", "record_crate", "gold_disc_wall",
        "comic_roles", "comic_photo", "comic_page", "comic_quote", "comic_farewell",
        "jewel_roles", "jewel_photo", "jewel_necklace", "jewel_quote", "jewel_farewell",
        "popup_roles", "popup_photo", "popup_life", "popup_quote", "popup_farewell",
        "train_roles", "train_photo", "train_life", "train_quote", "train_farewell",
        "poster_print", "poster_fold", "poster_tear", "poster_column", "poster_wall", "poster_quote",
        "sound_bars", "sound_rings", "sound_string", "sound_wave", "sound_quote",
        "sea_shore", "sea_steps", "sea_dawn", "sea_prints", "sea_sand", "sea_farewell",
        "march_rise", "march_walk", "march_quote", "march_farewell",
        "sheet_secret", "sheet_quote", "sheet_farewell", "cell_wall", "cell_quote", "cell_farewell", "cell_night",
        "hall_doors", "hall_quote", "hall_farewell", "recital_opening", "recital_seats", "recital_quote", "recital_farewell",
        "highway_roles", "highway_photo", "highway_life", "highway_quote", "highway_farewell",
        "poker_roles", "poker_photo", "poker_place", "poker_bet", "poker_quote", "poker_farewell",
        "thread_quote", "thread_cloth", "book_quote", "book_pages", "card_quote", "card_table", "gramophone_quote", "gramophone_table", "boardgame_quote", "boardgame_trip",
        "medal_quote", "medal_case", "hands_quote", "hands_wall", "workshop_quote", "workshop_motorcycle", "verse_quote", "verse_desk", "verse_book",
        "wardrobe_quote", "wardrobe_rail", "musicbox_quote", "musicbox_works", "musicbox_rolls", "dust_steps", "letter_desk", "letter_flight", "pub_counter", "lamp_room", "mushroom_stone", "braille_note", "hidden_globe",
        "duel_poster", "duel_files", "duel_fight", "duel_strip", "duel_verdict"])
    # the templates drawn for the tall frame alone: in a wide one the first two refuse a photo whose chin leaves no room under it, the
    # shelves stand as a strip in the middle third, and the wall's lower record runs under the edge (seen in the Studio, each with its own
    # example); the comic pages, the jewel case, the pop-up book, the night train, the concert posters, the sound pictures, the sea and its sand, the marble concert hall, the recital room, the highway, the poker table, the sewn cloth, the old book, the playing cards, the gramophone, the board game, the show case of medals, the wall of the speaking hands, the workshop with its motorcycle, the school desk whose words rise, the clothes rail, the music box, the dusty stage, the flying letter, the pub counter, the lamplit room, the mushroom under its stone, the note in braille and the hidden globe are laid out
    # for the tall frame alone. A wide run and a wide project do not offer them. A template is taken out here when it is made wide.
    tall_only_templates: list[str] = Field(default_factory=lambda: [
        "set_take", "stage_bar", "video_shelf", "film_cans", "gold_disc_wall",
        "comic_roles", "comic_photo", "comic_page", "comic_quote", "comic_farewell",
        "jewel_roles", "jewel_photo", "jewel_necklace", "jewel_quote", "jewel_farewell",
        "popup_roles", "popup_photo", "popup_life", "popup_quote", "popup_farewell",
        "train_roles", "train_photo", "train_life", "train_quote", "train_farewell",
        "poster_print", "poster_fold", "poster_tear", "poster_column", "poster_wall", "poster_quote",
        "sound_bars", "sound_rings", "sound_string", "sound_wave", "sound_quote",
        "sea_shore", "sea_steps", "sea_dawn", "sea_prints", "sea_sand", "sea_farewell",
        "march_rise", "march_walk", "march_quote", "march_farewell",
        "sheet_secret", "sheet_quote", "sheet_farewell", "cell_wall", "cell_quote", "cell_farewell", "cell_night",
        "hall_doors", "hall_quote", "hall_farewell", "recital_opening", "recital_seats", "recital_quote", "recital_farewell",
        "highway_roles", "highway_photo", "highway_life", "highway_quote", "highway_farewell",
        "poker_roles", "poker_photo", "poker_place", "poker_bet", "poker_quote", "poker_farewell",
        "thread_quote", "thread_cloth", "book_quote", "book_pages", "card_quote", "card_table", "gramophone_quote", "gramophone_table", "boardgame_quote", "boardgame_trip",
        "medal_quote", "medal_case", "hands_quote", "hands_wall", "workshop_quote", "workshop_motorcycle", "verse_quote", "verse_desk", "verse_book",
        "wardrobe_quote", "wardrobe_rail", "musicbox_quote", "musicbox_works", "musicbox_rolls", "dust_steps", "letter_desk", "letter_flight", "pub_counter", "lamp_room", "mushroom_stone", "braille_note", "hidden_globe",
        "duel_poster", "duel_files", "duel_fight", "duel_strip", "duel_verdict"])
    # the templates whose picture fills the whole frame: their page is given no headline, which would lie over a face or a frame, and the
    # Studio offers no line under it there. `test_headline_tools --integration` draws every template and compares.
    no_headline_templates: list[str] = Field(default_factory=lambda: [
        "split_title", "face_off", "footage_mix", "laptop_xray", "arcade_machine", "face_tour", "depth_photo", "spotlight_photo",
        "tour_photos", "set_take", "year_ruler", "memorial_photo", "memorial_fade", "lobby_wall", "record_crate", "gold_disc_wall", "film_cans",
        "film_archive", "video_shelf", "role_run", "sketch_strip", "stage_bar", "transcript_quote", "place_dive", "chalk_drawing", "stage_3d",
        "comic_roles", "comic_photo", "comic_page", "comic_quote", "comic_farewell",
        "jewel_roles", "jewel_photo", "jewel_necklace", "jewel_quote", "jewel_farewell",
        "popup_roles", "popup_photo", "popup_life", "popup_quote", "popup_farewell",
        "train_roles", "train_photo", "train_life", "train_quote", "train_farewell",
        "poster_print", "poster_fold", "poster_tear", "poster_column", "poster_wall", "poster_quote",
        "sound_bars", "sound_rings", "sound_string", "sound_wave", "sound_quote",
        "sea_shore", "sea_steps", "sea_dawn", "sea_prints", "sea_sand", "sea_farewell",
        "march_rise", "march_walk", "march_quote", "march_farewell",
        "sheet_secret", "sheet_quote", "sheet_farewell", "cell_wall", "cell_quote", "cell_farewell", "cell_night",
        "hall_doors", "hall_quote", "hall_farewell", "recital_opening", "recital_seats", "recital_quote", "recital_farewell",
        "highway_roles", "highway_photo", "highway_life", "highway_quote", "highway_farewell",
        "poker_roles", "poker_photo", "poker_place", "poker_bet", "poker_quote", "poker_farewell",
        "thread_quote", "thread_cloth", "book_quote", "book_pages", "card_quote", "card_table", "gramophone_quote", "gramophone_table", "boardgame_quote", "boardgame_trip",
        "medal_quote", "medal_case", "hands_quote", "hands_wall", "workshop_quote", "workshop_motorcycle", "verse_quote", "verse_desk", "verse_book",
        "wardrobe_quote", "wardrobe_rail", "musicbox_quote", "musicbox_works", "musicbox_rolls", "dust_steps", "letter_desk", "letter_flight", "pub_counter", "lamp_room", "mushroom_stone", "braille_note", "hidden_globe",
        "duel_poster", "duel_files", "duel_fight", "duel_strip", "duel_verdict"])


class ImageSettings(_Overlayable):
    """Which image models of `image-models.json` the model server of this machine (`mvs-sp serve-models`) draws with."""

    # the names of the models this machine may use, in `image-models.json`; empty: every listed model it holds
    models: list[str] = Field(default_factory=list)


class _EndpointSettings(_Overlayable):
    """What every kind of model server is called with, besides where it is."""

    # The NAME of the environment variable that holds the server's key, so no file ever holds the key. Empty: the server
    # needs none (a model server on this machine or in this house).
    api_key_env: str = ""
    # The model name sent in the request, for a provider that serves several; empty: the program's own name for it (a
    # voice's engine, for example).
    model: str = ""
    timeout_s: int = Field(default=600, gt=0)                 # per request; a picture or a clip takes minutes


class ProviderSettings(_EndpointSettings):
    """One kind of model, served at one URL that speaks the known providers' REST requests."""

    # The server's address up to and including `/v1` (`http://host.docker.internal:8791/v1`). Empty: no server is
    # named, and the program refuses this kind by the setting's name; it runs no model of its own.
    url: str = ""


class PresenterProviderSettings(_EndpointSettings):
    """The presenter's clip ("portrait + speech to video"), served at several URLs tried in order: the first server that
    makes it."""

    urls: list[str] = Field(default_factory=list)             # empty: the presenter's clip is refused by the setting's name
    # How a URL is asked: "openai" is the /v1/videos job (`mvs-sp serve-models`, or any server with that shape: POST create with
    # the portrait and the speech file, GET the job until done, GET its content). "fal" is fal.ai's queue API: each URL is
    # `https://queue.fal.run/<model-id>`, `api_key_env` names the variable holding the key (`FAL_KEY`).
    style: Literal["openai", "fal"] = "openai"


class ProvidersSettings(_Overlayable):
    """The URL of the server for each kind of model the program uses; set in a container by
    `PB_PROVIDERS__SPEECH__URL=http://host.docker.internal:8791/v1`."""

    chat: ProviderSettings = Field(default_factory=ProviderSettings)
    vision: ProviderSettings = Field(default_factory=ProviderSettings)
    speech: ProviderSettings = Field(default_factory=ProviderSettings)
    transcription: ProviderSettings = Field(default_factory=ProviderSettings)
    image: ProviderSettings = Field(default_factory=ProviderSettings)
    # A photo's cut-out (`POST /v1/images/background-removal`, BEN3 on `mvs-sp serve-models`). Empty: the program's own small
    # model (silueta) cuts the photo out; a server named here that does not answer leaves the cut-out to silueta too.
    background_removal: ProviderSettings = Field(default_factory=ProviderSettings)
    # Where a place on a screen recording is found from words (`POST /v1/images/points`, Molmo 3 on `mvs-sp serve-models`): a
    # `screen_recording` mark that gives `find` ("the Save button") instead of x, y, width and height. Empty: such a mark is
    # refused by this setting's name, and the program never guesses a place.
    pointing: ProviderSettings = Field(default_factory=ProviderSettings)
    # Where a picture is redrawn as a drawing in named parts (`POST /v1/images/svg`, Unlimited SVG on `mvs-sp serve-models`):
    # an `svg_drawing` scene's picture. A drawing once made is kept in `assets/drawings-made/`, so a kept one needs no
    # server. Empty: a picture with no kept drawing is refused by this setting's name.
    svg_drawing: ProviderSettings = Field(default_factory=ProviderSettings)
    # Where a shot is made from words and a reference picture (`POST /v1/videos` with a video model's name, Wan 2.1 on
    # `mvs-sp serve-models`): a music video's shots. Empty: a shot is refused by this setting's name.
    video: ProviderSettings = Field(default_factory=ProviderSettings)
    # Where a song's voice is split from its music (`POST /v1/audio/separations`, Demucs on `mvs-sp serve-models`): a music
    # video's singer is made from the voice alone. Empty: the split is refused by this setting's name.
    voice_split: ProviderSettings = Field(default_factory=ProviderSettings)
    presenter: PresenterProviderSettings = Field(default_factory=PresenterProviderSettings)


class MusicProgramSettings(_Overlayable):
    """Where the program of one music model has its code and its own Python environment on this machine."""

    # a music model runs in its own environment, so its pinned packages never meet this program's; both are this machine's
    # paths and belong in playbook.local.json. The weights are not here: `mvs-sp setup-model-server` installs them into the
    # models folder, and a piece of music is made from those.
    directory: str = ""                                       # the program's folder, which holds its code and its `.venv`
    python: str = ""                                          # the Python of its environment; empty: `<directory>/.venv/bin/python`


class MusicSettings(_Overlayable):
    """The programs of the music models `POST /v1/audio/music` takes in its `model`."""

    ace_step: MusicProgramSettings = Field(default_factory=MusicProgramSettings)        # ACE-Step 1.5
    magenta_rt: MusicProgramSettings = Field(default_factory=MusicProgramSettings)      # Magenta RealTime 2 (`magenta-rt[mlx]`)
    heartmula: MusicProgramSettings = Field(default_factory=MusicProgramSettings)       # heartlib, which runs HeartMuLa
    stable_audio: MusicProgramSettings = Field(default_factory=MusicProgramSettings)    # `stable_audio_3`
    # ACE Music V1 Flash: the folder that holds the `acemusic` program (`~/.local/bin` after its one-line install), which
    # keeps its own Python environment, so `python` is not used
    ace_music: MusicProgramSettings = Field(default_factory=MusicProgramSettings)


class VideoModelSettings(_Overlayable):
    """Where the harness of the video models (`POST /v1/videos` with a video model's name) is on this machine."""

    # Wan2GP's folder (its `wgp.py`) and the Python of its own environment, which holds its CUDA packages; set in the
    # playbook.local.json of the computer that runs `mvs-sp serve-models`. A shot is made by `wgp.py --process <settings>
    # --output-dir <folder>`, with the weights of the models folder (or the model path a request names).
    # their keys are written `wan2gpDir` and `wan2gpPython` (the generated camel case would write `wan2GpDir`)
    wan2gp_dir: str = Field(default="", alias="wan2gpDir")
    wan2gp_python: str = Field(default="", alias="wan2gpPython")


class VoiceSplitSettings(_Overlayable):
    """Where the voice split (`POST /v1/audio/separations`, Demucs) runs on this machine."""

    # the Python of an environment that holds `demucs`; its weights come from the models folder, never from the network
    python: str = ""


class ModelServerSettings(_Overlayable):
    """Where the model server, the repository mvs-sp, is on this machine, and how long an unused model stays in memory."""

    # the program starts the model server from here when nobody answers; both are this machine's paths and belong in
    # playbook.local.json. Empty: the program starts none, and says so.
    directory: str = ""                                                 # the folder of https://github.com/khaled-alabsi/mvs-sp
    python: str = ""                                                    # the Python that holds its packages; empty: its `.venv`
    idle_minutes: float = Field(default=30, ge=0)                       # every model's idle time; 0: never freed
    # a model's own idle time by its id (`"zimage": 10`), which replaces `idle_minutes` for that model; 0: never freed
    idle_minutes_by_model: dict[str, float] = Field(default_factory=dict)


class Settings(BaseSettings):
    # The SAME overlay contract as `_Overlayable`, applied to the top level - both spellings bind, an
    # unknown key is an error. `extra="ignore"` with no alias generator is silent twice over: a
    # camelCase key at the top level names no field AND is dropped without a word, so the run uses the
    # value nobody chose and every signal reads healthy. Measured: a local file's `"discoveryMode":
    # "script"` was ignored for a whole run, which froze the default mode instead.
    #
    # `extra="forbid"` is why `read_settings_file` strips `_`-prefixed keys: the local file documents itself
    # with a `_comment` block, and that is a note, not a setting.
    model_config = SettingsConfigDict(env_prefix="PB_", env_nested_delimiter="__",
                                      alias_generator=to_camel, populate_by_name=True,
                                      extra="forbid")

    lmstudio_base_url: str = "http://localhost:1234/v1"
    llamacpp_base_url: str = "http://localhost:8080/v1"
    models: dict[str, ModelSettings] = Field(default_factory=dict)
    budgets: Budgets = Field(default_factory=Budgets)
    video: VideoSettings = Field(default_factory=VideoSettings)
    narration: NarrationSettings = Field(default_factory=NarrationSettings)
    presenter: PresenterSettings = Field(default_factory=PresenterSettings)
    output_kinds: OutputKindSettings = Field(default_factory=OutputKindSettings)
    render: RenderSettings = Field(default_factory=RenderSettings)
    image: ImageSettings = Field(default_factory=ImageSettings)
    music: MusicSettings = Field(default_factory=MusicSettings)
    providers: ProvidersSettings = Field(default_factory=ProvidersSettings)
    model_server: ModelServerSettings = Field(default_factory=ModelServerSettings)
    video_models: VideoModelSettings = Field(default_factory=VideoModelSettings)
    voice_split: VoiceSplitSettings = Field(default_factory=VoiceSplitSettings)
    # the folder every downloaded model lives in, on this machine: set in playbook.local.json (not in git), so
    # `mvs-sp serve-models` needs no MVS_MODELS_DIR; empty for the repository's own assets/downloaded/models
    models_dir: str = ""
    # more models folders on this machine, searched after `models_dir` for a model already downloaded (the Hugging Face
    # models, in each folder's `huggingface` folder); downloads go to `models_dir` only. Set in playbook.local.json.
    extra_models_dirs: list[str] = Field(default_factory=list)

    def resolve_model_for(self,
                          role: str) -> ModelSettings:
        if role in self.models:
            return self.models[role]
        if "default" in self.models:
            return self.models["default"]

        return ModelSettings()


def drop_notes(entries: dict) -> dict:
    """`entries` without its `_`-prefixed keys, at every depth: a note belongs beside the settings it explains, not only
    at the top of the file."""

    return {key: (drop_notes(value) if isinstance(value, dict) else value)
            for key, value in entries.items() if not key.startswith("_")}


# the settings of a removed part of the program, by the block that held them and both spellings of their key: a file an
# earlier run or machine saved still holds one, and the overlay refuses an unknown key, so the key is dropped with a warning
# when the file is read
RETIRED_SETTING_KEY_DICT = {"narration": ("qwen3Tts", "qwen3_tts")}
RETIRED_SETTING_REASON = "Qwen3-TTS was removed: it is not recommended and is never used"


def drop_retired_settings(entries: dict,
                          file_name: str) -> dict:
    """Give me `entries` without the settings of a removed part of the program, and print one warning for each one dropped."""

    kept = dict(entries)
    for block_key, retired_key_list in RETIRED_SETTING_KEY_DICT.items():
        block = kept.get(block_key)
        if not isinstance(block, dict):
            continue
        for retired_key in retired_key_list:
            if retired_key in block:
                print(f"warning: {file_name}: ignoring `{block_key}.{retired_key}`: {RETIRED_SETTING_REASON}", file=sys.stderr)
        kept[block_key] = {key: value for key, value in block.items() if key not in retired_key_list}

    return kept


def read_settings_file(path: Path) -> dict:
    """One settings file's settings, or {}. A missing file adds nothing; a malformed one warns and is ignored."""

    if not path.is_file():
        return {}
    try:
        # utf-8-sig reads a file Windows PowerShell saved with a byte-order mark as well as a plain one.
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"warning: ignoring {path.name}: {exc}", file=sys.stderr)

        return {}
    if not isinstance(data, dict):
        return {}

    # `_`-prefixed keys are the operator's own notes (`_comment`), not settings. The overlay refuses
    # an unknown key on purpose, so they are dropped here rather than made to look like one.

    return drop_retired_settings(entries=drop_notes(data), file_name=path.name)


def merge_settings(base: dict,
                   overlay: dict) -> dict:
    """`overlay`'s values over `base`'s, key by key at every depth."""

    merged = dict(base)
    for key, value in overlay.items():
        merged[key] = (merge_settings(merged[key], value) if isinstance(value, dict) and isinstance(merged.get(key), dict)
                       else value)

    return merged


def build_profile_path(name: str) -> Path:
    """Where a profile's settings live: `playbook.<name>.json` beside the default and local files."""

    return SETTINGS_DIR / f"playbook.{name}.json"


# `playbook.<name>.local.json`: this machine's own additions to one profile (its hosts, its paths), read on top of the
# profile and never kept in git, the way `playbook.local.json` is to the default settings
PRIVATE_PROFILE_SUFFIX = ".local"


def build_private_profile_path(name: str) -> Path:
    """Where this machine's own additions to a profile live: `playbook.<name>.local.json` beside the profile."""

    return SETTINGS_DIR / f"playbook.{name}{PRIVATE_PROFILE_SUFFIX}.json"


# `playbook.spec.json` is the generator's description of the playbook, not a set of settings
_NOT_PROFILES = ("default", "local", "spec")


def list_profile_names() -> list[str]:
    """The profiles a command line may name: every `playbook.<name>.json` beside the default settings but them."""

    names = sorted(path.name[len("playbook."):-len(".json")] for path in SETTINGS_DIR.glob("playbook.*.json"))

    return [name for name in names if name not in _NOT_PROFILES and not name.endswith(PRIVATE_PROFILE_SUFFIX)]


def refuse_settings_left_in(main_folder: Path) -> None:
    """Stop the program when a settings file lies in the main folder, where nothing reads it: a machine's own file
    would otherwise be dropped with no word, and the videos made with another voice and other model servers."""

    name_list = sorted(path.name for path in main_folder.glob("playbook*.json"))
    if name_list:
        raise SystemExit(f"The settings files are read from {main_folder / 'settings'}, and these still lie in "
                         f"{main_folder}: {', '.join(name_list)}. Move them into the settings folder, then start again.")


def read_settings_files(default_file: Path,
                        local_file: Path,
                        profile_path: Path | None = None) -> dict:
    """The settings `default_file` holds, with `local_file`'s on top and `profile_path`'s on top of both, key by key: a
    machine without its local file runs on the default settings rather than the code's bare ones, and a profile asked
    for by name wins over both. A file missing or unreadable adds nothing."""

    merged = merge_settings(read_settings_file(default_file), read_settings_file(local_file))

    return merge_settings(merged, read_settings_file(profile_path)) if profile_path else merged


def load_profile(name: str) -> list[str]:
    """Read `playbook.<name>.json` on top of the default and local files, and this machine's
    `playbook.<name>.local.json` on top of it when there is one, and rebind `settings` to the result. Returns the
    top-level sections the profile changed, for the line the command line prints. A name with no file raises: a
    profile asked for and silently not applied runs the whole job on the settings it was meant to replace."""

    global LOCAL_OVERRIDES, PROFILE_NAME, settings
    path = build_profile_path(name)
    if not path.is_file():
        raise FileNotFoundError(f"no profile {name!r}: {path.name} is not on disk")
    overrides = read_settings_file(path)
    if not overrides:
        raise ValueError(f"profile {name!r} ({path.name}) sets nothing - it is empty, unreadable or all comments")
    LOCAL_OVERRIDES = merge_settings(read_settings_files(DEFAULT_CONFIG_FILE, LOCAL_CONFIG_FILE, path),
                                     read_settings_file(build_private_profile_path(name)))
    PROFILE_NAME = name
    settings = Settings(**LOCAL_OVERRIDES)

    return sorted(overrides)


# A run whose own settings file is named by the variable reads no local file of this folder, so none can be missed
if not os.environ.get("MVS_LOCAL_SETTINGS_FILE"):
    refuse_settings_left_in(PLAYBOOK_ROOT)

# The profile `settings` was built with, empty for the default settings alone
PROFILE_NAME = ""
LOCAL_OVERRIDES = read_settings_files(DEFAULT_CONFIG_FILE, LOCAL_CONFIG_FILE)
settings = Settings(**LOCAL_OVERRIDES)

# The folder of the downloaded models, for the model server mvs-sp when it reads this settings file: the program itself loads
# no model from it. `modelsDir` in playbook.local.json names it, and `MVS_MODELS_DIR` overrides that for one run.
MODELS_DIR = Path(os.environ.get("MVS_MODELS_DIR") or settings.models_dir
                  or PLAYBOOK_ROOT / "assets" / "downloaded" / "models").expanduser()
os.environ.setdefault("HF_HUB_CACHE", str(MODELS_DIR / "huggingface"))

# More folders that hold downloaded models on this machine, from `extraModelsDirs` in playbook.local.json, read by mvs-sp in
# this order after MODELS_DIR. A folder repeated, or equal to MODELS_DIR, counts once.
extra_models_dir_candidate_list = [Path(entry).expanduser() for entry in settings.extra_models_dirs]
EXTRA_MODELS_DIRS = tuple(folder for index, folder in enumerate(extra_models_dir_candidate_list)
                          if folder != MODELS_DIR and folder not in extra_models_dir_candidate_list[:index])
