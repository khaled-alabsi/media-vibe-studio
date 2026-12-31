"""Speak the sentences of videos with a voice of the model server, one file for each sentence.

Run from the program folder:
  .venv/bin/python scripts/video-text/speak_with_server.py <server, such as https://host/v1> <model> <voice> <language code> <language name>
      <folder> [<folder> ...]
Each folder holds <language name>.json, the list translate_drawn_text.py writes; it gets <language name>-00.wav, -01.wav, ... A sentence that has
its file already is not spoken again, so delete the file of a sentence whose words changed.
"""
import argparse
import json
import ssl
import time
import urllib.error
import urllib.request
from pathlib import Path

import certifi

LONGEST_WAIT = 600           # seconds for one sentence, the model's loading included
SMALLEST_WAV = 2000          # bytes; anything smaller holds no sentence


def speak_sentence(server: str,
                   model: str,
                   voice: str,
                   language_code: str,
                   text: str) -> bytes:
    """Give me one sentence as a WAV file's bytes."""

    body = json.dumps({"model": model, "voice": voice, "language": language_code, "input": text, "response_format": "wav"}).encode()
    request = urllib.request.Request(f"{server}/audio/speech", data=body, headers={"Content-Type": "application/json"})
    context = ssl.create_default_context(cafile=certifi.where())
    try:
        with urllib.request.urlopen(request, timeout=LONGEST_WAIT, context=context) as answer:
            sound = answer.read()
    except urllib.error.HTTPError as error:
        raise SystemExit(f"the server refused {text!r}: {error.read().decode(errors='replace')[:400]}") from error
    if not sound.startswith(b"RIFF") or len(sound) < SMALLEST_WAV:
        raise SystemExit(f"the server gave no WAV for {text!r}: {sound[:200]!r}")

    return sound


def main() -> None:
    """Read the command line and speak every sentence that has no file yet."""

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("server")
    parser.add_argument("model")
    parser.add_argument("voice")
    parser.add_argument("language_code")
    parser.add_argument("language_name")
    parser.add_argument("folder", type=Path, nargs="+")
    arguments = parser.parse_args()

    for folder in arguments.folder:
        started = time.time()
        sentence_list = json.loads((folder / f"{arguments.language_name}.json").read_text(encoding="utf-8"))
        spoken_count = 0
        for index, sentence in enumerate(sentence_list):
            out = folder / f"{arguments.language_name}-{index:02d}.wav"
            if out.exists():
                continue
            sound = speak_sentence(server=arguments.server,
                                   model=arguments.model,
                                   voice=arguments.voice,
                                   language_code=arguments.language_code,
                                   text=sentence["text"])
            out.write_bytes(sound)
            spoken_count += 1
        print(f"{folder.name}: {spoken_count} of {len(sentence_list)} sentences spoken now, {time.time() - started:.0f} s", flush=True)


if __name__ == "__main__":
    main()
