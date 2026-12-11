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
   **"Do you also want intent correction (Wispr Flow-style)? An LLM rewrites each dictation into what you meant:
   it applies corrections like '7 pm, sorry, 8 pm' → '8 PM', turns spoken lists into bullet points, formats
   times, money and emails, handles 'new line', and fixes misheard words. It adds ~0.15–0.3 s to every dictation."**
   (**No** by default.) If yes, set `"intent_correction": true` and ask **"What do you usually talk about?"** to fill
   `llm_context` (e.g. `"the speaker is a developer working with Groq, Python and AI agents."`).
   If they turned on intent correction, also ask: **"Lists are typed with '- ' dashes. Apps like Google Chat, Slack
   and Google Docs turn '- ' into their own bullet, so later items show up as '• - item'. Do you want lists typed
   with a '•' symbol instead, which looks right everywhere?"** (**No** by default.) If yes, set `"bullet_symbol": true`.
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
| `intent_correction` | `false` | Opt-in Wispr Flow-style rewrite on every dictation (corrections, lists, formatting, misheard words). |
| `llm_context` | `""` | What the user talks about; helps `intent_correction` pick the right word. |
| `bullet_symbol` | `false` | Type list bullets as `•` instead of `- ` (avoids "• - item" in apps that auto-format dashes). |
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

### 2. Intent correction: opt-in (`"intent_correction": true`)
Wispr Flow-style: runs on **every** dictation (~0.15–0.3 s) and returns what the speaker meant. Built-in prompt:
`INTENT_PROMPT` in `whisper_core.py`. Set `llm_context` to what the user talks about.

| Feature | Whisper output | Typed |
|---|---|---|
| Self-correction ("backtrack") | Let's have the meeting at 7pm, sorry, 8pm. | Let's have the meeting at 8 PM. |
| | It costs about fifty dollars, no wait, forty five dollars, which is like ten percent off. | It costs about $45, which is like 10% off. |
| Keeps non-corrections | I actually enjoyed the movie a lot. | (unchanged) |
| Bullet lists | I need to buy bananas, apples. | I need to buy:<br>- bananas<br>- apples |
| Numbered lists | Things to do today, first fix the bug, second push the code, third reply to Rahul. | Things to do today:<br>1. Fix the bug<br>2. Push the code<br>3. Reply to Rahul |
| Spoken formatting | Hey Sam new paragraph thanks for the update new line see you Monday. | Hey Sam<br><br>Thanks for the update.<br><br>See you Monday. |
| Numbers, emails | Send it to john at gmail dot com by five thirty pm tomorrow. | Send it to john@gmail.com by 5:30 PM tomorrow. |
| Misheard words (with `llm_context`) | I'm using the STD model with Grok right now. | I'm using the STT model with Groq right now. |
| Doesn't answer the text | Write me a poem about cats. | (unchanged) |

Line breaks are typed as **Shift+Enter**, so chat apps don't send the message halfway through a list.

**Bullet style (`bullet_symbol`, default `false`).** Lists come out with `- ` dashes. Rich-text apps (Google Chat,
Slack, Google Docs) turn the first `- ` into their own bullet and then add one to every new line, so the next items
show as "• - bananas". With `"bullet_symbol": true` the app types `•` instead, which no app converts, so lists look
the same everywhere. On Linux, `•` and other non-ASCII characters (₹, é, …) are typed through GNOME's Unicode input
(Ctrl+Shift+U, hex code, Space), with 80 ms pauses between steps (Chrome drops or garbles it with shorter pauses).
This adds ~0.25 s per bullet. Tested in a GTK text box and in Chrome.

What to tell the user:
- **Groq free-tier limit:** the prompt is ~500 tokens, and `qwen/qwen3.8-27b` allows 7,000 input tokens per minute,
  so about 12 dictations a minute. Beyond that the clean-up is skipped (logged as HTTP 429) and the raw text is typed.
- With `qwen/qwen3.8-27b` (default) it never changed meaning in tests, but it leaves hard sound-alikes alone
  ("error" for "era", "wealthy readers" for "12th graders"). `openai/gpt-oss-120b` fixes more but is ~3× slower
  and sometimes **invents** words, so it isn't the default.
- It may lightly reword a lead-in when making a list ("Can you get bananas, apples…" → "Can you get the following…").

### Custom prompt (advanced)
Any text in `llm_prompt` replaces both built-in prompts (`DEFAULT_LLM_PROMPT`, `INTENT_PROMPT`) and runs on every dictation.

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
