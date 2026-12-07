import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGame, tick, CLASSIC_RULES } from '../src/sim/state.js';
import {
  raiseArmy, appointGeneral, ordersAttack, resolveBattle, captureProvince,
  provincesOwned, expectedStrength, advanceArmies,
} from '../src/sim/military.js';

// A(a0..a2) and B(b0,b1) on a line a0-a1-a2-b0-b1; island 'isl' owned by B (sea only); 'sea' owned by A reached by sea only.
function game(terrain = 'plains', seed = 1) {
  const P = (id, owner, landNeighbours, extra = {}) => ({ id, owner, terrain, landNeighbours, seaNeighbours: [], ...extra });
  return createGame({
    provinces: [
      P('a0', 'A', ['a1']), P('a1', 'A', ['a0', 'a2']), P('a2', 'A', ['a1', 'b0']),
      P('b0', 'B', ['a2', 'b1']), P('b1', 'B', ['b0']),
      P('isl', 'B', [], { terrain: 'island', seaNeighbours: ['a0'] }),
    ],
    states: [{ id: 'A', name: 'א', capital: 'a2', gold: 5000, rulerId: 'ca' }, { id: 'B', name: 'ב', capital: 'b0', gold: 5000, rulerId: 'cb' }],
    characters: [
      { id: 'ca', stateId: 'A', traits: [], birthYear: -90 },
      { id: 'cb', stateId: 'B', traits: [], birthYear: -90 },
      { id: 'tac', stateId: 'A', traits: ['tactician'], birthYear: -90 },
    ],
  }, { ...CLASSIC_RULES, seed, winPercent: 60, playerStateId: 'A' });
}
const armyOf = (g, sid) => Object.values(g.armies).find(a => a.stateId === sid);

test('raiseArmy creates army at capital, spends gold, respects cap', () => {
  const g = game();
  const gold = g.states.A.gold;
  assert.equal(raiseArmy(g, 'A', 'infantry', 5), true);
  const a = armyOf(g, 'A');
  assert.equal(a.provinceId, 'a2');
  assert.equal(a.units.infantry, 5);
  assert.equal(g.states.A.units.infantry, 5);
  assert.equal(g.states.A.gold, gold - 50);
  assert.equal(raiseArmy(g, 'A', 'cavalry', 2), true);
  assert.equal(Object.values(g.armies).filter(x => x.stateId === 'A').length, 1);
  assert.equal(raiseArmy(g, 'A', 'infantry', 999), false);
  assert.equal(raiseArmy(g, 'A', 'dragon', 1), false);
});

test('cavalry beats archers on plains and loses on mountains', () => {
  for (const [terrain, cavWins] of [['plains', true], ['mountains', false]]) {
    let cavW = 0;
    for (let seed = 1; seed <= 40; seed++) {
      const g = game(terrain, seed);
      g.armies = {
        x: { id: 'x', stateId: 'A', provinceId: 'a2', units: { cavalry: 10 }, generalId: null },
        y: { id: 'y', stateId: 'B', provinceId: 'b0', units: { archers: 10 }, generalId: null },
      };
      if (resolveBattle(g, g.armies.x, g.armies.y).winner === 'a') cavW++;
    }
    assert.equal(cavW, cavWins ? 40 : 0, terrain);
    const g = game(terrain);
    const ex = expectedStrength(g, { units: { cavalry: 10 } }, { units: { archers: 10 } }, terrain, false);
    const ey = expectedStrength(g, { units: { archers: 10 } }, { units: { cavalry: 10 } }, terrain, true);
    assert.equal(ex > ey, cavWins);
  }
});

test('tactician general improves strength and outcome', () => {
  const g = game();
  const mk = gen => ({ stateId: 'A', units: { infantry: 10 }, generalId: gen });
  const foe = { stateId: 'B', units: { infantry: 10 }, generalId: null };
  assert.ok(expectedStrength(g, mk('tac'), foe, 'plains', false) > expectedStrength(g, mk(null), foe, 'plains', false));
  g.armies = {
    x: { id: 'x', stateId: 'A', provinceId: 'a2', units: { infantry: 10 }, generalId: null },
    y: { id: 'y', stateId: 'B', provinceId: 'a2', units: { infantry: 10 }, generalId: null },
  };
  g.armies.x.generalId = 'tac';
  const r = resolveBattle(g, g.armies.x, g.armies.y);
  assert.equal(r.winner, 'a');
  assert.ok(r.lossesA < r.lossesB);
});

test('appointGeneral sets the general', () => {
  const g = game();
  raiseArmy(g, 'A', 'infantry', 1);
  const a = armyOf(g, 'A');
  appointGeneral(g, a.id, 'tac');
  assert.equal(a.generalId, 'tac');
});

test('ordersAttack: land neighbour only, not own, not allied; sea-separated and islands refused', () => {
  const g = game();
  raiseArmy(g, 'A', 'infantry', 3);
  const a = armyOf(g, 'A');           // at a2
  assert.equal(ordersAttack(g, a.id, 'isl'), false);
  assert.equal(ordersAttack(g, a.id, 'b1'), false);   // not adjacent
  assert.equal(ordersAttack(g, a.id, 'a1'), false);   // own
  g.alliances = new Set(['A|B']);
  assert.equal(ordersAttack(g, a.id, 'b0'), false);   // allied
  g.alliances = new Set();
  assert.equal(ordersAttack(g, a.id, 'b0'), true);
  assert.equal(a.targetProvinceId, 'b0');
  assert.ok(a.daysLeft >= 1);
  assert.equal(ordersAttack(g, 'nope', 'b0'), false);
});

test('island army with no land border is idle, not stuck, and cannot attack', () => {
  const g = game();
  g.states.B.capital = 'isl';
  raiseArmy(g, 'B', 'infantry', 2);
  const a = armyOf(g, 'B');
  assert.equal(a.provinceId, 'isl');
  assert.equal(ordersAttack(g, a.id, 'a0'), false);
  for (let i = 0; i < 10; i++) advanceArmies(g);
  assert.equal(a.provinceId, 'isl');
  assert.equal(a.targetProvinceId ?? null, null);
});

test('captureProvince changes owner and provincesOwned', () => {
  const g = game();
  assert.equal(provincesOwned(g, 'A'), 3);
  captureProvince(g, 'b1', 'A');
  assert.equal(g.provinces.b1.owner, 'A');
  assert.equal(provincesOwned(g, 'A'), 4);
  assert.equal(provincesOwned(g, 'B'), 2);
});

test('capturing capital moves it; losing last province eliminates and removes armies', () => {
  const g = game();
  captureProvince(g, 'b0', 'A');
  assert.ok(['b1', 'isl'].includes(g.states.B.capital));
  g.states.B.capital = 'b1';
  raiseArmy(g, 'B', 'infantry', 2);
  captureProvince(g, 'b1', 'A');
  captureProvince(g, 'isl', 'A');
  assert.equal(g.states.B.eliminated, true);
  assert.equal(provincesOwned(g, 'B'), 0);
  assert.equal(Object.values(g.armies).some(a => a.stateId === 'B'), false);
  assert.equal(g.states.B.units.infantry, 0);
  assert.ok(g.states.B);
});

test('battle with an empty side does not crash', () => {
  const g = game();
  const full = { stateId: 'A', units: { infantry: 5 }, generalId: null };
  const empty = { stateId: 'B', units: {}, generalId: null };
  let r = resolveBattle(g, full, empty);
  assert.equal(r.winner, 'a'); assert.equal(r.lossesA, 0); assert.equal(r.lossesB, 0);
  r = resolveBattle(g, empty, full);
  assert.equal(r.winner, 'b');
  r = resolveBattle(g, { units: {} }, { units: {} });
  assert.ok(['a', 'b'].includes(r.winner));
});

test('army marches, wins, and captures the province', () => {
  const g = game();
  raiseArmy(g, 'A', 'infantry', 8);
  const a = armyOf(g, 'A');
  assert.equal(ordersAttack(g, a.id, 'b0'), true);
  for (let i = 0; i < 30; i++) advanceArmies(g);
  assert.equal(g.provinces.b0.owner, 'A');
  assert.equal(a.provinceId, 'b0');
  assert.equal(a.targetProvinceId, null);
});

test('defending army beats a weaker attacker; attacker stays home', () => {
  const g = game();
  raiseArmy(g, 'A', 'infantry', 2);
  g.states.B.capital = 'b0';
  raiseArmy(g, 'B', 'infantry', 9);
  const a = armyOf(g, 'A');
  ordersAttack(g, a.id, 'b0');
  for (let i = 0; i < 30; i++) advanceArmies(g);
  assert.equal(g.provinces.b0.owner, 'B');
  assert.equal(a.provinceId === 'a2' || g.armies[a.id] === undefined, true);
});

test('365 ticks change gold and age characters; deterministic', () => {
  const run = () => {
    const g = game();
    const gold = g.states.A.gold;
    for (let i = 0; i < 365; i++) tick(g, []);
    return { g, gold };
  };
  const { g, gold } = run();
  assert.notEqual(g.states.A.gold, gold);
  assert.equal(g.agedYears, 1);
  assert.deepEqual(run().g, g);
});
