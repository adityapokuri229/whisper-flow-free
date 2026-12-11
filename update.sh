#!/bin/sh
# Point ~/.local/bin at this repo (symlinks) and restart whisper-ptt.
# After running once, a `git pull` or local edit only needs: ./update.sh
set -eu
cd "$(dirname "$0")"
python3 -c 'import numpy' 2>/dev/null || pip3 install --user -q numpy
mkdir -p ~/.local/bin
for f in whisper-ptt whisper-dictate whisper_core.py; do ln -sf "$PWD/$f" ~/.local/bin/$f; done
if systemctl --user -q is-enabled whisper-ptt.service 2>/dev/null; then
    systemctl --user restart whisper-ptt.service
else
    pkill -f '\.local/bin/whisper-ptt' || true
    nohup ~/.local/bin/whisper-ptt >/dev/null 2>&1 &
fi
echo "whisper-ptt updated and restarted."
