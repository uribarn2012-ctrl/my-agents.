// View models: everything the panels show, worked out from the game state as plain data and Hebrew
// text. No DOM here, so all of it is tested in Node. Nothing in this file changes the game: the
// `command` objects it returns are handed to applyCommand by the game loop.
//
// The rule for every action: it comes back as {id, labelHe, enabled, reasonHe, command}. When it is
// not possible NOW, `reasonHe` says why in one short sentence.
import unitData from '../../data/units.json' with { type: 'json' };
import startData from '../../data/start_52bc.json' with { type: 'json' };
import {
  BASE_PROVINCE_INCOME, DEV_INCOME, PORT_INCOME, CAP_BASE, CAP_PER_PROVINCE, FREE_UPKEEP_PER_PROVINCE,
  armyCap, totalUnits, incomeMultiplier,
} from '../sim/economy.js';
import { traitMod, getTrait } from '../sim/traits.js';
import { TITLES, REGIONS, meetsRequirements, titleMod } from '../sim/titles.js';
import {
  areAllied, atWar, truceUntil, inGrace, isTraitor, trust, canAttack, canDeclareWar,
  GRACE_DAYS, WAR_DELAY_DAYS, TRUCE_DAYS, TRAITOR_DAYS, TRAITOR_TRUST_PENALTY, ALLIANCE_TRUST_THRESHOLD,
} from '../sim/diplomacy.js';
import {
  expectedStrength, militiaOf, militiaMax, siegeDays, MARCH_BASE_DAYS, MARCH_TERRAIN_DAYS, DEFENDER_BONUS,
  WINNER_LOSS_FRACTION, LOSER_LOSS_FRACTION, BATTLE_VARIANCE,
} from '../sim/military.js';
import { currentYear, lifespanOf, LEADERLESS_DAYS } from '../sim/characters.js';
import {
  wouldAcceptAlliance, wouldAcceptPeace, alliesOf, activeCall, leaderOf, provinceCounts,
  MAX_ALLIES, MIN_PARTNER_RATIO, HEGEMON_SHARE, PEACE_MIN_WAR_DAYS, OFFER_EXPIRY_DAYS,
} from '../sim/botDiplomacy.js';
import { provinceLabel, getEvent } from '../sim/events.js';
import { nameHe } from './names.js';
import { MEN_PER_UNIT, formatMen, formatMenShort, formatStrength, scaleTextHe, describeArmy, unitLabel } from './format.js';

export { MEN_PER_UNIT, formatMen, formatMenShort, formatStrength, scaleTextHe, describeArmy, unitLabel };

const DAYS_PER_YEAR = 365;
const unitById = Object.fromEntries(unitData.map(u => [u.id, u]));
const dynastyById = Object.fromEntries((startData.dynasties ?? []).map(d => [d.id, d.name]));
const unitTotal = u => Object.values(u || {}).reduce((s, n) => s + n, 0);
const keyOf = (a, b) => [a, b].sort().join('|');
const live = st => !!st && !st.eliminated && !st.pseudo;
const pct = x => Math.round(Math.abs(x) * 100);
const ltr = text => `⁦${text}⁩`; // keeps "+15%" in that order inside Hebrew text
export const signPct = x => ltr(`${x >= 0 ? '+' : '−'}${pct(x)}%`);
const PORT_TERRAIN = new Set(['coast', 'island']);

export const TERRAIN_HE = { plains: 'מישור', coast: 'חוף', hills: 'גבעות', mountains: 'הרים', island: 'אי', desert: 'מדבר', forest: 'יער' };
const REGION_HE = { italia: 'איטליה', sicilia: 'סיציליה', gallia: 'גאליה', hispania: 'היספניה', britannia: 'בריטניה', aegyptus: 'מצרים', graecia: 'יוון', anatolia: 'אנטוליה', syria: 'סוריה', africa: 'אפריקה' };
const EVENT_KIND_HE = { plague: 'מגפה', revolt: 'מרד', invasion: 'פשיטה', battle: 'קרב' };

/** The three game lengths of the start screen. A clocked game ends when the time is up: most land wins. */
export const LENGTHS = {
  medium: { labelHe: 'בינוני', noteHe: '45 דקות', minutes: 45 },
  long: { labelHe: 'ארוך', noteHe: 'שעתיים', minutes: 120 },
  endless: { labelHe: 'מתמשך', noteHe: 'בלי שעון, נשמר', minutes: 0 },
};
export const DIFFICULTY_HE = { easy: 'קל', normal: 'רגיל', hard: 'קשה' };

// ---------------------------------------------------------------- dates and numbers

export function yearHe(day) {
  const y = -52 + Math.floor(day / DAYS_PER_YEAR);
  return y < 0 ? `${-y} לפנה״ס` : `${y + 1} לספירה`;
}
/** "יום 14, שנת 52 לפנה״ס" */
export function dateHe(day) {
  return `יום ${day % DAYS_PER_YEAR + 1}, שנת ${yearHe(day)}`;
}
export const gold = n => String(Math.floor(n + 1e-9));
export const num1 = n => (Math.round(n * 10) / 10).toFixed(1).replace(/\.0$/, '');
export const signed1 = n => ltr(`${n >= 0 ? '+' : '−'}${num1(Math.abs(n))}`);

/**
 * Milliseconds left on the clock of a timed game, or null when there is no clock.
 * @param {{length:string, playedMs:number, freePlay?:boolean}} session the UI side of the game (see savefile.js)
 */
export function timeLeftMs(session) {
  const len = LENGTHS[session?.length];
  if (!len || !len.minutes || session.freePlay) return null;
  return Math.max(0, len.minutes * 60000 - (session.playedMs ?? 0));
}
export function clockHe(ms) {
  const s = Math.ceil(ms / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;
}

// ---------------------------------------------------------------- the world

const stateName = (state, id) => state.states[id]?.name ?? id ?? 'אף אחד';
const ownedBy = (state, id) => Object.values(state.provinces).filter(p => p.owner === id);

/** Share of the world's land a state holds, against the share needed to win. */
export function worldShare(state, id) {
  let total = 0, owned = 0;
  for (const p of Object.values(state.provinces)) {
    if (p.terrain === 'sea') continue;
    total += 1;
    if (p.owner === id) owned += 1;
  }
  const target = state.options?.winPercent ?? 40;
  return { owned, total, percent: total ? owned * 100 / total : 0, target, need: Math.ceil(target * total / 100) };
}

/** Days left of the opening peace (0 when it is over). */
export function graceLeft(state) {
  return Math.max(0, (state.options?.graceDays ?? GRACE_DAYS) - state.day);
}

/** The real state with the most land (ties: first id). Decides a timed game when the clock runs out. */
export function leaderByLand(state) {
  return leaderOf(state);
}

/** How `other` stands with `me`. */
export function relationOf(state, me, other) {
  const st = state.states[other];
  if (other === me) return { kind: 'self', labelHe: 'המדינה שלך' };
  if (!st || st.eliminated) return { kind: 'dead', labelHe: 'נכחדה' };
  if (st.pseudo) return { kind: 'war', labelHe: 'אויב: אפשר לתקוף תמיד' };
  if (areAllied(state, me, other)) return { kind: 'ally', labelHe: 'בעל ברית' };
  if (atWar(state, me, other)) {
    const wait = (state.wars[keyOf(me, other)].ready ?? 0) - state.day;
    return { kind: 'war', labelHe: wait > 0 ? `מלחמה (התקפות בעוד ${wait} ימים)` : 'מלחמה', wait: Math.max(0, wait) };
  }
  const until = truceUntil(state, me, other);
  if (until) return { kind: 'truce', labelHe: `הפסקת אש (עוד ${until - state.day} ימים)`, until };
  return { kind: 'neutral', labelHe: 'שלום' };
}

/** Why `me` may not attack land of `owner` right now ('' = it may). The same order of checks as the simulation. */
export function attackBlockHe(state, me, owner) {
  const st = state.states[owner];
  if (!st) return '';
  if (areAllied(state, me, owner)) return 'אי אפשר לתקוף בעל ברית. קודם צריך לבטל את הברית (ומי שמבטל מסומן כבוגד).';
  if (st.pseudo) return '';
  if (inGrace(state)) return `אי אפשר לתקוף: תקופת השקט נמשכת עוד ${graceLeft(state)} ימים.`;
  const until = truceUntil(state, me, owner);
  if (until) return `יש הפסקת אש עד ${dateHe(until)} (עוד ${until - state.day} ימים).`;
  if (state.options?.warDeclaration === false) return '';
  const war = state.wars?.[keyOf(me, owner)];
  if (!war) return 'צריך להכריז מלחמה קודם (הכפתור כאן למטה, או בלשונית דיפלומטיה).';
  if (state.day < war.ready) return `המלחמה הוכרזה. אפשר לתקוף בעוד ${war.ready - state.day} ימים.`;
  return '';
}

// ---------------------------------------------------------------- income

/**
 * Why the treasury grows by what it grows: one line per cause, adding up exactly to computeIncome.
 * @returns {{net:number, lines:Array<{labelHe:string, value:number, noteHe?:string}>}}
 */
export function incomeBreakdown(state, id) {
  const st = state.states[id];
  const provs = ownedBy(state, id);
  const lines = [];
  let base = 0, dev = 0, ports = 0, portCount = 0, gross = 0;
  for (const p of provs) {
    const d = p.development ?? 1;
    base += BASE_PROVINCE_INCOME; dev += DEV_INCOME * (d - 1);
    gross += BASE_PROVINCE_INCOME + DEV_INCOME * (d - 1);
    if (p.port ?? PORT_TERRAIN.has(p.terrain)) { ports += PORT_INCOME; portCount += 1; gross += PORT_INCOME; }
  }
  lines.push({ labelHe: `${provs.length} מחוזות`, value: base, noteHe: `${BASE_PROVINCE_INCOME} זהב ליום מכל מחוז` });
  if (dev) lines.push({ labelHe: 'מחוזות מפותחים', value: dev, noteHe: `${DEV_INCOME} לכל רמת פיתוח מעל 1` });
  if (portCount) lines.push({ labelHe: `${portCount} נמלים`, value: ports, noteHe: `מחוז חוף או אי מוסיף ${PORT_INCOME}` });

  const ruler = state.characters[st.rulerId];
  const rulerMod = traitMod(ruler, 'income'), titleBonus = titleMod(state, id, 'income');
  for (const tid of ruler?.traits ?? []) {
    const t = getTrait(tid);
    const m = t?.mods?.income;
    if (m) lines.push({ labelHe: `השליט ${t.nameHe}`, value: gross * m, noteHe: `תכונת אופי: ${signPct(m)} להכנסה` });
  }
  for (const tid of st.titles ?? []) {
    const t = TITLES.find(x => x.id === tid);
    if (t?.grants?.income && meetsRequirements(state, id, t)) lines.push({ labelHe: `התואר ${t.nameHe}`, value: gross * t.grants.income, noteHe: `${signPct(t.grants.income)} להכנסה` });
  }
  gross *= 1 + rulerMod + titleBonus;
  let running = gross;
  for (const mod of st.modifiers ?? []) {
    if (state.day > mod.until) continue;
    const ev = getEvent(mod.eventId);
    const what = EVENT_KIND_HE[ev?.kind] ?? (mod.type === 'unrest' ? 'אי־שקט' : mod.mult >= 1 ? 'אירוע טוב' : 'אירוע רע');
    lines.push({
      labelHe: `אירוע: ${what}${mod.type === 'unrest' && EVENT_KIND_HE[ev?.kind] ? ' (אי־שקט)' : ''}`,
      value: running * (mod.mult - 1), noteHe: `${signPct(mod.mult - 1)} להכנסה, עוד ${mod.until - state.day + 1} ימים`,
    });
    running *= mod.mult;
  }
  gross *= incomeMultiplier(state, id);
  let upkeepRaw = 0;
  for (const [type, n] of Object.entries(st.units || {})) upkeepRaw += (unitById[type]?.upkeep ?? 0) * n;
  const free = FREE_UPKEEP_PER_PROVINCE * provs.length;
  const upkeep = Math.max(0, upkeepRaw - free);
  if (upkeepRaw > 0) {
    lines.push({ labelHe: `אחזקת ${formatMen(totalUnits(st))} חיילים`, value: -upkeepRaw, noteHe: 'כל חייל עולה מעט זהב כל יום' });
    lines.push({ labelHe: 'אחזקה שהמחוזות מממנים', value: Math.min(upkeepRaw, free), noteHe: `${FREE_UPKEEP_PER_PROVINCE} חינם לכל מחוז` });
  }
  return { net: gross - upkeep, lines, provinces: provs.length };
}

// ---------------------------------------------------------------- rulers

function heirOf(state, char) {
  const alive = c => c && c.alive !== false;
  const eldest = list => list.slice().sort((a, b) => a.birthYear - b.birthYear || (a.id < b.id ? -1 : 1))[0];
  if (!char) return null;
  const kids = (char.childrenIds ?? []).map(i => state.characters[i]).filter(alive);
  if (kids.length) return eldest(kids);
  if (char.parentId) {
    const sibs = Object.values(state.characters).filter(c => c.id !== char.id && c.parentId === char.parentId && alive(c));
    if (sibs.length) return eldest(sibs);
  }
  return null;
}

/** What a trait does, in words and numbers. `active` false = the game does not use this number yet. */
export function traitEffects(trait) {
  const out = [];
  for (const [k, v] of Object.entries(trait?.mods ?? {})) {
    if (k === 'income') out.push({ textHe: `הכנסת המדינה ${signPct(v)}`, active: true, good: v > 0 });
    else if (k === 'armyStrength') out.push({ textHe: `כוח הצבא שהוא מפקד עליו ${signPct(v)}`, active: true, good: v > 0 });
    else if (k === 'lifespan') out.push({ textHe: `תוחלת חיים ${v >= 0 ? '+' : '−'}${Math.abs(v)} שנים`, active: true, good: v > 0 });
    else if (k === 'unrest') out.push({ textHe: `אי־שקט ${signPct(v)} (אופי בלבד: עדיין לא משפיע במשחק)`, active: false, good: v < 0 });
    else if (k === 'diplomacy') out.push({ textHe: `דיפלומטיה ${signPct(v)} (אופי בלבד: עדיין לא משפיע במשחק)`, active: false, good: v > 0 });
  }
  return out;
}

export function characterView(state, charId) {
  const c = state.characters?.[charId];
  if (!c) return null;
  return {
    charId, nameHe: nameHe(c.name), nameLatin: c.name, age: currentYear(state) - c.birthYear,
    dynastyHe: c.dynasty ? nameHe(dynastyById[c.dynasty] ?? '') : '', lifespan: lifespanOf(c),
    armyBonus: traitMod(c, 'armyStrength'),
    traits: (c.traits ?? []).map(id => getTrait(id)).filter(Boolean).map(t => ({ id: t.id, nameHe: t.nameHe, descHe: t.descHe, effects: traitEffects(t) })),
  };
}

/** The ruler of a state: who he is, what his traits do, who comes after him. */
export function rulerView(state, id) {
  const st = state.states[id];
  const c = state.characters?.[st?.rulerId];
  const v = characterView(state, st?.rulerId);
  if (!v) return null;
  const heir = heirOf(state, c);
  v.heirHe = heir
    ? `היורש: ${nameHe(heir.name)} (בן ${currentYear(state) - heir.birthYear}).`
    : `אין יורש מהמשפחה. כשהשליט ימות יעלה שליט חדש, והמדינה תהיה ${LEADERLESS_DAYS} ימים בלי מנהיג מוכר: אף מדינה לא תכרות איתה ברית בזמן הזה.`;
  v.ageHe = v.age >= v.lifespan ? `בן ${v.age}: כבר עבר את תוחלת החיים שלו (${v.lifespan}), הוא עלול למות בכל שנה.`
    : `בן ${v.age}. תוחלת החיים שלו ${v.lifespan}: ככל שיתקרב אליה, הסיכון שימות גדל.`;
  v.leaderless = st.leaderless ?? 0;
  v.incomeMod = traitMod(c, 'income');
  return v;
}

// ---------------------------------------------------------------- start screen

export function neighboursOf(state, id) {
  const set = new Set();
  for (const p of Object.values(state.provinces)) {
    if (p.owner !== id) continue;
    for (const n of p.landNeighbours ?? []) { const o = state.provinces[n]?.owner; if (o && o !== id) set.add(o); }
  }
  return [...set].sort();
}

/** One card about a state for the start screen, with a one-line hint about how hard it is to play. */
export function stateSummary(state, id, counts = provinceCounts(state)) {
  const st = state.states[id];
  const provinces = counts[id] || 0;
  const neighbours = neighboursOf(state, id).map(n => ({ id: n, nameHe: stateName(state, n), provinces: counts[n] || 0 }))
    .sort((a, b) => b.provinces - a.provinces);
  let hintHe;
  if (!neighbours.length) {
    hintHe = 'אין לה שכנים ביבשה (אי או חוף מבודד). במשחק הזה צבאות עדיין לא חוצים ים, אז אי אפשר להתרחב ממנה. לא מומלץ.';
  } else {
    hintHe = provinces >= 40 ? 'ענקית: קל מאוד. אבל כולם חוששים ממך ולא ירצו ברית.'
      : provinces >= 12 ? 'גדולה: התחלה נוחה.'
        : provinces >= 5 ? 'בינונית: אתגר הוגן.'
          : provinces >= 2 ? 'קטנה: קשה. כדאי למצוא בעלי ברית מהר.'
            : 'מחוז אחד בלבד: קשה מאוד.';
    const big = neighbours[0];
    if (neighbours.some(n => n.id === 'rome')) hintHe += ' גובלת ברומא, הענק של המפה.';
    else if (big.provinces >= provinces * 2) hintHe += ` השכן הגדול: ${big.nameHe} (${big.provinces} מחוזות).`;
    else hintHe += ' אין לה שכן גדול ממנה בהרבה.';
  }
  return {
    id, nameHe: st.name, color: st.color, provinces, soldiers: totalUnits(st), capitalHe: st.capital ? provinceLabel(state, st.capital) : '',
    ruler: rulerView(state, id), neighbours, hintHe, income: incomeBreakdown(state, id).net,
  };
}

// ---------------------------------------------------------------- armies

const marchDays = prov => MARCH_BASE_DAYS + (MARCH_TERRAIN_DAYS[prov?.terrain] ?? 0);
const armyNum = id => String(id).replace(/^army_/, '');

export function unitsList(units) {
  return describeArmy(null, { units }).entries;
}

export function armyView(state, armyId) {
  const a = state.armies?.[armyId];
  if (!a) return null;
  const general = a.generalId ? characterView(state, a.generalId) : null;
  const target = a.targetProvinceId;
  let status = 'idle', statusHe = `עומד ב${provinceLabel(state, a.provinceId)} ומחכה לפקודה.`;
  if (target && a.sieging) { status = 'siege'; statusHe = `צר על ${provinceLabel(state, target)}: היא תיפול בעוד ${a.daysLeft} ימים.`; }
  else if (target) {
    status = 'march';
    const own = state.provinces[target]?.owner === a.stateId;
    statusHe = `${own ? 'צועד אל' : 'יוצא לתקוף את'} ${provinceLabel(state, target)}: יגיע בעוד ${a.daysLeft} ימים.`;
    if (a.route?.length) statusHe += ` משם ימשיך עד ${provinceLabel(state, a.route.at(-1))}.`;
  }
  return {
    id: a.id, nameHe: `צבא ${armyNum(a.id)}`, stateId: a.stateId, provinceId: a.provinceId, provinceHe: provinceLabel(state, a.provinceId),
    units: describeArmy(state, a).entries, compositionHe: describeArmy(state, a).compositionHe, menHe: describeArmy(state, a).menHe,
    raw: { ...a.units }, total: unitTotal(a.units), general, status, statusHe, targetId: target ?? null, daysLeft: a.daysLeft ?? 0,
  };
}

export function armiesOf(state, id) {
  return Object.keys(state.armies ?? {}).filter(k => state.armies[k].stateId === id)
    .sort((a, b) => Number(armyNum(a)) - Number(armyNum(b))).map(k => armyView(state, k));
}

/** A road for the army to an own province, walking only through own land: the provinces to pass, in order. [] = already there, null = no road. */
export function movePath(state, armyId, targetId) {
  const a = state.armies?.[armyId];
  if (!a || !state.provinces[targetId]) return null;
  if (a.provinceId === targetId) return [];
  const prev = { [a.provinceId]: null };
  const queue = [a.provinceId];
  for (let i = 0; i < queue.length; i++) {
    const id = queue[i];
    if (id === targetId) break;
    for (const n of state.provinces[id].landNeighbours ?? []) {
      if (n in prev || state.provinces[n]?.owner !== a.stateId) continue;
      prev[n] = id; queue.push(n);
    }
  }
  if (!(targetId in prev)) return null;
  const path = [];
  for (let id = targetId; id !== a.provinceId; id = prev[id]) path.unshift(id);
  return path;
}

/** What the chosen army can do with each province next to it: for colouring the map. */
export function armyTargets(state, me, armyId) {
  const a = state.armies?.[armyId];
  const out = {};
  if (!a || a.stateId !== me || a.targetProvinceId) return out;
  for (const n of state.provinces[a.provinceId]?.landNeighbours ?? []) {
    const owner = state.provinces[n]?.owner;
    out[n] = owner === me ? 'move' : attackBlockHe(state, me, owner) ? 'blocked' : 'attack';
  }
  return out;
}

function loseFraction(units, fraction) { // the same rounding as the simulation's battles
  for (const type of Object.keys(units).sort()) {
    const n = units[type];
    if (n <= 0) continue;
    units[type] = n - Math.min(n, Math.max(fraction > 0 ? 1 : 0, Math.round(n * fraction)));
  }
}

/**
 * What to expect if the army (or the part `units` of it) attacks the province now: each fight in the
 * order the simulation fights them, with average luck. The real battle swings each side by up to 5%.
 */
export function attackPreview(state, armyId, provinceId, units = null) {
  const a = state.armies?.[armyId], prov = state.provinces[provinceId];
  if (!a || !prov) return null;
  const whole = !units || unitTotal(units) >= unitTotal(a.units);
  const mine = { units: { ...(whole ? a.units : units) }, stateId: a.stateId, generalId: whole ? a.generalId : null };
  const sent = unitTotal(mine.units);
  const terrain = prov.terrain;
  const foes = Object.keys(state.armies ?? {}).sort().map(id => state.armies[id])
    .filter(d => d.provinceId === provinceId && d.stateId !== a.stateId && unitTotal(d.units) > 0 && (canAttack(state, a.stateId, d.stateId) || d.stateId === prov.owner))
    .map(d => ({ labelHe: `צבא של ${stateName(state, d.stateId)} (${formatMen(unitTotal(d.units))} חיילים)`, army: d }));
  const militia = militiaOf(state, prov);
  if (militia > 0) foes.push({ labelHe: `מיליציה מקומית (${formatMen(militia)} לוחמים)`, army: { units: { infantry: militia }, stateId: prov.owner, generalId: null } });
  const steps = [];
  let win = true, margin = Infinity;
  const attack = expectedStrength(state, mine, foes[0]?.army ?? null, terrain, false);
  for (const f of foes) {
    const sa = expectedStrength(state, mine, f.army, terrain, false);
    const sb = expectedStrength(state, f.army, mine, terrain, true);
    const won = sa > sb;
    margin = Math.min(margin, sb > 0 ? sa / sb : Infinity);
    steps.push({ labelHe: f.labelHe, attack: sa, defence: sb, win: won });
    const [w, l] = won ? [sa, sb] : [sb, sa];
    const ratio = w > 0 ? Math.min(1, l / w) : 1;
    loseFraction(mine.units, won ? WINNER_LOSS_FRACTION * ratio * ratio : LOSER_LOSS_FRACTION);
    if (!won) { win = false; break; }
  }
  const survivors = unitTotal(mine.units);
  const swing = BATTLE_VARIANCE * 2;
  let level, verdictHe;
  if (!foes.length) { level = 'good'; verdictHe = 'אין מגינים: המחוז ייפול אחרי המצור.'; }
  else if (margin >= 1 + swing + 0.12) { level = 'good'; verdictHe = 'ניצחון כמעט בטוח.'; }
  else if (margin >= 1 + swing / 2) { level = 'ok'; verdictHe = 'יתרון קל: כנראה ניצחון, אבל זה צמוד.'; }
  else if (margin >= 1 - swing / 2) { level = 'even'; verdictHe = 'שקול: יכול ליפול לכל צד (המזל שווה עד 5% לכל צד).'; }
  else { level = 'bad'; verdictHe = 'צפוי כישלון: המגינים חזקים יותר.'; }
  const bonus = DEFENDER_BONUS[terrain];
  return {
    attack, sent, steps, win, margin, level, verdictHe, survivors, losses: sent - survivors,
    siegeDays: win ? siegeDays(state, { ...a, units: mine.units }, prov) : 0, marchDays: marchDays(prov),
    terrainHe: TERRAIN_HE[terrain] ?? terrain,
    bonusHe: bonus ? `${TERRAIN_HE[terrain]}: המגינים חזקים פי ${bonus}.` : '',
  };
}

/** What can be hired, what it costs, and why not when not. */
export function recruitOptions(state, me) {
  const st = state.states[me];
  const total = totalUnits(st), cap = armyCap(state, me), room = cap - total;
  const hasLand = Object.values(state.provinces).some(p => p.owner === me);
  const units = unitData.map(u => {
    const max = Math.max(0, Math.min(Math.floor((st.gold + 1e-9) / u.cost), room));
    let reasonHe = '';
    if (!hasLand) reasonHe = 'אין לך מחוז לגייס בו.';
    else if (room < 1) reasonHe = `הגעת לתקרת הצבא (${formatMen(total)} מתוך ${formatMen(cap)}). כל מחוז נוסף מעלה אותה ב־${formatMen(CAP_PER_PROVINCE)}.`;
    else if (st.gold < u.cost) reasonHe = `אין מספיק זהב: חסרים ${Math.ceil(u.cost - st.gold)}.`;
    const strong = Object.entries(u.counters ?? {}).filter(([, m]) => m > 1).map(([t]) => unitById[t]?.nameHe);
    const weak = Object.entries(u.counters ?? {}).filter(([, m]) => m < 1).map(([t]) => unitById[t]?.nameHe);
    const badLand = Object.entries(u.terrain ?? {}).filter(([, m]) => m < 1).map(([t]) => TERRAIN_HE[t]);
    const goodLand = Object.entries(u.terrain ?? {}).filter(([, m]) => m > 1).map(([t]) => TERRAIN_HE[t]);
    const notes = [];
    if (strong.length) notes.push(`חזק נגד ${strong.join(' ו')}`);
    if (weak.length) notes.push(`חלש נגד ${weak.join(' ו')}`);
    if (goodLand.length) notes.push(`טוב ב${goodLand.join(' וב')}`);
    if (badLand.length) notes.push(`חלש ב${badLand.join(' וב')}`);
    if (u.id === 'siege') notes.push(`כל ${formatMen(2)} אנשי מצור מקצרים מצור ביום`);
    return {
      type: u.id, nameHe: u.nameHe, cost: u.cost, upkeep: u.upkeep, strength: u.strength, max, canBuy: max >= 1, reasonHe, notesHe: notes.join(' · '),
      command: n => ({ type: 'raiseArmy', stateId: me, unitType: u.id, count: n }),
    };
  });
  return {
    gold: st.gold, total, cap, room, units, capitalHe: st.capital ? provinceLabel(state, st.capital) : '',
    capHe: `תקרת הצבא: ${formatMen(CAP_BASE)} ועוד ${formatMen(CAP_PER_PROVINCE)} לכל מחוז שבידך.`,
  };
}

/** Who can lead the army. A commander's traits change the strength of the army he leads. */
export function generalOptions(state, me, armyId) {
  const a = state.armies?.[armyId];
  if (!a || a.stateId !== me) return [];
  const leading = {};
  for (const o of Object.values(state.armies)) if (o.generalId && o.id !== armyId) leading[o.generalId] = o.id;
  const out = Object.values(state.characters).filter(c => c.alive !== false && c.stateId === me).map(c => {
    const v = characterView(state, c.id);
    const current = a.generalId === c.id;
    const busy = !!leading[c.id];
    return {
      charId: c.id, nameHe: v.nameHe, bonus: v.armyBonus, current, isRuler: state.states[me].rulerId === c.id,
      labelHe: current ? 'המפקד הנוכחי' : 'מנה למפקד', enabled: !current && !busy,
      reasonHe: current ? '' : busy ? `כבר מפקד על צבא ${armyNum(leading[c.id])}.` : '',
      command: { type: 'appointGeneral', stateId: me, armyId, charId: c.id },
    };
  });
  if (a.generalId) out.push({ charId: null, nameHe: '', bonus: 0, current: false, labelHe: 'הסר את המפקד', enabled: true, reasonHe: '', command: { type: 'appointGeneral', stateId: me, armyId, charId: null } });
  return out;
}

/** Other idle armies of yours on the same province, which this one can absorb. */
export function mergeOptions(state, me, armyId) {
  const a = state.armies?.[armyId];
  if (!a || a.stateId !== me || a.targetProvinceId) return [];
  return Object.values(state.armies).filter(o => o.id !== armyId && o.stateId === me && o.provinceId === a.provinceId && !o.targetProvinceId)
    .map(o => ({ id: 'merge', labelHe: `אחד עם צבא ${armyNum(o.id)} (${formatMen(unitTotal(o.units))} חיילים)`, enabled: true, reasonHe: '', command: { type: 'mergeArmies', stateId: me, armyId, fromArmyId: o.id } }));
}

// ---------------------------------------------------------------- provinces

export function provinceInfo(state, provinceId, me) {
  const p = state.provinces[provinceId];
  if (!p) return null;
  const owner = state.states[p.owner];
  const dev = p.development ?? 1;
  const port = p.port ?? PORT_TERRAIN.has(p.terrain);
  const income = BASE_PROVINCE_INCOME + DEV_INCOME * (dev - 1) + (port ? PORT_INCOME : 0);
  const armies = Object.keys(state.armies ?? {}).sort().map(id => state.armies[id])
    .filter(a => a.provinceId === provinceId)
    .map(a => ({ ...armyView(state, a.id), stateNameHe: stateName(state, a.stateId), mine: a.stateId === me, color: state.states[a.stateId]?.color }));
  const sieges = Object.values(state.armies ?? {}).filter(a => a.targetProvinceId === provinceId && (a.sieging || a.provinceId === provinceId))
    .map(a => ({ stateId: a.stateId, stateNameHe: stateName(state, a.stateId), daysLeft: a.daysLeft, total: unitTotal(a.units), raid: !a.sieging }));
  const incoming = Object.values(state.armies ?? {}).filter(a => a.targetProvinceId === provinceId && !a.sieging && a.provinceId !== provinceId)
    .map(a => ({ stateId: a.stateId, stateNameHe: stateName(state, a.stateId), daysLeft: a.daysLeft, total: unitTotal(a.units), mine: a.stateId === me }));
  const bonus = DEFENDER_BONUS[p.terrain];
  const terrainNotes = [];
  if (bonus) terrainNotes.push(`מגינים חזקים פי ${bonus}`);
  terrainNotes.push(`צעידה לכאן: ${marchDays(p)} ימים`);
  if (port) terrainNotes.push(`נמל: +${PORT_INCOME} זהב ליום`);
  return {
    id: p.id, nameHe: provinceLabel(state, p.id), nameLatin: p.name, ownerId: p.owner, ownerNameHe: owner?.name ?? 'אף אחד', ownerColor: owner?.color ?? '#777',
    mine: p.owner === me, relation: me ? relationOf(state, me, p.owner) : null,
    terrainHe: TERRAIN_HE[p.terrain] ?? p.terrain, terrainNotesHe: terrainNotes.join(' · '), development: dev, income, port,
    isCapital: owner?.capital === p.id, militia: militiaOf(state, p), militiaMax: militiaMax(state, p),
    armies, sieges, incoming, neighbours: (p.landNeighbours ?? []).length,
    isolatedHe: (p.landNeighbours ?? []).length ? '' : 'למחוז הזה אין שכנים ביבשה. צבאות עדיין לא חוצים ים, אז אי אפשר לתקוף אותו או לצאת ממנו.',
  };
}

/**
 * Everything the player can do with a province right now, given the army he has chosen (if any).
 * @returns {Array<{id:string, labelHe:string, enabled:boolean, reasonHe:string, command:object|null, noteHe?:string, danger?:boolean}>}
 */
export function provinceActions(state, me, provinceId, armyId = null) {
  const prov = state.provinces[provinceId];
  const acts = [];
  if (!prov || !live(state.states[me])) return acts;
  const army = armyId ? state.armies?.[armyId] : null;
  const mine = !!army && army.stateId === me;
  const busy = mine && !!army.targetProvinceId;
  const busyHe = 'הצבא הזה כבר בדרך. אפשר לתת לו פקודה חדשה כשיגיע.';
  const hereHe = mine ? provinceLabel(state, army.provinceId) : '';

  if (prov.owner === me) {
    if (mine && army.provinceId !== provinceId) {
      const path = busy ? null : movePath(state, armyId, provinceId);
      let days = 0;
      for (const id of path ?? []) days += marchDays(state.provinces[id]);
      acts.push({
        id: 'move', labelHe: path ? `הזז לכאן את הצבא הנבחר (${days} ימים)` : 'הזז לכאן את הצבא הנבחר',
        enabled: !!path && path.length > 0,
        reasonHe: busy ? busyHe : path ? '' : `אין דרך יבשתית דרך השטח שלך מ${hereHe} לכאן.`,
        command: path?.length ? { type: 'move', stateId: me, armyId, targetProvinceId: path[0], route: path.slice(1) } : null,
      });
    }
    return acts;
  }

  // foreign land
  const owner = prov.owner;
  const block = attackBlockHe(state, me, owner);
  const adjacent = mine && (state.provinces[army.provinceId]?.landNeighbours ?? []).includes(provinceId);
  let reasonHe = '';
  if (!mine) reasonHe = 'בחר קודם צבא שלך: לחץ על הדגל שלו במפה, או בלשונית "צבא".';
  else if (busy) reasonHe = busyHe;
  else if (!adjacent) reasonHe = `הצבא הנבחר עומד ב${hereHe}, שלא גובל במחוז הזה. צבא תוקף רק מחוז שכן ביבשה.`;
  else reasonHe = block;
  acts.push({
    id: 'attack', labelHe: 'תקוף עם הצבא הנבחר', enabled: reasonHe === '', reasonHe,
    command: mine ? { type: 'attack', stateId: me, armyId, targetProvinceId: provinceId } : null,
  });

  if (live(state.states[owner]) && !atWar(state, me, owner)) {
    const war = diplomacyActions(state, me, owner).find(a => a.id === 'declareWar');
    if (war) acts.push(war);
  }
  if (alliesOf(state, me).length) {
    const old = state.coordination?.calls?.[me];
    const same = old && old.provinceId === provinceId && old.day === state.day;
    acts.push({
      id: 'callToArms', labelHe: 'קרא לבעלי הברית לתקוף כאן', enabled: !block && !same,
      reasonHe: same ? 'כבר קראת לבעלי הברית לכאן היום.' : block,
      command: { type: 'callToArms', stateId: me, targetProvinceId: provinceId },
      noteHe: 'בעלי ברית שגובלים באויב ינסו לתקוף יחד איתך בימים הקרובים.',
    });
  }
  return acts;
}

// ---------------------------------------------------------------- diplomacy

/** Declare war, offer peace, propose or break an alliance with one state: what is possible now and why not. */
export function diplomacyActions(state, me, other) {
  const acts = [];
  const st = state.states[other];
  if (other === me || !live(st) || !live(state.states[me])) return acts;
  const name = st.name;
  const allied = areAllied(state, me, other), war = atWar(state, me, other);
  const until = truceUntil(state, me, other);
  const counts = provinceCounts(state);

  if (!war) {
    let reasonHe = '';
    if (inGrace(state)) reasonHe = `אי אפשר להכריז מלחמה: תקופת השקט נמשכת עוד ${graceLeft(state)} ימים.`;
    else if (allied) reasonHe = 'אתם בעלי ברית. כדי להילחם בהם צריך קודם לבטל את הברית.';
    else if (until) reasonHe = `יש הפסקת אש עד ${dateHe(until)} (עוד ${until - state.day} ימים).`;
    else if (!canDeclareWar(state, me, other)) reasonHe = 'אי אפשר להכריז מלחמה על המדינה הזאת עכשיו.';
    acts.push({
      id: 'declareWar', labelHe: `הכרז מלחמה על ${name}`, enabled: reasonHe === '', reasonHe, danger: true,
      command: { type: 'declareWar', stateId: me, to: other },
      noteHe: `ההתקפות מותרות ${WAR_DELAY_DAYS} ימים אחרי ההכרזה. מלחמה נגמרת בשלום, או מעצמה כשצד אחד מאבד שליש מאדמתו.`,
    });
  } else {
    const w = state.wars[keyOf(me, other)];
    const age = state.day - w.since;
    const ok = wouldAcceptPeace(state, other, me, counts);
    let reasonHe = '';
    if (!ok) {
      reasonHe = age < PEACE_MIN_WAR_DAYS
        ? `מוקדם מדי: אף אחד לא מדבר על שלום ב־${PEACE_MIN_WAR_DAYS} הימים הראשונים של מלחמה (עוד ${PEACE_MIN_WAR_DAYS - age} ימים).`
        : 'הם יסרבו: הם מרגישים חזקים ממך. הם יסכימו אם ייחלשו, אם ייכנסו למלחמה נוספת, או אם המלחמה תימשך בלי שיכבשו דבר.';
    }
    acts.push({
      id: 'offerPeace', labelHe: `הצע שלום אל ${name}`, enabled: ok, reasonHe,
      command: { type: 'offerPeace', stateId: me, to: other },
      noteHe: `שלום: כל צד נשאר עם מה שבידו, ויש הפסקת אש של ${TRUCE_DAYS} ימים.`,
    });
  }

  if (!allied) {
    const ok = wouldAcceptAlliance(state, other, me, counts);
    let reasonHe = '';
    if (!ok) {
      const t = trust(state, other, me);
      const mineN = counts[me] || 0, theirs = counts[other] || 0, total = Object.keys(state.provinces).length;
      if (war) reasonHe = 'אתם במלחמה. קודם צריך שלום.';
      else if (t < ALLIANCE_TRUST_THRESHOLD) reasonHe = `הם לא סומכים עליך: האמון שלהם בך ${t}, וצריך לפחות ${ALLIANCE_TRUST_THRESHOLD}.${isTraitor(state, me) ? ' זה כי ביטלת ברית וסומנת כבוגד.' : ''}`;
      else if ((st.leaderless ?? 0) > 0) reasonHe = `אין להם כרגע מנהיג שיחתום (עוד ${st.leaderless} ימים).`;
      else if (alliesOf(state, other).length >= MAX_ALLIES) reasonHe = `כבר יש להם ${MAX_ALLIES} בעלי ברית, וזה המקסימום שלהם.`;
      else if (activeCall(state, other)?.stateId === me) reasonHe = 'הם מתכוננים לתקוף אותך עכשיו.';
      else if (mineN < theirs * MIN_PARTNER_RATIO) reasonHe = `אתה קטן מדי בשבילם: יש לך ${mineN} מחוזות, והם רוצים שותף עם לפחות ${Math.ceil(theirs * MIN_PARTNER_RATIO)}.`;
      else if (leaderOf(state, counts) === me && mineN >= total * HEGEMON_SHARE) reasonHe = 'אתה המדינה הגדולה בעולם, וכולם חוששים ממך: אף אחד לא יכרות איתך ברית.';
      else reasonHe = 'הם לא מעוניינים בברית עכשיו.';
    }
    acts.push({
      id: 'proposeAlliance', labelHe: `הצע ברית אל ${name}`, enabled: ok, reasonHe,
      command: { type: 'proposeAlliance', stateId: me, to: other },
      noteHe: 'בעלי ברית לא תוקפים זה את זה, ואפשר לקרוא להם לתקוף יחד איתך.',
    });
  } else {
    acts.push({
      id: 'breakAlliance', labelHe: `בטל את הברית עם ${name}`, enabled: true, reasonHe: '', danger: true, confirm: true,
      command: { type: 'breakAlliance', stateId: me, to: other },
      noteHe: `זהירות: מי שמבטל ברית מסומן כבוגד ל־${Math.round(TRAITOR_DAYS / 365)} שנים, והאמון של כל המדינות בו יורד ב־${TRAITOR_TRUST_PENALTY}.`,
    });
  }
  return acts;
}

/** Offers waiting for the player's answer. */
export function pendingOffers(state, me) {
  return (state.coordination?.pending ?? []).filter(p => p.to === me && state.day - p.day < OFFER_EXPIRY_DAYS && live(state.states[p.from])).map(p => {
    const alliance = p.kind === 'alliance';
    const name = stateName(state, p.from);
    return {
      kind: p.kind, from: p.from, nameHe: name, color: state.states[p.from]?.color, daysLeft: OFFER_EXPIRY_DAYS - (state.day - p.day),
      textHe: alliance ? `${name} מציעים לך ברית.` : `${name} מציעים לך שלום.`,
      noteHe: alliance ? 'בעלי ברית לא תוקפים זה את זה. לבטל ברית אחר כך = בגידה.' : `שלום: כל צד נשאר עם מה שבידו, והפסקת אש של ${TRUCE_DAYS} ימים.`,
      accept: { type: alliance ? 'respondAlliance' : 'respondPeace', stateId: me, from: p.from, accept: true },
      decline: { type: alliance ? 'respondAlliance' : 'respondPeace', stateId: me, from: p.from, accept: false },
    };
  });
}

/** One row per other state for the diplomacy list; the ones that matter to the player come first. */
export function diplomacyRows(state, me) {
  const counts = provinceCounts(state);
  const near = new Set(neighboursOf(state, me));
  const offers = new Set((state.coordination?.pending ?? []).filter(p => p.to === me).map(p => p.from));
  const rank = { war: 1, ally: 2, truce: 3 };
  const rows = [];
  for (const [id, st] of Object.entries(state.states)) {
    if (id === me || st.pseudo) continue;
    const relation = relationOf(state, me, id);
    const dead = !!st.eliminated;
    rows.push({
      id, nameHe: st.name, color: st.color, provinces: counts[id] || 0, soldiers: totalUnits(st), relation, dead,
      trustOfMe: trust(state, id, me), myTrust: trust(state, me, id), traitor: isTraitor(state, id),
      rulerHe: nameHe(state.characters[st.rulerId]?.name ?? ''), neighbour: near.has(id), offer: offers.has(id),
      allies: dead ? [] : alliesOf(state, id).map(a => stateName(state, a)),
      order: dead ? 9 : offers.has(id) ? 0 : rank[relation.kind] ?? (near.has(id) ? 4 : 5),
    });
  }
  rows.sort((a, b) => a.order - b.order || b.provinces - a.provinces || (a.id < b.id ? -1 : 1));
  return rows;
}

// ---------------------------------------------------------------- titles

export function titlesView(state, me) {
  const have = new Set(state.states[me]?.titles ?? []);
  return TITLES.map(t => {
    const met = meetsRequirements(state, me, t);
    const status = have.has(t.id) ? (met ? 'active' : 'lapsed') : met ? 'available' : 'locked';
    let requirementHe, owned, total, need;
    if (t.requires.provinces) {
      const ids = t.requires.provinces;
      owned = ids.filter(id => state.provinces[id]?.owner === me).length; total = need = ids.length;
      requirementHe = `להחזיק את כל הערים האלה: ${ids.map(id => provinceLabel(state, id)).join(', ')}.`;
    } else {
      const { region, pct: p } = t.requires.percentOfRegion;
      const ids = REGIONS[region] ?? [];
      owned = ids.filter(id => state.provinces[id]?.owner === me).length; total = ids.length; need = Math.ceil(p * total / 100);
      requirementHe = `להחזיק ${p}% ממחוזות ${REGION_HE[region] ?? region} (${need} מתוך ${total}).`;
    }
    const bonuses = [];
    for (const [k, v] of Object.entries(t.grants)) {
      if (k === 'income') bonuses.push({ textHe: `הכנסה ${signPct(v)}`, active: true });
      else if (k === 'armyStrength') bonuses.push({ textHe: `כוח כל הצבאות ${signPct(v)}`, active: true });
      else if (k === 'diplomacy') bonuses.push({ textHe: `דיפלומטיה ${signPct(v)} (כבוד בלבד: עדיין לא משפיע)`, active: false });
      else if (k === 'rank') bonuses.push({ textHe: `דרגה ${v} (כבוד בלבד)`, active: false });
    }
    const statusHe = { active: 'התואר שלך, והבונוס פעיל', lapsed: 'התואר שלך, אבל הבונוס כבוי: איבדת חלק מהשטח הנדרש', available: 'אפשר לקחת עכשיו', locked: need - owned === 1 ? 'חסר מחוז אחד' : `חסרים ${need - owned} מחוזות` }[status];
    return {
      id: t.id, nameHe: t.nameHe, status, statusHe, requirementHe, owned, total, need, bonuses,
      labelHe: 'קח את התואר', enabled: status === 'available',
      reasonHe: status === 'locked' ? `עדיין לא: יש לך ${owned} מתוך ${need} המחוזות הנדרשים.` : '',
      command: { type: 'claimTitle', stateId: me, titleId: t.id },
    };
  });
}

// ---------------------------------------------------------------- the chronicle

const NEWS_CAT = { war: 'war', peace: 'peace', alliance: 'peace', betrayal: 'war', title: 'title' };

/**
 * World events, diplomacy news and the player's own battle notes in one list, newest first.
 * @param {{onlyMine?:boolean, limit?:number, notes?:object[]}} opts `notes`: the player's own notes, kept by the UI
 */
export function logEntries(state, me, opts = {}) {
  const out = [];
  let seq = 0;
  for (const e of state.log ?? []) out.push({ day: e.day, textHe: scaleTextHe(e.textHe), cat: e.kind ?? 'other', mine: e.stateId === me, provinceId: e.provinceId, stateId: e.stateId, seq: seq++, src: e });
  for (const n of state.news ?? []) out.push({ day: n.day, textHe: n.textHe, cat: NEWS_CAT[n.kind] ?? 'other', mine: n.stateId === me || n.otherId === me, stateId: n.stateId, seq: seq++, src: n });
  for (const n of opts.notes ?? []) out.push({ day: n.day, textHe: n.textHe, cat: n.good ? 'good' : 'bad', mine: true, provinceId: n.provinceId, stateId: me, seq: seq++, src: n });
  const list = opts.onlyMine ? out.filter(e => e.mine) : out;
  list.sort((a, b) => b.day - a.day || b.seq - a.seq);
  return list.slice(0, opts.limit ?? 150);
}
