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

/** @returns {GameState} */
export function createGame(scenario, options) {
  return {
    day: 0,
    rng: makeRng(options.seed),
    options: { ...options },
    provinces: keyed(scenario.provinces),
    states: keyed(scenario.states),
    characters: keyed(scenario.characters),
    log: [],
  };
}

/** Mutates and returns state. Commands are ignored for now. */
export function tick(state, commands = []) {
  state.day += 1;
  return state;
}
