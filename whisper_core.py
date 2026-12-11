"""Shared logic for Whisper Flow: config, audio checks, transcription, LLM cleanup."""

import http.client
import io
import json
import os
import threading
import urllib.parse
import uuid
import wave

import numpy as np

CONFIG_PATH = os.path.expanduser("~/.config/whisper-ptt/config.json")
SAMPLE_RATE = 16000
BYTES_PER_SEC = SAMPLE_RATE * 2

BASE_CONFIG = {
    "x": 36,
    "y": 48,
    "width": 88,
    "height": 26,
    "bar_count": 8,
    "groq_api_key": "",
    "use_llm": False,
    "llm_prompt": "",
    "hotkey_hold_ms": 150,
}

MIN_DURATION_S = 0.25
SILENCE_RMS = 300
HALLUCINATIONS = {"thank you", "thank you very much", "thanks for watching", "you"}


class TranscriptionError(Exception):
    """Raised when a speech-to-text or LLM request fails."""


class OfflineError(TranscriptionError):
    """The API could not be reached at all (no internet, DNS, timeout)."""


def load_config(extra_defaults=None):
    defaults = {**BASE_CONFIG, **(extra_defaults or {})}
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return {**defaults, **json.load(f)}
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(defaults, f, indent=2)
    return dict(defaults)


def rms(pcm: bytes) -> float:
    samples = np.frombuffer(pcm, dtype=np.int16)
    if samples.size == 0:
        return 0.0
    return float(np.sqrt(np.mean(samples.astype(np.float32) ** 2)))


def to_wav(pcm: bytes) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm)
    return buf.getvalue()


class _KeepAliveClient:
    """One persistent HTTPS connection per host, reconnecting on failure."""

    def __init__(self, host: str):
        self.host = host
        self.conn = None
        self.lock = threading.Lock()

    def warm(self):
        """Open the connection ahead of time (e.g. when recording starts)."""
        with self.lock:
            if self.conn is None:
                try:
                    self.conn = http.client.HTTPSConnection(self.host, timeout=15)
                    self.conn.connect()
                except OSError:
                    self.conn = None

    def request(self, method, path, body, headers, timeout):
        headers = {"User-Agent": "whisper-flow/1.0", **headers}
        with self.lock:
            for attempt in range(2):
                if self.conn is None:
                    self.conn = http.client.HTTPSConnection(self.host, timeout=timeout)
                self.conn.timeout = timeout
                if self.conn.sock is not None:
                    self.conn.sock.settimeout(timeout)
                try:
                    self.conn.request(method, path, body=body, headers=headers)
                    resp = self.conn.getresponse()
                    data = resp.read()
                except (http.client.HTTPException, OSError) as e:
                    self.conn.close()
                    self.conn = None
                    if attempt == 1:
                        raise OfflineError(f"{self.host}: {e}") from e
                    continue  # stale keep-alive socket; retry once on a fresh one
                if resp.status >= 400:
                    raise TranscriptionError(
                        f"{self.host} HTTP {resp.status}: {data[:200].decode('utf-8', 'replace')}"
                    )
                return data
        raise TranscriptionError(f"{self.host}: request failed")


GROQ = _KeepAliveClient("api.groq.com")
DEEPGRAM = _KeepAliveClient("api.deepgram.com")


def groq_transcribe(wav: bytes, key: str) -> str:
    boundary = "----WhisperFlow" + uuid.uuid4().hex
    body = (
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="file"; filename="audio.wav"\r\n'
        "Content-Type: audio/wav\r\n\r\n"
    ).encode() + wav + (
        f"\r\n--{boundary}\r\n"
        'Content-Disposition: form-data; name="model"\r\n\r\n'
        "whisper-large-v3-turbo\r\n"
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="response_format"\r\n\r\n'
        "text\r\n"
        f"--{boundary}--\r\n"
    ).encode()
    data = GROQ.request(
        "POST",
        "/openai/v1/audio/transcriptions",
        body,
        {
            "Authorization": f"Bearer {key}",
            "Content-Type": f"multipart/form-data; boundary={boundary}",
        },
        timeout=15,
    )
    return data.decode("utf-8").strip()


def deepgram_transcribe(wav: bytes, key: str) -> str:
    query = urllib.parse.urlencode(
        {"model": "nova-2", "smart_format": "true", "punctuate": "true"}
    )
    data = DEEPGRAM.request(
        "POST",
        f"/v1/listen?{query}",
        wav,
        {"Authorization": f"Token {key}", "Content-Type": "audio/wav"},
        timeout=15,
    )
    payload = json.loads(data.decode("utf-8"))
    return (
        payload.get("results", {})
        .get("channels", [{}])[0]
        .get("alternatives", [{}])[0]
        .get("transcript", "")
        .strip()
    )


def llm_cleanup(text: str, key: str, prompt: str) -> str:
    """Optional post-processing; returns the original text on any failure."""
    body = json.dumps(
        {
            "model": "llama-3.1-8b-instant",
            "temperature": 0,
            "messages": [
                {"role": "system", "content": prompt},
                {"role": "user", "content": text},
            ],
        }
    ).encode()
    try:
        data = GROQ.request(
            "POST",
            "/openai/v1/chat/completions",
            body,
            {"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            timeout=8,
        )
        cleaned = (
            json.loads(data.decode("utf-8"))
            .get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )
    except (TranscriptionError, ValueError):
        return text
    return cleaned or text


def should_transcribe(pcm: bytes) -> bool:
    """Reject accidental taps and silence (prevents Whisper hallucinations)."""
    return len(pcm) >= BYTES_PER_SEC * MIN_DURATION_S and rms(pcm) >= SILENCE_RMS


def filter_text(text: str, pcm: bytes) -> str:
    """Drop empty output and common Whisper hallucinations on quiet/short clips."""
    if not text or not any(c.isalnum() for c in text):
        return ""
    quiet_or_short = rms(pcm) < 800 or len(pcm) < BYTES_PER_SEC * 1.8
    if quiet_or_short and text.lower().strip(".!? ") in HALLUCINATIONS:
        return ""
    return text


def transcribe(pcm: bytes, cfg: dict, local_fallback=None) -> str:
    """Full pipeline: gate -> STT -> filter -> optional LLM. Returns "" for nothing to type.

    Raises TranscriptionError when no backend is configured or a request fails.
    """
    if not should_transcribe(pcm):
        return ""
    wav = to_wav(pcm)
    groq_key = cfg.get("groq_api_key", "").strip()
    dg_key = cfg.get("deepgram_api_key", "").strip()
    try:
        if groq_key:
            text = groq_transcribe(wav, groq_key)
        elif dg_key:
            text = deepgram_transcribe(wav, dg_key)
        else:
            raise TranscriptionError(f"No API key set in {CONFIG_PATH}")
    except OfflineError:
        # Only fall back to the local model when the API is unreachable;
        # HTTP errors (bad key, rate limit) are reported instead.
        if not local_fallback:
            raise
        text = local_fallback(wav)
        groq_key = ""  # LLM cleanup needs the network too

    text = filter_text(text, pcm)
    prompt = cfg.get("llm_prompt", "").strip()
    if text and groq_key and cfg.get("use_llm") and prompt:
        text = llm_cleanup(text, groq_key, prompt)
    return text


def warm_connections(cfg: dict):
    """Pre-open the HTTPS connection while the user is still speaking."""
    if cfg.get("groq_api_key", "").strip():
        threading.Thread(target=GROQ.warm, daemon=True).start()
    elif cfg.get("deepgram_api_key", "").strip():
        threading.Thread(target=DEEPGRAM.warm, daemon=True).start()


class HoldHotkey:
    """Ctrl+Shift push-to-talk that only fires after a short, clean hold.

    Recording starts once Ctrl and Shift have both been held for `hold_ms`
    with no other key pressed; pressing any other key during that window
    (e.g. Ctrl+Shift+T) cancels it. Releasing either modifier stops recording.
    Feed it with press(kind)/release(kind) where kind is "ctrl", "shift" or "other".
    """

    def __init__(self, hold_ms, on_start, on_stop):
        self.hold_s = max(0, hold_ms) / 1000.0
        self.on_start = on_start
        self.on_stop = on_stop
        self.ctrl = False
        self.shift = False
        self.others = 0
        self.tainted = False  # another key was used in this chord
        self.active = False
        self.timer = None
        self.lock = threading.Lock()

    def _cancel_timer(self):
        if self.timer:
            self.timer.cancel()
            self.timer = None

    def _fire(self):
        with self.lock:
            self.timer = None
            if self.ctrl and self.shift and not self.others and not self.tainted:
                self.active = True
            else:
                return
        self.on_start()

    def press(self, kind):
        with self.lock:
            if kind == "ctrl":
                self.ctrl = True
            elif kind == "shift":
                self.shift = True
            else:
                self.others += 1
                self.tainted = True
                self._cancel_timer()
                return
            if self.ctrl and self.shift and not self.active and not self.tainted and not self.timer:
                self.timer = threading.Timer(self.hold_s, self._fire)
                self.timer.daemon = True
                self.timer.start()

    def release(self, kind):
        stop = False
        with self.lock:
            if kind == "ctrl":
                self.ctrl = False
            elif kind == "shift":
                self.shift = False
            else:
                self.others = max(0, self.others - 1)
            if not (self.ctrl and self.shift):
                self._cancel_timer()
                if self.active:
                    self.active = False
                    stop = True
            if not self.ctrl and not self.shift and not self.others:
                self.tainted = False
        if stop:
            self.on_stop()
