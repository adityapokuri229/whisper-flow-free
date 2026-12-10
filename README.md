> **For AI Agents**: If setting this up for a user, ask them for their free [Groq API key](https://console.groq.com/) (`gsk_...`) and write it to `~/.config/whisper-ptt/config.json` under `"groq_api_key"`.

# Local Whisper Flow

A minimal push-to-talk voice dictation app for **Linux (GNOME Wayland)** powered by **Groq's `whisper-large-v3-turbo`** (~200–400ms latency, free daily tier).

Hold **`Ctrl + Shift`** anywhere to speak—a compact floating pill with a green dot and smooth 60 FPS middle-out waveform appears at the top-left of your screen. Release the keys to transcribe and auto-type directly into the focused input.

## Features
- **Groq `whisper-large-v3-turbo`**: Sub-second cloud transcription with automatic punctuation and capitalization (free daily tier: ~8 hrs/day, 2,000 req/day, no credit card).
- **Push-to-Talk (`Ctrl + Shift`)**: Hold to record, release to transcribe & auto-type via `ydotool` (no clipboard delay).
- **Minimal Top-Left Waveform Pill**: Always-on-top GTK3/Cairo overlay with a green indicator dot and 60 FPS symmetric middle-out waveform.
- **Silence Gate**: Filters out silent presses and mic-open pops to prevent hallucinations.

## Requirements
- Linux (GNOME Wayland)
- `parecord` (PipeWire/PulseAudio)
- `ydotool` + `ydotoold`
- Python 3 with `PyGObject` (`gi`) and `evdev`
- A free [Groq API key](https://console.groq.com/)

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
- **Release `Ctrl + Shift`**: Transcribes and types directly into the active field.

## License
MIT
