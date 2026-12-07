import { traitMod } from './traits.js';
import { raiseUnits } from './economy.js';
import { titleMod } from './titles.js';
import { canAttack, dissolveAlliances, recordConquest, endWarsOf } from './diplomacy.js';
import units from '../../data/units.json' with { type: 'json' };

// Tunable constants
export const DEFENDER_BONUS = { mountains: 1.5, hills: 1.25, forest: 1.15 }; // other terrain: 1
export const MARCH_BASE_DAYS = 3;
export const MARCH_TERRAIN_DAYS = { mountains: 3, hills: 2, forest: 2, desert: 2 };
export const BATTLE_VARIANCE = 0.05;      // +-5% random swing on each side
export const LOSER_LOSS_FRACTION = 0.7;
export const WINNER_LOSS_FRACTION = 0.5;  // scaled by loser/winner strength ratio
// Province defence: every province has its own militia that an attacker must beat, then a siege before it falls.
export const MILITIA_BASE = 3;            // militia (counted as infantry) of a plain province
export const MILITIA_PER_DEV = 1;         // extra per development level above 1
export const MILITIA_CAPITAL = 4;         // extra in a capital
export const MILITIA_REGEN_DAYS = 10;     // a beaten militia gets one man back every this many days
export const SIEGE_BASE_DAYS = 4;
export const SIEGE_TERRAIN_DAYS = { mountains: 4, hills: 2 };
export const SIEGE_CAPITAL_DAYS = 4;
export const SIEGE_UNITS_PER_DAY = 2;     // every 2 siege engines cut the siege by a day
export const SIEGE_MIN_DAYS = 1;

const unitById = Object.fromEntries(units.map(u => [u.id, u]));
const unitTotal = u => Object.values(u || {}).reduce((s, n) => s + n, 0);
const sortedIds = o => Object.keys(o).sort();

const defenceOn = state => state.options?.provinceDefence !== false;

/** Full militia of a province. Rebel-held land has none (the band itself is the defence). */
export function militiaMax(state, prov) {
  if (!defenceOn(state) || !prov?.owner) return 0;
  const owner = state.states[prov.owner];
  if (!owner || owner.pseudo) return 0;
  return MILITIA_BASE + MILITIA_PER_DEV * Math.max(0, (prov.development ?? 1) - 1) + (owner.capital === prov.id ? MILITIA_CAPITAL : 0);
}

/** Militia standing in the province right now (`prov.militia` is only stored while it is below full). */
export function militiaOf(state, prov) {
  const max = militiaMax(state, prov);
  return prov.militia === undefined ? max : Math.max(0, Math.min(prov.militia, max));
}

/** How hard the militia fights against `attacker` (terrain, the owner's titles and the defender bonus all count). */
export function militiaStrength(state, prov, attacker) {
  const n = militiaOf(state, prov);
  if (n <= 0) return 0;
  return expectedStrength(state, { units: { infantry: n }, stateId: prov.owner, generalId: null }, attacker, prov.terrain, true);
}

/** Days an army must besiege the province after beating its defenders. Rebel mobs do not besiege. */
export function siegeDays(state, army, prov) {
  if (!defenceOn(state) || state.states[army.stateId]?.pseudo) return 0;
  let d = SIEGE_BASE_DAYS + (SIEGE_TERRAIN_DAYS[prov.terrain] ?? 0);
  if (prov.owner && state.states[prov.owner]?.capital === prov.id) d += SIEGE_CAPITAL_DAYS;
  d -= Math.floor((army.units.siege || 0) / SIEGE_UNITS_PER_DAY);
  return Math.max(SIEGE_MIN_DAYS, d);
}

export function provincesOwned(state, stateId) {
  return Object.values(state.provinces).filter(p => p.owner === stateId).length;
}

function ownCapital(state, stateId) {
  const st = state.states[stateId];
  if (st.capital && state.provinces[st.capital]?.owner === stateId) return st.capital;
  const owned = Object.values(state.provinces).filter(p => p.owner === stateId).map(p => p.id).sort();
  return owned[0] ?? null;
}

/** Hire units into the state's army at its capital (one source of truth: raiseUnits + the army stack). */
export function raiseArmy(state, stateId, unitType, count) {
  const st = state.states[stateId];
  if (!st || st.eliminated) return false;
  const cap = ownCapital(state, stateId);
  if (!cap) return false;
  if (!raiseUnits(state, stateId, unitType, count)) return false;
  st.capital = cap;
  state.armies = state.armies ?? {};
  let army = Object.values(state.armies).find(a => a.stateId === stateId && a.provinceId === cap && !a.targetProvinceId);
  if (!army) {
    state.nextArmyNum = state.nextArmyNum ?? 1;
    const id = `army_${state.nextArmyNum++}`;
    army = { id, stateId, provinceId: cap, units: {}, generalId: null, targetProvinceId: null, daysLeft: 0 };
    state.armies[id] = army;
  }
  army.units[unitType] = (army.units[unitType] || 0) + count;
  return true;
}

export function appointGeneral(state, armyId, charId) {
  const army = state.armies?.[armyId];
  if (!army) return;
  army.generalId = charId ?? null;
}

/** The army is no longer besieging anything (the flag must never outlive the siege: it would mean a free capture). */
function endSiege(army) { delete army.sieging; delete army.siegeOwner; }

export function ordersAttack(state, armyId, targetProvinceId) {
  const army = state.armies?.[armyId];
  const target = state.provinces[targetProvinceId];
  if (!army || !target) return false;
  const here = state.provinces[army.provinceId];
  if (!here?.landNeighbours?.includes(targetProvinceId)) return false;
  if (target.owner === army.stateId) return false;
  if (target.owner && !canAttack(state, army.stateId, target.owner)) return false;
  endSiege(army); // new orders: whatever siege it was in is abandoned
  army.targetProvinceId = targetProvinceId;
  army.daysLeft = MARCH_BASE_DAYS + (MARCH_TERRAIN_DAYS[target.terrain] ?? 0);
  return true;
}

/**
 * March an army to a neighbouring province of its own state (no fighting). `route` may list further
 * own provinces to keep walking through, each next to the one before. At the end of the road the
 * army joins an idle own army standing there.
 */
export function ordersMove(state, armyId, targetProvinceId, route = []) {
  const army = state.armies?.[armyId];
  if (!army || unitTotal(army.units) === 0 || !Array.isArray(route)) return false;
  let from = state.provinces[army.provinceId];
  for (const id of [targetProvinceId, ...route]) {
    const next = typeof id === 'string' ? state.provinces[id] : null;
    if (!next || next.owner !== army.stateId || !from?.landNeighbours?.includes(id)) return false;
    from = next;
  }
  const target = state.provinces[targetProvinceId];
  endSiege(army);
  army.targetProvinceId = targetProvinceId;
  army.daysLeft = MARCH_BASE_DAYS + (MARCH_TERRAIN_DAYS[target.terrain] ?? 0);
  if (route.length) army.route = [...route]; else delete army.route;
  return true;
}

/**
 * Split `units` ({type: count}) off an idle army into a new army on the same province.
 * At least one unit must stay behind. Returns the new army's id, or null (nothing changed).
 */
export function splitArmy(state, armyId, units) {
  const army = state.armies?.[armyId];
  if (!army || army.targetProvinceId || !units || typeof units !== 'object') return null;
  let moved = 0;
  for (const [t, n] of Object.entries(units)) {
    if (!Number.isInteger(n) || n < 0 || n > (army.units[t] || 0)) return null;
    moved += n;
  }
  if (moved < 1 || moved >= unitTotal(army.units)) return null;
  state.nextArmyNum = state.nextArmyNum ?? 1;
  const id = `army_${state.nextArmyNum++}`;
  const part = {};
  for (const t of Object.keys(units).sort()) {
    if (!units[t]) continue;
    part[t] = units[t];
    army.units[t] -= units[t];
  }
  state.armies[id] = { id, stateId: army.stateId, provinceId: army.provinceId, units: part, generalId: null, targetProvinceId: null, daysLeft: 0 };
  return id;
}

/** Join two idle armies of the same state that stand on the same province. `fromId` disappears into `intoId`. */
export function mergeArmies(state, intoId, fromId) {
  const into = state.armies?.[intoId], from = state.armies?.[fromId];
  if (!into || !from || into === from || into.stateId !== from.stateId || into.provinceId !== from.provinceId) return false;
  if (into.targetProvinceId || from.targetProvinceId) return false;
  for (const [t, n] of Object.entries(from.units)) into.units[t] = (into.units[t] || 0) + n;
  if (!into.generalId) into.generalId = from.generalId;
  delete state.armies[fromId]; // the soldiers live on in the other army, so the state's totals do not change
  return true;
}

/** An army that walked into its own province: join the idle own army already standing there, if any. */
function arriveHome(state, army, provinceId) {
  army.provinceId = provinceId;
  if (army.route?.length) { // still on the road: keep walking if the next stretch is still ours
    const [next, ...rest] = army.route;
    if (ordersMove(state, army.id, next, rest)) return;
    delete army.route;
  }
  const host = sortedIds(state.armies).map(id => state.armies[id])
    .find(a => a.id !== army.id && a.stateId === army.stateId && a.provinceId === provinceId && !a.targetProvinceId);
  if (host) mergeArmies(state, host.id, army.id);
}

/**
 * Expected combat strength of `army` against `enemy` on `terrain`.
 * Per unit: strength x counter multiplier vs enemy mix x terrain modifier; whole army x general
 * (armyStrength trait mod) x defender terrain bonus if defending.
 */
export function expectedStrength(state, army, enemy, terrain, isDefender) {
  const mine = army?.units ?? {};
  const theirs = enemy?.units ?? {};
  const enemyTotal = unitTotal(theirs);
  let sum = 0;
  for (const [type, n] of Object.entries(mine)) {
    const u = unitById[type];
    if (!u || n <= 0) continue;
    let counter = 1;
    if (enemyTotal > 0) {
      counter = 0;
      for (const [et, en] of Object.entries(theirs)) counter += (u.counters?.[et] ?? 1) * en / enemyTotal;
    }
    sum += n * u.strength * counter * (u.terrain?.[terrain] ?? 1);
  }
  const general = army?.generalId ? state.characters?.[army.generalId] : null;
  sum *= 1 + traitMod(general, 'armyStrength') + titleMod(state, army?.stateId, 'armyStrength');
  if (isDefender) sum *= DEFENDER_BONUS[terrain] ?? 1;
  return sum;
}

function applyFraction(army, fraction) {
  let lost = 0;
  for (const type of sortedIds(army.units)) {
    const n = army.units[type];
    if (n <= 0) continue;
    const l = Math.min(n, Math.max(fraction > 0 ? 1 : 0, Math.round(n * fraction)));
    army.units[type] = n - l;
    lost += l;
  }
  return lost;
}

function applyLosses(state, army, fraction) {
  const st = state.states?.[army.stateId];
  const before = { ...army.units };
  const lost = applyFraction(army, fraction);
  if (st) for (const [t, n] of Object.entries(before)) {
    const d = n - army.units[t];
    if (d) st.units[t] = Math.max(0, (st.units[t] || 0) - d);
  }
  return lost;
}

/** a = attacker, b = defender (fights on b's province). Deterministic given state.rng. Mutates unit counts. */
export function resolveBattle(state, a, b) {
  const terrain = state.provinces?.[b.provinceId]?.terrain ?? state.provinces?.[a.provinceId]?.terrain ?? 'plains';
  const na = unitTotal(a.units), nb = unitTotal(b.units);
  if (na === 0 || nb === 0) return { winner: na > 0 ? 'a' : 'b', lossesA: 0, lossesB: 0 };
  const swing = () => 1 + (state.rng.next() * 2 - 1) * BATTLE_VARIANCE;
  const sa = expectedStrength(state, a, b, terrain, false) * swing();
  const sb = expectedStrength(state, b, a, terrain, true) * swing();
  const winner = sa > sb ? 'a' : 'b';
  const [w, l] = winner === 'a' ? [sa, sb] : [sb, sa];
  const ratio = w > 0 ? Math.min(1, l / w) : 1;
  const lossFracWinner = WINNER_LOSS_FRACTION * ratio * ratio;
  const lossesA = applyLosses(state, a, winner === 'a' ? lossFracWinner : LOSER_LOSS_FRACTION);
  const lossesB = applyLosses(state, b, winner === 'b' ? lossFracWinner : LOSER_LOSS_FRACTION);
  return { winner, lossesA, lossesB };
}

/** The attacker against the province's own militia. Returns true if the militia is beaten (or there is none). */
function fightMilitia(state, army, prov) {
  const n = militiaOf(state, prov);
  if (n <= 0) return true;
  const militia = { units: { infantry: n }, stateId: prov.owner, generalId: null };
  const swing = () => 1 + (state.rng.next() * 2 - 1) * BATTLE_VARIANCE;
  const sa = expectedStrength(state, army, militia, prov.terrain, false) * swing();
  const sb = expectedStrength(state, militia, army, prov.terrain, true) * swing();
  const won = sa > sb;
  const [w, l] = won ? [sa, sb] : [sb, sa];
  const ratio = w > 0 ? Math.min(1, l / w) : 1;
  const winnerLoss = WINNER_LOSS_FRACTION * ratio * ratio;
  applyLosses(state, army, won ? winnerLoss : LOSER_LOSS_FRACTION);
  prov.militia = won ? 0 : Math.max(1, n - Math.round(n * winnerLoss));
  return won;
}

function regrowMilitia(state) {
  if (!defenceOn(state) || (state.day ?? 0) % MILITIA_REGEN_DAYS !== 0) return;
  const besieged = new Set();
  for (const a of Object.values(state.armies ?? {})) if (a.sieging) besieged.add(a.targetProvinceId);
  for (const p of Object.values(state.provinces)) {
    if (p.militia === undefined || besieged.has(p.id)) continue;
    p.militia += 1;
    if (p.militia >= militiaMax(state, p)) delete p.militia;
  }
}

export function removeArmy(state, armyId) {
  const army = state.armies?.[armyId];
  if (!army) return;
  const st = state.states[army.stateId];
  if (st) for (const [t, n] of Object.entries(army.units)) st.units[t] = Math.max(0, (st.units[t] || 0) - n);
  delete state.armies[armyId];
}

/** Change a province's owner; fix the old owner's capital, armies and elimination. */
export function captureProvince(state, provinceId, newOwner) {
  const prov = state.provinces[provinceId];
  if (!prov) return;
  const old = prov.owner;
  prov.owner = newOwner;
  if (defenceOn(state) && old !== newOwner) prov.militia = 0; // the new master has to raise his own
  if (!old || old === newOwner || !state.states[old]) return;
  const oldSt = state.states[old];
  if (provincesOwned(state, old) === 0) {
    oldSt.eliminated = true;
    oldSt.capital = null;
    dissolveAlliances(state, old);
    endWarsOf(state, old);
    for (const id of Object.keys(state.armies ?? {})) if (state.armies[id].stateId === old) removeArmy(state, id);
    for (const t of Object.keys(oldSt.units)) oldSt.units[t] = 0;
    return;
  }
  if (oldSt.capital === provinceId || !oldSt.capital) {
    const owned = Object.values(state.provinces).filter(p => p.owner === old)
      .sort((x, y) => (y.development ?? 1) - (x.development ?? 1) || (x.id < y.id ? -1 : 1));
    oldSt.capital = owned[0].id;
  }
  // old owner's armies stranded on the lost province fall back to the capital
  for (const army of Object.values(state.armies ?? {})) {
    if (army.stateId === old && army.provinceId === provinceId) {
      army.provinceId = oldSt.capital; army.targetProvinceId = null; army.daysLeft = 0;
      delete army.route; endSiege(army);
    }
  }
  recordConquest(state, newOwner, old); // a war that has cost the loser enough land ends here
}

function retreat(state, army) {
  const here = state.provinces[army.provinceId];
  const dest = (here?.landNeighbours ?? []).slice().sort()
    .find(id => state.provinces[id]?.owner === army.stateId);
  endSiege(army); // a beaten besieger has lost its siege
  if (dest) { army.provinceId = dest; army.targetProvinceId = null; army.daysLeft = 0; }
  else removeArmy(state, army.id);
}

/** One day of movement and battles for all armies (stable id order). */
export function advanceArmies(state) {
  regrowMilitia(state);
  const armies = state.armies;
  if (!armies) return;
  for (const id of Object.keys(armies).sort()) {
    const army = armies[id];
    if (!army || !army.targetProvinceId) continue;
    if (unitTotal(army.units) === 0) { removeArmy(state, id); continue; }
    army.daysLeft -= 1;
    if (army.daysLeft > 0) continue;
    const targetId = army.targetProvinceId;
    const target = state.provinces[targetId];
    army.targetProvinceId = null; army.daysLeft = 0;
    // The siege is over today (or was never begun). It only counts against the owner it was laid against:
    // if somebody else took the province meanwhile, the fight starts from the beginning (or is called off).
    const sieging = army.sieging === true && !!target && army.siegeOwner === target.owner;
    endSiege(army);
    if (!target) continue;
    if (target.owner === army.stateId) { arriveHome(state, army, targetId); continue; }
    delete army.route;
    if (target.owner && !canAttack(state, army.stateId, target.owner)) continue;
    // fight every defending army stationed on the target, in id order
    let lost = false;
    for (const did of Object.keys(armies).sort()) {
      const def = armies[did];
      if (!def || def.provinceId !== targetId || def.stateId === army.stateId) continue;
      if (!canAttack(state, army.stateId, def.stateId)) continue;
      const moved = { ...army, provinceId: targetId };
      const r = resolveBattle(state, moved, def);
      army.units = moved.units;
      if (unitTotal(def.units) === 0) removeArmy(state, did); else if (r.winner === 'a') retreat(state, def);
      if (r.winner === 'b') { lost = true; break; }
    }
    if (unitTotal(army.units) === 0) { removeArmy(state, id); continue; }
    if (lost) continue; // beaten attacker stays on its own province
    if (!sieging) {
      const won = fightMilitia(state, army, target);
      if (unitTotal(army.units) === 0) { removeArmy(state, id); continue; }
      if (!won) continue;
      const days = siegeDays(state, army, target);
      if (days > 0) { army.sieging = true; army.siegeOwner = target.owner; army.targetProvinceId = targetId; army.daysLeft = days; continue; }
    }
    army.provinceId = targetId;
    captureProvince(state, targetId, army.stateId);
  }
}
