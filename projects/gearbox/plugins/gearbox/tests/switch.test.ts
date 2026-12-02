import { expect, test } from 'claude-code/testing'

import { modelKeyOf, pickModel } from '../hooks/switch'

test('same model stays', () => expect(pickModel('opus', 'opus', { firstTurn: false, warmUntil: 0 }, 10)).toBe('opus'))
test('first turn switches', () => expect(pickModel('haiku', 'opus', { firstTurn: true, warmUntil: 999 }, 10)).toBe('haiku'))
test('warm cache keeps the model', () => expect(pickModel('haiku', 'opus', { firstTurn: false, warmUntil: 999 }, 10)).toBe('opus'))
test('cold cache switches', () => expect(pickModel('haiku', 'opus', { firstTurn: false, warmUntil: 5 }, 10)).toBe('haiku'))
test('reads model ids', () => {
  expect(modelKeyOf('claude-opus-5-5')).toBe('opus')
  expect(modelKeyOf('claude-sonnet-5-5[1m]')).toBe('sonnet')
  expect(modelKeyOf('x')).toBeNull()
})
