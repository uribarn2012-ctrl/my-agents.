"""Original score + sound design for VIVID, all synthesised. python audio.py <LIB> → mix.wav (48 kHz stereo)
Reads timeline.json (the same file the picture reads) so every hit lands on its frame."""
import sys, json, os
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, fftconvolve, resample_poly
LIB = sys.argv[1]; sys.path.insert(0, os.path.join(LIB, 'core', 'audio'))
import sfx
from sfx import SR, t_, env_exp, bp, lp, hp, noise, norm, add

TL = json.load(open('timeline.json', encoding='utf-8'))
DUR = TL['dur']; BEAT = 60 / TL['bpm']; DROP = TL['drop']
rng = np.random.default_rng(11)
N = int(DUR * SR) + SR
mus = np.zeros((N, 2)); fxb = np.zeros((N, 2)); vo = np.zeros((N, 2)); wetsend = np.zeros((N, 2))
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)

# ---------- instruments ----------
def kick(v=1.0):
    d = .5; tt = t_(d); f = 48 + 110 * np.exp(-tt / .035)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-tt / .3) + hp(noise(d), 3000) * np.exp(-tt / .004) * .25
    return np.tanh(x * 1.6) * v
def clap(v=1.0):
    d = .35; tt = t_(d); x = np.zeros(len(tt)); n = bp(noise(d), 900, 4200)
    for k, o in enumerate([0, .009, .018, .028]):
        s = int(o * SR); e = np.exp(-(tt[:len(tt) - s]) / (.008 if k < 3 else .12)); x[s:] += n[s:] * e
    x += np.sin(2 * np.pi * 210 * tt) * np.exp(-tt / .03) * .4
    return norm(x) * v
def hat(open_=False, v=1.0):
    d = .3 if open_ else .06; return norm(hp(noise(d), 7500, 4) * env_exp(d, .09 if open_ else .014)) * v
def saw(f, d, det=0.0):
    tt = t_(d); return 2 * ((tt * f * (1 + det) + rng.random()) % 1) - 1
def supersaw(f, d, n=7, spread=.012):
    return sum(saw(f, d, spread * (k - (n - 1) / 2) / ((n - 1) / 2)) for k in range(n)) / n
def bass(m, d, v=1.0):
    f = mtof(m); tt = t_(d)
    x = lp(saw(f, d) * .7 + np.sin(2 * np.pi * f * tt) * .8, 520, 2)
    e = np.minimum(1, tt / .005) * np.exp(-tt / .35) * (tt < d - .02) + 0
    return np.tanh(x * e * 1.4) * v
def stab(ms, d=.24, v=1.0, cut=3200):
    tt = t_(d); x = sum(supersaw(mtof(m), d) for m in ms) / len(ms)
    e = np.minimum(1, tt / .004) * np.exp(-tt / .1)
    return lp(x * e, cut, 2) * v
def pad(ms, d, v=1.0, cut=1800):
    tt = t_(d); x = sum(supersaw(mtof(m), d, 5, .008) for m in ms) / len(ms)
    e = np.minimum(1, tt / .25) * np.minimum(1, (d - tt) / .3)
    return lp(x * e, cut, 2) * v
def pluck(m, d=.3, v=1.0):
    tt = t_(d); f = mtof(m); x = np.sign(np.sin(2 * np.pi * f * tt)) * .5 + np.sin(2 * np.pi * 2 * f * tt) * .3
    return lp(x * np.exp(-tt / .09), 3500, 2) * v
def bell(m, d=1.2, v=1.0):
    tt = t_(d); f = mtof(m)
    x = np.sin(2 * np.pi * f * tt) + .45 * np.sin(2 * np.pi * f * 2.76 * tt) * np.exp(-tt / .2) + .25 * np.sin(2 * np.pi * f * 5.4 * tt) * np.exp(-tt / .08)
    return x * np.exp(-tt / .45) * np.minimum(1, tt / .002) * v

def put(buf, x, at, gain=1.0, pan=0.0, wet=0.0):
    add(buf, x, at, gain, pan)
    if wet: add(wetsend, x, at, gain * wet, pan)

# ---------- the groove ----------
CH = [[60, 64, 67], [55, 59, 62, 67], [57, 60, 64], [53, 57, 60, 65]]   # C  G  Am  F
BASS = [36, 31, 33, 29]
ARP = [72, 76, 79, 84, 79, 76, 74, 76]
def groove_ok(t):
    if t < DROP: return False
    if TL['ramp'][0][0] - .05 <= t < TL['jump'][1]: return False
    if TL['drain'] <= t < TL['back']: return False
    if t >= TL['finalHit']: return False
    return True
duck_sc = np.ones(N)
nb = int((DUR - DROP) / BEAT) + 1
for k in range(nb):
    t = DROP + k * BEAT
    if not groove_ok(t): continue
    bar = int(k // 4); beat = k % 4; ch = CH[bar % 4]; bm = BASS[bar % 4]
    hero = t >= TL['hero']
    put(mus, kick(), t, .95)
    s = int(t * SR); L = int(.35 * SR); duck_sc[s:s + L] = np.minimum(duck_sc[s:s + L], 1 - .75 * np.exp(-np.arange(L) / SR / .09))
    if beat in (1, 3): put(mus, clap(), t, .5, 0, .25)
    put(mus, hat(), t + BEAT / 2, .22, .3); put(mus, hat(), t + BEAT / 4, .1, -.3); put(mus, hat(), t + 3 * BEAT / 4, .1, -.3)
    if beat == 3: put(mus, hat(True), t + BEAT / 2, .14, .4)
    # bass: off-beat pump with an octave pop
    put(mus, bass(bm, BEAT * .45), t + BEAT / 2, .55)
    if beat == 2: put(mus, bass(bm + 12, BEAT * .22), t + BEAT * .75, .35)
    # house stabs on the off-beats
    put(mus, stab([m + 12 for m in ch]), t + BEAT / 2, .32, (-.25 if beat % 2 else .25), .35)
    if (bar >= 2 or hero) and t < TL['finalHit']:
        for j in range(2):
            put(mus, pluck(ARP[(beat * 2 + j + bar) % 8] + (ch[0] - 60) * 0, .25), t + j * BEAT / 2, .15, .5 * (1 if j else -1), .4)
# sustained pads (sidechained below)
padb = np.zeros((N, 2))
for k in range(0, nb, 4):
    t = DROP + k * BEAT
    if not groove_ok(t) and not groove_ok(t + BEAT): continue
    ch = CH[(k // 4) % 4]
    x = pad(ch, 4 * BEAT + .05, 1.0)
    add(padb, x, t, .22, 0)
padb *= duck_sc[:, None]
mus += padb; wetsend += padb * .3
for k in range(nb):   # stabs etc are also ducked a little
    pass

# drop + returns: crashes and booms
def boom(v=1.0, d=1.6):
    tt = t_(d); f = 38 + 60 * np.exp(-tt / .08); return np.tanh(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / .55) * 1.8) * v
def cymbal(v=1.0, d=2.2):
    return norm(hp(noise(d), 4000, 2) * env_exp(d, .6) + bp(noise(d), 6000, 12000) * env_exp(d, .25) * .5) * v
for at, g in [(DROP, 1.0), (TL['jump'][1], .9), (TL['back'], 1.0)]:
    put(fxb, boom(), at, .9 * g); put(mus, cymbal(), at, .45 * g, 0, .3)
# final hit and tail
fh = TL['finalHit']
put(mus, kick(), fh, 1.0); put(fxb, boom(1, 2.4), fh, .8); put(mus, cymbal(1, 2.0), fh, .4, 0, .4)
put(mus, pad([48, 60, 64, 67, 72], 2.0, 1, 2400), fh, .45, 0, .6)
put(mus, stab([72, 76, 79], .5, 1, 4000), fh, .35, 0, .6)
for j, m in enumerate([84, 88, 91, 96]): put(mus, bell(m, 1.6), fh + .07 * j, .18, -.4 + .27 * j, .7)

# ---------- speed ramp: tape-stop + riser ----------
r0, j1 = TL['ramp'][0][0], TL['jump'][1]
d = j1 - r0; tt = t_(d)
f = 220 * (1 - .55 * np.minimum(1, tt / .5)); ph = 2 * np.pi * np.cumsum(f) / SR
tape = lp(np.sign(np.sin(ph)) * np.exp(-tt / .4), 900) * .4
riser = bp(noise(d), 300, 3000) * (tt / d) ** 2.5
riser = sum(bp(noise(d), 200 + 2500 * (i / 8), 300 + 2500 * (i / 8)) * np.clip((tt / d) * 8 - i, 0, 1) for i in range(8)) * (tt / d) ** 2 * .6
drone = pad([36, 43, 48], d, 1, 500) * np.minimum(1, tt / .3)
put(mus, tape, r0, .5); put(mus, drone, r0 + .1, .5, 0, .4); put(fxb, norm(riser), r0, .35, 0, .3)
for hb in [r0 + .3, r0 + .95]: put(fxb, sfx.heartbeat(1), hb, .45)

# ---------- grey act ----------
def tick(v=1.0):
    d = .05; tt = t_(d); return norm(hp(noise(d), 2000) * env_exp(d, .003) + np.sin(2 * np.pi * 2400 * tt) * env_exp(d, .006) * .6) * v
for k in range(12):
    at = .5 + k
    if at < 11.3: put(fxb, tick(), at, .28 if at < 7.5 else .16, .15 if k % 2 else -.15, .15)
put(fxb, tick(), 25.0, .2, 0, .3)
room = lp(noise(DUR), 900) * .02
gate = np.clip(1 - np.abs(np.arange(len(room)) / SR - 5.5) / 6, 0, 1) * (np.arange(len(room)) / SR < 11.3)
add(fxb, room * gate, 0, 1.0)
# sigh
d = 1.2; tt = t_(d); sig = bp(noise(d), 500, 1800) * np.sin(np.pi * tt / d) ** 1.5
put(fxb, sig, 5.05, .12)
# the headphones descend: bell arpeggio + shimmer riser
for j, m in enumerate([79, 84, 86, 91, 96, 91, 98, 103, 96, 103]):
    put(mus, bell(m, 1.5), 7.65 + j * .22, .13 + .02 * j / 10, -.5 + j * .1, .8)
d = 3.6; tt = t_(d); sh = hp(noise(d), 5000) * (tt / d) ** 2 * (1 + .5 * np.sin(2 * np.pi * 9 * tt))
put(fxb, sh, 7.7, .1, 0, .5)
put(mus, pad([67, 72, 76, 79], 3.5, 1, 2600), 7.8, .1, 0, .7)
put(fxb, sfx.clack(1.1), 9.75, .55); put(fxb, sfx.clack(.8), 10.97, .7); put(fxb, sfx.click(1.0), 11.7, .75)
put(fxb, sfx.whoosh(.35), 10.55, .2)

# ---------- spheres pop at the drop ----------
for k in range(16):
    at = DROP + .1 + k * .045 + rng.random() * .02
    put(fxb, sfx.pop(1), at, .25 * (1 - k / 20), rng.uniform(-.7, .7))
for k in range(10):
    put(fxb, sfx.pop(1), TL['back'] + .05 + k * .03, .2, rng.uniform(-.7, .7))

# ---------- transitions ----------
put(fxb, sfx.whoosh(.42), 18.62, .55, -.4, .2)
put(fxb, sfx.thump(1, 80), j1, .7)
# record scratch: noise + glide, then silence
d = .32; tt = t_(d); fm = 900 + 1400 * np.sin(2 * np.pi * 11 * tt) * np.exp(-tt / .25)
scr = bp(noise(d), 600, 3500) * np.abs(np.sin(2 * np.pi * np.cumsum(fm / 900 * 7) / SR)) + np.sin(2 * np.pi * np.cumsum(fm) / SR) * .3
put(fxb, norm(scr * np.minimum(1, (d - tt) / .05)), TL['drain'] - .02, .55)
put(fxb, sfx.whoosh(.22), TL['slamOn'], .35); put(fxb, sfx.clack(.7), TL['slamOn'] + .17, .7)
d = .5; tt = t_(d); wcup = sfx.whoosh(.5) * (tt / d) ** .5
put(fxb, sfx.whoosh(.48), 27.55, .55, .3, .2)
put(fxb, sfx.whoosh(.4), 28.0, .35, -.3, .2); put(fxb, sfx.thump(.7, 60), 28.02, .4)
# title hit
put(fxb, sfx.thump(1, 55), TL['title'], .6); put(mus, cymbal(1, 1.5), TL['title'], .2, 0, .4)
for j, m in enumerate([91, 96, 100, 103, 108]): put(mus, bell(m, 1.0), TL['title'] + j * .06, .12, -.5 + j * .25, .6)
# Pip's footsteps
for k in range(6): put(fxb, sfx.step(.8), TL['pipIn'] + .05 + k * .14, .18, .6)
put(fxb, sfx.ding(1), TL['pipIn'] + 1.05, .12, .5, .4)
# landing hop thumps on the dance beats (quiet; the kick covers most)
for k in range(nb):
    t = DROP + k * BEAT
    if groove_ok(t) and t < TL['hero'] and (k // 4) % 3 == 0: put(fxb, sfx.thump(.4, 110), t + .02, .12)

# ---------- reverb ----------
def ir(d=1.8, tau=.55, seed=0):
    r = np.random.default_rng(seed); tt = t_(d); return lp(r.standard_normal(len(tt)) * np.exp(-tt / tau), 6000) * .02
wet = np.stack([fftconvolve(wetsend[:, c], ir(seed=c), mode='full')[:N] for c in range(2)], 1)

# ---------- voice ----------
for L in TL['vo']:
    x, sr = sf.read(os.path.join('voices', L['id'] + '.wav'), dtype='float32')
    if x.ndim > 1: x = x.mean(1)
    x = resample_poly(x, SR, sr)
    x = sfx.compress(x / (np.abs(x).max() + 1e-9), .3, 3.0) if hasattr(sfx, 'compress') else x
    x = norm(x, .9)
    add(vo, x, L['at'], 1.0, 0)
    add(wetsend, x, L['at'], .0, 0)
# duck music under the voice (about 9 dB)
duck = np.ones(N)
for L in TL['vo']:
    s = int((L['at'] - .15) * SR); e = int((L['at'] + 1.9) * SR)
    duck[s:e] = .35
duck = np.convolve(duck, np.ones(4800) / 4800, mode='same')

gate = np.ones(N); tsec = np.arange(N) / SR
for g0, g1 in [(11.35, DROP - .01), (TL['drain'] + .3, TL['slamOn'])]:
    gate[(tsec >= g0) & (tsec < g1)] = 0
gate = np.convolve(gate, np.ones(960) / 960, mode='same')
fxg = np.ones(N)
for g0, g1 in [(TL['drain'] + .45, TL['slamOn'])]: fxg[(tsec >= g0) & (tsec < g1)] = .15
fxg = np.convolve(fxg, np.ones(2400) / 2400, mode='same')
fxb[:, 0] *= np.maximum(fxg, (np.abs(tsec - 25.0) < .1)); fxb[:, 1] *= np.maximum(fxg, (np.abs(tsec - 25.0) < .1))
mix = (mus * .8 + wet * .9) * (duck * gate)[:, None] + fxb * .9 + vo * 1.15
mix = mix[:int(DUR * SR)]
# fade the very end
fo = int(.6 * SR); mix[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 2
mix = mix / (np.abs(mix).max() + 1e-9) * .89
sf.write('mix.wav', mix.astype(np.float32), SR, subtype='FLOAT')
print('mix.wav', mix.shape, 'peak', float(np.abs(mix).max()))
