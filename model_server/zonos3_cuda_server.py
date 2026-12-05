"""The ZONOS3-Mini voice server for an NVIDIA card: loads the model once on the card and speaks a line for each request, in
a stock voice or a voice copied from a sound, with the mood given as emotion numbers.

It takes the request Zyphra's own Mac server takes (`POST /v2/generate`, the body `zonos3_speech_service` writes) and answers
a mono WAV, so the program asks both the same way. Run with the Python that holds ZONOS3's packages (torch with CUDA,
`zonos3`); the program's own environment does not (`scripts/setup_zonos3_cuda.py` makes one):

    python model_server/zonos3_cuda_server.py --port 8799 --lm-dir <the model's lm/zonos3_mini folder> \\
        --steer-bundle <source>/assets/steering/studio_bundle_mect60k_x10.json --default-voices-dir <source>/assets/default_voices

`zonos3_speech_service` starts exactly that, with `PYTHONPATH` on Zyphra's source (`<source>/model/src`), the first time a
line is asked for. It prints its ready line once the model sits on the card.

Only the standard library, numpy and soundfile are imported at the top; torch and zonos3 are loaded when the model starts.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import io
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
import soundfile

READY_LINE = "ZONOS3 CUDA server ready"                       # zonos3_speech_service waits for these words in the output
DEFAULT_PORT = 8799
AUDIO_EXTENSIONS = frozenset({".aac", ".flac", ".m4a", ".mp3", ".ogg", ".opus", ".wav", ".webm"})
CODES_SUFFIX = ".codes.npy"                                   # a stock voice's reference codes, beside its sound
BYTES_PER_GB = 1e9


def build_voice_codes_path_dict(default_voices_dir: Path) -> dict[str, Path]:
    """Give me each stock voice's id (`default_` and 16 letters of the SHA-1 of its sound's path under the folder, the id
    Zyphra's Mac server gives it) with the path of its reference codes."""

    codes_path_dict: dict[str, Path] = {}
    for sound_path in sorted(default_voices_dir.rglob("*")):
        if sound_path.suffix.lower() not in AUDIO_EXTENSIONS or not sound_path.is_file():
            continue
        codes_path = sound_path.with_name(sound_path.stem + CODES_SUFFIX)
        if not codes_path.is_file():
            continue
        relative_path = sound_path.relative_to(default_voices_dir).as_posix()
        codes_path_dict["default_" + hashlib.sha1(relative_path.encode("utf-8")).hexdigest()[:16]] = codes_path

    return codes_path_dict


def build_synthesis_request(body: dict,
                            voice_codes_path_dict: dict[str, Path]) -> dict:
    """Give me `body` as the request ZONOS3's own synthesis takes: a stock voice's id is replaced by that voice's reference
    codes, and the answer's format (which this server always makes WAV) is dropped."""

    request = {name: value for name, value in body.items() if name not in ("format", "speaker_embedding_id")}
    voice_id = body.get("speaker_embedding_id")
    if voice_id:
        if voice_id not in voice_codes_path_dict:
            raise ValueError(f"no stock voice {voice_id!r}; this server holds {len(voice_codes_path_dict)} stock voices")
        request["speaker_reference_codes"] = np.load(file=voice_codes_path_dict[voice_id]).tolist()

    return request


def encode_wav(samples: np.ndarray,
               sample_rate: int) -> bytes:
    """Give me `samples` as a mono 16-bit WAV."""

    buffer = io.BytesIO()
    soundfile.write(file=buffer, data=np.asarray(samples, dtype=np.float32), samplerate=sample_rate, format="WAV",
                    subtype="PCM_16")

    return buffer.getvalue()


class CardSynthesizer:
    """ZONOS3-Mini loaded on the first NVIDIA card: one line in, mono samples out, and the card memory the line peaked at."""

    def __init__(self,
                 lm_dir: Path,
                 steer_bundle: Path) -> None:
        # imported by name here: model packages, which only the computer that serves this model has
        self.torch = importlib.import_module("torch")
        self.synth = importlib.import_module("zonos3.reference.synth")
        generation = importlib.import_module("zonos3.generation")
        text_extra = importlib.import_module("zonos3.models.text_extra")
        language_model_module = importlib.import_module("zonos3.reference.lm")
        release = importlib.import_module("zonos3.utils.release")
        self.sample_rate = int(generation.SAMPLE_RATE)
        self.device = self.torch.device("cuda:0")
        self.dtype = self.torch.bfloat16
        self.language_model = language_model_module.Zonos3LM.load(lm_dir, device=self.device, dtype=self.dtype)
        self.assets = self.synth.ReferenceAssets.load(steer_bundle=str(steer_bundle))
        self.assets.grow(self.language_model)
        self.language_model.append_text_rows(text_extra.TextExtraRows.load(release.RELEASE_TEXT_ROWS))

    def synthesize(self,
                   request: dict) -> np.ndarray:
        """Give me the line `request` asks for as mono float samples at `self.sample_rate`."""

        self.torch.cuda.synchronize()
        self.torch.cuda.reset_peak_memory_stats()
        result = self.synth.synthesize(self.language_model, request, assets=self.assets, device=self.device,
                                       dtype=self.dtype)
        self.torch.cuda.synchronize()

        return np.asarray(result.pcm, dtype=np.float32)

    def measure_peak_gb(self) -> float:
        """Give me the card memory the last line peaked at, in GB."""

        return self.torch.cuda.max_memory_allocated() / BYTES_PER_GB


class ZonosVoice:
    """A synthesizer with the stock voices; one request runs at a time."""

    def __init__(self,
                 synthesizer: CardSynthesizer,
                 voice_codes_path_dict: dict[str, Path]) -> None:
        self.synthesizer = synthesizer                        # anything with `sample_rate`, `synthesize` and `measure_peak_gb`
        self.voice_codes_path_dict = voice_codes_path_dict
        self.lock = threading.Lock()

    def speak(self,
              body: dict) -> bytes:
        """Give me the WAV of the line `body` asks for (`POST /v2/generate`'s body)."""

        request = build_synthesis_request(body=body, voice_codes_path_dict=self.voice_codes_path_dict)
        with self.lock:
            started = time.perf_counter()
            samples = self.synthesizer.synthesize(request)
            seconds = time.perf_counter() - started
        speech_seconds = len(samples) / self.synthesizer.sample_rate
        print(f"spoke {len(body.get('text', ''))} characters as {speech_seconds:.2f} s of speech in {seconds:.2f} s "
              f"({seconds / max(speech_seconds, 1e-9):.2f} s of work per second of speech, card peak "
              f"{self.synthesizer.measure_peak_gb():.2f} GB)", flush=True)

        return encode_wav(samples=samples, sample_rate=self.synthesizer.sample_rate)


class Zonos3Server(ThreadingHTTPServer):
    """The HTTP server that holds the loaded voice for its handler."""

    daemon_threads = True

    def __init__(self,
                 address: tuple[str, int],
                 voice: ZonosVoice) -> None:
        super().__init__(address, _Handler)
        self.voice = voice


class _Handler(BaseHTTPRequestHandler):

    def _send(self,
              status: int,
              body: bytes,
              content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self,
                   status: int,
                   payload: dict) -> None:
        self._send(status=status, body=json.dumps(payload).encode("utf-8"), content_type="application/json")

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json(status=200, payload={"status": "ok"})
        else:
            self._send_json(status=404, payload={"error": {"message": f"no route {self.path}"}})

    def do_POST(self) -> None:
        if self.path.rstrip("/") != "/v2/generate":
            self._send_json(status=404, payload={"error": {"message": f"no route {self.path}"}})
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
            if not isinstance(body.get("text"), str) or not body["text"].strip():
                raise ValueError("'text' must be a non-empty text")
            wav = self.server.voice.speak(body=body)
        except ValueError as refused:
            self._send_json(status=400, payload={"error": {"message": str(refused)}})
            return
        except Exception as failed:  # noqa: BLE001  the caller gets the failure as an HTTP 500 with its message
            self._send_json(status=500, payload={"error": {"message": f"{type(failed).__name__}: {failed}"}})
            return
        self._send(status=200, body=wav, content_type="audio/wav")

    def log_message(self,
                    format: str,
                    *args) -> None:
        print(f"{self.address_string()} {format % args}", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve ZONOS3-Mini on an NVIDIA card.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--lm-dir", required=True, type=Path, help="the model's lm/zonos3_mini folder")
    parser.add_argument("--steer-bundle", required=True, type=Path, help="Zyphra's steering bundle (a .json)")
    parser.add_argument("--default-voices-dir", required=True, type=Path, help="Zyphra's folder of stock voices")
    arguments = parser.parse_args(argv)
    print("loading ZONOS3-Mini ...", flush=True)
    voice = ZonosVoice(synthesizer=CardSynthesizer(lm_dir=arguments.lm_dir, steer_bundle=arguments.steer_bundle),
                       voice_codes_path_dict=build_voice_codes_path_dict(default_voices_dir=arguments.default_voices_dir))
    server = Zonos3Server(address=(arguments.host, arguments.port), voice=voice)
    print(f"{READY_LINE} on http://{arguments.host}:{server.server_address[1]} "
          f"({len(voice.voice_codes_path_dict)} stock voices); Ctrl-C stops it", flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
