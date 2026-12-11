#!/usr/bin/env python3
"""Whisper Flow Free — Cross-platform push-to-talk (Ctrl+Shift) dictation."""

import sys
import threading
import time
import tkinter as tk

import numpy as np
import pyperclip
import sounddevice as sd
from pynput import keyboard

import whisper_core as core

CFG = core.load_config()
BAR_COUNT = CFG["bar_count"]
WARMUP_BLOCKS = 12  # ignore the first 240ms (mic-open click)
PASTE_MOD = keyboard.Key.cmd if sys.platform == "darwin" else keyboard.Key.ctrl


class WaveformPill:
    """Minimal top-left always-on-top pill with status dot and 60 FPS waveform.

    All methods must be called on the Tk main thread.
    """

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

        self.dot_color = "#22c55e"
        self.visible = False
        self._reset_bars()
        self.root.withdraw()
        self._animate()

    def _reset_bars(self):
        self.target_bars = [0.12] * BAR_COUNT
        self.display_bars = [0.12] * BAR_COUNT
        self.smooth_level = 0.12
        self.tick = 0

    def show(self):
        self._reset_bars()
        self.dot_color = "#22c55e"
        self.visible = True
        self.root.deiconify()

    def hide(self):
        self.visible = False
        self.root.withdraw()

    def flash_error(self):
        """Show a red dot for 1.5s to signal a failed transcription."""
        self._reset_bars()
        self.dot_color = "#ef4444"
        self.visible = True
        self.root.deiconify()
        self.root.after(1500, self.hide)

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
                self.display_bars[i] += (self.target_bars[i] - self.display_bars[i]) * 0.22
            self._draw()
        self.root.after(16, self._animate)

    def _draw(self):
        self.canvas.delete("all")
        cy = self.h / 2
        self.canvas.create_oval(9, cy - 3.5, 16, cy + 3.5, fill=self.dot_color, outline="")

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
            self.canvas.create_rectangle(x, y, x + bar_w, y + bh, fill="#f2f2f7", outline="")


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
        self.held = set()

    def start_recording(self):
        with self.lock:
            if self.recording:
                return
            self.recording = True
            self.pcm_chunks = []
            self.chunk_idx = 0

        core.warm_connections(CFG)
        self.root.after(0, self.pill.show)
        self.stream = sd.RawInputStream(
            samplerate=core.SAMPLE_RATE,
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
        if self.chunk_idx <= WARMUP_BLOCKS:
            return
        data = bytes(indata)
        self.pcm_chunks.append(data)
        level = min(1.0, core.rms(data) / 1500.0)
        # Tk is not thread-safe: hand the update to the main loop.
        self.root.after(0, self.pill.update_level, level)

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

        pcm = b"".join(self.pcm_chunks)
        try:
            text = core.transcribe(pcm, CFG)
        except core.TranscriptionError as e:
            print(f"[whisper-flow] {e}", file=sys.stderr, flush=True)
            self.root.after(0, self.pill.flash_error)
            return
        if text:
            self.paste(text)

    def _wait_for_modifiers_up(self, timeout=1.5):
        """Avoid pasting while Shift is still held (Ctrl+Shift+V means something else)."""
        deadline = time.monotonic() + timeout
        while self.held and time.monotonic() < deadline:
            time.sleep(0.02)

    def paste(self, text: str):
        """Paste via clipboard (fast, layout/Unicode-safe), then restore the clipboard."""
        self._wait_for_modifiers_up()
        try:
            previous = pyperclip.paste()
            pyperclip.copy(text)
        except pyperclip.PyperclipException:
            self.typer.type(text)  # no clipboard backend available
            return
        with self.typer.pressed(PASTE_MOD):
            self.typer.tap("v")
        time.sleep(0.3)  # let the target app read the clipboard first
        try:
            pyperclip.copy(previous)
        except pyperclip.PyperclipException:
            pass

    def start_hotkey_listener(self):
        ctrl_keys = {keyboard.Key.ctrl, keyboard.Key.ctrl_l, keyboard.Key.ctrl_r}
        shift_keys = {keyboard.Key.shift, keyboard.Key.shift_l, keyboard.Key.shift_r}
        hotkey = core.HoldHotkey(
            CFG["hotkey_hold_ms"],
            on_start=self.start_recording,
            on_stop=lambda: threading.Thread(target=self.stop_and_transcribe, daemon=True).start(),
        )
        held = self.held

        def kind(key):
            if key in ctrl_keys:
                return "ctrl"
            if key in shift_keys:
                return "shift"
            return "other"

        def on_press(key):
            if key in held:
                return  # ignore auto-repeat
            held.add(key)
            hotkey.press(kind(key))

        def on_release(key):
            if key not in held:
                return
            held.discard(key)
            hotkey.release(kind(key))

        listener = keyboard.Listener(on_press=on_press, on_release=on_release)
        listener.daemon = True
        listener.start()


if __name__ == "__main__":
    root = tk.Tk()
    app = WhisperFlowApp(root)
    app.start_hotkey_listener()
    root.mainloop()
