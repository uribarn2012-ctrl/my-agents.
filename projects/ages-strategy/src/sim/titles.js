// Optional titles: claimed by a state, bonus recomputed from current province ownership every time
// (nothing cached). Titles never affect the win condition.
import data from '../../data/titles.json' with { type: 'json' };

export const TITLES = data.titles;
export const REGIONS = data.regions;
const byId = Object.fromEntries(TITLES.map(t => [t.id, t]));

export const getTitle = id => byId[id];

const ownsAll = (state, stateId, ids) => ids.every(id => state.provinces[id]?.owner === stateId);

/** Are the requirements met right now? */
export function meetsRequirements(state, stateId, title) {
  const r = title.requires;
  if (r.provinces) return ownsAll(state, stateId, r.provinces);
  const { region, pct } = r.percentOfRegion;
  const ids = data.regions[region] ?? [];
  if (ids.length === 0) return false;
  const owned = ids.filter(id => state.provinces[id]?.owner === stateId).length;
  return owned * 100 >= pct * ids.length;
}

const claimed = (state, stateId) => state.states[stateId]?.titles ?? [];

/** Titles the state meets the requirements for but has not claimed yet. */
export function availableTitles(state, stateId) {
  const st = state.states[stateId];
  if (!st || st.eliminated) return [];
  const have = new Set(claimed(state, stateId));
  return TITLES.filter(t => !have.has(t.id) && meetsRequirements(state, stateId, t));
}

export function claimTitle(state, stateId, titleId) {
  const st = state.states[stateId];
  const title = byId[titleId];
  if (!st || st.eliminated || !title) return false;
  if (claimed(state, stateId).includes(titleId)) return false;
  if (!meetsRequirements(state, stateId, title)) return false;
  st.titles = [...claimed(state, stateId), titleId];
  return true;
}

/** Claimed AND requirements still met. */
export function titleIsActive(state, stateId, titleId) {
  const t = byId[titleId];
  return !!t && claimed(state, stateId).includes(titleId) && meetsRequirements(state, stateId, t);
}

function activeTitles(state, stateId) {
  return claimed(state, stateId).filter(id => titleIsActive(state, stateId, id)).map(id => byId[id]);
}

/** Sum of a grant key ('income' | 'armyStrength' | 'diplomacy') over the state's active titles. */
export function titleMod(state, stateId, key) {
  let sum = 0;
  for (const t of activeTitles(state, stateId)) sum += t.grants[key] ?? 0;
  return Math.round(sum * 1e6) / 1e6;
}

/** Highest rank among active titles (0 if none). */
export function titleRank(state, stateId) {
  return activeTitles(state, stateId).reduce((m, t) => Math.max(m, t.grants.rank ?? 0), 0);
}
