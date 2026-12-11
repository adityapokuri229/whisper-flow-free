#!/bin/sh
# For development: point ~/.local/bin at this checkout (symlinks) and restart yap.
# After a local edit or `git pull`, just run ./update.sh. First install: ./install.sh
set -eu
cd "$(dirname "$0")"
mkdir -p ~/.local/bin
for f in yap whisper_core.py yap_setup.py; do ln -sf "$PWD/$f" ~/.local/bin/$f; done
if systemctl --user -q is-enabled yap.service 2>/dev/null; then
    systemctl --user restart yap.service
    echo "yap updated and restarted."
else
    echo "yap.service isn't installed yet: run ./install.sh"
fi
