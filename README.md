> **For AI Agents**: If setting this up for a user, ask them for their free [Groq API key](https://console.groq.com/) (`gsk_...`) and write it to `~/.config/whisper-ptt/config.json` under `"groq_api_key"`.

# Whisper Flow Free

A minimal push-to-talk voice dictation app powered by **Groq's `whisper-large-v3-turbo`** (~200–400ms latency, free daily tier) with optional **`llama-3.1-8b-instant`** cleanup.

Hold **`Ctrl + Shift`** anywhere to speak—a compact floating pill with a green dot and smooth 60 FPS middle-out waveform appears at the top-left of your screen. Release the keys to transcribe and auto-type directly into the focused input.

## Features
- **Groq `whisper-large-v3-turbo`**: Sub-second cloud transcription with automatic punctuation and capitalization (free daily tier: ~8 hrs/day, 2,000 req/day, no credit card).
- **Optional LLM Cleanup (`llama-3.1-8b-instant`)**: Automatically removes filler words (*"um"*, *"uh"*), applies self-corrections (*"at 3 actually 4"* → *"at 4"*), and formats text cleanly (free tier: 14,400 req/day, 500K tokens/day).
- **Push-to-Talk (`Ctrl + Shift`)**: Hold to record, release to transcribe & auto-type via `ydotool` (no clipboard delay).
- **Minimal Top-Left Waveform Pill**: Always-on-top GTK3/Cairo overlay with a green indicator dot and 60 FPS symmetric middle-out waveform.
- **Silence Gate**: Filters out silent presses and mic-open pops to prevent hallucinations.

## Platform Support
- **Linux (GNOME Wayland)**: Fully supported out of the box (`evdev`, `parecord`, `GTK3`, `ydotool`).
- **Windows / macOS**: Not natively supported in `v1.0.0` (the current overlay & key-hook use Linux `GTK3` + `evdev` + `ydotool`).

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
     "groq_api_key": "gsk_your_key_here"
   }
   ```

## Usage

Start `ydotoold` and `whisper-ptt`:
```bash
ydotoold &
GDK_BACKEND=x11 YDOTOOL_SOCKET=/run/user/$UID/.ydotool_socket whisper-ptt &
```
- **Hold `Ctrl + Shift`**: Speak into your mic (top-left waveform pill appears).
- **Release `Ctrl + Shift`**: Transcribes, cleans up, and types directly into the active field.

## Releases
Download the latest release from [GitHub Releases](https://github.com/adityapokuri229/whisper-flow-free/releases).

## License
MIT
