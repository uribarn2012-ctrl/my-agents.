import { expect, test } from 'claude-code/testing'

import { modelKeyOf, pickModel } from '../hooks/switch'

const s = (firstTurn: boolean, warm: Record<string, number>) => ({ firstTurn, warm })

test('same model stays', () => expect(pickModel('opus', 'opus', s(false, {}), 10)).toBe('opus'))
test('first turn switches', () => expect(pickModel('haiku', 'opus', s(true, { opus: 999 }), 10)).toBe('haiku'))
test('warm cache keeps the model when going down', () => expect(pickModel('haiku', 'opus', s(false, { opus: 999 }), 10)).toBe('opus'))
test('cold cache switches', () => expect(pickModel('haiku', 'opus', s(false, { opus: 5 }), 10)).toBe('haiku'))
test('going up always switches, even on a warm cache', () => {
  expect(pickModel('opus', 'haiku', s(false, { haiku: 999 }), 10)).toBe('opus')
  expect(pickModel('sonnet', 'haiku', s(false, { haiku: 999 }), 10)).toBe('sonnet')
})
test('switching back to a model whose cache is warm is free', () => expect(pickModel('sonnet', 'opus', s(false, { opus: 999, sonnet: 999 }), 10)).toBe('sonnet'))
test('reads model ids', () => {
  expect(modelKeyOf('claude-opus-5-5')).toBe('opus')
  expect(modelKeyOf('claude-sonnet-5-5[1m]')).toBe('sonnet')
  expect(modelKeyOf('x')).toBeNull()
})
