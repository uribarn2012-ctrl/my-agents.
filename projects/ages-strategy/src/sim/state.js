import { makeRng } from './rng.js';
import { applyEconomy } from './economy.js';
import { ageCharacters } from './characters.js';
import { advanceArmies } from './military.js';
import { maybeFireEvents } from './events.js';
import { runBots } from './bots.js';

/**
 * @typedef {Object} GameState
 * @property {number} day
 * @property {{next():number,int(min:number,max:number):number,pick(arr:any[]):any}} rng
 * @property {{seed:number,winPercent:number,playerStateId:string|null}} options
 * @property {Object<string,Object>} provinces  keyed by provinceId
 * @property {Object<string,Object>} states     keyed by stateId
 * @property {Object<string,Object>} characters keyed by charId
 * @property {Object<string,Object>} armies    keyed by armyId (military.js)
 * @property {string[]} alliances sorted "a|b" keys (diplomacy.js)
 * @property {Array} log
 *
 * @typedef {{provinces:Array<{id:string,owner:string}>, states:Array<{id:string,name:string}>, characters:Array<{id:string}>}} Scenario
 * @typedef {{type:string, stateId:string}} Command
 */

const keyed = (arr = []) => {
  const o = {};
  for (const item of arr) o[item.id] = structuredClone(item);
  return o;
};

const START_GOLD = 100;

/** Options for a bare-bones game without the opening peace, declared wars, militia and sieges (used by unit tests of the basic mechanics). */
export const CLASSIC_RULES = Object.freeze({ graceDays: 0, warDeclaration: false, provinceDefence: false });

/** Fill per-state / per-province runtime defaults (without overwriting given values). */
function withDefaults(provinces, states, characters) {
  for (const p of Object.values(provinces)) if (p.development === undefined) p.development = 1;
  for (const s of Object.values(states)) {
    if (s.gold === undefined) s.gold = START_GOLD;
    s.units = { infantry: 0, cavalry: 0, archers: 0, siege: 0, ...(s.units || {}) };
    if (s.leaderless === undefined) s.leaderless = 0;
    if (s.capital === undefined) s.capital = Object.values(provinces).filter(p => p.owner === s.id).map(p => p.id).sort()[0] ?? null;
  }
  for (const c of Object.values(characters)) if (c.alive === undefined) c.alive = true;
}

/** @returns {GameState} */
export function createGame(scenario, options) {
  const provinces = keyed(scenario.provinces);
  const states = keyed(scenario.states);
  const characters = keyed(scenario.characters);
  withDefaults(provinces, states, characters);
  // A state that starts with soldiers (start data) has them standing as one army in its capital.
  const armies = {};
  let nextArmyNum = 1;
  for (const s of Object.values(states)) {
    const units = {};
    for (const [t, n] of Object.entries(s.units)) if (n > 0) units[t] = n;
    if (!Object.keys(units).length || !s.capital || !provinces[s.capital]) continue;
    const id = `army_${nextArmyNum++}`;
    armies[id] = { id, stateId: s.id, provinceId: s.capital, units, generalId: null, targetProvinceId: null, daysLeft: 0 };
  }
  return {
    day: 0,
    rng: makeRng(options.seed),
    options: { ...options },
    provinces,
    states,
    characters,
    armies,
    ...(nextArmyNum > 1 ? { nextArmyNum } : {}),
    alliances: [],
    log: [],
  };
}

/**
 * One day, in order: economy, aging, armies, bots, world events. Mutates and returns state.
 * The player's orders go through applyCommand (commands.js) between ticks; `commands` is unused.
 */
export function tick(state, commands = []) {
  state.day += 1;
  applyEconomy(state);
  ageCharacters(state);
  advanceArmies(state);
  runBots(state);
  maybeFireEvents(state);
  return state;
}
