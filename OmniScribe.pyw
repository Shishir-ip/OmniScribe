"""OmniScribe 1.4.0 — free voice typing for Windows, any language, Win+H-style pill.

- Record hotkey (default F8) or tap the mic: speak, tap again -> types at cursor.
- Dictate hotkey (default Shift+Win+H): shows the pill AND starts listening
  immediately; press again to stop and type. One shortcut, zero clicks.
- Starts silently in the tray at Windows boot (--background): the pill only
  appears when you call it with a hotkey, the tray icon, or a manual launch.
- The pill is a NON-ACTIVATING layered overlay with TRUE per-pixel alpha
  (UpdateLayeredWindow): perfectly smooth edges, soft shadow, real glow.
  No Tk image rendering (fixes the tcl86t.dll crash of 1.2).
- Clicking the pill never steals focus from your text box.
- 60 fps visualizer with per-bar attack/decay smoothing.
- Mic button: neutral when idle, vivid blue while recording, amber while busy.
- X hides to tray; tray menu: Show / Settings / Exit. Esc cancels recording.
- Double-clicking the app again while it runs shows the pill (no silent exit).
- Zero external dependencies: audio is wrapped as WAV with the stdlib `wave`
  module (no FFmpeg install required).
- AI Refine (optional): cleans grammar/repetitions and restores words the
  transcriber wrote in the wrong language/script — without changing meaning.
  Providers: Gemini (gemini-3.5-flash-lite), Groq (openai/gpt-oss-120b),
  OpenRouter (openrouter/free), or any OpenAI-compatible endpoint
  (Ollama / LM Studio / vLLM / custom).
- Pause-split dictation: long speeches are transcribed chunk-by-chunk at
  natural pauses (keeps the API happy); chunks type live into a focused
  text box, or accumulate and land on the clipboard when none is focused.
Uses ChatGPT's public transcribe endpoint with anonymous cookies (no login).
Note: unofficial endpoint, may change or rate-limit at any time.
"""

import audioop
import ctypes
import io
import wave
import faulthandler
import json
import math
import os
import queue
import socket
import subprocess
import sys
import threading
import time
import traceback
import uuid
import webbrowser

import keyboard
import numpy as np
import pyperclip
import sounddevice as sd
import tkinter as tk
from curl_cffi import CurlMime, requests
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import pystray

SAMPLE_RATE = 48000
ENDPOINT = "https://chatgpt.com/backend-api/transcribe"
DEFAULT_HOTKEY = "f8"
DEFAULT_OPEN_HOTKEY = "shift+windows+h"
CANCEL_KEY = "esc"
IPC_PORT = 47613
APP_VERSION = "1.4.0"
REPO_URL = "https://github.com/Shishir-ip/OmniScribe"
SITE_URL = "https://shishir-ip.github.io/OmniScribe/"
DEV_URL = "https://github.com/Shishir-ip"

# ---------------- AI Refine ----------------
DEFAULT_PAUSE_SECS = 2.5      # silence gap that splits a long dictation
VOICE_THRESH = 0.015          # RMS level considered "speech"
MIN_CHUNK_SECS = 0.5          # ignore buffers shorter than this

PROVIDERS = {
    "gemini": {
        "label": "Gemini",
        "model": "gemini-3.5-flash-lite",
        "key_url": "https://aistudio.google.com/apikey",
        "key_hint": "Google AI Studio → Get API key (free tier available)",
    },
    "groq": {
        "label": "Groq",
        "model": "openai/gpt-oss-120b",
        "key_url": "https://console.groq.com/keys",
        "key_hint": "console.groq.com → API Keys (free tier available)",
    },
    "openrouter": {
        "label": "OpenRouter",
        "model": "openrouter/free",
        "key_url": "https://openrouter.ai/settings/keys",
        "key_hint": "openrouter.ai → Keys · openrouter/free routes to free models",
    },
    "custom": {
        "label": "Custom (OpenAI-compatible)",
        "model": "",
        "key_url": None,
        "key_hint": "Ollama: localhost:11434/v1 · LM Studio: localhost:1234/v1",
    },
}

REFINE_SYSTEM = (
    "You are a silent dictation post-editor. You receive raw speech-to-text "
    "output and return ONLY the cleaned text. Rules:\n"
    "1. Preserve the speaker's exact meaning, wording, tone and language. "
    "Never translate, summarize, answer, or add content.\n"
    "2. Remove stutters, filler repetitions and duplicated words "
    "(e.g. 'I I want to to go' -> 'I want to go').\n"
    "3. Fix grammar, spelling and punctuation lightly.\n"
    "4. The transcriber sometimes writes a word in the wrong language or "
    "script (e.g. a Bangla word written in Devanagari or Latin letters). "
    "Detect such words from context and rewrite them in the correct "
    "language/script the speaker intended. Keep genuinely mixed-language "
    "speech mixed.\n"
    "5. Output only the corrected text — no quotes, no explanations."
)


class Refiner:
    """Optional AI cleanup of raw transcripts. Fast, low-thinking requests.
    Returns None on any failure so the caller can fall back to raw text."""

    def __init__(self, cfg):
        self.cfg = cfg

    def enabled(self):
        if not self.cfg.get("refine"):
            return False
        p = self.cfg.get("provider", "gemini")
        if p == "custom":
            return bool(self.cfg.get("custom_url", "").strip())
        return bool((self.cfg.get("keys") or {}).get(p, "").strip())

    def refine(self, text):
        if not text or len(text.strip()) < 3:
            return text
        p = self.cfg.get("provider", "gemini")
        keys = self.cfg.get("keys") or {}
        models = self.cfg.get("models") or {}
        model = models.get(p) or PROVIDERS[p]["model"]
        key = keys.get(p, "").strip()
        try:
            if p == "gemini":
                out = self._gemini(text, model, key)
            else:
                if p == "groq":
                    url, headers = "https://api.groq.com/openai/v1/chat/completions", {}
                elif p == "openrouter":
                    url = "https://openrouter.ai/api/v1/chat/completions"
                    headers = {"HTTP-Referer": SITE_URL, "X-Title": "OmniScribe"}
                else:
                    base = self.cfg.get("custom_url", "").strip().rstrip("/")
                    if not base:
                        return None
                    url, headers = base + "/chat/completions", {}
                out = self._openai_compat(text, model, key, url, headers, p)
            out = (out or "").strip()
            if out.startswith('"') and out.endswith('"') and len(out) > 2:
                out = out[1:-1].strip()
            return out or None
        except Exception:
            return None

    def _gemini(self, text, model, key):
        # gemini-3.5-flash-lite: MINIMAL thinking = fastest; temperature is
        # not supported on this model family, so it is deliberately omitted.
        url = ("https://generativelanguage.googleapis.com/v1beta/models/%s"
               ":generateContent" % model)
        body = {
            "systemInstruction": {"parts": [{"text": REFINE_SYSTEM}]},
            "contents": [{"role": "user", "parts": [{"text": text}]}],
            "generationConfig": {
                "thinkingConfig": {"thinkingLevel": "MINIMAL"},
                "maxOutputTokens": 2048,
            },
        }
        r = requests.post(url, json=body, impersonate="chrome", timeout=25,
                          headers={"x-goog-api-key": key})
        if r.status_code != 200:
            return None
        parts = r.json()["candidates"][0]["content"]["parts"]
        return "".join(pt.get("text", "") for pt in parts)

    def _openai_compat(self, text, model, key, url, headers, provider):
        body = {
            "model": model,
            "messages": [
                {"role": "system", "content": REFINE_SYSTEM},
                {"role": "user", "content": text},
            ],
            "stream": False,
            "temperature": 0.2,
        }
        if provider == "groq":
            body["max_completion_tokens"] = 2048
            body["reasoning_effort"] = "low"   # gpt-oss: think less, answer fast
        else:
            body["max_tokens"] = 2048
        headers = dict(headers)
        headers["Content-Type"] = "application/json"
        if key:
            headers["Authorization"] = "Bearer " + key
        r = requests.post(url, json=body, impersonate="chrome", timeout=25,
                          headers=headers)
        if r.status_code != 200:
            return None
        return r.json()["choices"][0]["message"]["content"]


# ---------------- text-box focus detection (UI Automation) ----------------
_UIA = None
_UIA_TRIED = False


def has_text_focus():
    """True when the focused element is an editable text field.
    Uses Windows UI Automation (works in browsers, Notepad, editors);
    falls back to a caret/class heuristic if UIA is unavailable."""
    global _UIA, _UIA_TRIED
    try:
        if not _UIA_TRIED:
            _UIA_TRIED = True
            import comtypes
            import comtypes.client
            try:
                comtypes.CoInitialize()
            except Exception:
                pass
            comtypes.client.GetModule("UIAutomationCore.dll")
            from comtypes.gen import UIAutomationClient as U
            _UIA = comtypes.client.CreateObject(U.CUIAutomation,
                                                interface=U.IUIAutomation)
        if _UIA is not None:
            el = _UIA.GetFocusedElement()
            if el is None:
                return False
            ct = el.CurrentControlType
            if ct == 50004:                      # Edit
                return True
            # Document (rich editors) / ComboBox: editable only if a text
            # pattern is exposed. Other types (e.g. desktop icons, which are
            # renameable ListItems with ValuePattern) are NOT text boxes.
            if ct in (50030, 50003):
                for pid in (10002, 10014):       # ValuePattern / TextPattern
                    try:
                        if el.GetCurrentPattern(pid) is not None:
                            return True
                    except Exception:
                        pass
            return False
    except Exception:
        pass
    # heuristic fallback: visible caret or known edit-class focus window
    try:
        class _GUI(ctypes.Structure):
            _fields_ = [("cbSize", ctypes.c_uint), ("flags", ctypes.c_uint),
                        ("hwndActive", ctypes.c_void_p), ("hwndFocus", ctypes.c_void_p),
                        ("hwndCapture", ctypes.c_void_p), ("hwndMenuOwner", ctypes.c_void_p),
                        ("hwndMoveSize", ctypes.c_void_p), ("hwndCaret", ctypes.c_void_p),
                        ("rcCaret", ctypes.c_long * 4)]
        g = _GUI()
        g.cbSize = ctypes.sizeof(_GUI)
        if ctypes.windll.user32.GetGUIThreadInfo(0, ctypes.byref(g)):
            if g.hwndCaret:
                return True
            if g.hwndFocus:
                buf = ctypes.create_unicode_buffer(64)
                ctypes.windll.user32.GetClassNameW(g.hwndFocus, buf, 64)
                cls = buf.value.lower()
                if "edit" in cls or "richedit" in cls:
                    return True
    except Exception:
        pass
    return False

CONFIG_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "OmniScribe")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")
LOG_PATH = os.path.join(CONFIG_DIR, "omniscribe.log")
STARTUP_LNK = os.path.join(
    os.environ.get("APPDATA", ""),
    r"Microsoft\Windows\Start Menu\Programs\Startup\OmniScribe.lnk",
)

PILL_RGB = (24, 24, 29)
FG = (242, 242, 246)
DIM = (154, 154, 164)
ACCENT = (79, 140, 255)
OK = (48, 209, 88)
ERR = (255, 69, 58)
BUSY = (255, 214, 10)

W, H, S = 284, 74, 3          # logical size + supersample factor
BODY = (4, 3, W - 4, H - 7)   # capsule box
CY = 35                       # vertical center of content
MIC = (36, CY, 23)            # cx, cy, r
GEAR = (230, CY)
CLOSE = (258, CY)
NBARS = 7

_FONT_CACHE = {}

# 64-bit correctness: HWND/LPARAM values must be pointer-sized, otherwise
# e.g. SetWindowPos(hwnd, -1 /*HWND_TOPMOST*/, ...) silently fails.
_u32 = ctypes.windll.user32
_u32.SetWindowPos.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int,
                              ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_uint]
_u32.SetWindowPos.restype = ctypes.c_int
_u32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
_u32.ShowWindow.restype = ctypes.c_int
_u32.IsWindowVisible.argtypes = [ctypes.c_void_p]
_u32.IsWindowVisible.restype = ctypes.c_int
_u32.IsWindow.argtypes = [ctypes.c_void_p]
_u32.IsWindow.restype = ctypes.c_int
_u32.GetParent.argtypes = [ctypes.c_void_p]
_u32.GetParent.restype = ctypes.c_void_p
_u32.GetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int]
_u32.GetWindowLongPtrW.restype = ctypes.c_longlong
_u32.SetWindowLongPtrW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_longlong]
_u32.SetWindowLongPtrW.restype = ctypes.c_longlong
_u32.GetForegroundWindow.restype = ctypes.c_void_p
_u32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
_u32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
_u32.GetSystemMetrics.argtypes = [ctypes.c_int]
_u32.GetSystemMetrics.restype = ctypes.c_int


def font(size, bold=False):
    key = (size, bold)
    if key not in _FONT_CACHE:
        path = r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf"
        try:
            _FONT_CACHE[key] = ImageFont.truetype(path, size * S)
        except Exception:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def load_config():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        pass
    # migrate settings from the old VoiceType name, if present
    try:
        old = os.path.join(os.environ.get("APPDATA", ""), "VoiceType", "config.json")
        with open(old, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        save_config(cfg)
        return cfg
    except Exception:
        return {}


def save_config(cfg):
    os.makedirs(CONFIG_DIR, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)


def set_autostart(enable):
    if enable:
        if getattr(sys, "frozen", False):
            target, args = sys.executable, "--background"
            workdir = os.path.dirname(sys.executable)
        else:
            target = sys.executable.replace("python.exe", "pythonw.exe")
            args = '"%s" --background' % os.path.abspath(__file__)
            workdir = os.path.dirname(os.path.abspath(__file__))
        ps = (
            "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
            "$s.TargetPath='%s'; $s.Arguments='%s'; $s.WorkingDirectory='%s'; $s.Save()"
            % (STARTUP_LNK, target, args, workdir)
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        if os.path.exists(STARTUP_LNK):
            os.remove(STARTUP_LNK)  # only removes this app's own shortcut


def ensure_startup_background():
    """Older installs created the Startup shortcut without --background;
    add the flag once so boot launches stay hidden in the tray."""
    if not os.path.exists(STARTUP_LNK):
        return
    ps = (
        "$s=(New-Object -ComObject WScript.Shell).CreateShortcut('%s');"
        "if ($s.Arguments -notmatch '--background') {"
        "$s.Arguments=($s.Arguments + ' --background').Trim(); $s.Save()}"
        % STARTUP_LNK
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                       capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    except Exception:
        pass


def tray_image():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([2, 2, 62, 62], fill=ACCENT)
    d.rounded_rectangle([26, 12, 38, 34], radius=6, fill="white")
    d.arc([20, 22, 44, 44], start=0, end=180, fill="white", width=3)
    d.line([32, 44, 32, 50], fill="white", width=3)
    d.line([25, 51, 39, 51], fill="white", width=3)
    return img


# ---------------- Win32 layered window (true per-pixel alpha) ----------------

class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32)]


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


class _SIZE(ctypes.Structure):
    _fields_ = [("cx", ctypes.c_long), ("cy", ctypes.c_long)]


class _BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


class LayeredSurface:
    """Pushes RGBA PIL frames to a WS_EX_LAYERED window via UpdateLayeredWindow."""

    def __init__(self, hwnd, w, h):
        self.hwnd, self.w, self.h = hwnd, w, h
        u = ctypes.windll.user32
        g = ctypes.windll.gdi32
        u.UpdateLayeredWindow.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(_POINT),
            ctypes.POINTER(_SIZE), ctypes.c_void_p, ctypes.POINTER(_POINT),
            ctypes.c_uint32, ctypes.POINTER(_BLENDFUNCTION), ctypes.c_uint32]
        u.UpdateLayeredWindow.restype = ctypes.c_int
        u.GetDC.argtypes = [ctypes.c_void_p]
        u.GetDC.restype = ctypes.c_void_p
        g.CreateCompatibleDC.argtypes = [ctypes.c_void_p]
        g.CreateCompatibleDC.restype = ctypes.c_void_p
        g.CreateDIBSection.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint,
            ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p, ctypes.c_uint32]
        g.CreateDIBSection.restype = ctypes.c_void_p
        g.SelectObject.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        g.SelectObject.restype = ctypes.c_void_p

        self.screen_dc = u.GetDC(None)
        self.mem_dc = g.CreateCompatibleDC(self.screen_dc)
        bmi = _BITMAPINFOHEADER()
        bmi.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
        bmi.biWidth, bmi.biHeight = w, -h  # top-down
        bmi.biPlanes, bmi.biBitCount = 1, 32
        self.bits = ctypes.c_void_p()
        self.hbmp = g.CreateDIBSection(self.mem_dc, ctypes.byref(bmi), 0,
                                       ctypes.byref(self.bits), None, 0)
        if not self.hbmp or not self.bits:
            raise RuntimeError("CreateDIBSection failed")
        g.SelectObject(self.mem_dc, self.hbmp)
        self.size = _SIZE(w, h)
        self.src = _POINT(0, 0)
        self.blend = _BLENDFUNCTION(0, 0, 255, 1)  # AC_SRC_OVER, AC_SRC_ALPHA

    def update(self, rgba_img):
        a = np.asarray(rgba_img, dtype=np.uint8)
        alpha = a[..., 3:4].astype(np.uint16)
        out = np.empty_like(a)
        out[..., :3] = (a[..., :3].astype(np.uint16) * alpha // 255).astype(np.uint8)
        out[..., 3] = a[..., 3]
        bgra = out[..., [2, 1, 0, 3]].tobytes()
        ctypes.memmove(self.bits, bgra, self.w * self.h * 4)
        ok = ctypes.windll.user32.UpdateLayeredWindow(
            self.hwnd, self.screen_dc, None, ctypes.byref(self.size),
            self.mem_dc, ctypes.byref(self.src), 0, ctypes.byref(self.blend), 2)
        if not ok:
            raise RuntimeError("UpdateLayeredWindow failed: %d"
                               % ctypes.windll.kernel32.GetLastError())


class Transcriber:
    """Anonymous ChatGPT session; re-created once if a request is rejected."""

    def __init__(self):
        self.session = None

    def _new_session(self):
        s = requests.Session(impersonate="chrome")
        s.get("https://chatgpt.com/", timeout=30)
        return s

    def transcribe(self, wav_bytes):
        last_err = "unknown error"
        for _ in range(2):
            try:
                if self.session is None:
                    self.session = self._new_session()
                did = self.session.cookies.get("oai-did") or str(uuid.uuid4())
                mime = CurlMime()
                mime.addpart("file", content_type="audio/wav",
                             filename="audio.wav", data=wav_bytes)
                r = self.session.post(
                    ENDPOINT,
                    headers={
                        "oai-device-id": did,
                        "oai-language": "en-US",
                        "origin": "https://chatgpt.com",
                        "referer": "https://chatgpt.com/",
                        "accept": "*/*",
                    },
                    multipart=mime,
                    timeout=90,
                )
                if r.status_code == 200:
                    return (r.json().get("text") or "").strip()
                last_err = "HTTP %d" % r.status_code
            except Exception as e:
                last_err = str(e)[:60]
            self.session = None
        raise RuntimeError(last_err)


def encode_wav(pcm_s16_bytes):
    """Wrap raw mic PCM in a WAV container — stdlib only, no FFmpeg needed."""
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SAMPLE_RATE)
        w.writeframes(pcm_s16_bytes)
    return buf.getvalue()


def paste_text(text):
    try:
        old = pyperclip.paste()
    except Exception:
        old = ""
    pyperclip.copy(text)
    time.sleep(0.05)
    keyboard.send("ctrl+v")

    def restore():
        time.sleep(1.2)
        try:
            if pyperclip.paste() == text:
                pyperclip.copy(old)
        except Exception:
            pass

    threading.Thread(target=restore, daemon=True).start()


class App:
    def __init__(self, start_hidden=False):
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass

        self.cfg = load_config()
        self.hotkey = self.cfg.get("hotkey", DEFAULT_HOTKEY)
        self.open_hotkey = self.cfg.get("open_hotkey", DEFAULT_OPEN_HOTKEY)
        self.q = queue.Queue()
        self.state = "idle"
        self.frames = []
        self.stream = None
        self.raw_level = 0.0
        self.bar_levels = [0.0] * NBARS
        self.transcriber = Transcriber()
        self.refiner = Refiner(self.cfg)
        # pause-split dictation state
        self._audio_lock = threading.Lock()
        self._voice_seen = False
        self._last_voice = 0.0
        self._session = 0          # invalidates in-flight chunks on cancel
        self._chunk_q = queue.Queue()
        self._pending = 0          # chunks queued / being processed
        self._cache = []           # finished text with no text box to go to
        self._delivered = False
        threading.Thread(target=self._chunk_worker, daemon=True).start()
        self.hover = None
        self._drag = None
        self._status_until = 0
        self._status = ("", "")
        self.visible = True

        self.root = tk.Tk()
        self.root.title("OmniScribe")
        self.root.configure(bg="#18181d")  # never flash white behind the pill
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        sw = ctypes.windll.user32.GetSystemMetrics(0)
        sh = ctypes.windll.user32.GetSystemMetrics(1)
        self._pos = ((sw - W) // 2, sh - H - 70)
        self.root.geometry("%dx%d" % (W, H))  # size only; position via Win32
        self.root.bind("<Motion>", self._on_motion)
        self.root.bind("<Leave>", lambda e: self._set_hover(None))
        self.root.bind("<Button-1>", self._on_click)
        self.root.bind("<B1-Motion>", self._on_drag)
        self.root.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag", None))

        # Layered + non-activating + tool window: smooth alpha, no focus steal,
        # no alt-tab entry. Tk is used ONLY for events/settings, never drawing.
        self.hwnd = None
        self.surface = None
        self._apply_overlay_styles()
        self.surface = LayeredSurface(self.hwnd, W, H)
        self._build_static_layers()

        self._register_hotkeys()
        self._start_tray()
        self._start_ipc()
        threading.Thread(target=ensure_startup_background, daemon=True).start()
        # Windows rejects UpdateLayeredWindow with error 87 FOREVER if the
        # window was hidden before its first successful frame push (the
        # white-box bug). So: map off-screen, push one frame, then either
        # hide (background boot) or move on-screen (manual launch).
        u = ctypes.windll.user32
        u.SetWindowPos(self.hwnd, 0, -32000, -32000, W, H, 0x0010 | 0x0004)
        self.root.update()
        try:
            self.render(time.time())
        except Exception:
            pass
        if start_hidden:
            u.ShowWindow(self.hwnd, 0)  # SW_HIDE
            self.visible = False
        else:
            u.SetWindowPos(self.hwnd, -1, self._pos[0], self._pos[1], W, H, 0x0010)
        self.root.after(16, self.tick)

    # ---------- static pre-rendered layers ----------
    def _grad_round(self, img, box, radius, top, bottom, alpha=255):
        x0, y0, x1, y1 = [int(v * S) for v in box]
        w, h = x1 - x0, y1 - y0
        if w <= 0 or h <= 0:
            return
        t = np.linspace(0.0, 1.0, h)[:, None, None]
        grad = (np.array(top) * (1 - t) + np.array(bottom) * t).astype(np.uint8)
        grad = np.repeat(grad, w, axis=1)
        rgba = np.dstack([grad, np.full((h, w, 1), alpha, np.uint8)])
        im = Image.fromarray(rgba, "RGBA")
        mask = Image.new("L", (w, h), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1],
                                               radius=int(radius * S), fill=255)
        img.paste(im, (x0, y0), mask)

    def _build_static_layers(self):
        r = (BODY[3] - BODY[1]) / 2
        # soft drop shadow (real alpha makes this possible)
        sh = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle(
            [BODY[0] * S, (BODY[1] + 5) * S, BODY[2] * S, (BODY[3] + 5) * S],
            radius=int(r * S), fill=(0, 0, 0, 110))
        sh = sh.filter(ImageFilter.GaussianBlur(3 * S))
        # capsule body + hairline rim
        body = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        self._grad_round(body, BODY, r, (43, 43, 51), (21, 21, 26))
        ImageDraw.Draw(body).rounded_rectangle(
            [BODY[0] * S, BODY[1] * S, BODY[2] * S, BODY[3] * S],
            radius=int(r * S), outline=(255, 255, 255, 28), width=S)
        self.base = Image.alpha_composite(sh, body)
        # cached blue glow behind the mic (listening)
        glow = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
        ImageDraw.Draw(glow).ellipse([8 * S, 7 * S, 64 * S, 63 * S],
                                     fill=ACCENT + (100,))
        self.glow = glow.filter(ImageFilter.GaussianBlur(5 * S))

    # ---------- hotkeys / tray / ipc ----------
    def _register_hotkeys(self):
        keyboard.add_hotkey(self.hotkey, lambda: self.q.put("toggle"), suppress=True)
        try:
            keyboard.add_hotkey(self.open_hotkey, lambda: self.q.put("showhide"),
                                suppress=True)
        except Exception:
            pass
        keyboard.add_hotkey(CANCEL_KEY, lambda: self.q.put("cancel"))

    def _start_tray(self):
        menu = pystray.Menu(
            pystray.MenuItem("Show OmniScribe", lambda: self.q.put("show"), default=True),
            pystray.MenuItem("Settings", lambda: self.q.put("settings")),
            pystray.MenuItem("Exit", lambda: self.q.put("quit")),
        )
        self.tray = pystray.Icon("OmniScribe", tray_image(), "OmniScribe", menu)
        threading.Thread(target=self.tray.run, daemon=True).start()

    def _start_ipc(self):
        """Second app launch sends 'show' here instead of silently exiting."""
        def serve():
            try:
                srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                srv.bind(("127.0.0.1", IPC_PORT))
                srv.listen(2)
                while True:
                    conn, _ = srv.accept()
                    try:
                        conn.recv(16)
                        self.q.put("show")
                    finally:
                        conn.close()
            except Exception:
                pass
        threading.Thread(target=serve, daemon=True).start()

    def _apply_overlay_styles(self):
        """Tk recreates the wrapper HWND on withdraw/deiconify, which drops
        WS_EX_LAYERED and invalidates our handle (white-box bug). Re-resolve
        the handle and re-apply the overlay styles every time we show."""
        u = ctypes.windll.user32
        self.root.update_idletasks()
        hwnd = u.GetParent(self.root.winfo_id())
        if hwnd:
            self.hwnd = hwnd
            if self.surface is not None:
                self.surface.hwnd = hwnd
        if self.hwnd:
            ex = u.GetWindowLongPtrW(self.hwnd, -20)
            u.SetWindowLongPtrW(self.hwnd, -20,
                                ex | 0x00080000 | 0x08000000 | 0x00000080)

    def show_pill(self):
        u = ctypes.windll.user32
        # TOPMOST | NOACTIVATE | SHOWWINDOW: appear above everything without
        # stealing focus from your text box
        u.SetWindowPos(self.hwnd, -1, self._pos[0], self._pos[1], W, H,
                       0x0010 | 0x0040)
        self._apply_overlay_styles()
        self.visible = True
        try:
            self.render(time.time())  # first frame immediately, no white flash
        except Exception:
            pass  # next tick self-heals and renders

    def hide_pill(self):
        if self.state == "listening":
            self.stop_rec(cancel=True)
        ctypes.windll.user32.ShowWindow(self.hwnd, 0)  # SW_HIDE
        self.visible = False

    # ---------- mouse ----------
    def _region(self, x, y):
        if (x - MIC[0]) ** 2 + (y - MIC[1]) ** 2 <= (MIC[2] + 2) ** 2:
            return "mic"
        if (x - GEAR[0]) ** 2 + (y - GEAR[1]) ** 2 <= 15 ** 2:
            return "gear"
        if (x - CLOSE[0]) ** 2 + (y - CLOSE[1]) ** 2 <= 13 ** 2:
            return "close"
        return None

    def _set_hover(self, region):
        if region != self.hover:
            self.hover = region
            self.root.config(cursor="hand2" if region else "")

    def _on_motion(self, e):
        self._set_hover(self._region(e.x, e.y))

    def _on_click(self, e):
        r = self._region(e.x, e.y)
        if r == "mic":
            self.q.put("toggle")
        elif r == "gear":
            self.open_settings()
        elif r == "close":
            self.hide_pill()
        else:
            self._drag = (e.x_root - self._pos[0], e.y_root - self._pos[1])

    def _on_drag(self, e):
        if self._drag:
            x, y = e.x_root - self._drag[0], e.y_root - self._drag[1]
            ctypes.windll.user32.SetWindowPos(self.hwnd, 0, x, y, 0, 0,
                                              0x0010 | 0x0004 | 0x0001)
            self._pos = (x, y)

    # ---------- drawing helpers ----------
    def _mic_glyph(self, color):
        d = self.d
        d.rounded_rectangle([31 * S, 20 * S, 41 * S, 37 * S], radius=5 * S, fill=color)
        d.arc([27 * S, 28 * S, 45 * S, 46 * S], start=0, end=180,
              fill=color, width=int(2.4 * S))
        d.line([36 * S, 46 * S, 36 * S, 50 * S], fill=color, width=int(2.4 * S))
        d.line([30 * S, 50 * S, 42 * S, 50 * S], fill=color, width=int(2.4 * S))

    def _gear_icon(self, cx, cy, color):
        d = self.d
        cx, cy = cx * S, cy * S
        r = 7.0 * S
        for k in range(8):
            a = k * math.pi / 4
            tx = cx + math.cos(a) * (r + 1.1 * S)
            ty = cy + math.sin(a) * (r + 1.1 * S)
            d.ellipse([tx - 2.0 * S, ty - 2.0 * S, tx + 2.0 * S, ty + 2.0 * S],
                      fill=color)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
        d.ellipse([cx - 3.1 * S, cy - 3.1 * S, cx + 3.1 * S, cy + 3.1 * S],
                  fill=PILL_RGB)

    def _text(self, s, cx, cy, color, size=10, bold=False):
        self.d.text((cx * S, cy * S), s, font=font(size, bold), fill=color,
                  anchor="mm")

    def render(self, t):
        self.img = self.base.copy()
        listening = self.state == "listening"
        busy = self.state == "busy"

        if listening:
            self.img = Image.alpha_composite(self.img, self.glow)
        self.d = ImageDraw.Draw(self.img)

        # mic button: neutral idle / vivid blue recording / dim busy
        if listening:
            top, bot = (96, 165, 250), (37, 99, 235)
        elif self.hover == "mic":
            top, bot = (60, 60, 70), (46, 46, 54)
        else:
            top, bot = (52, 52, 61), (39, 39, 46)
        self._grad_round(self.img, (MIC[0] - MIC[2], MIC[1] - MIC[2],
                                    MIC[0] + MIC[2], MIC[1] + MIC[2]),
                         MIC[2], top, bot)
        self.d = ImageDraw.Draw(self.img)

        if listening:
            r = 26 + 1.5 * math.sin(t * 4)
            a = int(130 + 70 * math.sin(t * 4))
            self.d.ellipse([(MIC[0] - r) * S, (MIC[1] - r) * S,
                            (MIC[0] + r) * S, (MIC[1] + r) * S],
                           outline=ACCENT + (a,), width=int(1.6 * S))
            self.d.rounded_rectangle([29 * S, 28 * S, 43 * S, 42 * S],
                                     radius=3 * S, fill=(255, 255, 255))
        elif busy:
            self.d.arc([10 * S, 9 * S, 62 * S, 61 * S],
                       start=(t * 260) % 360, end=(t * 260) % 360 + 110,
                       fill=BUSY + (230,), width=int(2.4 * S))
            self._mic_glyph((200, 200, 210))
        else:
            self._mic_glyph(FG)

        # center content
        if listening:
            for i in range(NBARS):
                h = 6 + self.bar_levels[i] * 42
                x = 88 + i * 15
                self._grad_round(self.img, (x, CY - h / 2, x + 6, CY + h / 2),
                                 3, (147, 197, 253), (59, 130, 246))
        elif busy:
            dots = "." * (1 + int(t * 2) % 3)
            label = "Refining" if self.refiner.enabled() else "Transcribing"
            self._text(label + dots, 146, CY, BUSY, 10, True)
        elif self._status and t < self._status_until:
            txt, col = self._status
            self._text(txt, 146, CY, col, 10, True)
        else:
            self._text("Tap mic or press %s" % self.hotkey.upper(),
                       146, CY, DIM, 10)

        # gear + close
        self._gear_icon(GEAR[0], GEAR[1], FG if self.hover == "gear" else DIM)
        cc = ERR if self.hover == "close" else DIM
        self.d.line([(CLOSE[0] - 6) * S, (CY - 6) * S,
                     (CLOSE[0] + 6) * S, (CY + 6) * S], fill=cc,
                    width=int(2.2 * S), joint="curve")
        self.d.line([(CLOSE[0] + 6) * S, (CY - 6) * S,
                     (CLOSE[0] - 6) * S, (CY + 6) * S], fill=cc,
                    width=int(2.2 * S), joint="curve")

        small = self.img.resize((W, H), Image.LANCZOS)
        self.surface.update(small)

    # ---------- recording ----------
    def start_rec(self):
        if not self.visible:
            self.show_pill()
        # AI Refine mode: only record when a text box is actually selected
        if self.refiner.enabled() and not has_text_focus():
            self._flash("Select a text box first", BUSY, 3)
            return
        self._session += 1
        with self._audio_lock:
            self.frames = []
        self._voice_seen = False
        self._last_voice = 0.0
        self._cache = []
        self._delivered = False
        self._pending = 0
        self.raw_level = 0.0
        self.bar_levels = [0.0] * NBARS

        def cb(indata, frames, t, status):
            data = bytes(indata)
            with self._audio_lock:
                self.frames.append(data)
            try:
                lvl = audioop.rms(data, 2) / 32768.0
                self.raw_level = lvl
                if lvl > VOICE_THRESH:
                    self._last_voice = time.time()
                    self._voice_seen = True
            except Exception:
                pass

        try:
            self.stream = sd.RawInputStream(samplerate=SAMPLE_RATE, channels=1,
                                            dtype="int16", callback=cb)
            self.stream.start()
        except Exception as e:
            self._flash("Mic error: %s" % str(e)[:32], ERR, 4)
            return
        self.state = "listening"

    def _flush_chunk(self, final=False):
        """Move the current audio buffer into the processing queue."""
        with self._audio_lock:
            pcm = b"".join(self.frames)
            self.frames = []
        self._voice_seen = False
        if len(pcm) < SAMPLE_RATE * 2 * MIN_CHUNK_SECS:
            pcm = b""
        if not pcm and not final:
            return
        if not pcm and final and self._pending == 0 and not self._cache:
            self.state = "idle"
            self._flash("Too short — try again", DIM)
            return
        self._pending += 1
        self._chunk_q.put((self._session, pcm, final))

    def _chunk_worker(self):
        """Serial background pipeline: transcribe -> optional AI refine.
        One chunk at a time keeps pressure off both APIs and preserves order."""
        while True:
            sess, pcm, final = self._chunk_q.get()
            if sess != self._session:
                continue
            text, err = None, None
            if pcm:
                try:
                    text = self.transcriber.transcribe(encode_wav(pcm))
                    if text and self.refiner.enabled():
                        refined = self.refiner.refine(text)
                        if refined:
                            text = refined
                except Exception as e:
                    err = "Error: %s" % str(e)[:34]
            if final:
                self.q.put(("finalize", sess, text, err))
            elif err:
                self.q.put(("chunk_err", sess, err))
            else:
                self.q.put(("chunk", sess, text))

    def _deliver(self, text):
        """Type into the currently focused text box, or cache for clipboard."""
        if not text:
            return
        if has_text_focus():
            paste_text(text + " ")
            self._delivered = True
        else:
            self._cache.append(text)

    def stop_rec(self, cancel=False):
        try:
            self.stream.stop()
            self.stream.close()
        except Exception:
            pass
        self.stream = None
        if cancel:
            self._session += 1      # discard anything still in flight
            with self._audio_lock:
                self.frames = []
            self._cache = []
            self._pending = 0
            self.state = "idle"
            return
        self.state = "busy"
        self._flush_chunk(final=True)

    def _finalize(self, text, err):
        """Last chunk is done: deliver it, then flush any cached text."""
        if err:
            self._flash(err, ERR, 4)
        self._deliver(text)
        if self._cache:
            full = " ".join(self._cache).strip()
            self._cache = []
            try:
                pyperclip.copy(full)
                self._flash("Copied — press Ctrl+V to paste", OK, 5)
                try:
                    self.tray.notify(
                        "No text box was selected, so your full dictation "
                        "is on the clipboard. Press Ctrl+V anywhere to paste.",
                        "OmniScribe")
                except Exception:
                    pass
            except Exception:
                self._flash("Clipboard error", ERR, 4)
        elif self._delivered:
            self._flash("Voice Transcribed", OK)
        elif not err:
            self._flash("No speech detected", DIM)
        self.state = "idle"

    def _flash(self, text, color, secs=2.5):
        self._status = (text, color)
        self._status_until = time.time() + secs

    # ---------- settings ----------
    def open_settings(self):
        win = tk.Toplevel(self.root)
        win.title("OmniScribe settings")
        win.configure(bg="#1b1b20")
        win.attributes("-topmost", True)
        win.resizable(False, False)

        BG, FG2, DIM2, FIELD = "#1b1b20", "#f2f2f6", "#9a9aa4", "#2c2c33"

        def place(h):
            win.geometry("340x%d+%d+%d" % (h, max(0, self._pos[0] - 40),
                                           max(8, self._pos[1] - h - 12)))

        def fit():
            win.update_idletasks()
            sh = ctypes.windll.user32.GetSystemMetrics(1)
            place(min(win.winfo_reqheight() + 10, sh - 20))

        def entry(parent, label, hint, value, show=None):
            lbl = tk.Label(parent, text=label, fg=FG2, bg=BG,
                           font=("Segoe UI", 9, "bold"))
            lbl.pack(anchor="w", padx=16, pady=(6, 1))
            e = tk.Entry(parent, bg=FIELD, fg=FG2, insertbackground=FG2,
                         relief="flat", font=("Segoe UI", 10), show=show)
            e.insert(0, value)
            e.pack(fill="x", padx=16, ipady=2)
            hl = tk.Label(parent, text=hint, fg=DIM2, bg=BG,
                          font=("Segoe UI", 8))
            if hint:
                hl.pack(anchor="w", padx=16, pady=(1, 0))
            return e, hl, lbl

        rec, _, _ = entry(win, "Record start / stop hotkey",
                          "e.g.  f8  ·  f9  ·  ctrl+alt+space", self.hotkey)
        opn, _, _ = entry(win, "Open + dictate hotkey",
                          "shows pill & starts listening · e.g.  shift+windows+h",
                          self.open_hotkey)

        autostart = tk.BooleanVar(value=os.path.exists(STARTUP_LNK))
        tk.Checkbutton(win, text="Start with Windows", variable=autostart,
                       fg=FG2, bg=BG, selectcolor=FIELD,
                       activebackground=BG, activeforeground=FG2,
                       font=("Segoe UI", 9), relief="flat").pack(anchor="w",
                                                                  padx=12, pady=(6, 0))

        # ---------- AI Refine ----------
        tk.Frame(win, bg=FIELD, height=1).pack(fill="x", padx=16, pady=(8, 0))
        tk.Label(win, text="AI REFINE", fg="#4f8cff", bg=BG,
                 font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=16, pady=(8, 0))
        refine_var = tk.BooleanVar(value=bool(self.cfg.get("refine")))
        tk.Checkbutton(win, text="Refine my speech with AI", variable=refine_var,
                       fg=FG2, bg=BG, selectcolor=FIELD,
                       activebackground=BG, activeforeground=FG2,
                       font=("Segoe UI", 9, "bold"), relief="flat").pack(
                           anchor="w", padx=12, pady=(2, 0))
        tk.Label(win, text="Fixes grammar & repetitions, restores words written\n"
                           "in the wrong language — keeps your exact meaning.",
                 fg=DIM2, bg=BG, font=("Segoe UI", 8), justify="left").pack(
                     anchor="w", padx=16)

        # drafts so switching providers doesn't lose typed keys/models
        keys = dict(self.cfg.get("keys") or {})
        models = dict(self.cfg.get("models") or {})
        prov0 = self.cfg.get("provider", "gemini")
        if prov0 not in PROVIDERS:
            prov0 = "gemini"
        prov_var = tk.StringVar(value=PROVIDERS[prov0]["label"])
        label_to_key = {v["label"]: k for k, v in PROVIDERS.items()}

        prow = tk.Frame(win, bg=BG)
        prow.pack(fill="x", padx=16, pady=(6, 0))
        tk.Label(prow, text="Provider", fg=FG2, bg=BG,
                 font=("Segoe UI", 9, "bold")).pack(side="left")
        om = tk.OptionMenu(prow, prov_var, *[v["label"] for v in PROVIDERS.values()])
        om.config(bg=FIELD, fg=FG2, activebackground="#3a3a44", activeforeground=FG2,
                  relief="flat", font=("Segoe UI", 9), highlightthickness=0,
                  cursor="hand2", width=22)
        om["menu"].config(bg=FIELD, fg=FG2, activebackground="#4f8cff",
                          activeforeground="#ffffff", relief="flat",
                          font=("Segoe UI", 9))
        om.pack(side="right")

        key_e, key_hint, _ = entry(win, "API key", PROVIDERS[prov0]["key_hint"],
                                   keys.get(prov0, ""), show="•")
        model_e, _, _ = entry(win, "Model", "",
                              models.get(prov0) or PROVIDERS[prov0]["model"])
        url_frame = tk.Frame(win, bg=BG)
        url_e, _, _ = entry(url_frame, "Base URL",
                            "any /v1 endpoint · Ollama, LM Studio, vLLM…",
                            self.cfg.get("custom_url", ""))
        pause_e, _, pause_lbl = entry(win, "Pause split (seconds)",
                                      "long speech is transcribed chunk-by-chunk at pauses",
                                      str(self.cfg.get("pause_secs", DEFAULT_PAUSE_SECS)))

        links_row = tk.Frame(win, bg=BG)
        links_row.pack(anchor="w", padx=16, pady=(4, 0))
        key_link = tk.Label(links_row, text="Get API key ↗", fg="#4f8cff", bg=BG,
                            font=("Segoe UI", 8, "underline"), cursor="hand2")
        key_link.pack(side="left")
        tk.Label(links_row, text="   ·   ", fg="#5a5a64", bg=BG,
                 font=("Segoe UI", 8)).pack(side="left")
        guide = tk.Label(links_row, text="Setup guide ↗", fg="#4f8cff", bg=BG,
                         font=("Segoe UI", 8, "underline"), cursor="hand2")
        guide.pack(side="left")
        guide.bind("<Button-1>",
                   lambda e: webbrowser.open(REPO_URL + "#ai-refine-setup"))

        def cur_key():
            return label_to_key[prov_var.get()]

        def stash():
            k = cur_key()
            keys[k] = key_e.get().strip()
            models[k] = model_e.get().strip()

        def refresh(*_):
            k = cur_key()
            info = PROVIDERS[k]
            key_hint.config(text=info["key_hint"])
            if info["key_url"]:
                key_link.pack(side="left", before=guide.master.winfo_children()[1])
                key_link.bind("<Button-1>",
                              lambda e, u=info["key_url"]: webbrowser.open(u))
            else:
                key_link.pack_forget()
            key_e.delete(0, "end")
            key_e.insert(0, keys.get(k, ""))
            model_e.delete(0, "end")
            model_e.insert(0, models.get(k) or info["model"])
            if k == "custom":
                url_frame.pack(fill="x", before=pause_lbl)
            else:
                url_frame.pack_forget()
            fit()

        prov_var.trace_add("write", lambda *_: (stash(), refresh()))
        refresh()

        err = tk.Label(win, text="", fg="#ff453a", bg=BG, font=("Segoe UI", 8))
        err.pack(anchor="w", padx=16)

        def apply():
            new_rec = rec.get().strip().lower()
            new_opn = opn.get().strip().lower()
            # only re-register hotkeys that actually changed; re-adding and
            # then removing the same combo would kill the live hotkey
            added = []
            try:
                if new_rec != self.hotkey:
                    added.append(keyboard.add_hotkey(
                        new_rec, lambda: self.q.put("toggle"), suppress=True))
                if new_opn != self.open_hotkey:
                    added.append(keyboard.add_hotkey(
                        new_opn, lambda: self.q.put("showhide"), suppress=True))
            except Exception:
                for h in added:
                    try:
                        keyboard.remove_hotkey(h)
                    except Exception:
                        pass
                err.config(text="Invalid hotkey syntax")
                return
            for old, new in ((self.hotkey, new_rec), (self.open_hotkey, new_opn)):
                if old != new:
                    try:
                        keyboard.remove_hotkey(old)
                    except Exception:
                        pass
            self.hotkey, self.open_hotkey = new_rec, new_opn
            self.cfg["hotkey"], self.cfg["open_hotkey"] = new_rec, new_opn
            # AI Refine settings
            stash()
            prov = cur_key()
            if refine_var.get():
                if prov == "custom":
                    if not url_e.get().strip():
                        err.config(text="Custom provider needs a Base URL")
                        return
                elif not keys.get(prov, "").strip():
                    err.config(text="Enter an API key for %s (or turn refine off)"
                               % PROVIDERS[prov]["label"])
                    return
            try:
                pause = min(10.0, max(1.0, float(pause_e.get().strip())))
            except Exception:
                pause = DEFAULT_PAUSE_SECS
            self.cfg["refine"] = bool(refine_var.get())
            self.cfg["provider"] = prov
            self.cfg["keys"] = keys
            self.cfg["models"] = models
            self.cfg["custom_url"] = url_e.get().strip()
            self.cfg["pause_secs"] = pause
            save_config(self.cfg)
            try:
                set_autostart(autostart.get())
            except Exception:
                pass
            win.destroy()

        tk.Button(win, text="Save", command=apply, bg="#4f8cff", fg="#ffffff",
                  relief="flat", font=("Segoe UI", 10, "bold"),
                  activebackground="#4f8cff", activeforeground="#ffffff",
                  cursor="hand2").pack(fill="x", padx=16, pady=(4, 8), ipady=3)

        # ---------- about / credits ----------
        tk.Frame(win, bg="#2c2c33", height=1).pack(fill="x", padx=16)
        tk.Label(win, text="OmniScribe v%s" % APP_VERSION, fg="#f2f2f6",
                 bg="#1b1b20", font=("Segoe UI", 9, "bold")).pack(
                     anchor="w", padx=16, pady=(8, 0))
        tk.Label(win, text="Free voice typing for Windows · any language",
                 fg="#9a9aa4", bg="#1b1b20", font=("Segoe UI", 8)).pack(
                     anchor="w", padx=16)
        tk.Label(win, text="Developed by Shishir", fg="#c9c9d2", bg="#1b1b20",
                 font=("Segoe UI", 8)).pack(anchor="w", padx=16, pady=(2, 2))

        links = tk.Frame(win, bg="#1b1b20")
        links.pack(anchor="w", padx=16, pady=(0, 12))

        def link(parent, text, url):
            lb = tk.Label(parent, text=text, fg="#4f8cff", bg="#1b1b20",
                          font=("Segoe UI", 8, "underline"), cursor="hand2")
            lb.pack(side="left")
            lb.bind("<Button-1>", lambda e: webbrowser.open(url))
            return lb

        link(links, "GitHub project", REPO_URL)
        tk.Label(links, text="  ·  ", fg="#5a5a64", bg="#1b1b20",
                 font=("Segoe UI", 8)).pack(side="left")
        link(links, "Website", SITE_URL)
        tk.Label(links, text="  ·  ", fg="#5a5a64", bg="#1b1b20",
                 font=("Segoe UI", 8)).pack(side="left")
        link(links, "Developer", DEV_URL)

        fit()
        win.grab_set()
        rec.focus_set()
        win.update_idletasks()
        self._force_foreground(ctypes.windll.user32.GetParent(win.winfo_id()))

    def _force_foreground(self, hwnd):
        u = ctypes.windll.user32
        fg = u.GetForegroundWindow()
        tid = u.GetWindowThreadProcessId(fg, None)
        our = ctypes.windll.kernel32.GetCurrentThreadId()
        u.AttachThreadInput(our, tid, True)
        u.ShowWindow(hwnd, 9)
        u.SetForegroundWindow(hwnd)
        u.AttachThreadInput(our, tid, False)

    # ---------- main loop ----------
    def tick(self):
        try:
            try:
                while True:
                    ev = self.q.get_nowait()
                    if ev == "toggle":
                        if self.state == "idle":
                            self.start_rec()
                        elif self.state == "listening":
                            self.stop_rec()
                    elif ev == "cancel":
                        if self.state in ("listening", "busy"):
                            self.stop_rec(cancel=True)
                            self._flash("Cancelled", DIM)
                    elif ev == "showhide":
                        # one-key dictation: show pill + start listening;
                        # press again while listening -> stop and type
                        if self.state == "idle":
                            self.start_rec()
                        elif self.state == "listening":
                            self.stop_rec()
                    elif ev == "show":
                        self.show_pill()
                    elif ev == "settings":
                        self.show_pill()
                        self.open_settings()
                    elif ev == "quit":
                        self.quit()
                        return
                    elif isinstance(ev, tuple) and ev[0] == "chunk":
                        _, sess, text = ev
                        if sess == self._session:
                            self._pending = max(0, self._pending - 1)
                            self._deliver(text)
                    elif isinstance(ev, tuple) and ev[0] == "chunk_err":
                        _, sess, err = ev
                        if sess == self._session:
                            self._pending = max(0, self._pending - 1)
                            self._flash(err, ERR, 4)
                    elif isinstance(ev, tuple) and ev[0] == "finalize":
                        _, sess, text, err = ev
                        if sess == self._session:
                            self._pending = max(0, self._pending - 1)
                            self._finalize(text, err)
            except queue.Empty:
                pass

            t = time.time()
            if self.state == "listening":
                # pause-split: after a natural silence gap, ship the chunk
                # and keep recording (prevents oversized API requests)
                try:
                    pause = float(self.cfg.get("pause_secs", DEFAULT_PAUSE_SECS))
                except Exception:
                    pause = DEFAULT_PAUSE_SECS
                if (self._voice_seen and self._last_voice
                        and t - self._last_voice > pause):
                    self._flush_chunk(final=False)
                inst = min(1.0, self.raw_level * 14.0)
                for i in range(NBARS):
                    wave = 0.55 + 0.45 * math.sin(t * 7 + i * 0.9) ** 2
                    target = inst * wave
                    lvl = self.bar_levels[i]
                    if target > lvl:
                        self.bar_levels[i] = lvl + (target - lvl) * 0.55  # fast attack
                    else:
                        self.bar_levels[i] = lvl + (target - lvl) * 0.14  # smooth decay
            if self.visible:
                try:
                    self.render(t)
                except Exception:
                    # wrapper HWND/styles can go stale after hide/show or DPI
                    # changes: re-apply and retry once before giving up
                    self._apply_overlay_styles()
                    self.render(t)
        except Exception:
            with open(LOG_PATH, "a", encoding="utf-8") as f:
                traceback.print_exc(file=f)
        self.root.after(16, self.tick)

    def quit(self):
        try:
            keyboard.unhook_all_hotkeys()
        except Exception:
            pass
        try:
            self.tray.stop()
        except Exception:
            pass
        self.root.destroy()

    def run(self):
        self.root.mainloop()


def _signal_existing():
    try:
        s = socket.create_connection(("127.0.0.1", IPC_PORT), timeout=0.5)
        s.sendall(b"show")
        s.close()
        return True
    except OSError:
        return False


if __name__ == "__main__":
    os.makedirs(CONFIG_DIR, exist_ok=True)
    _logf = open(LOG_PATH, "a", buffering=1, encoding="utf-8")
    faulthandler.enable(file=_logf)
    sys.excepthook = lambda t, v, tb: traceback.print_exception(t, v, tb, file=_logf)

    _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "OmniScribe_SingleInstance")
    if ctypes.windll.kernel32.GetLastError() == 183:
        _signal_existing()  # bring the running pill up instead of doing nothing
        sys.exit(0)
    App(start_hidden="--background" in sys.argv).run()