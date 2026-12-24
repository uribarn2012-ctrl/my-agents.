import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGame, tick, CLASSIC_RULES } from '../src/sim/state.js';
import {
  proposeAlliance, breakAlliance, trust, canAttack, areAllied, isTraitor,
  TRAITOR_DAYS, TRUST_MIN, TRUST_MAX, ALLIANCE_TRUST_THRESHOLD,
} from '../src/sim/diplomacy.js';
import { ordersAttack, raiseArmy, captureProvince } from '../src/sim/military.js';

function game() {
  const P = (id, owner, landNeighbours) => ({ id, owner, terrain: 'plains', landNeighbours, seaNeighbours: [] });
  return createGame({
    provinces: [P('a0', 'A', ['b0']), P('b0', 'B', ['a0', 'c0']), P('c0', 'C', ['b0']), P('d0', 'D', [])],
    states: ['A', 'B', 'C', 'D'].map(id => ({ id, name: id, gold: 5000 })),
    characters: [],
  }, { ...CLASSIC_RULES, seed: 1, winPercent: 60, playerStateId: 'A' });
}

test('alliances start as an empty JSON-serialisable array', () => {
  const g = game();
  assert.deepEqual(g.alliances, []);
  assert.equal(canAttack(g, 'A', 'B'), true);
});

test('proposeAlliance succeeds, allies cannot attack each other (canAttack and ordersAttack)', () => {
  const g = game();
  assert.equal(proposeAlliance(g, 'A', 'B'), true);
  assert.equal(areAllied(g, 'B', 'A'), true);
  assert.equal(canAttack(g, 'A', 'B'), false);
  assert.equal(canAttack(g, 'B', 'A'), false);
  assert.equal(canAttack(g, 'A', 'C'), true);
  assert.equal(raiseArmy(g, 'A', 'infantry', 2), true);
  const army = Object.values(g.armies)[0];
  assert.equal(ordersAttack(g, army.id, 'b0'), false);
});

test('alliance with self, unknown or already-allied state returns false', () => {
  const g = game();
  assert.equal(proposeAlliance(g, 'A', 'A'), false);
  assert.equal(proposeAlliance(g, 'A', 'Z'), false);
  assert.equal(proposeAlliance(g, 'A', 'B'), true);
  assert.equal(proposeAlliance(g, 'A', 'B'), false);
  assert.equal(g.alliances.length, 1);
});

test('breaking an alliance makes traitor and lowers every state trust toward the breaker', () => {
  const g = game();
  proposeAlliance(g, 'A', 'B');
  const before = ['B', 'C', 'D'].map(o => trust(g, o, 'A'));
  breakAlliance(g, 'A', 'B');
  assert.equal(areAllied(g, 'A', 'B'), false);
  assert.equal(canAttack(g, 'A', 'B'), true);
  assert.equal(isTraitor(g, 'A'), true);
  assert.equal(g.states.A.traitorUntil, g.day + TRAITOR_DAYS);
  ['B', 'C', 'D'].forEach((o, i) => assert.ok(trust(g, o, 'A') < before[i], `trust of ${o}`));
  // everyone else is not penalised
  assert.equal(isTraitor(g, 'B'), false);
});

test('trust stays inside its range', () => {
  const g = game();
  proposeAlliance(g, 'A', 'B');
  breakAlliance(g, 'A', 'B');
  for (const o of ['B', 'C', 'D']) {
    const t = trust(g, o, 'A');
    assert.ok(t >= TRUST_MIN && t <= TRUST_MAX);
  }
});

test('traitor flag clears after 1095 days', () => {
  const g = game();
  proposeAlliance(g, 'A', 'B');
  breakAlliance(g, 'A', 'B');
  const t0 = trust(g, 'C', 'A');
  g.day += TRAITOR_DAYS - 1;
  assert.equal(isTraitor(g, 'A'), true);
  g.day += 1;
  assert.equal(isTraitor(g, 'A'), false);
  assert.ok(trust(g, 'C', 'A') > t0);
});

test('a traitor is refused alliances while trust is below the threshold', () => {
  const g = game();
  proposeAlliance(g, 'A', 'B');
  breakAlliance(g, 'A', 'B');
  assert.ok(trust(g, 'C', 'A') < ALLIANCE_TRUST_THRESHOLD);
  assert.equal(proposeAlliance(g, 'A', 'C'), false);
  g.day += TRAITOR_DAYS;
  assert.equal(proposeAlliance(g, 'A', 'C'), true);
});

test('breakAlliance when not allied does nothing', () => {
  const g = game();
  breakAlliance(g, 'A', 'B');
  assert.equal(isTraitor(g, 'A'), false);
});

test('eliminated state can neither propose nor receive', () => {
  const g = game();
  g.states.D.eliminated = true;
  assert.equal(proposeAlliance(g, 'D', 'A'), false);
  assert.equal(proposeAlliance(g, 'A', 'D'), false);
});

test('alliances dissolve when a party is eliminated', () => {
  const g = game();
  proposeAlliance(g, 'B', 'C');
  proposeAlliance(g, 'A', 'B');
  assert.equal(g.alliances.length, 2);
  captureProvince(g, 'b0', 'A'); // B had only b0 -> eliminated
  assert.equal(g.states.B.eliminated, true);
  assert.deepEqual(g.alliances, []);
  assert.equal(isTraitor(g, 'A'), false); // dissolution is not betrayal
});

test('alliance state survives a JSON round trip', () => {
  const g = game();
  proposeAlliance(g, 'A', 'B');
  breakAlliance(g, 'A', 'B');
  proposeAlliance(g, 'C', 'D');
  const copy = JSON.parse(JSON.stringify({ alliances: g.alliances, states: g.states }));
  assert.deepEqual(copy.alliances, ['C|D']);
  assert.equal(copy.states.A.traitorUntil, g.states.A.traitorUntil);
  const h = game();
  h.alliances = copy.alliances;
  assert.equal(areAllied(h, 'D', 'C'), true);
});

test('tick keeps working with alliances', () => {
  const g = game();
  proposeAlliance(g, 'A', 'B');
  tick(g);
  assert.equal(areAllied(g, 'A', 'B'), true);
});
