// Diplomacy: alliances, betrayal and trust. Single owner of `state.alliances`
// (an array of sorted "a|b" strings, JSON-serialisable). No imports from other sim modules.

// Tunable constants
export const TRUST_MIN = 0;
export const TRUST_MAX = 100;
export const BASE_TRUST = 50;
export const TRAITOR_DAYS = 1095;             // how long a betrayer stays marked
export const TRAITOR_TRUST_PENALTY = 40;      // every state's trust toward a traitor drops by this
export const ALLY_TRUST_BONUS = 20;           // allies trust each other more
export const ALLIANCE_TRUST_THRESHOLD = 30;   // a proposal is refused below this trust

const clamp = n => Math.max(TRUST_MIN, Math.min(TRUST_MAX, n));
const keyOf = (a, b) => [a, b].sort().join('|');
const live = (state, id) => !!state.states?.[id] && !state.states[id].eliminated && !state.states[id].pseudo;

/** Allied pair? Reads an array (canonical) or a Set of "a|b" keys. False for self / eliminated states. */
export function areAllied(state, a, b) {
  const al = state.alliances;
  if (!al || a === b) return false;
  if (state.states?.[a]?.eliminated || state.states?.[b]?.eliminated) return false;
  const key = keyOf(a, b);
  return al instanceof Set ? al.has(key) : Array.isArray(al) ? al.includes(key) : false;
}

export function isTraitor(state, stateId) {
  const until = state.states?.[stateId]?.traitorUntil;
  return until !== undefined && state.day < until;
}

/** How much `observer` trusts `target`, in TRUST_MIN..TRUST_MAX. */
export function trust(state, observer, target) {
  if (observer === target) return TRUST_MAX;
  let t = BASE_TRUST;
  if (areAllied(state, observer, target)) t += ALLY_TRUST_BONUS;
  if (isTraitor(state, target)) t -= TRAITOR_TRUST_PENALTY;
  return clamp(t);
}

/** `to` decides whether to accept. Returns true and records the alliance, or false and changes nothing. */
export function proposeAlliance(state, from, to) {
  if (from === to || !live(state, from) || !live(state, to)) return false;
  if (areAllied(state, from, to)) return false;
  if (trust(state, to, from) < ALLIANCE_TRUST_THRESHOLD) return false;
  state.alliances = Array.isArray(state.alliances) ? state.alliances : [...(state.alliances ?? [])];
  state.alliances.push(keyOf(from, to));
  state.alliances.sort();
  return true;
}

/** Ends the alliance and brands `from` a traitor for TRAITOR_DAYS. No-op if not allied. */
export function breakAlliance(state, from, to) {
  if (!areAllied(state, from, to)) return;
  const key = keyOf(from, to);
  state.alliances = [...state.alliances].filter(k => k !== key);
  state.states[from].traitorUntil = state.day + TRAITOR_DAYS;
}

/** Remove all of a state's alliances (not a betrayal) - used on elimination. */
export function dissolveAlliances(state, stateId) {
  if (!state.alliances) return;
  state.alliances = [...state.alliances].filter(k => !k.split('|').includes(stateId));
}

/** The rule for hostilities: false while allied. */
export function canAttack(state, a, b) {
  return a !== b && !areAllied(state, a, b);
}
