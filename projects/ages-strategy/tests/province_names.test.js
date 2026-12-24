import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const load = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const map = load('../data/map_52bc.json');
const ids = map.provinces.map((p) => p.id);
let names;
try { names = load('../data/province_names_he.json'); } catch { names = {}; }

test('every province has a Hebrew name', () => {
  const missing = ids.filter((id) => typeof names[id] !== 'string' || names[id].trim() === '');
  assert.deepEqual(missing, []);
});

test('no extra ids', () => {
  const set = new Set(ids);
  assert.deepEqual(Object.keys(names).filter((k) => !set.has(k)), []);
});

test('no Latin letters, digits or parentheses', () => {
  const bad = Object.entries(names).filter(([, n]) => /[A-Za-z0-9()]/.test(n));
  assert.deepEqual(bad, []);
});

test('every name has at least 2 Hebrew letters', () => {
  const bad = Object.entries(names).filter(([, n]) => (n.match(/[\u05D0-\u05EA]/g) || []).length < 2);
  assert.deepEqual(bad, []);
});

test('names are unique', () => {
  const seen = new Map();
  const dup = [];
  for (const [id, n] of Object.entries(names)) {
    if (seen.has(n)) dup.push([seen.get(n), id, n]); else seen.set(n, id);
  }
  assert.deepEqual(dup, []);
});

test('no ASCII apostrophes (use the Hebrew geresh)', () => {
  const bad = Object.entries(names).filter(([, n]) => n.includes("'"));
  assert.deepEqual(bad, []);
});
