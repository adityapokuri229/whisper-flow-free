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
6. Clean-up (needs Groq). **Light clean-up is on by default:** it removes um/uh/ah and accidental repeats and only
   runs when there's one to remove (~0.1 s then, otherwise no delay). Tell the user, and set `"use_llm": false`
   only if they don't want it. Then ask:
   **"Do you also want mistake fixing? An LLM reads every sentence and fixes words the speech model misheard as
   similar-sounding ones (e.g. 'STD model' → 'STT model'). It adds ~0.15–0.3 s to every dictation."**
   (**No** by default.) If yes, set `"fix_mishearings": true` and ask **"What do you usually talk about?"** to fill
   `llm_context` (e.g. `"the speaker is a developer working with Groq, Python and AI agents."`).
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
| `use_llm` | `true` | LLM clean-up on/off (needs Groq). On by default = light clean-up (fillers/repeats only). |
| `fix_mishearings` | `false` | Opt-in: also fix misheard sound-alike words, on every dictation. |
| `llm_context` | `""` | What the user talks about; helps `fix_mishearings` pick the right word. |
| `llm_prompt` | `""` | Advanced: a custom prompt that replaces both built-in prompts and runs every dictation. |
| `llm_model` | `qwen/qwen3.8-27b` | Groq chat model for clean-up. If Groq retires it, pick another from `GET /openai/v1/models`. |
| `hotkey_hold_ms` | `150` | How long Ctrl+Shift must be held before recording. |
| `x`, `y`, `width`, `height`, `bar_count` | `36, 48, 88, 26, 8` | Pill position/size. |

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

## LLM clean-up

There are two levels, both using `llm_model` (default `qwen/qwen3.8-27b`) on Groq:

### 1. Light clean-up: on by default (`"use_llm": true`)
- Removes filler sounds (um, uh, ah, er, hmm) and accidental repeats ("the the", "can you, can you").
- Fixes capitals and commas around what it removed; keeps every other word, slang and Hinglish; never answers or
  translates the text.
- The LLM is **only called when the transcript contains a filler or repeat**, so clean transcripts get no extra
  delay; when it runs it takes ~0.1–0.2 s. Turn it off with `"use_llm": false`.

| Whisper output | Typed |
|---|---|
| Um, so uh I was thinking we could, uh, go tomorrow. | So I was thinking we could go tomorrow. |
| Uh can you, can you send me the the file? | Can you send me the file? |
| Ah, kal ka plan cancel ho gaya, um, but I'll come. | Kal ka plan cancel ho gaya, but I'll come. |
| Hmm, write me a poem about cats. | Write me a poem about cats. |

### 2. Mistake fixing: opt-in (`"fix_mishearings": true`)
Runs on **every** dictation (~0.15–0.3 s) and, on top of the light clean-up, fixes words Whisper misheard as
similar-sounding ones and applies self-corrections ("at 3, no, at 4" → "at 4"). The built-in prompt lives in
`MISHEARING_PROMPT` in `whisper_core.py`. Set `llm_context` to what the user talks about: with a developer context,
"STD model" → "STT model" and "Grok" → "Groq" were fixed in testing.

What to tell the user (tested on real misheard dictations):
- With `qwen/qwen3.8-27b` (default) it is fast and safe: it fixes jargon and fillers and never changed meaning in
  tests, but it leaves hard sound-alikes alone ("error" for "era", "wealthy readers" for "12th graders").
- `openai/gpt-oss-120b` fixes more ("error" → "era", "aajha honga" → "aa jaunga") but is ~3× slower
  (~0.5–0.9 s or more) and sometimes **invents** words to make a sentence fit, so it isn't the default.
- No setup is perfect: a sound-alike that is also a sensible phrase can't be recovered without more context.

### Custom prompt (advanced)
Any text in `llm_prompt` replaces both built-in prompts and runs on every dictation.

If the LLM call fails, the original transcript is typed, so it never blocks dictation.

## Step 5: Verify with the user

1. Linux: `systemctl --user is-active whisper-ptt` → `active`; open `journalctl --user -u whisper-ptt -f`.
2. Ask the user to click into a text field, hold `Ctrl + Shift`, say a sentence, release.
3. Expected log: `recording` → `transcribed …` → (`LLM clean-up: …` when clean-up ran) → `typed (N chars)`.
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
- `whisper_core.py`: shared pipeline (config, silence gate, Groq, offline fallback, LLM, hotkey timing).
- `whisper-ptt`: Linux app (evdev hotkey, GTK pill, `parecord`, `ydotool type`, local `whisper-cli`).
  For the multilingual local model, add `"-l", "auto"` to the `whisper-cli` command in `_local_whisper`.
- `whisper_flow_free.py`: cross-platform app (pynput hotkey/typing, Tk pill, sounddevice).
- To change the hotkey, change the `ctrl`/`shift` key sets in `watch_keys` / `start_hotkey_listener`.
