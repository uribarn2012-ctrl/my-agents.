// The map: a flat parchment map drawn on a 2D canvas.
//
//   drawMap(ctx, state, camera, view?)   draw everything (cached political layer + live armies on top)
//   provinceAt(state, worldX, worldY)    which province is under a world point (pure, no DOM)
//
// The political layer (sea, coast, province colours, borders, lettering) is drawn into an offscreen
// canvas and redrawn only when the camera moves or the map changes hands; every frame in between is a
// single blit plus the few moving things (armies, sieges, selection). Provinces outside the screen are skipped.
import { provinceLabel } from '../sim/events.js';
import { MARCH_BASE_DAYS, MARCH_TERRAIN_DAYS, siegeDays } from '../sim/military.js';
import { areAllied, atWar, truceUntil } from '../sim/diplomacy.js';
import { worldToScreen } from './camera.js';
import { describeArmy } from './format.js';

export const PAPER = '#e9dcbb';
export const INK = '#2b1b0c';
const SEA = '#b9c7bd';
const NO_OWNER = '#8d8676';
export const MAP_FONT = '"David", "Frank Ruhl Libre", "FrankRuehl", "Narkisim", "Times New Roman", serif';

// ---------------------------------------------------------------- pure helpers

/** [r, g, b] of '#rgb' / '#rrggbb'; mid grey for anything else. */
export function hexToRgb(hex) {
  if (typeof hex !== 'string') return [128, 128, 128];
  let m = /^#?([0-9a-f]{6})$/i.exec(hex);
  if (m) { const n = parseInt(m[1], 16); return [n >> 16, (n >> 8) & 255, n & 255]; }
  m = /^#?([0-9a-f]{3})$/i.exec(hex);
  if (m) return [...m[1]].map(ch => parseInt(ch + ch, 16));
  return [128, 128, 128];
}

const toHex = rgb => '#' + rgb.map(v => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, '0')).join('');

/** Mix two colours: t = 0 gives `a`, t = 1 gives `b`. */
export function mixHex(a, b, t) {
  const A = hexToRgb(a), B = hexToRgb(b);
  return toHex(A.map((v, i) => v + (B[i] - v) * t));
}

const fillCache = new Map();
/** A state's colour as old ink on paper: washed towards the parchment and a little greyed. */
export function inkWash(hex) {
  let out = fillCache.get(hex);
  if (out) return out;
  const [r, g, b] = hexToRgb(hex);
  const grey = 0.3 * r + 0.59 * g + 0.11 * b;
  const soft = [r, g, b].map(v => v + (grey - v) * 0.22);
  out = mixHex(toHex(soft), PAPER, 0.4);
  fillCache.set(hex, out);
  return out;
}

/** The map colour of whoever owns land: `ownerId` is a state id (unknown or empty: neutral grey). */
export function fillFor(state, ownerId) {
  const st = ownerId ? state?.states?.[ownerId] : null;
  return inkWash(st?.color ?? NO_OWNER);
}

/** White or dark ink, whichever reads better on the colour. */
export function contrastOn(hex) {
  const [r, g, b] = hexToRgb(hex);
  return 0.3 * r + 0.59 * g + 0.11 * b > 140 ? '#1d1208' : '#fff8e6';
}

const EDGE_EPS = 1e-7;

/** Is the point inside the polygon ([[x, y], ...])? A point on an edge or a corner counts as inside. */
export function pointInPolygon(poly, x, y) {
  if (!Array.isArray(poly) || poly.length < 3 || !Number.isFinite(x) || !Number.isFinite(y)) return false;
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0], yi = poly[i][1], xj = poly[j][0], yj = poly[j][1];
    // on this edge?
    const cross = (x - xi) * (yj - yi) - (y - yi) * (xj - xi);
    if (Math.abs(cross) <= EDGE_EPS * (1 + Math.abs(xj - xi) + Math.abs(yj - yi))
      && x >= Math.min(xi, xj) - EDGE_EPS && x <= Math.max(xi, xj) + EDGE_EPS
      && y >= Math.min(yi, yj) - EDGE_EPS && y <= Math.max(yi, yj) + EDGE_EPS) return true;
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
}

const geoCache = new WeakMap(); // state.provinces -> geometry (polygons never change during a game)

function buildGeometry(provs) {
  const list = [];
  const byId = {};
  for (const p of Object.values(provs)) {
    const poly = p?.polygon;
    if (!Array.isArray(poly) || poly.length < 3) continue;
    let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
    for (const [x, y] of poly) {
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    }
    const g = { id: p.id, poly, minX, minY, maxX, maxY, cx: p.x ?? (minX + maxX) / 2, cy: p.y ?? (minY + maxY) / 2 };
    list.push(g);
    byId[p.id] = g;
  }
  return { list, byId, edges: null };
}

/** Bounding boxes and centres of all provinces (cached per game). */
export function geometryOf(state) {
  const provs = state?.provinces;
  if (!provs || typeof provs !== 'object') return { list: [], byId: {}, edges: [] };
  let geo = geoCache.get(provs);
  if (!geo) { geo = buildGeometry(provs); geoCache.set(provs, geo); }
  return geo;
}

function hit(geo, x, y, skipId = null) {
  for (const g of geo.list) {
    if (g.id === skipId || x < g.minX || x > g.maxX || y < g.minY || y > g.maxY) continue;
    if (pointInPolygon(g.poly, x, y)) return g.id;
  }
  return null;
}

/** The province under a world point, or null (sea, off the map). On a shared edge: the first of the two. */
export function provinceAt(state, worldX, worldY) {
  if (!Number.isFinite(worldX) || !Number.isFinite(worldY)) return null;
  return hit(geometryOf(state), worldX, worldY);
}

/**
 * Every polygon edge once, with the province on each side (`b` null = coast). Polygons that share an
 * edge exactly are matched by their corner points; the rest are matched by probing just across the line.
 */
function edgesOf(geo) {
  if (geo.edges) return geo.edges;
  const map = new Map();
  for (const g of geo.list) {
    const P = g.poly;
    for (let i = 0; i < P.length; i++) {
      const p = P[i], q = P[(i + 1) % P.length];
      const kp = p[0] + ',' + p[1], kq = q[0] + ',' + q[1];
      const key = kp < kq ? kp + '|' + kq : kq + '|' + kp;
      const e = map.get(key);
      if (e) { if (e.b === null && e.a !== g.id) e.b = g.id; }
      else map.set(key, { x1: p[0], y1: p[1], x2: q[0], y2: q[1], a: g.id, b: null });
    }
  }
  const edges = [...map.values()];
  for (const e of edges) {
    if (e.b !== null) continue;
    const mx = (e.x1 + e.x2) / 2, my = (e.y1 + e.y2) / 2;
    const dx = e.x2 - e.x1, dy = e.y2 - e.y1, len = Math.hypot(dx, dy) || 1;
    const nx = -dy / len * 1.2, ny = dx / len * 1.2;
    e.b = hit(geo, mx + nx, my + ny, e.a) ?? hit(geo, mx - nx, my - ny, e.a);
  }
  geo.edges = edges;
  return edges;
}

/** Days a march or a siege takes in all, to show how far along an army is. */
function journeyDays(state, army) {
  const target = state.provinces[army.targetProvinceId];
  if (!target) return 1;
  if (army.sieging) return Math.max(army.daysLeft, siegeDays(state, army, target), 1);
  return Math.max(army.daysLeft, MARCH_BASE_DAYS + (MARCH_TERRAIN_DAYS[target.terrain] ?? 0), 1);
}

const unitTotal = u => Object.values(u || {}).reduce((s, n) => s + n, 0);

/**
 * Where every army banner stands on the screen (pure: used both for drawing and for clicks).
 * Idle armies of one state on one province share a banner; marching and besieging armies get their own.
 * @returns {Array<{kind:'idle'|'march'|'siege'|'raid', stateId, armyIds:string[], count:number, sx:number, sy:number,
 *   provinceId:string, targetId?:string, progress?:number, daysLeft?:number, mine:boolean, hostile:boolean, tx?:number, ty?:number, fx?:number, fy?:number}>}
 */
export function armyMarkers(state, camera, view = {}) {
  const geo = geometryOf(state);
  const me = view.playerId ?? null;
  const out = [];
  const groups = new Map();
  for (const id of Object.keys(state.armies ?? {}).sort()) {
    const a = state.armies[id];
    const count = unitTotal(a.units);
    const here = geo.byId[a.provinceId];
    if (!here || count <= 0) continue;
    const mine = a.stateId === me;
    const hostile = !!me && !mine && (atWar(state, me, a.stateId) || !!state.states[a.stateId]?.pseudo);
    const target = a.targetProvinceId ? geo.byId[a.targetProvinceId] : null;
    if (!target) {
      const key = a.provinceId + '|' + a.stateId;
      let g = groups.get(key);
      if (!g) { g = { kind: 'idle', stateId: a.stateId, armyIds: [], count: 0, provinceId: a.provinceId, wx: here.cx, wy: here.cy, mine, hostile }; groups.set(key, g); out.push(g); }
      g.armyIds.push(id); g.count += count;
      continue;
    }
    const total = journeyDays(state, a);
    const progress = Math.max(0, Math.min(1, 1 - a.daysLeft / total));
    const m = { stateId: a.stateId, armyIds: [id], count, provinceId: a.provinceId, targetId: a.targetProvinceId, daysLeft: a.daysLeft, progress, mine, hostile };
    if (target === here) { m.kind = 'raid'; m.wx = here.cx; m.wy = here.cy; }
    else {
      m.kind = a.sieging ? 'siege' : 'march';
      const t = a.sieging ? 0.72 : progress * 0.72;
      m.wx = here.cx + (target.cx - here.cx) * t; m.wy = here.cy + (target.cy - here.cy) * t;
      m.fromW = [here.cx, here.cy]; m.toW = [target.cx, target.cy];
    }
    out.push(m);
  }
  // several banners standing on the same province are spread side by side
  const perProv = {};
  for (const m of out) if (m.kind === 'idle' || m.kind === 'raid') (perProv[m.provinceId] ??= []).push(m);
  for (const m of out) {
    [m.sx, m.sy] = worldToScreen(camera, m.wx, m.wy);
    const row = perProv[m.provinceId];
    if ((m.kind === 'idle' || m.kind === 'raid') && row.length > 1) m.sx += (row.indexOf(m) - (row.length - 1) / 2) * 24;
    if (m.fromW) { [m.fx, m.fy] = worldToScreen(camera, ...m.fromW); [m.tx, m.ty] = worldToScreen(camera, ...m.toW); }
    else if (m.kind === 'raid') { m.tx = m.sx; m.ty = m.sy; }
  }
  return out;
}

/** The army banner under a screen point (the player's own first), or null. */
export function armyAt(state, camera, view, sx, sy) {
  let best = null, bestD = 18 * 18;
  for (const m of armyMarkers(state, camera, view)) {
    const d = (m.sx + 8 - sx) ** 2 + (m.sy - 12 - sy) ** 2;
    const score = d - (m.mine ? 60 : 0);
    if (d < 20 * 20 && score < bestD) { best = m; bestD = score; }
  }
  return best;
}

// ---------------------------------------------------------------- lettering of realms

const labelCache = new WeakMap(); // state.provinces -> {sig, labels}

/** One label per living realm: laid along the long axis of its biggest connected piece of land. */
function realmLabels(state, sig) {
  const cached = labelCache.get(state.provinces);
  if (cached && cached.sig === sig) return cached.labels;
  const geo = geometryOf(state);
  const seen = new Set();
  const best = {}; // stateId -> biggest component
  for (const g of geo.list) {
    if (seen.has(g.id)) continue;
    const owner = state.provinces[g.id].owner;
    const comp = [];
    const stack = [g.id];
    seen.add(g.id);
    while (stack.length) {
      const id = stack.pop();
      comp.push(geo.byId[id]);
      for (const n of state.provinces[id].landNeighbours ?? []) {
        if (seen.has(n) || !geo.byId[n] || state.provinces[n].owner !== owner) continue;
        seen.add(n); stack.push(n);
      }
    }
    if (owner && (!best[owner] || comp.length > best[owner].length)) best[owner] = comp;
  }
  const labels = [];
  for (const [id, comp] of Object.entries(best)) {
    const st = state.states[id];
    if (!st || st.eliminated) continue;
    const text = String(st.name ?? id).replace(/\s*\(.*?\)\s*/g, ' ').trim();
    let mx = 0, my = 0;
    for (const g of comp) { mx += g.cx; my += g.cy; }
    mx /= comp.length; my /= comp.length;
    let sxx = 0, syy = 0, sxy = 0;
    for (const g of comp) { const dx = g.cx - mx, dy = g.cy - my; sxx += dx * dx; syy += dy * dy; sxy += dx * dy; }
    let angle = comp.length > 2 ? 0.5 * Math.atan2(2 * sxy, sxx - syy) : 0;
    angle = Math.max(-0.6, Math.min(0.6, angle)); // lettering never stands on its side
    const ux = Math.cos(angle), uy = Math.sin(angle);
    let lo = 0, hi = 0, lo2 = 0, hi2 = 0;
    for (const g of comp) {
      const hw = (g.maxX - g.minX) / 2, hh = (g.maxY - g.minY) / 2;
      const along = (g.cx - mx) * ux + (g.cy - my) * uy, across = -(g.cx - mx) * uy + (g.cy - my) * ux;
      lo = Math.min(lo, along - hw * 0.8); hi = Math.max(hi, along + hw * 0.8);
      lo2 = Math.min(lo2, across - hh * 0.8); hi2 = Math.max(hi2, across + hh * 0.8);
    }
    const along = hi - lo, across = hi2 - lo2;
    const n = Math.max(3, text.length);
    const size = Math.min(along / (n * 0.66), across * 0.42, 150);
    const spacing = Math.max(0, Math.min(size * 0.9, (along * 0.78 - n * size * 0.56) / n));
    labels.push({ id, text, x: mx + ux * (lo + hi) / 2, y: my + uy * (lo + hi) / 2, angle, size, spacing, provinces: comp.length });
  }
  labels.sort((a, b) => b.size - a.size);
  labelCache.set(state.provinces, { sig, labels });
  return labels;
}

// ---------------------------------------------------------------- canvas side (browser only)

function makeCanvas(w, h) {
  if (typeof OffscreenCanvas !== 'undefined') return new OffscreenCanvas(w, h);
  const c = document.createElement('canvas');
  c.width = w; c.height = h;
  return c;
}

/** A tiny repeatable random source for textures (looks only: never touches the game). */
function grain(seed) {
  let a = seed >>> 0;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

const tiles = {};
function tile(name) {
  if (tiles[name]) return tiles[name];
  const rnd = grain(name.length * 7919 + 13);
  let c;
  if (name === 'paper') { // warm paper: fibres, specks and a few faint stains; drawn so the tile repeats without seams
    const S = 320;
    c = makeCanvas(S, S);
    const x = c.getContext('2d');
    x.fillStyle = '#fbf4e2'; x.fillRect(0, 0, S, S);
    for (let i = 0; i < 26; i++) {
      const bx = rnd() * S, by = rnd() * S, r = 30 + rnd() * 70, dark = rnd() < 0.5;
      for (const ox of [-S, 0, S]) for (const oy of [-S, 0, S]) {
        const gr = x.createRadialGradient(bx + ox, by + oy, 0, bx + ox, by + oy, r);
        gr.addColorStop(0, dark ? 'rgba(150,110,60,0.10)' : 'rgba(255,250,235,0.16)');
        gr.addColorStop(1, 'rgba(150,110,60,0)');
        x.fillStyle = gr; x.fillRect(bx + ox - r, by + oy - r, r * 2, r * 2);
      }
    }
    for (let i = 0; i < 2600; i++) {
      x.fillStyle = `rgba(${90 + rnd() * 50 | 0},${60 + rnd() * 40 | 0},${25 + rnd() * 25 | 0},${0.03 + rnd() * 0.07})`;
      x.fillRect(rnd() * S, rnd() * S, 1 + rnd() * 1.6, 1 + rnd() * 1.6);
    }
    x.strokeStyle = 'rgba(120,85,45,0.07)'; x.lineWidth = 0.7;
    for (let i = 0; i < 110; i++) {
      const fx = rnd() * S, fy = rnd() * S, ang = rnd() * Math.PI, len = 6 + rnd() * 16;
      x.beginPath(); x.moveTo(fx, fy); x.lineTo(fx + Math.cos(ang) * len, fy + Math.sin(ang) * len); x.stroke();
    }
  } else if (name === 'waves') { // short pen strokes on the water
    c = makeCanvas(96, 54);
    const x = c.getContext('2d');
    x.strokeStyle = 'rgba(58,78,84,0.20)'; x.lineWidth = 1; x.lineCap = 'round';
    for (const [wx, wy, w] of [[8, 12, 22], [56, 24, 18], [26, 40, 24], [74, 48, 14]]) {
      x.beginPath(); x.moveTo(wx, wy); x.quadraticCurveTo(wx + w * 0.25, wy - 3.5, wx + w * 0.5, wy); x.quadraticCurveTo(wx + w * 0.75, wy + 3.5, wx + w, wy); x.stroke();
    }
  } else { // 'war': red pen hatching over an enemy's land
    c = makeCanvas(12, 12);
    const x = c.getContext('2d');
    x.strokeStyle = 'rgba(150,20,14,0.42)'; x.lineWidth = 1.6;
    x.beginPath(); x.moveTo(-3, 9); x.lineTo(9, -3); x.moveTo(3, 15); x.lineTo(15, 3); x.stroke();
  }
  tiles[name] = c;
  return c;
}

function patternOf(c, name, matrix) {
  const p = c.createPattern(tile(name), 'repeat');
  if (matrix && p.setTransform && typeof DOMMatrix !== 'undefined') p.setTransform(new DOMMatrix(matrix));
  return p;
}

const tracePoly = (c, poly) => {
  c.moveTo(poly[0][0], poly[0][1]);
  for (let i = 1; i < poly.length; i++) c.lineTo(poly[i][0], poly[i][1]);
  c.closePath();
};

function haloText(c, text, x, y, fill, halo = 'rgba(244,234,206,0.85)', width = 3) {
  c.lineJoin = 'round';
  c.strokeStyle = halo; c.lineWidth = width; c.strokeText(text, x, y);
  c.fillStyle = fill; c.fillText(text, x, y);
}

/** What the political layer depends on besides the camera: who owns what and how they stand with the player. */
function politicalSignature(state, view) {
  const me = view.playerId ?? '';
  let s = me + ';';
  for (const p of Object.values(state.provinces)) s += (p.owner ?? '') + ',';
  for (const st of Object.values(state.states)) s += (st.capital ?? '') + (st.eliminated ? '!' : '') + ',';
  if (me) {
    s += ';' + (state.alliances ?? []).filter(k => k.split('|').includes(me)).join(',');
    s += ';' + Object.keys(state.wars ?? {}).filter(k => k.split('|').includes(me)).join(',');
    s += ';' + Object.keys(state.truces ?? {}).filter(k => k.split('|').includes(me) && state.day < state.truces[k]).join(',');
  }
  return s;
}

function drawPolitical(c, state, cam, view, W, H, sig) {
  const dpr = cam.dpr || 1;
  const z = cam.zoom * dpr;
  const px = 1 / cam.zoom; // one screen pixel in world units
  const me = view.playerId ?? null;
  const geo = geometryOf(state);
  const provs = state.provinces;
  const ownerOf = id => provs[id]?.owner ?? null;
  const vx0 = cam.x - 40 * px, vy0 = cam.y - 40 * px, vx1 = cam.x + cam.w * px + 40 * px, vy1 = cam.y + cam.h * px + 40 * px;
  const visible = geo.list.filter(g => g.maxX >= vx0 && g.minX <= vx1 && g.maxY >= vy0 && g.minY <= vy1);

  // how each realm stands with the player
  const rel = {};
  if (me) for (const id of Object.keys(state.states)) {
    if (id === me) rel[id] = 'me';
    else if (state.states[id].pseudo || atWar(state, me, id)) rel[id] = 'war';
    else if (areAllied(state, me, id)) rel[id] = 'ally';
    else if (truceUntil(state, me, id)) rel[id] = 'truce';
  }

  // sea
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.globalAlpha = 1; c.globalCompositeOperation = 'source-over';
  c.fillStyle = SEA; c.fillRect(0, 0, W, H);
  c.fillStyle = patternOf(c, 'waves', [dpr, 0, 0, dpr, -cam.x * z, -cam.y * z]);
  c.fillRect(0, 0, W, H);

  c.setTransform(z, 0, 0, z, -cam.x * z, -cam.y * z);
  c.lineJoin = 'round'; c.lineCap = 'round';

  // shallow water: a pale wash along every coast, the way old maps shade the shore
  for (const [w, col] of [[30, 'rgba(226,222,196,0.30)'], [16, 'rgba(232,227,200,0.42)'], [7, 'rgba(240,234,208,0.55)']]) {
    c.lineWidth = w * px; c.strokeStyle = col;
    c.beginPath();
    for (const g of visible) tracePoly(c, g.poly);
    c.stroke();
  }

  // land, one colour at a time
  const byFill = new Map();
  for (const g of visible) {
    const f = fillFor(state, ownerOf(g.id));
    let arr = byFill.get(f);
    if (!arr) byFill.set(f, arr = []);
    arr.push(g);
  }
  c.lineWidth = 1.2 * px;
  for (const [f, arr] of byFill) {
    c.fillStyle = f; c.strokeStyle = f;
    c.beginPath();
    for (const g of arr) tracePoly(c, g.poly);
    c.fill(); c.stroke();
  }

  // the player's own land is a touch brighter; an enemy's land is hatched in red pen
  if (me) {
    c.fillStyle = 'rgba(255,246,214,0.20)';
    c.beginPath();
    let any = false;
    for (const g of visible) if (ownerOf(g.id) === me) { tracePoly(c, g.poly); any = true; }
    if (any) c.fill();
    c.fillStyle = patternOf(c, 'war', [px, 0, 0, px, 0, 0]);
    c.beginPath(); any = false;
    for (const g of visible) if (rel[ownerOf(g.id)] === 'war') { tracePoly(c, g.poly); any = true; }
    if (any) c.fill();
  }

  // paper grain over land and sea alike
  c.setTransform(1, 0, 0, 1, 0, 0);
  c.globalCompositeOperation = 'multiply';
  c.fillStyle = patternOf(c, 'paper', [dpr, 0, 0, dpr, -cam.x * z, -cam.y * z]);
  c.fillRect(0, 0, W, H);
  c.globalCompositeOperation = 'source-over';
  c.setTransform(z, 0, 0, z, -cam.x * z, -cam.y * z);

  // borders
  const lines = { inner: [], coast: [], border: [], me: [], war: [], ally: [], truce: [] };
  const showInner = cam.zoom >= 0.5;
  for (const e of edgesOf(geo)) {
    if (Math.max(e.x1, e.x2) < vx0 || Math.min(e.x1, e.x2) > vx1 || Math.max(e.y1, e.y2) < vy0 || Math.min(e.y1, e.y2) > vy1) continue;
    const oa = ownerOf(e.a), ob = e.b === null ? null : ownerOf(e.b);
    if (e.b !== null && oa === ob) { if (showInner) lines.inner.push(e); continue; }
    (e.b === null ? lines.coast : lines.border).push(e);
    for (const o of e.b === null ? [oa] : [oa, ob]) {
      const r = rel[o];
      if (r === 'me') lines.me.push(e); else if (r) lines[r].push(e);
    }
  }
  const stroke = (arr, width, colour, dash) => {
    if (!arr.length) return;
    c.lineWidth = width * px; c.strokeStyle = colour;
    c.setLineDash(dash ? dash.map(d => d * px) : []);
    c.beginPath();
    for (const e of arr) { c.moveTo(e.x1, e.y1); c.lineTo(e.x2, e.y2); }
    c.stroke();
    c.setLineDash([]);
  };
  stroke(lines.inner, cam.zoom < 1 ? 0.6 : 0.9, `rgba(62,42,20,${cam.zoom < 1 ? 0.22 : 0.34})`);
  stroke(lines.me, 6.5, 'rgba(236,186,52,0.78)');
  stroke(lines.ally, 5, 'rgba(46,128,62,0.80)');
  stroke(lines.war, 5, 'rgba(170,28,20,0.82)');
  stroke(lines.truce, 4.5, 'rgba(60,90,130,0.85)', [7, 6]);
  stroke(lines.coast, 1.1, 'rgba(48,34,18,0.80)');
  stroke(lines.border, cam.zoom < 0.6 ? 1.4 : 2.1, 'rgba(38,24,10,0.92)');

  // ----- lettering, in screen pixels
  c.setTransform(dpr, 0, 0, dpr, 0, 0);
  c.textAlign = 'center'; c.textBaseline = 'middle';
  if ('direction' in c) c.direction = 'rtl';
  const showProvNames = cam.zoom >= 1.75;

  // capitals
  const capitals = new Set();
  for (const st of Object.values(state.states)) if (st.capital && !st.eliminated && provs[st.capital]?.owner === st.id) capitals.add(st.capital);
  for (const g of visible) {
    if (!capitals.has(g.id)) continue;
    const [sx, sy] = worldToScreen(cam, g.cx, g.cy);
    const mineCap = ownerOf(g.id) === me;
    const r = mineCap ? 5 : cam.zoom < 0.6 ? 2.4 : 3.6;
    c.beginPath(); c.arc(sx, sy, r, 0, Math.PI * 2);
    c.fillStyle = mineCap ? '#f0c040' : '#f6ecd2'; c.fill();
    c.lineWidth = mineCap ? 2 : 1.4; c.strokeStyle = INK; c.stroke();
    c.beginPath(); c.arc(sx, sy, r * 0.36, 0, Math.PI * 2); c.fillStyle = INK; c.fill();
  }

  // realm names across the land
  const labelAlpha = showProvNames ? 0.30 : 0.74;
  for (const L of realmLabels(state, sig)) {
    const size = L.size * cam.zoom;
    if (size < 9.5) continue;
    const [sx, sy] = worldToScreen(cam, L.x, L.y);
    if (sx < -300 || sx > cam.w + 300 || sy < -200 || sy > cam.h + 200) continue;
    const fs = Math.min(size, 78);
    c.save();
    c.translate(sx, sy); c.rotate(L.angle);
    c.font = `600 ${fs.toFixed(1)}px ${MAP_FONT}`;
    if ('letterSpacing' in c) c.letterSpacing = `${(L.spacing * cam.zoom * (fs / size)).toFixed(1)}px`;
    haloText(c, L.text, 0, 0, `rgba(36,22,8,${labelAlpha})`, `rgba(246,236,208,${labelAlpha * 0.5})`, Math.max(2, fs * 0.07));
    c.restore();
  }
  if ('letterSpacing' in c) c.letterSpacing = '0px';

  // province names when close
  if (showProvNames) {
    const fs = cam.zoom >= 3 ? 14 : 12;
    for (const g of visible) {
      const isCap = capitals.has(g.id);
      c.font = `${isCap ? 700 : 500} ${isCap ? fs + 1 : fs}px ${MAP_FONT}`;
      const text = provinceLabel(state, g.id);
      if (c.measureText(text).width > (g.maxX - g.minX) * cam.zoom * 1.25) continue;
      const [sx, sy] = worldToScreen(cam, g.cx, g.cy);
      haloText(c, text, sx, sy + (isCap ? 14 : 0), 'rgba(30,18,6,0.92)');
    }
  }

  // darker edges, like an old sheet
  const vg = c.createRadialGradient(cam.w / 2, cam.h / 2, Math.min(cam.w, cam.h) * 0.45, cam.w / 2, cam.h / 2, Math.hypot(cam.w, cam.h) * 0.62);
  vg.addColorStop(0, 'rgba(70,45,15,0)'); vg.addColorStop(1, 'rgba(70,45,15,0.22)');
  c.fillStyle = vg; c.fillRect(0, 0, cam.w, cam.h);
}

function outline(c, cam, g, width, colour, dash) {
  c.lineWidth = width / cam.zoom; c.strokeStyle = colour;
  c.setLineDash(dash ? dash.map(d => d / cam.zoom) : []);
  c.beginPath(); tracePoly(c, g.poly); c.stroke();
  c.setLineDash([]);
}

function drawBanner(c, state, m, selected) {
  const st = state.states[m.stateId];
  const colour = st?.color ?? '#555555';
  const label = describeArmy(state, { units: { all: m.count } }).shortHe;
  const w = 15 + label.length * 6.5, h = 14, top = m.sy - 24;
  if (selected) {
    c.beginPath(); c.arc(m.sx, m.sy, 11, 0, Math.PI * 2);
    c.fillStyle = 'rgba(255,225,120,0.55)'; c.fill();
    c.lineWidth = 2; c.strokeStyle = '#7a5200'; c.stroke();
  }
  c.beginPath(); c.ellipse(m.sx, m.sy, 5, 2.4, 0, 0, Math.PI * 2); c.fillStyle = 'rgba(30,18,6,0.45)'; c.fill();
  c.lineWidth = 2; c.strokeStyle = INK; c.lineCap = 'round';
  c.beginPath(); c.moveTo(m.sx, m.sy); c.lineTo(m.sx, top - 2); c.stroke();
  c.beginPath(); // a swallow-tailed flag
  c.moveTo(m.sx, top); c.lineTo(m.sx + w, top); c.lineTo(m.sx + w - 4, top + h / 2); c.lineTo(m.sx + w, top + h); c.lineTo(m.sx, top + h); c.closePath();
  c.fillStyle = colour; c.fill();
  c.lineWidth = m.mine ? 2.4 : 1.4;
  c.strokeStyle = m.mine ? '#f2c230' : m.hostile ? '#8a0f0a' : INK;
  c.stroke();
  if (m.mine) { c.lineWidth = 0.9; c.strokeStyle = INK; c.stroke(); }
  c.font = '700 11px "Segoe UI", Arial, sans-serif';
  c.textAlign = 'center'; c.textBaseline = 'middle';
  c.fillStyle = contrastOn(colour);
  c.fillText(label, m.sx + (w - 3) / 2, top + h / 2 + 0.5);
}

function drawDynamic(c, state, cam, view) {
  const dpr = cam.dpr || 1, z = cam.zoom * dpr;
  const geo = geometryOf(state);
  c.setTransform(z, 0, 0, z, -cam.x * z, -cam.y * z);
  c.lineJoin = 'round'; c.lineCap = 'round';

  // where the chosen army may go
  for (const [id, kind] of Object.entries(view.targets ?? {})) {
    const g = geo.byId[id];
    if (!g) continue;
    c.beginPath(); tracePoly(c, g.poly);
    c.fillStyle = kind === 'attack' ? 'rgba(176,32,22,0.30)' : kind === 'move' ? 'rgba(44,128,66,0.28)' : 'rgba(70,60,50,0.24)';
    c.fill();
    outline(c, cam, g, 2, kind === 'attack' ? 'rgba(140,20,14,0.9)' : kind === 'move' ? 'rgba(28,100,48,0.9)' : 'rgba(60,50,40,0.6)', kind === 'blocked' ? [4, 4] : null);
  }
  const hover = view.hoverProvinceId && geo.byId[view.hoverProvinceId];
  if (hover && view.hoverProvinceId !== view.selectedProvinceId) {
    c.beginPath(); tracePoly(c, hover.poly); c.fillStyle = 'rgba(255,250,225,0.20)'; c.fill();
    outline(c, cam, hover, 1.6, 'rgba(30,18,6,0.75)');
  }
  const sel = view.selectedProvinceId && geo.byId[view.selectedProvinceId];
  if (sel) {
    outline(c, cam, sel, 6, 'rgba(30,18,6,0.85)');
    outline(c, cam, sel, 3, '#fff3c4');
  }

  c.setTransform(dpr, 0, 0, dpr, 0, 0);
  if ('direction' in c) c.direction = 'rtl';
  const markers = armyMarkers(state, cam, view);
  const onScreen = m => m.sx > -60 && m.sx < cam.w + 60 && m.sy > -60 && m.sy < cam.h + 60;
  const selectedArmy = view.selectedArmyId ?? null;
  const important = m => m.mine || m.hostile || m.armyIds.includes(selectedArmy);

  // roads of marching armies and siege rings
  for (const m of markers) {
    if (m.kind === 'idle' || (!onScreen(m) && !(m.tx > 0 && m.tx < cam.w && m.ty > 0 && m.ty < cam.h))) continue;
    if (cam.zoom < 0.7 && !important(m)) continue;
    const colour = m.mine ? '#8a6200' : m.hostile ? '#9c1a12' : 'rgba(40,26,10,0.7)';
    if (m.kind === 'march') {
      c.lineWidth = m.mine ? 3 : 2; c.strokeStyle = colour; c.setLineDash([6, 5]);
      c.beginPath(); c.moveTo(m.sx, m.sy); c.lineTo(m.tx, m.ty); c.stroke(); c.setLineDash([]);
      const ang = Math.atan2(m.ty - m.sy, m.tx - m.sx);
      c.beginPath();
      c.moveTo(m.tx, m.ty);
      c.lineTo(m.tx - 10 * Math.cos(ang - 0.45), m.ty - 10 * Math.sin(ang - 0.45));
      c.lineTo(m.tx - 10 * Math.cos(ang + 0.45), m.ty - 10 * Math.sin(ang + 0.45));
      c.closePath(); c.fillStyle = colour; c.fill();
    } else { // a siege, or raiders about to strike: a ring that fills as the days pass
      const r = cam.zoom < 0.8 ? 11 : 17;
      c.beginPath(); c.arc(m.tx, m.ty, r, 0, Math.PI * 2);
      c.fillStyle = 'rgba(150,24,16,0.22)'; c.fill();
      c.lineWidth = 1.5; c.strokeStyle = 'rgba(90,12,8,0.9)'; c.setLineDash([3, 3]); c.stroke(); c.setLineDash([]);
      c.beginPath(); c.arc(m.tx, m.ty, r - 3, -Math.PI / 2, -Math.PI / 2 + Math.PI * 2 * m.progress);
      c.lineWidth = 4.5; c.strokeStyle = '#a3170f'; c.stroke();
      if (cam.zoom >= 0.9 || m.mine || state.provinces[m.targetId]?.owner === view.playerId) {
        c.font = `700 12px ${MAP_FONT}`; c.textAlign = 'center'; c.textBaseline = 'middle';
        haloText(c, `${m.kind === 'siege' ? 'מצור' : 'פשיטה'}: עוד ${m.daysLeft} ימים`, m.tx, m.ty + r + 10, '#7a0f09');
      }
    }
  }
  // banners (the player's own last, so they are on top)
  const order = markers.filter(onScreen).sort((a, b) => (a.mine - b.mine) || (a.sy - b.sy));
  for (const m of order) {
    if (cam.zoom < 0.5 && !important(m) && m.count < 25) continue;
    if (cam.zoom < 0.8 && !important(m) && m.count < 8) continue;
    drawBanner(c, state, m, m.armyIds.includes(selectedArmy));
  }
}

const layers = new WeakMap(); // visible canvas -> {canvas, ctx, key}

/**
 * Draw the whole map into `ctx`.
 * @param {CanvasRenderingContext2D} ctx
 * @param {object} state   the game state
 * @param {{x:number,y:number,zoom:number,w:number,h:number,dpr?:number}} camera  see camera.js
 * @param {{playerId?:string, selectedProvinceId?:string, hoverProvinceId?:string, selectedArmyId?:string,
 *          targets?:Object<string,'attack'|'move'|'blocked'>}} [view]  what to highlight
 */
export function drawMap(ctx, state, camera, view = {}) {
  const dpr = camera.dpr || 1;
  const W = Math.max(1, Math.round(camera.w * dpr)), H = Math.max(1, Math.round(camera.h * dpr));
  let layer = layers.get(ctx.canvas);
  if (!layer) { layer = { canvas: makeCanvas(W, H), key: '' }; layer.ctx = layer.canvas.getContext('2d'); layers.set(ctx.canvas, layer); }
  const sig = politicalSignature(state, view);
  const key = `${camera.x.toFixed(3)}~${camera.y.toFixed(3)}~${camera.zoom.toFixed(5)}~${W}~${H}~${sig}`;
  if (layer.key !== key) {
    if (layer.canvas.width !== W || layer.canvas.height !== H) { layer.canvas.width = W; layer.canvas.height = H; }
    drawPolitical(layer.ctx, state, camera, view, W, H, sig);
    layer.key = key;
  }
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over';
  ctx.drawImage(layer.canvas, 0, 0);
  drawDynamic(ctx, state, camera, view);
  ctx.setTransform(1, 0, 0, 1, 0, 0);
}
