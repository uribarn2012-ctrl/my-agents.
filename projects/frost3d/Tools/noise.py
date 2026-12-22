"""Vectorized gradient noise helpers (Perlin 2D/3D, fBm, ridged). Optional period => tileable."""
import numpy as np

_G2 = np.array([[1, 1], [-1, 1], [1, -1], [-1, -1], [1.4142, 0], [-1.4142, 0], [0, 1.4142], [0, -1.4142]]) / 1.4142
_G3 = np.array([[1,1,0],[-1,1,0],[1,-1,0],[-1,-1,0],[1,0,1],[-1,0,1],[1,0,-1],[-1,0,-1],[0,1,1],[0,-1,1],[0,1,-1],[0,-1,-1],[1,1,0],[-1,1,0],[0,-1,1],[0,-1,-1]], float)
_perms = {}

def _perm(seed):
    if seed not in _perms:
        p = np.random.RandomState(seed).permutation(256)
        _perms[seed] = np.concatenate([p, p]).astype(np.int64)
    return _perms[seed]

def _fade(t):
    return t * t * t * (t * (t * 6 - 15) + 10)

def perlin(x, y, seed=0, period=None):
    p = _perm(seed)
    xf0, yf0 = np.floor(x), np.floor(y)
    fx, fy = x - xf0, y - yf0
    x0, y0 = xf0.astype(np.int64), yf0.astype(np.int64)
    if period:
        x0 %= period; y0 %= period
        x1, y1 = (x0 + 1) % period, (y0 + 1) % period
    else:
        x1, y1 = x0 + 1, y0 + 1
    def g(ix, iy, dx, dy):
        h = p[p[ix & 255] + (iy & 255)] & 7
        gg = _G2[h]
        return gg[..., 0] * dx + gg[..., 1] * dy
    n00 = g(x0, y0, fx, fy); n10 = g(x1, y0, fx - 1, fy)
    n01 = g(x0, y1, fx, fy - 1); n11 = g(x1, y1, fx - 1, fy - 1)
    u, v = _fade(fx), _fade(fy)
    a = n00 + u * (n10 - n00); b = n01 + u * (n11 - n01)
    return (a + v * (b - a)) * 1.4

def perlin3(x, y, z, seed=0):
    p = _perm(seed)
    xf0, yf0, zf0 = np.floor(x), np.floor(y), np.floor(z)
    fx, fy, fz = x - xf0, y - yf0, z - zf0
    x0, y0, z0 = xf0.astype(np.int64), yf0.astype(np.int64), zf0.astype(np.int64)
    def g(ix, iy, iz, dx, dy, dz):
        h = p[p[p[ix & 255] + (iy & 255)] + (iz & 255)] & 15
        gg = _G3[h]
        return gg[..., 0] * dx + gg[..., 1] * dy + gg[..., 2] * dz
    u, v, w = _fade(fx), _fade(fy), _fade(fz)
    def lerp(a, b, t): return a + t * (b - a)
    c000 = g(x0, y0, z0, fx, fy, fz); c100 = g(x0+1, y0, z0, fx-1, fy, fz)
    c010 = g(x0, y0+1, z0, fx, fy-1, fz); c110 = g(x0+1, y0+1, z0, fx-1, fy-1, fz)
    c001 = g(x0, y0, z0+1, fx, fy, fz-1); c101 = g(x0+1, y0, z0+1, fx-1, fy, fz-1)
    c011 = g(x0, y0+1, z0+1, fx, fy-1, fz-1); c111 = g(x0+1, y0+1, z0+1, fx-1, fy-1, fz-1)
    return lerp(lerp(lerp(c000, c100, u), lerp(c010, c110, u), v), lerp(lerp(c001, c101, u), lerp(c011, c111, u), v), w)

def fbm(x, y, octaves=5, seed=0, lac=2.0, gain=0.5, period=None):
    s, a, norm = 0.0, 1.0, 0.0
    for i in range(octaves):
        per = int(period * lac ** i) if period else None
        s = s + a * perlin(x * lac ** i, y * lac ** i, seed + i * 17, per)
        norm += a; a *= gain
    return s / norm

def fbm3(x, y, z, octaves=4, seed=0, gain=0.5):
    s, a, norm = 0.0, 1.0, 0.0
    for i in range(octaves):
        f = 2.0 ** i
        s = s + a * perlin3(x * f, y * f, z * f, seed + i * 31)
        norm += a; a *= gain
    return s / norm

def ridged(x, y, octaves=6, seed=0, lac=2.0, gain=0.5, period=None):
    s, a, w, norm = 0.0, 1.0, 1.0, 0.0
    for i in range(octaves):
        per = int(period * lac ** i) if period else None
        n = 1.0 - np.abs(perlin(x * lac ** i, y * lac ** i, seed + i * 23, per))
        n = n * n * w
        w = np.clip(n * 2.0, 0, 1)
        s = s + a * n; norm += a; a *= gain
    return s / norm

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)
