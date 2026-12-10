#!/usr/bin/env python3
"""Whisper Flow Free — Cross-platform push-to-talk (Ctrl+Shift) dictation."""

import json
import math
import os
import struct
import threading
import tkinter as tk
import urllib.request
import wave

from pynput import keyboard
import sounddevice as sd

CONFIG_PATH = os.path.expanduser("~/.config/whisper-ptt/config.json")
DEFAULT_CONFIG = {
    "x": 36,
    "y": 48,
    "width": 88,
    "height": 26,
    "bar_count": 8,
    "groq_api_key": "",
}
AUDIO_WAV = os.path.join(os.path.expanduser("~"), ".whisper_flow_tmp.wav")
SAMPLE_RATE = 16000


def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return {**DEFAULT_CONFIG, **json.load(f)}
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(DEFAULT_CONFIG, f, indent=2)
    return dict(DEFAULT_CONFIG)


CFG = load_config()
BAR_COUNT = CFG["bar_count"]


class WaveformPill:
    """Minimal top-left always-on-top pill with green dot and 60 FPS waveform."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.w = CFG["width"]
        self.h = CFG["height"]
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.geometry(f"{self.w}x{self.h}+{CFG['x']}+{CFG['y']}")
        self.root.configure(bg="#141418")

        self.canvas = tk.Canvas(
            self.root, width=self.w, height=self.h, bg="#141418", highlightthickness=0
        )
        self.canvas.pack()

        self.target_bars = [0.12] * BAR_COUNT
        self.display_bars = [0.12] * BAR_COUNT
        self.smooth_level = 0.12
        self.tick = 0
        self.visible = False
        self.root.withdraw()
        self._animate()

    def show(self):
        self.target_bars = [0.12] * BAR_COUNT
        self.display_bars = [0.12] * BAR_COUNT
        self.smooth_level = 0.12
        self.tick = 0
        self.visible = True
        self.root.deiconify()

    def hide(self):
        self.visible = False
        self.root.withdraw()

    def update_level(self, level: float):
        target = max(0.12, min(1.0, level))
        target = min(target, self.smooth_level + 0.25)
        self.smooth_level = self.smooth_level * 0.75 + target * 0.25
        self.tick += 1
        if self.tick % 3 == 0:
            mid = BAR_COUNT // 2
            for i in range(mid - 1):
                self.target_bars[i] = self.target_bars[i + 1]
            for i in range(BAR_COUNT - 1, mid, -1):
                self.target_bars[i] = self.target_bars[i - 1]
            self.target_bars[mid - 1] = self.smooth_level
            self.target_bars[mid] = self.smooth_level

    def _animate(self):
        if self.visible:
            for i in range(BAR_COUNT):
                self.display_bars[i] += (
                    self.target_bars[i] - self.display_bars[i]
                ) * 0.22
            self._draw()
        self.root.after(16, self._animate)

    def _draw(self):
        self.canvas.delete("all")
        # Green indicator dot
        cy = self.h / 2
        self.canvas.create_oval(9, cy - 3.5, 16, cy + 3.5, fill="#22c55e", outline="")

        # Middle-spread waveform bars
        start_x = 24
        bar_w = 2.5
        gap = 4.5
        max_bar_h = self.h - 8
        mid = (BAR_COUNT - 1) / 2.0
        for i, val in enumerate(self.display_bars):
            weight = 1.0 - 0.55 * (abs(i - mid) / (mid + 0.5))
            bh = max(3.0, val * max_bar_h * weight)
            x = start_x + i * (bar_w + gap)
            y = (self.h - bh) / 2.0
            self.canvas.create_rectangle(
                x, y, x + bar_w, y + bh, fill="#f2f2f7", outline=""
            )


class WhisperFlowApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.pill = WaveformPill(root)
        self.typer = keyboard.Controller()
        self.recording = False
        self.pcm_chunks = []
        self.chunk_idx = 0
        self.stream = None
        self.lock = threading.Lock()

    def start_recording(self):
        with self.lock:
            if self.recording:
                return
            self.recording = True
            self.pcm_chunks = []
            self.chunk_idx = 0

        self.root.after(0, self.pill.show)
        self.stream = sd.RawInputStream(
            samplerate=SAMPLE_RATE,
            channels=1,
            dtype="int16",
            blocksize=320,
            callback=self._audio_cb,
        )
        self.stream.start()

    def _audio_cb(self, indata, _frames, _time, _status):
        if not self.recording:
            return
        self.chunk_idx += 1
        if self.chunk_idx <= 12:
            return
        data = bytes(indata)
        self.pcm_chunks.append(data)
        samples = struct.unpack(f"<{len(data) // 2}h", data)
        rms = math.sqrt(sum(s * s for s in samples) / max(1, len(samples)))
        self.pill.update_level(min(1.0, rms / 1500.0))

    def stop_and_transcribe(self):
        with self.lock:
            if not self.recording:
                return
            self.recording = False

        self.root.after(0, self.pill.hide)
        if self.stream:
            self.stream.stop()
            self.stream.close()
            self.stream = None

        pcm_data = b"".join(self.pcm_chunks)
        if len(pcm_data) < SAMPLE_RATE * 2 * 0.25:
            return

        all_samples = struct.unpack(f"<{len(pcm_data) // 2}h", pcm_data)
        overall_rms = math.sqrt(
            sum(s * s for s in all_samples) / max(1, len(all_samples))
        )
        if overall_rms < 220:
            return

        with wave.open(AUDIO_WAV, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(pcm_data)

        groq_key = CFG.get("groq_api_key", "").strip()
        if not groq_key:
            return

        with open(AUDIO_WAV, "rb") as f:
            audio_bytes = f.read()

        boundary = "----WhisperFlowBoundary7MA4YWxkTrZu0gW"
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="audio.wav"\r\n'
            f"Content-Type: audio/wav\r\n\r\n"
        ).encode("utf-8") + audio_bytes + (
            f"\r\n--{boundary}\r\n"
            f'Content-Disposition: form-data; name="model"\r\n\r\n'
            f"whisper-large-v3-turbo\r\n"
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="response_format"\r\n\r\n'
            f"text\r\n"
            f"--{boundary}--\r\n"
        ).encode("utf-8")

        req = urllib.request.Request(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            data=body,
            headers={
                "Authorization": f"Bearer {groq_key}",
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": "curl/8.0",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as resp:
            text = resp.read().decode("utf-8").strip()

        if not text or not any(c.isalnum() for c in text):
            return
        if overall_rms < 450 and text.lower().strip(".!? ") in (
            "thank you",
            "thank you very much",
            "thanks for watching",
            "you",
        ):
            return

        try:
            chat_body = json.dumps(
                {
                    "model": "llama-3.1-8b-instant",
                    "temperature": 0,
                    "messages": [
                        {
                            "role": "system",
                            "content": (
                                "Clean up this voice dictation: remove filler words (um, uh), "
                                "fix punctuation and formatting, and output ONLY the cleaned text "
                                "with no extra commentary."
                            ),
                        },
                        {"role": "user", "content": text},
                    ],
                }
            ).encode("utf-8")
            chat_req = urllib.request.Request(
                "https://api.groq.com/openai/v1/chat/completions",
                data=chat_body,
                headers={
                    "Authorization": f"Bearer {groq_key}",
                    "Content-Type": "application/json",
                    "User-Agent": "curl/8.0",
                },
                method="POST",
            )
            with urllib.request.urlopen(chat_req, timeout=8) as resp:
                chat_data = json.loads(resp.read().decode("utf-8"))
            cleaned = (
                chat_data.get("choices", [{}])[0]
                .get("message", {})
                .get("content", "")
                .strip()
            )
            if cleaned:
                text = cleaned
        except Exception:
            pass

        self.typer.type(text)

    def start_hotkey_listener(self):
        pressed = set()
        ctrl_keys = {keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r}
        alt_keys = {keyboard.Key.alt, keyboard.Key.alt_l, keyboard.Key.alt_r}

        def on_press(key):
            pressed.add(key)
            if (pressed & ctrl_keys) and (pressed & alt_keys) and not self.recording:
                self.start_recording()

        def on_release(key):
            pressed.discard(key)
            if self.recording and not ((pressed & ctrl_keys) and (pressed & alt_keys)):
                threading.Thread(target=self.stop_and_transcribe, daemon=True).start()

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.daemon = True
        listener.start()


if __name__ == "__main__":
    root = tk.Tk()
    app = WhisperFlowApp(root)
    app.start_hotkey_listener()
    root.mainloop()
