import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createGame, tick, CLASSIC_RULES } from '../src/sim/state.js';

const scenario = () => ({
  provinces: [
    { id: 'p1', owner: 's1' },
    { id: 'p2', owner: 's1' },
    { id: 'p3', owner: 's2' },
  ],
  states: [
    { id: 's1', name: 'א' },
    { id: 's2', name: 'ב' },
  ],
  characters: [{ id: 'c1', stateId: 's1' }],
});
const opts = (seed = 1) => ({ ...CLASSIC_RULES, seed, winPercent: 60, playerStateId: 's1' });

test('createGame starts at day 0 with keyed objects', () => {
  const g = createGame(scenario(), opts());
  assert.equal(g.day, 0);
  assert.deepEqual(Object.keys(g.provinces), ['p1', 'p2', 'p3']);
  assert.equal(g.states.s2.name, 'ב');
  assert.equal(g.characters.c1.stateId, 's1');
  assert.deepEqual(g.log, []);
  assert.equal(g.options.winPercent, 60);
});

test('tick twice gives day 2', () => {
  const g = createGame(scenario(), opts());
  tick(g, []);
  const r = tick(g, []);
  assert.equal(r, g);
  assert.equal(g.day, 2);
});

test('same seed, no commands: deep-equal after 50 ticks', () => {
  const a = createGame(scenario(), opts(7));
  const b = createGame(scenario(), opts(7));
  for (let i = 0; i < 50; i++) { tick(a, []); tick(b, []); }
  assert.equal(a.day, 50);
  assert.deepEqual(a, b);
});
