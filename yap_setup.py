#!/usr/bin/env python3
"""yap quick setup: one small window that writes ~/.config/yap/config.json.

Runs on first launch, or any time with `yap --setup` / `python3 yap_setup.py`.
Standard library only (tkinter), so it adds nothing to install.
"""

import os
import shutil
import sys
import threading
import tkinter as tk
import webbrowser
from tkinter import font as tkfont, ttk

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
import whisper_core as core  # noqa: E402

KEY_URL = "https://console.groq.com/keys"

STYLES = {
    "Plain English": "",
    "Casual / slang": "Casual texting. Nah, ngl that's lowkey mid, fr. Yeah, I'm gonna dip lol.",
    "Hinglish + Gen Z": core.HINGLISH_HINT,
    "Custom…": None,
}
CLEANUP = {
    "Smart: fixes corrections, lists, formatting (recommended)": (True, True),
    "Light: only removes um / uh": (True, False),
    "Off: type exactly what Whisper hears": (False, False),
}

# Same palette as Trace: near-black, hairline borders, white ink.
BG, CARD, LINE, FG, MUTED_INK, MUTED = "#08090a", "#121316", "#2e3136", "#f4f4f5", "#b6b9bf", "#797d85"
OK, ERR = "#f4f4f5", "#f87171"


def run_setup(cfg: dict, offline_option: bool = False) -> bool:
    """Show the setup window. Returns True if the user saved."""
    root = tk.Tk()
    root.title("yap setup")
    root.configure(bg=BG)
    root.resizable(False, False)
    saved = {"ok": False}

    base = tkfont.nametofont("TkDefaultFont")
    fams = set(tkfont.families(root))
    family = next((f for f in ("Geist", "Inter", "Segoe UI", "SF Pro Text", "Helvetica Neue") if f in fams), None)
    mono = next((f for f in ("Geist Mono", "JetBrains Mono", "Cascadia Mono", "Menlo", "DejaVu Sans Mono") if f in fams),
                "TkFixedFont")
    base.configure(size=10, **({"family": family} if family else {}))

    def fnt(size=10, **kw):
        f2 = base.copy()
        f2.configure(size=size, **kw)
        return f2

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=FG, fieldbackground=CARD, font=base)
    style.configure("TLabel", background=BG, foreground=FG)
    style.configure("Muted.TLabel", foreground=MUTED, font=fnt(9))
    style.configure("Meta.TLabel", foreground=MUTED, font=tkfont.Font(root, family=mono, size=8))
    style.configure("H.TLabel", font=fnt(22, weight="bold"))
    style.configure("Sec.TLabel", font=fnt(10, weight="bold"))
    style.configure("Link.TLabel", foreground=MUTED_INK, font=fnt(9, underline=1))
    style.configure("TRadiobutton", background=BG, foreground=FG, indicatorbackground=CARD,
                    indicatorforeground=FG, indicatormargin=(0, 0, 8, 0), padding=2)
    style.map("TRadiobutton", background=[("active", BG)], indicatorbackground=[("selected", CARD)])
    style.configure("TEntry", foreground=FG, insertcolor=FG, bordercolor=LINE, lightcolor=CARD, darkcolor=CARD, padding=6)
    style.map("TEntry", bordercolor=[("focus", MUTED)])
    style.configure("TCombobox", foreground=FG, arrowcolor=MUTED_INK, bordercolor=LINE, background=CARD, padding=5)
    style.map("TCombobox", fieldbackground=[("readonly", CARD)], foreground=[("readonly", FG)])
    style.configure("Accent.TButton", background=FG, foreground="#08090a", padding=(18, 8),
                    font=fnt(10, weight="bold"), borderwidth=0)
    style.map("Accent.TButton", background=[("active", MUTED_INK)])
    style.configure("TButton", background=CARD, foreground=MUTED_INK, bordercolor=LINE, padding=(12, 5), borderwidth=1)
    style.map("TButton", background=[("active", "#1f2125")], foreground=[("active", FG)])

    f = ttk.Frame(root, padding=22, style="TFrame")
    style.configure("TFrame", background=BG)
    f.pack(fill="both")
    W = 46  # entry width in characters

    def section(text, hint=None):
        ttk.Label(f, text=text, style="Sec.TLabel").pack(anchor="w", pady=(16, 2))
        if hint:
            ttk.Label(f, text=hint, style="Muted.TLabel").pack(anchor="w", pady=(0, 4))

    ttk.Label(f, text="yap", style="H.TLabel").pack(anchor="w")
    ttk.Label(f, text="Hold Ctrl+Shift, talk, let go. Your words get typed where your cursor is.",
              style="Muted.TLabel").pack(anchor="w", pady=(6, 4))

    # Engine
    mode = tk.StringVar(value="offline" if cfg.get("force_local") else "online")
    if offline_option:
        section("Engine")
        ttk.Radiobutton(f, text="Groq (fast, best accuracy, free key). Falls back to local when offline.",
                        variable=mode, value="online").pack(anchor="w")
        ttk.Radiobutton(f, text="Fully offline (audio never leaves this computer, slower)",
                        variable=mode, value="offline").pack(anchor="w")

    # Groq key
    key_box = ttk.Frame(f)
    section("Groq API key", "Free, no card needed. Sign in, Create API Key, paste it here.")
    key_box.pack(anchor="w", fill="x")
    key = tk.StringVar(value=cfg.get("groq_api_key", ""))
    key_entry = ttk.Entry(key_box, textvariable=key, show="•", width=W - 10)
    key_entry.pack(side="left")
    status = ttk.Label(f, text="", style="Muted.TLabel")

    def test_key():
        status.config(text="Checking…", foreground=MUTED)

        def work():
            err = core.check_groq_key(key.get().strip())
            root.after(0, lambda: status.config(
                text=err or "✓ Key works", foreground=ERR if err else OK))

        threading.Thread(target=work, daemon=True).start()

    ttk.Button(key_box, text="Test", command=test_key).pack(side="left", padx=(6, 0))
    link = ttk.Label(f, text="Get a free key at console.groq.com ↗", style="Link.TLabel", cursor="hand2")
    link.pack(anchor="w", pady=(4, 0))
    link.bind("<Button-1>", lambda _e: webbrowser.open(KEY_URL))
    status.pack(anchor="w")

    # Speaking style
    section("How do you talk?", "Helps Whisper keep your slang and spelling.")
    current = cfg.get("whisper_prompt", "")
    style_name = next((n for n, p in STYLES.items() if p == current), "Custom…")
    style_var = tk.StringVar(value=style_name)
    style_box = ttk.Combobox(f, textvariable=style_var, values=list(STYLES), state="readonly", width=W - 3)
    style_box.pack(anchor="w")
    custom = tk.StringVar(value=current if style_name == "Custom…" else "")
    custom_entry = ttk.Entry(f, textvariable=custom, width=W)
    custom_hint = ttk.Label(f, text="Write a short example sentence of how you talk.", style="Muted.TLabel")

    def on_style(*_):
        if style_var.get() == "Custom…":
            custom_entry.pack(anchor="w", pady=(4, 0), after=style_box)
            custom_hint.pack(anchor="w", after=custom_entry)
        else:
            custom_entry.pack_forget()
            custom_hint.pack_forget()

    style_var.trace_add("write", on_style)

    # Clean-up
    section("AI clean-up", "Uses Groq. Smart mode adds ~0.2 s.")
    cur = next((n for n, v in CLEANUP.items()
                if v == (bool(cfg.get("use_llm")), bool(cfg.get("intent_correction")) and bool(cfg.get("use_llm")))),
               next(iter(CLEANUP)))
    clean = tk.StringVar(value=cur)
    for name in CLEANUP:
        ttk.Radiobutton(f, text=name, variable=clean, value=name).pack(anchor="w")

    section("What do you usually talk about? (optional)", "Helps fix misheard names and jargon.")
    context = tk.StringVar(value=cfg.get("llm_context", ""))
    ttk.Entry(f, textvariable=context, width=W).pack(anchor="w")
    on_style()

    def on_mode(*_):
        state = "disabled" if mode.get() == "offline" else "normal"
        key_entry.config(state=state)

    mode.trace_add("write", on_mode)
    on_mode()

    def save():
        k = key.get().strip()
        if mode.get() == "online" and not k:
            status.config(text="Paste a Groq key first (or pick fully offline).", foreground=ERR)
            return
        prompt = STYLES[style_var.get()]
        use_llm, intent = CLEANUP[clean.get()]
        cfg.update(
            groq_api_key=k,
            force_local=mode.get() == "offline",
            whisper_prompt=custom.get().strip() if prompt is None else prompt,
            use_llm=use_llm,
            intent_correction=intent,
            llm_context=context.get().strip(),
        )
        core.save_config(cfg)
        saved["ok"] = True
        root.destroy()

    bar = ttk.Frame(f)
    bar.pack(fill="x", pady=(20, 0))
    ttk.Button(bar, text="Save & start", style="Accent.TButton", command=save).pack(side="right")
    ttk.Label(bar, text=f"V{core.__version__} · ~/.CONFIG/YAP/CONFIG.JSON", style="Meta.TLabel").pack(side="left")
    root.bind("<Return>", lambda _e: save())
    root.bind("<Escape>", lambda _e: root.destroy())
    root.mainloop()
    return saved["ok"]


def has_local_engine() -> bool:
    return sys.platform.startswith("linux") and bool(shutil.which("whisper-cli"))


if __name__ == "__main__":
    native = "--native" in sys.argv  # launched by the Linux `yap` app, which has the offline fallback
    sys.exit(0 if run_setup(core.load_config(), offline_option=native or has_local_engine()) else 1)
