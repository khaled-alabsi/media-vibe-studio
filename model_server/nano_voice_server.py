"""The MOSS-TTS Nano voice server: loads Nano once and speaks a request in the owner's cloned voice.

Run with the Python of the Nano environment (it holds torch and transformers; the program's own environment does not):

    C:/Users/Khale/tp/tts-test-venv/Scripts/python.exe model_server/nano_voice_server.py --port 8793

`mvs serve-nano` starts exactly that. It answers `GET /health`, `GET /v1/models` and `POST /v1/audio/speech` (the body
`speech_wire_service` writes: `voice`, `input`) with a mono WAV at the model's own rate (48 kHz); the program that asked
(`nano_speech_service`) brings it to the 24 kHz the other voices speak at. The model runs on the CPU: Nano is as fast there
as on a card, and the card is left to the other models.

Only the standard library is imported at the top; torch, numpy and the Nano code are loaded when the model starts.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPOSITORY_DIR = Path(__file__).resolve().parents[1]
NANO_CODE_DIR = Path("C:/Users/Khale/tp/tts-dl/nano/MOSS-TTS-Nano-main")   # the archive that holds `infer.py`
NANO_MODEL_DIR = "C:/m/n"                                     # short paths: Windows' path limit
NANO_TOKENIZER_DIR = "C:/m/a"
VOICE_SAMPLES = {"owner-nano": REPOSITORY_DIR / "internal" / "voice" / "sample-3-small-room.wav"}   # voice -> the clip it copies
DEFAULT_PORT = 8793


class NanoVoice:
    """The loaded model and its one call; one request runs at a time."""

    def __init__(self, code_dir: Path, model_dir: str, tokenizer_dir: str, device: str) -> None:
        sys.path.insert(0, str(code_dir))
        import infer                                          # the Nano archive's own inference script

        self.infer = infer
        # the same arguments the tested command line used; the text is a placeholder, each request brings its own
        self.base_argv = ["--text", "x", "--device", device, "--disable-wetext-processing", "--checkpoint", model_dir,
                          "--audio-tokenizer-pretrained-name-or-path", tokenizer_dir]
        self.args = infer.parse_args(self.base_argv)
        self.device = infer.resolve_device(self.args.device)
        self.model = infer.load_model(self.args.checkpoint, device=self.device,
                                      dtype=infer.resolve_dtype(self.args.dtype, self.device))
        self.sampling_kwargs = infer.resolve_sampling_kwargs(self.args)
        self.lock = threading.Lock()

    def speak(self, text: str, sample: Path) -> bytes:
        """Give me the WAV (mono, the model's rate) of `text` in the voice of the clip `sample`."""

        import numpy
        import soundfile

        args = self.args
        with self.lock, tempfile.TemporaryDirectory() as work_dir:
            output = str(Path(work_dir) / "out.wav")
            self.model.inference(
                text=text, output_audio_path=output, mode=args.mode, prompt_text=None, prompt_audio_path=str(sample),
                reference_audio_path=args.reference_audio_path, text_tokenizer_path=args.text_tokenizer_path,
                audio_tokenizer_type=self.infer.MOSS_AUDIO_TOKENIZER_TYPE,
                audio_tokenizer_pretrained_name_or_path=args.audio_tokenizer_pretrained_name_or_path,
                device=self.device, nq=args.nq, max_new_frames=args.max_new_frames,
                voice_clone_max_text_tokens=args.voice_clone_max_text_tokens,
                voice_clone_max_memory_per_sample_gb=args.voice_clone_max_memory_per_sample_gb,
                do_sample=bool(args.do_sample), use_kv_cache=True, **self.sampling_kwargs)
            samples, rate = soundfile.read(output, dtype="float32")
        if samples.ndim > 1:
            samples = samples.mean(axis=1)
        buffer = io.BytesIO()
        soundfile.write(buffer, numpy.asarray(samples, dtype="float32"), int(rate), format="WAV", subtype="PCM_16")

        return buffer.getvalue()


def build_handler(voice: NanoVoice) -> type[BaseHTTPRequestHandler]:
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
                self._send_json(200, {"object": "list", "data": [{"id": name, "object": "model"} for name in VOICE_SAMPLES]})
            else:
                self._send_json(404, {"error": {"message": f"no route {self.path}"}})

        def do_POST(self) -> None:
            if self.path.rstrip("/") != "/v1/audio/speech":
                self._send_json(404, {"error": {"message": f"no route {self.path}"}})
                return
            try:
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", "0"))) or b"{}")
                name, text = body.get("voice"), body.get("input")
                if name not in VOICE_SAMPLES:
                    raise ValueError(f"no voice {name!r}; this server speaks {sorted(VOICE_SAMPLES)}")
                if not isinstance(text, str) or not text.strip():
                    raise ValueError("'input' must be a non-empty text")
                started = time.time()
                wav = voice.speak(text=text, sample=VOICE_SAMPLES[name])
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
    parser = argparse.ArgumentParser(description="Serve MOSS-TTS Nano in the owner's cloned voice.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--device", default="cpu", help="cpu (the default: as fast as a card for this model)")
    parser.add_argument("--code-dir", default=str(NANO_CODE_DIR))
    parser.add_argument("--model-dir", default=NANO_MODEL_DIR)
    parser.add_argument("--tokenizer-dir", default=NANO_TOKENIZER_DIR)
    args = parser.parse_args(argv)
    print("loading Nano ...", flush=True)
    voice = NanoVoice(code_dir=Path(args.code_dir), model_dir=args.model_dir, tokenizer_dir=args.tokenizer_dir,
                      device=args.device)
    server = ThreadingHTTPServer((args.host, args.port), build_handler(voice))
    server.daemon_threads = True
    print(f"nano voice server on http://{args.host}:{args.port}/v1 (voices: {', '.join(VOICE_SAMPLES)}); Ctrl-C stops it",
          flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
