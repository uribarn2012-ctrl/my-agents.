import { expect, test } from 'claude-code/testing'

import { barText, ringSvg, weeklyUsed } from '../hooks/bar'

test('weekly used from seven_day', () => expect(weeklyUsed([{ kind: 'five_hour', percentUsed: 90 }, { kind: 'seven_day', percentUsed: 28 }])).toBe(28))
test('no limits → null', () => {
  expect(weeklyUsed(undefined)).toBeNull()
  expect(weeklyUsed([])).toBeNull()
})
test('text shows model, effort and left', () => expect(barText({ model: 'opus', effort: 'high', used: 28, auto: true })).toBe('Opus · High · 72% left this week'))
test('unknown quota shows a dash', () => expect(barText({ model: 'sonnet', effort: 'low', used: null, auto: true })).toBe('Sonnet · Low · — left this week'))
test('ring grows with use', () => expect(ringSvg(75)).not.toBe(ringSvg(25)))
test('ring handles null', () => expect(ringSvg(null)).toContain('<svg'))
