// The command layer: every order in the game - from the player's screen or from a bot - is a plain
// object {type, stateId, ...} that goes through applyCommand. One path for everybody, so a bot can
// never do anything the player cannot.
//
//   raiseArmy       {unitType, count}
//   attack          {armyId, targetProvinceId, units?}   units: send only this part ({type: count})
//   move            {armyId, targetProvinceId, route?, units?}  march inside your own land (route: further provinces)
//   mergeArmies     {armyId, fromArmyId}                 join two idle armies standing on the same province
//   appointGeneral  {armyId, charId}                     charId null removes the general
//   proposeAlliance {to}
//   respondAlliance {from, accept}                       the player's answer to a bot's offer
//   breakAlliance   {to}
//   declareWar      {to}                                 attacks become legal a few days later
//   offerPeace      {to}                                 white peace; a bot answers at once, the player with respondPeace
//   respondPeace    {from, accept}
//   claimTitle      {titleId}
//   callToArms      {targetProvinceId}                   tell allies which province you are going for
import { raiseArmy, appointGeneral, ordersAttack, ordersMove, splitArmy, mergeArmies } from './military.js';
import {
  proposeAlliance, breakAlliance, areAllied, canAttack, trust, ALLIANCE_TRUST_THRESHOLD,
  declareWar, makePeace, atWar,
} from './diplomacy.js';
import { claimTitle, getTitle } from './titles.js';
import { wouldAcceptAlliance, wouldAcceptPeace, OFFER_EXPIRY_DAYS } from './botDiplomacy.js';

export const NEWS_CAP = 200; // oldest diplomacy news lines are dropped beyond this

const isObj = v => !!v && typeof v === 'object' && !Array.isArray(v);
const unitTotal = u => Object.values(u || {}).reduce((s, n) => s + n, 0);
const keyOf = (a, b) => [a, b].sort().join('|');
const nameOf = (state, id) => state.states[id]?.name ?? id;

/** The shared, JSON-serialisable notebook of diplomacy and coordination. */
function notebook(state) {
  const c = state.coordination = isObj(state.coordination) ? state.coordination : {};
  c.calls = isObj(c.calls) ? c.calls : {};                   // stateId -> {provinceId, stateId, day}
  c.lastProposal = isObj(c.lastProposal) ? c.lastProposal : {}; // stateId -> day of its last offer
  c.allianceSince = isObj(c.allianceSince) ? c.allianceSince : {}; // "a|b" -> day
  c.lastPeaceOffer = isObj(c.lastPeaceOffer) ? c.lastPeaceOffer : {}; // stateId -> day of its last peace offer
  c.pending = Array.isArray(c.pending) ? c.pending : [];       // offers waiting for the player: {kind, from, to, day}
  return c;
}

/** Offers the player did not answer within OFFER_EXPIRY_DAYS are withdrawn (the bot is then free to ask somebody else). */
export function expireOffers(state) {
  const pending = state.coordination?.pending;
  if (!pending?.length) return;
  state.coordination.pending = pending.filter(p => state.day - p.day < OFFER_EXPIRY_DAYS);
}

/** Put an offer on the player's desk. False if the same one is already waiting. */
function queueOffer(state, kind, from, to) {
  expireOffers(state);
  const book = notebook(state);
  if (book.pending.some(p => p.kind === kind && p.from === from && p.to === to)) return false;
  book.pending.push({ kind, from, to, day: state.day });
  return true;
}

/** Is the offer on the desk (and not expired)? */
function hasOffer(state, kind, from, to) {
  expireOffers(state);
  return notebook(state).pending.some(p => p.kind === kind && p.from === from && p.to === to);
}

/** Take an offer off the desk. True if it was there (and not expired). */
function takeOffer(state, kind, from, to) {
  expireOffers(state);
  const book = notebook(state);
  const i = book.pending.findIndex(p => p.kind === kind && p.from === from && p.to === to);
  if (i < 0) return false;
  book.pending.splice(i, 1);
  return true;
}

function signPeace(state, a, b) {
  if (!makePeace(state, a, b)) return false;
  news(state, 'peace', a, `שלום: ${nameOf(state, a)} ו־${nameOf(state, b)} הפסיקו להילחם.`, { otherId: b });
  return true;
}

function news(state, kind, stateId, textHe, extra = {}) {
  state.news = Array.isArray(state.news) ? state.news : [];
  state.news.push({ day: state.day, kind, stateId, textHe, ...extra });
  if (state.news.length > NEWS_CAP) state.news.splice(0, state.news.length - NEWS_CAP);
}

function count(state, type) {
  const s = state.stats = isObj(state.stats) ? state.stats : {};
  s[type] = (s[type] || 0) + 1;
}

function ownArmy(state, cmd) {
  const army = typeof cmd.armyId === 'string' ? state.armies?.[cmd.armyId] : null;
  return army && army.stateId === cmd.stateId ? army : null;
}

/** Order the whole army, or split `units` off and order only that part. Leaves nothing changed on failure. */
function orderArmy(state, army, units, order) {
  if (army.targetProvinceId || unitTotal(army.units) === 0) return false;
  if (units === undefined || units === null) return order(army.id);
  if (!isObj(units)) return false;
  let part = 0;
  for (const [t, n] of Object.entries(units)) {
    if (!Number.isInteger(n) || n < 0 || n > (army.units[t] || 0)) return false;
    part += n;
  }
  if (part < 1) return false;
  if (part === unitTotal(army.units)) return order(army.id);
  const id = splitArmy(state, army.id, units);
  if (!id) return false;
  if (order(id)) return true;
  for (const [t, n] of Object.entries(state.armies[id].units)) army.units[t] = (army.units[t] || 0) + n; // undo the split
  delete state.armies[id];
  state.nextArmyNum -= 1;
  return false;
}

function formAlliance(state, from, to) {
  if (!proposeAlliance(state, from, to)) return false;
  notebook(state).allianceSince[keyOf(from, to)] = state.day;
  news(state, 'alliance', from, `ברית חדשה: ${nameOf(state, from)} יחד עם ${nameOf(state, to)}.`, { otherId: to });
  return true;
}

function run(state, cmd, st) {
  const me = cmd.stateId;
  switch (cmd.type) {
    case 'raiseArmy':
      return typeof cmd.unitType === 'string' && raiseArmy(state, me, cmd.unitType, cmd.count);
    case 'attack': {
      const army = ownArmy(state, cmd);
      if (!army || typeof cmd.targetProvinceId !== 'string') return false;
      return orderArmy(state, army, cmd.units, id => ordersAttack(state, id, cmd.targetProvinceId));
    }
    case 'move': {
      const army = ownArmy(state, cmd);
      if (!army || typeof cmd.targetProvinceId !== 'string') return false;
      if (cmd.route !== undefined && !Array.isArray(cmd.route)) return false;
      return orderArmy(state, army, cmd.units, id => ordersMove(state, id, cmd.targetProvinceId, cmd.route ?? []));
    }
    case 'mergeArmies': {
      const army = ownArmy(state, cmd);
      const from = ownArmy(state, { stateId: me, armyId: cmd.fromArmyId });
      return !!army && !!from && mergeArmies(state, army.id, from.id);
    }
    case 'appointGeneral': {
      const army = ownArmy(state, cmd);
      if (!army) return false;
      const charId = cmd.charId ?? null;
      if ((army.generalId ?? null) === charId) return false;
      if (charId !== null) {
        const c = state.characters?.[charId];
        if (!c || c.alive === false || c.stateId !== me) return false;
      }
      appointGeneral(state, army.id, charId);
      return true;
    }
    case 'proposeAlliance': {
      const to = cmd.to;
      const other = typeof to === 'string' ? state.states[to] : null;
      if (!other || other.eliminated || other.pseudo || to === me || areAllied(state, me, to)) return false;
      // The 30-day pause between offers starts only when an offer really went out (queued or signed);
      // a refused command changes nothing at all.
      let sent;
      if (to === state.options?.playerStateId) { // a human decides for himself: leave the offer on his desk
        sent = !atWar(state, me, to) && trust(state, to, me) >= ALLIANCE_TRUST_THRESHOLD && queueOffer(state, 'alliance', me, to);
      } else sent = wouldAcceptAlliance(state, to, me) && formAlliance(state, me, to);
      if (sent) notebook(state).lastProposal[me] = state.day;
      return sent;
    }
    case 'respondAlliance': {
      if (typeof cmd.from !== 'string' || !hasOffer(state, 'alliance', cmd.from, me)) return false;
      // sign first, then clear the desk: a signature that fails leaves the offer where it was
      if (cmd.accept === true && !formAlliance(state, cmd.from, me)) return false;
      takeOffer(state, 'alliance', cmd.from, me);
      return true;
    }
    case 'declareWar': {
      if (typeof cmd.to !== 'string' || !declareWar(state, me, cmd.to)) return false;
      news(state, 'war', me, `מלחמה! ${nameOf(state, me)} נגד ${nameOf(state, cmd.to)}.`, { otherId: cmd.to });
      return true;
    }
    case 'offerPeace': {
      const to = cmd.to;
      if (typeof to !== 'string' || !atWar(state, me, to)) return false;
      const sent = to === state.options?.playerStateId ? queueOffer(state, 'peace', me, to)
        : wouldAcceptPeace(state, to, me) && signPeace(state, me, to);
      if (sent) notebook(state).lastPeaceOffer[me] = state.day;
      return sent;
    }
    case 'respondPeace': {
      if (typeof cmd.from !== 'string' || !hasOffer(state, 'peace', cmd.from, me)) return false;
      if (cmd.accept === true && !signPeace(state, cmd.from, me)) return false; // (signing withdraws the offer itself)
      takeOffer(state, 'peace', cmd.from, me);
      return true;
    }
    case 'breakAlliance': {
      if (typeof cmd.to !== 'string' || !areAllied(state, me, cmd.to)) return false;
      breakAlliance(state, me, cmd.to);
      delete notebook(state).allianceSince[keyOf(me, cmd.to)];
      news(state, 'betrayal', me, `בגידה! הברית בין ${nameOf(state, me)} לבין ${nameOf(state, cmd.to)} בוטלה ביוזמת ${nameOf(state, me)}.`, { otherId: cmd.to });
      return true;
    }
    case 'claimTitle': {
      if (typeof cmd.titleId !== 'string' || !claimTitle(state, me, cmd.titleId)) return false;
      news(state, 'title', me, `תואר חדש: ${nameOf(state, me)} - ${getTitle(cmd.titleId)?.nameHe ?? cmd.titleId}.`, { titleId: cmd.titleId });
      return true;
    }
    case 'callToArms': {
      const target = typeof cmd.targetProvinceId === 'string' ? state.provinces[cmd.targetProvinceId] : null;
      if (!target || target.owner === me) return false;
      if (target.owner && !canAttack(state, me, target.owner)) return false;
      const book = notebook(state);
      const old = book.calls[me];
      if (old && old.provinceId === target.id && old.day === state.day) return false;
      book.calls[me] = { provinceId: target.id, stateId: target.owner ?? null, day: state.day };
      return true;
    }
    default:
      return false;
  }
}

/**
 * Carry out one command. Returns true if it took effect, false if it was refused (the state is then
 * unchanged). Never throws on a bad command.
 */
export function applyCommand(state, command) {
  if (!isObj(state) || !isObj(command) || typeof command.type !== 'string' || typeof command.stateId !== 'string') return false;
  if (!Object.hasOwn(state.states ?? {}, command.stateId)) return false;
  const st = state.states[command.stateId];
  if (!isObj(st) || st.eliminated || st.pseudo) return false;
  const ok = run(state, command, st) === true;
  if (ok) count(state, command.type);
  return ok;
}
