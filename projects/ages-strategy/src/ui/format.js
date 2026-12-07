// How soldiers are counted on screen. The simulation counts army "units"; the screen shows men.
// One unit is MEN_PER_UNIT men: change the number here and every banner, panel, price and report follows.
// Display only: the simulation and its numbers are not touched.

import unitData from '../../data/units.json' with { type: 'json' };

export const MEN_PER_UNIT = 100;

const unitNameHe = Object.fromEntries(unitData.map(u => [u.id, u.nameHe]));
const unitOrder = Object.fromEntries(unitData.map((u, i) => [u.id, i]));

/** The Hebrew name of a kind of soldier (the id itself for a kind the data does not know yet). */
export const unitLabel = type => unitNameHe[type] ?? String(type);

const group = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ',');

/** Units -> men, with thousands separators: formatMen(37) === '3,700'. */
export function formatMen(units) {
  return group((Number(units) || 0) * MEN_PER_UNIT);
}

/** Units -> men, short, for map banners: 5 -> '500', 37 -> '3.7K', 124 -> '12.4K', 1500 -> '150K'. */
export function formatMenShort(units) {
  const men = Math.round((Number(units) || 0) * MEN_PER_UNIT);
  if (men < 1000) return String(men);
  if (men < 100000) return `${(Math.round(men / 100) / 10).toFixed(1).replace(/\.0$/, '')}K`;
  if (men < 1000000) return `${Math.round(men / 1000)}K`;
  return `${(Math.round(men / 100000) / 10).toFixed(1).replace(/\.0$/, '')}M`;
}

/** A fighting strength from the simulation on the same scale as the men (so 41 units of plain infantry read 4,100). */
export function formatStrength(strength) {
  return group((Number(strength) || 0) * MEN_PER_UNIT);
}

/**
 * Event sentences written by the simulation count raiders in units ("(8 יחידות)"): show them as men.
 * Percentages and days in the same sentences are left alone.
 */
export function scaleTextHe(text) {
  return String(text ?? '').replace(/\((\d+) יחידות\)/g, (_, n) => `(${formatMen(Number(n))} חיילים)`);
}

/**
 * Everything the screen says about the size and make-up of an army (or of any {units} bag: a garrison,
 * a part being sent). The one place that knows how the simulation stores soldiers: a later army model
 * (levies, regiments, real head counts) only has to change this function and the numbers above.
 * The list is built from whatever kinds the army really holds, not from a fixed set of rows.
 * @param {object} state  the game (unused today; a richer army model will need it)
 * @param {{units?:Object<string,number>}} army
 * @returns {{total:number, menHe:string, shortHe:string, compositionHe:string,
 *   entries:Array<{type:string, nameHe:string, count:number, menHe:string}>}}
 */
export function describeArmy(state, army) {
  const entries = Object.entries(army?.units ?? {}).filter(([, n]) => n > 0)
    .sort(([a], [b]) => (unitOrder[a] ?? 99) - (unitOrder[b] ?? 99) || (a < b ? -1 : 1))
    .map(([type, count]) => ({ type, nameHe: unitLabel(type), count, menHe: formatMen(count) }));
  const total = entries.reduce((s, e) => s + e.count, 0);
  return {
    total, menHe: formatMen(total), shortHe: formatMenShort(total), entries,
    compositionHe: entries.map(e => `${e.menHe} ${e.nameHe}`).join(' · ') || 'ריק',
  };
}
