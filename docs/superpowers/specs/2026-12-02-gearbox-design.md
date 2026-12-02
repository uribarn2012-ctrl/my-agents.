# gearbox — design (short)

## Why
The owner wants Claude Code to switch model and effort by itself on every message: big model + high effort
when he asks to build something, small model + low effort for small requests and general questions. He has
never seen his previous mods actually switch (effort-optimizer only offered a button by default, Effortless
keeps model switching off, model-router only touches subagents). Goal: save as much as possible without
hurting answer quality. It must be quick to make and not buggy.

## Goals
- Every main-chat message is read by an AI judge that understands what the message needs (not keywords),
  using the message plus the start of Claude's last reply for context.
- The judge picks the model (Haiku / Sonnet / Opus) and the effort (low / medium / high / xhigh / max)
  **separately and freely for each message**, from what that specific message actually needs. There is no
  fixed "type of message → gear" rule: two "small fixes" can get different picks (e.g. a one-word typo →
  Haiku low; a small fix in tricky game logic → Opus high). The owner was explicit about this.
- The list below is only a hint for the judge's prompt, not a rule:
  chat/thanks → Haiku low · general question → Sonnet low · small change → Sonnet medium ·
  building → Opus high · big build, planning, hard bug → Opus xhigh.

- Always automatic: no buttons, no asking.
- When unsure, go one gear up (quality first).
- A bar above the prompt, always visible (the owner liked Effortless's bar and wants the same feel):
  - the model and effort in use now ("Opus · High"), flashing briefly when the judge switches;
  - the **weekly quota left**, in percent ("72% left this week"), from `$.session.usage().rateLimits`
    (`kind: 'seven_day'`, `percentUsed`);
  - a **ring** next to it that fills slowly as the weekly use goes up (like Claude's own usage ring);
  - an **Auto** button: pressed, it turns automatic switching off (the chat stays on whatever is set);
    pressed again, it turns it back on. The state survives a restart.

## Non-goals / anti-goals
- No model switch when it costs more than it saves: going DOWN mid-chat on a warm cache keeps the model and
  changes only the effort. Going UP is always allowed (quality first), and switching back to a model whose
  own cache is still warm is free (caches are per model).
- Never touch subagents (model-router keeps that job).
- A failing judge must never block a message: on any error, send the message unchanged.

## Approaches
1. Turn on Effortless's hidden model switch — fastest, but the owner wants his own.
2. Write a mod from scratch — full control, slower, more bugs.
3. **Picked:** build on the old effort-optimizer code (544 lines, already worked on this computer, already
   uses an AI judge) and add model choice + always-auto + the status line. Quick and low risk.

## Decided by the owner
His own mod; automatic switching of both model and effort; save as much as possible but not at the cost of
quality; the judge must understand the request.

## Left to the builder (Claude's calls)
- Name `gearbox`, lives in `projects/gearbox/`, installed from a local marketplace.
- Judge runs on Haiku at low effort to keep its own cost tiny.
- Effortless is uninstalled after gearbox works, so two mods don't fight.
