"""FROST 3D texture generator (tileable).  python -I Tools/gen_textures.py
Derivative maps: R,G = height slope along U,V (0.5 = flat), B = height. Import with sRGB off."""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noise import fbm, ridged, perlin, smoothstep

OUT = r"C:\Frost3D\Generated\Textures"
os.makedirs(OUT, exist_ok=True)

def uvgrid(n, period):
    t = np.arange(n) / n * period
    return np.meshgrid(t, t)

def deriv_map(h, strength, name):
    gu = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * 0.5
    gv = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * 0.5
    r = np.clip(0.5 + gu * strength, 0, 1); g = np.clip(0.5 + gv * strength, 0, 1)
    hb = (h - h.min()) / (h.max() - h.min() + 1e-9)
    Image.fromarray((np.dstack([r, g, hb]) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png"))
    print(name, flush=True)

def save_rgb(arr, name):
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, name + ".png")); print(name, flush=True)

def snow():
    n = 2048
    X, Y = uvgrid(n, 1.0)
    h = 0.55 * fbm(X * 4, Y * 4, 4, 1, period=4) + 0.25 * fbm(X * 24, Y * 24, 3, 2, period=24)
    grain = np.random.RandomState(3).rand(n, n)
    grain = np.array(Image.fromarray((grain * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))) / 255.0
    h = h + 0.10 * (fbm(X * 96, Y * 96, 2, 4, period=96)) + 0.05 * (grain - 0.5)
    deriv_map(h * n / 40, 1.0, "T_SnowD")

def sastrugi():
    n = 1024
    X, Y = uvgrid(n, 1.0)
    warp = 0.35 * fbm(X * 3, Y * 3, 3, 7, period=3)
    h = ridged(X * 2 + warp, Y * 10 + warp * 4, 4, 8, period=2) * 0.8 + 0.2 * fbm(X * 8, Y * 8, 3, 9, period=8)
    deriv_map(h * n / 30, 1.0, "T_SastrugiD")

def macro():
    n = 1024
    X, Y = uvgrid(n, 1.0)
    r = 0.5 + 0.5 * fbm(X * 4, Y * 4, 5, 11, period=4)
    g = 0.5 + 0.5 * fbm(X * 6, Y * 6, 5, 12, period=6)
    b = 0.5 + 0.5 * fbm(X * 12, Y * 12, 4, 13, period=12)
    save_rgb(np.dstack([r, g, b]), "T_Macro")

def sparkle():
    n = 1024
    rng = np.random.RandomState(5)
    img = np.zeros((n, n)); col = np.zeros((n, n))
    pts = rng.randint(0, n, (9000, 2)); val = rng.rand(9000)
    img[pts[:, 0], pts[:, 1]] = 1.0; col[pts[:, 0], pts[:, 1]] = val
    big = rng.randint(0, n, (900, 2))
    for y, x in big:
        img[y, x] = 1; img[(y + 1) % n, x] = 0.6; img[y, (x + 1) % n] = 0.6
    save_rgb(np.dstack([img, col, np.zeros_like(img)]), "T_Sparkle")

def rock():
    n = 1024
    X, Y = uvgrid(n, 1.0)
    strata = 0.5 + 0.5 * np.sin((Y * 22 + 1.5 * fbm(X * 3, Y * 3, 3, 21, period=3)) * 2 * np.pi)
    h = 0.5 * ridged(X * 4, Y * 4, 5, 22, period=4) + 0.25 * strata + 0.2 * fbm(X * 16, Y * 16, 3, 23, period=16)
    deriv_map(h * n / 22, 1.0, "T_RockD")
    base = 0.30 + 0.12 * fbm(X * 6, Y * 6, 4, 24, period=6) + 0.06 * strata
    lich = smoothstep(0.55, 0.8, 0.5 + 0.5 * fbm(X * 10, Y * 10, 4, 25, period=10))
    rgb = np.dstack([base * 1.02, base * 0.98, base * 0.95])
    rgb = rgb * (1 - 0.25 * lich[..., None]) + lich[..., None] * np.array([0.28, 0.27, 0.20]) * 0.25
    save_rgb(rgb, "T_RockC")

def needles():
    n = 512
    rng = np.random.RandomState(9)
    img = Image.new("L", (n * 3, n * 3), 0)
    d = ImageDraw.Draw(img)
    for _ in range(26000):
        x, y = rng.uniform(0, n * 3, 2); a = rng.uniform(-0.5, 0.5) + math.pi / 2; l = rng.uniform(10, 22)
        d.line([(x, y), (x + math.cos(a) * l, y + math.sin(a) * l)], fill=int(rng.uniform(120, 255)), width=2)
    arr = np.array(img, float)[n:2 * n, n:2 * n] / 255.0
    arr = arr + 0.4 * (0.5 + 0.5 * fbm(*uvgrid(n, 4.0), 3, 31, period=4))
    deriv_map(arr * 4.0, 1.0, "T_NeedleD")

def bark():
    n = 512
    X, Y = uvgrid(n, 1.0)
    h = ridged(X * 12, Y * 3, 4, 41, period=12) * 0.7 + 0.3 * fbm(X * 24, Y * 8, 3, 42, period=8)
    deriv_map(h * 20, 1.0, "T_BarkD")

def fabric():
    n = 512
    X, Y = uvgrid(n, 1.0)
    weave = 0.5 + 0.25 * np.sin(X * 2 * np.pi * 96) * np.sin(Y * 2 * np.pi * 96)
    quilt = 0.5 + 0.5 * np.cos(Y * 2 * np.pi * 6) ** 2
    h = 0.15 * weave + 0.85 * quilt + 0.05 * fbm(X * 16, Y * 16, 3, 51, period=16)
    deriv_map(h * 12, 1.0, "T_FabricD")

def puff():
    n = 256
    yy, xx = np.mgrid[0:n, 0:n] / (n - 1) * 2 - 1
    r = np.sqrt(xx ** 2 + yy ** 2)
    nz = 0.5 + 0.5 * fbm(xx * 3 + 10, yy * 3 + 10, 4, 61)
    a = np.clip(1 - r, 0, 1) ** 1.6 * (0.55 + 0.9 * nz)
    a = np.clip(a, 0, 1)
    save_rgb(np.dstack([a, nz, np.zeros_like(a)]), "T_Puff")

def banner(name, word, sub, color):
    w, h = 2048, 384
    img = Image.new("RGB", (w, h), color)
    d = ImageDraw.Draw(img)
    try:
        f1 = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 230); f2 = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 96)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    d.rectangle([0, 0, w, 26], fill=(255, 255, 255)); d.rectangle([0, h - 26, w, h], fill=(255, 255, 255))
    tw = d.textlength(word, font=f1)
    d.text(((w - tw) / 2 - 220, 50), word, font=f1, fill=(255, 255, 255))
    d.text(((w + tw) / 2 - 160, 140), sub, font=f2, fill=(255, 220, 120))
    # snowflake mark
    cx, cy = (w - tw) / 2 - 360, h / 2
    for k in range(6):
        a = k * math.pi / 3
        d.line([(cx, cy), (cx + math.cos(a) * 95, cy + math.sin(a) * 95)], fill=(255, 255, 255), width=16)
    img.save(os.path.join(OUT, name + ".png")); print(name, flush=True)

def skitop():
    w, h = 2048, 128
    img = Image.new("RGB", (w, h), (18, 20, 26))
    d = ImageDraw.Draw(img)
    d.polygon([(0, 0), (w * 0.62, 0), (w * 0.55, h), (0, h)], fill=(230, 60, 25))
    d.polygon([(w * 0.64, 0), (w * 0.67, 0), (w * 0.60, h), (w * 0.57, h)], fill=(240, 240, 240))
    try:
        f = ImageFont.truetype(r"C:\Windows\Fonts\arialbi.ttf", 92)
    except Exception:
        f = ImageFont.load_default()
    d.text((w * 0.70, 10), "FROST", font=f, fill=(240, 240, 240))
    img.save(os.path.join(OUT, "T_SkiTop.png")); print("T_SkiTop", flush=True)

if __name__ == "__main__":
    for fn in (snow, sastrugi, macro, sparkle, rock, needles, bark, fabric, puff, skitop):
        fn()
    banner("T_BannerStart", "FROST", "START", (16, 52, 110))
    banner("T_BannerFinish", "FROST", "FINISH", (170, 22, 30))
