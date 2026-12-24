import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGame, CLASSIC_RULES } from '../src/sim/state.js';
import { traitMod } from '../src/sim/traits.js';
import { ageCharacters, succeed, killCharacter, currentYear } from '../src/sim/characters.js';
import traits from '../data/traits.json' with { type: 'json' };

const traitIds = new Set(traits.map(t => t.id));

function game(seed = 1, chars) {
  return createGame({
    provinces: [{ id: 'p1', owner: 'S', terrain: 'plains' }],
    states: [{ id: 'S', name: 'ס', rulerId: 'r' }, { id: 'T', name: 'ט', rulerId: 'tr' }],
    characters: chars ?? [
      { id: 'r', name: 'שליט', dynasty: 'd', birthYear: -100, traits: [], stateId: 'S' },
      { id: 'tr', name: 'שליט ב', dynasty: 'e', birthYear: -90, traits: [], stateId: 'T' },
    ],
  }, { ...CLASSIC_RULES, seed, winPercent: 60, playerStateId: 'S' });
}
const runYears = (g, years) => { for (let d = 1; d <= years * 365; d++) { g.day = d; ageCharacters(g); } };

test('traitMod sums modifiers; unknown traits and missing keys give 0', () => {
  assert.equal(traitMod({ traits: ['greedy', 'diligent'] }, 'income'), 0.2);
  assert.equal(traitMod({ traits: ['sickly', 'drunkard'] }, 'lifespan'), -15);
  assert.equal(traitMod({ traits: ['greedy', 'nonexistent'] }, 'armyStrength'), 0);
  assert.equal(traitMod({}, 'income'), 0);
});

test('calendar: day 0 is 52 BC', () => {
  assert.equal(currentYear({ day: 0 }), -52);
  assert.equal(currentYear({ day: 365 }), -51);
});

test('ruler dies with a child: child inherits, no leaderless', () => {
  const g = game(1, [
    { id: 'r', name: 'א', dynasty: 'd', birthYear: -100, traits: [], stateId: 'S', childrenIds: ['k1', 'k2'] },
    { id: 'k1', name: 'ב', dynasty: 'd', birthYear: -75, traits: [], stateId: 'S', parentId: 'r' },
    { id: 'k2', name: 'ג', dynasty: 'd', birthYear: -80, traits: [], stateId: 'S', parentId: 'r' },
    { id: 'tr', name: 'ד', dynasty: 'e', birthYear: -90, traits: [], stateId: 'T' },
  ]);
  killCharacter(g, 'r');
  assert.equal(g.states.S.rulerId, 'k2'); // eldest child
  assert.equal(g.characters.r.alive, false);
  assert.equal(g.states.S.leaderless, 0);
});

test('no children: eldest living sibling inherits', () => {
  const g = game(1, [
    { id: 'r', name: 'א', dynasty: 'd', birthYear: -100, traits: [], stateId: 'S', parentId: 'f' },
    { id: 'b1', name: 'ב', dynasty: 'd', birthYear: -90, traits: [], stateId: 'S', parentId: 'f' },
    { id: 'b2', name: 'ג', dynasty: 'd', birthYear: -95, traits: [], stateId: 'S', parentId: 'f' },
    { id: 'tr', name: 'ד', dynasty: 'e', birthYear: -90, traits: [], stateId: 'T' },
  ]);
  killCharacter(g, 'r');
  assert.equal(g.states.S.rulerId, 'b2');
});

test('no relatives: generated heir, valid ruler, leaderless 365 days that expire', () => {
  const g = game();
  killCharacter(g, 'r');
  const heirId = g.states.S.rulerId;
  assert.ok(heirId && heirId !== 'r');
  const heir = g.characters[heirId];
  assert.equal(heir.alive, true);
  assert.equal(heir.stateId, 'S');
  assert.ok(heir.name && heir.traits.length >= 1 && heir.traits.every(t => traitIds.has(t)));
  assert.ok(currentYear(g) - heir.birthYear >= 16);
  assert.equal(g.states.S.leaderless, 365);
  g.day = 200; ageCharacters(g);
  assert.ok(g.states.S.leaderless > 0);
  g.day = 400; ageCharacters(g);
  assert.equal(g.states.S.leaderless, 0);
});

test('succeed returns the new ruler id and never leaves ruler undefined', () => {
  const g = game();
  g.states.S.rulerId = undefined;
  const id = succeed(g, 'S');
  assert.equal(g.states.S.rulerId, id);
  assert.ok(g.characters[id]);
  // repeated deaths with no relatives keep producing valid rulers and unique ids
  const ids = new Set([id]);
  for (let i = 0; i < 10; i++) { killCharacter(g, g.states.S.rulerId); ids.add(g.states.S.rulerId); assert.ok(g.characters[g.states.S.rulerId].alive); }
  assert.equal(ids.size, 11);
});

test('ruler older than lifespan dies within 5 simulated years', () => {
  for (let seed = 1; seed <= 20; seed++) {
    const g = game(seed, [
      { id: 'r', name: 'א', dynasty: 'd', birthYear: -125, traits: ['robust'], stateId: 'S' }, // age 73 > 70
      { id: 'tr', name: 'ד', dynasty: 'e', birthYear: -30, traits: [], stateId: 'T' },
    ]);
    runYears(g, 5);
    assert.equal(g.characters.r.alive, false, `seed ${seed}`);
    assert.notEqual(g.states.S.rulerId, 'r');
    assert.ok(g.characters[g.states.S.rulerId].alive);
  }
});

test('ageCharacters acts only on year turnover (safe to call daily)', () => {
  const g = game(3);
  const before = JSON.stringify(g.characters);
  for (let d = 1; d < 365; d++) { g.day = d; ageCharacters(g); }
  assert.equal(JSON.stringify(g.characters), before);
});

function crowd(seed) {
  const chars = [];
  for (let i = 0; i < 30; i++) chars.push({ id: `c${i}`, name: `n${i}`, dynasty: 'd', birthYear: -110 + i, traits: [], stateId: i < 15 ? 'S' : 'T' });
  const g = game(seed, chars);
  g.states.S.rulerId = 'c0'; g.states.T.rulerId = 'c15';
  return g;
}

test('determinism: same seed same results over many years; different seed differs', () => {
  const a = crowd(7), b = crowd(7), c = crowd(8);
  runYears(a, 15); runYears(b, 15); runYears(c, 15);
  assert.deepEqual(a, b);
  assert.notDeepEqual(JSON.stringify(a.characters), JSON.stringify(c.characters));
  for (const g of [a, b, c]) for (const s of Object.values(g.states)) assert.ok(g.characters[s.rulerId]?.alive);
});
