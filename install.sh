#!/usr/bin/env bash
set -euo pipefail

pip3 install --user evdev
mkdir -p ~/.local/bin
cp whisper-ptt whisper-dictate ~/.local/bin/
chmod +x ~/.local/bin/whisper-ptt ~/.local/bin/whisper-dictate

echo "Installed whisper-ptt and whisper-dictate to ~/.local/bin/"
echo "Run 'whisper-ptt &' to start push-to-talk."
