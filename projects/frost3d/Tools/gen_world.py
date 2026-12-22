"""FROST 3D world generator: track centerline, terrain (detail / mid / far), jump, placements.
Run:  python -I Tools/gen_world.py
Writes Generated/*.glb, Generated/world.json, Generated/plan.png and Source/Frost/FrostTrackData.h
Units: meters, Unreal axes (X downhill, Y right, Z up). The header is written in centimeters."""
import sys, os, math, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from noise import fbm, ridged, smoothstep
from glb import write_glb
from PIL import Image

ROOT = r"C:\Frost3D"
OUT = os.path.join(ROOT, "Generated")
SRC = os.path.join(ROOT, "Source", "Frost")
T0 = time.time()
def log(*a): print(f"[{time.time()-T0:6.1f}s]", *a, flush=True)

# ------------------------------------------------------------------ track centerline
DS = 0.5
# (length m, heading change deg; + = right)
SEGS = [(28, 0), (36, 42), (44, -88), (22, 0), (38, 46), (26, 0), (26, 75), (30, -150), (34, 75), (24, 0), (22, 0), (55, 0)]
FINISH_S = 330.0
L = sum(l for l, _ in SEGS)
N = int(L / DS) + 1
S = np.arange(N) * DS
kap = np.zeros(N)
acc = 0.0
for l, dh in SEGS:
    m = (S >= acc) & (S < acc + l)
    kap[m] = math.radians(dh) / l
    acc += l
win = int(18 / DS)
kap = np.convolve(kap, np.ones(win) / win, mode="same")
HEAD = np.concatenate([[0.0], np.cumsum(kap[:-1]) * DS])
CX = np.concatenate([[0.0], np.cumsum(np.cos(HEAD[:-1])) * DS])
CY = np.concatenate([[0.0], np.cumsum(np.sin(HEAD[:-1])) * DS])
TX, TY = np.cos(HEAD), np.sin(HEAD)          # tangent
RX, RY = -np.sin(HEAD), np.cos(HEAD)         # right normal
WPTS = [(0, 8), (16, 11), (36, 14), (150, 13), (170, 14.5), (196, 14.5), (210, 12.5), (262, 12.5), (290, 15), (322, 18), (345, 26), (400, 28)]
HW = np.interp(S, *zip(*WPTS))

# ------------------------------------------------------------------ terrain functions
GX = [(-9000, -0.08), (-1500, -0.08), (-1150, 0.55), (-350, 0.45), (-80, 0.22), (15, 0.21), (55, 0.34), (170, 0.31),
      (255, 0.24), (300, 0.14), (335, 0.05), (450, 0.05), (540, 0.55), (1600, 0.5), (2600, 0.14), (3100, 0.0),
      (3500, -0.3), (6000, -0.42), (8500, -0.1), (12000, 0.05), (30000, 0.0)]
_xp = np.arange(-25000, 30000, 2.0)
_prof = -np.cumsum(np.interp(_xp, *zip(*GX))) * 2.0
_prof -= np.interp(0.0, _xp, _prof)

def H_macro(x, y):
    r = np.sqrt((x - 150) ** 2 + y ** 2)
    z = np.interp(x, _xp, _prof)
    bowl = smoothstep(-2500, -200, x) * (1 - smoothstep(900, 2600, x))
    z = z + 60 * (y / 360) ** 2 * bowl
    amp = 10 + 280 * smoothstep(250, 1600, r) + 1150 * smoothstep(1800, 6500, r)
    z = z + amp * (ridged(x / 2600, y / 2600, 7, seed=3) - 0.35)
    z = z + (3.5 + 55 * smoothstep(300, 2200, r)) * fbm(x / 190, y / 190, 4, seed=7)
    return z

def H_nat(x, y):
    return H_macro(x, y) + 2.6 * fbm(x / 70, y / 70, 4, seed=11)

# track heights follow the natural terrain, smoothed, always descending
zt = H_nat(CX, CY)
k = int(12 / DS); g = np.exp(-0.5 * (np.arange(-3 * k, 3 * k + 1) / k) ** 2); g /= g.sum()
zt = np.convolve(np.pad(zt, (3 * k, 3 * k), mode="edge"), g, mode="valid")
for i in range(1, N):
    minslope = 0.07 if S[i] < FINISH_S else 0.025
    zt[i] = min(zt[i], zt[i - 1] - DS * minslope)
zt = zt + 0.75 * np.exp(-((S - 118) / 4.5) ** 2)       # roller
zt = zt - 0.6 * np.exp(-((S - 300) / 7.0) ** 2)        # compression
ZT = zt - zt[0]                                      # start at z = 0
_zoff = zt[0]
BANK = np.clip(-kap * 7.0, -0.07, 0.07)

def track_interp(arr, s):
    return np.interp(s, S, arr)

# ------------------------------------------------------------------ nearest-centerline query
def nearest(px, py):
    """returns s (continuous), signed lateral d, effective distance to track (capped ends), index"""
    px = px.ravel(); py = py.ravel()
    out_i = np.empty(px.size, np.int64)
    step = 6000
    for a in range(0, px.size, step):
        dx = px[a:a + step, None] - CX[None, :]
        dy = py[a:a + step, None] - CY[None, :]
        out_i[a:a + step] = np.argmin(dx * dx + dy * dy, axis=1)
    i = out_i
    vx, vy = px - CX[i], py - CY[i]
    along = vx * TX[i] + vy * TY[i]
    d = vx * RX[i] + vy * RY[i]
    s = S[i] + np.clip(along, -DS / 2, DS / 2)
    over = np.where(i == 0, np.minimum(along, 0), np.where(i == N - 1, np.maximum(along, 0), 0.0))
    dist = np.hypot(d, over)
    return s, d, dist, i

# ------------------------------------------------------------------ detail terrain grid
RES = 0.5
X0 = math.floor(CX.min() - 100); X1 = math.ceil(CX.max() + 100)
Y0 = math.floor(CY.min() - 100); Y1 = math.ceil(CY.max() + 100)
nx = int((X1 - X0) / RES) + 1; ny = int((Y1 - Y0) / RES) + 1
gx = X0 + np.arange(nx) * RES; gy = Y0 + np.arange(ny) * RES
GXX, GYY = np.meshgrid(gx, gy)          # shape (ny, nx)
log(f"detail grid {nx}x{ny} = {nx*ny} verts, x[{X0},{X1}] y[{Y0},{Y1}]")
s_g, d_g, dist_g, i_g = nearest(GXX, GYY)
s_g = s_g.reshape(GXX.shape); d_g = d_g.reshape(GXX.shape); dist_g = dist_g.reshape(GXX.shape)
hw_g = track_interp(HW, s_g)
border = np.minimum.reduce([GXX - X0, X1 - GXX, GYY - Y0, Y1 - GYY])
bw = smoothstep(5, 40, border)
Hm = H_macro(GXX, GYY) - _zoff
Hn = Hm + bw * 2.6 * fbm(GXX / 70, GYY / 70, 4, seed=11)
micro = 0.38 * fbm(GXX / 6.5, GYY / 6.5, 3, seed=21) + 0.11 * fbm(GXX / 2.2, GYY / 2.2, 2, seed=22)
z_tr = track_interp(ZT, s_g) + track_interp(BANK, s_g) * d_g
t_edge = smoothstep(hw_g, hw_g + 16, dist_g)
t_off = smoothstep(hw_g + 1.0, hw_g + 6.0, dist_g)
berm = 0.24 * np.exp(-((dist_g - (hw_g + 0.75)) / 0.7) ** 2)
Z = np.where(bw >= 1, z_tr + (Hn - z_tr) * t_edge, z_tr + (Hn - z_tr) * np.maximum(t_edge, 1 - bw))
Z = Z + (berm + t_off * micro) * bw

def sample_grid(arr, x, y):
    fx = (np.asarray(x) - X0) / RES; fy = (np.asarray(y) - Y0) / RES
    ix = np.clip(np.floor(fx).astype(int), 0, nx - 2); iy = np.clip(np.floor(fy).astype(int), 0, ny - 2)
    tx = np.clip(fx - ix, 0, 1); ty = np.clip(fy - iy, 0, 1)
    a = arr[iy, ix] * (1 - tx) + arr[iy, ix + 1] * tx
    b = arr[iy + 1, ix] * (1 - tx) + arr[iy + 1, ix + 1] * tx
    return a * (1 - ty) + b * ty

# ------------------------------------------------------------------ the jump (kicker + shortcut over the hairpin island)
KICK_S = 186.0
KICK_H = 1.30          # lip height above the piste
KICK_LEN = 7.4         # ramp length
KICK_TURN = math.radians(0)     # aim (relative to track heading)
ki = int(KICK_S / DS)
hw_k = HW[ki]
KD = -(hw_k - 4.2)     # lateral position of kicker center (left side)
lip_x = CX[ki] + RX[ki] * KD; lip_y = CY[ki] + RY[ki] * KD
kh = HEAD[ki] + KICK_TURN
KDX, KDY = math.cos(kh), math.sin(kh)
# find where the flight line meets the piste again after the hairpin
u_land = None
for u in np.arange(18, 80, 0.5):
    px, py = lip_x + KDX * u, lip_y + KDY * u
    s_, d_, dist_, _ = nearest(np.array([px]), np.array([py]))
    if s_[0] > KICK_S + 25 and dist_[0] < track_interp(HW, s_)[0] - 3:
        u_land = u; s_land = s_[0]; break
if u_land is None:
    print("WARNING: flight line never meets the track"); u_land, s_land = 40.0, 0.0
U_END = u_land + 8.0
z_lipbase = sample_grid(Z, lip_x, lip_y)
z_lip = z_lipbase + KICK_H
z_end = sample_grid(Z, lip_x + KDX * U_END, lip_y + KDY * U_END)
D_total = z_lip - z_end
# Landing surface with constant "equivalent fall height" (McNeil): every launch speed lands softly
EFH = 0.9
V_N = math.sqrt(2 * 9.81 * EFH)
def lip_slope():
    """tangent of the ramp surface (piste + ramp) over the last metre before the lip, along the jump direction"""
    zz = []
    for q in (1.0, 0.0):
        base = float(sample_grid(Z, lip_x - KDX * q, lip_y - KDY * q))
        zz.append(base + KICK_H * ((KICK_LEN - q) / KICK_LEN) ** 1.75)
    return zz[1] - zz[0]
ALPHA = math.atan(lip_slope())      # real launch angle above horizontal
ALPHA = max(ALPHA, math.radians(4.0)); log(f"launch angle above horizontal: {math.degrees(ALPHA):.1f} deg")
LANE_SLOPE = 0.17
_pu, _pz = [1.0], [z_lip - 0.55]
while _pu[-1] < U_END:
    x, y = _pu[-1], _pz[-1] - z_lip
    if y >= x * math.tan(ALPHA) - 1e-3:
        th = 0.0
    else:
        v0sq = 9.81 * x * x / (2 * math.cos(ALPHA) ** 2 * (x * math.tan(ALPHA) - y))
        vx = math.sqrt(v0sq) * math.cos(ALPHA); vz = math.sqrt(v0sq) * math.sin(ALPHA) - 9.81 * x / vx
        V = math.hypot(vx, vz); phi = math.atan2(vz, vx)
        th = min(-0.03, max(phi, phi + math.asin(min(1.0, V_N / V))))
    _pu.append(x + 0.1); _pz.append(_pz[-1] + math.tan(th) * 0.1)
_pu = np.array(_pu); _pz = np.array(_pz)
def z_design(u):
    u = np.asarray(u, float)
    land = np.interp(u, _pu, _pz)
    lane = z_end + LANE_SLOPE * (U_END - u)
    k = 1.2
    zmax = np.maximum(land, lane)
    z = zmax + k * np.log(np.exp((land - zmax) / k) + np.exp((lane - zmax) / k))
    lipdrop = z_lip - 0.55 * smoothstep(0.0, 1.0, u)
    return np.where(u < 1.0, lipdrop, z)
u_kn = 1.2
log(f"jump: lip s={KICK_S} d={KD:.1f} u_land={u_land} (track s={s_land:.0f}) drop={D_total:.1f} m lane slope={LANE_SLOPE:.2f}")

# local coords of grid points in the jump frame
ju = (GXX - lip_x) * KDX + (GYY - lip_y) * KDY
jv = -(GXX - lip_x) * KDY + (GYY - lip_y) * KDX
# kicker ramp (on the piste, before the lip)
ramp_w = 2.4
r_u = np.clip((ju + KICK_LEN) / KICK_LEN, 0, 1)
ramp_prof = KICK_H * r_u ** 1.75 * ((ju <= 0) & (ju > -KICK_LEN))
side = 1 - smoothstep(ramp_w, ramp_w + 1.6, np.abs(jv))
backoff = 1 - smoothstep(0.0, 0.6, ju)       # ramp ends at the lip (back side handled by design profile)
Z = Z + ramp_prof * side * backoff
# corridor: table, knuckle, landing slope (core 5 m, blend to 11 m)
wcore = 5.0 + 0.09 * np.clip(ju, 0, 60)          # the landing lane widens with distance
core = 1 - smoothstep(wcore, wcore + 6.0, np.abs(jv))
wu = smoothstep(-0.2, 0.6, ju) * (1 - smoothstep(U_END - 2.0, U_END + 6.0, ju))
zd = z_design(np.clip(ju, 0, U_END + 6))
Z = Z + (zd - Z) * core * wu
in_corr = (np.abs(jv) < wcore + 6.0) & (ju > -KICK_LEN - 2) & (ju < U_END + 6)

# jump test: launch at several speeds and report landing
def simulate_jump(v0):
    pitch = ALPHA
    p = np.array([lip_x, lip_y, z_lip + 0.02]); v = np.array([KDX * v0 * math.cos(pitch), KDY * v0 * math.cos(pitch), v0 * math.sin(pitch)])
    dt = 0.004
    for _ in range(3000):
        sp = np.linalg.norm(v)
        a = np.array([0, 0, -9.81]) - v * sp * 0.0032
        v = v + a * dt; p = p + v * dt
        zg = sample_grid(Z, p[0], p[1])
        if p[2] <= zg:
            e = 0.25
            nxv = (sample_grid(Z, p[0] + e, p[1]) - sample_grid(Z, p[0] - e, p[1])) / (2 * e)
            nyv = (sample_grid(Z, p[0], p[1] + e) - sample_grid(Z, p[0], p[1] - e)) / (2 * e)
            n = np.array([-nxv, -nyv, 1.0]); n /= np.linalg.norm(n)
            u = (p[0] - lip_x) * KDX + (p[1] - lip_y) * KDY
            return u, -float(v @ n), math.degrees(pitch)
    return None
JUMP_TABLE = []
for v0 in (11, 14, 17, 20, 23, 25, 27, 29):
    r = simulate_jump(v0)
    JUMP_TABLE.append((v0, r))
    log(f"  launch {v0:4.1f} m/s ({v0*3.6:5.1f} km/h): land u={r[0]:5.1f} m  impact normal speed={r[1]:5.2f} m/s  pitch={r[2]:.1f}")

# ------------------------------------------------------------------ masks, normals
dzdy, dzdx = np.gradient(Z, RES)
slope = np.hypot(dzdx, dzdy)
piste = 1 - smoothstep(hw_g - 0.5, hw_g + 0.8, dist_g)
piste = np.maximum(piste, ((np.abs(jv) < 4.5) & (ju > -KICK_LEN - 1) & (ju < 0.5)).astype(float) * 0.0)
corr_piste = core * wu * smoothstep(0.5, 2, ju)        # shaped snow of the jump line counts as groomed
piste = np.maximum(piste, corr_piste * 0.85)
rockm = smoothstep(0.85, 1.25, slope + 0.25 * fbm(GXX / 9, GYY / 9, 3, seed=31)) * (1 - piste)
NRM = np.dstack([-dzdx, -dzdy, np.ones_like(Z)]); NRM /= np.linalg.norm(NRM, axis=2, keepdims=True)

# ------------------------------------------------------------------ mesh helpers
def grid_mesh(xs, ys, zs, nrm, uv0, uv1, col, keep_cell=None, uv2=None):
    h, w = zs.shape
    pos = np.dstack([xs, ys, zs]).reshape(-1, 3)
    ii = np.arange(h * w).reshape(h, w)
    a = ii[:-1, :-1].ravel(); b = ii[:-1, 1:].ravel(); c = ii[1:, 1:].ravel(); d = ii[1:, :-1].ravel()
    tri = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    if keep_cell is not None:
        kc = keep_cell.ravel()
        tri = np.concatenate([np.stack([a, b, c], 1)[kc], np.stack([a, c, d], 1)[kc]])
    used = np.unique(tri)
    remap = -np.ones(h * w, np.int64); remap[used] = np.arange(used.size)
    pr = dict(pos=pos[used], nrm=nrm.reshape(-1, 3)[used], uv0=uv0.reshape(-1, 2)[used], idx=remap[tri])
    pr["uv1"] = None if uv1 is None else uv1.reshape(-1, 2)[used]
    pr["col"] = None if col is None else col.reshape(-1, 4)[used]
    pr["uv2"] = None if uv2 is None else uv2.reshape(-1, 2)[used]
    return pr

TILE = 200
tiles = []
for ty in range(0, ny - 1, TILE):
    for tx in range(0, nx - 1, TILE):
        sl = (slice(ty, min(ty + TILE, ny - 1) + 1), slice(tx, min(tx + TILE, nx - 1) + 1))
        name = f"SM_Terrain_D_{ty//TILE}_{tx//TILE}"
        col = np.dstack([piste[sl], rockm[sl], np.zeros_like(Z[sl]), np.ones_like(Z[sl])])
        uv0 = np.dstack([GXX[sl] / 4.0, GYY[sl] / 4.0])
        uv1 = np.dstack([d_g[sl], s_g[sl]])
        uv2 = np.dstack([RX[i_g.reshape(GXX.shape)][sl], RY[i_g.reshape(GXX.shape)][sl]])
        pr = grid_mesh(GXX[sl], GYY[sl], Z[sl], NRM[sl], uv0, uv1, col, uv2=uv2)
        pr["material"] = "Snow"
        write_glb(os.path.join(OUT, name + ".glb"), [pr])
        tiles.append(name)
log(f"wrote {len(tiles)} detail tiles")

# mid ring (10 m) and far ring (100 m)
def ring_mesh(name, cx, cy, half, res, hole, lower):
    n = int(2 * half / res) + 1
    xs = cx - half + np.arange(n) * res; ys = cy - half + np.arange(n) * res
    XX, YY = np.meshgrid(xs, ys)
    ZZ = H_macro(XX, YY) - _zoff
    hx0, hx1, hy0, hy1 = hole
    inside = (XX > hx0) & (XX < hx1) & (YY > hy0) & (YY < hy1)
    ZZ = ZZ - lower * inside
    dy_, dx_ = np.gradient(ZZ, res)
    nrm = np.dstack([-dx_, -dy_, np.ones_like(ZZ)]); nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    sl_ = np.hypot(dx_, dy_)
    rock = smoothstep(0.75, 1.15, sl_ + 0.3 * fbm(XX / 140, YY / 140, 3, seed=33))
    forest = smoothstep(0.15, 0.45, fbm(XX / 220, YY / 220, 4, seed=41) + 0.3) * (1 - smoothstep(-60, 60, ZZ)) * (1 - smoothstep(0.5, 0.8, sl_))
    col = np.dstack([np.zeros_like(ZZ), rock, forest, np.ones_like(ZZ)])
    cxm = 0.25 * (XX[:-1, :-1] + XX[1:, 1:] + XX[:-1, 1:] + XX[1:, :-1]); cym = 0.25 * (YY[:-1, :-1] + YY[1:, 1:] + YY[:-1, 1:] + YY[1:, :-1])
    m = res * 1.5
    keep = ~((cxm > hx0 + m) & (cxm < hx1 - m) & (cym > hy0 + m) & (cym < hy1 - m))
    pr = grid_mesh(XX, YY, ZZ, nrm, np.dstack([XX / 50, YY / 50]), None, col, keep)
    pr["material"] = "Mountain"
    write_glb(os.path.join(OUT, name + ".glb"), [pr])
    log(f"wrote {name}: {pr['pos'].shape[0]} verts")
    return name
MID_C, MID_HALF = (150.0, 0.0), 2400.0
mid = ring_mesh("SM_Terrain_Mid", MID_C[0], MID_C[1], MID_HALF, 10.0, (X0 + 3, X1 - 3, Y0 + 3, Y1 - 3), 1.2)
far = ring_mesh("SM_Terrain_Far", MID_C[0], 0.0, 22000.0, 100.0,
                (MID_C[0] - MID_HALF + 250, MID_C[0] + MID_HALF - 250, -MID_HALF + 250, MID_HALF - 250), 18.0)

# ------------------------------------------------------------------ placements
rng = np.random.RandomState(1234)
def jitter_grid(x0, x1, y0, y1, sp):
    xs = np.arange(x0, x1, sp); ys = np.arange(y0, y1, sp)
    XX, YY = np.meshgrid(xs, ys)
    XX = XX + rng.uniform(-0.45, 0.45, XX.shape) * sp; YY = YY + rng.uniform(-0.45, 0.45, YY.shape) * sp
    return XX.ravel(), YY.ravel()

def jump_frame(x, y):
    return (x - lip_x) * KDX + (y - lip_y) * KDY, -(x - lip_x) * KDY + (y - lip_y) * KDX

trees = []   # x,y,z,yaw,scale,variant
px, py = jitter_grid(X0 + 4, X1 - 4, Y0 + 4, Y1 - 4, 3.6)
s_, d_, dist_, _ = nearest(px, py)
hw_ = track_interp(HW, s_)
forest = np.clip(0.62 + 0.8 * fbm(px / 55, py / 55, 3, seed=40), 0, 1)
u_, v_ = jump_frame(px, py)
corr = (np.abs(v_) < 8.5 + 0.10 * np.clip(u_, 0, 60)) & (u_ > -16) & (u_ < U_END + 32)
start_area = (px < 6) & (np.abs(py) < 16)
fin_area = (s_ > FINISH_S - 6) & (dist_ < hw_ + 10)
slope_p = sample_grid(slope, px, py); rock_p = sample_grid(rockm, px, py)
prob = forest * smoothstep(hw_ + 2.5, hw_ + 7.5, dist_) * (1 - rock_p) * (slope_p < 1.1)
prob = np.where(corr | start_area | fin_area, 0, prob)
keep = rng.uniform(size=px.size) < prob
for x, y in zip(px[keep], py[keep]):
    trees.append((x, y, float(sample_grid(Z, x, y)) - 0.35, rng.uniform(0, 360), rng.uniform(0.75, 1.35), rng.randint(0, 3)))
n_detail_trees = len(trees)
# mid-range forest (no collision)
px, py = jitter_grid(MID_C[0] - 800, MID_C[0] + 800, -800, 800, 8.5)
outside = ~((px > X0 + 2) & (px < X1 - 2) & (py > Y0 + 2) & (py < Y1 - 2))
px, py = px[outside], py[outside]
zz = H_macro(px, py) - _zoff
e = 2.0
sl_ = np.hypot(H_macro(px + e, py) - H_macro(px - e, py), H_macro(px, py + e) - H_macro(px, py - e)) / (2 * e)
forest = np.clip(0.5 + 0.9 * fbm(px / 90, py / 90, 3, seed=42), 0, 1)
prob = forest * 0.55 * (1 - smoothstep(120, 220, zz)) * (sl_ < 0.85) * (1 - smoothstep(600, 800, np.hypot(px - 150, py)))
keep = rng.uniform(size=px.size) < prob
for x, y, z in zip(px[keep], py[keep], zz[keep]):
    trees.append((x, y, z - 0.5, rng.uniform(0, 360), rng.uniform(0.8, 1.45), rng.randint(0, 3)))
log(f"trees: {n_detail_trees} near + {len(trees)-n_detail_trees} mid")

rocks = []   # x,y,z,yaw,pitch,roll,scale,variant
px, py = jitter_grid(X0 + 4, X1 - 4, Y0 + 4, Y1 - 4, 5.5)
s_, d_, dist_, _ = nearest(px, py)
hw_ = track_interp(HW, s_)
u_, v_ = jump_frame(px, py)
corr = (np.abs(v_) < 8.0 + 0.10 * np.clip(u_, 0, 60)) & (u_ > -16) & (u_ < U_END + 32)
rock_p = sample_grid(rockm, px, py)
prob = 0.75 * rock_p + 0.035 * smoothstep(hw_ + 4, hw_ + 9, dist_)
prob = np.where(corr | (dist_ < hw_ + 3.2), 0, prob)
keep = rng.uniform(size=px.size) < prob
for x, y, rp in zip(px[keep], py[keep], rock_p[keep]):
    sc = rng.uniform(0.5, 1.2) * (1 + 1.3 * rp)
    rocks.append((x, y, float(sample_grid(Z, x, y)) - 0.25 * sc, rng.uniform(0, 360), rng.uniform(-12, 12), rng.uniform(-12, 12), sc, rng.randint(0, 4)))
for k in range(9):   # dramatic boulders framing the jump corridor
    u = rng.uniform(6, u_land - 2); v = rng.choice([-1, 1]) * rng.uniform(11.5, 15)
    x = lip_x + KDX * u - KDY * v; y = lip_y + KDY * u + KDX * v
    sc = rng.uniform(1.4, 2.6)
    rocks.append((x, y, float(sample_grid(Z, x, y)) - 0.3 * sc, rng.uniform(0, 360), rng.uniform(-10, 10), rng.uniform(-10, 10), sc, rng.randint(0, 4)))
log(f"rocks: {len(rocks)}")

def in_jump_lane(x, y):
    u, v = jump_frame(np.array([x]), np.array([y]))
    return bool(-3 < u[0] < U_END + 14 and abs(v[0]) < 13)
markers = []   # x,y,z,yaw
for s0 in np.arange(10, FINISH_S, 11.0):
    i = int(s0 / DS)
    for sgn in (-1, 1):
        if sgn < 0 and 186 < s0 < 216:
            continue
        dd = sgn * (HW[i] + 0.6)
        x, y = CX[i] + RX[i] * dd, CY[i] + RY[i] * dd
        if in_jump_lane(x, y): continue
        markers.append((x, y, float(sample_grid(Z, x, y)) - 0.1, math.degrees(HEAD[i])))
nets = []      # x,y,z,yaw  (5 m segments on the outside of fast turns)
for s0 in np.arange(30, FINISH_S - 10, 5.0):
    i = int(s0 / DS)
    if abs(kap[i]) < 0.011:
        continue
    if 180 < s0 < 216:
        continue
    sgn = -1 if kap[i] > 0 else 1
    dd = sgn * (HW[i] + 2.4)
    x, y = CX[i] + RX[i] * dd, CY[i] + RY[i] * dd
    if in_jump_lane(x, y): continue
    nets.append((x, y, float(sample_grid(Z, x, y)) - 0.15, math.degrees(HEAD[i])))
log(f"markers {len(markers)} nets {len(nets)}")

# obstacles for gameplay collision (near-track trees + rocks)
obst = []
for (x, y, z, yaw, sc, v) in trees[:n_detail_trees]:
    s_, d_, dist_, _ = nearest(np.array([x]), np.array([y]))
    if dist_[0] < track_interp(HW, s_)[0] + 30:
        obst.append((x, y, z, 0.35 + 1.1 * sc, 6.0 * sc))
for (x, y, z, yaw, p, r, sc, v) in rocks:
    obst.append((x, y, z, 0.75 * sc, 1.1 * sc))

# ------------------------------------------------------------------ header for C++
def arr(name, vals, fmt="{:.1f}f"):
    body = ",".join(fmt.format(v) for v in vals)
    return f"static const float {name}[] = {{{body}}};\n"
step = int(1.0 / DS)
ii = np.arange(0, N, step)
cm = 100.0
h = ["#pragma once\n// Generated by Tools/gen_world.py - do not edit by hand.\n// Track centerline sampled every metre, units cm / radians, X downhill, Y right, Z up.\n",
     "namespace FrostData {\n",
     f"constexpr int TrackCount = {ii.size};\nconstexpr float TrackStep = 100.0f;\n",
     f"constexpr float FinishS = {FINISH_S*cm:.1f}f;\nconstexpr float KickerS = {KICK_S*cm:.1f}f;\nconstexpr float LandS = {s_land*cm:.1f}f;\n",
     f"constexpr float KickerX = {lip_x*cm:.1f}f; constexpr float KickerY = {lip_y*cm:.1f}f; constexpr float KickerYaw = {math.degrees(kh):.3f}f; constexpr float KickerZ = {z_lip*cm:.1f}f;\n",
     arr("TrackX", CX[ii] * cm), arr("TrackY", CY[ii] * cm), arr("TrackZ", ZT[ii] * cm),
     arr("TrackHeading", HEAD[ii], "{:.5f}f"), arr("TrackHalfWidth", HW[ii] * cm), arr("TrackCurv", kap[ii] / cm, "{:.8f}f"),
     "struct FTreeP { float X, Y, Z, Yaw, Scale; int V; };\n",
     f"constexpr int NumTrees = {len(trees)};\nconstexpr int NumNearTrees = {n_detail_trees};\n",
     "static const FTreeP Trees[] = {" + ",".join(f"{{{x*cm:.0f},{y*cm:.0f},{z*cm:.0f},{yw:.0f},{sc:.3f}f,{v}}}" for x, y, z, yw, sc, v in trees) + "};\n",
     "struct FRockP { float X, Y, Z, Yaw, Pitch, Roll, Scale; int V; };\n",
     f"constexpr int NumRocks = {len(rocks)};\n",
     "static const FRockP Rocks[] = {" + ",".join(f"{{{x*cm:.0f},{y*cm:.0f},{z*cm:.0f},{yw:.0f},{p:.0f},{r:.0f},{sc:.3f}f,{v}}}" for x, y, z, yw, p, r, sc, v in rocks) + "};\n",
     "struct FPropP { float X, Y, Z, Yaw; };\n",
     f"constexpr int NumMarkers = {len(markers)};\nstatic const FPropP Markers[] = {{" + ",".join(f"{{{x*cm:.0f},{y*cm:.0f},{z*cm:.0f},{yw:.1f}f}}" for x, y, z, yw in markers) + "};\n",
     f"constexpr int NumNets = {len(nets)};\nstatic const FPropP Nets[] = {{" + ",".join(f"{{{x*cm:.0f},{y*cm:.0f},{z*cm:.0f},{yw:.1f}f}}" for x, y, z, yw in nets) + "};\n",
     "struct FObstacle { float X, Y, Z, R, H; };\n",
     f"constexpr int NumObstacles = {len(obst)};\nstatic const FObstacle Obstacles[] = {{" + ",".join(f"{{{x*cm:.0f},{y*cm:.0f},{z*cm:.0f},{r*cm:.0f},{hh*cm:.0f}}}" for x, y, z, r, hh in obst) + "};\n",
     "static const TCHAR* TerrainTiles[] = {" + ",".join(f'TEXT("{t}")' for t in tiles + [mid, far]) + "};\n",
     f"constexpr int NumTerrainTiles = {len(tiles)+2};\n",
     "}\n"]
open(os.path.join(SRC, "FrostTrackData.h"), "w").write("".join(h))
json.dump({"tiles": tiles, "mid": mid, "far": far, "zoff": float(_zoff), "jump": JUMP_TABLE,
           "detail_bbox": [X0, X1, Y0, Y1], "finish": FINISH_S, "s_land": float(s_land)},
          open(os.path.join(OUT, "world.json"), "w"), indent=1, default=float)

# ------------------------------------------------------------------ plan image (hillshade + overlays)
sh = np.clip(0.5 + 0.5 * (NRM[..., 0] * -0.5 + NRM[..., 1] * 0.4 + NRM[..., 2] * 0.75), 0, 1)
img = np.dstack([sh, sh, sh]) * 230
img[..., 2] += piste * 25
img[..., 0] += rockm * 40
img = np.clip(img, 0, 255).astype(np.uint8)
im = Image.fromarray(img[::-1] if False else img).resize((nx // 2, ny // 2))
from PIL import ImageDraw
dr = ImageDraw.Draw(im)
def P(x, y): return ((x - X0) / RES / 2, (y - Y0) / RES / 2)
for (x, y, *_r) in trees[:n_detail_trees]:
    a, b = P(x, y); dr.ellipse([a - 1.5, b - 1.5, a + 1.5, b + 1.5], fill=(20, 90, 40))
for r in rocks:
    a, b = P(r[0], r[1]); dr.ellipse([a - 2, b - 2, a + 2, b + 2], fill=(120, 80, 60))
dr.line([P(CX[i], CY[i]) for i in range(0, N, 4)], fill=(255, 0, 0), width=1)
dr.line([P(lip_x, lip_y), P(lip_x + KDX * u_land, lip_y + KDY * u_land)], fill=(255, 160, 0), width=2)
for s0 in range(0, int(L), 50):
    i = int(s0 / DS); a, b = P(CX[i], CY[i]); dr.text((a + 3, b - 10), str(s0), fill=(0, 0, 0))
im.save(os.path.join(OUT, "plan.png"))
prof = ZT[::int(10/DS)]
log("track z every 10 m:", " ".join(f"{v:.0f}" for v in prof))
log("done")
