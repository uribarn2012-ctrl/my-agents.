import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createGame, tick, CLASSIC_RULES } from '../src/sim/state.js';
import { computeIncome } from '../src/sim/economy.js';
import { proposeAlliance } from '../src/sim/diplomacy.js';
import {
  EVENTS, maybeFireEvents, fireEvent, applyEffect, effectTextHe,
  DAILY_EVENT_CHANCE, LOG_CAP, PSEUDO_STATES, provinceLabel, setProvinceNamesHe,
} from '../src/sim/events.js';

const load = p => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const HEBREW = /[֐-׿]/;
const KINDS = ['plague', 'revolt', 'invasion', 'battle', 'other'];
const EFFECT_TYPES = ['unrest', 'armyLoss', 'spawnArmy', 'incomeMod'];

// A(a0..a2) - B(b0,b1) on a line.
function game(seed = 1) {
  const P = (id, owner, landNeighbours, terrain = 'plains') => ({ id, name: id.toUpperCase(), owner, terrain, landNeighbours, seaNeighbours: [] });
  return createGame({
    provinces: [
      P('a0', 'A', ['a1'], 'coast'), P('a1', 'A', ['a0', 'a2']), P('a2', 'A', ['a1', 'b0'], 'hills'),
      P('b0', 'B', ['a2', 'b1'], 'forest'), P('b1', 'B', ['b0'], 'mountains'),
    ],
    states: [{ id: 'A', name: 'ממלכת א', capital: 'a2', rulerId: 'ca' }, { id: 'B', name: 'ממלכת ב', capital: 'b0', rulerId: 'cb' }],
    characters: [
      { id: 'ca', stateId: 'A', traits: [], birthYear: -80 },
      { id: 'cb', stateId: 'B', traits: [], birthYear: -80 },
    ],
  }, { ...CLASSIC_RULES, seed, winPercent: 60, playerStateId: 'A' });
}

function realGame(seed = 3) {
  const map = load('../data/map_52bc.json');
  const start = load('../data/start_52bc.json');
  return createGame({ provinces: map.provinces, states: start.states, characters: start.characters },
    { seed, winPercent: 40, playerStateId: 'rome' });
}

const allNumbersFinite = (v, path = 'state') => {
  if (typeof v === 'number') assert.ok(Number.isFinite(v), `${path} = ${v}`);
  else if (v && typeof v === 'object') for (const [k, x] of Object.entries(v)) if (k !== 'rng') allNumbersFinite(x, `${path}.${k}`);
};

test('events.json: at least 20 well-formed events with explanatory Hebrew text', () => {
  const raw = load('../data/events.json');
  assert.ok(raw.length >= 20, `only ${raw.length}`);
  assert.equal(new Set(raw.map(e => e.id)).size, raw.length);
  for (const e of raw) {
    assert.ok(KINDS.includes(e.kind), `${e.id} kind`);
    assert.ok(HEBREW.test(e.textHe) && e.textHe.length >= 60, `${e.id} text too short to explain anything`);
    assert.ok(e.textHe.includes('{state}') && e.textHe.includes('{province}'), `${e.id} must name the state and the province`);
    assert.ok(!/[\u0590-\u05FF][{]/.test(e.textHe), `${e.id}: a Hebrew prefix letter touches a placeholder`);
    assert.ok(e.weight > 0, `${e.id} weight`);
    assert.ok(Array.isArray(e.effects) && e.effects.length > 0, `${e.id} effects`);
    for (const f of e.effects) {
      assert.ok(EFFECT_TYPES.includes(f.type), `${e.id} effect ${f.type}`);
      assert.ok(HEBREW.test(effectTextHe(f)), `${e.id} effect text`);
    }
    for (const k of Object.keys(e.conditions ?? {})) {
      assert.ok(['terrain', 'regions', 'stateIds', 'minProvinces', 'maxProvinces', 'hasArmy'].includes(k), `${e.id} condition ${k}`);
    }
  }
  for (const k of KINDS) assert.ok(raw.some(e => e.kind === k), `no ${k} event`);
  for (const t of EFFECT_TYPES) assert.ok(raw.some(e => e.effects.some(f => f.type === t)), `no ${t} effect`);
  assert.equal(EVENTS.length, raw.length);
});

test('every event can fire somewhere on the real 52 BC map', () => {
  for (const e of EVENTS) {
    const g = realGame();
    for (const st of Object.values(g.states)) st.units.infantry = 10; // so army events have a target
    const rec = fireEvent(g, e.id);
    assert.ok(rec, `${e.id} has no valid target on the real map`);
    assert.equal(rec.kind, e.kind);
    assert.ok(!/[{}]/.test(rec.textHe), `${e.id} unfilled placeholder: ${rec.textHe}`);
    assert.ok(!/[\u0590-\u05FF][A-Za-z]/.test(rec.textHe), `${e.id} Hebrew letter glued to a Latin one: ${rec.textHe}`);
    allNumbersFinite(g);
  }
});

test('fixed seed: the same events fire on the same days', () => {
  const a = game(11), b = game(11), c = game(12);
  for (let i = 0; i < 1500; i++) { tick(a); tick(b); tick(c); }
  assert.ok(a.log.length >= 3, `only ${a.log.length} events in 1500 days`);
  assert.deepEqual(a.log, b.log);
  assert.deepEqual(a, b);
  assert.notDeepEqual(a.log.map(l => [l.day, l.eventId]), c.log.map(l => [l.day, l.eventId]));
});

test('rate: roughly one event per 60 days world-wide', () => {
  assert.ok(Math.abs(DAILY_EVENT_CHANCE - 1 / 60) < 1e-9);
  const g = realGame(5);
  for (let d = 1; d <= 6000; d++) { g.day = d; maybeFireEvents(g); } // events only: nobody gets conquered
  const fired = g.eventsFired;
  assert.ok(fired > 60 && fired < 150, `${fired} events in 6000 days`);
});

test('maybeFireEvents returns the fired records and logs them with Hebrew text', () => {
  const g = game(2);
  let got = [];
  for (let d = 1; d <= 2000 && got.length === 0; d++) { g.day = d; got = maybeFireEvents(g); }
  assert.equal(got.length, 1);
  const rec = g.log[g.log.length - 1];
  assert.deepEqual(rec, got[0]);
  assert.equal(rec.day, g.day);
  assert.ok(HEBREW.test(rec.textHe));
  assert.ok(['A', 'B'].includes(rec.stateId));
  assert.ok(KINDS.includes(rec.kind));
  assert.ok(rec.textHe.includes(g.states[rec.stateId].name), 'text names the state it hit');
});

test('plague reduces income for its duration, then income recovers', () => {
  const g = game();
  g.options.bots = false; // a still world: this test measures income only
  const before = computeIncome(g, 'A');
  const incomeB = computeIncome(g, 'B');
  const plague = EVENTS.find(e => e.kind === 'plague' && e.effects.some(f => f.type === 'unrest'));
  const days = plague.effects.find(f => f.type === 'unrest').days;
  const rec = fireEvent(g, plague.id, { stateId: 'A' });
  g.rng = { next: () => 0.999, int: (a) => a, pick: (a) => a[0] }; // no further events, nobody dies
  assert.equal(rec.stateId, 'A');
  assert.equal(rec.kind, 'plague');
  assert.equal(g.log.length, 1);
  tick(g);
  assert.ok(computeIncome(g, 'A') < before, 'income drops');
  assert.equal(computeIncome(g, 'B'), incomeB, 'other state untouched');
  for (let i = 1; i < days; i++) tick(g);
  assert.ok(computeIncome(g, 'A') < before, 'still reduced on the last day');
  const goldBefore = g.states.A.gold;
  tick(g);
  assert.equal(computeIncome(g, 'A'), before, 'income back to normal');
  assert.equal(g.states.A.gold, goldBefore + before, 'full income is paid again');
  assert.deepEqual(g.states.A.modifiers, []);
});

test('unrest and incomeMod are timed multipliers that stack', () => {
  const g = game();
  const base = computeIncome(g, 'A');
  applyEffect(g, { type: 'unrest', amount: 0.5, days: 10 }, { stateId: 'A', provinceId: 'a0' });
  assert.equal(computeIncome(g, 'A'), base * 0.5);
  applyEffect(g, { type: 'incomeMod', mult: 1.5, days: 5 }, { stateId: 'A', provinceId: 'a0' });
  assert.equal(computeIncome(g, 'A'), base * 0.75);
  g.day = 6;
  assert.equal(computeIncome(g, 'A'), base * 0.5);
  g.day = 11;
  assert.equal(computeIncome(g, 'A'), base);
});

test('armyLoss removes a percent of the units, in armies and in the state total', () => {
  const g = game();
  g.states.A.units.infantry = 30; g.states.A.units.cavalry = 10;
  g.armies.x = { id: 'x', stateId: 'A', provinceId: 'a2', units: { infantry: 20, cavalry: 10 }, generalId: null, targetProvinceId: null, daysLeft: 0 };
  g.states.B.units.archers = 10;
  applyEffect(g, { type: 'armyLoss', percent: 20 }, { stateId: 'A', provinceId: 'a2' });
  assert.deepEqual(g.armies.x.units, { infantry: 16, cavalry: 8 });
  assert.equal(g.states.A.units.infantry, 24); // 16 in the army + 8 of the 10 unattached
  assert.equal(g.states.A.units.cavalry, 8);
  assert.equal(g.states.B.units.archers, 10);
  applyEffect(g, { type: 'armyLoss', percent: 100 }, { stateId: 'A', provinceId: 'a2' });
  assert.equal(g.armies.x, undefined, 'an emptied army is removed');
  assert.equal(g.states.A.units.infantry, 0);
});

test('spawnArmy lazily creates a pseudo state whose army takes an undefended province', () => {
  const g = game();
  assert.equal(g.states.rebels, undefined);
  applyEffect(g, { type: 'spawnArmy', owner: 'rebels', units: { infantry: 6 }, days: 5 }, { stateId: 'A', provinceId: 'a1' });
  const reb = g.states.rebels;
  assert.equal(reb.pseudo, true);
  assert.ok(HEBREW.test(reb.name));
  assert.equal(reb.units.infantry, 6);
  const army = Object.values(g.armies).find(a => a.stateId === 'rebels');
  assert.equal(army.provinceId, 'a1');
  assert.deepEqual(army.units, { infantry: 6 });
  g.rng = { next: () => 0.999, int: (a) => a, pick: (a) => a[0] };
  for (let i = 0; i < 4; i++) tick(g);
  assert.equal(g.provinces.a1.owner, 'A', 'the owner gets a warning period');
  tick(g);
  assert.equal(g.provinces.a1.owner, 'rebels');
  assert.equal(reb.gold, 0, 'pseudo states have no treasury');
  for (let i = 0; i < 400; i++) tick(g);
  allNumbersFinite(g);
  assert.ok('invaders' in PSEUDO_STATES && 'rebels' in PSEUDO_STATES);
});

test('a spawned army that is beaten by the garrison is scattered', () => {
  const g = game();
  g.states.A.units.infantry = 40;
  g.armies.x = { id: 'x', stateId: 'A', provinceId: 'a1', units: { infantry: 40 }, generalId: null, targetProvinceId: null, daysLeft: 0 };
  applyEffect(g, { type: 'spawnArmy', owner: 'invaders', units: { infantry: 4 }, days: 3 }, { stateId: 'A', provinceId: 'a1' });
  g.rng = { next: () => 0.5, int: (a) => a, pick: (a) => a[0] };
  for (let i = 0; i < 3; i++) tick(g);
  assert.equal(g.provinces.a1.owner, 'A');
  assert.equal(Object.values(g.armies).filter(a => a.stateId === 'invaders').length, 0);
  assert.equal(g.states.invaders.units.infantry, 0);
});

test('pseudo states cannot be allied with', () => {
  const g = game();
  applyEffect(g, { type: 'spawnArmy', owner: 'rebels', units: { infantry: 6 }, days: 5 }, { stateId: 'A', provinceId: 'a1' });
  assert.equal(proposeAlliance(g, 'B', 'rebels'), false);
  assert.equal(proposeAlliance(g, 'rebels', 'B'), false);
});

test('no event fires for an eliminated or pseudo state', () => {
  const g = game(9);
  g.states.B.eliminated = true; // artificially: still on the map, but out of the game
  g.states.rebels = { id: 'rebels', name: 'מורדים', pseudo: true, gold: 0, units: { infantry: 0 }, leaderless: 0, capital: null };
  g.provinces.b1.owner = 'rebels';
  for (let d = 1; d <= 4000; d++) { g.day = d; maybeFireEvents(g); }
  assert.ok(g.eventsFired > 30);
  assert.ok(g.log.every(l => l.stateId === 'A'), 'only the live state is targeted');
  for (const e of EVENTS) assert.equal(fireEvent(g, e.id, { stateId: 'B' }), null);
  // and with nobody left alive, nothing fires at all
  const h = game(9);
  h.states.A.eliminated = true; h.states.B.eliminated = true;
  for (let i = 0; i < 2000; i++) tick(h);
  assert.equal(h.log.length, 0);
});

test('the log is capped', () => {
  const g = game();
  for (let i = 0; i < LOG_CAP + 50; i++) { g.day = i; fireEvent(g, EVENTS[0].id, { stateId: 'A' }); }
  assert.equal(g.log.length, LOG_CAP);
  assert.equal(g.log[g.log.length - 1].day, LOG_CAP + 49);
  assert.equal(g.log[0].day, 50);
});

test('five years with every state on the real map: completes, no NaN', () => {
  const g = realGame(7);
  for (let i = 0; i < 365 * 5; i++) tick(g);
  assert.equal(g.day, 1825);
  assert.ok(g.log.length >= 10, `${g.log.length} events`);
  allNumbersFinite(g);
  for (const l of g.log) {
    assert.ok(HEBREW.test(l.textHe));
    assert.ok(g.states[l.stateId] && !g.states[l.stateId].pseudo);
  }
  const h = realGame(7); // same seed again: the first year replays identically
  for (let i = 0; i < 365; i++) tick(h);
  assert.ok(h.log.length > 0);
  assert.deepEqual(h.log, g.log.slice(0, h.log.length));
});

test('rendered texts never glue a Hebrew letter to a Latin province name', () => {
  for (const e of EVENTS) {
    const g = game();
    for (const st of Object.values(g.states)) st.units.infantry = 10;
    for (const p of Object.values(g.provinces)) { p.name = 'Sagala'; p.terrain = e.conditions?.terrain?.[0] ?? p.terrain; }
    const c = e.conditions ?? {};
    delete g.states.A.eliminated;
    // conditions this tiny map cannot meet (regions, big realms) are applied directly
    const rec = (c.regions || c.minProvinces) ? (() => {
      for (const f of e.effects) applyEffect(g, f, { stateId: 'A', provinceId: 'a1' }, e.id);
      return { textHe: [e.textHe.replaceAll('{state}', g.states.A.name).replaceAll('{province}', provinceLabel(g, 'a1')), ...e.effects.map(effectTextHe)].join(' ') };
    })() : fireEvent(g, e.id, { stateId: 'A' });
    assert.ok(rec, e.id);
    assert.ok(rec.textHe.includes('Sagala') && rec.textHe.includes('ממלכת א'), e.id);
    assert.ok(!/[\u0590-\u05FF][A-Za-z]/.test(rec.textHe), `${e.id}: ${rec.textHe}`);
    assert.ok(!/[A-Za-z][\u0590-\u05FF]/.test(rec.textHe), `${e.id}: ${rec.textHe}`);
  }
});

test('provinceLabel: Latin name when there is no Hebrew lookup, Hebrew name when there is', () => {
  const g = game();
  assert.equal(provinceLabel(g, 'a0'), 'A0');
  delete g.provinces.a0.name;
  assert.equal(provinceLabel(g, 'a0'), 'a0');
  assert.equal(provinceLabel(g, 'nowhere'), 'nowhere');
  try {
    setProvinceNamesHe({ a1: 'רומא' });
    assert.equal(provinceLabel(g, 'a1'), 'רומא');
    assert.equal(provinceLabel(g, 'a2'), 'A2');
    const rec = fireEvent(g, 'famine', { provinceId: 'a1' });
    assert.ok(rec.textHe.includes('באזור רומא'));
    setProvinceNamesHe([{ id: 'a2', nameHe: 'קפואה' }]);
    assert.equal(provinceLabel(g, 'a2'), 'קפואה');
  } finally { setProvinceNamesHe({}); }
});
