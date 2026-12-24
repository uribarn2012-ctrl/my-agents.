import type { ModelKey } from './judge'

/** How long a model's prompt cache stays warm after a response (the short 5-minute cache). */
export const CACHE_MS = 5 * 60_000

const RANK: Record<ModelKey, number> = { haiku: 0, sonnet: 1, opus: 2 }

/**
 * The model to run on. Quality first: a stronger model is always allowed. Going down is allowed when it
 * throws away no warm cache: on the first turn, when the model in use has gone cold, or when the wanted
 * model's own cache is still warm. Caches are per model.
 */
export function pickModel(
  want: ModelKey,
  inUse: ModelKey,
  s: { firstTurn: boolean; warm: Partial<Record<ModelKey, number>> },
  now: number,
): ModelKey {
  if (want === inUse) return inUse
  if (s.firstTurn || RANK[want] > RANK[inUse]) return want
  if ((s.warm[want] ?? 0) > now) return want
  return (s.warm[inUse] ?? 0) > now ? inUse : want
}

export function modelKeyOf(id: string): ModelKey | null {
  const m = /haiku|sonnet|opus/.exec(id.toLowerCase())
  return m ? (m[0] as ModelKey) : null
}
