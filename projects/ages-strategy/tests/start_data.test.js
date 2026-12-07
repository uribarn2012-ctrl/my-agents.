import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const load = (p) => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const { provinces } = load('../data/map_52bc.json');
const states = load('../data/states_52bc.json');
const start = load('../data/start_52bc.json');
const traits = load('../data/traits.json');
const traitIds = new Set(traits.map((t) => t.id));
const chars = new Map(start.characters.map((c) => [c.id, c]));
const provById = new Map(provinces.map((p) => [p.id, p]));

test('traits.json: at least 25 traits with Hebrew name, desc and mods', () => {
  assert.ok(traits.length >= 25);
  assert.equal(traitIds.size, traits.length);
  for (const t of traits) {
    assert.ok(t.id && t.nameHe && t.descHe, t.id);
    assert.equal(typeof t.mods, 'object', t.id);
    for (const [k, v] of Object.entries(t.mods)) {
      assert.ok(['income', 'armyStrength', 'diplomacy', 'unrest', 'lifespan'].includes(k), `${t.id}.${k}`);
      assert.equal(typeof v, 'number');
    }
  }
});

test('every state has a start entry with same id, and an existing ruler', () => {
  const byId = new Map(start.states.map((s) => [s.id, s]));
  assert.equal(byId.size, start.states.length);
  for (const s of states) {
    const e = byId.get(s.id);
    assert.ok(e, `missing ${s.id}`);
    assert.equal(e.name, s.name);
    assert.equal(e.color, s.color);
    assert.ok(chars.has(e.rulerId), `${s.id} ruler`);
    assert.equal(chars.get(e.rulerId).stateId, s.id);
  }
  assert.equal(start.states.length, states.length);
});

test('rulers have 2-5 distinct existing traits, age 16-80 at 52 BC', () => {
  const dyn = new Set(start.dynasties.map((d) => d.id));
  for (const s of start.states) {
    const c = chars.get(s.rulerId);
    assert.ok(c.name && dyn.has(c.dynasty), c.id);
    assert.ok(c.traits.length >= 2 && c.traits.length <= 5, c.id);
    assert.equal(new Set(c.traits).size, c.traits.length, c.id);
    for (const t of c.traits) assert.ok(traitIds.has(t), `${c.id}:${t}`);
    assert.ok(Number.isInteger(c.birthYear) && c.birthYear >= -132 && c.birthYear <= -68, `${c.id} ${c.birthYear}`);
  }
});

test('capitals are unique and owned by their state', () => {
  const seen = new Set();
  for (const s of start.states) {
    assert.ok(!seen.has(s.capital), `dup capital ${s.capital}`);
    seen.add(s.capital);
    const p = provById.get(s.capital);
    assert.ok(p, s.capital);
    assert.equal(p.owner, s.id);
  }
});

test('all character names are unique', () => {
  const names = start.characters.map((c) => c.name);
  const dups = names.filter((n, i) => names.indexOf(n) !== i);
  assert.deepEqual(dups, []);
});

test('famous / anachronistic names denylist', () => {
  const count = (n) => start.characters.filter((c) => c.name.split(' ').includes(n)).length;
  assert.ok(count('Commius') <= 1);
  for (const n of ['Olaf', 'Gudrik', 'Thorulf', 'Arminim', 'Ariovistus', 'Maroboduus', 'Arminius']) {
    assert.equal(count(n), 0, n);
  }
  const commius = start.characters.find((c) => c.name === 'Commius');
  if (commius) assert.equal(commius.stateId, 'atrebates');
});
