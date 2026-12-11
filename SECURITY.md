# Security

## What leaves your computer

- **Online mode (default):** each dictation's audio is sent to Groq (`api.groq.com`) for transcription, and the
  transcript is sent to Groq again for clean-up (unless clean-up is off). See Groq's privacy policy.
- **Fully offline mode (Linux):** nothing is sent anywhere.
- yap has no telemetry, analytics or update checks.

Your Groq key is stored in `~/.config/yap/config.json` (permissions `600` on Linux/macOS). Don't share or commit it.

yap reads keyboard events (to detect `Ctrl+Shift`) and types text as keystrokes. On Linux this needs membership of
the `input` group, which lets any program you run read input devices; that's the same trade-off every Wayland
dictation tool makes.

## Reporting a vulnerability

Please don't open a public issue. Use GitHub's **Report a vulnerability** button under the **Security** tab of this
repository. You'll get a reply within a week.
