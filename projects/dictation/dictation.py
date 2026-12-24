"""
הכתבה - Alt+S מתחיל להקשיב, הטקסט מועתק ומודבק איפה שהסמן.
Runs invisibly in the background (no tray icon, no taskbar button).
Hebrew Whisper model (ivrit-ai) on the GPU. Stop it with stop_dictation.ps1.
"""
import ctypes
import ctypes.wintypes as wt
import logging
import math
import os
import re
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- settings
HOTKEY_MOD = 0x0001          # Alt
HOTKEY_VK = 0x53             # S
SILENCE_STOP_SEC = 2.0       # stop by itself after this much quiet
NO_SPEECH_GIVE_UP_SEC = 10.0 # nothing said at all -> close
MAX_RECORD_SEC = 300
AUTO_PASTE = True
HIDE_AFTER_SEC = 3.5
MODEL_NAME = "ivrit-ai/whisper-large-v3-turbo-ct2"
SAMPLE_RATE = 16000

logging.basicConfig(
    filename=os.path.join(HERE, "dictation.log"),
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    encoding="utf-8",
)
log = logging.getLogger("dictation")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
# model already downloaded -> don't go online at startup (faster, works offline)
if os.path.isdir(os.path.join(os.path.expanduser("~"), ".cache", "huggingface", "hub",
                              "models--" + MODEL_NAME.replace("/", "--"), "snapshots")):
    os.environ.setdefault("HF_HUB_OFFLINE", "1")

# GPU libraries installed through pip (cuBLAS, cuDNN)
_nv = os.path.join(sys.prefix, "Lib", "site-packages", "nvidia")
for _sub in ("cublas", "cudnn"):
    _d = os.path.join(_nv, _sub, "bin")
    if os.path.isdir(_d):
        os.add_dll_directory(_d)
        os.environ["PATH"] = _d + os.pathsep + os.environ.get("PATH", "")

import numpy as np
import sounddevice as sd
from PySide6.QtCore import (QEasingCurve, QObject, QPoint, QPropertyAnimation,
                            QRectF, Qt, QTimer, Signal)
from PySide6.QtGui import (QAction, QColor, QFont, QGuiApplication, QIcon,
                           QLinearGradient, QPainter, QPainterPath, QPen,
                           QPixmap, QTextOption)
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon, QWidget

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

# ================================================================ text cleanup
_FILLERS = re.compile(
    r"^(א+מ+|א+מ+ם|א+ה+|ה+מ{2,}|מ{2,}|א+|ee+|uh+|um+|umm+|hmm+|hm+|erm+|ah+|eh+|mm+)$",
    re.IGNORECASE,
)
_PUNCT = ".,!?;:…\"'״׳()-–—"


def _core(word: str) -> str:
    return word.strip(_PUNCT).lower()


def clean_text(text: str) -> str:
    words = text.split()
    # 1. drop filler sounds (אממ, אה, uh, um...)
    kept = []
    for w in words:
        if _FILLERS.match(_core(w) or "x"):
            # keep punctuation that was glued to the filler (e.g. "אה.")
            tail = w[len(w.rstrip(_PUNCT)):]
            if tail and kept and not kept[-1][-1:] in _PUNCT:
                kept[-1] += tail.strip(",")
            continue
        kept.append(w)
    words = kept
    # 2. remove stutters: same word or same 2-3 word phrase said twice in a row
    changed = True
    while changed:
        changed = False
        for n in (3, 2, 1):
            i = 0
            out = []
            while i < len(words):
                a = [_core(w) for w in words[i:i + n]]
                b = [_core(w) for w in words[i + n:i + 2 * n]]
                # numbers are never treated as stutters ("22 22" in a phone number)
                if len(b) == n and a == b and all(a) and not any(x.isdigit() for x in a):
                    # keep the second copy (it carries the right punctuation)
                    i += n
                    changed = True
                    continue
                out.append(words[i])
                i += 1
            words = out
    s = " ".join(words)
    s = re.sub(r"\s+([,.!?;:…])", r"\1", s)
    s = re.sub(r"([,;:])\1+", r"\1", s)
    s = re.sub(r"^[,.;:\s]+", "", s)
    s = re.sub(r",\s*([.!?])", r"\1", s)
    return s.strip()


_HALLUCINATIONS = {"תודה רבה.", "תודה.", "תודה רבה", "תודה", "כתוביות", "שלום.",
                   "thank you.", "thanks for watching!", "you"}

# ================================================================ win32 helpers
INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("pad", ctypes.c_byte * 32)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _INPUTUNION)]


def _key(vk, up=False):
    i = INPUT()
    i.type = INPUT_KEYBOARD
    i.u.ki = KEYBDINPUT(vk, 0, KEYEVENTF_KEYUP if up else 0, 0, 0)
    return i


def send_ctrl_v():
    seq = [_key(0x11), _key(0x56), _key(0x56, True), _key(0x11, True)]
    arr = (INPUT * len(seq))(*seq)
    user32.SendInput(len(seq), arr, ctypes.sizeof(INPUT))


def modifiers_down() -> bool:
    for vk in (0x10, 0x11, 0x12, 0x5B, 0x5C):  # shift ctrl alt lwin rwin
        if user32.GetAsyncKeyState(vk) & 0x8000:
            return True
    return False


GWL_EXSTYLE = -20
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_TOPMOST = 0x00000008

class _FakeStream:
    """Plays a 16 kHz-resampled WAV into the engine in real time (testing only)."""

    def __init__(self, path, callback):
        import wave
        with wave.open(path) as w:
            sr, ch = w.getframerate(), w.getnchannels()
            a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
        if ch > 1:
            a = a.reshape(-1, ch).mean(1)
        if sr != SAMPLE_RATE:
            x = np.linspace(0, len(a), int(len(a) * SAMPLE_RATE / sr), endpoint=False)
            a = np.interp(x, np.arange(len(a)), a).astype(np.float32)
        lead = np.random.randn(int(SAMPLE_RATE * 0.6)).astype(np.float32) * 0.001
        tail = np.random.randn(int(SAMPLE_RATE * 6)).astype(np.float32) * 0.001
        self.audio = np.concatenate([lead, a * 3, tail])
        self.cb = callback
        self.running = False

    def start(self):
        self.running = True

        def run():
            for i in range(0, len(self.audio) - 800, 800):
                if not self.running:
                    return
                self.cb(self.audio[i:i + 800].reshape(-1, 1), 800, None, None)
                time.sleep(0.05)
        threading.Thread(target=run, daemon=True).start()

    def stop(self):
        self.running = False

    def close(self):
        pass


# ================================================================ engine
class Engine(QObject):
    level = Signal(float)          # mic loudness 0..1
    partial = Signal(str)          # live text while talking
    state = Signal(str)            # listening / working / done / empty / error
    final = Signal(str)
    model_ready = Signal(bool)

    def __init__(self):
        super().__init__()
        self.model = None
        self.gpu_lock = threading.Lock()
        self._stop_lock = threading.Lock()
        self.recording = False
        self.chunks = []
        self.stream = None
        self.session = 0
        self._model_ok = threading.Event()

    # ---------- model
    def load_model(self):
        def run():
            from faster_whisper import WhisperModel
            t = time.time()
            try:
                self.model = WhisperModel(MODEL_NAME, device="cuda", compute_type="float16")
                dev = "cuda"
            except Exception as e:  # no GPU -> CPU fallback
                log.warning("GPU failed (%s), using CPU", e)
                try:
                    self.model = WhisperModel(MODEL_NAME, device="cpu", compute_type="int8")
                    dev = "cpu"
                except Exception:
                    # no model at all: don't leave dictations waiting forever,
                    # let them fail with an error message instead
                    log.exception("model failed to load")
                    self._model_ok.set()
                    return
            # warm up so the first real dictation is fast
            self._transcribe(np.zeros(SAMPLE_RATE, np.float32), fast=True)
            log.info("model loaded on %s in %.1fs", dev, time.time() - t)
            self._model_ok.set()
            self.model_ready.emit(True)
        threading.Thread(target=run, daemon=True).start()

    def _transcribe(self, audio, fast=False):
        with self.gpu_lock:
            segs, _ = self.model.transcribe(
                audio,
                language="he",
                beam_size=1 if fast else 5,
                vad_filter=not fast,
                vad_parameters={"min_silence_duration_ms": 700},
                condition_on_previous_text=False,
                without_timestamps=True,
            )
            return " ".join(s.text.strip() for s in segs).strip()

    # ---------- recording
    def start(self):
        if self.recording:
            return
        self.session += 1
        sid = self.session
        self.chunks = []
        self.recording = True
        self.stop_reason = None
        try:
            test_wav = os.environ.get("DICTATION_TEST_WAV")
            if test_wav:  # silent self-test: feed a file instead of the mic
                self.stream = _FakeStream(test_wav, self._on_audio)
            else:
                self.stream = sd.InputStream(samplerate=SAMPLE_RATE, channels=1,
                                             dtype="float32", blocksize=800,
                                             callback=self._on_audio)
            self.stream.start()
        except Exception as e:
            log.exception("mic failed")
            self.recording = False
            self.state.emit("error:לא מצאתי מיקרופון")
            return
        self.state.emit("listening")
        threading.Thread(target=self._watch, args=(sid,), daemon=True).start()
        threading.Thread(target=self._live, args=(sid,), daemon=True).start()

    def _on_audio(self, indata, frames, t, status):
        if self.recording:
            self.chunks.append(indata[:, 0].copy())

    def _audio(self):
        if not self.chunks:
            return np.zeros(0, np.float32)
        return np.concatenate(self.chunks)

    def _watch(self, sid):
        """Mic level for the wave + auto stop when quiet."""
        start = time.time()
        noise = None
        speech_seen = False
        voiced_time = 0.0
        last_voice = time.time()
        smooth = 0.0
        while self.recording and self.session == sid:
            time.sleep(0.05)
            if not self.chunks:
                continue
            block = self.chunks[-1]
            rms = float(np.sqrt(np.mean(block ** 2)) + 1e-9)
            el = time.time() - start
            # background-noise level: follows quiet moments fast, loud ones very slowly
            if noise is None:
                noise = rms
            elif rms < noise:
                noise = noise * 0.7 + rms * 0.3
            else:
                noise *= 1.003
            thresh = max(0.012, noise * 3.0)
            # ignore the first moment (the key click), and count it as speech
            # only after about a quarter second of real voice
            voiced = rms > thresh and el > 0.35
            if voiced:
                last_voice = time.time()
                voiced_time += 0.05
                if voiced_time >= 0.25:
                    speech_seen = True
            lvl = min(1.0, max(0.0, (math.log10(rms) + 3.2) / 2.4))
            smooth = smooth * 0.55 + lvl * 0.45
            self.level.emit(smooth)
            if speech_seen and time.time() - last_voice > SILENCE_STOP_SEC:
                self.stop("silence")
            elif not speech_seen and el > NO_SPEECH_GIVE_UP_SEC:
                self.stop("nothing")
            elif el > MAX_RECORD_SEC:
                self.stop("max")

    def _live(self, sid):
        """Show text while the user is still talking."""
        self._model_ok.wait()
        last_len = 0
        while self.recording and self.session == sid:
            time.sleep(0.25)
            audio = self._audio()
            if len(audio) < SAMPLE_RATE * 0.8 or len(audio) - last_len < SAMPLE_RATE * 0.5:
                continue
            last_len = len(audio)
            tail = audio[-SAMPLE_RATE * 28:]
            try:
                txt = self._transcribe(tail, fast=True)
            except Exception:
                log.exception("live failed")
                continue
            if self.recording and self.session == sid and txt and txt.strip().lower() not in _HALLUCINATIONS:
                self.partial.emit(clean_text(txt))

    def stop(self, reason="button"):
        # called from the GUI thread (button / hotkey) and the watch thread (silence):
        # the lock makes sure only one of them finishes the recording (no double paste)
        with self._stop_lock:
            if not self.recording:
                return
            self.recording = False
        sid = self.session
        try:
            self.stream.stop()
            self.stream.close()
        except Exception:
            pass
        log.info("stop: %s", reason)
        audio = self._audio()
        if reason == "nothing" or len(audio) < SAMPLE_RATE * 0.3:
            self.state.emit("empty")
            return
        self.state.emit("working")
        threading.Thread(target=self._finish, args=(audio, sid), daemon=True).start()

    def cancel(self):
        with self._stop_lock:
            self.session += 1
            was_recording = self.recording
            self.recording = False
        if was_recording:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass

    def _finish(self, audio, sid):
        self._model_ok.wait()
        t = time.time()
        try:
            txt = self._transcribe(audio)
        except Exception:
            log.exception("final failed")
            self.state.emit("error:משהו השתבש בזיהוי")
            return
        if self.session != sid:
            return
        log.info("final %.2fs audio=%.1fs: %s", time.time() - t, len(audio) / SAMPLE_RATE, txt)
        txt = "" if txt.strip().lower() in _HALLUCINATIONS and len(audio) < SAMPLE_RATE * 4 else txt
        txt = clean_text(txt)
        if not txt:
            self.state.emit("empty")
            return
        self.final.emit(txt)


# ================================================================ overlay window
class Overlay(QWidget):
    W, H = 380, 64

    def __init__(self, engine: Engine):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
                         | Qt.Tool | Qt.WindowDoesNotAcceptFocus)
        self.engine = engine
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.setFixedSize(self.W, self.H)
        self.setMouseTracking(True)
        self.text = ""
        self.mode = "idle"
        self.status = ""
        self.level = 0.0
        self.shown_level = 0.0
        self.phase = 0.0
        self.target_hwnd = None
        self.hover = None
        self.hide_timer = QTimer(self, singleShot=True, timeout=self.fade_out)
        self.anim_timer = QTimer(self, interval=16, timeout=self._tick)
        self.fade = QPropertyAnimation(self, b"windowOpacity", self)
        self.slide = QPropertyAnimation(self, b"pos", self)
        self.fade.finished.connect(self._fade_done)
        self.font_text = QFont("Segoe UI", 11)
        self.font_done = QFont("Segoe UI", 10)
        self.winId()          # create the native window now, so it never takes focus
        self._no_activate()
        engine.level.connect(self._on_level)
        engine.partial.connect(self._on_partial)
        engine.state.connect(self._on_state)
        engine.final.connect(self._on_final)

    # ---------- show / hide
    def _home(self):
        scr = QGuiApplication.screenAt(self._cursor()) or QGuiApplication.primaryScreen()
        g = scr.availableGeometry()
        return QPoint(g.x() + (g.width() - self.W) // 2, g.y() + 14)

    @staticmethod
    def _cursor():
        from PySide6.QtGui import QCursor
        return QCursor.pos()

    def pop_in(self):
        self.hide_timer.stop()
        home = self._home()
        if not self.isVisible():
            self.setWindowOpacity(0.0)
            self.move(home - QPoint(0, 24))
            self.show()
            self._no_activate()
            self.fade.stop()
            self.fade.setDuration(180)
            self.fade.setStartValue(0.0)
            self.fade.setEndValue(1.0)
            self.fade.start()
            self.slide.stop()
            self.slide.setDuration(260)
            self.slide.setEasingCurve(QEasingCurve.OutCubic)
            self.slide.setStartValue(home - QPoint(0, 24))
            self.slide.setEndValue(home)
            self.slide.start()
        else:
            self.fade.stop()
            self.setWindowOpacity(1.0)
        self.anim_timer.start()

    def fade_out(self):
        if self.underMouse():
            self.hide_timer.start(1200)
            return
        self.fade.stop()
        self.fade.setDuration(260)
        self.fade.setStartValue(self.windowOpacity())
        self.fade.setEndValue(0.0)
        self.fade.start()

    def _fade_done(self):
        if self.windowOpacity() < 0.05:
            self.hide()
            self.anim_timer.stop()
            self.mode = "idle"

    def _no_activate(self):
        hwnd = int(self.winId())
        ex = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
        user32.SetWindowLongW(hwnd, GWL_EXSTYLE, ex | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW | WS_EX_TOPMOST)

    # ---------- engine events
    def toggle(self):
        if self.engine.recording:
            self.engine.stop("hotkey")
            return
        if self.mode == "working":
            return
        self.target_hwnd = user32.GetForegroundWindow()
        self.text = ""
        self.level = 0.0
        self.status = "מקשיב…" if self.engine.model else "מקשיב… (המודל עוד נטען)"
        self.mode = "listening"
        self.pop_in()
        self.engine.start()

    def _on_level(self, v):
        self.level = v

    def _on_partial(self, t):
        if self.mode == "listening":
            self.text = t

    def _on_state(self, s):
        if s == "listening":
            self.mode = "listening"
        elif s == "working":
            self.mode = "working"
            self.status = "כותב…"
        elif s == "empty":
            self.mode = "done"
            self.status = "לא שמעתי כלום"
            self.text = ""
            self.hide_timer.start(1600)
        elif s.startswith("error:"):
            self.mode = "done"
            self.status = s[6:]
            self.hide_timer.start(3000)
        self.update()

    def _on_final(self, txt):
        self.text = txt
        self.mode = "done"
        QGuiApplication.clipboard().setText(txt)
        self.status = "הועתק ✓"
        self.update()
        if AUTO_PASTE:
            self._paste_when_ready(0)
        self.hide_timer.start(int(HIDE_AFTER_SEC * 1000))

    def _paste_when_ready(self, tries):
        # wait until the user let go of Alt etc., otherwise it becomes Alt+Ctrl+V
        if modifiers_down() and tries < 30:
            QTimer.singleShot(50, lambda: self._paste_when_ready(tries + 1))
            return
        fg = user32.GetForegroundWindow()
        me = int(self.winId())
        tgt = self.target_hwnd
        if tgt and tgt != me and user32.IsWindow(tgt) and fg != tgt and fg in (0, me):
            # our pop-up took the focus somehow: hand it back to where the user was typing
            user32.SetForegroundWindow(tgt)
            time.sleep(0.05)
            fg = user32.GetForegroundWindow()
        log.info("paste check: target=%s foreground=%s", tgt, fg)
        if fg and fg == tgt and fg != me:
            send_ctrl_v()
            self.status = "הועתק והודבק ✓"
            log.info("pasted")
        self.update()

    # ---------- mouse
    def _btn_rect(self):
        return QRectF(self.W - 44, (self.H - 28) / 2, 28, 28)

    def mouseMoveEvent(self, e):
        h = "btn" if self._btn_rect().contains(e.position()) else None
        if h != self.hover:
            self.hover = h
            self.setCursor(Qt.PointingHandCursor if h else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, e):
        self.hover = None
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.RightButton:  # right click = cancel and close
            self.engine.cancel()
            self.mode = "done"
            self.fade_out()
            return
        if self._btn_rect().contains(e.position()) and self.engine.recording:
            self.engine.stop("button")
        elif self.mode == "done" and self.text:  # click = copy again
            QGuiApplication.clipboard().setText(self.text)
            self.status = "הועתק שוב ✓"
            self.hide_timer.start(int(HIDE_AFTER_SEC * 1000))
        self.update()

    # ---------- drawing
    def _tick(self):
        target = self.level if self.mode == "listening" else (0.12 if self.mode == "working" else 0.0)
        self.shown_level += (target - self.shown_level) * 0.25
        self.phase += 0.16 if self.mode != "working" else 0.28
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(4, 4, self.W - 8, self.H - 8)
        rad = r.height() / 2.6

        for i in range(4, 0, -1):  # soft shadow
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(0, 0, 0, 12))
            p.drawRoundedRect(r.adjusted(-i * 0.6, -i * 0.3, i * 0.6, i), rad + i, rad + i)
        p.setBrush(QColor(22, 22, 28, 242))
        p.setPen(QPen(QColor(255, 255, 255, 24), 1))
        p.drawRoundedRect(r, rad, rad)

        done = self.mode == "done"
        b = self._btn_rect()
        left, right = r.left() + 16, b.left() - 10
        opt = QTextOption(Qt.AlignRight | Qt.AlignAbsolute | Qt.AlignVCenter)
        opt.setTextDirection(Qt.RightToLeft)
        opt.setWrapMode(QTextOption.WordWrap)

        if self.text:
            p.setPen(QColor(245, 246, 250))
            shown = self.text
        else:
            p.setPen(QColor(140, 142, 158))
            shown = {"listening": "דבר עכשיו…", "working": "כותב…"}.get(self.mode, self.status)

        if done:
            p.setFont(self.font_done)
            rect = QRectF(left, r.top() + 6, right - left, r.height() - 12)
        else:
            p.setFont(self.font_text)
            rect = QRectF(left, r.top() + 7, right - left, 22)
        p.drawText(rect, self._fit(p, shown, rect), opt)

        if not done:
            self._draw_wave(p, QRectF(left, r.top() + 31, right - left, 20))

        # right side: stop button / state icon
        c = b.center()
        p.setPen(Qt.NoPen)
        if self.engine.recording:
            pulse = 0.5 + 0.5 * math.sin(self.phase * 0.5)
            p.setBrush(QColor(255, 82, 82, int(40 + 50 * pulse)))
            p.drawEllipse(b.adjusted(-3, -3, 3, 3))
            p.setBrush(QColor(255, 82, 82, 255 if self.hover == "btn" else 225))
            p.drawEllipse(b)
            p.setBrush(QColor(255, 255, 255))
            p.drawRoundedRect(QRectF(c.x() - 5, c.y() - 5, 10, 10), 2, 2)
        elif self.mode == "working":
            p.setPen(QPen(QColor(120, 200, 255), 2.4, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawArc(b.adjusted(5, 5, -5, -5), int(-self.phase * 900) % 5760, 100 * 16)
        elif done and self.text:
            p.setBrush(QColor(90, 220, 140, 40))
            p.drawEllipse(b)
            p.setPen(QPen(QColor(90, 220, 140), 2.2, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            path = QPainterPath()
            path.moveTo(c.x() - 5, c.y())
            path.lineTo(c.x() - 1.5, c.y() + 3.5)
            path.lineTo(c.x() + 5.5, c.y() - 4)
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
        p.end()

    def _fit(self, p, text, rect):
        """Keep only the end of a long text so the newest words stay visible."""
        fm = p.fontMetrics()
        flags = Qt.TextWordWrap | Qt.AlignRight
        box = QRectF(rect.x(), rect.y(), rect.width(), 10000).toRect()

        def fits(t):
            return fm.boundingRect(box, flags, t).height() <= rect.height() + 2

        if fits(text):
            return text
        words = text.split()
        while len(words) > 1:
            words = words[1:]
            cand = "… " + " ".join(words)
            if fits(cand):
                return cand
        return text

    def _draw_wave(self, p, rect):
        mid = rect.center().y()
        amp_base = rect.height() * 0.48
        lvl = self.shown_level
        layers = [
            (QColor(120, 90, 255, 110), 1.00, 0.0, 1.0, 1.3),
            (QColor(80, 200, 255, 150), 0.75, 1.7, 1.35, 1.4),
            (QColor(255, 255, 255, 235), 0.55, 3.1, 0.85, 1.7),
        ]
        for color, amp_k, ph, freq, width in layers:
            path = QPainterPath()
            n = 90
            for i in range(n + 1):
                t = i / n
                x = rect.left() + rect.width() * t
                env = math.sin(math.pi * t) ** 2
                y = mid + math.sin(t * math.pi * 2 * 2.0 * freq + self.phase * (1 + amp_k) + ph) \
                    * amp_base * amp_k * env * (0.05 + lvl * 0.95)
                path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
            grad = QLinearGradient(rect.topLeft(), rect.topRight())
            c0 = QColor(color)
            c0.setAlpha(0)
            grad.setColorAt(0, c0)
            grad.setColorAt(0.2, color)
            grad.setColorAt(0.8, color)
            grad.setColorAt(1, c0)
            p.setPen(QPen(grad, width, Qt.SolidLine, Qt.RoundCap))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)


# ================================================================ hotkey
class Hotkey(QObject):
    pressed = Signal()

    def __init__(self):
        super().__init__()
        self.ok = threading.Event()
        self.failed = False
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        MOD_NOREPEAT = 0x4000
        if not user32.RegisterHotKey(None, 1, HOTKEY_MOD | MOD_NOREPEAT, HOTKEY_VK):
            log.error("RegisterHotKey failed (Alt+S taken?)")
            self.failed = True
            self.ok.set()
            return
        self.ok.set()
        msg = wt.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
            if msg.message == 0x0312:  # WM_HOTKEY
                self.pressed.emit()


# ================================================================ tray icon
def make_icon(active=False):
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    g = QLinearGradient(0, 0, 64, 64)
    g.setColorAt(0, QColor(130, 95, 255))
    g.setColorAt(1, QColor(60, 190, 255))
    p.setPen(Qt.NoPen)
    p.setBrush(g)
    p.drawEllipse(2, 2, 60, 60)
    p.setBrush(QColor(255, 255, 255))
    p.drawRoundedRect(QRectF(25, 13, 14, 26), 7, 7)
    p.setPen(QPen(QColor(255, 255, 255), 3.5, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    p.drawArc(QRectF(18, 22, 28, 24), 200 * 16, 140 * 16)
    p.drawLine(32, 46, 32, 52)
    p.end()
    return QIcon(pm)


def main():
    # only one copy at a time
    kernel32.CreateMutexW(None, False, "Local\\UriDictationApp")
    if kernel32.GetLastError() == 183:
        return

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    app.setLayoutDirection(Qt.RightToLeft)

    engine = Engine()
    overlay = Overlay(engine)

    # No tray icon and no taskbar button: fully invisible background app.
    hk = Hotkey()
    hk.pressed.connect(overlay.toggle)
    hk.ok.wait(2)
    if hk.failed:
        overlay.status = "Alt+S תפוס"
        overlay.mode = "done"
        overlay.pop_in()
        overlay.hide_timer.start(4000)

    engine.load_model()
    log.info("started")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
