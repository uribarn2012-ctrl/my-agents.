import type { Effort, ModelKey } from '../hooks/judge'

export type Pick = { model: ModelKey; effort: Effort; why: string }

declare module 'claude-code' {
  interface PluginState {
    gearbox: {
      /** Automatic switching on (default) or off. */
      auto: boolean
    }
  }
}
