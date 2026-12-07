import { traitMod } from './traits.js';
import { titleMod } from './titles.js';
import units from '../../data/units.json' with { type: 'json' };

// Tunable constants
export const BASE_PROVINCE_INCOME = 2;     // gold/day per province
export const DEV_INCOME = 0.75;            // extra gold/day per development level above 1
export const PORT_INCOME = 1;              // extra gold/day for a port province
export const CAP_BASE = 5;                 // army cap with no land
export const CAP_PER_PROVINCE = 4;         // extra cap per province held
export const FREE_UPKEEP_PER_PROVINCE = 0.5; // upkeep absorbed per province
const PORT_TERRAIN = new Set(['coast', 'island']);

const unitById = Object.fromEntries(units.map(u => [u.id, u]));

const ownedBy = (state, stateId) =>
  Object.values(state.provinces).filter(p => p.owner === stateId);

export function totalUnits(st) {
  return Object.values(st.units || {}).reduce((a, b) => a + b, 0);
}

export function armyCap(state, stateId) {
  return CAP_BASE + CAP_PER_PROVINCE * ownedBy(state, stateId).length;
}

/** Product of the state's active timed modifiers (events: unrest, incomeMod). 1 when there are none. */
export function incomeMultiplier(state, stateId) {
  let m = 1;
  for (const mod of state.states[stateId]?.modifiers ?? []) if (state.day <= mod.until) m *= mod.mult;
  return Math.max(0, m);
}

/** `provs` (the state's provinces, in map order) may be passed in to avoid re-scanning the map. */
export function computeIncome(state, stateId, provs = ownedBy(state, stateId)) {
  const st = state.states[stateId];
  let gross = 0;
  for (const p of provs) {
    const dev = p.development ?? 1;
    gross += BASE_PROVINCE_INCOME + DEV_INCOME * (dev - 1);
    if (p.port ?? PORT_TERRAIN.has(p.terrain)) gross += PORT_INCOME;
  }
  gross *= 1 + traitMod(state.characters[st.rulerId], 'income') + titleMod(state, stateId, 'income');
  gross *= incomeMultiplier(state, stateId);
  let upkeep = 0;
  for (const [type, n] of Object.entries(st.units || {})) upkeep += (unitById[type]?.upkeep ?? 0) * n;
  upkeep = Math.max(0, upkeep - FREE_UPKEEP_PER_PROVINCE * provs.length);
  return gross - upkeep;
}

/** Hire units. Returns false (and changes nothing) if over the cap, unknown type or too poor. */
export function raiseUnits(state, stateId, type, count = 1) {
  const st = state.states[stateId];
  const u = unitById[type];
  if (!u || !Number.isInteger(count) || count < 1) return false;
  if (totalUnits(st) + count > armyCap(state, stateId)) return false;
  const price = u.cost * count;
  if (st.gold < price) return false;
  st.gold -= price;
  st.units[type] = (st.units[type] || 0) + count;
  return true;
}

export function applyEconomy(state) {
  const owned = {}; // one pass over the map instead of one per state
  for (const p of Object.values(state.provinces)) (owned[p.owner] ??= []).push(p);
  for (const id of Object.keys(state.states)) {
    if (state.states[id].pseudo) continue; // rebels and invaders have no treasury
    state.states[id].gold += computeIncome(state, id, owned[id] ?? []);
  }
}
