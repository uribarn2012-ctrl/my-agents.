import traits from '../../data/traits.json' with { type: 'json' };

export const TRAITS = traits;
const byId = Object.fromEntries(traits.map(t => [t.id, t]));

export const getTrait = id => byId[id];

/** Sum of a modifier key over all of a character's traits (unknown traits/keys count 0). */
export function traitMod(char, key) {
  let sum = 0;
  for (const id of char?.traits ?? []) sum += byId[id]?.mods?.[key] ?? 0;
  return Math.round(sum * 1e6) / 1e6;
}
