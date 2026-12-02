import { expect, mock, test } from 'claude-code/testing'
import type { On } from 'claude-code'
import type { Engine } from 'claude-code/testing'

const BAND = {
  plugin: 'gearbox',
  surface: 'desktop',
  component: 'AbovePrompt',
  props: { hasSurvey: false, isWorking: false, maxRows: 10, bodyColumns: 100, scroll: { offset: 0, bodyRows: 10 }, view: {} },
} as never

const USAGE = { input_tokens: 1, output_tokens: 1 }

function engine(on: On, judge: () => string | Promise<string>, limits: unknown[] | undefined = [{ kind: 'seven_day', percentUsed: 28 }]) {
  let asked = 0
  mock.store(on)
  on('session.start', (_$, e: any) => ({ sessionId: 's', cwd: e.cwd }) as never)
  on('prompt.submit', (_$, e) => ({ text: e.text }))
  on('ui.status', () => ({ value: undefined }))
  on('session.messages', () => ({ value: [] }) as never)
  on('session.usage', () => ({ value: { context: { tokens: 0, window: 200000, percent: 0 }, rateLimits: limits } }) as never)
  on('model.complete', async () => {
    asked++
    return { value: { isAnswered: true as const, text: await judge(), usage: USAGE } }
  })
  const sent: { model: string; effort: unknown }[] = []
  on('turn.step', async function* (_$, e) {
    sent.push({ model: e.model, effort: e.effort })
    return { turnId: e.turnId, index: e.index, answer: '', toolUses: [], stopReason: 'end_turn', usage: null }
  })
  return { sent, asked: () => asked }
}

async function say($: Engine, text: string, steps = 1) {
  await $.prompt.submit({ text, wait: false, origin: { kind: 'composer' } } as never)
  for (let index = 0; index < steps; index++) {
    for await (const _ of $.turn.step({ turnId: 't', index, model: 'claude-opus-5-5', effort: 'high', messageCount: 1 } as never)) {
      // drain
    }
  }
}

const v = (model: string, effort: string, sure = true) => JSON.stringify({ model, effort, sure, why: 'x' })

test('first message: judge picks haiku low → request runs on haiku low', async ($, on) => {
  const { sent } = engine(on, () => v('haiku', 'low'))
  await say($, 'thanks!')
  expect(sent[0]).toEqual({ model: 'claude-haiku-5-5', effort: 'low' })
})

test('unsure verdict is bumped', async ($, on) => {
  const { sent } = engine(on, () => v('sonnet', 'low', false))
  await say($, 'what is a closure?')
  expect(sent[0]).toEqual({ model: 'claude-sonnet-5-5', effort: 'medium' })
})

test('warm cache: model kept, effort changed', async ($, on) => {
  let next = v('opus', 'high')
  const { sent } = engine(on, () => next)
  await say($, 'build a landing page')
  next = v('haiku', 'low')
  await say($, 'thanks')
  expect(sent[1]).toEqual({ model: 'claude-opus-5-5', effort: 'low' })
})

test('judge throws → request unchanged', async ($, on) => {
  const { sent } = engine(on, () => {
    throw new Error('down')
  })
  await say($, 'hello')
  expect(sent[0]).toEqual({ model: 'claude-opus-5-5', effort: 'high' })
})

test('judge garbage → request unchanged', async ($, on) => {
  const { sent } = engine(on, () => 'no idea')
  await say($, 'hello')
  expect(sent[0]).toEqual({ model: 'claude-opus-5-5', effort: 'high' })
})

test('subagent request untouched, judge not called', async ($, on) => {
  const { sent, asked } = engine(on, () => v('haiku', 'low'))
  for await (const _ of $.turn.step({ turnId: 't', index: 0, model: 'claude-opus-5-5', effort: 'high', messageCount: 1, agentId: 'a1' } as never)) {
    // drain
  }
  expect(sent[0]).toEqual({ model: 'claude-opus-5-5', effort: 'high' })
  expect(asked()).toBe(0)
})

test('slash command and empty prompt skip the judge', async ($, on) => {
  const { sent, asked } = engine(on, () => v('haiku', 'low'))
  await say($, '/model opus')
  await say($, '   ')
  expect(asked()).toBe(0)
  expect(sent.every(s => s.model === 'claude-opus-5-5' && s.effort === 'high')).toBe(true)
})

test('steps after the first in a turn reuse the pick, judge called once', async ($, on) => {
  const { sent, asked } = engine(on, () => v('sonnet', 'medium'))
  await say($, 'fix the typo in the title', 3)
  expect(asked()).toBe(1)
  expect(sent.map(s => s.effort)).toEqual(['medium', 'medium', 'medium'])
  expect(sent.every(s => s.model === 'claude-sonnet-5-5')).toBe(true)
})

test('auto off → judge not called, request unchanged; toggle back on works', async ($, on) => {
  const { sent, asked } = engine(on, () => v('haiku', 'low'))
  await $.command.run({ command: 'gearbox', args: '' })
  await say($, 'thanks')
  expect(asked()).toBe(0)
  expect(sent[0]).toEqual({ model: 'claude-opus-5-5', effort: 'high' })
  await $.command.run({ command: 'gearbox', args: '' })
  await say($, 'thanks')
  // Back on: the judge runs again; the warm cache keeps the model, the effort follows the judge.
  expect(asked()).toBe(1)
  expect(sent[1]).toEqual({ model: 'claude-opus-5-5', effort: 'low' })
})

test('bar renders model, effort and quota; the Auto button toggles', async ($, on) => {
  engine(on, () => v('opus', 'high'))
  await $.session.start({ cwd: '.', surface: 'desktop', isInteractive: true } as never)
  await say($, 'build a landing page')
  const ui = await $.ui.mount(BAND)
  const text = JSON.stringify(await ui.drawn())
  expect(text).toContain('Opus · High · 72% left this week')
  expect(text).toContain('Auto ✓')
  await ui.press({ key: 'auto' })
  expect(JSON.stringify(await ui.drawn())).toContain('Auto ✗')
  await ui.unmount()
})

test('a small first message does not lock a later build on haiku', async ($, on) => {
  let next = v('haiku', 'low')
  const { sent } = engine(on, () => next)
  await say($, 'hi')
  next = v('opus', 'xhigh')
  await say($, 'build the whole app')
  expect(sent[1]).toEqual({ model: 'claude-opus-5-5', effort: 'xhigh' })
})

test('a message typed mid-turn does not change the running turn', async ($, on) => {
  let next = v('sonnet', 'medium')
  const { sent, asked } = engine(on, () => next)
  await $.prompt.submit({ text: 'fix the title', wait: false, origin: { kind: 'composer' } } as never)
  for await (const _ of $.turn.step({ turnId: 't', index: 0, model: 'claude-opus-5-5', effort: 'high', messageCount: 1 } as never)) {
    // drain
  }
  next = v('opus', 'high')
  await $.prompt.submit({ text: 'also check the footer', wait: false, origin: { kind: 'composer' } } as never)
  for await (const _ of $.turn.step({ turnId: 't', index: 1, model: 'claude-opus-5-5', effort: 'high', messageCount: 2 } as never)) {
    // drain
  }
  expect(sent[1]).toEqual({ model: 'claude-sonnet-5-5', effort: 'medium' })
  expect(asked()).toBe(1)
})

test('Auto off survives a new session', async ($, on) => {
  const { sent, asked } = engine(on, () => v('haiku', 'low'))
  await $.session.start({ cwd: '.', surface: 'desktop', isInteractive: true } as never)
  await $.command.run({ command: 'gearbox', args: '' })
  await $.session.start({ cwd: '.', surface: 'desktop', isInteractive: true } as never)
  await say($, 'thanks')
  expect(asked()).toBe(0)
  expect(sent[0]).toEqual({ model: 'claude-opus-5-5', effort: 'high' })
  await $.command.run({ command: 'gearbox', args: '' })
})

test('missing weekly limits: bar shows a dash, no crash', async ($, on) => {
  engine(on, () => v('sonnet', 'low'), [])
  await $.session.start({ cwd: '.', surface: 'desktop', isInteractive: true } as never)
  await say($, 'what is a closure?')
  const ui = await $.ui.mount(BAND)
  expect(JSON.stringify(await ui.drawn())).toContain('— left this week')
  await ui.unmount()
})

test('the bar sits in its own tinted box with a rounded orange edge', async ($, on) => {
  engine(on, () => v('opus', 'high'))
  await $.session.start({ cwd: '.', surface: 'desktop', isInteractive: true } as never)
  await say($, 'build a landing page')
  const ui = await $.ui.mount(BAND)
  const text = JSON.stringify(await ui.drawn())
  expect(text).toContain('"borderStyle":"round"')
  expect(text).toContain('"marginTop":1')
  expect(text).toContain('"borderColor":"#d9775799"')
  expect(text).toContain('"backgroundColor":"#d9775933"')
  await ui.unmount()
})
