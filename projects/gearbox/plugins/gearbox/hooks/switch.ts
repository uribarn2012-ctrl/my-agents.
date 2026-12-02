import type { ModelKey } from './judge'

/** How long the main model's prompt cache stays warm after a response (the short 5-minute cache). */
export const CACHE_MS = 5 * 60_000

/** The model to run on: the wanted one, unless switching would throw away a warm cache mid-chat. */
export function pickModel(want: ModelKey, inUse: ModelKey, s: { firstTurn: boolean; warmUntil: number }, now: number): ModelKey {
  if (want === inUse) return inUse
  return s.firstTurn || now >= s.warmUntil ? want : inUse
}

export function modelKeyOf(id: string): ModelKey | null {
  const m = /haiku|sonnet|opus/.exec(id.toLowerCase())
  return m ? (m[0] as ModelKey) : null
}
