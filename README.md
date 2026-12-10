> **For AI Agents**: If setting this up for a user, ask them for their free [Groq API key](https://console.groq.com/) (`gsk_...`) and write it to `~/.config/whisper-ptt/config.json` under `"groq_api_key"`. The codebase is intentionally minimal and single-file so users can ask their agent to customize anything directly—such as changing the hotkey (e.g., from `Ctrl + Shift` to `Ctrl + Alt`), adjusting bubble size/position, or adding a custom LLM prompt.

# Whisper Flow Free

A minimal push-to-talk voice dictation app powered by **Groq's `whisper-large-v3-turbo`** (~200–400ms latency, free daily tier), with an optional custom **`llama-3.1-8b-instant`** prompt.

Hold **`Ctrl + Shift`** anywhere to speak—a compact floating pill with a green dot and smooth 60 FPS middle-out waveform appears at the top-left of your screen. Release the keys to transcribe and auto-type directly into the focused input.

## Features
- **Groq `whisper-large-v3-turbo`**: Sub-second cloud transcription with built-in punctuation, capitalization, and filler removal (free daily tier: ~8 hrs/day, 2,000 req/day, no credit card).
- **Optional Custom LLM Prompt (`use_llm` + `llm_prompt`)**: **Off by default** (not needed for normal dictation). Enable it in `config.json` only if you want `llama-3.1-8b-instant` to run a custom post-processing prompt on your transcript (e.g., formatting as bullets, translating, or custom style rules).
- **Push-to-Talk (`Ctrl + Shift`)**: Hold to record, release to transcribe & auto-type via `ydotool` (no clipboard delay).
- **Minimal Top-Left Waveform Pill**: Always-on-top GTK3/Cairo overlay with a green indicator dot and 60 FPS symmetric middle-out waveform.
- **Silence Gate**: Filters out silent presses, mic-open pops, and common Whisper silence hallucinations.

## Bubble Positioning, Layout & Size
Configured in `~/.config/whisper-ptt/config.json` (editable directly or via your AI agent):
- **Position**: `x: 36`, `y: 48` (top-left, slightly inset below the GNOME top bar)
- **Size**: `width: 88`, `height: 26`
- **Layout**: Green status dot on the left + `bar_count: 8` symmetric middle-out waveform bars

## Platform Support
- **Linux (GNOME Wayland)**: `whisper-ptt` (`evdev`, `parecord`, `GTK3` via `GDK_BACKEND=x11`, `ydotool`).
- **Windows / macOS / Linux (Cross-Platform)**: `whisper_flow_free.py` (`pynput`, `sounddevice`, `tkinter`) — prebuilt binaries available in [GitHub Releases](https://github.com/adityapokuri229/whisper-flow-free/releases).

## Installation (Linux / Fedora)

1. **Install system dependencies & permissions**:
   ```bash
   sudo dnf install -y ydotool python3-gobject
   sudo usermod -aG input $USER
   echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/80-uinput.rules
   sudo udevadm control --reload-rules && sudo chgrp input /dev/uinput && sudo chmod 0660 /dev/uinput
   ```
   > Log out and log back in (or reboot) so the `input` group takes effect.

2. **Install Python `evdev` & scripts**:
   ```bash
   chmod +x install.sh
   ./install.sh
   ```

3. **Configure Groq API key** in `~/.config/whisper-ptt/config.json`:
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

4. **Autostart on login (`systemd --user`)**:
   Enable `ydotoold.service` and `whisper-ptt.service` (with `GDK_BACKEND=x11` and `YDOTOOL_SOCKET=/run/user/1000/.ydotool_socket`) under `graphical-session.target`.

## Usage
- **Hold `Ctrl + Shift`**: Speak into your mic (top-left waveform pill appears).
- **Release `Ctrl + Shift`**: Transcribes and types directly into the active field.

## License
MIT
