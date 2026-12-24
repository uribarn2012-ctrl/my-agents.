import { TRAITS, traitMod } from './traits.js';

// Constants
export const BASE_LIFESPAN = 60;
export const BASE_DEATH_CHANCE = 0.005;       // per year, anyone
export const OLD_AGE_START = 40;
export const DEATH_PER_YEAR_OF_AGE = 0.0005;  // extra per year over OLD_AGE_START
export const OVER_LIFESPAN_BASE = 0.3;        // per year once past lifespan
export const OVER_LIFESPAN_STEP = 0.15;       // extra per year past lifespan (reaches 1 in 5 years)
export const LEADERLESS_DAYS = 365;
const DAYS_PER_YEAR = 365;

const NAME_POOL = [
  'Tiberius Corvus', 'Gnaeus Rullus', 'Sextus Marro', 'Lucius Fidenas', 'Aulus Pansa',
  'Litavicus', 'Dumnacus', 'Eporedirix', 'Cingetos', 'Brennos', 'Catuvolcus', 'Vercingenos',
  'Segovax', 'Boduognatus', 'Orgetorix', 'Valetiacus', 'Teutomatus', 'Moritasgus',
];

export const currentYear = state => -52 + Math.floor(state.day / DAYS_PER_YEAR);
export const lifespanOf = char => BASE_LIFESPAN + traitMod(char, 'lifespan');

const alive = c => c && c.alive !== false;

/** Mark dead; if he ruled a state, hand the realm over. */
export function killCharacter(state, charId) {
  const c = state.characters[charId];
  if (!alive(c)) return;
  c.alive = false;
  c.deathYear = currentYear(state);
  for (const [stateId, st] of Object.entries(state.states)) {
    if (st.rulerId === charId) succeed(state, stateId);
  }
}

const eldest = list => list.slice().sort((a, b) => a.birthYear - b.birthYear || (a.id < b.id ? -1 : 1))[0];

function generateHeir(state, stateId, old) {
  state.nextCharNum = state.nextCharNum ?? 1;
  let id;
  do { id = `gen_${state.nextCharNum++}`; } while (state.characters[id]);
  const used = new Set(Object.values(state.characters).map(c => c.name));
  let base = state.rng.pick(NAME_POOL), name = base, n = 1;
  while (used.has(name)) { n += 1; name = `${base} ${'I'.repeat(Math.min(n, 3))}${n > 3 ? n : ''}`; }
  const pool = TRAITS.map(t => t.id);
  const count = state.rng.int(2, 3);
  const picked = [];
  while (picked.length < count) {
    const t = state.rng.pick(pool);
    if (!picked.includes(t)) picked.push(t);
  }
  state.characters[id] = {
    id, name, dynasty: old?.dynasty, birthYear: currentYear(state) - state.rng.int(18, 35),
    traits: picked, stateId, alive: true,
  };
  return id;
}

/** Eldest living child, else eldest living sibling, else a generated heir (leaderless 365 days).
 *  Always leaves state.states[stateId].rulerId pointing at a living character. */
export function succeed(state, stateId) {
  const st = state.states[stateId];
  const old = state.characters[st.rulerId];
  let heirId = null;
  if (old) {
    const kids = (old.childrenIds ?? []).map(i => state.characters[i]).filter(alive);
    if (kids.length) heirId = eldest(kids).id;
    else if (old.parentId) {
      const sibs = Object.values(state.characters)
        .filter(c => c.id !== old.id && c.parentId === old.parentId && alive(c));
      if (sibs.length) heirId = eldest(sibs).id;
    }
  }
  if (heirId) {
    st.leaderless = 0;
    delete st.leaderlessUntil;
  } else {
    heirId = generateHeir(state, stateId, old);
    st.leaderless = LEADERLESS_DAYS;
    st.leaderlessUntil = state.day + LEADERLESS_DAYS;
  }
  st.rulerId = heirId;
  state.characters[heirId].stateId = stateId;
  return heirId;
}

function deathChance(char, year) {
  const age = year - char.birthYear;
  const over = age - lifespanOf(char);
  if (over > 0) return Math.min(1, OVER_LIFESPAN_BASE + OVER_LIFESPAN_STEP * over);
  return BASE_DEATH_CHANCE + Math.max(0, age - OLD_AGE_START) * DEATH_PER_YEAR_OF_AGE;
}

/** Safe to call daily: counts down leaderless days, and processes each completed year once. */
export function ageCharacters(state) {
  for (const st of Object.values(state.states)) {
    if (st.leaderlessUntil !== undefined) {
      st.leaderless = Math.max(0, st.leaderlessUntil - state.day);
      if (st.leaderless === 0) delete st.leaderlessUntil;
    }
  }
  const target = Math.floor(state.day / DAYS_PER_YEAR);
  let done = state.agedYears ?? 0;
  while (done < target) {
    done += 1;
    state.agedYears = done;
    const year = -52 + done;
    for (const id of Object.keys(state.characters)) {
      const c = state.characters[id];
      if (!alive(c)) continue;
      if (state.rng.next() < deathChance(c, year)) killCharacter(state, id);
    }
  }
}
