import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createGame, tick, CLASSIC_RULES } from '../src/sim/state.js';
import { raiseArmy, ordersAttack, captureProvince } from '../src/sim/military.js';
import { proposeAlliance } from '../src/sim/diplomacy.js';
import { TITLES, REGIONS, claimTitle, titleIsActive } from '../src/sim/titles.js';
import { applyEffect, fireEvent, EVENTS } from '../src/sim/events.js';
import { checkEnd } from '../src/sim/win.js';
import { serialize, deserialize, SAVE_VERSION } from '../src/sim/save.js';

const load = p => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));

// Ten provinces on a line p0..p9; A owns the first `aOwns`, B the next 2, C and D alternate on the rest.
function game({ aOwns = 3, winPercent = 40, player = 'A', seed = 1 } = {}) {
  const ids = Array.from({ length: 10 }, (_, i) => `p${i}`);
  const owner = i => (i < aOwns ? 'A' : i < aOwns + 2 ? 'B' : i % 2 ? 'D' : 'C');
  return createGame({
    provinces: ids.map((id, i) => ({
      id, name: id, owner: owner(i), terrain: 'plains',
      landNeighbours: [ids[i - 1], ids[i + 1]].filter(Boolean), seaNeighbours: [],
    })),
    states: ['A', 'B', 'C', 'D'].map(id => ({ id, name: `ממלכת ${id}`, gold: 5000, rulerId: `c${id}` })),
    characters: ['A', 'B', 'C', 'D'].map(id => ({ id: `c${id}`, stateId: id, traits: [], birthYear: -80 })),
  }, { ...CLASSIC_RULES, seed, winPercent, playerStateId: player });
}

function realGame(seed = 4) {
  const map = load('../data/map_52bc.json');
  const start = load('../data/start_52bc.json');
  return createGame({ provinces: map.provinces, states: start.states, characters: start.characters },
    { seed, winPercent: 40, playerStateId: 'rome' });
}

test('nobody at the threshold: the game goes on', () => {
  assert.deepEqual(checkEnd(game({ aOwns: 3 })), { over: false });
});

test('owning 40 percent of the land provinces wins', () => {
  const g = game({ aOwns: 4 });
  assert.deepEqual(checkEnd(g), { over: true, winner: 'A' });
  const h = game({ aOwns: 3, player: 'B' });
  h.provinces.p9.owner = 'B'; h.provinces.p8.owner = 'B'; // B: 4 of 10
  assert.deepEqual(checkEnd(h), { over: true, winner: 'B' });
});

test('winPercent comes from the options', () => {
  assert.deepEqual(checkEnd(game({ aOwns: 4, winPercent: 60 })), { over: false });
  assert.deepEqual(checkEnd(game({ aOwns: 6, winPercent: 60 })), { over: true, winner: 'A' });
});

test('only land provinces count toward the percent', () => {
  const g = game({ aOwns: 3 });
  assert.equal(checkEnd(g).over, false);
  g.provinces.p8.terrain = 'sea'; g.provinces.p9.terrain = 'sea'; // 8 land provinces left, A has 3 = 37.5%
  assert.equal(checkEnd(g).over, false);
  g.provinces.p7.terrain = 'sea'; // 7 land, A has 3 = 42.9%
  assert.deepEqual(checkEnd(g), { over: true, winner: 'A' });
});

test('rebels and invaders (pseudo states) never win', () => {
  const g = game({ aOwns: 3 });
  applyEffect(g, { type: 'spawnArmy', owner: 'rebels', units: { infantry: 5 }, days: 1 }, { stateId: 'D', provinceId: 'p9' });
  for (const id of ['p5', 'p6', 'p7', 'p8', 'p9']) g.provinces[id].owner = 'rebels';
  assert.deepEqual(checkEnd(g), { over: false });
});

test('the player owning zero provinces: a clean playerDefeated, no crash', () => {
  const g = game({ aOwns: 3, player: 'B', winPercent: 90 });
  captureProvince(g, 'p3', 'A');
  assert.deepEqual(checkEnd(g), { over: false });
  captureProvince(g, 'p4', 'C');
  assert.equal(g.states.B.eliminated, true);
  assert.deepEqual(checkEnd(g), { over: true, playerDefeated: true });
  for (let i = 0; i < 30; i++) tick(g); // the world keeps turning without the player
  assert.deepEqual(checkEnd(g), { over: true, playerDefeated: true });
  // zero provinces without the eliminated flag, and a player id that is not on the map at all
  const h = game({ aOwns: 3, player: 'B', winPercent: 90 });
  h.provinces.p3.owner = 'A'; h.provinces.p4.owner = 'A';
  assert.deepEqual(checkEnd(h), { over: true, playerDefeated: true });
  h.options.playerStateId = 'nobody';
  assert.deepEqual(checkEnd(h), { over: true, playerDefeated: true });
  // someone else wins on the very day the player falls: both are reported
  const k = game({ aOwns: 3, player: 'B', winPercent: 50 });
  k.provinces.p3.owner = 'A'; k.provinces.p4.owner = 'A';
  assert.deepEqual(checkEnd(k), { over: true, winner: 'A', playerDefeated: true });
  // watching without playing: nobody to defeat
  const w = game({ aOwns: 3, player: null });
  assert.deepEqual(checkEnd(w), { over: false });
});

test('the win condition ignores titles', () => {
  const g = realGame();
  const total = Object.keys(g.provinces).length;
  const title = TITLES.find(t => t.requires.provinces || t.requires.percentOfRegion);
  const needed = title.requires.provinces ?? REGIONS[title.requires.percentOfRegion.region];
  assert.ok(needed.length * 100 < 40 * total, 'the title alone is far from the win threshold');
  for (const id of needed) g.provinces[id].owner = 'massalia';
  const before = checkEnd(g);
  assert.equal(claimTitle(g, 'massalia', title.id), true);
  assert.equal(titleIsActive(g, 'massalia', title.id), true);
  assert.deepEqual(checkEnd(g), before);
  assert.deepEqual(before, { over: false });
  // even holding every title in the game, one province short of the threshold is not a win
  const h = game({ aOwns: 3 });
  h.states.A.titles = TITLES.map(t => t.id);
  assert.deepEqual(checkEnd(h), { over: false });
  // and a winner without any title still wins
  const k = game({ aOwns: 4 });
  k.states.B.titles = TITLES.map(t => t.id);
  assert.deepEqual(checkEnd(k), { over: true, winner: 'A' });
});

test('serialize gives a JSON string and leaves the game untouched', () => {
  const g = game();
  for (let i = 0; i < 20; i++) tick(g);
  const copy = structuredClone({ ...g, rng: { a: g.rng.a } });
  const json = serialize(g);
  assert.equal(typeof json, 'string');
  const parsed = JSON.parse(json);
  assert.equal(parsed.version, SAVE_VERSION);
  assert.deepEqual({ ...g, rng: { a: g.rng.a } }, copy);
  assert.equal(serialize(g), json);
});

test('deserialize restores everything: rng, armies, alliances, log, pseudo states', () => {
  const g = game({ seed: 5 });
  g.options.bots = false; // a still world: only what the test sets up may change
  assert.equal(raiseArmy(g, 'A', 'infantry', 6), true);
  assert.equal(proposeAlliance(g, 'B', 'C'), true);
  fireEvent(g, EVENTS[0].id, { stateId: 'A' });
  applyEffect(g, { type: 'spawnArmy', owner: 'invaders', units: { cavalry: 3 }, days: 9 }, { stateId: 'D', provinceId: 'p9' });
  for (let i = 0; i < 5; i++) tick(g);
  const r = deserialize(serialize(g));
  assert.notEqual(r, g);
  assert.equal(r.day, 5);
  assert.deepEqual(r.options, g.options);
  assert.deepEqual(r.armies, g.armies);
  assert.deepEqual(r.alliances, ['B|C']);
  assert.deepEqual(r.log, g.log);
  assert.equal(r.states.invaders.pseudo, true);
  assert.deepEqual(r.states, g.states);
  assert.deepEqual(r.provinces, g.provinces);
  assert.equal(r.nextArmyNum, g.nextArmyNum);
  assert.equal(r.rng.a, g.rng.a);
  assert.equal(typeof r.rng.next, 'function');
  assert.equal(Object.getPrototypeOf(r.rng), Object.getPrototypeOf(g.rng), 'a real Rng instance again');
  assert.deepEqual(Object.keys(r.rng), ['a']);
  assert.equal(r.rng.next(), g.rng.next());
  assert.equal(r.rng.int(1, 1000), g.rng.int(1, 1000));
  r.states.A.gold += 1; // an independent copy
  assert.notEqual(r.states.A.gold, g.states.A.gold);
});

test('deserialize rejects junk with a clear error', () => {
  assert.throws(() => deserialize('not json'), /save/i);
  assert.throws(() => deserialize('{}'), /save/i);
  assert.throws(() => deserialize(JSON.stringify({ version: 999, state: {} })), /version/i);
  assert.throws(() => deserialize(JSON.stringify({ format: 'ages-strategy-save', version: SAVE_VERSION, state: { day: 1 } })), /save/i);
});

function sameFor100Ticks(a, b, orders = () => {}) {
  for (let i = 1; i <= 100; i++) {
    orders(a, i); orders(b, i);
    tick(a); tick(b);
    assert.equal(a.rng.a, b.rng.a, `rng diverged on tick ${i}`);
    assert.equal(serialize(a), serialize(b), `state diverged on tick ${i}`);
  }
}

test('save and load mid-war: 100 more ticks are identical (marches, battles, events)', () => {
  const a = game({ seed: 21, winPercent: 100 });
  a.states.A.capital = 'p2'; // on the border with B
  raiseArmy(a, 'A', 'infantry', 10); raiseArmy(a, 'A', 'cavalry', 3);
  raiseArmy(a, 'B', 'archers', 6);
  raiseArmy(a, 'C', 'infantry', 8);
  const armyOf = (g, sid) => Object.values(g.armies).find(x => x.stateId === sid && !x.targetProvinceId);
  assert.equal(ordersAttack(a, armyOf(a, 'A').id, 'p3'), true);
  for (let i = 0; i < 2; i++) tick(a); // saved while the army is on the march
  assert.ok(Object.values(a.armies).some(x => x.targetProvinceId), 'an army is marching at save time');
  const b = deserialize(serialize(a));
  const logAtSave = a.eventsFired ?? 0;
  const day0 = a.day;
  // both games get the same orders after the load: keep the war going
  const orders = (g, i) => {
    if (i % 7 !== 0) return;
    for (const sid of ['A', 'B', 'C']) {
      if (g.states[sid].eliminated) continue;
      raiseArmy(g, sid, 'infantry', 2);
      const army = armyOf(g, sid);
      if (!army) continue;
      const target = g.provinces[army.provinceId].landNeighbours.find(n => g.provinces[n].owner !== sid);
      if (target) ordersAttack(g, army.id, target);
    }
  };
  sameFor100Ticks(a, b, orders);
  assert.equal(a.day, day0 + 100);
  assert.ok((a.eventsFired ?? 0) > logAtSave, 'events fired after the load');
  assert.notEqual(a.provinces.p3.owner, 'B', 'the war moved the border');
  assert.deepEqual(checkEnd(a), checkEnd(b));
});

test('save and load on the real map after two years: 100 more ticks are identical', () => {
  const a = realGame(17); // a seed in which an event happens to fire during the 100 days after the load
  raiseArmy(a, 'rome', 'infantry', 20);
  for (let i = 0; i < 730; i++) tick(a);
  assert.ok(a.log.length > 3);
  assert.ok(Object.values(a.states).some(s => s.pseudo), 'rebels or invaders exist in the save');
  const b = deserialize(serialize(a));
  const fired = a.eventsFired;
  sameFor100Ticks(a, b);
  assert.ok(a.eventsFired > fired, 'events fired after the load');
});
