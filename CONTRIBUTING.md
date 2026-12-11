# Contributing

Thanks for helping. yap stays **small and light**: plain Python, few dependencies, no frameworks.
Please keep it that way; open an issue first for anything big.

## Dev setup (Linux)

```bash
git clone https://github.com/adityapokuri229/yap.git && cd yap
./install.sh            # once
./update.sh             # after each change: re-links ~/.local/bin and restarts the service
journalctl --user -u yap -f
```

Windows/macOS: `pip install -r requirements.txt && python yap.py`.

## Guidelines

- Shared logic goes in `whisper_core.py` so both apps get it.
- Never log or print API keys or transcripts beyond what the existing log lines do.
- Test a change on the platform it touches and say which one in the PR.
- Prompt changes (`INTENT_PROMPT`, `DEFAULT_LLM_PROMPT`): include before/after examples in the PR. They must never
  change meaning or answer the dictated text.

## Bug reports

Include your OS and desktop (e.g. Fedora 41, GNOME Wayland), how you installed, and the log lines around the problem
(`journalctl --user -u yap -n 50`). Remove anything private first.
