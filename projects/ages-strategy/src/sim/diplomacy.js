// Diplomacy: alliances, betrayal, trust, wars, truces and the opening peace. Single owner of `state.alliances`,
// `state.wars` and `state.truces`
// (an array of sorted "a|b" strings, JSON-serialisable). No imports from other sim modules.

// Tunable constants
export const TRUST_MIN = 0;
export const TRUST_MAX = 100;
export const BASE_TRUST = 50;
export const TRAITOR_DAYS = 1095;             // how long a betrayer stays marked
export const TRAITOR_TRUST_PENALTY = 40;      // every state's trust toward a traitor drops by this
export const ALLY_TRUST_BONUS = 20;           // allies trust each other more
export const ALLIANCE_TRUST_THRESHOLD = 30;   // a proposal is refused below this trust
export const GRACE_DAYS = 180;                // at the start of a game nobody may attack another state for this long
export const WAR_DELAY_DAYS = 5;              // days between declaring a war and the first legal attack
export const TRUCE_DAYS = 365;                // after a peace the two states cannot fight for this long
export const FORCED_PEACE_SHARE = 0.34;       // a state that loses this share of its land in one war gets peace and a truce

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
  if (areAllied(state, from, to) || atWar(state, from, to)) return false; // never allied and at war at once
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

const isPseudo = (state, id) => !!state.states?.[id]?.pseudo;
const graceDays = state => state.options?.graceDays ?? GRACE_DAYS;
const needsDeclaration = state => state.options?.warDeclaration !== false;
const landOf = (state, id) => { let n = 0; for (const p of Object.values(state.provinces ?? {})) if (p.owner === id) n += 1; return n; };

/**
 * Take offers waiting on the player's desk off it: those of `kind` between `a` and `b` (either way).
 * `kind` null = any kind; `b` null = every offer `a` is part of.
 */
export function withdrawOffers(state, kind, a, b) {
  const pending = state.coordination?.pending;
  if (!Array.isArray(pending) || !pending.length) return;
  const hit = p => (kind === null || p.kind === kind)
    && (b === null ? p.from === a || p.to === a : (p.from === a && p.to === b) || (p.from === b && p.to === a));
  if (pending.some(hit)) state.coordination.pending = pending.filter(p => !hit(p));
}

/** Still in the opening peace? (rebels and invaders are never covered by it) */
export function inGrace(state) {
  return state.day < graceDays(state);
}

/** Is there a declared war between the two? */
export function atWar(state, a, b) {
  return a !== b && !!state.wars?.[keyOf(a, b)];
}

/** The day a truce between the two ends, or 0 when there is none. */
export function truceUntil(state, a, b) {
  const until = state.truces?.[keyOf(a, b)];
  return until !== undefined && state.day < until ? until : 0;
}

export function canDeclareWar(state, a, b) {
  return a !== b && live(state, a) && live(state, b) && !areAllied(state, a, b) && !atWar(state, a, b)
    && !truceUntil(state, a, b) && !inGrace(state);
}

/** `a` declares war on `b`. Attacks become legal WAR_DELAY_DAYS later. Returns false (nothing changed) if not allowed. */
export function declareWar(state, a, b) {
  if (!canDeclareWar(state, a, b)) return false;
  state.wars = state.wars ?? {};
  withdrawOffers(state, 'alliance', a, b); // an offer of friendship does not survive a declaration of war
  state.wars[keyOf(a, b)] = {
    by: a, since: state.day, ready: state.day + WAR_DELAY_DAYS,
    start: { [a]: landOf(state, a), [b]: landOf(state, b) }, // land each side held when the war began
    taken: { [a]: 0, [b]: 0 },                               // provinces each side took from the other
  };
  return true;
}

/** End the war between the two and start a truce. Returns false if they were not at war. */
export function makePeace(state, a, b, truceDays = TRUCE_DAYS) {
  if (!atWar(state, a, b)) return false;
  delete state.wars[keyOf(a, b)];
  withdrawOffers(state, 'peace', a, b);
  state.truces = state.truces ?? {};
  state.truces[keyOf(a, b)] = state.day + truceDays;
  return true;
}

/**
 * Called when `winner` takes a province from `loser`. Once the loser has lost FORCED_PEACE_SHARE of
 * the land it had when the war began, the war ends by itself with a truce. Returns true if it did.
 */
export function recordConquest(state, winner, loser) {
  const war = state.wars?.[keyOf(winner, loser)];
  if (!war) return false;
  war.taken[winner] = (war.taken[winner] || 0) + 1;
  if (war.taken[winner] < Math.max(1, Math.ceil(FORCED_PEACE_SHARE * (war.start[loser] || 0)))) return false;
  return makePeace(state, winner, loser);
}

/** Forget the wars and truces of a state that no longer exists. */
export function endWarsOf(state, stateId) {
  for (const book of [state.wars, state.truces]) {
    if (!book) continue;
    for (const key of Object.keys(book)) if (key.split('|').includes(stateId)) delete book[key];
  }
  withdrawOffers(state, null, stateId, null);
}

/** Drop truces that have run out (keeps the save small). */
export function expireTruces(state) {
  if (!state.truces) return;
  for (const key of Object.keys(state.truces)) if (state.day >= state.truces[key]) delete state.truces[key];
}

/**
 * The one rule for hostilities. Never against an ally. Rebels and invaders can always be fought.
 * Between two real states: not during the opening peace, not during a truce, and only in a declared
 * war that is past its WAR_DELAY_DAYS (unless the game was created with warDeclaration: false).
 */
export function canAttack(state, a, b) {
  if (a === b || areAllied(state, a, b)) return false;
  if (isPseudo(state, a) || isPseudo(state, b)) return true;
  if (inGrace(state) || truceUntil(state, a, b)) return false;
  if (!needsDeclaration(state)) return true;
  const war = state.wars?.[keyOf(a, b)];
  return !!war && state.day >= war.ready;
}
