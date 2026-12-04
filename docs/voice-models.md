# Voice models for the Studio

The Studio's default voice is Kokoro (voice Puck, with the neon-radio effect). Two more model families make narration in a cloned voice. Both were tested on the development PC (Windows, RTX A2000 with 4 GB of graphics memory, 32 GB of main memory); the numbers below are from those tests.

| | Chatterbox | MOSS-TTS Nano |
|---|---|---|
| What it is | A speech model that clones a voice from a short clip | The 0.1B model of the MOSS-TTS family, also clones a voice from a short clip |
| Code | https://github.com/resemble-ai/chatterbox | https://github.com/OpenMOSS/MOSS-TTS |
| Download the model | https://huggingface.co/ResembleAI/chatterbox | https://huggingface.co/OpenMOSS-Team/MOSS-TTS-Nano |
| Voice cloning | yes, one reference clip | yes, one reference clip |
| Seconds to make 10 seconds of speech | about 14.5 (graphics card) | about 18 (processor; the card does not make it faster) |
| Memory | 3.9 GB of the 4 GB card: nothing else can use the card meanwhile | 0.6 GB of the card, or processor only |
| Output | 24 kHz mono | 48 kHz stereo |
| Windows notes | the newer multilingual build needs a pinned source version; the PyPI release is older | the text-normaliser package (WeTextProcessing) does not build on Windows: skip it; use short folder names for the model files because of the Windows path limit |

## Voices the owner rejected or accepted

Never offer a rejected voice again, in a suggestion, a sample or a default. When you suggest voices, take them from
the accepted list or from an engine not named here.

| Engine | Voice | Verdict |
|---|---|---|
| Kokoro | every built-in voice (Puck, and the rest of the set) | rejected: the owner knows and dislikes them all |
| Pocket TTS | alba | rejected |
| Pocket TTS | marius | rejected |
| Pocket TTS | jean | accepted |
| Pocket TTS | the owner's own voice (female-me), 25% faster | accepted; every voice effect the Studio offered (neon radio, telephone, hacker terminal, android, cyberpunk, announcer, megaphone, old tape, radio drama) was rejected on it, and the owner asked for new effects instead |

When you make or suggest a voice effect for a narrator, make the voice more pleasant to hear (less hiss, softer S
sounds, even loudness, warmth, clarity), never a character sound (radio, robot, megaphone): the owner, asked to
judge character effects on his own voice, answered "it should make the voice more pleasant to hear".

## A draft speaks Kokoro at the final voice's pace

A draft (the Studio's fast preview) uses the fastest voice, Kokoro; only the full video gets the expensive voice. A voice that speaks the same words slower or faster than Kokoro would make the draft last a different time from the video, so the draft's Kokoro voice is sped up or slowed down by the final voice's pace: the times as long the final voice speaks the same words as Kokoro at speed 1.0. The preview speaks at `1 / pace`.

| Final voice a project keeps | Draft voice | Pace | Measured on |
|---|---|---|---|
| `chatterbox-copy` (default speed 1.25) | Kokoro Isabella (`bf_isabella`) | 1.109 | 40 lines of a finished video: 302.5 s of Chatterbox, 272.7 s of Isabella; per line 0.86 to 1.40 |
| any other voice | the voice itself | 1.0 | no pace measured |

- **The speed of the final voice is part of its pace.** A pace is measured at one speed (`measured_speed`, 1.25 for `chatterbox-copy`); a project that keeps another speed (`chatterbox-copy@1.15`) gets the pace rescaled by measured speed over its speed, here 1.109 x 1.25 / 1.15.
- **Kokoro takes speeds from 0.5 to 2.0.** A pace outside that range is drafted at the nearest speed it takes, so the draft then lasts a different time from the video.
- **Only the narrator is paced.** A character's voice is spoken at its own pace in the full video, so the draft leaves it at 1.0.
- **Where the paces live:** `DRAFT_VOICES` in `src/models/draft_voice.py` (the comment on each entry says which video it was measured on); `tts_service.find_draft_voice` reads it and `Speaker` in `studio/server/preview_video_service.py` applies it.
- **Measure a new voice** by finishing one video in it (its run folder holds `02_script.json` and `03_audio/`) and running `.venv/bin/python scripts/measure_voice_pace.py <run folder> bf_isabella 40`. It speaks the same lines in Kokoro Isabella, leaves every silence over 0.25 s out of both, and prints the seconds per line and a last line `final / kokoro`: that number is the pace. Add the voice to `DRAFT_VOICES` with it, the Kokoro voice it was measured against and the speed the video was spoken at. At least 30 lines are needed: one line ranges widely.

## Pocket TTS English (Kyutai) as the narrator

A small English voice that runs on the processor (about 2.4 times faster than real time on a Mac) and speaks in one of its built-in voices or copies a voice from a recording. The Studio page offers two of its choices, in the Voice tab's "The narrator's voice" menu:

| Page label | Voice id a project keeps | What it speaks |
|---|---|---|
| Jean (Pocket TTS) | `pocket-jean` | the built-in voice Jean |
| Your voice (female-me) | `pocket-copy` | a copy of the recording named in `narration.pocketEnglish.cloneRecording` |

- **Speed.** The menu "Speed of the voice" gives Normal, A bit faster (1.15) and Faster (1.25); the speed is FFmpeg's `atempo`, so the pitch stays. A project keeps it inside the voice (`pocket-copy@1.3`). A voice with no `@` speaks at its own default: Jean at 1.0, the owner's voice at `narration.pocketEnglish.cloneSpeed` (1.25).
- **No voice effect on the owner's voice.** Choosing "Your voice (female-me)" sets the project's voice effect to "Natural voice" (the page and the agent tool both do it); the effect menu still lets a person add one afterwards.
- **Agent tools.** `set_project_settings` takes `voice` (`pocket-jean`, `pocket-copy`) and `voice_speed` (a number); `get_options` lists them.
- **Settings.** Put the recording's path in `playbook.local.json`: `{"narration": {"pocketEnglish": {"cloneRecording": "<path of the WAV>"}}}` (it is a person's voice: keep the file in the private notes, never in this repository). The environment variable `MVS_POCKET_CLONE_WAV` on the voice server's computer sets it too. To make English narration use Pocket TTS in every video, set `narration.engines.en` to `pocket_en` and `narration.voices.en` to `jean`.
- **Copying needs a token.** Pocket TTS keeps the weights that copy a voice locked on Hugging Face (https://huggingface.co/kyutai/pocket-tts): accept its terms there, then start the voice server (`mvs serve-models`) with `HF_TOKEN` in its environment. Without it the built-in voices still speak, and a copy answers with one sentence: "This voice copies a recording; its model is locked on Hugging Face until your token may read gated models". A recording that changes under the same path is not re-spoken from the cache: delete the files in `.cache/tts/`.
- **Install.** `pip install pocket-tts` (it is in `requirements-host.txt`); the first line it speaks downloads the weights: 0.42 GB for the model that copies a voice, and 0.48 GB for the one without cloning when the first is locked.
- **Rejected voices.** The page never offers Pocket TTS's Alba or Marius (table above).

## Other models

Other models tested and not chosen: LuxTTS (about 10 seconds per 10 seconds on the processor, clones a voice, produced shorter audio from the same text), Maya-1 (no cloning: the voice comes from a written description; about 98 seconds per 10 seconds).

Bigger MOSS-TTS models exist in the same family (the 8B flagship, a 1.7B realtime model, a voice generator that designs voices from a text description, a sound-effect model); they do not fit a 4 GB card. Overview and links: https://github.com/OpenMOSS/MOSS-TTS

A voice server that puts many engines (Chatterbox, Qwen3-TTS, Index-TTS, LuxTTS and others) behind one web request is https://github.com/scorbo2/tts-serve; its request is `POST /synthesize` with `text`, `audio_base64`, `reference_text`, `language`, `seed`.

Never put a person's voice sample into the repository: keep it in the private notes and pass its path to the model.
