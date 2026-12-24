// World events: plagues, revolts, invasions, skirmishes. They are random "things that happen in the
// ancient world", not scripted history. Deterministic: only state.rng is used.
import data from '../../data/events.json' with { type: 'json' };
import titles from '../../data/titles.json' with { type: 'json' };
import { removeArmy } from './military.js';

// Tunable constants
export const DAILY_EVENT_CHANCE = 1 / 60;   // world-wide: about one event every 60 days
export const LOG_CAP = 500;                 // oldest log lines are dropped beyond this
export const SPAWN_DEFAULT_DAYS = 10;       // warning before a spawned army strikes

// Hebrew province names: an optional lookup file that a later task adds. Until it exists we use the map's Latin names.
let provinceNamesHe = {};
try {
  const mod = await import('../../data/province_names_he.json', { with: { type: 'json' } });
  setProvinceNamesHe(mod.default);
} catch { /* no lookup yet */ }

/** Replace the Hebrew name lookup: `{provinceId: name}` or `[{id, nameHe}]`. */
export function setProvinceNamesHe(lookup) {
  provinceNamesHe = Array.isArray(lookup)
    ? Object.fromEntries(lookup.map(x => [x.id, x.nameHe ?? x.name]))
    : { ...(lookup ?? {}) };
}

/** The name to show for a province in event text: Hebrew if we have one, else the map's Latin name. */
export function provinceLabel(state, provinceId) {
  const prov = state.provinces?.[provinceId];
  return prov?.nameHe ?? provinceNamesHe[provinceId] ?? prov?.name ?? provinceId;
}

export const EVENTS = data;
const byId = Object.fromEntries(EVENTS.map(e => [e.id, e]));
export const getEvent = id => byId[id];

/** States that are not real players of the game: they never win, earn, ally or get events. */
export const PSEUDO_STATES = {
  rebels: { name: 'מורדים', color: '#5a5a5a' },
  invaders: { name: 'פולשים', color: '#2b2b2b' },
};

const regionSets = Object.fromEntries(Object.entries(titles.regions).map(([k, ids]) => [k, new Set(ids)]));
const unitTotal = u => Object.values(u || {}).reduce((s, n) => s + n, 0);
const isTargetable = st => !!st && !st.eliminated && !st.pseudo;

function ensurePseudoState(state, id) {
  let st = state.states[id];
  if (!st) {
    const def = PSEUDO_STATES[id] ?? { name: id, color: '#444444' };
    st = state.states[id] = {
      id, name: def.name, color: def.color, pseudo: true, gold: 0,
      units: { infantry: 0, cavalry: 0, archers: 0, siege: 0 }, leaderless: 0, capital: null,
    };
  }
  st.pseudo = true;
  delete st.eliminated; // a new band can rise after the last one was wiped out
  return st;
}

function addModifier(state, stateId, type, mult, days, eventId) {
  const st = state.states[stateId];
  st.modifiers = st.modifiers ?? [];
  st.modifiers.push({ type, mult, until: state.day + days, eventId: eventId ?? null });
}

/** Apply one effect to its target ({stateId, provinceId}). Mutates state. */
export function applyEffect(state, effect, target, eventId) {
  const st = state.states[target.stateId];
  if (!st) return;
  switch (effect.type) {
    case 'unrest': // angry or frightened people pay less: a temporary income penalty
      addModifier(state, target.stateId, 'unrest', Math.max(0, 1 - effect.amount), effect.days, eventId);
      break;
    case 'incomeMod':
      addModifier(state, target.stateId, 'incomeMod', effect.mult, effect.days, eventId);
      break;
    case 'armyLoss': {
      const frac = Math.max(0, Math.min(100, effect.percent)) / 100;
      const inArmies = {};
      const mine = Object.keys(state.armies ?? {}).sort().map(id => state.armies[id]).filter(a => a.stateId === target.stateId);
      for (const a of mine) for (const [t, n] of Object.entries(a.units)) inArmies[t] = (inArmies[t] || 0) + n;
      for (const t of Object.keys(st.units).sort()) { // units not attached to any army
        const loose = Math.max(0, st.units[t] - (inArmies[t] || 0));
        st.units[t] -= Math.round(loose * frac);
      }
      for (const a of mine) {
        for (const t of Object.keys(a.units).sort()) {
          const lost = Math.round(a.units[t] * frac);
          a.units[t] -= lost;
          st.units[t] = Math.max(0, (st.units[t] || 0) - lost);
        }
        if (unitTotal(a.units) === 0) removeArmy(state, a.id);
      }
      break;
    }
    case 'spawnArmy': {
      if (!state.provinces[target.provinceId]) break;
      const owner = ensurePseudoState(state, effect.owner);
      state.armies = state.armies ?? {};
      state.nextArmyNum = state.nextArmyNum ?? 1;
      const id = `army_${state.nextArmyNum++}`;
      // It stands on the province and "arrives" (fights the garrison, then takes it) after the warning period.
      state.armies[id] = {
        id, stateId: effect.owner, provinceId: target.provinceId, units: { ...effect.units }, generalId: null,
        targetProvinceId: target.provinceId, daysLeft: effect.days ?? SPAWN_DEFAULT_DAYS,
      };
      for (const [t, n] of Object.entries(effect.units)) owner.units[t] = (owner.units[t] || 0) + n;
      break;
    }
  }
}

const pct = x => Math.round(Math.abs(x) * 100);

/** One Hebrew sentence saying what the effect does, built from the numbers so it can never disagree with them. */
export function effectTextHe(effect) {
  switch (effect.type) {
    case 'unrest':
      return `אי־שקט: ההכנסה יורדת ב־${pct(effect.amount)}% למשך ${effect.days} ימים.`;
    case 'incomeMod':
      return effect.mult >= 1
        ? `ההכנסה עולה ב־${pct(effect.mult - 1)}% למשך ${effect.days} ימים.`
        : `ההכנסה יורדת ב־${pct(1 - effect.mult)}% למשך ${effect.days} ימים.`;
    case 'armyLoss':
      return `הצבא מאבד ${effect.percent}% מהיחידות שלו.`;
    case 'spawnArmy': {
      const who = PSEUDO_STATES[effect.owner]?.name ?? effect.owner;
      return `צבא של ${who} (${unitTotal(effect.units)} יחידות) יכבוש את הפרובינציה בעוד ${effect.days ?? SPAWN_DEFAULT_DAYS} ימים, אלא אם יחכה לו שם צבא חזק ממנו.`;
    }
    default:
      return '';
  }
}

function stateFacts(state) {
  const facts = {};
  for (const [id, st] of Object.entries(state.states)) {
    facts[id] = { ok: isTargetable(st), provinces: 0, hasArmy: unitTotal(st.units) > 0 };
  }
  for (const p of Object.values(state.provinces)) if (facts[p.owner]) facts[p.owner].provinces += 1;
  return facts;
}

/** Province ids the event may strike right now (owner alive, not pseudo, all conditions met). */
function candidates(state, event, facts, only = {}) {
  const c = event.conditions ?? {};
  const out = [];
  for (const p of Object.values(state.provinces)) {
    const f = facts[p.owner];
    if (!f || !f.ok) continue;
    if (only.stateId && p.owner !== only.stateId) continue;
    if (only.provinceId && p.id !== only.provinceId) continue;
    if (c.terrain && !c.terrain.includes(p.terrain)) continue;
    if (c.regions && !c.regions.some(r => regionSets[r]?.has(p.id))) continue;
    if (c.stateIds && !c.stateIds.includes(p.owner)) continue;
    if (c.minProvinces !== undefined && f.provinces < c.minProvinces) continue;
    if (c.maxProvinces !== undefined && f.provinces > c.maxProvinces) continue;
    if (c.hasArmy && !f.hasArmy) continue;
    out.push(p.id);
  }
  return out;
}

function fireAt(state, event, provinceId) {
  const prov = state.provinces[provinceId];
  const stateId = prov.owner;
  const st = state.states[stateId];
  const target = { stateId, provinceId };
  for (const eff of event.effects) applyEffect(state, eff, target, event.id);
  const story = event.textHe.replaceAll('{state}', st.name ?? stateId).replaceAll('{province}', provinceLabel(state, provinceId));
  const textHe = [story, ...event.effects.map(effectTextHe)].join(' ');
  const rec = { day: state.day, textHe, stateId, kind: event.kind, eventId: event.id, provinceId };
  state.log = state.log ?? [];
  state.log.push(rec);
  if (state.log.length > LOG_CAP) state.log.splice(0, state.log.length - LOG_CAP);
  state.eventsFired = (state.eventsFired ?? 0) + 1;
  return rec;
}

/**
 * Fire a specific event now (used by tests and scripted moments). `only` may pin {stateId} and/or
 * {provinceId}. Returns the log record, or null when no valid target exists (e.g. an eliminated state).
 */
export function fireEvent(state, eventId, only = {}, rng = state.rng) {
  const event = byId[eventId];
  if (!event) return null;
  const list = candidates(state, event, stateFacts(state), only);
  if (list.length === 0) return null;
  return fireAt(state, event, list.length === 1 ? list[0] : rng.pick(list));
}

/** Daily housekeeping that needs no dice: expired modifiers, and beaten raiders that have nowhere to go. */
function cleanup(state) {
  for (const st of Object.values(state.states)) {
    if (st.modifiers) st.modifiers = st.modifiers.filter(m => state.day <= m.until);
  }
  for (const id of Object.keys(state.armies ?? {}).sort()) {
    const a = state.armies[id];
    if (!state.states[a.stateId]?.pseudo || a.targetProvinceId) continue;
    if (state.provinces[a.provinceId]?.owner !== a.stateId) removeArmy(state, id);
  }
}

/**
 * Once per day (from tick, after armies move). At most one event; it strikes a province picked by the
 * dice among those that meet the event's conditions, so big realms are hit more often than small ones.
 * @returns {Array<{day:number,textHe:string,stateId:string,kind:string,eventId:string,provinceId:string}>}
 */
export function maybeFireEvents(state, rng = state.rng) {
  cleanup(state);
  if (rng.next() >= DAILY_EVENT_CHANCE) return [];
  const facts = stateFacts(state);
  const options = [];
  let total = 0;
  for (const event of EVENTS) {
    const list = candidates(state, event, facts);
    if (list.length === 0) continue;
    options.push({ event, list });
    total += event.weight;
  }
  if (options.length === 0) return [];
  let roll = rng.next() * total;
  let chosen = options[options.length - 1];
  for (const o of options) {
    roll -= o.event.weight;
    if (roll < 0) { chosen = o; break; }
  }
  return [fireAt(state, chosen.event, rng.pick(chosen.list))];
}
