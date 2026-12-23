# Voice models for the Studio

The Studio's default voice is Kokoro (voice Puck, with the neon-radio effect). Two more model families make narration in a cloned voice; ZONOS3-Mini, a model of the Mac's model server, is described further down. Both families were tested on the development PC (Windows, RTX A2000 with 4 GB of graphics memory, 32 GB of main memory); the numbers below are from those tests.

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

## A draft speaks Velvet's Jane, or Kokoro at the final voice's pace

An English draft (the Studio's fast preview, and a draft a skill builds with `mvs build`) speaks VelvetVoice's Jane (`velvet:jane`) by default: it was the fastest voice measured, about 10 seconds of work per minute of speech against 11 for Kokoro and 15.5 for ZONOS3. A project whose own voice is a VelvetVoice voice drafts in that voice. Jane speaks at its own pace, so a Velvet draft does not take the final voice's pace. The Studio's "Draft voice" choice switches a draft to Kokoro, and a draft in another language always speaks Kokoro (Velvet speaks English only). A line's take (`take` on an animation of a Studio project, `seed` in a speech request) makes a VelvetVoice voice read the same words in another way, as it does for ZONOS3-Mini; a line with no take is read in the usual one. Velvet's licence is CC BY 4.0: a published video spoken by it carries the credit "Voice: VelvetVoice by Yatharth Sharma, CC-BY 4.0".

A Kokoro draft is timed to the final voice, as below; only the full video gets the expensive voice. A voice that speaks the same words slower or faster than Kokoro would make the draft last a different time from the video, so the draft's Kokoro voice is sped up or slowed down by the final voice's pace: the times as long the final voice speaks the same words as Kokoro at speed 1.0. The preview speaks at `1 / pace`.

The paces are saved in `assets/voices/draft-paces.json`, which git keeps. The program writes it; each entry holds the voice, its engine, the Kokoro stand-in, the pace, the speed the voice spoke at, the number of lines measured and the run they came from. A new clone or a new voice changes the timing, so a voice is measured when it is new, and never again after:

1. **After the first full video in a voice with no entry,** the program measures its pace, at the end of the voice phase (phase 3). It takes the first 40 plain narrator lines of that run's own `03_audio` (a line of a character, a repeated line and a line with a term are left out), speaks the same lines in the Kokoro stand-in at speed 1.0, compares each line's whole length, its silence included (the preview and the video both lay each line out whole), and writes the entry. The console prints one line: `draft pace for chatterbox-copy: 1.109, measured on 40 lines`.
2. **A voice that has an entry is never measured again.** The preview reads the file; the draft and the final voice stay in step through it.
3. **To measure a voice again by hand,** run `.venv/bin/python scripts/measure_voice_pace.py <run folder> <final voice> [count] --save`. Without `--save` it prints the seconds per line and the pace and writes nothing. At least 30 lines are needed: one line ranges widely.

| Final voice a project keeps | Draft voice | Pace |
|---|---|---|
| `chatterbox-copy` (speed 1.25) | Kokoro Isabella (`bf_isabella`) | 1.109: 302.5 s of Chatterbox against 272.7 s of Isabella on 40 lines; per line 0.86 to 1.40 |
| a voice with no entry yet, and every Kokoro voice | the voice itself | 1.0 |

- **The stand-in Kokoro voice of a new clone** is the Kokoro voice it copies, when it copies one (Chatterbox speaking `bf_emma` is drafted in `bf_emma`); the owner's recording under Chatterbox, Pocket TTS or Nano, and any other voice, is drafted in Isabella.
- **A Kokoro voice is never measured:** when Kokoro itself is the final voice, the draft is the final voice. German and Turkish videos are never measured either, since Kokoro has no draft for them.
- **An entry belongs to a voice and an engine.** The same name spoken by another engine (`bf_emma` by Chatterbox or by Kokoro) is another voice, and only the one measured has a pace.
- **The speed of the final voice is part of its pace.** A pace is measured at one speed (1.25 for `chatterbox-copy`); a project that keeps another speed (`chatterbox-copy@1.15`) gets the pace rescaled by measured speed over its speed, here 1.109 x 1.25 / 1.15.
- **Kokoro takes speeds from 0.5 to 2.0.** A pace outside that range is drafted at the nearest speed it takes, so the draft then lasts a different time from the video.
- **Only the narrator is paced.** A character's voice is spoken at its own pace in the full video, so the draft leaves it at 1.0.
- **Where the code is:** `draft_pace_service.record_pace_if_new` (called by phase 3, `graph/nodes/narrate_node.py`) measures and writes; `draft_voice_file_service` reads and writes the file; `tts_service.find_draft_voice` gives the preview its voice and pace; `Speaker` in `studio/server/preview_video_service.py` applies it.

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
- **Copying needs a token.** Pocket TTS keeps the weights that copy a voice locked on Hugging Face (https://huggingface.co/kyutai/pocket-tts): accept its terms there, then start the voice server (`mvs-sp serve-models`) with `HF_TOKEN` in its environment. Without it the built-in voices still speak, and a copy answers with one sentence: "This voice copies a recording; its model is locked on Hugging Face until your token may read gated models". A recording that changes under the same path is not re-spoken from the cache: delete the files in `.cache/tts/`.
- **Install.** `pip install pocket-tts` (it is in `requirements/requirements-host.txt`); the first line it speaks downloads the weights: 0.42 GB for the model that copies a voice, and 0.48 GB for the one without cloning when the first is locked.
- **Rejected voices.** The page never offers Pocket TTS's Alba or Marius (table above).

## ZONOS3-Mini on the model server

**Qwen3-TTS is not recommended and is never used, so it was removed from the program. Never add it back.**

`mvs-sp serve-models` speaks with ZONOS3-Mini on a Mac with Apple silicon, and it takes a mood. `GET /v1/models` lists it as `zonos3`, and the Studio's speech model menu offers it.

| | ZONOS3-Mini |
|---|---|
| Model | Zyphra's ZONOS3-Mini (Apache-2.0), `Zyphra/ZONOS3-Mini`, run by Zyphra's own MLX server |
| Voices | 27 stock voices, and a copy of any sound you upload |
| Languages | the model's own list; `en` is spoken as `en_us`, `fr` as `fr_fr`, `pt` as `pt_br` and `zh` as `cmn` |
| Mood | emotion numbers |
| First use downloads | 1.2 GB of model files and 58 MB of Zyphra's server code |
| Work for 1 second of speech | about 0.32 s on an M1 Pro |

ZONOS3-Mini fetches its files from Hugging Face the first time a line is asked for, with the token in `HF_TOKEN` when it is set, and a stalled download resumes. It runs as a second process that the voice server starts with the first line and ends when it ends; its log is `.cache/zonos3-server.log`. It needs the packages of `pip install -e ".[host]"`.

Set `narration.zonos3.modelDir` and `narration.zonos3.sourceDir` in `playbook.local.json` to keep the files on another disk. They default to folders under `assets/downloaded/models/`.

### ZONOS3-Mini on a computer with an NVIDIA card

Zyphra's MLX server runs on Apple silicon only. On a computer with an NVIDIA card (CUDA), the voice server starts the program's own `model_server/zonos3_cuda_server.py` instead, as the same kind of second process, and sends it the same request. The mood handling, the line's own numbers, seed and word spans work the same. The stock voices speak from their reference codes; a copied sound is read by the model's speaker encoder.

1. Run `python scripts/setup_zonos3_cuda.py` once, with Python 3.12. It makes `assets/downloaded/models/zonos3-mini/venv` and installs `requirements/requirements-zonos3-cuda.txt` into it (about 3 GB with torch for CUDA 12.8). ZONOS3's code asks for other versions of torch and transformers than the rest of the model server, so it gets its own environment. A Python made elsewhere is named in `narration.zonos3.cudaPython`.
2. The first line spoken fetches the model's PyTorch files (10.3 GB, a stalled download resumes) into `narration.zonos3.cudaModelDir`, default `assets/downloaded/models/zonos3-mini/hf`, laid out as a Hugging Face cache, and Zyphra's server code and stock voices into `narration.zonos3.sourceDir`. Set `cudaModelDir` to a cache that already holds them and nothing is downloaded.
3. A missing Python is said before anything is downloaded. The log is `.cache/zonos3-server.log`.

On a 4 GB card (an RTX A2000) the server holds about 3.1 GB once it has spoken a line (the card's peak while speaking was 2.6 GB), so no second large voice model fits beside it on that card. The first line takes about 48 s (the model's parts load from disk the first time); after that a line takes 0.66 to 0.9 s of work for each second of speech.

### Ask for a line

Name the engine in `model` and a voice in `voice`; `instructions` takes the mood's name, and the model's own table below turns it into what that model understands.

```bash
curl -s http://localhost:8791/v1/audio/speech -H 'Content-Type: application/json' \
  -d '{"model": "zonos3", "voice": "Wyatt", "instructions": "sad", "input": "The heart pumps blood around the body."}' \
  -o line.wav
```

A project's voice names the engine in front, so any engine can be asked for one voice: `zonos3:Wyatt`, `zonos3:clone:mum`. A voice with no engine in front is spoken by the language's engine.

### Moods

Eleven moods are offered: neutral, calm, happy, surprised, sad, angry, warm, excited, serious, curious and unsure. Neutral sends no mood to ZONOS3-Mini. The table is `narration.zonos3.moods` in `playbook.default.json`.

| Mood | ZONOS3-Mini gets |
|---|---|
| calm | `emotions.serene` 4 |
| happy | `emotions.happy` 3 |
| surprised | `emotions.surprised` 3 |
| sad | `emotions.sad` 5 |
| angry | `emotions.angry` 3 |
| warm | `emotions.content` 3 |
| excited | `emotions.ecstatic` 3 |
| serious | `mood.dominance` 3, `delivery.conversational` -3 |
| curious | `emotions.interested` 3 |
| unsure | `emotions.confused` 2, `disfluency.disfluent` 4 |

### Letting a strong ZONOS3-Mini mood relax over a line

ZONOS3-Mini copies the style of the speech it has already spoken, so a strong mood pushed at full strength over a whole line can climb in pitch and loudness towards shouting. Zyphra's "steer then hold" sets the mood's numbers to full strength for the first `onsetSeconds` of speech, ramps them down over `rampSeconds` to `hold` times their strength, and keeps them there. Measured on the development PC, `emotions.happy` 2 with `hold` 0.35, `onsetSeconds` 0.5 and `rampSeconds` 0.7 kept the second half of a line within 0.3 to 0.7 dB of its first half; `emotions.happy` 5 with no steer rose up to 4.6 dB.

By default nothing is sent and every line sounds as before. Three places can set it, and the nearest one wins:

1. A line that carries its own (`steer` of the announcer's line numbers).
2. A voice personality's file: `"zonos3Steer": {"hold": 0.35, "onsetSeconds": 0.5, "rampSeconds": 0.7}`.
3. The program's default, `narration.zonos3.steer` in `playbook.local.json` (same three numbers; `null` sends nothing).

`hold` is 0 to 1 (1 is no release), the two seconds are 0 to 600. A number left out is Zyphra's own default for it (onset 4 s, ramp 1 s, hold 0.35). A request to `/v1/audio/speech` can carry the same as `"steer": {"hold": 0.35, "onsetSeconds": 0.5, "rampSeconds": 0.7}`. The voice server turns it into Zyphra's request fields `steer_hold`, `steer_onset_seconds` and `steer_ramp_seconds`.

### Voices and sounds to copy

`GET /v1/voices` lists the built-in voices of Kokoro (its English voices, read from its voice table) and of Piper (one for each model file with its `.onnx.json` beside it), the built-in voices of Pocket TTS Turkish (the recordings in its model folder, none when it is not downloaded), Pocket TTS English (`pocket-<name>`), tiny-voca (`F2`, `M2`), Chatterbox (`default`, its own voice, and `chatterbox-copy` when the settings name a recording to copy), Ming (each voice `narration.ming.voices` describes) and Nano (`owner-nano`), the stock voices of ZONOS3-Mini and VelvetVoice (`kind` is `stock`, `engine` names the model that speaks it) and every saved sound (`kind` is `saved`, with `engine_list` naming the models that can copy it). `POST /v1/voices` saves a sound: a form with a `name` field and a `file` part answers `{"id": "clone:<name>"}`, and a name that is used again replaces the sound.

```bash
curl -s http://localhost:8791/v1/voices -F name=mum -F file=@mum.wav
```

ZONOS3-Mini and Chatterbox copy a saved sound, by naming `clone:<name>` as the voice. The saved sounds live in the folder `voices/` of the computer that runs the model server, or in `narration.savedVoicesDir`, and git ignores `voices/`. A sound saved again under the same name is not spoken again from the cache: delete the files in `.cache/tts/`.

ZONOS3-Mini copies a sound with its speaker encoder, which is part of the 1.2 GB. `narration.zonos3.cloneMode` set to `reference` copies more closely and fetches 5.5 GB more on the first copy; it is off by default.

### In the Studio

The Voice tab's "Language and narrator" section has a "The speech model" menu: the usual voices (Kokoro and Pocket TTS), Chatterbox, VelvetVoice and ZONOS3-Mini. A model other than the usual ones shows its own voices in "The narrator's voice", then the saved sounds as "Copy of <name>". For Chatterbox and ZONOS3-Mini, "Upload a sound to copy its voice" saves a sound under the name typed beside it, or under its file name, and chooses it. The sound is saved on the voice server, so the menu lists it the next time without another upload.

## Voice personalities

A voice personality says which mood each line is spoken in and how strong each mood sounds, and works with any voice and any speech model, so the same personality can speak with Kokoro, Chatterbox or ZONOS3-Mini.

Six personalities come with the program, each a file in `assets/voice-personalities/`:

| Personality | How it speaks |
|---|---|
| Iri | Level-headed and curious. Calm for facts, curious for questions, a lift only when a result is good or surprising. Counted from two real videos, whose lines are in `iri.md`. |
| Sunny | Warm and happy, smiling through numbers too, and gentle when something goes wrong. |
| Spark | Very excited, with big highs and a quick pace. A bad result is a shock, not a sigh. |
| Anchor | Calm and serious like a news reader, with small swings between moods and a slightly slower pace. |
| Wren | Very surprised and happy when a result is good, unsure and disappointed when it is not, calm for facts and numbers, warm to greet and to say goodbye. Counted from a game video, whose lines are in `wren.md`. |
| Blitz | A very alive game show host: loud and excited for the opening lines and the goodbye, very surprised and happy when a result is good, unsure and disappointed when it is not, calm only for a short setup. Made for the game benchmark video, as a louder sibling of Wren. |

To add another, write a `.json` file of the same shape beside them: it appears in the Studio's menu and in `--personality`.

### In the Studio

The Voice tab's "Language and narrator" section has a "Personality" menu below "The speech model". With a personality chosen, you write no mood tags, and the mood menu of each animation starts at "Mood: by the personality". A mood you pick for one animation stays, whichever personality is chosen. Picking "by the personality" again hands that animation back.

Choose "Custom: I write the mood tags" to give the moods yourself. A mood tag is a mood's name in square brackets, as in `[excited]Twelve of twelve! [calm]Here is how.`, and the voice says each part in its own mood. The buttons under the words box put a tag in at the place of the cursor. A project that never chose a personality is Custom.

A tag is never read out and never counted in the animation's length. With a personality chosen, a tag you left in the words is also ignored, and the personality's moods speak instead.

### In a run

Pass `--personality iri` (or another name) to `run`. A run that follows a Studio project takes the personality that project chose.

Before the narration is spoken, a mood step gives each line of the script its mood from the personality's rules. In a run that uses the program's own model, that model answers it. In a run played through an agent (skill mode), the agent answers it. When no answer comes, the program gives each line the mood of its kind: a greeting, a number, a question, a good result, a bad result, a goodbye or a plain fact. A video without a voice never asks for moods.

The Studio's quick voice preview always gives the moods by the kind of line, so it can differ from the video a run makes.

### For agents that drive the Studio

`get_options` lists the personalities with a sentence about each, and `set_project_settings` takes `personality` (a name from that list, or `custom`). `set_animation` and `add_animation` take a `mood`: a mood sets it by hand, and an empty `mood` in `set_animation` hands the animation back to the personality.

## Other models

Other models tested and not chosen: LuxTTS (about 10 seconds per 10 seconds on the processor, clones a voice, produced shorter audio from the same text), Maya-1 (no cloning: the voice comes from a written description; about 98 seconds per 10 seconds).

Bigger MOSS-TTS models exist in the same family (the 8B flagship, a 1.7B realtime model, a voice generator that designs voices from a text description, a sound-effect model); they do not fit a 4 GB card. Overview and links: https://github.com/OpenMOSS/MOSS-TTS

A voice server that puts many engines (Chatterbox, Index-TTS, LuxTTS and others) behind one web request is https://github.com/scorbo2/tts-serve; its request is `POST /synthesize` with `text`, `audio_base64`, `reference_text`, `language`, `seed`.

Never put a person's voice sample into the repository: keep it in the private notes and pass its path to the model.
