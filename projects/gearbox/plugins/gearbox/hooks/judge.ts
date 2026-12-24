export type ModelKey = 'haiku' | 'sonnet' | 'opus'
export type Effort = 'low' | 'medium' | 'high' | 'xhigh' | 'max'
export type Verdict = { model: ModelKey; effort: Effort; sure: boolean; why: string }

export const MODELS: readonly ModelKey[] = ['haiku', 'sonnet', 'opus']
export const EFFORTS: readonly Effort[] = ['low', 'medium', 'high', 'xhigh', 'max']
export const MODEL_IDS: Record<ModelKey, string> = {
  haiku: 'claude-haiku-5-5',
  sonnet: 'claude-sonnet-5-5',
  opus: 'claude-opus-5-5',
}

export function judgePrompt(text: string, lastReply: string): string {
  return `You choose which Claude model and how much reasoning effort the next message needs.
Read THIS message (and the start of the last reply, for context) and think about what it really needs.
Pick the model and the effort separately, for this message only. Two messages of the same kind can need
different picks: a one-word typo fix needs little, a small fix in tricky logic needs a lot.

Models: haiku (small, fast, cheap), sonnet (middle), opus (biggest, best).
Efforts: low, medium, high, xhigh, max.

Goal: spend as little as possible WITHOUT hurting the answer. If a weaker pick could make the answer worse,
pick stronger. If you are not sure, say sure:false.

Examples, not rules: chat or thanks → haiku low; a general question → sonnet low; a small change → sonnet
medium; building something → opus high; a big build, planning or a hard bug → opus xhigh.

Claude's last reply (start):
<reply>
${lastReply || '(none, this is the first message)'}
</reply>

The message:
<message>
${text}
</message>

Reply with JSON only: {"model": "haiku|sonnet|opus", "effort": "low|medium|high|xhigh|max", "sure": true|false, "why": "under 12 plain words"}`
}

export function parseVerdict(raw: string): Verdict | null {
  const m = /\{[\s\S]*\}/.exec(raw)
  if (!m) return null
  try {
    const j = JSON.parse(m[0]) as Record<string, unknown>
    const model = MODELS.find(x => x === j.model)
    const effort = EFFORTS.find(x => x === j.effort)
    if (!model || !effort) return null
    const why = typeof j.why === 'string' ? j.why.replace(/\s+/g, ' ').trim().slice(0, 80) : ''
    return { model, effort, sure: j.sure === true, why }
  } catch {
    return null
  }
}

export function bumpUp(v: Verdict): Verdict {
  const effort = EFFORTS[Math.min(EFFORTS.indexOf(v.effort) + 1, EFFORTS.length - 1)]!
  return { ...v, model: v.model === 'haiku' ? 'sonnet' : v.model, effort }
}
