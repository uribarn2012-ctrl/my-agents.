"""FROST 3D prop generator: snowy spruces, rocks, ski gear, course props.  python -I Tools/gen_props.py
All meshes in meters, Unreal axes (X forward, Y right, Z up)."""
import sys, os, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noise import perlin3, fbm3, smoothstep
from glb import write_glb

OUT = r"C:\Frost3D\Generated"

def normals(pos, idx):
    n = np.zeros_like(pos)
    a, b, c = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3):
        np.add.at(n, idx[:, k], fn)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

def orient_out(pos, idx, center_fn):
    """make faces point away from a reference (per-face) so the glb winding fix uses sensible normals"""
    return idx

class Mesh:
    def __init__(self): self.parts = {}
    def add(self, mat, pos, idx, uv=None, col=None, nrm=None):
        p = self.parts.setdefault(mat, dict(pos=[], idx=[], uv=[], col=[], nrm=[], n=0))
        pos = np.asarray(pos, float); idx = np.asarray(idx, np.int64)
        p["idx"].append(idx + p["n"]); p["pos"].append(pos)
        p["uv"].append(np.zeros((len(pos), 2)) if uv is None else np.asarray(uv, float))
        p["col"].append(np.ones((len(pos), 4)) if col is None else np.asarray(col, float))
        p["nrm"].append(normals(pos, idx) if nrm is None else np.asarray(nrm, float))
        p["n"] += len(pos)
    def write(self, name):
        prims = []
        for mat, p in self.parts.items():
            prims.append(dict(material=mat, pos=np.concatenate(p["pos"]), nrm=np.concatenate(p["nrm"]), uv0=np.concatenate(p["uv"]),
                              col=np.concatenate(p["col"]), idx=np.concatenate(p["idx"])))
        write_glb(os.path.join(OUT, name + ".glb"), prims)
        print(name, sum(len(np.concatenate(p["idx"])) for p in self.parts.values()), "tris", flush=True)

def grid_idx(rows, cols, wrap=False):
    """quads over a (rows x cols) vertex grid; wrap joins last column to first"""
    ii = np.arange(rows * cols).reshape(rows, cols)
    if wrap:
        a = ii[:-1, :]; b = np.roll(ii, -1, axis=1)[:-1, :]; c = np.roll(ii, -1, axis=1)[1:, :]; d = ii[1:, :]
    else:
        a = ii[:-1, :-1]; b = ii[:-1, 1:]; c = ii[1:, 1:]; d = ii[1:, :-1]
    a, b, c, d = a.ravel(), b.ravel(), c.ravel(), d.ravel()
    return np.concatenate([np.stack([a, c, b], 1), np.stack([a, d, c], 1)])

def lathe(profile_r, profile_z, segs=24, offset=(0, 0, 0)):
    """surface of revolution around Z. returns pos, idx, uv"""
    r = np.asarray(profile_r); z = np.asarray(profile_z)
    th = np.linspace(0, 2 * np.pi, segs, endpoint=False)
    pos = np.stack([np.outer(r, np.cos(th)).ravel(), np.outer(r, np.sin(th)).ravel(), np.repeat(z, segs)], 1) + np.asarray(offset)
    uv = np.stack([np.tile(th / (2 * np.pi), len(r)), np.repeat(np.linspace(0, 1, len(r)), segs)], 1)
    return pos, grid_idx(len(r), segs, wrap=True), uv

def fix_out(pos, idx, inward=False):
    """flip triangles so normals point away from the mesh centroid axis (good for convex-ish shapes)"""
    c = pos.mean(axis=0)
    a, b, cc = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
    fn = np.cross(b - a, cc - a); ctr = (a + b + cc) / 3 - c
    flip = np.einsum('ij,ij->i', fn, ctr) < 0
    if inward: flip = ~flip
    idx = idx.copy(); idx[flip, 1], idx[flip, 2] = idx[flip, 2].copy(), idx[flip, 1].copy()
    return idx

# ------------------------------------------------------------------ snowy spruce
def spruce(name, height, seed):
    """Spruce built from individual drooping boughs with side branchlets (no billboards, no discs). Two-sided foliage material.
    Vertex colour: R = snow load, G = random tint per bough."""
    rng = np.random.RandomState(seed)
    m = Mesh()
    zs = np.linspace(-0.4, height * 0.985, 18)
    rr = 0.017 * height * (1 - zs / height) ** 0.8 + 0.018
    pos, idx, uv = lathe(rr, zs, 10)
    pos[:, 0] += perlin3(pos[:, 2] * 0.35, np.zeros(len(pos)), np.full(len(pos), 1.7), seed) * 0.12
    m.add("Bark", pos, fix_out(pos, idx), uv * np.array([2, height / 1.2]))
    P, I, U, C = [], [], [], []
    n = 0
    def strip(pts, lat, up, half, snow, tint, v0, vscale):
        """tent-shaped strip: rows x (left edge, ridge, right edge)"""
        nonlocal n
        rows = len(pts)
        jag = np.where((np.arange(rows) % 2) == 0, 1.0, 0.62)
        l = pts - lat * (half * jag)[:, None] - up * (half * 0.42)[:, None]
        r = pts + lat * (half * np.roll(jag, 1))[:, None] - up * (half * 0.42)[:, None]
        g = np.stack([l, pts + up * (half * 0.10)[:, None], r], 1).reshape(-1, 3)
        P.append(g); I.append(grid_idx(rows, 3) + n); n += len(g)
        v = v0 + np.linspace(0, 1, rows) * vscale
        U.append(np.stack([np.tile([0.0, 0.5, 1.0], rows), np.repeat(v, 3)], 1))
        sn = np.stack([snow - 0.30, snow + 0.12, snow - 0.30], 1).ravel()
        C.append(np.stack([np.clip(sn, 0, 1), np.full(len(g), tint), np.zeros(len(g)), np.ones(len(g))], 1))
    Rmax = 0.215 * height
    z = 0.055 * height + 0.35
    whorl = 0
    while z < height * 0.985:
        f = z / height
        R = Rmax * (1 - f) ** 0.88 + 0.12
        cnt = int(rng.randint(6, 9)) if f < 0.85 else 5
        az0 = rng.uniform(0, 6.28)
        for k in range(cnt):
            az = az0 + (k + rng.uniform(-0.3, 0.3)) * 2 * np.pi / cnt
            L = R * rng.uniform(0.72, 1.12)
            pitch = np.interp(f, [0.0, 0.5, 0.85, 1.0], [-0.12, 0.05, 0.35, 0.8]) + rng.uniform(-0.08, 0.08)
            droop = np.interp(f, [0.0, 0.6, 1.0], [0.42, 0.34, 0.05]) * rng.uniform(0.8, 1.2)
            tint = rng.uniform(0, 1)
            h = np.array([np.cos(az), np.sin(az), 0.0]); lat = np.array([-np.sin(az), np.cos(az), 0.0]); up = np.array([0.0, 0.0, 1.0])
            nr = max(6, int(L / 0.16))
            t = np.linspace(0, 1, nr)
            base = np.array([0, 0, z + rng.uniform(-0.12, 0.12)])
            sp = base + h * (L * t)[:, None] + up * (L * (np.sin(pitch) * t - droop * t ** 2 + 0.10 * droop * t ** 5))[:, None]
            sp += lat * (0.05 * L * perlin3(t * 2.0, np.full(nr, az), np.full(nr, z), seed + 3))[:, None]
            env = np.clip(np.minimum((t / 0.30) ** 0.7, ((1 - t) / 0.70) ** 0.75), 0.05, 1)      # bough outline
            wmax = 0.30 * L + 0.10
            sn = 0.42 + 0.95 * perlin3(sp[:, 0] * 0.9, sp[:, 1] * 0.9, sp[:, 2] * 0.9, seed + 11) + 0.18 * (1 - t)
            strip(sp, np.tile(lat, (nr, 1)), np.tile(up, (nr, 1)), 0.055 * L * (1 - 0.75 * t) + 0.03, sn, tint, 0, L / 0.5)
            step = max(0.17, L / 11)
            for q in np.arange(0.12 * L + rng.uniform(0, step), L * 0.97, step):
                tq = q / L; w = wmax * np.interp(tq, t, env)
                o = np.array([np.interp(tq, t, sp[:, i]) for i in range(3)])
                for sd in (-1, 1):
                    b = w * rng.uniform(0.75, 1.15)
                    ang = np.radians(rng.uniform(38, 58)) * (1 - 0.35 * tq)
                    d = h * np.cos(ang) + lat * sd * np.sin(ang)
                    slope_here = np.sin(pitch) - 2 * droop * tq
                    rows = max(4, int(b / 0.12) + 1)
                    u = np.linspace(0, 1, rows)
                    pts = o + d * (b * u)[:, None] + up * (b * (slope_here * np.cos(ang) * u - rng.uniform(0.18, 0.42) * u ** 2))[:, None]
                    side = np.cross(d, up); side /= np.linalg.norm(side)
                    half = (0.16 * b + 0.025) * (1 - 0.8 * u ** 1.4) + 0.008
                    s2 = 0.42 + 0.95 * perlin3(pts[:, 0] * 0.9, pts[:, 1] * 0.9, pts[:, 2] * 0.9, seed + 11) + 0.18 * (1 - tq) - 0.12 * u
                    strip(pts, np.tile(side, (rows, 1)), np.tile(up, (rows, 1)), half, s2, tint, rng.uniform(0, 1), b / 0.4)
        z += np.interp(f, [0, 0.7, 1.0], [0.50, 0.36, 0.20]) * (height / 11.0) ** 0.5
        whorl += 1
    P = np.concatenate(P); I = np.concatenate(I); U = np.concatenate(U); C = np.concatenate(C)
    # snow load adds a little thickness on the ridges
    P[:, 2] += np.clip(C[:, 0] - 0.45, 0, 1) * 0.10
    N = normals(P, I)
    if N[:, 2].mean() < 0:
        I = I[:, [0, 2, 1]]; N = -N
    m.add("Spruce", P, I, U, C, N)
    m.write(name)

# ------------------------------------------------------------------ rocks
def icosphere(sub):
    t = (1 + 5 ** 0.5) / 2
    v = [[-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]]
    f = [[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]]
    v = [np.array(p, float) / np.linalg.norm(p) for p in v]
    cache = {}
    def mid(a, b):
        key = (min(a, b), max(a, b))
        if key not in cache:
            p = v[a] + v[b]; v.append(p / np.linalg.norm(p)); cache[key] = len(v) - 1
        return cache[key]
    for _ in range(sub):
        nf = []
        for a, b, c in f:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            nf += [[a, ab, ca], [b, bc, ab], [c, ca, bc], [ab, bc, ca]]
        f = nf
    return np.array(v), np.array(f)

def rock(name, seed):
    rng = np.random.RandomState(seed)
    v, f = icosphere(5)
    p = v * np.array([rng.uniform(1.1, 1.5), rng.uniform(0.85, 1.1), rng.uniform(0.55, 0.8)])
    d = 0.32 * fbm3(v[:, 0] * 1.2 + seed, v[:, 1] * 1.2, v[:, 2] * 1.2, 4, seed) + 0.06 * fbm3(v[:, 0] * 5, v[:, 1] * 5, v[:, 2] * 5, 3, seed + 3)
    p = p * (1 + d[:, None])
    for _ in range(rng.randint(5, 9)):   # fracture planes -> flat faces
        n = rng.normal(size=3); n /= np.linalg.norm(n)
        if n[2] < -0.5: n[2] *= -0.3
        dd = np.percentile(p @ n, rng.uniform(70, 88))
        over = p @ n - dd
        p = p - np.maximum(over, 0)[:, None] * n * 0.92
    p[:, 2] = np.maximum(p[:, 2], -0.35 + 0.05 * perlin3(p[:, 0] * 3, p[:, 1] * 3, p[:, 2], seed))
    f = fix_out(p, f)
    nrm = normals(p, f)
    sn = np.clip((nrm[:, 2] - 0.45) * 3.0 + 0.5 * perlin3(p[:, 0] * 2.5, p[:, 1] * 2.5, p[:, 2] * 2.5, seed + 7), 0, 1)
    col = np.stack([sn, np.zeros(len(p)), np.zeros(len(p)), np.ones(len(p))], 1)
    m = Mesh(); m.add("Rock", p, f, p[:, :2] * 0.5, col, nrm); m.write(name)

# ------------------------------------------------------------------ ski gear
def loft(sections, closed=True):
    """sections: list of (M,3) rings -> pos, idx"""
    S = np.asarray(sections); n, M = S.shape[0], S.shape[1]
    return S.reshape(-1, 3), grid_idx(n, M, wrap=closed)

def ski():
    m = Mesh()
    us = np.linspace(-0.80, 0.92, 90)
    def width(u):
        return np.interp(u, [-0.80, -0.76, -0.6, 0.0, 0.66, 0.80, 0.88, 0.92], [0.07, 0.096, 0.100, 0.070, 0.110, 0.112, 0.09, 0.03])
    def lift(u):
        return 0.075 * smoothstep(0.62, 0.92, u) ** 2 + 0.03 * smoothstep(-0.62, -0.80, u) ** 2
    def thick(u):
        return 0.006 + 0.012 * (1 - np.abs(u) / 0.92) ** 0.8
    top_rings, base_rings = [], []
    prof = np.array([[-0.5, 0], [-0.5, 0.7], [-0.42, 1.0], [0.42, 1.0], [0.5, 0.7], [0.5, 0]])
    rings = []
    for u in us:
        w, l, t = width(u), lift(u), thick(u)
        rings.append(np.stack([np.full(len(prof), u), prof[:, 0] * w, l + prof[:, 1] * t], 1))
    pos, idx = loft(rings, closed=True)
    pos = pos.reshape(len(us), len(prof), 3)
    # split: top faces (cols 0..4 around the top) => material SkiTop, bottom edge (5->0) => SkiBase
    ii = np.arange(len(us) * len(prof)).reshape(len(us), len(prof))
    tris_top, tris_base = [], []
    for c in range(len(prof)):
        c2 = (c + 1) % len(prof)
        a, b, cc, d = ii[:-1, c], ii[:-1, c2], ii[1:, c2], ii[1:, c]
        t = np.concatenate([np.stack([a, cc, b], 1), np.stack([a, d, cc], 1)])
        (tris_base if c == len(prof) - 1 else tris_top).append(t)
    P = pos.reshape(-1, 3)
    uv = np.stack([np.repeat((us + 0.8) / 1.72, len(prof)), np.tile(prof[:, 0] + 0.5, len(us))], 1)
    tt = fix_out(P, np.concatenate(tris_top)); tb = fix_out(P, np.concatenate(tris_base))
    m.add("SkiTop", P, tt, uv); m.add("SkiBase", P, tb, uv)
    # end caps
    for k in (0, len(us) - 1):
        ring = pos[k]; c = ring.mean(axis=0)
        cp = np.vstack([ring, c]); ci = np.array([[i, (i + 1) % len(prof), len(prof)] for i in range(len(prof))])
        m.add("SkiTop", cp, fix_out(np.vstack([cp, c + [0.02 if k else -0.02, 0, 0]]), ci))
    # bindings: toe & heel pieces
    for (x0, x1, h) in ((0.10, 0.20, 0.045), (-0.25, -0.12, 0.055)):
        bp, bi, buv = box(x0, x1, -0.035, 0.035, 0.014, 0.014 + h, rounded=0.012)
        m.add("Binding", bp, bi, buv)
    bp, bi, buv = box(-0.20, 0.16, -0.032, 0.032, 0.012, 0.024)
    m.add("Binding", bp, bi, buv)
    m.write("SM_Ski")

def box(x0, x1, y0, y1, z0, z1, rounded=0.0, seg=1):
    """rounded box via superellipsoid-ish lathe of a cube: simple subdivided cube projected"""
    n = 6
    g = np.linspace(-1, 1, n)
    faces = []
    pos = []
    idxs = []
    for axis in range(3):
        for sgn in (-1, 1):
            A, B = np.meshgrid(g, g)
            P = np.zeros((n * n, 3))
            P[:, axis] = sgn
            o = [i for i in range(3) if i != axis]
            P[:, o[0]] = A.ravel(); P[:, o[1]] = B.ravel()
            base = len(pos) * 0
            idx = grid_idx(n, n)
            off = sum(len(p) for p in pos)
            pos.append(P); idxs.append(idx + off)
    P = np.concatenate(pos); I = np.concatenate(idxs)
    if rounded > 0:
        q = np.sign(P) * np.abs(P) ** 1.0
        L = np.maximum(np.abs(P).max(axis=1, keepdims=True), 1e-9)
        sph = P / np.linalg.norm(P, axis=1, keepdims=True)
        P = P * 0.75 + sph * 0.25 * np.linalg.norm(P, axis=1, keepdims=True)
    half = np.array([(x1 - x0) / 2, (y1 - y0) / 2, (z1 - z0) / 2]); ctr = np.array([(x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2])
    P = P * half + ctr
    return P, fix_out(P, I), P[:, :2] * 5

def ellipse_ring(cx, cy, a, b, z, M=32, power=2.3):
    th = np.linspace(0, 2 * np.pi, M, endpoint=False)
    c, s = np.cos(th), np.sin(th)
    x = np.sign(c) * np.abs(c) ** (2 / power) * a + cx
    y = np.sign(s) * np.abs(s) ** (2 / power) * b + cy
    return np.stack([x, y, np.full(M, z)], 1)

def boot():
    m = Mesh()
    # stations (z, center x, half-length a, half-width b)
    st = [(0.000, 0.000, 0.160, 0.054), (0.025, 0.000, 0.165, 0.058), (0.05, 0.002, 0.158, 0.058), (0.09, -0.005, 0.140, 0.056),
          (0.125, -0.025, 0.110, 0.054), (0.16, -0.035, 0.085, 0.056), (0.20, -0.028, 0.075, 0.059), (0.25, -0.012, 0.073, 0.061),
          (0.30, 0.004, 0.072, 0.062), (0.33, 0.012, 0.070, 0.061)]
    rings = [ellipse_ring(cx, 0, a, b, z, 40, 2.6) for z, cx, a, b in st]
    # cap top (cuff opening) slightly inset
    pos, idx = loft(rings, closed=True)
    m.add("Boot", pos, fix_out(pos, idx))
    sole = ellipse_ring(0, 0, 0.162, 0.056, -0.004, 40, 2.6); c = sole.mean(axis=0)
    sp = np.vstack([sole, c]); si = np.array([[i, (i + 1) % 40, 40] for i in range(40)])
    m.add("BootSole", sp, fix_out(np.vstack([sp, c + [0, 0, 0.1]]), si, inward=False))
    top = rings[-1]; inner = ellipse_ring(0.012, 0, 0.055, 0.047, 0.325, 40, 2.6)
    tp = np.vstack([top, inner]); ti = grid_idx(2, 40, wrap=True)
    m.add("BootLiner", tp, ti)
    for k, (z, x) in enumerate(((0.11, 0.04), (0.17, 0.02), (0.235, 0.035), (0.29, 0.045))):
        bp, bi, buv = box(x - 0.012, x + 0.012, 0.050 + 0.002 * k, 0.072, z - 0.006, z + 0.006, rounded=0.5)
        m.add("Buckle", bp, bi, buv)
    m.write("SM_Boot")

def helmet():
    m = Mesh()
    A, Kr = 72, 28
    th = np.linspace(0, 2 * np.pi, A, endpoint=False)          # azimuth, 0 = forward (+X)
    cut = np.radians(78 + 34 * (1 - np.cos(th)) / 2)              # polar cut angle: front 78deg, back 112deg
    outer, inner = [], []
    for k in np.linspace(0, 1, Kr):
        pol = k * cut
        r_o = np.stack([np.sin(pol) * np.cos(th) * 0.128, np.sin(pol) * np.sin(th) * 0.108, np.cos(pol) * 0.122], 1)
        vent = 0.0035 * smoothstep(0.2, 0.5, k) * (1 - smoothstep(0.55, 0.7, k)) * (np.abs(np.sin(th * 3)) > 0.93)
        outer.append(r_o * (1 + 0.0 + 0.0) - np.stack([np.zeros(A), np.zeros(A), vent], 1))
        inner.append(r_o * 0.88)
    outer = np.concatenate(outer); inner = np.concatenate(inner)
    gi = grid_idx(Kr, A, wrap=True)
    m.add("Helmet", outer, fix_out(outer, gi))
    m.add("HelmetInner", inner, fix_out(inner, gi, inward=True))
    ro, ri = outer[-A:], inner[-A:]
    rim = np.concatenate([ro, ri]); m.add("HelmetInner", rim, grid_idx(2, A, wrap=True))
    m.write("SM_Helmet")

def goggles():
    m = Mesh()
    A = 40
    th = np.linspace(np.radians(-68), np.radians(68), A)
    zz = np.linspace(-0.030, 0.030, 8)
    lens = []
    for z in zz:
        bulge = 0.012 * (1 - (z / 0.03) ** 2)
        r = 0.137 + bulge + 0.006 * np.cos(th * 1.5)
        lens.append(np.stack([np.cos(th) * r, np.sin(th) * r * 0.86, np.full(A, z)], 1))
    lp = np.concatenate(lens); li = grid_idx(len(zz), A)
    uv = np.stack([np.tile(np.linspace(0, 1, A), len(zz)), np.repeat(np.linspace(0, 1, len(zz)), A)], 1)
    m.add("Lens", lp, fix_out(lp - [0.0, 0, 0], li) if False else li, uv)
    # frame: rings above/below the lens
    for z0 in (-0.036, 0.036):
        fr = []
        for dz in (-0.006, 0.006):
            r = 0.140 + 0.004 * np.cos(th * 1.5)
            fr.append(np.stack([np.cos(th) * r, np.sin(th) * r * 0.86, np.full(A, z0 + dz)], 1))
        fp = np.concatenate(fr); m.add("Frame", fp, grid_idx(2, A))
    # strap around the back
    th2 = np.linspace(np.radians(66), np.radians(294), 50)
    st = []
    for z in (-0.016, 0.016):
        st.append(np.stack([np.cos(th2) * 0.131, np.sin(th2) * 0.112, np.full(50, z)], 1))
    sp = np.concatenate(st); m.add("Strap", sp, grid_idx(2, 50), np.stack([np.tile(np.linspace(0, 6, 50), 2), np.repeat([0, 1], 50)], 1))
    m.write("SM_Goggles")

def pole():
    m = Mesh()
    pos, idx, uv = lathe([0.0085, 0.0085, 0.0075, 0.0045], [-1.14, -0.05, 0.0, 0.03], 12)   # shaft (origin = hand)
    m.add("PoleShaft", pos, fix_out(pos, idx), uv)
    pos, idx, uv = lathe([0.0, 0.016, 0.018, 0.017, 0.016, 0.019, 0.012, 0.0], [-0.11, -0.10, -0.06, 0.0, 0.05, 0.075, 0.09, 0.095], 16)
    m.add("PoleGrip", pos, fix_out(pos, idx), uv)
    pos, idx, uv = lathe([0.0, 0.048, 0.050, 0.0], [-1.06, -1.055, -1.048, -1.043], 20)
    m.add("Basket", pos, fix_out(pos, idx), uv)
    pos, idx, uv = lathe([0.0, 0.004, 0.0085], [-1.20, -1.17, -1.14], 10)
    m.add("PoleShaft", pos, fix_out(pos, idx), uv)
    m.write("SM_Pole")

# ------------------------------------------------------------------ course props
def marker():
    m = Mesh()
    pos, idx, uv = lathe([0.0, 0.024, 0.024, 0.02, 0.0], [-0.3, -0.29, 1.62, 1.66, 1.67], 14)
    m.add("Marker", pos, fix_out(pos, idx), uv)
    # small flag
    fx = np.array([[0.0, 0.02, 1.62], [0.0, 0.33, 1.58], [0.0, 0.33, 1.38], [0.0, 0.02, 1.40]])
    fl = np.vstack([fx, fx + [0.004, 0, 0]])
    fi = np.array([[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6]])
    m.add("Flag", fl, fi, np.array([[0, 0], [1, 0], [1, 1], [0, 1]] * 2, float))
    m.write("SM_Marker")

def net():
    m = Mesh()
    for y in (-2.5, 2.5):
        pos, idx, uv = lathe([0.035, 0.035, 0.0], [-0.4, 1.85, 1.9], 10, (0, y, 0))
        m.add("NetPost", pos, fix_out(pos, idx), uv)
    ys = np.linspace(-2.5, 2.5, 26); zs = np.linspace(0.05, 1.75, 10)
    Y, Zg = np.meshgrid(ys, zs)
    X = 0.06 * np.sin(np.pi * (Y + 2.5) / 5) * (1 - (Zg - 0.9) ** 2 * 0.5)
    P = np.stack([X.ravel(), Y.ravel(), Zg.ravel()], 1)
    gi = grid_idx(len(zs), len(ys))
    uv = np.stack([(Y.ravel() + 2.5) * 6, Zg.ravel() * 6], 1)
    m.add("Net", P, gi, uv)
    m.add("Net", P + [0.003, 0, 0], gi[:, [0, 2, 1]], uv)
    m.write("SM_Net")

def arch():
    m = Mesh()
    W, H, r = 9.0, 6.2, 0.55
    path = []
    for t in np.linspace(0, 1, 120):
        if t < 0.3:
            path.append((-W, 0, -0.3 + (H - 1.5 + 0.3) * t / 0.3))
        elif t < 0.7:
            a = np.pi * (t - 0.3) / 0.4
            path.append((-W * np.cos(a), 0, H - 1.5 + 1.5 * np.sin(a) * 0.9))
        else:
            path.append((W, 0, H - 1.5 - (H - 1.5 + 0.3) * (t - 0.7) / 0.3))
    path = np.array(path)
    rings = []
    th = np.linspace(0, 2 * np.pi, 24, endpoint=False)
    for i in range(len(path)):
        tng = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]; tng /= np.linalg.norm(tng)
        n1 = np.array([0, 1.0, 0]); n2 = np.cross(tng, n1); n2 /= np.linalg.norm(n2)
        puff = r * (1 + 0.06 * np.cos(i * 0.9))
        rings.append(path[i] + puff * (np.outer(np.cos(th), n1) + np.outer(np.sin(th), n2)))
    pos, idx = loft(rings)
    uv = np.stack([np.repeat(np.linspace(0, 12, len(path)), 24), np.tile(np.linspace(0, 1, 24), len(path))], 1)
    m.add("ArchTube", pos, fix_out(pos, idx), uv)
    bw, bz0, bz1 = W - 0.7, H - 2.6, H - 0.9
    # banner hangs under the tube; +Y faces the arriving skier, text runs along +X (track right)
    for yo, back in ((0.06, False), (-0.06, True)):
        bp = np.array([[-bw, yo, bz0], [bw, yo, bz0], [bw, yo, bz1], [-bw, yo, bz1]])
        bi = np.array([[0, 1, 2], [0, 2, 3]]) if not back else np.array([[0, 2, 1], [0, 3, 2]])
        buv = np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float)
        if back: buv[:, 0] = 1 - buv[:, 0]
        nrm = np.tile([0.0, -1.0 if back else 1.0, 0.0], (4, 1))
        m.add("Banner", bp, bi, buv, None, nrm)
    m.write("SM_Arch")

def quad():
    m = Mesh()
    p = np.array([[0, -0.5, -0.5], [0, 0.5, -0.5], [0, 0.5, 0.5], [0, -0.5, 0.5]], float)
    m.add("Spray", p, np.array([[0, 2, 1], [0, 3, 2]]), np.array([[0, 1], [1, 1], [1, 0], [0, 0]], float), nrm=np.tile([-1.0, 0, 0], (4, 1)))
    m.write("SM_SprayQuad")

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "trees"):
        for i, (h, sd) in enumerate(((11.5, 7), (8.5, 19), (14.5, 31))):
            spruce(f"SM_Spruce_{i}", h, sd)
    if which in ("all", "rocks"):
        for i in range(4):
            rock(f"SM_Rock_{i}", 100 + i * 7)
    if which in ("all", "gear"):
        ski(); boot(); helmet(); goggles(); pole()
    if which in ("all", "props"):
        marker(); net(); arch(); quad()
