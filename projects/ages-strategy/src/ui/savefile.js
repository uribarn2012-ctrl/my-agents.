// The save file of the browser game. Pure: no DOM, no localStorage, so Node tests can use it.
//
// A save is `{format, version, sim, ui}`. `sim` is exactly what the simulation's own serialize()
// returns, untouched. `ui` is everything only the screen cares about: the wall-clock time played,
// the chosen game length, the player's battle notes and the "keep playing" flag. Nothing here ever
// writes into a simulation state.
import { serialize, deserialize } from '../sim/save.js';

export const UI_SAVE_FORMAT = 'ages-strategy-ui-save';
export const UI_SAVE_VERSION = 2;
export const NOTES_CAP = 150;
const LENGTH_IDS = ['medium', 'long', 'endless'];

/** The UI side of one game. `length` is a key of LENGTHS in viewmodel.js. */
export function newSession(opts = {}) {
  return cleanSession({ length: opts.length });
}

function cleanSession(ui) {
  const u = ui && typeof ui === 'object' ? ui : {};
  return {
    length: LENGTH_IDS.includes(u.length) ? u.length : 'endless',
    playedMs: Number.isFinite(u.playedMs) && u.playedMs > 0 ? u.playedMs : 0,
    freePlay: u.freePlay === true,
    notes: Array.isArray(u.notes) ? u.notes.filter(n => n && typeof n === 'object' && typeof n.textHe === 'string').slice(-NOTES_CAP) : [],
  };
}

/** @returns {string} the text to store. Changes neither the state nor the session. */
export function packSave(state, session) {
  return JSON.stringify({ format: UI_SAVE_FORMAT, version: UI_SAVE_VERSION, sim: serialize(state), ui: cleanSession(session) });
}

/**
 * @returns {{state: object, session: object}|null} a fresh game and its UI side, or null when the
 * text is not a usable save. Never throws. A save written before the UI part was split off (the
 * UI fields sat inside the game state) is read too: those fields are moved out into the session.
 */
export function unpackSave(raw) {
  try {
    if (typeof raw !== 'string' || !raw) return null;
    const data = JSON.parse(raw);
    if (!data || typeof data !== 'object') return null;
    let state, session;
    if (data.format === UI_SAVE_FORMAT) {
      if (data.version !== UI_SAVE_VERSION || typeof data.sim !== 'string') return null;
      state = deserialize(data.sim);
      session = cleanSession(data.ui);
    } else {
      const { playedMs, uiNotes, freePlay, ...rest } = deserialize(raw);
      const { length, ...options } = rest.options;
      state = { ...rest, options };
      session = cleanSession({ length, playedMs, freePlay, notes: uiNotes });
    }
    const me = state.options?.playerStateId;
    return me && state.states?.[me] ? { state, session } : null;
  } catch { return null; }
}
