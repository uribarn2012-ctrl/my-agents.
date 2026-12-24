import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const load = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const { provinces } = load('../data/map_52bc.json');
const states = load('../data/states_52bc.json');
const stateIds = new Set(states.map((s) => s.id));
const byId = new Map(provinces.map((p) => [p.id, p]));
const TERRAINS = new Set(['plains', 'hills', 'mountains', 'forest', 'desert', 'coast', 'island']);

test('at least 300 provinces with unique ids', () => {
  assert.ok(provinces.length >= 300, `got ${provinces.length}`);
  assert.equal(byId.size, provinces.length);
});

test('states file: at least 15 states, each with id, Hebrew name, color', () => {
  assert.ok(states.length >= 15);
  for (const s of states) assert.ok(s.id && s.name && /^#[0-9a-fA-F]{6}$/.test(s.color), s.id);
});

test('every owner exists in states_52bc.json; at least 15 distinct owners', () => {
  for (const p of provinces) assert.ok(stateIds.has(p.owner), `${p.id} owner ${p.owner}`);
  assert.ok(new Set(provinces.map((p) => p.owner)).size >= 15);
});

test('schema and polygons (>= 3 points, inside 0..4000 x 0..2500)', () => {
  for (const p of provinces) {
    assert.ok(TERRAINS.has(p.terrain), `${p.id} terrain`);
    assert.ok(p.name && Number.isFinite(p.x) && Number.isFinite(p.y));
    assert.ok(Array.isArray(p.polygon) && p.polygon.length >= 3, `${p.id} polygon`);
    for (const [x, y] of p.polygon) assert.ok(x >= 0 && x <= 4000 && y >= 0 && y <= 2500, p.id);
  }
});

test('neighbour links exist and are symmetric (land and sea)', () => {
  for (const p of provinces) {
    for (const [key, other] of [['landNeighbours', 'landNeighbours'], ['seaNeighbours', 'seaNeighbours']]) {
      for (const n of p[key]) {
        const q = byId.get(n);
        assert.ok(q, `${p.id} -> unknown ${n}`);
        assert.ok(q[other].includes(p.id), `${p.id} -> ${n} (${key}) not symmetric`);
        assert.notEqual(n, p.id);
      }
    }
  }
});

test('whole map is one connected graph via land or sea links', () => {
  const seen = new Set([provinces[0].id]);
  const stack = [provinces[0].id];
  while (stack.length) {
    const p = byId.get(stack.pop());
    for (const n of [...p.landNeighbours, ...p.seaNeighbours]) {
      if (!seen.has(n)) { seen.add(n); stack.push(n); }
    }
  }
  const missing = provinces.filter((p) => !seen.has(p.id)).map((p) => p.id);
  assert.deepEqual(missing, []);
});
