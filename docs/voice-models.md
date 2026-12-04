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

## Other models

Other models tested and not chosen: LuxTTS (about 10 seconds per 10 seconds on the processor, clones a voice, produced shorter audio from the same text), Pocket TTS (5.5 seconds, voice cloning needs a Hugging Face login), Maya-1 (no cloning: the voice comes from a written description; about 98 seconds per 10 seconds).

Bigger MOSS-TTS models exist in the same family (the 8B flagship, a 1.7B realtime model, a voice generator that designs voices from a text description, a sound-effect model); they do not fit a 4 GB card. Overview and links: https://github.com/OpenMOSS/MOSS-TTS

A voice server that puts many engines (Chatterbox, Qwen3-TTS, Index-TTS, LuxTTS and others) behind one web request is https://github.com/scorbo2/tts-serve; its request is `POST /synthesize` with `text`, `audio_base64`, `reference_text`, `language`, `seed`.

Never put a person's voice sample into the repository: keep it in the private notes and pass its path to the model.
