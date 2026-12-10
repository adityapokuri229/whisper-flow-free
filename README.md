# Local Whisper Flow

A lightweight, 100% local push-to-talk voice dictation app for **Linux (GNOME Wayland)** powered by [`whisper.cpp`](https://github.com/ggml-org/whisper.cpp).

Hold **`Ctrl + Shift`** anywhere to speak—a floating pill with a green dot and live audio waveform appears at the top-left of your screen. Release the keys to transcribe locally and auto-paste into the focused input.

## Features
- **100% Local & Private**: Uses `whisper.cpp` on CPU—no cloud APIs or keys required.
- **Push-to-Talk (`Ctrl + Shift`)**: Hold to record, release to transcribe & auto-paste.
- **Floating Waveform Pill**: Always-on-top GTK3/Cairo overlay at the top-left with a green indicator dot and live mic waveform.
- **Toggle Mode (`whisper-dictate`)**: Included as an alternative for GNOME custom keyboard shortcuts (copies to clipboard via `wl-copy`).

## Requirements
- Linux (GNOME Wayland)
- `whisper.cpp` (`whisper-cli` + a GGML model like `ggml-base.en.bin`)
- `parecord` (PipeWire/PulseAudio)
- `wl-copy` (`wl-clipboard`)
- `ydotool` (for simulating `Ctrl + V` auto-paste)
- Python 3 with `PyGObject` (`gi`) and `evdev`

## Installation

1. **Install system dependencies & permissions** (Fedora):
   ```bash
   sudo dnf install -y ydotool wl-clipboard python3-gobject
   sudo usermod -aG input $USER
   ```
   > Log out and log back in so the `input` group membership takes effect.

2. **Install Python `evdev` & scripts**:
   ```bash
   chmod +x install.sh
   ./install.sh
   ```

3. **Build `whisper.cpp` & download `base.en` model** (if not already installed):
   ```bash
   git clone --depth 1 https://github.com/ggml-org/whisper.cpp.git ~/whisper.cpp
   cd ~/whisper.cpp && make -j$(nproc)
   ./models/download-ggml-model.sh base.en
   ln -sf ~/whisper.cpp/build/bin/whisper-cli ~/.local/bin/whisper-cli
   ```

## Usage

Start the push-to-talk daemon:
```bash
whisper-ptt &
```
- **Hold `Ctrl + Shift`**: Speak into your mic (top-left waveform pill appears).
- **Release `Ctrl + Shift`**: Transcribes and pastes into the active field.

## License
MIT
