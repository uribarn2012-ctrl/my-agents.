// How a computer-run state answers an alliance offer. Kept apart from bots.js so the command layer
// (commands.js) can ask it without an import cycle. Pure: reads the state, changes nothing, no dice.
import { trust, areAllied, ALLIANCE_TRUST_THRESHOLD } from './diplomacy.js';

// Tunable constants
export const MAX_ALLIES = 2;              // a bot keeps at most this many alliances (otherwise nobody is left to fight)
export const HEGEMON_SHARE = 0.2;         // nobody allies with the biggest state once it holds this share of the map
export const MIN_PARTNER_RATIO = 0.34;    // a partner must be at least this big compared with the one asked
export const CALL_WINDOW_DAYS = 10;       // how long a "call to arms" stays current

const live = (state, id) => !!state.states?.[id] && !state.states[id].eliminated && !state.states[id].pseudo;

/** Number of provinces per owner. */
export function provinceCounts(state) {
  const counts = {};
  for (const p of Object.values(state.provinces)) counts[p.owner] = (counts[p.owner] || 0) + 1;
  return counts;
}

/** The live state with the most provinces (ties: first id), or null. */
export function leaderOf(state, counts = provinceCounts(state)) {
  let best = null;
  for (const id of Object.keys(counts).sort()) {
    if (!live(state, id)) continue;
    if (best === null || counts[id] > counts[best]) best = id;
  }
  return best;
}

export function alliesOf(state, stateId) {
  const out = [];
  for (const key of state.alliances ?? []) {
    const [a, b] = key.split('|');
    if (a !== stateId && b !== stateId) continue;
    const other = a === stateId ? b : a;
    if (areAllied(state, stateId, other)) out.push(other);
  }
  return out.sort();
}

/** The current call to arms of a state ({provinceId, stateId, day}), or null when there is none or it is stale. */
export function activeCall(state, stateId) {
  const c = state.coordination?.calls?.[stateId];
  if (!c || state.day - c.day > CALL_WINDOW_DAYS) return null;
  return c;
}

/**
 * Would the computer-run state `to` sign an alliance that `from` offers?
 * Yes only if it trusts `from`, still has room for an ally, is not about to attack `from`,
 * `from` is big enough to be worth it, and `from` is not the giant everyone else is afraid of.
 */
export function wouldAcceptAlliance(state, to, from, counts = provinceCounts(state)) {
  if (to === from || !live(state, to) || !live(state, from)) return false;
  if (areAllied(state, to, from)) return false;
  if (trust(state, to, from) < ALLIANCE_TRUST_THRESHOLD) return false;
  if ((state.states[to].leaderless ?? 0) > 0) return false; // nobody on the throne to sign
  if (alliesOf(state, to).length >= MAX_ALLIES) return false;
  if (activeCall(state, to)?.stateId === from) return false;
  const mine = counts[to] || 0, theirs = counts[from] || 0;
  if (theirs < mine * MIN_PARTNER_RATIO) return false;
  const total = Object.keys(state.provinces).length;
  if (leaderOf(state, counts) === from && theirs >= total * HEGEMON_SHARE) return false;
  return true;
}
