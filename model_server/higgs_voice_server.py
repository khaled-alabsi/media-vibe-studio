"""The Higgs TTS 3 voice server: loads Higgs once on an NVIDIA card and speaks a request in the Arabic reference voice.

Run with the Python of the Higgs environment (it holds torch, torchaudio and transformers; the program's own environment
does not):

    C:/Users/Khale/arabic-tts/higgs/Scripts/python.exe model_server/higgs_voice_server.py --port 8794

`mvs serve-higgs` starts exactly that. It answers `GET /health`, `GET /v1/models` and `POST /v1/audio/speech` (the body
`speech_wire_service` writes: `voice`, `input`) with a mono WAV at the model's own rate (24 kHz); the program that asked
(`higgs_speech_service`) brings it to the 24 kHz the other voices speak at. Its weights come from the models folder only,
never from the network: Higgs TTS 3 is published as `bosonai/higgs-tts-3-4b` and run through the transformers packaging
of the same weights, `multimodalart/higgs-audio-v3-tts-4b-transformers`, as the voice benchmark did.

Only the standard library is imported at the top; torch, numpy and the model are loaded when the model starts.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPOSITORY_DIR = Path(__file__).resolve().parents[1]
MODEL_REPOSITORY = "multimodalart/higgs-audio-v3-tts-4b-transformers"   # the transformers packaging of the same weights
MODELS_DIR = "C:/models/hf"                                   # where the PC keeps Hugging Face's model files
VOICE_FOLDER = REPOSITORY_DIR / "internal" / "voice" / "higgs"   # `<voice>.wav` and `<voice>.txt` (its transcript) of each voice
VOICE_NAMES = ("arabic-thaddeus",)                            # voice -> the first 5.2 s of Thaddeus's Arabic recording it copies
SEED = 42                                                     # the model samples its output; a fixed seed makes a line repeatable
TEMPERATURE = 0.7                                             # the model card's voice cloning example
TOP_P = 0.95                                                  # the model card's voice cloning example
DEFAULT_PORT = 8794


class HiggsVoice:
    """The loaded model and its one call; one request runs at a time."""

    def __init__(self,
                 models_dir: str,
                 voice_folder: Path,
                 device: str) -> None:
        import soundfile
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(MODEL_REPOSITORY, cache_dir=models_dir, local_files_only=True)
        self.model = AutoModelForCausalLM.from_pretrained(MODEL_REPOSITORY, trust_remote_code=True, dtype=torch.bfloat16,
                                                          cache_dir=models_dir, local_files_only=True,
                                                          device_map={"": device}).eval()   # onto the device while it loads: no second copy in main memory first
        self.reference_dict = {}                              # voice -> (samples, rate, transcript)
        for name in VOICE_NAMES:
            samples_array, rate = soundfile.read(str(voice_folder / f"{name}.wav"), dtype="float32", always_2d=True)
            samples = torch.from_numpy(samples_array.T.copy())                  # (channels, samples) as torchaudio gave it
            transcript = (voice_folder / f"{name}.txt").read_text(encoding="utf-8").strip()
            self.reference_dict[name] = (samples, rate, transcript)
        self.lock = threading.Lock()

    def speak(self, text: str, voice: str) -> bytes:
        """Give me the WAV (mono, the model's rate) of `text` in the reference voice `voice`."""

        import numpy
        import soundfile

        reference_samples, reference_rate, reference_text = self.reference_dict[voice]
        with self.lock:
            self.torch.manual_seed(SEED)
            samples = self.model.generate_speech(text, self.tokenizer, reference_audio=reference_samples,
                                                 reference_sample_rate=reference_rate, reference_text=reference_text,
                                                 temperature=TEMPERATURE, top_p=TOP_P)
        buffer = io.BytesIO()
        soundfile.write(buffer, numpy.asarray(samples.cpu(), dtype="float32").reshape(-1), int(self.model.config.sample_rate),
                        format="WAV", subtype="PCM_16")

        return buffer.getvalue()


def build_handler(voice: HiggsVoice) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_json(self, status: int, payload: dict) -> None:
            self._send(status, json.dumps(payload).encode("utf-8"), "application/json")

        def do_GET(self) -> None:
            if self.path == "/health":
                self._send_json(200, {"status": "ok"})
            elif self.path.rstrip("/") == "/v1/models":
                self._send_json(200, {"object": "list", "data": [{"id": name, "object": "model"} for name in VOICE_NAMES]})
            else:
                self._send_json(404, {"error": {"message": f"no route {self.path}"}})

        def do_POST(self) -> None:
            if self.path.rstrip("/") != "/v1/audio/speech":
                self._send_json(404, {"error": {"message": f"no route {self.path}"}})
                return
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
                name, text = body.get("voice"), body.get("input")
                if name not in VOICE_NAMES:
                    raise ValueError(f"no voice {name!r}; this server speaks {sorted(VOICE_NAMES)}")
                if not isinstance(text, str) or not text.strip():
                    raise ValueError("'input' must be a non-empty text")
                started = time.time()
                wav = voice.speak(text=text, voice=name)
                print(f"spoke {len(text)} characters in {time.time() - started:.1f} s", flush=True)
            except ValueError as refused:
                self._send_json(400, {"error": {"message": str(refused)}})
                return
            except Exception as failed:  # noqa: BLE001  the caller gets the failure as an HTTP 500 with its message
                self._send_json(500, {"error": {"message": f"{type(failed).__name__}: {failed}"}})
                return
            self._send(200, wav, "audio/wav")

        def log_message(self, format: str, *args) -> None:
            print(f"{self.address_string()} {format % args}", flush=True)

    return Handler


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Serve Higgs TTS 3 in the Arabic reference voice.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--models-dir", default=MODELS_DIR, help="the folder that holds the model's files")
    parser.add_argument("--voice-folder", default=str(VOICE_FOLDER), help="the folder of each voice's .wav and .txt")
    parser.add_argument("--device", default="cuda", help="where the model runs: cuda (the PC's NVIDIA card) or mps (a Mac's chip)")
    args = parser.parse_args(argv)
    print(f"loading Higgs TTS 3 on {args.device} ...", flush=True)
    voice = HiggsVoice(models_dir=args.models_dir, voice_folder=Path(args.voice_folder), device=args.device)
    server = ThreadingHTTPServer((args.host, args.port), build_handler(voice))
    server.daemon_threads = True
    print(f"higgs voice server on http://{args.host}:{args.port}/v1 (voices: {', '.join(VOICE_NAMES)}); Ctrl-C stops it",
          flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
