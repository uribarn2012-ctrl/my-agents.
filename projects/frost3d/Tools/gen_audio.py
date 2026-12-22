"""Procedural sound effects for FROST 3D (wind, ski carve, landing, crash, finish chime). Writes 16-bit mono WAVs."""
import numpy as np, wave, os
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Generated", "Audio")
SR = 44100
rng = np.random.default_rng(7)

def write(name, x):
    x = x / (np.max(np.abs(x)) + 1e-9) * 0.89
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())
    print(name, len(x) / SR, "s")

def shaped_noise(n, shape):
    """Periodic noise (seamless loop) with spectral magnitude shape(f)."""
    f = np.fft.rfftfreq(n, 1 / SR)
    spec = shape(np.maximum(f, 1.0)) * np.exp(2j * np.pi * rng.random(len(f)))
    spec[0] = 0
    return np.fft.irfft(spec, n)

def band(f, lo, hi, slope=1.0):
    return 1 / f ** slope * (1 / (1 + (lo / f) ** 4)) * (1 / (1 + (f / hi) ** 4))

# wind: 8 s loop, low rumble + airy hiss, slow periodic gusts
n = 8 * SR; t = np.arange(n) / SR
x = shaped_noise(n, lambda f: band(f, 70, 900, 0.8) + 0.25 * band(f, 900, 4000, 0.6) + 0.6 * np.exp(-((f - 420) / 90) ** 2) * 1 / f ** 0.8)
env = 0.75 + 0.15 * np.sin(2 * np.pi * t / 8) + 0.1 * np.sin(2 * np.pi * 3 * t / 8 + 1.0)
write("S_Wind", x * env)

# carve: 4 s loop, bright edge hiss with periodic granular snow crunch
n = 4 * SR; t = np.arange(n) / SR
hiss = shaped_noise(n, lambda f: band(f, 1400, 8000, 0.4))
imp = np.zeros(n); idx = rng.integers(0, n, 900); imp[idx] = rng.random(900) ** 2
grain = np.fft.irfft(np.fft.rfft(imp) * np.fft.rfft(np.r_[np.exp(-np.arange(400) / 60.0) * rng.standard_normal(400), np.zeros(n - 400)]), n)
grain = np.fft.irfft(np.fft.rfft(grain) * band(np.maximum(np.fft.rfftfreq(n, 1 / SR), 1), 500, 6000, 0.2), n)
x = hiss / np.std(hiss) * 0.6 + grain / np.std(grain) * 0.5
x *= 0.85 + 0.15 * np.sin(2 * np.pi * 2 * t / 4)
write("S_Carve", x)

def lowpass(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** 4), len(x))

# landing: thump + crunch
n = int(0.7 * SR); t = np.arange(n) / SR
thump = np.sin(2 * np.pi * (55 + 40 * np.exp(-t * 18)) * t) * np.exp(-t * 9)
crunch = lowpass(rng.standard_normal(n), 3500) * np.exp(-t * 14)
write("S_Land", thump * 0.9 + crunch * 0.6)

# crash: tumbling impacts + snow
n = int(1.6 * SR); t = np.arange(n) / SR
x = lowpass(rng.standard_normal(n), 1800) * np.exp(-t * 2.2) * 0.5
for k, (at, a) in enumerate([(0.0, 1.0), (0.22, 0.7), (0.47, 0.55), (0.8, 0.35)]):
    tt = np.clip(t - at, 0, None); on = t >= at
    x += on * a * (np.sin(2 * np.pi * (70 + 30 * k) * tt) * np.exp(-tt * 12) + 0.5 * lowpass(rng.standard_normal(n), 3000) * np.exp(-tt * 16))
write("S_Crash", x)

# finish: soft two-note chime
n = int(2.2 * SR); t = np.arange(n) / SR
def bell(f0, at):
    tt = np.clip(t - at, 0, None); on = (t >= at).astype(float)
    return on * sum(a * np.sin(2 * np.pi * f0 * m * tt) * np.exp(-tt * (2.5 + m)) for m, a in [(1, 1.0), (2.01, 0.35), (3.02, 0.15), (4.1, 0.08)])
write("S_Finish", bell(880, 0.0) + 0.9 * bell(1318.5, 0.18))
