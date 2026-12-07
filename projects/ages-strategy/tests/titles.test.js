import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createGame, CLASSIC_RULES } from '../src/sim/state.js';
import { computeIncome } from '../src/sim/economy.js';
import { captureProvince } from '../src/sim/military.js';
import { TITLES, REGIONS, availableTitles, claimTitle, titleMod, titleRank, titleIsActive } from '../src/sim/titles.js';

const map = JSON.parse(readFileSync(new URL('../data/map_52bc.json', import.meta.url), 'utf8'));
const mapIds = new Set(map.provinces.map(p => p.id));

/** A owns `ownedIds`, B owns `otherIds`, every other province in the title data is owned by B. */
function game(ownedIds, extraB = []) {
  const all = new Set([...ownedIds, ...extraB, ...Object.values(REGIONS).flat(), ...TITLES.flatMap(t => t.requires.provinces ?? [])]);
  const mine = new Set(ownedIds);
  const provinces = [...all].map(id => ({ id, owner: mine.has(id) ? 'A' : 'B', terrain: 'plains', landNeighbours: [], seaNeighbours: [] }));
  return createGame({
    provinces, states: [{ id: 'A', name: 'א', gold: 0 }, { id: 'B', name: 'ב', gold: 0 }], characters: [],
  }, { ...CLASSIC_RULES, seed: 1, winPercent: 60, playerStateId: 'A' });
}

const byId = id => TITLES.find(t => t.id === id);

test('titles.json: >= 8 titles with Roman Empire, valid shape and real province ids', () => {
  assert.ok(TITLES.length >= 8);
  assert.ok(byId('empire_rome'));
  assert.equal(new Set(TITLES.map(t => t.id)).size, TITLES.length);
  for (const t of TITLES) {
    assert.ok(t.nameHe, t.id);
    assert.ok(typeof t.grants.rank === 'number', t.id);
    for (const k of Object.keys(t.grants)) assert.ok(['income', 'armyStrength', 'diplomacy', 'rank'].includes(k), `${t.id}.${k}`);
    const r = t.requires;
    assert.ok(!!r.provinces !== !!r.percentOfRegion, `${t.id} needs exactly one requirement kind`);
    if (r.percentOfRegion) {
      assert.ok(REGIONS[r.percentOfRegion.region], t.id);
      assert.ok(r.percentOfRegion.pct > 50 && r.percentOfRegion.pct <= 100, t.id);
    }
  }
  for (const id of [...Object.values(REGIONS).flat(), ...TITLES.flatMap(t => t.requires.provinces ?? [])]) assert.ok(mapIds.has(id), id);
});

test('owning every required province makes the title available but changes nothing until claimed', () => {
  const g = game(REGIONS.sicilia);
  const before = computeIncome(g, 'A');
  assert.ok(availableTitles(g, 'A').some(t => t.id === 'kingdom_sicily'));
  assert.equal(titleMod(g, 'A', 'income'), 0);
  assert.equal(computeIncome(g, 'A'), before);
  assert.deepEqual(g.states.A.titles ?? [], []);
});

test('claimTitle applies the income bonus; refuses unmet, unknown, repeated and eliminated', () => {
  const g = game(REGIONS.sicilia);
  const before = computeIncome(g, 'A');
  assert.equal(claimTitle(g, 'A', 'kingdom_egypt'), false);
  assert.equal(claimTitle(g, 'A', 'nope'), false);
  assert.equal(claimTitle(g, 'A', 'kingdom_sicily'), true);
  assert.equal(claimTitle(g, 'A', 'kingdom_sicily'), false);
  assert.ok(!availableTitles(g, 'A').some(t => t.id === 'kingdom_sicily'));
  assert.equal(titleMod(g, 'A', 'income'), byId('kingdom_sicily').grants.income);
  assert.ok(Math.abs(computeIncome(g, 'A') - before * (1 + byId('kingdom_sicily').grants.income)) < 1e-9);
  assert.equal(titleRank(g, 'A'), 1);
  const h = game(REGIONS.sicilia);
  h.states.A.eliminated = true;
  assert.equal(claimTitle(h, 'A', 'kingdom_sicily'), false);
  assert.deepEqual(availableTitles(h, 'A'), []);
});

test('losing a required province removes the bonus; regaining restores it', () => {
  const g = game(REGIONS.sicilia, ['kept_other']);
  g.provinces.kept_other = { id: 'kept_other', owner: 'A', terrain: 'plains', landNeighbours: [], seaNeighbours: [] };
  claimTitle(g, 'A', 'kingdom_sicily');
  const withTitle = computeIncome(g, 'A');
  captureProvince(g, REGIONS.sicilia[0], 'B');
  assert.equal(titleIsActive(g, 'A', 'kingdom_sicily'), false);
  assert.equal(titleMod(g, 'A', 'income'), 0);
  assert.equal(titleRank(g, 'A'), 0);
  assert.ok(computeIncome(g, 'A') < withTitle);
  captureProvince(g, REGIONS.sicilia[0], 'A');
  assert.equal(titleMod(g, 'A', 'income'), byId('kingdom_sicily').grants.income);
});

test('percentOfRegion threshold: kingdom of Gaul needs 80%', () => {
  const need = Math.ceil(REGIONS.gallia.length * 0.8);
  const g = game(REGIONS.gallia.slice(0, need - 1));
  assert.ok(!availableTitles(g, 'A').some(t => t.id === 'kingdom_gaul'));
  const h = game(REGIONS.gallia.slice(0, need));
  assert.ok(availableTitles(h, 'A').some(t => t.id === 'kingdom_gaul'));
});

test('Roman Empire requires its listed provinces; bonuses stack across titles', () => {
  const empire = byId('empire_rome').requires.provinces;
  const g = game(empire.slice(1));
  assert.ok(!availableTitles(g, 'A').some(t => t.id === 'empire_rome'));
  const h = game([...empire, ...REGIONS.sicilia]);
  claimTitle(h, 'A', 'empire_rome');
  claimTitle(h, 'A', 'kingdom_sicily');
  assert.ok(Math.abs(titleMod(h, 'A', 'income') - (byId('empire_rome').grants.income + byId('kingdom_sicily').grants.income)) < 1e-9);
  assert.equal(titleRank(h, 'A'), 5);
  assert.ok(titleMod(h, 'A', 'armyStrength') > 0);
});

test('titles are plain JSON data on the state', () => {
  const g = game(REGIONS.sicilia);
  claimTitle(g, 'A', 'kingdom_sicily');
  assert.deepEqual(JSON.parse(JSON.stringify(g.states.A.titles)), ['kingdom_sicily']);
});

test('a state with no titles and no provinces is unaffected', () => {
  const g = game([]);
  assert.equal(titleMod(g, 'A', 'income'), 0);
  assert.deepEqual(availableTitles(g, 'A'), []);
});

test('armyStrength grant raises expected combat strength', async () => {
  const { expectedStrength } = await import('../src/sim/military.js');
  const g = game([...byId('empire_rome').requires.provinces]);
  const army = { stateId: 'A', units: { infantry: 10 }, generalId: null };
  const foe = { stateId: 'B', units: { infantry: 10 } };
  const base = expectedStrength(g, army, foe, 'plains', false);
  claimTitle(g, 'A', 'empire_rome');
  const boosted = expectedStrength(g, army, foe, 'plains', false);
  assert.ok(Math.abs(boosted / base - (1 + byId('empire_rome').grants.armyStrength)) < 1e-9);
});
