<div align="center">

<img src="assets/banner.png" alt="OmniScribe — free voice typing for Windows in any language" width="100%">

# OmniScribe

**Free voice typing for Windows — speak in any language, text appears at your cursor.**

A tiny Win+H-style floating pill that turns your speech into typed text in *any* app:
Notepad, Word, browser, chat, code editors. No API key. No login. No subscription.

[![Release](https://img.shields.io/github/v/release/Shishir-ip/OmniScribe?style=flat-square&color=4f8cff)](https://github.com/Shishir-ip/OmniScribe/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/Shishir-ip/OmniScribe/total?style=flat-square&color=30d158)](https://github.com/Shishir-ip/OmniScribe/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%2010%2F11-0078d4?style=flat-square&logo=windows)](https://github.com/Shishir-ip/OmniScribe/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab?style=flat-square&logo=python&logoColor=white)](OmniScribe.pyw)

[Download](#-download) · [How to use](#-how-to-use) · [Hotkeys](#-hotkey-setup) · [FAQ](#-faq)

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
- **Two flavors** — proper installer (shows in Settings → Apps, with uninstaller) or a single portable EXE.

| Idle | Listening |
|---|---|
| ![OmniScribe idle pill with mic button and F8 hint](assets/pill-idle.png) | ![OmniScribe listening with blue voice visualizer bars](assets/pill-listening.png) |

## Download

Get the latest version from the **[Releases page](https://github.com/Shishir-ip/OmniScribe/releases/latest)**:

| File | What it is |
|---|---|
| `OmniScribeSetup-1.2.0.exe` | **Installer (recommended).** Registers OmniScribe in Settings → Apps, adds a Start Menu shortcut and an uninstaller. |
| `OmniScribe-Portable-1.2.0.exe` | **Portable.** One file, no install — run it from anywhere, even a USB stick. |

> **Requirement:** [FFmpeg](https://ffmpeg.org/download.html) must be on your PATH (one-time setup, see below). Everything else is bundled.

## Installation

### Installer version

1. Download `OmniScribeSetup-1.2.0.exe` from [Releases](https://github.com/Shishir-ip/OmniScribe/releases/latest).
2. Double-click it → Next → Install. No admin rights needed (per-user install).
3. Launch **OmniScribe** from the Start Menu. The pill appears near the bottom of your screen.
4. To uninstall: **Settings → Apps → OmniScribe → Uninstall**.

### Portable version

1. Download `OmniScribe-Portable-1.2.0.exe`.
2. Put it in any folder (e.g. `Downloads` or a USB drive) and double-click it. That's it.
3. The app runs from the tray; launching the file again while it's running simply shows the pill.
4. To remove it: exit from the tray icon and delete the file.

### FFmpeg (one-time, both versions)

OmniScribe uses FFmpeg to encode microphone audio. If you don't have it:

1. Download a Windows build from [ffmpeg.org](https://ffmpeg.org/download.html) (e.g. the "gyan.dev" release build).
2. Extract it, and add the `bin` folder to your PATH:
   **Start → "Edit the system environment variables" → Environment Variables → Path → New →** `C:\ffmpeg\bin`
3. Reopen the app. Verify with `ffmpeg -version` in a terminal.

## How to use

1. Click into any text box (Notepad, browser, chat…).
2. Press **`F8`** (or tap the mic button on the pill).
3. **Speak** — in any language. The blue bars dance with your voice.
4. Press **`F8`** again (or tap the blue stop button).
5. Your words are typed at the cursor. The pill flashes **Voice Transcribed**. Your original clipboard is restored afterwards.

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

<img src="assets/settings.png" alt="OmniScribe settings dialog for remapping the record and open-and-dictate hotkeys" width="340">

## How it works

```
Microphone → WebM/Opus (FFmpeg, same format as the ChatGPT voice button)
          → POST https://chatgpt.com/backend-api/transcribe
            (anonymous session cookies + Chrome TLS fingerprint via curl_cffi)
          → text → clipboard + Ctrl+V at your cursor → clipboard restored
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
python OmniScribe.pyw          # run directly (needs FFmpeg on PATH)
```

Build the portable EXE yourself:

```bash
pip install pyinstaller
pyinstaller --onefile --noconsole --name OmniScribe ^
  --collect-all curl_cffi --collect-all sounddevice OmniScribe.pyw
```

The Inno Setup installer script is in [`build/OmniScribe.iss`](build/OmniScribe.iss).

## Troubleshooting

| Problem | Fix |
|---|---|
| Pill says `ffmpeg failed` | Install FFmpeg and add it to PATH (see above), then restart the app. |
| `HTTP 403` / `Error` flash | The service may be rate-limiting; wait a minute and retry. |
| Nothing gets typed | Make sure a text box is focused before pressing F8. Admin apps need OmniScribe run as admin. |
| Hotkey does nothing | Another app may own that combo — pick a different one in Settings. |
| App logs | `%APPDATA%\OmniScribe\omniscribe.log` |

## Disclaimer

OmniScribe uses an **unofficial** ChatGPT endpoint. It is free today but may change, rate-limit, or stop working at any time — this is not an official OpenAI product or API. Use responsibly and respect the service's terms. Your audio is processed on OpenAI's servers; do not dictate sensitive content.

## License

[MIT](LICENSE) © Shishir-ip

---

<div align="center">

**If OmniScribe saves you time, [star the repo](https://github.com/Shishir-ip/OmniScribe) — it helps others find it.**

Keywords: voice typing · speech to text · dictation · speech recognition · voice to text Windows · free dictation software · Bangla voice typing · multilingual speech to text · Win+H alternative · push to talk typing

</div>