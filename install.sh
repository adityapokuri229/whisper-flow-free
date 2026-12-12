#!/usr/bin/env bash
# yap installer for Linux (GNOME Wayland / X11).
#
#   curl -fsSL https://raw.githubusercontent.com/adityapokuri229/yap/main/install.sh | bash
#
# Installs system packages (asks for your sudo password), lets you type text through
# /dev/uinput, links `yap` into ~/.local/bin and starts it on login with systemd.
# Safe to run again; also migrates an old whisper-ptt install.
set -euo pipefail

REPO="https://github.com/adityapokuri229/yap.git"
SRC="${YAP_DIR:-$HOME/.local/share/yap}"

say() { printf '\033[1;32m==>\033[0m %s\n' "$*"; }

# Three ways in: a git checkout (use it in place), an unpacked release tarball (copy it to
# ~/.local/share/yap so the download folder can be deleted), or curl | bash (clone).
here="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [[ -n "$here" && -f "$here/whisper_core.py" && -d "$here/.git" ]]; then
    SRC="$here"
elif [[ -n "$here" && -f "$here/whisper_core.py" ]]; then
    if [[ "$here" != "$SRC" ]]; then
        mkdir -p "$SRC"
        cp -rf "$here"/{yap,whisper_core.py,yap_settings.py,updater.py,install.sh,ui} "$SRC"/
        rm -f "$SRC/yap_setup.py"  # replaced by yap_settings.py
    fi
else
    command -v git >/dev/null || { echo "Install git first." >&2; exit 1; }
    if [[ -d "$SRC/.git" ]]; then git -C "$SRC" pull -q --ff-only; else git clone -q --depth 1 "$REPO" "$SRC"; fi
fi
cd "$SRC"

have_deps() {
    command -v ydotool >/dev/null && command -v ydotoold >/dev/null && command -v parecord >/dev/null &&
    python3 - <<'PY' 2>/dev/null
import gi, numpy, evdev
gi.require_version("Gtk", "3.0")
gi.require_version("WebKit2", "4.1")
PY
}
if have_deps; then
    say "System packages already installed"
else
say "Installing system packages (sudo)"
if command -v dnf >/dev/null; then
    sudo dnf install -y python3-gobject gtk3 webkit2gtk4.1 python3-numpy python3-evdev ydotool pulseaudio-utils
elif command -v apt-get >/dev/null; then
    sudo apt-get install -y python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 python3-numpy python3-evdev ydotool pulseaudio-utils
elif command -v pacman >/dev/null; then
    sudo pacman -S --needed --noconfirm python-gobject gtk3 webkit2gtk-4.1 python-numpy python-evdev ydotool libpulse
else
    echo "Unknown distro: install PyGObject (GTK 3), WebKitGTK, numpy, evdev, ydotool and parecord yourself." >&2
fi
fi

say "Allowing your user to read the keyboard and type (input group + uinput rule)"
if ! id -nG "$USER" | grep -qw input; then
    sudo usermod -aG input "$USER"
    NEED_RELOGIN=1
fi
RULE='KERNEL=="uinput", GROUP="input", MODE="0660"'
if [[ "$(cat /etc/udev/rules.d/80-uinput.rules 2>/dev/null)" != "$RULE" ]]; then
    echo "$RULE" | sudo tee /etc/udev/rules.d/80-uinput.rules >/dev/null
    sudo udevadm control --reload-rules && sudo udevadm trigger --name-match=uinput || true
fi

say "Linking yap into ~/.local/bin"
mkdir -p ~/.local/bin
ln -sf "$SRC/yap" ~/.local/bin/yap   # yap finds its other files next to its real path
rm -f ~/.local/bin/whisper_core.py ~/.local/bin/yap_setup.py  # older layouts
chmod +x "$SRC/yap"

say "Adding yap to the app menu"
mkdir -p ~/.local/share/applications
cat > ~/.local/share/applications/yap.desktop <<DESK
[Desktop Entry]
Type=Application
Name=yap
GenericName=Dictation
Comment=Hold Ctrl+Shift, talk, let go. Opens yap's settings.
Exec=$HOME/.local/bin/yap --setup
Icon=$SRC/ui/icon.png
Terminal=false
Categories=Utility;Accessibility;
Keywords=dictation;voice;speech;whisper;settings;
StartupWMClass=yap
StartupNotify=true
DESK
update-desktop-database ~/.local/share/applications 2>/dev/null || true

say "Setting up autostart (systemd user services)"
UNIT_DIR=~/.config/systemd/user
mkdir -p "$UNIT_DIR"
YDOTOOLD="$(command -v ydotoold || echo /usr/bin/ydotoold)"
cat > "$UNIT_DIR/ydotoold.service" <<EOF
[Unit]
Description=ydotool daemon (used by yap to type)
After=graphical-session.target

[Service]
ExecStart=$YDOTOOLD
Restart=on-failure
RestartSec=2

[Install]
WantedBy=graphical-session.target
EOF
cat > "$UNIT_DIR/yap.service" <<EOF
[Unit]
Description=yap push-to-talk dictation
After=graphical-session.target ydotoold.service

[Service]
Environment=GDK_BACKEND=x11
Environment=YDOTOOL_SOCKET=%t/.ydotool_socket
ExecStart=$HOME/.local/bin/yap
# Never swap yap out (~50 MB): a swapped-out app is slow to react to the first key press after a break.
MemorySwapMax=0
Restart=on-failure
RestartSec=2

[Install]
WantedBy=graphical-session.target
EOF

# Migrate from the old name.
if [[ -f "$UNIT_DIR/whisper-ptt.service" ]]; then
    systemctl --user disable --now whisper-ptt.service 2>/dev/null || true
    rm -f "$UNIT_DIR/whisper-ptt.service" ~/.local/bin/whisper-ptt ~/.local/bin/whisper-dictate
fi

systemctl --user daemon-reload
systemctl --user enable ydotoold.service yap.service >/dev/null 2>&1

if [[ "${NEED_RELOGIN:-0}" == 1 ]]; then
    say "Done. Log out and back in once (new input group), then yap starts and asks for your settings."
else
    systemctl --user restart ydotoold.service yap.service
    say "Done. yap is running: hold Ctrl+Shift, talk, let go."
fi
echo "    Settings:  open yap from the app menu (or yap --setup)        Logs:  journalctl --user -u yap -f"
echo "    Offline fallback (optional): see https://github.com/adityapokuri229/yap/blob/main/docs/INSTALL.md#offline-mode"
