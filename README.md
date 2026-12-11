> **For AI agents:** follow [AGENTS.md](AGENTS.md) to set this up. It lists the questions to ask the user first
> (OS, online/hybrid/offline, Groq key, local model, languages, LLM clean-up, autostart) and every step after that.

# Whisper Flow Free

A minimal push-to-talk voice dictation app powered by **Groq's `whisper-large-v3-turbo`** (~200–400ms latency, free daily tier), with an optional custom **`llama-3.1-8b-instant`** prompt.

Hold **`Ctrl + Shift`** anywhere to speak—a compact floating pill with a green dot and smooth 60 FPS middle-out waveform appears at the top-left of your screen. Release the keys to transcribe and auto-type directly into the focused input.

## Features
- **Groq `whisper-large-v3-turbo` (primary)**: sub-second cloud transcription with punctuation and capitalisation;
  multilingual, so mixed speech like Hinglish works (free tier, no credit card).
- **Offline fallback (Linux)**: when Groq can't be reached, a local whisper.cpp model (`small.en` by default)
  transcribes instead. Set `"force_local": true` for fully offline use.
- **`whisper_prompt`**: a short example sentence that steers spelling, names and language mix
  (e.g. Hinglish in Roman script).
- **Optional LLM clean-up (`use_llm` + `llm_prompt`)**: **off by default**; removes fillers and applies
  self-corrections via `llama-3.1-8b-instant`. See [AGENTS.md](AGENTS.md#llm-post-processing-is-it-needed).
- **Push-to-talk (`Ctrl + Shift`)**: hold to record, release to **type directly into the focused field**.
  The clipboard is never used; if nothing is focused, nothing is typed.
- **Minimal top-left waveform pill**: always-on-top overlay with a 60 FPS waveform; a red dot means an error.
- **Silence gate**: ignores silent presses, mic pops and common Whisper silence hallucinations.

## Get a Groq API key (recommended, free)

Groq is the **recommended engine**: it is the fastest and most accurate option here, understands mixed languages
like Hinglish, and its free tier is enough for normal daily dictation. No credit card is needed.

1. Go to **https://console.groq.com** and sign in (Google, GitHub or email).
2. Open **API Keys** in the left menu (or go straight to https://console.groq.com/keys).
3. Click **Create API Key**, give it a name like `whisper-flow`, and click **Submit**.
4. **Copy the key now** (it starts with `gsk_`). Groq shows it only once; if you lose it, delete it and create a new one.
5. Put it in your config file, `~/.config/whisper-ptt/config.json`
   (Windows: `%USERPROFILE%\.config\whisper-ptt\config.json`; the file is created the first time you run the app):
   ```json
   "groq_api_key": "gsk_your_key_here"
   ```
6. Restart the app (Linux: `systemctl --user restart whisper-ptt`).

Keep the key private: don't commit it to git or paste it in public places. If it leaks, delete it on the
API Keys page and create a new one.

### Which setup should I pick?

| Setup | Engine | Who it's for |
|---|---|---|
| **Groq + offline fallback (recommended, Linux)** | Groq; local `small.en` only when there's no internet | Best of both: fast and accurate online, still works offline |
| **Groq only (recommended, Windows/macOS)** | Groq | Simplest; needs internet |
| Fully offline (Linux) | Local whisper.cpp model, `"force_local": true` | Audio must never leave your machine; slower, English only with `.en` models |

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
  "force_local": false,
  "model_path": "~/whisper.cpp/models/ggml-small.en.bin",
  "whisper_prompt": "",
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
   sudo dnf install -y ydotool python3-gobject
   sudo usermod -aG input $USER
   echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/80-uinput.rules
   sudo udevadm control --reload-rules && sudo chgrp input /dev/uinput && sudo chmod 0660 /dev/uinput
   ```
   > Log out and log back in (or reboot) so the `input` group takes effect.

2. **Install scripts**:
   ```bash
   chmod +x install.sh
   ./install.sh
   systemctl --user enable --now ydotoold.service
   ```
   After code changes or `git pull`, run `./update.sh` (symlinks the scripts and restarts the app).

3. **Offline fallback (optional, recommended)**: build [whisper.cpp](https://github.com/ggml-org/whisper.cpp)
   in `~/whisper.cpp`, link `build/bin/whisper-cli` into `~/.local/bin`, and download the model with
   `./models/download-ggml-model.sh small.en`. Full steps are in [AGENTS.md](AGENTS.md).

4. **Autostart on login (`systemd --user`)**:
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
- **Release `Ctrl + Shift`**: Transcribes and types the text directly into the focused field (the clipboard is never touched). If nothing is focused, nothing is typed.
- Recording starts only after holding the keys for `hotkey_hold_ms` (default 150 ms) with no other key pressed, so shortcuts like `Ctrl + Shift + T` don't trigger it.
- A **red dot** means transcription failed (no API key, network error, etc.). On Linux, watch every step with
  `journalctl --user -u whisper-ptt -f`.
- `whisper-ptt` uses Groq and falls back to the local `model_path` only when there's no internet.
  `whisper-dictate` (toggle-style, local only) reads its model from the `WHISPER_MODEL` environment variable.

## License
MIT
