// The simulation changes the map quietly (it keeps no battle reports). This watcher compares the game
// before and after a day and writes, in Hebrew, what happened TO THE PLAYER: land won and lost,
// battles, sieges, a new ruler. Read-only: it never changes the game.
import { provinceLabel } from '../sim/events.js';
import { nameHe } from './names.js';
import { formatMen } from './format.js';

const unitTotal = u => Object.values(u || {}).reduce((s, n) => s + n, 0);
const stateName = (state, id) => state.states[id]?.name ?? 'אף אחד';

/** What we need to remember about a day to compare it with the next one. */
export function snapshot(state, me) {
  const owners = {};
  for (const p of Object.values(state.provinces)) owners[p.id] = p.owner ?? null;
  const armies = {};
  for (const a of Object.values(state.armies ?? {})) {
    if (a.stateId !== me) continue;
    armies[a.id] = { total: unitTotal(a.units), provinceId: a.provinceId, target: a.targetProvinceId ?? null, sieging: a.sieging === true };
  }
  const besiegers = {}; // my provinces under siege -> who
  for (const a of Object.values(state.armies ?? {})) {
    if (a.sieging && a.stateId !== me && owners[a.targetProvinceId] === me) besiegers[a.targetProvinceId] = a.stateId;
  }
  const st = state.states[me];
  return { day: state.day, owners, armies, besiegers, rulerId: st?.rulerId ?? null, gold: st?.gold ?? 0 };
}

/**
 * Notes for the player about what changed since `before`.
 * @returns {Array<{day:number, kind:'gain'|'loss'|'battle'|'siege'|'ruler'|'armyLost'|'besieged', textHe:string, provinceId?:string, good:boolean}>}
 */
export function diff(before, state, me) {
  const notes = [];
  if (!before || !state.states[me]) return notes;
  const add = (kind, textHe, provinceId, good) => notes.push({ day: state.day, kind, textHe, provinceId, good });
  const lostHere = new Set();
  for (const p of Object.values(state.provinces)) {
    const was = before.owners[p.id];
    if (was === p.owner) continue;
    if (p.owner === me) add('gain', `כבשת את ${provinceLabel(state, p.id)} מידי ${stateName(state, was)}.`, p.id, true);
    else if (was === me) { add('loss', `איבדת את ${provinceLabel(state, p.id)}: ${stateName(state, p.owner)} כבשו אותה.`, p.id, false); lostHere.add(p.id); }
  }
  const now = {};
  for (const a of Object.values(state.armies ?? {})) if (a.stateId === me) now[a.id] = a;
  for (const [id, old] of Object.entries(before.armies)) {
    const a = now[id];
    const where = old.target ?? old.provinceId;
    if (!a) {
      // gone: either merged into a comrade standing on the same province, or destroyed
      const merged = Object.values(now).some(o => !before.armies[o.id] || unitTotal(o.units) > before.armies[o.id].total);
      if (!merged) add('armyLost', `צבא שלך (${formatMen(old.total)} חיילים) הושמד ליד ${provinceLabel(state, where)}.`, where, false);
      continue;
    }
    const total = unitTotal(a.units);
    if (total < old.total) {
      const lost = old.total - total;
      const took = state.provinces[where]?.owner === me && before.owners[where] !== me;
      const stillOut = a.sieging === true;
      const tail = took ? '' : stillOut ? ' המגינים הובסו.' : (old.target && !a.targetProvinceId && a.provinceId !== old.target ? ' ההתקפה נהדפה.' : '');
      if (!old.target) add('battle', `הצבא שלך ב${provinceLabel(state, where)} איבד ${formatMen(lost)} חיילים (נשארו ${formatMen(total)}): הוא הותקף או נפגע ממחלה.`, where, false);
      else add('battle', `קרב ליד ${provinceLabel(state, where)}: איבדת ${formatMen(lost)} חיילים (נשארו ${formatMen(total)}).${tail}`, where, took || stillOut);
    }
    if (a.sieging === true && !old.sieging) {
      add('siege', `הצבא שלך התחיל מצור על ${provinceLabel(state, a.targetProvinceId)}: היא תיפול בעוד ${a.daysLeft} ימים אם לא יגיעו מגינים.`, a.targetProvinceId, true);
    }
  }
  for (const a of Object.values(state.armies ?? {})) {
    if (!a.sieging || a.stateId === me || state.provinces[a.targetProvinceId]?.owner !== me) continue;
    if (before.besiegers[a.targetProvinceId]) continue;
    add('besieged', `${stateName(state, a.stateId)} צרים על ${provinceLabel(state, a.targetProvinceId)}! היא תיפול בעוד ${a.daysLeft} ימים אם לא תשלח צבא.`, a.targetProvinceId, false);
  }
  const st = state.states[me];
  if (before.rulerId && st.rulerId !== before.rulerId) {
    const heir = state.characters[st.rulerId];
    const gap = (st.leaderless ?? 0) > 0 ? ` לא היה יורש מהמשפחה, ולכן המדינה בלי מנהיג מוכר ${st.leaderless} ימים (אף אחד לא יכרות איתך ברית בזמן הזה).` : '';
    add('ruler', `השליט שלך מת. השליט החדש: ${nameHe(heir?.name ?? '')}.${gap}`, st.capital ?? undefined, false);
  }
  return notes;
}
