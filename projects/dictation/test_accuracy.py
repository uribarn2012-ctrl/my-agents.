"""Runs the app's engine on WAV files: python test_accuracy.py a.wav b.wav"""
import importlib.util, os, sys, time, wave
import numpy as np

spec = importlib.util.spec_from_file_location("d", os.path.join(os.path.dirname(__file__), "dictation.py"))
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def load(path):
    with wave.open(path) as w:
        sr, ch, sw = w.getframerate(), w.getnchannels(), w.getsampwidth()
        raw = w.readframes(w.getnframes())
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    if ch > 1:
        a = a.reshape(-1, ch).mean(1)
    if sr != 16000:
        x = np.linspace(0, len(a), int(len(a) * 16000 / sr), endpoint=False)
        a = np.interp(x, np.arange(len(a)), a).astype(np.float32)
    return a


e = d.Engine()
from faster_whisper import WhisperModel
e.model = WhisperModel(d.MODEL_NAME, device="cuda", compute_type="float16")
for p in sys.argv[1:]:
    a = load(p)
    t = time.time()
    raw = e._transcribe(a)
    print(f"{os.path.basename(p)} ({len(a)/16000:.1f}s audio, {time.time()-t:.2f}s):")
    print("  ", d.clean_text(raw))
