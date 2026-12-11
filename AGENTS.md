# Setup guide for AI agents

You are setting up **Whisper Flow Free** (push-to-talk dictation) for a user.
Follow this file top to bottom. **Ask the questions in step 1 before running anything**, one short message at a time,
and use the answers to pick the steps below. Never guess an answer the user can give you.

## How the app works (read first)

- Hold `Ctrl + Shift` (for 150 ms, with no other key) → records the mic → release → transcribes → **types the text
  as keystrokes into the focused field**. The clipboard is never used. If nothing is focused, nothing is typed.
- Engine order (Linux `whisper-ptt`):
  1. **Groq `whisper-large-v3-turbo`** (cloud, primary; fast, multilingual, handles Hinglish/mixed speech).
  2. **Local whisper.cpp model** (default `ggml-small.en.bin`), used **only when Groq can't be reached** (no internet).
     API errors such as a bad key or rate limit are shown, not silently sent to the local model.
  3. With `"force_local": true` the app never contacts Groq (fully offline).
- The cross-platform `whisper_flow_free.py` (Windows/macOS/prebuilt binaries) is **Groq only**: no offline mode.
- Config: `~/.config/whisper-ptt/config.json` (Windows: `%USERPROFILE%\.config\whisper-ptt\config.json`).
  It is created with defaults on first run; edit it, then restart the app.
- Failures show a red dot on the pill. On Linux, every step is logged:
  `journalctl --user -u whisper-ptt -f`.

## Step 1: Ask the user

Ask these, in order. Defaults are in **bold**; recommend them if the user is unsure.

1. **Operating system?** Linux (which distro, Wayland or X11?) / Windows / macOS.
2. **Online or offline?**
   - **Hybrid (recommended on Linux):** Groq when online, local `small.en` when offline.
   - **Online only (recommended on Windows/macOS):** Groq only. Works on every OS. Simplest.
   - **Fully offline:** local model only, audio never leaves the machine. *Linux only.* Slower and less accurate,
     English only with `.en` models.
3. If Groq is used (**recommended**): ask **"Do you already have a Groq API key (starts with `gsk_`)?"**
   - If not, walk them through it, one step at a time, waiting for them to confirm each step:
     1. Open https://console.groq.com and sign in (Google, GitHub or email). No credit card is needed.
     2. Open **API Keys** (https://console.groq.com/keys) → **Create API Key** → name it `whisper-flow` → **Submit**.
     3. Copy the key right away; Groq shows it only once.
   - Ask them to paste it, then write it to `"groq_api_key"` in the config yourself.
     Never invent, reuse or print the key back in full, and never commit it to git.
4. If a local model is used: **which model?**
   | Model | Size | Speed (CPU) | Notes |
   |---|---|---|---|
   | `base.en` | ~150 MB | fastest | more misheard words |
   | **`small.en`** | ~490 MB | ~2–3× slower than base | **recommended balance** |
   | `small` (multilingual) | ~490 MB | same as small.en | non-English/mixed speech; needs `-l auto` (see Customising) |
5. **How do you usually talk: plain English, slang, or mixing languages (e.g. Hinglish)? Which languages?**
   If not plain English, set `whisper_prompt` to a short example of their style (step 4).
6. **Do you want LLM clean-up?** (**No** by default; see "LLM post-processing" below before offering it.)
7. **Start automatically on login?** (**Yes** on Linux via systemd.)
8. Optional: different hotkey, pill position/size? (Defaults are fine for most people.)

Commands that need `sudo`/admin: tell the user to run them themselves and type their own password.
Never ask for, accept, or type the user's password.

## Step 2: Install

### Linux (`whisper-ptt`, GNOME Wayland/X11)

```bash
sudo dnf install -y ydotool python3-gobject pulseaudio-utils        # Debian/Ubuntu: see install.sh
sudo usermod -aG input $USER
echo 'KERNEL=="uinput", GROUP="input", MODE="0660"' | sudo tee /etc/udev/rules.d/80-uinput.rules
sudo udevadm control --reload-rules
```
Tell the user to **log out and back in** (for the `input` group), then:

```bash
./install.sh                                   # deps + scripts into ~/.local/bin
systemctl --user enable --now ydotoold.service # needed for typing
```

For later code changes or `git pull`, `./update.sh` symlinks the scripts into `~/.local/bin` and restarts the app.

**Only if a local model is used (hybrid or offline):**
```bash
git clone https://github.com/ggml-org/whisper.cpp ~/whisper.cpp
cd ~/whisper.cpp && cmake -B build && cmake --build build -j --config Release
ln -sf ~/whisper.cpp/build/bin/whisper-cli ~/.local/bin/whisper-cli
./models/download-ggml-model.sh small.en        # or base.en / small
```
Check: `whisper-cli -m ~/whisper.cpp/models/ggml-small.en.bin -f ~/whisper.cpp/samples/jfk.wav -nt -np`
prints the JFK quote.

### Windows / macOS

Prebuilt binary from GitHub Releases, or from source:
```bash
pip install -r requirements.txt
python whisper_flow_free.py
```
macOS: grant **Microphone**, **Accessibility** and **Input Monitoring** to the terminal/app in
System Settings → Privacy & Security. Windows autostart: shortcut in `shell:startup`.

## Step 3: Write the config

Start the app once to create the file, stop it, then set the keys that match the answers:

| Choice | Settings |
|---|---|
| Hybrid | `"groq_api_key": "gsk_…"`, `"force_local": false`, `"model_path": "~/whisper.cpp/models/ggml-small.en.bin"` |
| Online only | `"groq_api_key": "gsk_…"`, `"force_local": false` |
| Fully offline | `"groq_api_key": ""`, `"force_local": true`, `"model_path": "~/whisper.cpp/models/ggml-<model>.bin"` |

All keys:

| Key | Default | Meaning |
|---|---|---|
| `groq_api_key` | `""` | Groq key. Empty = Groq not used. |
| `force_local` | `false` | `true` = never call Groq (Linux only). |
| `model_path` | `~/whisper.cpp/models/ggml-small.en.bin` | Local model (Linux only). |
| `threads` | `8` | CPU threads for the local model. |
| `whisper_prompt` | `""` | Short example of how the user talks: slang, spelling, language mix (step 4). |
| `use_llm` / `llm_prompt` | `false` / `""` | Optional LLM post-processing (needs Groq). |
| `llm_model` | `qwen/qwen3.8-27b` | Groq chat model for clean-up. If Groq retires it, pick another from `GET /openai/v1/models`. |
| `hotkey_hold_ms` | `150` | How long Ctrl+Shift must be held before recording. |
| `x`, `y`, `width`, `height`, `bar_count` | `36, 48, 88, 26, 8` | Pill position/size. |
| `deepgram_api_key` | `""` | Alternative cloud engine (Linux only), used if no Groq key. |

## Step 4: Language and style (`whisper_prompt`)

Whisper copies the style of this hint, so write it **as a short example of how the user actually talks**:
their slang, spelling and language mix, with normal capitalisation. Example sentences work much better than an
abstract description: a description like "casual, slang-heavy speech…" still turned "nah" into "no" in testing,
while the example below keeps "nah", "ngl", "gonna", "fr" and Roman-script Hinglish.

Recommended for casual Gen Z / Hinglish speech (tested):
```json
"whisper_prompt": "Casual Gen Z texting, Hinglish in Roman script. Nah bro, ngl that's lowkey mid, fr. Yeah, I'm gonna dip, kal ka plan cancel ho gaya lol."
```

Rules:
- Keep it under ~200 characters, and don't keep adding words to it; a few typical phrases are enough.
- Use normal capitalisation: an all-lowercase hint makes every transcript lowercase.
- On near-silent clips Whisper repeats the hint back. The app drops any transcript that just copies the hint, so
  if the user really says one of the hint's phrases word for word, it is dropped too.
- Leave it empty (`""`) for plain English. The hint adds ~20 ms to transcription.

Limits to tell the user: rare slang said **alone** in a 1–2 s clip can still come out wrong; inside a full
sentence it is much more reliable. LLM clean-up (below) can fix misheard slang from context. `.en` local models
only understand English, so mixed speech offline needs the multilingual `small` model.

## LLM post-processing: is it needed?

**Default: off.** Groq Whisper already adds punctuation and capitals. An LLM step adds ~0.2–0.4 s per dictation and,
with mixed languages, may "fix" Hinglish into English. Offer it only if the user wants Wispr-Flow-style extras:

- removing fillers ("um", "like", "you know"),
- applying self-corrections ("at 3, no, at 4" → "at 4"),
- turning spoken lists into bullet points,
- fixing misheard Hinglish (tested: "mein aaj aajha honga" → "main aaj aaunga").

Suggested prompt (`"use_llm": true`):
```
You clean up dictated text. Remove filler words and false starts, apply the speaker's self-corrections,
fix obvious mis-hearings. Keep the speaker's words, language mix and tone; never translate, answer, or add
anything. Output only the cleaned text.
```
If the LLM call fails, the original transcript is typed, so it never blocks dictation.

## Step 5: Verify with the user

1. Linux: `systemctl --user is-active whisper-ptt` → `active`; open `journalctl --user -u whisper-ptt -f`.
2. Ask the user to click into a text field, hold `Ctrl + Shift`, say a sentence, release.
3. Expected log: `recording` → `transcribed …` → `typed (N chars)`.
4. Hybrid: ask them to turn Wi-Fi off and repeat; expect `offline (…); using local model`.

## Troubleshooting

| Symptom | Fix |
|---|---|
| No `recording` line | User not in `input` group (log out/in), or another key was held. |
| `skipped: … too short or silent` | Hold longer / speak louder; mic input level in system settings. |
| `ydotool failed` | `systemctl --user enable --now ydotoold`; check `YDOTOOL_SOCKET` in the service. |
| Red dot, `HTTP 401` | Wrong Groq key. `HTTP 429` = rate limit. |
| Red dot, `whisper-cli/model not found` | Offline with no local model: build whisper.cpp and download the model. |
| Slang/Hindi words garbled | Set `whisper_prompt` to an example of their style; say slang inside a sentence; offline needs the multilingual model. |
| Hint sentence gets typed on a quick tap | Update the app (`./update.sh`); newer versions drop transcripts that copy the hint. |

## Customising

The code is small on purpose; edit it directly:
- `whisper_core.py`: shared pipeline (config, silence gate, Groq/Deepgram, offline fallback, LLM, hotkey timing).
- `whisper-ptt`: Linux app (evdev hotkey, GTK pill, `parecord`, `ydotool type`, local `whisper-cli`).
  For the multilingual local model, add `"-l", "auto"` to the `whisper-cli` command in `_local_whisper`.
- `whisper_flow_free.py`: cross-platform app (pynput hotkey/typing, Tk pill, sounddevice).
- To change the hotkey, change the `ctrl`/`shift` key sets in `watch_keys` / `start_hotkey_listener`.
