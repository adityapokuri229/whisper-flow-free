#!/usr/bin/env bash
# Installs the Linux (Wayland) push-to-talk tools: whisper-ptt and whisper-dictate.
set -euo pipefail
cd "$(dirname "$0")"

if command -v dnf >/dev/null; then
    sudo dnf install -y python3-gobject gtk3 ydotool wl-clipboard pulseaudio-utils
elif command -v apt-get >/dev/null; then
    sudo apt-get install -y python3-gi gir1.2-gtk-3.0 ydotool wl-clipboard pulseaudio-utils
else
    echo "Install manually: PyGObject (GTK 3), ydotool, wl-clipboard, parecord" >&2
fi

pip3 install --user "evdev>=1.6,<2" "numpy>=1.24"

mkdir -p ~/.local/bin
cp whisper-ptt whisper-dictate whisper_core.py ~/.local/bin/
chmod +x ~/.local/bin/whisper-ptt ~/.local/bin/whisper-dictate

echo "Installed whisper-ptt and whisper-dictate to ~/.local/bin/"
echo "Make sure you're in the 'input' group and ydotoold is running."
echo "Run 'whisper-ptt &' to start push-to-talk."
