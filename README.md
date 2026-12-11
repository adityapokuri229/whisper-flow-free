> **For AI Agents**: If setting this up for a user, ask them for their free [Groq API key](https://console.groq.com/) (`gsk_...`) and write it to `~/.config/whisper-ptt/config.json` under `"groq_api_key"`. The codebase is intentionally minimal so users can ask their agent to customize anything directly—such as changing the hotkey (e.g., from `Ctrl + Shift` to `Ctrl + Alt`), adjusting bubble size/position, or adding a custom LLM prompt.

# Whisper Flow Free

A minimal push-to-talk voice dictation app powered by **Groq's `whisper-large-v3-turbo`** (~200–400ms latency, free daily tier), with an optional custom **`llama-3.1-8b-instant`** prompt.

Hold **`Ctrl + Shift`** anywhere to speak—a compact floating pill with a green dot and smooth 60 FPS middle-out waveform appears at the top-left of your screen. Release the keys to transcribe and auto-type directly into the focused input.

## Features
- **Groq `whisper-large-v3-turbo`**: Sub-second cloud transcription with built-in punctuation, capitalization, and filler removal (free daily tier: ~8 hrs/day, 2,000 req/day, no credit card).
- **Optional Custom LLM Prompt (`use_llm` + `llm_prompt`)**: **Off by default** (not needed for normal dictation). Enable it in `config.json` only if you want `llama-3.1-8b-instant` to run a custom post-processing prompt on your transcript.
- **Push-to-Talk (`Ctrl + Shift`)**: Hold to record, release to transcribe & auto-type directly (no clipboard delay).
- **Minimal Top-Left Waveform Pill**: Always-on-top overlay with a green indicator dot and 60 FPS symmetric middle-out waveform.
- **Silence Gate**: Filters out silent presses, mic-open pops, and common Whisper silence hallucinations.

## Bubble Positioning, Layout & Size
Configured in `~/.config/whisper-ptt/config.json` (on Windows: `%USERPROFILE%\.config\whisper-ptt\config.json`):
- **Position**: `x: 36`, `y: 48` (top-left)
- **Size**: `width: 88`, `height: 26`
- **Layout**: Green status dot on the left + `bar_count: 8` symmetric middle-out waveform bars

```json
{
  "x": 36,
  "y": 48,
  "width": 88,
  "height": 26,
  "bar_count": 8,
  "groq_api_key": "gsk_your_key_here",
  "use_llm": false,
  "llm_prompt": ""
}
```

---

## Installation & Setup

### Option A: Prebuilt Binaries (Windows / macOS / Linux)
Download the latest binary for your OS from [GitHub Releases](https://github.com/adityapokuri229/whisper-flow-free/releases):
- **Windows**: `whisper-flow-free-windows.exe`
- **macOS**: `whisper-flow-free-macos`
- **Linux**: `whisper-flow-free-linux`

---

### Option B: Linux (GNOME Wayland — Native `whisper-ptt`)
Uses `evdev`, `parecord`, `GTK3` (via XWayland for top-left placement), and `ydotool`.

1. **Install dependencies & permissions** (Fedora):
   ```bash
   sudo dnf install -y ydotool python3-gobject wl-clipboard
   sudo usermod -aG input $USER
   echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/80-uinput.rules
   sudo udevadm control --reload-rules && sudo chgrp input /dev/uinput && sudo chmod 0660 /dev/uinput
   ```
   > Log out and log back in (or reboot) so the `input` group takes effect.

2. **Install scripts**:
   ```bash
   chmod +x install.sh
   ./install.sh
   ```

3. **Autostart on login (`systemd --user`)**:
   Enable `ydotoold.service` and `whisper-ptt.service` (with `Environment=GDK_BACKEND=x11` and `Environment=YDOTOOL_SOCKET=/run/user/1000/.ydotool_socket`) under `graphical-session.target`.

---

### Option C: Windows (From Source)
1. Install **Python 3.10+**.
2. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
3. Add your `groq_api_key` to `%USERPROFILE%\.config\whisper-ptt\config.json`.
4. Run:
   ```powershell
   python whisper_flow_free.py
   ```
   *(To autostart on login, press `Win + R`, type `shell:startup`, and place a shortcut to `whisper-flow-free-windows.exe` or `pythonw whisper_flow_free.py`.)*

---

### Option D: macOS (From Source)
1. Install **Python 3.10+** (e.g. `brew install python-tk`).
2. Install dependencies:
   ```bash
   pip3 install -r requirements.txt
   ```
3. Add your `groq_api_key` to `~/.config/whisper-ptt/config.json`.
4. Grant permissions in **System Settings → Privacy & Security** for your Terminal (or the built app):
   - **Microphone** (to record audio)
   - **Accessibility** (to auto-type via `pynput`)
   - **Input Monitoring** (to detect `Ctrl + Shift` globally)
5. Run:
   ```bash
   python3 whisper_flow_free.py
   ```

---

## Usage
- **Hold `Ctrl + Shift`**: Speak into your mic (top-left waveform pill appears).
- **Release `Ctrl + Shift`**: Transcribes and pastes the text into the active field (your clipboard is restored afterwards).
- Recording starts only after holding the keys for `hotkey_hold_ms` (default 150 ms) with no other key pressed, so shortcuts like `Ctrl + Shift + T` don't trigger it.
- A **red dot** means transcription failed (no API key, network error, etc.); details are printed to the terminal.
- `whisper-dictate` reads its local model path from the `WHISPER_MODEL` environment variable; `whisper-ptt` uses Groq and falls back to the local `model_path` (default `ggml-small.en.bin`) only when there's no internet.

## License
MIT
