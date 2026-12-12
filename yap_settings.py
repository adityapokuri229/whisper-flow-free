#!/usr/bin/env python3
"""yap settings window: ui/settings.html in a native window.

Linux uses the system WebKitGTK through PyGObject (already needed by the app); Windows and
macOS use pywebview (the system WebView2 / WKWebView). No browser engine is bundled.
Run it with `yap --setup`, from the app menu, or `python3 yap_settings.py`.
"""

import base64
import json
import os
import shutil
import sys
import threading
import webbrowser

HERE = getattr(sys, "_MEIPASS", os.path.dirname(os.path.realpath(__file__)))
sys.path.insert(0, HERE)
import whisper_core as core  # noqa: E402

UI = os.path.join(HERE, "ui")
STYLES = {
    "plain": "",
    "casual": "Casual texting. Nah, ngl that's lowkey mid, fr. Yeah, I'm gonna dip lol.",
    "hinglish": core.HINGLISH_HINT,
}
CLEANUP = {"smart": (True, True), "light": (True, False), "off": (False, False)}
SIZE = (500, 760)


def _font(name):
    with open(os.path.join(UI, name), "rb") as f:
        return "data:font/woff2;base64," + base64.b64encode(f.read()).decode()


def page_html():
    with open(os.path.join(UI, "settings.html"), encoding="utf-8") as f:
        html = f.read()
    return html.replace("__GEIST__", _font("geist-latin.woff2")).replace("__GEIST_MONO__", _font("geist-mono-latin.woff2"))


class Api:
    """Called from the page's JavaScript."""

    def __init__(self, cfg, offline_option, close, show=lambda: None):
        self.cfg, self.offline_option, self._close, self._show = cfg, offline_option, close, show
        self.saved = False

    def state(self):
        c = self.cfg
        prompt = c.get("whisper_prompt", "")
        style = next((k for k, v in STYLES.items() if v == prompt), "custom")
        clean = "off" if not c.get("use_llm") else ("smart" if c.get("intent_correction") else "light")
        return {
            "key": c.get("groq_api_key", ""),
            "mode": "offline" if c.get("force_local") else "online",
            "style": style,
            "custom": prompt if style == "custom" else "",
            "clean": clean,
            "context": c.get("llm_context", ""),
            "update": c.get("auto_update", True),
            "offline_option": self.offline_option,
            "version": core.__version__,
        }

    def test_key(self, key):
        return core.check_groq_key(key) if key else "Paste a key first."

    def save(self, d):
        use_llm, intent = CLEANUP.get(d.get("clean"), (True, True))
        style = d.get("style")
        self.cfg.update(
            groq_api_key=d.get("key", ""),
            force_local=d.get("mode") == "offline",
            whisper_prompt=d.get("custom", "") if style == "custom" else STYLES.get(style, ""),
            use_llm=use_llm,
            intent_correction=intent,
            llm_context=d.get("context", ""),
            auto_update=d.get("update", "on") != "off",
        )
        core.save_config(self.cfg)
        self.saved = True
        return True

    def open_url(self, url):
        if url.startswith("https://"):
            webbrowser.open(url)

    def ready(self):
        """The page has drawn the user's settings: now show the window (no empty flash)."""
        self._show()

    def close(self):
        self._close()


def _icon():
    return os.path.join(UI, "icon.png")


def _run_gtk(html, make_api):
    import gi

    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")  # else Gdk 4 may load first and clash with GTK 3
    for v in ("4.1", "4.0"):
        try:
            gi.require_version("WebKit2", v)
            break
        except ValueError:
            continue
    from gi.repository import Gtk  # noqa: I001 (GTK 3 first)
    from gi.repository import Gdk, GLib, WebKit2

    Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)  # dark title bar
    GLib.set_prgname("yap")  # matches StartupWMClass in yap.desktop, so the menu icon is used
    win = Gtk.Window(title="yap")
    # Stay well below the screen size: GNOME maximizes windows that nearly fill it. The page scrolls.
    width, height = SIZE
    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0) if display else None
    if monitor:
        area = monitor.get_workarea()
        height = min(height, int(area.height * 0.8))
        width = min(width, int(area.width * 0.8))
    win.set_default_size(width, height)
    win.set_size_request(380, 420)
    win.set_position(Gtk.WindowPosition.CENTER)
    if os.path.exists(_icon()):
        win.set_icon_from_file(_icon())
    shown = []

    def show():
        if not shown:
            shown.append(1)
            win.show_all()
            win.present()
        return False

    api = make_api(lambda: GLib.idle_add(win.destroy), lambda: GLib.idle_add(show))
    GLib.timeout_add(4000, show)  # never stay invisible if the page fails to report in

    ucm = WebKit2.UserContentManager()
    view = WebKit2.WebView.new_with_user_content_manager(ucm)
    view.set_background_color(Gdk.RGBA(0.031, 0.035, 0.039, 1))
    settings = view.get_settings()
    settings.set_enable_developer_extras(False)
    try:  # GPU compositing shows blank/garbled frames while it starts up on Wayland; a form doesn't need it
        settings.set_hardware_acceleration_policy(WebKit2.HardwareAccelerationPolicy.NEVER)
    except (AttributeError, TypeError):
        pass
    view.connect("context-menu", lambda *_: True)  # no "Reload / Inspect" menu

    def js(code):
        if hasattr(view, "evaluate_javascript"):  # WebKitGTK 2.40+
            view.evaluate_javascript(code, -1, None, None, None, None, None)
        else:
            view.run_javascript(code, None, None, None)

    def reply(call_id, value):
        js(f"window.__reply({call_id}, {json.dumps(value)})")
        return False

    def on_message(_ucm, result):
        js = result.get_js_value() if hasattr(result, "get_js_value") else result
        msg = json.loads(js.to_string())

        def work():
            value = getattr(api, msg["method"])(*msg["args"])
            GLib.idle_add(reply, msg["id"], value)

        threading.Thread(target=work, daemon=True).start()

    ucm.connect("script-message-received::yap", on_message)
    ucm.register_script_message_handler("yap")
    view.connect("load-changed", lambda _v, ev: ev == WebKit2.LoadEvent.FINISHED and js("window.__start()"))
    view.load_html(html, "file:///")
    win.add(view)
    win.connect("destroy", Gtk.main_quit)
    view.show()
    win.realize()  # build the window off-screen; show() maps it once the page is ready
    Gtk.main()
    return api


def _run_webview(html, make_api):
    import webview

    holder = {}
    api = make_api(lambda: holder["w"].destroy(), lambda: holder["w"].show())
    width, height = SIZE
    try:
        screen = webview.screens[0]
        width, height = min(width, int(screen.width * 0.8)), min(height, int(screen.height * 0.8))
    except Exception:  # noqa: BLE001 (screen info unavailable: keep the default size)
        pass
    holder["w"] = webview.create_window("yap", html=html, js_api=api, width=width, height=height,
                                        min_size=(380, 420), background_color="#08090a",
                                        hidden=True)
    webview.start()
    return api


def run_settings(cfg=None, offline_option=None):
    """Show the window; returns True if the user saved."""
    cfg = core.load_config() if cfg is None else cfg
    if offline_option is None:
        offline_option = sys.platform.startswith("linux") and bool(shutil.which("whisper-cli"))
    html = page_html()

    def make_api(close, show=lambda: None):
        return Api(cfg, offline_option, close, show)

    runner = _run_gtk if sys.platform.startswith("linux") else _run_webview
    return runner(html, make_api).saved


if __name__ == "__main__":
    sys.exit(0 if run_settings(offline_option=True if "--native" in sys.argv else None) else 1)
