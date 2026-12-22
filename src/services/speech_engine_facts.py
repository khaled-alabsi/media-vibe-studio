"""What the model server's model record says about each voice engine, Whisper and FlashHead, which no setup list holds:
the full name, the maker, the Hugging Face repository, the licence and one line on what it does. Each licence is read
from the model's card on Hugging Face; a model whose card does not settle it says `unknown`.

`memory_gb` is given only where a measured figure is written down in the program."""

from __future__ import annotations

ENGINE_FACT_DICT = {
    "kokoro": {
        "kind": "speech",
        "full_name": "Kokoro-82M",
        "maker": "hexgrad",
        "repository": "hexgrad/Kokoro-82M",
        "licence": "Apache 2.0",
        "does": "A small English voice (82 million parameters) with ready-made voices, on the processor",
    },
    "piper": {
        "kind": "speech",
        "full_name": "Piper",
        "maker": "Open Home Foundation",
        "repository": "rhasspy/piper-voices",
        "licence": "GPL-3.0 (the Piper program); each voice has its own licence on its voice card: thorsten and "
                   "kerstin CC0, mls CC BY 4.0, the others not read",
        "does": "Speaks with small voice files, one for each voice and language, on the processor",
    },
    "chatterbox": {
        "kind": "speech",
        "full_name": "Chatterbox",
        "maker": "Resemble AI",
        "repository": "ResembleAI/chatterbox",
        "licence": "MIT",
        "does": "Speaks many languages with an exaggeration setting, and copies the voice of a saved sound; "
                "each line is read back by Whisper to check its words, so it is slow",
        "memory_gb": 3.5,
    },
    "pocket": {
        "kind": "speech",
        "full_name": "Pocket TTS Turkish",
        "maker": "Wite (wite-tech)",
        "repository": "wite-tech/pocket-tts-turkish",
        "licence": "CC BY 4.0",
        "does": "A small Turkish voice (about 110 million parameters) that takes one of five emotions for each line, "
                "on the processor",
    },
    "pocket_en": {
        "kind": "speech",
        "full_name": "Pocket TTS",
        "maker": "Kyutai",
        "repository": "kyutai/pocket-tts-without-voice-cloning",
        "licence": "CC BY 4.0",
        "does": "A small English voice (about 100 million parameters) with ready-made voices, on the processor; "
                "numbers are written out as words before it speaks",
    },
    "tiny-voca": {
        "kind": "speech",
        "full_name": "tiny-voca",
        "maker": "n4ze3m",
        "repository": "n4ze3m/tiny-voca",
        "licence": "Apache 2.0",
        "does": "A tiny English voice (4.5 million parameters) in two fixed voices, F2 and M2, that sounds like a game "
                "character, on the processor",
    },
    "ming": {
        "kind": "speech",
        "full_name": "Ming-3.0-tts-0.5B",
        "maker": "inclusionAI",
        "repository": "inclusionAI/Ming-3.0-tts-0.5b",
        "licence": "MIT",
        "does": "Speaks in a voice it designs from a written description; it runs as a program of its own for each line",
    },
    "nano": {
        "kind": "speech",
        "full_name": "MOSS-TTS-Nano",
        "maker": "OpenMOSS",
        "repository": "OpenMOSS-Team/MOSS-TTS-Nano",
        "licence": "unknown (the card says Apache 2.0 and also that the repository is not yet licensed for "
                   "redistribution)",
        "does": "Speaks in a voice cloned from a recording; it runs in a separate server program that this server only "
                "calls",
    },
    "higgs": {
        "kind": "speech",
        "full_name": "Higgs TTS 3",
        "maker": "Boson AI",
        "repository": "bosonai/higgs-tts-3-4b",
        "licence": "Boson Higgs TTS 3 Research and Non-Commercial License; its Creator Use Grant lets a creator make "
                   "and monetise videos with it for free, and embedding it in a product or serving it as a service "
                   "needs a commercial licence from Boson AI",
        "does": "Speaks Arabic and more than 100 other languages in the voice of a reference recording; it runs in a "
                "separate server program on an NVIDIA card that this server only calls",
        "conditions": "Credit \"Boson AI's Higgs Audio\" in the video's audio or description; no voice copying without "
                      "the speaker's consent; AI-made audio is disclosed where the law asks",
        "credit_line": "Powered by Higgs Audio (Boson AI)",
    },
    "zonos3": {
        "kind": "speech",
        "full_name": "ZONOS3-Mini",
        "maker": "Zyphra",
        "repository": "Zyphra/ZONOS3-Mini",
        "licence": "Apache 2.0",
        "does": "Speaks in 27 stock voices or in the voice of a saved sound, with the mood given as emotion numbers; it "
                "runs as a server program of its own that this server starts",
    },
    "whisper-small": {
        "kind": "transcription",
        "full_name": "Whisper small",
        "maker": "OpenAI (converted for faster-whisper by Systran)",
        "repository": "Systran/faster-whisper-small",
        "licence": "MIT (the converted copy); Apache 2.0 (OpenAI's own copy)",
        "does": "Writes down a recording in English, German and Turkish, or finds the language itself, with word times "
                "on request; on the processor",
        "memory_gb": 0.5,
    },
    "flashhead": {
        "kind": "presenter",
        "full_name": "SoulX-FlashHead-1.3B (FlashHead-Lite)",
        "maker": "Soul-AILab",
        "repository": "Soul-AILab/SoulX-FlashHead-1_3B",
        "licence": "Apache 2.0 (the model's weights); Open RAIL-M (the LTX video decoder)",
        "does": "Makes a clip of a face picture speaking a narration; it runs as a program of its own for each clip",
    },
}
