# Installing yap

The quick way is in the [README](../README.md#install). This page has every manual step.

You need a free Groq API key for everything except fully-offline Linux:
1. Sign in at https://console.groq.com (Google, GitHub or email). No credit card.
2. **API Keys** (https://console.groq.com/keys) → **Create API Key** → name it `yap` → **Submit**.
3. Copy it now (starts with `gsk_`); Groq shows it once. Paste it into yap's settings window.

Keep it private. If it leaks, delete it on the API Keys page and make a new one.

## Linux (native app, recommended)

Uses `evdev` (hotkey), `parecord` (mic), GTK 3 (pill), `ydotool` (typing) and the system WebKitGTK (settings window).
Works on GNOME Wayland and X11. `install.sh` does all of this; manual steps:

1. Packages:
   ```bash
   # Fedora
   sudo dnf install -y python3-gobject gtk3 webkit2gtk4.1 python3-numpy python3-evdev ydotool pulseaudio-utils
   # Debian / Ubuntu
   sudo apt install -y python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 python3-numpy python3-evdev ydotool pulseaudio-utils
   # Arch
   sudo pacman -S --needed python-gobject gtk3 webkit2gtk-4.1 python-numpy python-evdev ydotool libpulse
   ```
   yap needs **ydotool 1.0 or newer** (`ydotool type --key-delay`). Older Ubuntu releases ship 0.1.x: build a
   newer one from https://github.com/ReimuNotMoe/ydotool if typing fails.
2. Let your user read the keyboard and type:
   ```bash
   sudo usermod -aG input $USER
   echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/80-uinput.rules
   sudo udevadm control --reload-rules && sudo udevadm trigger
   ```
   Log out and back in.
3. Get the code and link it:
   ```bash
   git clone https://github.com/adityapokuri229/yap.git ~/.local/share/yap
   cd ~/.local/share/yap && ./install.sh
   ```
   `install.sh` also writes `~/.config/systemd/user/yap.service` and `ydotoold.service` and enables them.
4. Check: `systemctl --user status yap`, logs with `journalctl --user -u yap -f`.
   Settings: search **yap** in the app menu (or run `yap --setup`). Updates install themselves; in a git
   checkout use `git pull && ./update.sh`.

### Offline mode

Used automatically when Groq can't be reached, or always if you pick **Fully offline** in setup.
```bash
sudo dnf install -y git cmake gcc-c++          # Debian/Ubuntu: sudo apt install -y git cmake g++
git clone https://github.com/ggml-org/whisper.cpp ~/whisper.cpp
cd ~/whisper.cpp && cmake -B build && cmake --build build -j --config Release
ln -sf ~/whisper.cpp/build/bin/whisper-cli ~/.local/bin/whisper-cli
./models/download-ggml-model.sh small.en       # ~490 MB; base.en is faster but less accurate
```

| Model | Size | Speed (CPU) | Notes |
|---|---|---|---|
| `base.en` | ~150 MB | fastest | more misheard words |
| **`small.en`** (default) | ~490 MB | ~2–3× slower | recommended |
| `small` | ~490 MB | same | multilingual; add `"-l", "auto"` to `whisper-cli` in `yap` |

Set another model with `"model_path"` in the config.

## Windows

**Binary:** download `yap-windows.exe` from [Releases](https://github.com/adityapokuri229/yap/releases/latest)
and run it. SmartScreen: **More info → Run anyway**. On first run yap adds itself to the Start menu;
opening it from there while it's running shows its settings.

**From source:** install Python 3.10+ from python.org (tick **Add python.exe to PATH**), then:
```powershell
git clone https://github.com/adityapokuri229/yap.git
cd yap
pip install -r requirements.txt
pythonw yap.py
```

**Start on login:** `Win + R` → `shell:startup` → put a shortcut to `yap-windows.exe` (or `pythonw yap.py`) there.

## macOS

**Binary:** download `yap-macos.zip` from [Releases](https://github.com/adityapokuri229/yap/releases/latest),
unzip, move the app to Applications, right-click → **Open** the first time. It then shows up in Launchpad
and Spotlight; opening it again while it's running shows its settings.

**From source:**
```bash
brew install python python-tk
git clone https://github.com/adityapokuri229/yap.git && cd yap
pip3 install -r requirements.txt
python3 yap.py
```

Allow the app (or your Terminal) in **System Settings → Privacy & Security** under **Microphone**,
**Accessibility** and **Input Monitoring**, then restart it.

**Start on login:** System Settings → General → **Login Items** → add the app.

## Uninstall (Linux)

```bash
systemctl --user disable --now yap ydotoold
rm -f ~/.config/systemd/user/{yap,ydotoold}.service ~/.local/bin/yap ~/.local/share/applications/yap.desktop
rm -rf ~/.local/share/yap ~/.config/yap
```
