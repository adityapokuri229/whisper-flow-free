#!/usr/bin/env python3
"""yap for Linux (GNOME Wayland/X11): hold Ctrl+Shift, talk, release; the text is typed.

Groq Whisper first, local whisper.cpp when offline. `yap --setup` opens the settings window.
"""

import math
import os
import re
import select
import shutil
import subprocess
import sys
import tempfile
import threading
import time

# Allow importing whisper_core.py installed next to this script.
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import whisper_core as core  # noqa: E402

import evdev  # noqa: E402
from evdev import ecodes  # noqa: E402
import gi  # noqa: E402

gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk  # noqa: E402

CFG = core.load_config(
    {
        "model_path": os.path.expanduser("~/whisper.cpp/models/ggml-small.en.bin"),
        "threads": 8,
    }
)
MODEL_PATH = os.path.expanduser(CFG["model_path"])
SAMPLE_RATE = core.SAMPLE_RATE
BAR_COUNT = CFG["bar_count"]
KEY_LEFTCTRL, KEY_LEFTSHIFT, KEY_ENTER, KEY_SPACE, KEY_U = 29, 42, 28, 57, 22  # Linux keycodes for ydotool
UNICODE_PAUSE_S = 0.08


class WaveformPill(Gtk.Window):
    """Top-left always-on-top floating pill with green dot and live waveform."""

    def __init__(self):
        super().__init__(type=Gtk.WindowType.POPUP)
        self.set_app_paintable(True)
        self.set_decorated(False)
        self.set_keep_above(True)
        self.set_accept_focus(False)
        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_default_size(CFG["width"], CFG["height"])
        self.move(CFG["x"], CFG["y"])

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual is not None:
            self.set_visual(visual)

        self.target_bars = [0.15] * BAR_COUNT
        self.display_bars = [0.15] * BAR_COUNT
        self.smooth_level = 0.15
        self.tick = 0
        self.dot_rgb = (0.13, 0.77, 0.37)
        self.connect("draw", self._on_draw)
        GLib.timeout_add(16, self._animate)

    def reset(self) -> bool:
        self.target_bars = [0.12] * BAR_COUNT
        self.display_bars = [0.12] * BAR_COUNT
        self.smooth_level = 0.12
        self.tick = 0
        self.dot_rgb = (0.13, 0.77, 0.37)
        self.queue_draw()
        return False

    def flash_error(self) -> bool:
        """Show a red dot for 1.5s to signal a failed transcription."""
        self.reset()
        self.dot_rgb = (0.94, 0.27, 0.27)
        self.show_all()
        GLib.timeout_add(1500, lambda: self.hide() or False)
        return False

    def _animate(self) -> bool:
        if self.get_visible():
            for i in range(len(self.display_bars)):
                self.display_bars[i] += (self.target_bars[i] - self.display_bars[i]) * 0.22
            self.queue_draw()
        return True

    def update_level(self, level: float) -> bool:
        target = max(0.12, min(1.0, level))
        target = min(target, self.smooth_level + 0.25)
        self.smooth_level = self.smooth_level * 0.75 + target * 0.25
        self.tick += 1
        if self.tick % 3 == 0:
            mid = len(self.target_bars) // 2
            for i in range(mid - 1):
                self.target_bars[i] = self.target_bars[i + 1]
            for i in range(len(self.target_bars) - 1, mid, -1):
                self.target_bars[i] = self.target_bars[i - 1]
            self.target_bars[mid - 1] = self.smooth_level
            self.target_bars[mid] = self.smooth_level
        return False

    def _on_draw(self, _widget, cr):
        w, h = self.get_size()
        r = h / 2.0

        # Clear background
        cr.set_operator(0)  # CAIRO_OPERATOR_CLEAR
        cr.paint()
        cr.set_operator(2)  # CAIRO_OPERATOR_OVER

        # Dark translucent pill
        cr.new_sub_path()
        cr.arc(w - r, r, r, -math.pi / 2, math.pi / 2)
        cr.arc(r, r, r, math.pi / 2, 3 * math.pi / 2)
        cr.close_path()
        cr.set_source_rgba(0.059, 0.063, 0.071, 0.92)  # Trace panel #0f1012
        cr.fill()

        # Small green dot on the left
        cr.arc(13, h / 2.0, 3.5, 0, 2 * math.pi)
        cr.set_source_rgba(*self.dot_rgb, 1.0)
        cr.fill()

        # Minimal middle-spread waveform bars
        start_x = 24
        bar_w = 2.5
        gap = 4.5
        max_bar_h = h - 8
        mid = (BAR_COUNT - 1) / 2.0
        cr.set_source_rgba(0.957, 0.957, 0.961, 0.92)  # ink #f4f4f5
        for i, val in enumerate(self.display_bars):
            weight = 1.0 - 0.55 * (abs(i - mid) / (mid + 0.5))
            bh = max(3.0, val * max_bar_h * weight)
            x = start_x + i * (bar_w + gap)
            y = (h - bh) / 2.0
            cr.rectangle(x, y, bar_w, bh)
            cr.fill()


class PushToTalkApp:
    def __init__(self):
        self.pill = WaveformPill()
        self.recording = False
        self.rec_proc = None
        self.rec_thread = None
        self.capturing = False
        self.pcm_chunks = []
        self.lock = threading.Lock()
        self.mods_down = set()

    def start_recording(self):
        core.reload_config(CFG)  # cheap: one stat() call
        with self.lock:
            if self.recording or self.capturing:
                return  # still finishing the previous recording
            self.recording = True
            self.capturing = True
            self.pcm_chunks = []
        core.log("recording")

        core.warm_connections(CFG)
        GLib.idle_add(self.pill.reset)
        GLib.idle_add(self.pill.show_all)
        self.rec_thread = threading.Thread(target=self._record_loop, daemon=True)
        self.rec_thread.start()

    def _record_loop(self):
        self.rec_proc = subprocess.Popen(
            [
                "parecord",
                "--raw",
                f"--rate={SAMPLE_RATE}",
                "--channels=1",
                "--format=s16le",
                "--latency-msec=20",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )
        chunk_bytes = 640  # 320 samples (20ms)
        chunk_idx = 0
        prev = 0.0
        while self.capturing and self.rec_proc.poll() is None:
            data = self.rec_proc.stdout.read(chunk_bytes)
            if not data:
                break
            chunk_idx += 1
            if chunk_idx <= 2:
                continue  # Ignore initial 40ms mic-open click
            self.pcm_chunks.append(data)
            if chunk_idx <= 12:
                continue  # Keep waveform flat for first 240ms
            level = core.rms(data)
            shown, prev = min(level, prev), level  # a one-frame click never shows as a spike; speech lasts longer
            GLib.idle_add(self.pill.update_level, min(1.0, shown / 1500.0))

    def _local_whisper(self, wav: bytes) -> str:
        if not shutil.which("whisper-cli") or not os.path.exists(MODEL_PATH):
            raise core.TranscriptionError(
                f"Offline and whisper-cli/model not found ({MODEL_PATH})"
            )
        with tempfile.NamedTemporaryFile(suffix=".wav") as tmp:
            tmp.write(wav)
            tmp.flush()
            cmd = ["whisper-cli", "-m", MODEL_PATH, "-f", tmp.name, "-t", str(CFG["threads"]), "-nt", "-np"]
            if CFG.get("whisper_prompt", "").strip():
                cmd += ["--prompt", CFG["whisper_prompt"].strip()]
            res = subprocess.run(cmd, capture_output=True)
        if res.returncode != 0:
            raise core.TranscriptionError(res.stderr.decode("utf-8", "replace")[-200:])
        return " ".join(res.stdout.decode("utf-8", "replace").split())

    def stop_and_transcribe(self):
        with self.lock:
            if not self.recording:
                return
            self.recording = False

        # Hide the pill right away, but keep capturing briefly so the last word isn't clipped.
        GLib.idle_add(self.pill.hide)
        time.sleep(core.TAIL_S)
        self.capturing = False

        if self.rec_proc and self.rec_proc.poll() is None:
            self.rec_proc.terminate()
            self.rec_proc.wait(timeout=2)
        if self.rec_thread:
            self.rec_thread.join(timeout=1)

        pcm = b"".join(self.pcm_chunks)
        try:
            text = core.transcribe(pcm, CFG, local_fallback=self._local_whisper)
        except core.TranscriptionError as e:
            print(f"[yap] {e}", file=sys.stderr, flush=True)
            GLib.idle_add(self.pill.flash_error)
            if shutil.which("notify-send"):
                subprocess.run(["notify-send", "-t", "3000", "Whisper", str(e)[:200]])
            return
        if text:
            self.type_text(text)

    def type_text(self, text: str):
        """Type the text as keystrokes into whatever is focused (no clipboard)."""
        if not shutil.which("ydotool"):
            core.log("ydotool not found; cannot type")
            return
        deadline = time.monotonic() + 1.5
        while self.mods_down and time.monotonic() < deadline:
            time.sleep(0.02)  # wait until Ctrl/Shift are physically released
        # Line breaks (lists, paragraphs) are typed as Shift+Enter: a plain Enter
        # would send the message halfway through in chat apps.
        for i, line in enumerate(text.split("\n")):
            if i:
                self._keys(KEY_LEFTSHIFT, KEY_ENTER)
            # ydotool only types ASCII (US layout); other characters such as
            # "•" go through GNOME/IBus Unicode input: Ctrl+Shift+U, hex, Space.
            for run in re.findall(r"[\x20-\x7e\t]+|[^\x20-\x7e\t]", line):
                if run.isascii():
                    r = subprocess.run(
                        ["ydotool", "type", "--key-delay", "2", "--key-hold", "1", "--", run],
                        capture_output=True,
                        text=True,
                    )
                    if r.returncode != 0:
                        core.log(f"ydotool failed: {r.stderr.strip()}")
                        return
                else:
                    self._type_unicode(run)
        core.log(f"typed ({len(text)} chars)")

    @staticmethod
    def _keys(*codes):
        """Press the keys in order, then release them in reverse (a chord)."""
        seq = [f"{c}:1" for c in codes] + [f"{c}:0" for c in reversed(codes)]
        subprocess.run(["ydotool", "key", *seq], capture_output=True)

    def _type_unicode(self, ch: str):
        # Chrome/IBus needs a moment between each step; without the pauses the
        # shortcut is missed or swallows the next letters (tested: 80 ms is reliable, 50 ms is not).
        self._keys(KEY_LEFTCTRL, KEY_LEFTSHIFT, KEY_U)
        time.sleep(UNICODE_PAUSE_S)
        subprocess.run(["ydotool", "type", "--key-delay", "2", "--key-hold", "1", f"{ord(ch):x}"], capture_output=True)
        time.sleep(UNICODE_PAUSE_S)
        self._keys(KEY_SPACE)
        time.sleep(UNICODE_PAUSE_S)

    @staticmethod
    def _open_keyboards(known: dict) -> dict:
        """Open every key-capable input device not yet watched (skips our ydotool device)."""
        paths = {d.path for d in known.values()}
        for path in evdev.list_devices():
            if path in paths:
                continue
            try:
                dev = evdev.InputDevice(path)
                if ecodes.EV_KEY in dev.capabilities() and "ydotool" not in dev.name.lower():
                    known[dev.fd] = dev
                else:
                    dev.close()
            except OSError:
                pass  # vanished or unreadable; try again on the next rescan
        return known

    def watch_keys(self):
        ctrl = (ecodes.KEY_LEFTCTRL, ecodes.KEY_RIGHTCTRL)
        shift = (ecodes.KEY_LEFTSHIFT, ecodes.KEY_RIGHTSHIFT)
        hotkey = core.HoldHotkey(
            CFG["hotkey_hold_ms"],
            on_start=self.start_recording,
            on_stop=lambda: threading.Thread(target=self.stop_and_transcribe, daemon=True).start(),
        )
        fd_map = self._open_keyboards({})
        if not fd_map:
            core.log("No readable input devices. Add your user to the 'input' group.")
        last_scan = time.monotonic()

        while True:
            # Devices come and go (Bluetooth headsets, USB keyboards, docks):
            # rescan every 2 s and drop any device that disappears.
            if time.monotonic() - last_scan > 2:
                self._open_keyboards(fd_map)
                last_scan = time.monotonic()
            r, _, _ = select.select(list(fd_map), [], [], 2)
            for fd in r:
                dev = fd_map.get(fd)
                if dev is None:
                    continue
                try:
                    events = list(dev.read())
                except OSError:
                    core.log(f"input device removed: {dev.name}")
                    fd_map.pop(fd, None)
                    try:
                        dev.close()
                    except OSError:
                        pass
                    continue
                for event in events:
                    if event.type != ecodes.EV_KEY or event.value == 2:
                        continue  # skip non-key events and auto-repeat
                    if event.code in ctrl:
                        kind = "ctrl"
                    elif event.code in shift:
                        kind = "shift"
                    else:
                        kind = "other"
                    if kind != "other":
                        (self.mods_down.add if event.value else self.mods_down.discard)(event.code)
                    (hotkey.press if event.value else hotkey.release)(kind)

    def watch_keys_forever(self):
        """If the listener ever crashes, exit so systemd restarts the whole app."""
        try:
            self.watch_keys()
        except Exception as e:  # noqa: BLE001
            core.log(f"hotkey listener crashed: {e!r}; exiting so systemd restarts it")
            os._exit(1)

def open_settings(wait=True):
    script = os.path.join(os.path.dirname(os.path.realpath(__file__)), "yap_settings.py")
    try:
        (subprocess.run if wait else subprocess.Popen)([sys.executable, script, "--native"])
    except OSError as e:
        core.log(f"settings window failed: {e}")


def maybe_setup():
    """`yap --setup`, or launching yap while it already runs, only opens the settings window;
    the running app picks up the saved settings before the next dictation."""
    if "--setup" in sys.argv or not core.single_instance():
        open_settings()
        sys.exit(0)
    if core.needs_setup(CFG):
        open_settings()
        CFG.update(core.load_config())
        if core.needs_setup(CFG):
            core.log(f"No Groq key yet: run `yap --setup` or edit {core.CONFIG_PATH}")


if __name__ == "__main__":
    if "--version" in sys.argv:
        sys.exit(print(f"yap {core.__version__}"))
    maybe_setup()
    app = PushToTalkApp()
    threading.Thread(target=app.watch_keys_forever, daemon=True).start()
    import updater  # noqa: E402

    updater.start(CFG, is_busy=lambda: app.recording or app.capturing)
    Gtk.main()
