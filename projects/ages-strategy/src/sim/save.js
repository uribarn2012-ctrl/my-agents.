// Save and load. The whole game state is plain JSON except the RNG, which is a class instance:
// we store its internal position (`a`) and rebuild a real instance on load, so a loaded game
// continues exactly like the original.
import { makeRng } from './rng.js';

export const SAVE_FORMAT = 'ages-strategy-save';
export const SAVE_VERSION = 1;

/** @returns {string} JSON text. Does not change the state. */
export function serialize(state) {
  return JSON.stringify({
    format: SAVE_FORMAT,
    version: SAVE_VERSION,
    state: { ...state, rng: { a: state.rng.a }, alliances: [...(state.alliances ?? [])] },
  });
}

const isObj = v => !!v && typeof v === 'object' && !Array.isArray(v);

/** @returns {import('./state.js').GameState} a fresh, independent game. Throws on a broken save. */
export function deserialize(json) {
  let data;
  try { data = JSON.parse(json); } catch { throw new Error('Bad save: not valid JSON'); }
  if (!isObj(data) || !isObj(data.state)) throw new Error('Bad save: no game state inside');
  if (data.version !== SAVE_VERSION) throw new Error(`Bad save: unsupported version ${data.version}`);
  const s = data.state;
  const ok = Number.isInteger(s.day) && isObj(s.provinces) && isObj(s.states) && isObj(s.characters)
    && isObj(s.options) && isObj(s.rng) && Number.isInteger(s.rng.a);
  if (!ok) throw new Error('Bad save: the game state is incomplete');
  return {
    ...s,
    rng: makeRng(s.rng.a),
    armies: isObj(s.armies) ? s.armies : {},
    alliances: Array.isArray(s.alliances) ? s.alliances : [],
    log: Array.isArray(s.log) ? s.log : [],
  };
}
