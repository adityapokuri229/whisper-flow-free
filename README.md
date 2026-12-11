> **For AI agents:** follow [AGENTS.md](AGENTS.md) to set this up. It lists the questions to ask the user first
> (OS, online/hybrid/offline, Groq key, local model, languages, LLM clean-up, autostart) and every step after that.

# Whisper Flow Free

A minimal push-to-talk voice dictation app powered by **Groq's `whisper-large-v3-turbo`** (~200–400ms latency, free daily tier), with a light LLM clean-up that removes filler sounds (um, uh, ah) and optional Wispr Flow-style intent correction.

Hold **`Ctrl + Shift`** anywhere to speak—a compact floating pill with a green dot and smooth 60 FPS middle-out waveform appears at the top-left of your screen. Release the keys to transcribe and auto-type directly into the focused input.

## Features
- **Groq `whisper-large-v3-turbo` (primary)**: sub-second cloud transcription with punctuation and capitalisation;
  multilingual, so mixed speech like Hinglish works (free tier, no credit card).
- **Offline fallback (Linux)**: when Groq can't be reached, a local whisper.cpp model (`small.en` by default)
  transcribes instead. Set `"force_local": true` for fully offline use.
- **`whisper_prompt`**: a short example of how you talk, which keeps your slang and language mix
  (e.g. "nah" instead of "no", Hinglish in Roman script). Tested example:
  `"Casual Gen Z texting, Hinglish in Roman script. Nah bro, ngl that's lowkey mid, fr. Yeah, I'm gonna dip, kal ka plan cancel ho gaya lol."`
  See [AGENTS.md](AGENTS.md#step-4-language-and-style-whisper_prompt).
- **Light clean-up (on by default)**: removes filler sounds (um, uh, ah) and accidental repeated words, and
  leaves everything else as you said it. The LLM (`qwen/qwen3.8-27b`) only runs when there's a filler to remove,
  so clean sentences have no extra delay. Turn off with `"use_llm": false`.
- **Intent correction (opt-in, `"intent_correction": true`)**: Wispr Flow-style. Applies your corrections
  ("7 pm, sorry, 8 pm" → "8 PM"), turns spoken lists into bullet points, formats times/money/emails, handles
  "new line", and fixes misheard words using `llm_context`. Adds ~0.15–0.3 s to every dictation.
  See [AGENTS.md](AGENTS.md#2-intent-correction-opt-in-intent_correction-true).
- **`•` bullets (opt-in, `"bullet_symbol": true`)**: types list bullets as `•` instead of `- `, so apps that
  turn dashes into their own bullets (Google Chat, Slack, Docs) don't show "• - item".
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
  "use_llm": true,
  "intent_correction": false,
  "bullet_symbol": false,
  "llm_context": "",
  "llm_prompt": ""
}
```

---

## Installation & Setup

Every option needs a **Groq API key** first (see [Get a Groq API key](#get-a-groq-api-key-recommended-free)),
unless you choose fully offline on Linux. Get the code with:
```bash
git clone https://github.com/adityapokuri229/whisper-flow-free.git
cd whisper-flow-free
```

### Option A: Prebuilt binaries (quickest, Groq only)
1. Download the file for your OS from [GitHub Releases](https://github.com/adityapokuri229/whisper-flow-free/releases):
   `whisper-flow-free-windows.exe`, `whisper-flow-free-macos` or `whisper-flow-free-linux`.
2. Run it once, then close it. This creates the config file:
   - Windows: `%USERPROFILE%\.config\whisper-ptt\config.json`
   - macOS/Linux: `~/.config/whisper-ptt/config.json`
3. Open the config file and set `"groq_api_key": "gsk_..."`, then run the app again.
4. Per-OS notes:
   - **Windows:** if SmartScreen warns you, click **More info → Run anyway**.
   - **macOS:** run `chmod +x whisper-flow-free-macos`, then right-click → **Open** the first time
     (the app is unsigned). Grant the permissions listed in Option D, step 4.
   - **Linux:** run `chmod +x whisper-flow-free-linux`. On GNOME Wayland, the native Option B works better.

---

### Option B: Linux (native `whisper-ptt`, recommended on Linux)
Uses `evdev` (hotkey), `parecord` (mic), GTK 3 (pill) and `ydotool` (typing). Supports the offline fallback.

1. **Install system packages:**
   ```bash
   # Fedora
   sudo dnf install -y ydotool python3-gobject gtk3 pulseaudio-utils python3-pip
   # Debian / Ubuntu
   sudo apt install -y ydotool python3-gi gir1.2-gtk-3.0 pulseaudio-utils python3-pip
   ```
2. **Allow reading the keyboard and typing:**
   ```bash
   sudo usermod -aG input $USER
   echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/80-uinput.rules
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```
   **Log out and back in** (or reboot) so the `input` group takes effect.
3. **Install the app and start the typing helper:**
   ```bash
   ./install.sh
   systemctl --user enable --now ydotoold.service
   ```
   If your distro has no `ydotoold.service`, start it with `ydotoold &` (or create a user service for it).
4. **Add your Groq key:** run `whisper-ptt` once and stop it with `Ctrl + C`. This creates
   `~/.config/whisper-ptt/config.json`. Set `"groq_api_key": "gsk_..."` in it.
5. **Offline fallback (optional, recommended):** used only when there's no internet.
   ```bash
   sudo dnf install -y git cmake gcc-c++          # Debian/Ubuntu: sudo apt install -y git cmake g++
   git clone https://github.com/ggml-org/whisper.cpp ~/whisper.cpp
   cd ~/whisper.cpp && cmake -B build && cmake --build build -j --config Release
   ln -sf ~/whisper.cpp/build/bin/whisper-cli ~/.local/bin/whisper-cli
   ./models/download-ggml-model.sh small.en      # about 490 MB; use base.en for a faster, less accurate model
   ```
   For **fully offline** use (never contact Groq), also set `"force_local": true` in the config.
6. **Start on login:** create `~/.config/systemd/user/whisper-ptt.service`:
   ```ini
   [Unit]
   Description=Whisper Flow push-to-talk
   After=graphical-session.target

   [Service]
   Environment=GDK_BACKEND=x11
   Environment=YDOTOOL_SOCKET=%t/.ydotool_socket
   ExecStart=%h/.local/bin/whisper-ptt
   Restart=on-failure
   RestartSec=2

   [Install]
   WantedBy=graphical-session.target
   ```
   Then enable it:
   ```bash
   systemctl --user daemon-reload
   systemctl --user enable --now whisper-ptt.service
   ```
7. **Test:** click into any text field, hold `Ctrl + Shift`, speak, release. To see what happens at each step:
   ```bash
   journalctl --user -u whisper-ptt -f
   ```
   After code changes or `git pull`, run `./update.sh` (re-links the scripts and restarts the app).

---

### Option C: Windows (from source)
1. Install **Python 3.10+** from [python.org](https://www.python.org/downloads/) and tick
   **"Add python.exe to PATH"** during setup.
2. Install the dependencies (in the project folder):
   ```powershell
   pip install -r requirements.txt
   ```
3. Run once to create the config, then close it with `Ctrl + C`:
   ```powershell
   python whisper_flow_free.py
   ```
4. Set `"groq_api_key": "gsk_..."` in `%USERPROFILE%\.config\whisper-ptt\config.json` and run it again.
   Use `pythonw whisper_flow_free.py` to run it without a console window.
5. **Start on login:** press `Win + R`, type `shell:startup`, and put a shortcut there to
   `pythonw whisper_flow_free.py` (or to `whisper-flow-free-windows.exe`).

---

### Option D: macOS (from source)
1. Install Python with Tk support: `brew install python python-tk` (or the installer from python.org).
2. Install the dependencies (in the project folder):
   ```bash
   pip3 install -r requirements.txt
   ```
3. Run once to create the config, then stop it with `Ctrl + C`:
   ```bash
   python3 whisper_flow_free.py
   ```
   Set `"groq_api_key": "gsk_..."` in `~/.config/whisper-ptt/config.json`.
4. In **System Settings → Privacy & Security**, allow your Terminal (or the built app) under:
   - **Microphone** (recording)
   - **Accessibility** (typing the text)
   - **Input Monitoring** (detecting `Ctrl + Shift`)
   Restart the Terminal after granting these.
5. Run it again: `python3 whisper_flow_free.py`.
6. **Start on login (optional):** System Settings → General → **Login Items** → add the built app,
   or a small shell script that runs `python3 /path/to/whisper_flow_free.py`.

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
