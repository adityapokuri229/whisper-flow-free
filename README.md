# Local Whisper Flow

A lightweight push-to-talk voice dictation app for **Linux (GNOME Wayland)** powered primarily by **Groq's `whisper-large-v3-turbo`** (~200–400ms latency, free daily tier), with optional local offline fallback via [`whisper.cpp`](https://github.com/ggml-org/whisper.cpp) (`base.en` / `small.en`).

Hold **`Ctrl + Shift`** anywhere to speak—a minimal floating pill with a green dot and smooth 60 FPS middle-out waveform appears at the top-left of your screen. Release the keys to transcribe and auto-type directly into the focused input (no clipboard delay).

## Features
- **Groq `whisper-large-v3-turbo` (Primary)**: Sub-second cloud transcription with automatic punctuation, capitalization, and high accuracy on technical terms (free daily tier: ~8 hrs/day, 2,000 req/day, no credit card).
- **Local Offline Fallback (`whisper.cpp`)**: Leave `groq_api_key` empty in `config.json` to run 100% locally with `whisper-cli` (`ggml-base.en.bin` or `ggml-small.en.bin`).
- **Push-to-Talk (`Ctrl + Shift`)**: Hold to record, release to transcribe & auto-type via `ydotool`.
- **Minimal Top-Left Waveform Pill**: Always-on-top GTK3/Cairo overlay with a green indicator dot and 60 FPS symmetric middle-out waveform.
- **Silence Gate**: Filters out silent presses and mic-open pops to prevent Whisper hallucinations.

## Requirements
- Linux (GNOME Wayland)
- `parecord` (PipeWire/PulseAudio)
- `ydotool` + `ydotoold` (for instant `ydotool type --key-delay 0 --key-hold 0`)
- Python 3 with `PyGObject` (`gi`) and `evdev`
- A free [Groq API key](https://console.groq.com/) (or `whisper.cpp` for local fallback)

## Installation

1. **Install system dependencies & permissions** (Fedora):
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
     "model_path": "/home/adityapokuri/whisper.cpp/models/ggml-base.en.bin",
     "threads": 8,
     "groq_api_key": "gsk_your_key_here",
     "deepgram_api_key": ""
   }
   ```

4. **Optional: Local `whisper.cpp` fallback** (if `groq_api_key` is `""`):
   ```bash
   git clone --depth 1 https://github.com/ggml-org/whisper.cpp.git ~/whisper.cpp
   cd ~/whisper.cpp && make -j$(nproc)
   ./models/download-ggml-model.sh base.en   # or small.en
   ln -sf ~/whisper.cpp/build/bin/whisper-cli ~/.local/bin/whisper-cli
   ```

## Usage

Start `ydotoold` and `whisper-ptt`:
```bash
ydotoold &
GDK_BACKEND=x11 YDOTOOL_SOCKET=/run/user/$UID/.ydotool_socket whisper-ptt &
```
- **Hold `Ctrl + Shift`**: Speak into your mic (top-left waveform pill appears).
- **Release `Ctrl + Shift`**: Transcribes and types directly into the active field.

## License
MIT
