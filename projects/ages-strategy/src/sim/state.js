import { makeRng } from './rng.js';

/**
 * @typedef {Object} GameState
 * @property {number} day
 * @property {{next():number,int(min:number,max:number):number,pick(arr:any[]):any}} rng
 * @property {{seed:number,winPercent:number,playerStateId:string|null}} options
 * @property {Object<string,Object>} provinces  keyed by provinceId
 * @property {Object<string,Object>} states     keyed by stateId
 * @property {Object<string,Object>} characters keyed by charId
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

/** Fill per-state / per-province runtime defaults (without overwriting given values). */
function withDefaults(provinces, states, characters) {
  for (const p of Object.values(provinces)) if (p.development === undefined) p.development = 1;
  for (const s of Object.values(states)) {
    if (s.gold === undefined) s.gold = START_GOLD;
    s.units = { infantry: 0, cavalry: 0, archers: 0, siege: 0, ...(s.units || {}) };
    if (s.leaderless === undefined) s.leaderless = 0;
  }
  for (const c of Object.values(characters)) if (c.alive === undefined) c.alive = true;
}

/** @returns {GameState} */
export function createGame(scenario, options) {
  const provinces = keyed(scenario.provinces);
  const states = keyed(scenario.states);
  const characters = keyed(scenario.characters);
  withDefaults(provinces, states, characters);
  return {
    day: 0,
    rng: makeRng(options.seed),
    options: { ...options },
    provinces,
    states,
    characters,
    log: [],
  };
}

/** Mutates and returns state. Commands are ignored for now. */
export function tick(state, commands = []) {
  state.day += 1;
  return state;
}
