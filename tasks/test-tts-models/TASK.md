# Test four speech and voice projects

## Objective
The owner asked (Telegram #3, Dec 3): "create a task to test those". Find out, for each of the four, whether it runs on this Dell (RTX A2000 4 GB, 32 GB RAM) and how its voice sounds against Kokoro (draft voice) and Chatterbox Turbo (cloned voice). Reached when each has a verdict with a sample file.

## Judging rule (owner, Dec 3)
Each verdict is about usability in our Studio: could it make a scene's voice (narration of a video, one scene at a time, a cloned voice, quality and speed on the Dell's 4 GB card), and what would wiring it into the Studio need? Dust to Dominion and TalkWithMe: is anything in them usable for the Studio at all?

## Sub-objectives
1. MOSS-TTS (https://github.com/OpenMOSS/MOSS-TTS; 8B flagship, also a 1.7B realtime and a ~100M Nano that runs on 4 CPU cores: the Nano or realtime fits the 4 GB card): install, make one sample from the owner's voice reference and one from a plain text. State: not started.
2. Maya-1 TTS (https://huggingface.co/maya-research/maya1; 3B, Apache-2.0; an nf4 build exists at saftle/maya1-nf4 for a small card): same. State: not started.
3. Dust to Dominion (https://github.com/scorbo2/DustToDominion): read what it is, then test. State: not started.
4. TalkWithMe (https://github.com/scorbo2/TalkWithMe): read what it is, then test. State: not started.

## Anti-patterns
- Read the full links before anything: the phone message shows them cut ("https://github.com/Ope...").
- Check free disk before each download; delete a test's models when it ends.
- Never load a model while a language model holds the GPU.

## Trace
- Dec 3: read the READMEs. Dust to Dominion is a work-in-progress pygame game (Python 3.12, spec-first), not a voice project; test = does it start. TalkWithMe is a local chat web app on a llama.cpp server with multi-persona group chats, optional voice cloning TTS and speech input, has a low-VRAM setup video; test = needs a llama.cpp server and a TTS server.

## Todo
- Doing: sub-objectives 1 and 2 (links found by name search).
- Links of all four known now; start with reading Dust to Dominion and TalkWithMe (what they are), after the video draft is sent. of the four projects (asked on Telegram).

- Dec 4: helper report in temp/tts-tests/REPORT-dust-talk.md. Dust to Dominion: starts, nothing usable for the Studio (done). TalkWithMe: not usable as an app; its voice interface (POST /synthesize with text, audio_base64, reference_text; engines behind scorbo2/tts-serve: Chatterbox, Qwen3-TTS, Index-TTS and 12 more) is worth copying as the Studio's one voice interface. MOSS-TTS and Maya-1: helper running.
- Dec 4: MOSS-TTS-Nano and Maya-1 tested (temp/tts-tests/REPORT-moss-maya.md). Nano: runs, clones, slower than real time (about 18 s per 10 s). Maya-1 nf4: runs, no cloning, about 98 s per 10 s. Models left on disk: C:/m, C:/hf, tp/tts-dl, tp/tts-test-venv (remove when testing ends).
- Dec 4: tts-serve tested (temp/tts-tests/REPORT-tts-serve.md): Pocket TTS CPU 5.5 s per 10 s (cloning gated by Hugging Face login), Chatterbox multilingual v3 GPU 14.5 s per 10 s (3957 of 4096 MiB: only just fits), LuxTTS CPU about 10 s per 10 s (made shorter audio from the same text: check for missing words). Samples in temp/tts-tests/tts-serve-samples/. Environments kept in C:/Users/Khale/tp/.
