#!/usr/bin/env python3
"""
FlowCut Edge TTS Server
- POST /tts    Header: X-API-Key   Body: {"text","voice","rate","pitch","volume","style"} -> MP3
- GET  /health -> {"ok": true}
- GET  /voices Header: X-API-Key -> voice list
Env: TTS_API_KEY (required), PORT (default 8000)
Only Python standard library + edge-tts package.
"""
import asyncio
import hmac
import json
import os
import re
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    import edge_tts
except ImportError:
    edge_tts = None

API_KEY = os.environ.get("TTS_API_KEY", "").strip()
PORT = int(os.environ.get("PORT", "8000"))

VOICES = {
    "nabanita": "bn-BD-NabanitaNeural",
    "pradeep": "bn-BD-PradeepNeural",
    "tanishaa": "bn-IN-TanishaaNeural",
    "bashkar": "bn-IN-BashkarNeural",
    "aria": "en-US-AriaNeural",
    "guy": "en-US-GuyNeural",
    "swara": "hi-IN-SwaraNeural",
}
VOICE_RE = re.compile(r"^[a-z]{2}-[A-Z]{2}-[A-Za-z]+Neural$")


def clamp(value, low, high, default):
    try:
        return max(low, min(high, int(value)))
    except Exception:
        return default


def rate_str(rate):
    diff = clamp(rate, 50, 200, 100) - 100
    return f"{diff:+d}%"


def pitch_str(pitch):
    diff = clamp(pitch, 50, 150, 100) - 100
    hz = int(round(diff * 0.5))
    return f"{hz:+d}Hz"


def volume_str(volume):
    diff = clamp(volume, 0, 100, 90) - 100
    return f"{diff:+d}%"


async def synthesize(text, voice, rate, pitch, volume):
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate=rate_str(rate),
        pitch=pitch_str(pitch),
        volume=volume_str(volume),
    )
    chunks = []
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            chunks.append(chunk["data"])
    return b"".join(chunks)


class Handler(BaseHTTPRequestHandler):
    server_version = "FlowCutTTS/1.0"

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)

    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        if not API_KEY:
            return False
        given = self.headers.get("X-API-Key", "")
        return hmac.compare_digest(given, API_KEY)

    def do_GET(self):
        if self.path.rstrip("/") in ("", "/health"):
            self.send_json(200, {"ok": True, "service": "flowcut-edge-tts", "edge_tts": edge_tts is not None})
            return
        if self.path.rstrip("/") == "/voices":
            if not self.authorized():
                self.send_json(401, {"error": "unauthorized"})
                return
            self.send_json(200, {"voices": VOICES})
            return
        self.send_json(404, {"error": "not found"})

    def do_POST(self):
        if self.path.rstrip("/") != "/tts":
            self.send_json(404, {"error": "not found"})
            return
        if not API_KEY:
            self.send_json(503, {"error": "TTS_API_KEY env set kora hoyni"})
            return
        if not self.authorized():
            self.send_json(401, {"error": "unauthorized"})
            return
        if edge_tts is None:
            self.send_json(503, {"error": "edge-tts package install hoyni"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > 200000:
            self.send_json(413, {"error": "request too large"})
            return
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception:
            self.send_json(400, {"error": "invalid json"})
            return
        text = str(data.get("text", "")).strip()
        if not text:
            self.send_json(422, {"error": "text lagbe"})
            return
        if len(text) > 3000:
            self.send_json(422, {"error": "ekbare sorbochcho 3000 okkhor"})
            return
        voice = str(data.get("voice", "")).strip()
        voice_id = str(data.get("voice_id", "")).strip()
        if voice in VOICES:
            voice = VOICES[voice]
        elif not VOICE_RE.match(voice):
            voice = VOICES.get(voice_id, VOICES["nabanita"])
        try:
            audio = asyncio.run(
                synthesize(
                    text,
                    voice,
                    data.get("rate", 100),
                    data.get("pitch", 100),
                    data.get("volume", 90),
                )
            )
        except Exception as exc:
            print("TTS error:", repr(exc), flush=True)
            self.send_json(502, {"error": "voice banano jayni, abar chesta korun"})
            return
        if len(audio) < 1000:
            self.send_json(502, {"error": "voice banano jayni, abar chesta korun"})
            return
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Content-Length", str(len(audio)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(audio)


if __name__ == "__main__":
    if not API_KEY:
        print("WARNING: TTS_API_KEY env set korun, na hole /tts kaj korbe na", flush=True)
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"FlowCut Edge TTS server listening on port {PORT}", flush=True)
    server.serve_forever()
