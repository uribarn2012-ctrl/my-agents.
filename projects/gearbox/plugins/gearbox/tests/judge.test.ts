import { expect, test } from 'claude-code/testing'

import { bumpUp, judgePrompt, parseVerdict } from '../hooks/judge'

test('parses a verdict', () => expect(parseVerdict('{"model":"opus","effort":"high","sure":true,"why":"build"}')).toEqual({ model: 'opus', effort: 'high', sure: true, why: 'build' }))
test('finds JSON inside text', () => expect(parseVerdict('ok {"model":"haiku","effort":"low","sure":true,"why":"hi"}')?.model).toBe('haiku'))
test('rejects unknown model or effort', () => {
  expect(parseVerdict('{"model":"gpt","effort":"low"}')).toBeNull()
  expect(parseVerdict('{"model":"opus","effort":"ultra"}')).toBeNull()
})
test('rejects garbage', () => expect(parseVerdict('no idea')).toBeNull())
test('missing sure counts as unsure', () => expect(parseVerdict('{"model":"sonnet","effort":"low"}')?.sure).toBe(false))
test('bumpUp raises effort one step', () => expect(bumpUp({ model: 'sonnet', effort: 'low', sure: false, why: '' }).effort).toBe('medium'))
test('bumpUp moves haiku to sonnet', () => expect(bumpUp({ model: 'haiku', effort: 'low', sure: false, why: '' }).model).toBe('sonnet'))
test('bumpUp caps at max', () => expect(bumpUp({ model: 'opus', effort: 'max', sure: false, why: '' }).effort).toBe('max'))
test('prompt says hints are not rules', () => expect(judgePrompt('fix typo', '')).toContain('not rules'))
