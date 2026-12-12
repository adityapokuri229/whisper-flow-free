"""Auto-update: once a day, install the latest GitHub release and restart.

Each release ships checksums.txt (SHA-256 of every file); a download is used only if it matches.
Skipped for git checkouts (developers update with git) and when "auto_update" is false.
"""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
import zipfile

import whisper_core as core

REPO = "adityapokuri229/yap"
FIRST_CHECK_S = 90
EVERY_S = 24 * 3600
FROZEN = getattr(sys, "frozen", False)


def _get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": f"yap/{core.__version__}",
                                               "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 (fixed https URLs)
        return r.read()


def _ver(tag):
    try:
        return tuple(int(x) for x in tag.lstrip("v").split("."))
    except ValueError:
        return (0,)


def _asset_name():
    if sys.platform == "win32":
        return "yap-windows.exe" if FROZEN else None
    if sys.platform == "darwin":
        return "yap-macos.zip" if FROZEN else None
    return "yap-linux.tar.gz"


def _linux_dir():
    return os.path.dirname(os.path.realpath(sys.argv[0]))


def supported():
    if not _asset_name():
        return False
    if sys.platform.startswith("linux") and os.path.isdir(os.path.join(_linux_dir(), ".git")):
        return False  # a developer checkout: update with git pull
    return True


def _download_verified(release, name):
    assets = {a["name"]: a["browser_download_url"] for a in release.get("assets", [])}
    if name not in assets or "checksums.txt" not in assets:
        raise RuntimeError(f"release has no {name} or checksums.txt")
    sums = dict(line.split()[::-1] for line in _get(assets["checksums.txt"]).decode().splitlines() if line.strip())
    data = _get(assets[name], timeout=300)
    if hashlib.sha256(data).hexdigest() != sums.get(name):
        raise RuntimeError(f"checksum mismatch for {name}")
    return data


def _install_linux(data):
    dest = _linux_dir()
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(data)) as tar:
            try:
                tar.extractall(tmp, filter="data")  # refuses paths outside tmp
            except TypeError:  # Python without extraction filters
                if any(m.name.startswith(("/", "..")) or ".." in m.name.split("/") for m in tar.getmembers()):
                    raise RuntimeError("unsafe path in update archive")
                tar.extractall(tmp)
        src = os.path.join(tmp, "yap-linux")
        for name in os.listdir(src):
            s, d = os.path.join(src, name), os.path.join(dest, name)
            if os.path.isdir(s):
                shutil.copytree(s, d, dirs_exist_ok=True)
            else:
                shutil.copy2(s, d + ".new")
                os.replace(d + ".new", d)  # atomic per file
    return [sys.executable, os.path.realpath(sys.argv[0])] + sys.argv[1:]


def _install_windows(data):
    exe = sys.executable
    old = exe + ".old"
    if os.path.exists(old):
        os.remove(old)
    with open(exe + ".new", "wb") as f:
        f.write(data)
    os.replace(exe, old)  # Windows allows renaming a running .exe, not overwriting it
    os.replace(exe + ".new", exe)
    return [exe]


def _install_macos(data):
    app = os.path.abspath(os.path.join(os.path.dirname(sys.executable), "..", ".."))  # yap.app
    with tempfile.TemporaryDirectory() as tmp:
        zpath = os.path.join(tmp, "yap.zip")
        with open(zpath, "wb") as f:
            f.write(data)
        subprocess.run(["ditto", "-x", "-k", zpath, tmp], check=True)  # keeps permissions and signature
        new_app = os.path.join(tmp, "yap.app")
        old = app + ".old"
        shutil.rmtree(old, ignore_errors=True)
        os.replace(app, old)
        shutil.move(new_app, app)
        shutil.rmtree(old, ignore_errors=True)
    return ["open", "-n", app]


def check_once(cfg, is_busy=lambda: False):
    """Returns the new version if one was installed (the caller should restart)."""
    if not cfg.get("auto_update", True) or not supported():
        return None
    release = json.loads(_get(f"https://api.github.com/repos/{REPO}/releases/latest"))
    tag = release.get("tag_name", "")
    if _ver(tag) <= _ver(core.__version__):
        return None
    core.log(f"update: downloading {tag}")
    data = _download_verified(release, _asset_name())
    while is_busy():  # never restart in the middle of a dictation
        time.sleep(1)
    install = {"win32": _install_windows, "darwin": _install_macos}.get(sys.platform, _install_linux)
    return tag, install(data)


def restart(cmd):
    core.release_instance()
    if sys.platform.startswith("linux"):
        os.execv(cmd[0], cmd)  # same process (keeps the systemd service)
    subprocess.Popen(cmd)
    os._exit(0)


def start(cfg, is_busy):
    """Background thread: check shortly after launch, then once a day."""
    if sys.platform == "win32":
        try:
            os.remove(sys.executable + ".old")
        except OSError:
            pass

    def loop():
        time.sleep(FIRST_CHECK_S)
        while True:
            try:
                done = check_once(cfg, is_busy)
                if done:
                    core.log(f"update: installed {done[0]}, restarting")
                    restart(done[1])
            except Exception as e:  # noqa: BLE001 (offline, GitHub down, ...): try again tomorrow
                core.log(f"update check failed: {e}")
            time.sleep(EVERY_S)

    threading.Thread(target=loop, daemon=True).start()
