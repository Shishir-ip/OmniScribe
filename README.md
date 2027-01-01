<div align="center">

<img src="assets/banner.png" alt="OmniScribe — free voice typing for Windows in any language" width="100%">

# OmniScribe

**Free voice typing for Windows — speak in any language, text appears at your cursor.**

A tiny Win+H-style floating pill that turns your speech into typed text in *any* app:
Notepad, Word, browser, chat, code editors. No API key. No login. No subscription.

[![Website](https://img.shields.io/badge/website-OmniScribe-4f8cff?style=flat-square&logo=googlechrome&logoColor=white)](https://shishir-ip.github.io/OmniScribe/)
[![Release](https://img.shields.io/github/v/release/Shishir-ip/OmniScribe?style=flat-square&color=4f8cff)](https://github.com/Shishir-ip/OmniScribe/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Shishir-ip/OmniScribe/total?style=flat-square&color=30d158)](https://github.com/Shishir-ip/OmniScribe/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078d4?style=flat-square&logo=windows)](https://github.com/Shishir-ip/OmniScribe/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)](OmniScribe.pyw)

[Website](https://shishir-ip.github.io/OmniScribe/) · [Download](#-download) · [How to use](#-how-to-use) · [AI Refine](#ai-refine-setup) · [Hotkeys](#-hotkey-setup) · [FAQ](#-faq)

</div>

---

## What is OmniScribe?

OmniScribe is a **free, open-source speech-to-text dictation app for Windows**. Press a hotkey, speak naturally in **English, Bangla, Hindi, Spanish, Arabic, or any of 90+ languages** — the language is detected automatically — and your words are typed at the cursor, in whatever app you're using. Think Windows Voice Typing (`Win+H`), but faster, prettier, multilingual, and working everywhere.

<img src="assets/demo-notepad.png" alt="OmniScribe typing English and Bangla speech into Notepad automatically" width="720">

## Features

- **Type with your voice in any app** — Notepad, Word, Google Docs, WhatsApp, Discord, VS Code, anywhere you can type.
- **Any language, auto-detected** — speak Bangla, English, Hindi, Arabic, Spanish… no settings needed.
- **Global hotkeys** — `F8` to start/stop recording, `Shift+Win+H` to open the pill **and start dictating instantly** (press again to stop & type). Both fully remappable.
- **Win+H-style floating pill** — smooth anti-aliased capsule with a live 60 fps voice visualizer, soft glow and shadow.
- **Never steals focus** — clicking the pill keeps your text box selected; text always lands where you were typing.
- **Manual controls** — tap the mic button to start/stop, `Esc` to cancel, drag the pill anywhere.
- **Tray app** — closes to the system tray, optional Start-with-Windows. Boots **silently in the background**: no pop-up at startup, the pill only appears when you call it with your hotkey.
- **Free** — no account, no API key, no usage limits of its own.
- **Zero setup** — no FFmpeg, no extra downloads, no PATH editing. Install (or run the portable EXE) and start speaking.
- **AI Refine (optional, v1.4)** — one toggle cleans up grammar, removes stutters/repetitions and restores words the transcriber wrote in the wrong language or script (e.g. Bangla spoken but Hindi/English written) — *without changing what you said*. Bring your own key: **Gemini, Groq, OpenRouter, or any OpenAI-compatible endpoint** (Ollama, LM Studio, vLLM…). [Setup below](#ai-refine-setup).
- **Pause-split dictation (v1.4)** — long speeches are transcribed chunk-by-chunk at your natural pauses, so big recordings never overload the API. Chunks type live as you speak.
- **Smart delivery (v1.4)** — text lands in whatever text box is focused *at that moment*. If you closed the app or switched to something without a text box, your full dictation is copied to the clipboard with a prompt to paste it anywhere.
- **Two flavors** — proper installer (shows in Settings → Apps, with uninstaller) or a single portable EXE.

| Idle | Listening | Refining (AI) |
|---|---|---|
| ![OmniScribe idle pill with mic button and F8 hint](assets/pill-idle.png) | ![OmniScribe listening with blue voice visualizer bars](assets/pill-listening.png) | ![OmniScribe pill showing amber Refining spinner while AI cleans the transcript](assets/pill-refining.png) |

## Download

🌐 **Official website: [shishir-ip.github.io/OmniScribe](https://shishir-ip.github.io/OmniScribe/)** — interactive demo, install guide and hotkey setup.

Get the latest version from the **[Releases page](https://github.com/Shishir-ip/OmniScribe/releases/latest)**:

| File | What it is |
|---|---|
| `OmniScribeSetup-1.4.0.exe` | **Installer (recommended).** Registers OmniScribe in Settings → Apps, adds a Start Menu shortcut and an uninstaller. |
| `OmniScribe-Portable-1.4.0.exe` | **Portable.** One file, no install — run it from anywhere, even a USB stick. |

> **No extra setup needed.** Everything is bundled — no FFmpeg, no PATH editing, no dependencies. It works out of the box.

## Installation

### Installer version

1. Download `OmniScribeSetup-1.4.0.exe` from [Releases](https://github.com/Shishir-ip/OmniScribe/releases/latest).
2. Double-click it → Next → Install. No admin rights needed (per-user install).
3. Launch **OmniScribe** from the Start Menu. The pill appears near the bottom of your screen.
4. To uninstall: **Settings → Apps → OmniScribe → Uninstall**.

### Portable version

1. Download `OmniScribe-Portable-1.4.0.exe`.
2. Put it in any folder (e.g. `Downloads` or a USB drive) and double-click it. That's it.
3. The app runs from the tray; launching the file again while it's running simply shows the pill.
4. To remove it: exit from the tray icon and delete the file.

## How to use

1. Click into any text box (Notepad, browser, chat…).
2. Press **`F8`** (or tap the mic button on the pill).
3. **Speak** — in any language. The blue bars dance with your voice.
4. Press **`F8`** again (or tap the blue stop button).
5. Your words are typed at the cursor. The pill flashes **Voice Transcribed**. Your original clipboard is restored afterwards.

**Long speeches (v1.4):** just keep talking. When you pause for ~2.5 seconds, OmniScribe transcribes that part in the background and keeps recording — chunks type live into your text box as they finish, so nothing is lost and the API never gets one giant request. The pause gap is adjustable in Settings (*Pause split*).

**No text box at the moment? No problem (v1.4):** if you closed the target app or switched to something without a text box while speaking, the finished dictation is copied to your **clipboard** and the pill tells you to press `Ctrl+V` wherever you want it.

**One-key flow (v1.1):** press **`Shift+Win+H`** once — the pill opens *and* starts listening immediately. Speak, press it again → your words are typed. No clicking, no second hotkey needed.

- **`Esc`** cancels a recording without typing anything.
- **`Shift+Win+H`** opens the pill and starts dictation; press again to stop and type (like Windows Voice Typing, but one key does everything).
- **X** on the pill hides it to the tray — the app keeps running.
- **Start with Windows** (Settings) launches OmniScribe silently in the tray at boot — no pill pop-up. Call it anytime with your hotkey; close it with **X** when done.
- **Tray icon:** double-click = show, right-click = Show / Settings / Exit.
- **Drag** the pill anywhere on screen.

## Hotkey setup

Both hotkeys are configurable — this works identically in the **installer and portable** versions:

1. Click the **gear icon** on the pill (or tray → Settings).
2. Edit the two fields:
   - **Record start / stop hotkey** — default `f8`
   - **Open + dictate hotkey** — default `shift+windows+h` (shows the pill and starts listening; press again to stop & type)
3. Click **Save**. Changes apply instantly and persist across restarts.

**Hotkey syntax examples:**

| You type | Meaning |
|---|---|
| `f9` | F9 key |
| `shift+h` | Shift + H |
| `ctrl+alt+space` | Ctrl + Alt + Space |
| `ctrl+shift+v` | Ctrl + Shift + V |
| `windows+v` | Win + V |

> Note: plain `Win+H` is reserved by Windows itself, so the default is `Shift+Win+H`. Pick any free combination you like.
> Settings are stored in `%APPDATA%\OmniScribe\config.json` — the portable version keeps them there too.

<img src="assets/settings.png" alt="OmniScribe settings dialog with hotkeys and the AI Refine section" width="340">

## AI Refine setup

**AI Refine** is an optional post-processing step: after transcription, a fast AI model lightly cleans the text — fixing grammar and punctuation, removing stutters and repeated words, and restoring words the transcriber wrote in the **wrong language or script** (say Bangla, get Hindi/English letters → Refine writes it back in proper Bangla). It never rewrites your meaning, never translates, and never adds content. If the AI call fails, you still get the raw transcript — nothing is lost.

It's **off by default** and needs your own API key from any one of these providers:

| Provider | Default model | Why pick it |
|---|---|---|
| **Gemini** | `gemini-3.5-flash-lite` | Free tier, very fast (minimal thinking mode) |
| **Groq** | `openai/gpt-oss-120b` | Free tier, extremely fast inference |
| **OpenRouter** | `openrouter/free` | One key, routes across free models |
| **Custom (OpenAI-compatible)** | any | Local & private: Ollama, LM Studio, vLLM, any `/v1/chat/completions` endpoint |

### Enable it

1. Open the pill → **gear icon** → scroll to **AI REFINE**.
2. Tick **Refine my speech with AI**.
3. Pick a **Provider**, paste your **API key**, keep the default **Model** (or type your own).
4. **Save**. The pill now shows an amber **Refining…** spinner while it cleans each chunk.

> With Refine on, recording only starts when a text box is actually selected — the pill tells you if none is focused.

### Get a key (step by step)

**Gemini** — 1) Go to [aistudio.google.com/apikey](https://aistudio.google.com/apikey) and sign in with a Google account. 2) Click **Create API key**. 3) Copy the key (starts with `AIza…`) into OmniScribe. Free tier is plenty for dictation.

**Groq** — 1) Sign up at [console.groq.com](https://console.groq.com). 2) Open **API Keys** → **Create API Key**. 3) Copy it (starts with `gsk_…`) into OmniScribe.

**OpenRouter** — 1) Sign up at [openrouter.ai](https://openrouter.ai). 2) Open **Keys** → **Create Key**. 3) Copy it (starts with `sk-or-…`). The default `openrouter/free` model routes to free models; you can type any other OpenRouter model id instead.

**Custom / local** — no key needed for local servers. Set **Base URL** to your server's OpenAI-compatible root, e.g.:

| Server | Base URL | Model example |
|---|---|---|
| Ollama | `http://localhost:11434/v1` | `llama3.2` (any model you've pulled) |
| LM Studio | `http://localhost:1234/v1` | the model id shown in LM Studio |
| vLLM / other | `http://host:port/v1` | your served model name |

<img src="assets/settings-custom.png" alt="OmniScribe AI Refine settings with a custom OpenAI-compatible endpoint (Ollama)" width="340">

**Speed:** requests use minimal/low reasoning modes and short prompts, so refinement typically adds well under a second on Gemini/Groq. Refine runs per pause-chunk, in parallel with your continued speaking.

## How it works

```
Microphone → WAV (built-in encoder — no FFmpeg or other tools needed)
          → pause-split: each natural pause ships a chunk
          → POST https://chatgpt.com/backend-api/transcribe
            (anonymous session cookies + Chrome TLS fingerprint via curl_cffi)
          → [optional AI Refine: Gemini / Groq / OpenRouter / custom endpoint]
          → focused text box? type it live : cache → clipboard + "press Ctrl+V"
```

The transcription endpoint is the one behind ChatGPT's voice-input button. It works **logged-out** with anonymous cookies, which is why OmniScribe needs no account or API key. The pill itself is a Win32 layered window with true per-pixel alpha (`UpdateLayeredWindow`), so it renders perfectly smooth and never activates/steals focus (`WS_EX_NOACTIVATE`).

## FAQ

**Is OmniScribe free?**
Yes — MIT-licensed, no account, no API key, no payment.

**Which languages are supported?**
90+ languages with automatic detection, including English, Bangla (বাংলা), Hindi, Urdu, Arabic, Spanish, French, German, Chinese, Japanese and more. Just speak.

**Does it work offline?**
No — audio is sent to the transcription service, so internet is required.

**Is my audio private?**
Audio goes to OpenAI's servers for transcription. Don't dictate passwords or sensitive data. See the disclaimer below.

**Is AI Refine free? Does it change what I said?**
Refine itself costs nothing in the app; you use your own provider key (Gemini, Groq and OpenRouter all have free tiers, and local models via Ollama/LM Studio are fully free and private). The model is instructed to only fix grammar/repetitions and wrong-script words — never to rewrite, translate or add meaning. If refinement fails, the raw transcript is used.

**Does AI Refine send my text somewhere?**
Only to the provider you configure, with your own key. With a local Custom endpoint (Ollama/LM Studio) nothing leaves your PC.

**Why does Windows SmartScreen warn me?**
The EXE is unsigned (open-source hobby project). Click "More info → Run anyway", or run from source with Python.

**Can I use it on Windows 10?**
Yes, Windows 10 and 11 are both supported.

**Does it work in games / admin apps?**
It types via clipboard + Ctrl+V into the focused window. Apps running as administrator may block input from non-admin processes — run OmniScribe as admin if needed.

## Build from source

```bash
git clone https://github.com/Shishir-ip/OmniScribe.git
cd OmniScribe
pip install -r requirements.txt
python OmniScribe.pyw          # run directly — no extra tools needed
```

Build the portable EXE yourself:

```bash
pip install pyinstaller
pyinstaller --onefile --noconsole --name OmniScribe ^
  --collect-all curl_cffi --collect-all sounddevice --collect-all comtypes OmniScribe.pyw
```

The Inno Setup installer script is in [`build/OmniScribe.iss`](build/OmniScribe.iss).

## Troubleshooting

| Problem | Fix |
|---|---|
| `HTTP 403` / `Error` flash | The service may be rate-limiting; wait a minute and retry. |
| Nothing gets typed | Make sure a text box is focused before pressing F8. Admin apps need OmniScribe run as admin. With AI Refine on, recording won't start without a focused text box. |
| "Select a text box first" | AI Refine is on and no editable field is focused — click into a text box, then press your hotkey. |
| Refine seems to do nothing | Check the API key/model in Settings; on failure the raw transcript is used silently. Custom providers need a correct Base URL ending in `/v1`. |
| Dictation landed on the clipboard | No text box was focused when the chunk finished — press `Ctrl+V` where you want it. |
| Hotkey does nothing | Another app may own that combo — pick a different one in Settings. |
| App logs | `%APPDATA%\OmniScribe\omniscribe.log` |

## Disclaimer

OmniScribe uses an **unofficial** ChatGPT endpoint. It is free today but may change, rate-limit, or stop working at any time — this is not an official OpenAI product or API. Use responsibly and respect the service's terms. Your audio is processed on OpenAI's servers; do not dictate sensitive content.

## License

[MIT](LICENSE) © Shishir-ip

---

<div align="center">

**If OmniScribe saves you time, [star the repo](https://github.com/Shishir-ip/OmniScribe) — it helps others find it.**

Keywords: voice typing · speech to text · dictation · speech recognition · voice to text Windows · free dictation software · Bangla voice typing · multilingual speech to text · Win+H alternative · push to talk typing · AI grammar correction · speech cleanup · Gemini dictation · Groq voice typing · OpenRouter · Ollama voice input

</div>