import type { EngineInterface, RenderInput } from 'claude-code'

import type { Effort, ModelKey } from './judge'

export const ACCENT = '#d97757'
// The bar's own box: Claude orange, tinted, so it reads as one piece apart from the suggestions above it.
const BG = '#d9775933'
const EDGE = '#d9775799'

const MODEL_LABELS: Record<ModelKey, string> = { haiku: 'Haiku', sonnet: 'Sonnet', opus: 'Opus' }
const EFFORT_LABELS: Record<Effort, string> = { low: 'Low', medium: 'Medium', high: 'High', xhigh: 'Extra high', max: 'Max' }

export type BarState = { model: ModelKey | null; effort: Effort | null; used: number | null; auto: boolean }

/** Percent of the weekly quota used, or null when the app gives no weekly window. */
export function weeklyUsed(limits: readonly { kind: string; percentUsed: number }[] | undefined): number | null {
  const w = limits?.find(l => l.kind === 'seven_day')
  return w && Number.isFinite(w.percentUsed) ? Math.max(0, Math.min(100, w.percentUsed)) : null
}

export function barText(s: BarState): string {
  const model = s.model ? MODEL_LABELS[s.model] : '—'
  const effort = s.effort ? EFFORT_LABELS[s.effort] : '—'
  const left = s.used === null ? '—' : `${Math.round(100 - s.used)}%`
  return `${model} · ${effort} · ${left} left this week`
}

/** A ring that fills clockwise from the top as the weekly use goes up. */
export function ringSvg(used: number | null): string {
  const r = 9
  const c = 2 * Math.PI * r
  const fill = ((used ?? 0) / 100) * c
  return `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">` +
    `<circle cx="12" cy="12" r="${r}" fill="none" stroke="#8884" stroke-width="3"/>` +
    `<circle cx="12" cy="12" r="${r}" fill="none" stroke="${ACCENT}" stroke-width="3" stroke-linecap="round" ` +
    `stroke-dasharray="${fill.toFixed(2)} ${c.toFixed(2)}" transform="rotate(-90 12 12)"/></svg>`
}

export function renderBar($: EngineInterface, e: RenderInput<'AbovePrompt'>, s: BarState, flash: boolean) {
  // Presses arrive through on('ui.press', { plugin: 'gearbox', element: 'auto' }).
  const noop = () => undefined
  const { Box, Text, Svg, Button } = $.ui.resolve(e) as any
  return (
    <Box flexDirection="row" alignItems="center" gap={1} marginTop={1} paddingX={1} backgroundColor={BG} borderStyle="round" borderColor={EDGE}>
      <Svg source={ringSvg(s.used)} alt={s.used === null ? 'weekly use unknown' : `${Math.round(s.used)}% of the week used`} width={14} height={14} />
      <Text color={flash ? ACCENT : undefined} dimColor={!s.auto}>{barText(s)}</Text>
      <Box flexGrow={1} />
      {s.auto ? (
        <Button key="auto" variant="primary" label="Auto ✓" onPress={noop} />
      ) : (
        <Button key="auto" plain dimColor label="Auto ✗" onPress={noop} />
      )}
    </Box>
  )
}
