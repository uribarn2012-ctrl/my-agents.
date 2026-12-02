export type ModelKey = 'haiku' | 'sonnet' | 'opus'
export type Effort = 'low' | 'medium' | 'high' | 'xhigh' | 'max'

declare module 'claude-code' {
  interface PluginState {
    gearbox: {
      /** Automatic switching on (default) or off. */
      auto: boolean
    }
  }
}
