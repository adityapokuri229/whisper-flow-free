<div align="center">

# yap

**Hold `Ctrl+Shift`, talk, let go. Clean text appears wherever your cursor is.**

Free, open-source, Wispr Flow-style dictation for Linux, Windows and macOS.<br>
No subscription, no account, no Electron, no clipboard. About 1,800 lines of Python and HTML.

<img src="assets/demo.svg" alt="yap demo: a rambling spoken sentence turns into a clean numbered list" width="760">

[Install](#install) · [How it works](#how-it-works) · [Settings](#settings) · [Privacy](#privacy) · [FAQ](#faq)

</div>

## Why yap

- **It types what you meant, not what you said.** "Meet at 7, sorry 8" becomes "Meet at 8 PM". Spoken lists become
  numbered lists, "new line" makes a new line, um and uh disappear, misheard names get fixed.
- **A real app.** It sits in your app menu, has a clean settings window and updates itself.
- **Fast.** Groq's `whisper-large-v3-turbo` plus a quick clean-up: text lands in about a second.
- **Tiny.** No Electron, no background browser. The Linux app idles at about 50 MB of RAM and ~0% CPU.
- **Works where others don't.** Real keystrokes, so it works in any app, including GNOME on Wayland. Your clipboard
  is never touched.
- **Talks like you.** Slang and mixed languages (Gen Z, Hinglish in Roman script) stay as you said them.
- **Offline fallback (Linux).** No internet? A local whisper.cpp model takes over automatically. Or go fully offline.
- **Free.** Groq's free tier covers normal daily use. No credit card.

## Install

You need a free Groq API key: sign in at [console.groq.com/keys](https://console.groq.com/keys) →
**Create API Key**. yap's settings window asks for it on first launch.

**Linux** (GNOME Wayland/X11, recommended: native app with offline fallback)
```bash
curl -fsSL https://raw.githubusercontent.com/adityapokuri229/yap/main/install.sh | bash
```
Or download `yap-linux.tar.gz` from [Releases](https://github.com/adityapokuri229/yap/releases/latest) and run
`tar xzf yap-linux.tar.gz && ./yap-linux/install.sh`. Either way it installs the packages (asks for your sudo password), adds yap to your app menu, sets up autostart and opens settings. Log out and back in
once if it tells you to.

**Windows / macOS**: download from [Releases](https://github.com/adityapokuri229/yap/releases/latest), run it,
paste your key, done.
- Windows: `yap-windows.exe`. If SmartScreen warns, **More info → Run anyway** (the app isn't code-signed yet).
- macOS: `yap-macos.zip`, unzip, right-click the app → **Open** the first time (it isn't notarized yet). Allow **Microphone**,
  **Accessibility** and **Input Monitoring** in System Settings → Privacy & Security.

**Let an AI agent do it:** tell Claude Code, Cursor or Codex *"set up yap for me"* in this repo. It follows
[AGENTS.md](AGENTS.md) and asks you the right questions.

From source, manual steps, autostart on Windows/macOS and offline mode: [docs/INSTALL.md](docs/INSTALL.md).

## How it works

1. Hold **`Ctrl+Shift`** for 150 ms (with no other key, so shortcuts like `Ctrl+Shift+T` still work).
   A small pill with a live waveform appears top-left.
2. Talk. Let go. Recording continues 0.3 s so your last word isn't cut off.
3. Groq Whisper transcribes it, an LLM cleans it up, and yap **types** it into the focused field.
   A red dot on the pill means something failed; nothing is typed when no field is focused.

| You say | yap types |
|---|---|
| Let's have the meeting at 7pm, sorry, 8pm. | Let's have the meeting at 8 PM. |
| Um, so uh I was thinking we could, uh, go tomorrow. | So I was thinking we could go tomorrow. |
| I need to buy bananas, apples. | I need to buy:<br>1) Bananas<br>2) Apples |
| Send it to john at gmail dot com by five thirty pm tomorrow. | Send it to john@gmail.com by 5:30 PM tomorrow. |
| Hey Sam new paragraph thanks for the update new line see you Monday. | Hey Sam<br><br>Thanks for the update.<br><br>See you Monday. |
| Ah, kal ka plan cancel ho gaya, um, but I'll come. | Kal ka plan cancel ho gaya, but I'll come. |

## Settings

<img src="assets/settings.png" alt="yap settings window" width="340" align="right">

Search **yap** in your app menu (Start menu, Launchpad, GNOME Activities) to open settings at any time;
changes apply on your next dictation. Everything lives in
`~/.config/yap/config.json` (Windows: `%USERPROFILE%\.config\yap\config.json`):

| Setting | What it does |
|---|---|
| **Clean-up** | Smart (default): corrections, lists, formatting. Light: only removes um/uh. Off. |
| **How you talk** | A short example of your style, so Whisper keeps your slang and language mix. |
| **What you talk about** | Helps fix misheard names and jargon ("Grok" → "Groq"). |
| **Engine** (Linux) | Groq with local fallback, or fully offline. |
| **Updates** | Automatic (default): new releases install themselves and yap restarts. Or off. |

Every key, with defaults: [AGENTS.md → Step 3](AGENTS.md#step-3-write-the-config).

<br clear="right">

## Privacy

- **Online (default):** your audio goes to [Groq](https://groq.com/privacy-policy/) for transcription, and the text
  goes to Groq again for clean-up. Nothing else leaves your machine. No analytics, no telemetry, no account.
- **Fully offline (Linux):** pick it in settings. Audio never leaves your computer.
- Your API key is stored only in your local config file (readable only by you).
- Once a day yap asks GitHub whether there's a new release. Turn it off under **Updates**.

## FAQ

**Is it really free?** Yes. Groq's free tier allows far more than normal dictation (about 12 smart clean-ups a
minute; if you go over, the raw text is typed instead).

**Does it work on Wayland?** Yes, that's what the native Linux app is for: it reads keys with `evdev` and types
with `ydotool`, so it works in every app on GNOME Wayland.

**Hindi, Hinglish, other languages?** Groq Whisper is multilingual. Pick **Hinglish** or write your own style
example under **How you talk** in settings. The offline `.en` models are English only.

**How is this different from Wispr Flow / OpenWhispr?** Same idea, much smaller: no Electron, no account, no
clipboard pasting, free.

## Contributing

Bugs and ideas welcome: [open an issue](https://github.com/adityapokuri229/yap/issues). See
[CONTRIBUTING.md](CONTRIBUTING.md). The code is small on purpose:

| File | What |
|---|---|
| `whisper_core.py` | Shared pipeline: config, silence gate, Groq, offline fallback, LLM clean-up, hotkey timing |
| `yap` | Linux app: evdev hotkey, GTK pill, `parecord`, `ydotool` typing, local `whisper-cli` |
| `yap.py` | Windows/macOS app: pynput hotkey and typing, Tk pill, sounddevice |
| `yap_settings.py`, `ui/` | The settings window (system web view, no bundled browser) |
| `updater.py` | Daily auto-update from GitHub releases, checksum-verified |

## License

[MIT](LICENSE)
