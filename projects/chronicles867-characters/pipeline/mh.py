"""MakeHuman CC0 data -> posed human with linear morphs. Runs inside Blender's python (numpy only).
Units: metres, Y up, character faces +Z (same convention as the game's forge.glb)."""
import gzip, json, os, glob
import numpy as np

DL = os.environ['CH_DL']
D = DL + '/mpfb/data'
SYS = DL + '/makehuman_system_assets_cc0'
T = D + '/targets'

def load_obj(path):
    v, vt, faces, groups = [], [], [], []
    g = ''
    with open(path, encoding='utf-8', errors='ignore') as f:
        for ln in f:
            p = ln.split()
            if not p: continue
            if p[0] == 'v': v.append([float(x) for x in p[1:4]])
            elif p[0] == 'vt': vt.append([float(x) for x in p[1:3]])
            elif p[0] == 'g': g = p[1] if len(p) > 1 else ''
            elif p[0] == 'f':
                faces.append([tuple(int(i) - 1 if i else -1 for i in (c.split('/') + [''])[:2]) for c in p[1:]])
                groups.append(g)
    return np.array(v), np.array(vt) if vt else np.zeros((0, 2)), faces, groups

BASE, BASE_VT, BASE_F, BASE_G = load_obj(D + '/3dobjs/base.obj')
NV = len(BASE)
_cache = {}
def target(rel):
    if rel not in _cache:
        d = np.zeros((NV, 3))
        with gzip.open(f'{T}/{rel}.target.gz', 'rt') as f:
            for ln in f:
                p = ln.split()
                if len(p) == 4 and p[0][0] != '#': d[int(p[0])] = [float(x) for x in p[1:]]
        _cache[rel] = d
    return _cache[rel]
def has(rel): return os.path.exists(f'{T}/{rel}.target.gz')

def lerp3(v, lo, mid, hi):
    return {k: w for k, w in (((lo, 1 - 2 * v), (mid, 2 * v)) if v < .5 else ((mid, 2 - 2 * v), (hi, 2 * v - 1))) if w > 1e-6}

def human(gender='male', age='young', muscle=.5, weight=.5, race=None, prop=.6, height=.5, bust=.5, extra=None):
    """raw decimetre vertices. age: name or dict of weights"""
    race = race or {'caucasian': 1}
    ages = age if isinstance(age, dict) else {age: 1}
    v = BASE.copy()
    for a, aw in ages.items():
        for r, rw in race.items(): v += aw * rw * target(f'macrodetails/{r}-{gender}-{a}')
        for m, mw in lerp3(muscle, 'minmuscle', 'averagemuscle', 'maxmuscle').items():
            for w, ww in lerp3(weight, 'minweight', 'averageweight', 'maxweight').items():
                k = aw * mw * ww
                v += k * target(f'macrodetails/universal-{gender}-{a}-{m}-{w}')
                for h, hw in lerp3(height, 'minheight', '', 'maxheight').items():
                    if h and has(p := f'macrodetails/height/{gender}-{a}-{m}-{w}-{h}'): v += k * hw * target(p)
                for q, qw in lerp3(prop, 'uncommonproportions', '', 'idealproportions').items():
                    if q and has(p := f'macrodetails/proportions/{gender}-{a}-{m}-{w}-{q}'): v += k * qw * target(p)
                if gender == 'female':
                    for c, cw in lerp3(bust, 'mincup', '', 'maxcup').items():
                        if c and has(p := f'breast/female-{a}-{m}-{w}-{c}-averagefirmness'): v += k * cw * target(p)
    for rel, w in (extra or {}).items(): v += w * target(rel)
    return v

# ---------- rig
RIG = json.load(open(D + '/rigs/standard/rig.game_engine.json'))
RIG = RIG.get('bones', RIG)
_w = json.load(open(D + '/rigs/standard/weights.game_engine.json'))['weights']
ORDER = []
def _visit(p):
    for n, b in RIG.items():
        if b['parent'] == p: ORDER.append(n); _visit(n)
_visit('')
PARENT = [ORDER.index(RIG[n]['parent']) if RIG[n]['parent'] else -1 for n in ORDER]
GROUP_V = {}
for f, g in zip(BASE_F, BASE_G): GROUP_V.setdefault(g, set()).update(i for i, _ in f)
GROUP_V = {k: sorted(s) for k, s in GROUP_V.items()}
W = np.zeros((NV, len(ORDER)))
for n, lst in _w.items():
    for i, w in lst: W[int(i), ORDER.index(n)] = w
# eye balls follow the head completely
for g in ('helper-l-eye', 'helper-r-eye'):
    W[GROUP_V[g]] = 0; W[GROUP_V[g], ORDER.index('head')] = 1
s = W.sum(1); W[s < 1e-6, ORDER.index('Root')] = 1; W /= W.sum(1, keepdims=True)

def _pt(v, spec):
    st = spec['strategy']
    if st == 'CUBE': return v[GROUP_V[spec['cube_name']]].mean(0)
    if st == 'VERTEX': return v[spec['vertex_index']]
    return v[spec['vertex_indices']].mean(0)
def joints(v): return np.array([_pt(v, RIG[n]['head']) for n in ORDER])

def rot(axis, deg):
    a = np.asarray(axis, float); a /= np.linalg.norm(a); t = np.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K
# relaxed stance: arms hang down, legs slightly closer
POSE = {'upperarm_l': rot((0, 0, 1), -25), 'upperarm_r': rot((0, 0, 1), 25),
        'lowerarm_l': rot((0, 0, 1), -9), 'lowerarm_r': rot((0, 0, 1), 9),
        'thigh_l': rot((0, 0, 1), -2.2), 'thigh_r': rot((0, 0, 1), 2.2)}
def pose(v):
    """linear blend skinning into the stance; returns verts, joint positions (dm)"""
    J = joints(v); R = [None] * len(ORDER); P = np.zeros_like(J)
    for i, n in enumerate(ORDER):
        p = PARENT[i]; r = POSE.get(n, np.eye(3))
        if p < 0: R[i] = r; P[i] = J[i]
        else: R[i] = R[p] @ r; P[i] = P[p] + R[p] @ (J[i] - J[p])
    A = np.stack(R)
    off = P - np.einsum('bij,bj->bi', A, J)
    M = np.einsum('vb,bij->vij', W, A); o = W @ off
    return np.einsum('vij,vj->vi', M, v) + o, P
_FEET = sorted(set(np.where(W[:, ORDER.index('ball_l')] > .3)[0]) & set(GROUP_V['body']))
def build(**kw):
    v, J = pose(human(**kw)); g = v[_FEET, 1].min()
    v[:, 1] -= g; J[:, 1] -= g
    return v * .1, J * .1

# ---------- mhclo proxies (eyes, brows, lashes)
def load_clo(path):
    refs, scale, objf, on = [], {}, None, False
    for ln in open(path, encoding='utf-8', errors='ignore'):
        p = ln.split()
        if not p or p[0].startswith('#'): continue
        if p[0] == 'obj_file': objf = p[1]
        elif p[0] in ('x_scale', 'y_scale', 'z_scale'): scale[p[0][0]] = (int(p[1]), int(p[2]), float(p[3]))
        elif p[0] == 'verts': on = True
        elif on:
            try: float(p[0])
            except ValueError: break
            refs.append([float(x) for x in p] if len(p) >= 9 else [float(p[0])] * 3 + [1, 0, 0, 0, 0, 0])
    _, vt, f, _ = load_obj(os.path.join(os.path.dirname(path), objf))
    r = np.array(refs)
    return dict(idx=r[:, :3].astype(int), w=r[:, 3:6], off=r[:, 6:9], scale=scale, vt=vt, f=f)
def fit_clo(c, v):  # v metres
    s = np.array([abs(v[c['scale'][a][0]][i] - v[c['scale'][a][1]][i]) / c['scale'][a][2] if a in c['scale'] else .1 for i, a in enumerate('xyz')])
    return np.einsum('ij,ijk->ik', c['w'], v[c['idx']]) + c['off'] * s

# ---------- mesh helpers
def tri(faces):
    o = []
    for f in faces:
        for k in range(1, len(f) - 1): o.append((f[0], f[k], f[k + 1]))
    return o
def split(faces):
    """(v,vt) corners -> vertex map, uv map, index list"""
    m, vi, ti, idx = {}, [], [], []
    for t in tri(faces):
        for c in t:
            if c not in m: m[c] = len(vi); vi.append(c[0]); ti.append(c[1])
            idx.append(m[c])
    return np.array(vi), np.array(ti), np.array(idx, np.int32).reshape(-1, 3)
def normals(v, faces):
    n = np.zeros_like(v); a, b, c = v[faces[:, 0]], v[faces[:, 1]], v[faces[:, 2]]
    fn = np.cross(b - a, c - a)
    for k in range(3): np.add.at(n, faces[:, k], fn)
    l = np.linalg.norm(n, axis=1, keepdims=True); l[l < 1e-12] = 1
    return n / l
BODY_F = [f for f, g in zip(BASE_F, BASE_G) if g == 'body']
BODY_T = np.array([[c[0] for c in t] for t in tri(BODY_F)], np.int32)

# ---------- morph catalogue
def pair(d, n, a='decr', b='incr'): return [(f'{n}-{a}', [f'{d}/{n}-{a}']), (f'{n}-{b}', [f'{d}/{n}-{b}'])]
def lr(d, n, a='decr', b='incr'): return [(f'{n}-{x}', [f'{d}/l-{n}-{x}', f'{d}/r-{n}-{x}']) for x in (a, b)]
FACE = [(f'head-{s}', [f'head/head-{s}']) for s in 'oval round square rectangular triangular invertedtriangular diamond'.split()]
for n in 'head-fat head-scale-horiz head-scale-vert head-scale-depth head-back-scale-depth'.split(): FACE += pair('head', n)
for n in 'forehead-nubian forehead-scale-vert forehead-temple'.split(): FACE += pair('forehead', n)
FACE += pair('forehead', 'forehead-trans', 'backward', 'forward')
for n in 'eye-bag eye-height2 eye-scale'.split(): FACE += lr('eyes', n)
FACE += lr('eyes', 'eye-corner1', 'down', 'up') + lr('eyes', 'eye-corner2', 'down', 'up') + lr('eyes', 'eye-epicanthus', 'in', 'out')
FACE += lr('eyes', 'eye-eyefold', 'down', 'up') + lr('eyes', 'eye-eyefold', 'concave', 'convex') + lr('eyes', 'eye-trans', 'in', 'out') + lr('eyes', 'eye-trans', 'down', 'up') + lr('eyes', 'eye-push1', 'in', 'out')
for n in 'nose-flaring nose-greek nose-hump nose-nostrils-width nose-point-width nose-scale-depth nose-scale-vert nose-scale-horiz nose-septumangle nose-volume nose-width1 nose-width2 nose-width3'.split(): FACE += pair('nose', n)
FACE += pair('nose', 'nose-curve', 'concave', 'convex') + pair('nose', 'nose-point', 'down', 'up') + pair('nose', 'nose-base', 'down', 'up') + pair('nose', 'nose-compression', 'compress', 'uncompress') + pair('nose', 'nose-trans', 'down', 'up')
for n in 'mouth-cupidsbow mouth-lowerlip-height mouth-lowerlip-volume mouth-upperlip-height mouth-upperlip-volume mouth-scale-horiz mouth-philtrum-volume'.split(): FACE += pair('mouth', n)
FACE += pair('mouth', 'mouth-angles', 'down', 'up') + pair('mouth', 'mouth-trans', 'down', 'up') + pair('mouth', 'mouth-trans', 'backward', 'forward') + pair('mouth', 'mouth-laugh-lines', 'in', 'out')
for n in 'chin-bones chin-cleft chin-height chin-jaw-drop chin-prognathism chin-prominent chin-width'.split(): FACE += pair('chin', n)
FACE += [('chin-triangle', ['chin/chin-triangle'])]
for n in 'cheek-bones cheek-inner cheek-volume'.split(): FACE += lr('cheek', n)
for n in 'ear-scale ear-wing ear-lobe'.split(): FACE += lr('ears', n)
FACE += pair('eyebrows', 'eyebrows-angle', 'down', 'up') + pair('eyebrows', 'eyebrows-trans', 'down', 'up') + pair('eyebrows', 'eyebrows-trans', 'backward', 'forward')
FACE += pair('neck', 'neck-scale-horiz') + pair('neck', 'neck-double')
FACE = [(n, r) for n, r in FACE if all(has(x) for x in r)]

BASES = {'m': dict(gender='male', muscle=.58, weight=.5, prop=.7), 'f': dict(gender='female', muscle=.45, weight=.5, prop=.7, bust=.45)}
MACRO = {'old': dict(age='old'), 'child': dict(age='child', muscle=.5), 'baby': dict(age='baby', muscle=.5),
         'african': dict(race={'african': 1}), 'asian': dict(race={'asian': 1}),
         'muscle': dict(muscle=1.), 'slim': dict(muscle=.1), 'fat': dict(weight=1.), 'thin': dict(weight=.05)}
TORSO = [('shoulders', ['torso/torso-vshape-incr']), ('hips', ['torso/torso-vshape-decr'])]
BODY_MORPHS = list(MACRO) + [n for n, _ in TORSO]
FACE_NAMES = [n for n, _ in FACE]
def configs(sex):
    b = BASES[sex]; yield 'base', dict(b)
    for n, d in MACRO.items(): yield n, {**b, **d}
    for n, r in TORSO + FACE: yield n, {**b, 'extra': {x: 1 for x in r}}
def morphset(sex):
    """dict name -> (verts, joints) absolute"""
    return {n: build(**c) for n, c in configs(sex)}
