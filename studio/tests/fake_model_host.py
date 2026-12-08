"""A fake model host for the studio's tests: it answers like an OpenAI-compatible host would, so no real model is ever
loaded or called. `POST /v1/chat/completions` answers the sentences the request asks for as JSON; `POST
/v1/images/generations` answers a flat-coloured PNG of the size asked for; `POST /v1/audio/speech` answers a WAV of a
tone for any sentence; `POST /v1/audio/transcriptions` answers a fixed sentence for any recording.

As a program it prints `fake model host on http://127.0.0.1:<port>/v1` and serves until it is stopped:

    .venv/bin/python studio/tests/fake_model_host.py
"""

from __future__ import annotations

import base64
import io
import json
import re
import struct
import threading
import wave
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
from PIL import Image

PICTURE_COLOUR = (190, 120, 60)                           # flat, so a picture is easy to tell from the page around it
TRANSCRIPTION_TEXT = "Show the four chambers. Then the valves."   # what a transcription host writes down for any recording
SPEECH_SECONDS = 2.0                                     # how long every sentence a speech host speaks lasts


def make_png(width: int,
             height: int,
             colour: tuple[int, int, int] = PICTURE_COLOUR) -> bytes:
    """Give me a PNG of one flat colour."""

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    row = b"\x00" + bytes(colour) * width
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(row * height)) + chunk(b"IEND", b"")


def make_cutout_png(side: int = 64) -> bytes:
    """Give me a PNG with an alpha channel: an opaque square in the middle (the subject, a quarter of the picture), clear all
    round it, what a background-removal host answers for any picture."""

    pixels = np.zeros((side, side, 4), dtype=np.uint8)
    pixels[side // 4:3 * side // 4, side // 4:3 * side // 4] = (200, 60, 40, 255)
    buffer = io.BytesIO()
    Image.fromarray(pixels, mode="RGBA").save(buffer, format="PNG")

    return buffer.getvalue()


def make_wav(seconds: float,
             sample_rate: int = 24000) -> bytes:
    """Give me a WAV of a quiet tone, what a speech host answers for any sentence."""

    count = int(seconds * sample_rate)
    pcm = (0.3 * 32767 * np.sin(2 * np.pi * 220 * np.arange(count) / sample_rate)).astype("<i2")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as wave_file:
        wave_file.setnchannels(1)
        wave_file.setsampwidth(2)
        wave_file.setframerate(sample_rate)
        wave_file.writeframes(pcm.tobytes())

    return buffer.getvalue()


class FakeModelHost:
    """A host on a free local port; `request_list` holds every request body it was sent, in order."""

    def __init__(self) -> None:
        self.request_list: list[dict] = []
        self.speech_refusal = ""                                   # when set, every speech request is refused with this message
        self.saved_voice_list: list[dict] = []                     # the sounds saved on this host, as `GET /v1/voices` lists them
        self.point_list: list[tuple[float, float]] = [(40.0, 30.0), (160.0, 90.0)]   # the points `/v1/images/points` answers, in pixels
        self.voice_refusal: tuple[int, str] | None = None         # when set, a voice made from a description is refused with this HTTP status and message
        host = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args) -> None:
                return

            def do_GET(self) -> None:
                if not self.path.endswith("/voices"):
                    self.send_response(404)
                    self.end_headers()
                    return
                payload = json.dumps({"object": "list", "data": host.saved_voice_list}).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            def do_POST(self) -> None:
                raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                if self.path.endswith("/voices"):                  # a multipart sound saved to copy a voice from, or a description a voice is made from: answered with its voice
                    name = re.search(rb'name="name"\r\n\r\n([^\r]*)', raw).group(1).decode("utf-8")
                    description_match = re.search(rb'name="description"\r\n\r\n([^\r]*)', raw)
                    description = description_match.group(1).decode("utf-8") if description_match else ""
                    host.request_list.append({"path": self.path, "name": name, "description": description,
                                              "has_file": b'name="file"' in raw, "size": len(raw)})
                    if description and host.voice_refusal:
                        status, message = host.voice_refusal
                        payload = json.dumps({"error": {"message": message, "type": "invalid_request_error"}}).encode("utf-8")
                        self.send_response(status)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(payload)))
                        self.end_headers()
                        self.wfile.write(payload)
                        return
                    host.saved_voice_list.append({"engine_list": ["chatterbox", "velvet", "zonos3"], "id": f"clone:{name}",
                                                  "label": name, "kind": "saved"})
                    payload = json.dumps({"id": f"clone:{name}"}).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    return
                if self.path.endswith(("/images/points", "/images/background-removal")):   # a multipart picture, with a sentence for the points
                    prompt_match = re.search(rb'name="prompt"\r\n\r\n([^\r]*)', raw)
                    host.request_list.append({"path": self.path, "prompt": prompt_match.group(1).decode("utf-8") if prompt_match else "",
                                              "has_image": b'name="image"' in raw})
                    if self.path.endswith("/images/points"):
                        answer = {"object": "list", "data": [{"x": x, "y": y} for x, y in host.point_list]}
                    else:
                        answer = {"object": "list", "data": [{"b64_json": base64.b64encode(make_cutout_png()).decode("ascii")}]}
                    payload = json.dumps(answer).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    return
                if self.path.endswith("/audio/transcriptions"):    # a multipart recording: answered with the words the host "heard"
                    host.request_list.append({"path": self.path, "authorization": self.headers.get("Authorization"),
                                              "size": len(raw)})
                    body = {}
                else:
                    body = json.loads(raw or b"{}")
                    host.request_list.append({"path": self.path, "authorization": self.headers.get("Authorization"), **body})
                if self.path.endswith("/audio/transcriptions"):
                    answer = {"text": TRANSCRIPTION_TEXT}
                elif self.path.endswith("/chat/completions"):
                    answer = host.answer_chat(body=body)
                elif self.path.endswith("/images/generations"):
                    answer = host.answer_picture(body=body)
                elif self.path.endswith("/audio/speech") and host.speech_refusal:
                    # a voice the real server cannot speak: HTTP 500 and the providers' error shape, the message worded as
                    # the model server words an engine's refusal
                    payload = json.dumps({"error": {"message": host.speech_refusal, "type": "server_error"}}).encode("utf-8")
                    self.send_response(500)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                    return
                elif self.path.endswith("/audio/speech"):
                    wav = make_wav(seconds=SPEECH_SECONDS)
                    self.send_response(200)
                    self.send_header("Content-Type", "audio/wav")
                    self.send_header("Content-Length", str(len(wav)))
                    self.end_headers()
                    self.wfile.write(wav)
                    return
                else:
                    self.send_response(404)
                    self.end_headers()
                    return
                payload = json.dumps(answer).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/v1"

    def answer_plan(self,
                    prompt: str) -> dict:
        """Answer the plan of a video's scenes: four scenes with the tools the request listed first, then one named wrongly."""

        topic = re.search(r"Topic: (.*)", prompt).group(1)
        tool_name_list = re.findall(r"^([a-z0-9_]+): ", prompt.split("Tools, one per line")[1], flags=re.MULTILINE)
        asked = re.search(r"Plan exactly (\d+) scene", prompt)
        tool_name_list = tool_name_list[:1] + ["text_card"] + tool_name_list[1:] if "text_card" in tool_name_list else tool_name_list
        tool_name_list = list(dict.fromkeys(tool_name_list))   # the second scene is a card of words, when the request lists the tool
        scene_list = [{"tool": tool_name_list[number % len(tool_name_list)], "title": f"{topic}: part {number + 1}",
                       "words": [f"First sentence of part {number + 1}.", f"Second sentence of part {number + 1}."]}
                      for number in range(int(asked.group(1)) if asked else 4)]
        for scene in scene_list:                          # a card of words comes with the content the request asked for
            if scene["tool"] == "text_card" and "text_card schema" in prompt:
                scene["content"] = {"kind": "quote", "text": f"A quote for {scene['title']}", "author": "The studio"}
                scene["actions"] = ["show", "author"]
        if not asked:
            scene_list.append({"tool": "Not A Tool", "title": "", "words": "One sentence that is no list."})

        return {"choices": [{"message": {"content": "<think>plan</think>" + json.dumps({"scenes": scene_list})}}]}

    def answer_chat(self,
                    body: dict) -> dict:
        prompt = body["messages"][-1]["content"]
        if prompt.startswith("Topic: "):
            return self.answer_plan(prompt=prompt)
        count = int(re.search(r"exactly (\d+) sentence", prompt).group(1))
        title = re.search(r"Scene title: (.*)", prompt).group(1)
        sentence_list = [f"Part {number} of {title}: a plain sentence the presenter says." for number in range(1, count + 1)]

        return {"choices": [{"message": {"content": "<think>count the animations</think>"
                                                    + json.dumps({"sentences": sentence_list})}}]}

    def answer_picture(self,
                       body: dict) -> dict:
        width, height = (int(side) for side in body["size"].split("x"))

        return {"data": [{"b64_json": base64.b64encode(make_png(width=width, height=height)).decode("ascii")}]}

    def start(self) -> "FakeModelHost":
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

        return self

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()


if __name__ == "__main__":
    fake_host = FakeModelHost().start()
    print(f"fake model host on {fake_host.url}", flush=True)
    threading.Event().wait()
