import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGame, CLASSIC_RULES } from '../src/sim/state.js';
import { computeIncome, armyCap, applyEconomy, raiseUnits } from '../src/sim/economy.js';

function game(nA, nB = 1) {
  const provinces = [];
  for (let i = 0; i < nA; i++) provinces.push({ id: `a${i}`, owner: 'A', terrain: 'plains' });
  for (let i = 0; i < nB; i++) provinces.push({ id: `b${i}`, owner: 'B', terrain: 'plains' });
  return createGame(
    { provinces, states: [{ id: 'A', name: 'א' }, { id: 'B', name: 'ב' }], characters: [] },
    { ...CLASSIC_RULES, seed: 1, winPercent: 60, playerStateId: 'A' });
}

test('10 provinces without army earn more than 2', () => {
  const big = game(10), small = game(2);
  assert.ok(computeIncome(big, 'A') > computeIncome(small, 'A'));
});

test('ports and development raise income', () => {
  const g = game(2);
  const base = computeIncome(g, 'A');
  g.provinces.a0.terrain = 'coast';
  const withPort = computeIncome(g, 'A');
  assert.ok(withPort > base);
  g.provinces.a1.development = 3;
  assert.ok(computeIncome(g, 'A') > withPort);
});

test('huge army on 1 province yields income <= 0', () => {
  const g = game(1);
  g.states.A.units.infantry = 1000;
  assert.ok(computeIncome(g, 'A') <= 0);
});

test('army cap grows with provinces; raiseUnits refuses at cap', () => {
  const g = game(2);
  assert.ok(armyCap(game(10), 'A') > armyCap(g, 'A'));
  g.states.A.gold = 100000;
  const cap = armyCap(g, 'A');
  assert.equal(raiseUnits(g, 'A', 'infantry', cap), true);
  assert.equal(raiseUnits(g, 'A', 'infantry', 1), false);
  assert.equal(g.states.A.units.infantry, cap);
});

test('raiseUnits needs gold', () => {
  const g = game(2);
  g.states.A.gold = 0;
  assert.equal(raiseUnits(g, 'A', 'infantry', 1), false);
});

test('applyEconomy adds income to gold for every state', () => {
  const g = game(4);
  const exp = computeIncome(g, 'A');
  const g0 = g.states.A.gold;
  applyEconomy(g);
  assert.equal(g.states.A.gold, g0 + exp);
});

test('ruler income trait changes income', () => {
  const g = game(4);
  g.characters.r = { id: 'r', traits: ['greedy', 'diligent'], alive: true };
  const before = computeIncome(g, 'A');
  g.states.A.rulerId = 'r';
  assert.ok(computeIncome(g, 'A') > before);
});
