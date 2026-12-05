import type { EngineInterface, Register, SessionMessage } from 'claude-code'

import { renderBar, weeklyUsed } from './bar'
import { bumpUp, type Effort, judgePrompt, MODEL_IDS, type ModelKey, parseVerdict } from './judge'
import { CACHE_MS, modelKeyOf, pickModel } from './switch'

const FLASH_MS = 2000
const EFFORTS: readonly string[] = ['low', 'medium', 'high', 'xhigh', 'max']

type Pick = { model: ModelKey; effort: Effort }

// Module variables reset on a reload; only Auto is stored.
let home = ''
let auto = true
// The message waiting for its pick at the turn's first request.
let held: string | null = null
// A new message went in: the next turn's first request starts fresh.
let reset = false
// The pick for the running turn (every step of it).
let turnPick: Pick | null = null
// Cache bookkeeping for the main chat.
let firstTurn = true
let warm: Partial<Record<ModelKey, number>> = {}
let lastSent: ModelKey | null = null
// What the bar shows.
let shown: Pick | null = null
let flashUntil = 0
let used: number | null = null

async function log($: EngineInterface, what: string, err: unknown) {
  try {
    if (!home) return
    const path = `${home}/.claude/mods-logs/gearbox.log`
    const old = (await $.fs.exists(path)) ? String(await $.fs.read(path)) : ''
    const msg = err instanceof Error ? err.message : String(err)
    await $.fs.write(path, `${old.slice(-20_000)}${new Date(await $.clock.now()).toISOString()} ${what}: ${msg}\n`)
  } catch {
    // Nowhere left to report it.
  }
}

function redraw($: EngineInterface) {
  try {
    $.ui.invalidate('ui.render')
  } catch {
    // Nothing drawn yet.
  }
}

function lastAssistantText(messages: readonly SessionMessage[]) {
  for (let i = messages.length - 1; i >= 0; i -= 1) {
    const m = messages[i]!
    if (m.role === 'assistant' && m.text?.trim()) return m.text
  }
  return ''
}

async function refreshUsage($: EngineInterface) {
  try {
    const u = await $.session.usage()
    const next = weeklyUsed(u?.rateLimits as never)
    if (next !== used) {
      used = next
      redraw($)
    }
  } catch (err) {
    await log($, 'usage', err)
  }
}

async function show($: EngineInterface, p: Pick) {
  if (shown && shown.model === p.model && shown.effort === p.effort) return
  const now = await $.clock.now().catch(() => Date.now())
  if (shown) flashUntil = now + FLASH_MS
  shown = p
  redraw($)
}

/** Asks the judge for this message. Null on any failure: the request then goes out unchanged. */
async function judge($: EngineInterface, text: string, appModel: string): Promise<Pick | null> {
  try {
    const messages = await $.session.messages().catch(() => [] as SessionMessage[])
    const r = await $.model.complete({
      model: MODEL_IDS.haiku,
      prompt: judgePrompt(text.slice(0, 4000), lastAssistantText(messages ?? []).slice(0, 600)),
      maxTokens: 120,
      effort: 'low',
      timeoutMs: 15_000,
    })
    if (!r.isAnswered) throw new Error(`judge not answered: ${r.reason}`)
    const parsed = parseVerdict(r.text)
    if (!parsed) throw new Error(`judge answer unreadable: ${r.text.slice(0, 120)}`)
    const verdict = parsed.sure ? parsed : bumpUp(parsed)
    const inUse = lastSent ?? modelKeyOf(appModel) ?? 'opus'
    const now = await $.clock.now().catch(() => Date.now())
    const model = pickModel(verdict.model, inUse, { firstTurn, warm }, now)
    return { model, effort: verdict.effort }
  } catch (err) {
    await log($, 'judge', err)
    return null
  }
}

async function toggle($: EngineInterface) {
  auto = !auto
  await $.store.set('auto', auto).catch(err => log($, 'store', err))
  if (!auto) {
    held = null
    turnPick = null
  }
  redraw($)
  return auto
}

export function register(on: Parameters<Register>[0]) {
  on('session.start', async ($, e, next) => {
    home = $.plugin.root.replace(/\\/g, '/').split('/.claude/')[0] ?? ''
    firstTurn = true
    warm = {}
    lastSent = null
    try {
      await $.command.register({ name: 'gearbox', description: 'gearbox: turn automatic model and effort switching on or off', argumentHint: '' })
    } catch (err) {
      await log($, 'command', err)
    }
    auto = (await $.store.get('auto').catch(() => undefined)) !== false
    await refreshUsage($)
    // Timers for the work that happens after a hook has returned: the quota and the end of a flash.
    let flashing = false
    try {
      $.clock.every(5000, () => void refreshUsage($))
      $.clock.every(1000, () => {
        const lit = Date.now() < flashUntil
        if (flashing && !lit) redraw($)
        flashing = lit
      })
    } catch (err) {
      await log($, 'timer', err)
    }
    return next(e)
  })

  on('prompt.submit', async ($, e, next) => {
    if (e.origin?.kind !== 'composer' && e.origin?.kind !== 'bridge') return next(e)
    const text = e.text.trim()
    reset = true
    held = auto && text && !text.startsWith('/') ? text : null
    return next(e)
  }).catch(($, e, next) => next(e))

  on('turn.step', async function* ($, e, next) {
    if (e.agentId !== undefined) return yield* next(e)
    // Decided once, at a turn's first request; a message typed mid-turn waits for its own turn.
    if (e.index === 0 && reset) {
      const text = held
      held = null
      reset = false
      turnPick = auto && text !== null ? await judge($, text, e.model) : null
    }
    const pick = auto ? turnPick : null
    const request = pick ? { ...e, model: MODEL_IDS[pick.model], effort: pick.effort } : e
    const sentModel = modelKeyOf(request.model)
    const sentEffort = EFFORTS.includes(String(request.effort)) ? (request.effort as Effort) : null
    if (sentModel && sentEffort) await show($, { model: sentModel, effort: sentEffort })
    const answer = yield* next(request)
    firstTurn = false
    lastSent = sentModel
    if (sentModel) warm[sentModel] = (await $.clock.now().catch(() => Date.now())) + CACHE_MS
    return answer
  })

  on('command.run', { command: 'gearbox' }, async $ => {
    const now = await toggle($)
    return { text: now ? 'gearbox: Auto is on — I pick the model and effort for every message.' : 'gearbox: Auto is off — your own model and effort are used.' }
  })

  on('ui.press', { plugin: 'gearbox', element: 'auto' }, async ($, e) => {
    await toggle($)
    return { element: e.element }
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    if (e.props?.hasSurvey) return next(e)
    const rest = await next(e)
    const { Box } = $.ui.resolve(e) as any
    const now = await $.clock.now().catch(() => Date.now())
    const bar = renderBar($, e, { model: shown?.model ?? null, effort: shown?.effort ?? null, used, auto }, now < flashUntil)
    return (
      <Box flexDirection="column">
        {rest}
        {bar}
      </Box>
    )
  })
}
