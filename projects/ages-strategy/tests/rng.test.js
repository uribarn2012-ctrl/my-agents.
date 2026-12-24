import { test } from 'node:test';
import assert from 'node:assert/strict';
import { makeRng } from '../src/sim/rng.js';

test('same seed yields the same first 5 values', () => {
  const a = makeRng(42), b = makeRng(42);
  for (let i = 0; i < 5; i++) assert.equal(a.next(), b.next());
});

test('different seeds differ', () => {
  const a = makeRng(1), b = makeRng(2);
  const va = [0, 1, 2, 3, 4].map(() => a.next());
  const vb = [0, 1, 2, 3, 4].map(() => b.next());
  assert.notDeepEqual(va, vb);
});

test('next is in [0,1)', () => {
  const r = makeRng(7);
  for (let i = 0; i < 1000; i++) { const v = r.next(); assert.ok(v >= 0 && v < 1); }
});

test('int(1,3) only returns 1..3 over 1000 draws', () => {
  const r = makeRng(99);
  const seen = new Set();
  for (let i = 0; i < 1000; i++) {
    const v = r.int(1, 3);
    assert.ok(Number.isInteger(v) && v >= 1 && v <= 3);
    seen.add(v);
  }
  assert.equal(seen.size, 3);
});

test('pick returns an element of the array', () => {
  const r = makeRng(5);
  const arr = ['a', 'b', 'c'];
  for (let i = 0; i < 50; i++) assert.ok(arr.includes(r.pick(arr)));
});
