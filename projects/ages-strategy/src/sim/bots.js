// Computer-run states. A bot looks at the map, decides, and returns plain commands; runBots applies
// them through applyCommand - the same door the player uses. Deterministic: the only dice are state.rng.
//
// What a bot does on each "think":
//   1. claims any title it has earned
//   2. hires soldiers (up to its army cap, never into bankruptcy, keeping some gold back)
//   3. puts its best commander in charge of its biggest army
//   4. diplomacy: seeks allies against the strongest state; a hard bot drops a weak ally that blocks its way
//   5. orders every idle army: hold against an incoming attack, strike the weakest neighbour, join an
//      ally's attack, keep a reserve facing a stronger neighbour, or march to where it is needed
import unitData from '../../data/units.json' with { type: 'json' };
import { expectedStrength, militiaStrength, MARCH_BASE_DAYS, MARCH_TERRAIN_DAYS } from './military.js';
import { computeIncome, totalUnits, CAP_BASE, CAP_PER_PROVINCE } from './economy.js';
import { areAllied, canAttack, isTraitor, atWar, canDeclareWar, expireTruces } from './diplomacy.js';
import { availableTitles } from './titles.js';
import { traitMod } from './traits.js';
import { wouldAcceptAlliance, wouldAcceptPeace, alliesOf, activeCall, leaderOf, warsOf, MAX_ALLIES, HEGEMON_SHARE, MIN_PARTNER_RATIO } from './botDiplomacy.js';
import { applyCommand, expireOffers } from './commands.js';

/**
 * The three difficulty levels. Every number here is a real difference in how the bot plays.
 *   think        days between decisions (slow bots leave armies standing around)
 *   recruit      share of the army cap the bot bothers to fill
 *   goldReserve  gold it never spends on soldiers
 *   margin       how much stronger than the defenders it wants to be before it attacks
 *   blunder      chance to attack simply the nearest province instead of the weakest (and without counting)
 *   army         'infantry' = only the cheapest unit, 'balanced' = fixed mix, 'counter' = picks what beats the enemy
 *   reserve      share of the army kept back as guards
 *   guards       'capital' = all of them sit in the capital, 'borders' = spread along the border, most facing the strongest armies
 *   targets      how many provinces one army may go for at once (1 = the whole army piles onto one)
 *   party        soldiers sent to take an undefended province
 *   fear         it leaves alone a state this many times stronger than itself and its allies (0 = fearless, i.e. reckless)
 *   maxWars      wars it is willing to fight at once
 *   warEdge      how much stronger than the victim it wants to be before it declares war (below 1 = picks fights it can lose)
 *   columns      into how many columns a big army splits when it marches to the border
 *   minStrike    fewest soldiers it sends out from the capital
 */
export const DIFFICULTY = {
  easy: {
    think: 12, recruit: 0.6, goldReserve: 60, margin: 0.9, blunder: 0.35, army: 'infantry', reserve: 0.5, guards: 'capital',
    targets: 1, party: 99, columns: 1, minStrike: 5, fear: 0, maxWars: 3, warEdge: 0.7, coordinate: false, allyChance: 0.3, betray: false, twoFronts: false,
    holds: false, retreats: false, intercepts: false, pickyGeneral: false, exploits: false,
  },
  normal: {
    think: 5, recruit: 0.85, goldReserve: 30, margin: 1.3, blunder: 0.08, army: 'balanced', reserve: 0.35, guards: 'borders',
    targets: 2, party: 3, columns: 2, minStrike: 3, fear: 2.5, maxWars: 2, warEdge: 1.1, coordinate: true, allyChance: 1, betray: false, twoFronts: false,
    holds: true, retreats: false, intercepts: true, pickyGeneral: true, exploits: true,
  },
  hard: {
    think: 2, recruit: 1, goldReserve: 15, margin: 1.6, blunder: 0, army: 'counter', reserve: 0.45, guards: 'borders',
    targets: 3, party: 2, columns: 3, minStrike: 2, fear: 3, maxWars: 1, warEdge: 1.25, coordinate: true, allyChance: 1, betray: true, twoFronts: true,
    holds: true, retreats: true, intercepts: true, pickyGeneral: true, exploits: true, countsRecruits: true,
  },
};

// Tunable constants
export const PEACE_OFFER_COOLDOWN_DAYS = 30;
export const PEACE_LOSING_RATIO = 1.25;     // an enemy this much stronger: the bot asks for peace
export const PROPOSAL_COOLDOWN_DAYS = 30;  // a state makes at most one alliance offer in this many days
export const BETRAY_MIN_ALLIANCE_DAYS = 120;
export const BETRAY_WEAK_RATIO = 0.35;     // an ally this weak (compared with the bot) may be dropped by a hard bot
export const THREAT_RATIO = 0.9;           // a neighbour at least this strong (compared with the bot) is a threat
export const LEADER_RATIO = 1.5;           // the top state is "the giant" for a bot if it is this many times bigger
export const COORDINATED_MARGIN = 0.75;    // joining an ally's attack needs less of an edge: the ally shares the fight
export const TWO_FRONT_RATIO = 1.2;
export const CAPITAL_GUARD_SHARE = 0.5;    // share of the guards that stand in a capital that lies on the border
export const GARRISON_MIN = 2;             // fewest guards worth leaving on a border province
export const GARRISON_DANGER_SHARE = 0.8;  // guards wanted per enemy soldier camped next door
export const RECRUIT_GUESS_MAX = 12;       // most last-minute recruits a careful bot expects in an enemy capital
export const FORCE_SPARE = 1.8;            // send this much more than the bare minimum needed to win
export const COLUMN_MIN = 8;               // a marching column is at least this many soldiers
const BALANCED_MIX = { infantry: 0.5, archers: 0.3, cavalry: 0.2 };
const ASSUMED_ENEMY_MIX = { infantry: 0.6, archers: 0.25, cavalry: 0.15 };

const UNITS = unitData;
const unitById = Object.fromEntries(UNITS.map(u => [u.id, u]));
const unitTotal = u => { let s = 0; for (const k in u) s += u[k]; return s; };
const marchDays = prov => MARCH_BASE_DAYS + (MARCH_TERRAIN_DAYS[prov.terrain] ?? 0);
const land = p => p?.landNeighbours ?? [];
const byId = (a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0);

/** Strength of a whole state on paper: its soldiers plus a little for its size (it can hire more). */
function might(state, world, id) {
  const st = state.states[id];
  if (!st) return 0;
  let s = 0;
  for (const t in st.units) s += (unitById[t]?.strength ?? 0) * st.units[t];
  return s + (world.owned[id]?.length ?? 0);
}

/** One look at the whole map, shared by all bots that think on the same day. */
function scanWorld(state) {
  const owned = {};
  for (const p of Object.values(state.provinces)) (owned[p.owner] ??= []).push(p);
  return { owned, armies: null, counts: null, leader: undefined };
}

/** Where every army stands and where it is going. Rebuilt whenever an army command changed something. */
function armyIndex(state, world) {
  if (world.armies) return world.armies;
  const at = new Map(), incoming = new Map(), of = {};
  for (const id of Object.keys(state.armies ?? {}).sort()) {
    const a = state.armies[id];
    if (unitTotal(a.units) === 0) continue;
    (of[a.stateId] ??= []).push(a);
    if (!at.has(a.provinceId)) at.set(a.provinceId, []);
    at.get(a.provinceId).push(a);
    if (a.targetProvinceId) { // includes a rebel band about to rise on the province it stands on
      if (!incoming.has(a.targetProvinceId)) incoming.set(a.targetProvinceId, []);
      incoming.get(a.targetProvinceId).push(a);
    }
  }
  return (world.armies = { at, incoming, of });
}

function counts(world) {
  if (!world.counts) {
    world.counts = {};
    for (const id of Object.keys(world.owned)) world.counts[id] = world.owned[id].length;
  }
  return world.counts;
}

/** A part of an army: `n` soldiers taken evenly from its unit types (deterministic). */
function takeUnits(units, n) {
  const total = unitTotal(units);
  if (n >= total) return { ...units };
  const out = {};
  let left = n;
  const types = Object.keys(units).filter(t => units[t] > 0).sort();
  for (const t of types) { out[t] = Math.min(units[t], Math.floor(units[t] * n / total)); left -= out[t]; }
  for (const t of types) { // hand out the rounding leftovers, strongest units first
    if (left <= 0) break;
    const extra = Math.min(left, units[t] - out[t]);
    out[t] += extra; left -= extra;
  }
  for (const t of types) if (!out[t]) delete out[t];
  return out;
}

/** How good each unit type is against this enemy mix on this ground: strength x (what it beats / what beats it). */
function unitScores(enemyUnits, terrains) {
  const total = unitTotal(enemyUnits);
  const mix = {};
  for (const u of UNITS) mix[u.id] = total > 0 ? (enemyUnits[u.id] || 0) / total : (ASSUMED_ENEMY_MIX[u.id] || 0);
  const scores = {};
  for (const u of UNITS) {
    let beats = 0, beatenBy = 0;
    for (const e of UNITS) {
      beats += mix[e.id] * (u.counters?.[e.id] ?? 1);
      beatenBy += mix[e.id] * (e.counters?.[u.id] ?? 1);
    }
    let ground = 1;
    if (terrains.length) {
      ground = 0;
      for (const t of terrains) ground += u.terrain?.[t] ?? 1;
      ground /= terrains.length;
    }
    scores[u.id] = u.strength * beats * ground / (beatenBy || 1);
  }
  return scores;
}

/** Which unit type to hire next, or null. */
function chooseUnit(P, st, target, enemyUnits, terrains) {
  if (P.army === 'infantry') return 'infantry';
  const have = totalUnits(st);
  let plan = BALANCED_MIX;
  if (P.army === 'counter') {
    const scores = unitScores(enemyUnits, terrains);
    const ranked = Object.keys(scores).sort((a, b) => scores[b] - scores[a] || (a < b ? -1 : 1));
    if (have < target * 0.4) { // still small: the most strength per gold piece gets an army on the field fastest
      return ranked.slice().sort((a, b) => scores[b] / unitById[b].cost - scores[a] / unitById[a].cost || (a < b ? -1 : 1))[0];
    }
    plan = { [ranked[0]]: 0.65, [ranked[1]]: 0.35 };
  }
  let best = null, gap = -Infinity;
  for (const t of Object.keys(plan).sort()) {
    const g = plan[t] - (have > 0 ? (st.units[t] || 0) / have : 0);
    if (g > gap) { gap = g; best = t; }
  }
  return best;
}

/** Shortest ways through the bot's own land from `fromId`; returns Map id -> {dist, prev}. */
function ownPaths(state, me, fromId) {
  const seen = new Map([[fromId, { dist: 0, prev: null }]]);
  const queue = [fromId];
  for (let i = 0; i < queue.length; i++) {
    const id = queue[i], node = seen.get(id);
    for (const n of land(state.provinces[id])) {
      if (seen.has(n) || state.provinces[n]?.owner !== me) continue;
      seen.set(n, { dist: node.dist + 1, prev: id });
      queue.push(n);
    }
  }
  return seen;
}

/** The provinces to walk through to reach `toId`, in order (without the starting one). */
function roadTo(paths, toId) {
  const road = [];
  for (let id = toId; paths.get(id).prev !== null; id = paths.get(id).prev) road.unshift(id);
  return road;
}

function think(state, me, difficulty, world) {
  const st = state.states?.[me];
  if (!st || st.eliminated || st.pseudo) return [];
  const P = DIFFICULTY[difficulty] ?? DIFFICULTY.normal;
  const own = world.owned[me] ?? [];
  if (own.length === 0) return [];
  const cmds = [];
  const prov = id => state.provinces[id];
  const liveState = id => !!state.states[id] && !state.states[id].eliminated;
  const isPseudo = id => !!state.states[id]?.pseudo;

  // 1. titles: free prestige and bonuses, take them the moment they are earned
  for (const t of availableTitles(state, me)) cmds.push({ type: 'claimTitle', stateId: me, titleId: t.id });

  // --- who is around me ---
  const neighbours = new Set();       // states I share a land border with
  const frontier = [];                // my provinces that touch foreign land
  const attackGround = [];            // terrain of the foreign provinces I could march into
  for (const p of own) {
    let edge = false;
    for (const n of land(p)) {
      const q = prov(n);
      if (!q || q.owner === me) continue;
      edge = true;
      neighbours.add(q.owner);
      if (attackGround.length < 40) attackGround.push(q.terrain);
    }
    if (edge) frontier.push(p);
  }
  const myMight = might(state, world, me);
  const rivals = [...neighbours].filter(id => liveState(id) && !isPseudo(id) && !areAllied(state, me, id)).sort();
  let threat = null; // the strongest neighbour I am not allied with
  for (const id of rivals) if (threat === null || might(state, world, id) > might(state, world, threat)) threat = id;
  const threatened = threat !== null && might(state, world, threat) >= myMight * THREAT_RATIO;
  let weakest = null; // the weakest neighbour: the natural victim
  for (const id of rivals) if (weakest === null || might(state, world, id) < might(state, world, weakest)) weakest = id;

  // 2. soldiers
  const cap = CAP_BASE + CAP_PER_PROVINCE * own.length;
  const wanted = Math.floor(cap * P.recruit);
  const room = wanted - totalUnits(st);
  const income = computeIncome(state, me, own);
  let canStillHire = false;
  if (room > 0 && income > 0 && frontier.length > 0) { // a realm nobody can reach by land needs no army
    canStillHire = true;
    const type = chooseUnit(P, st, wanted, state.states[threat ?? weakest]?.units ?? {}, attackGround);
    const incomeFloor = Math.max(0.5, 0.15 * own.length); // never hire so many that the treasury stops growing
    let u = unitById[type];
    if (Math.floor((income - incomeFloor) / u.upkeep) < 1) u = unitById.infantry; // cannot feed the fancy unit: take the cheap one
    const n = Math.min(room, Math.floor((st.gold - P.goldReserve) / u.cost), Math.floor((income - incomeFloor) / u.upkeep));
    if (n >= 1) cmds.push({ type: 'raiseArmy', stateId: me, unitType: u.id, count: n });
  }

  const index = armyIndex(state, world);
  const myArmies = index.of[me] ?? [];

  // 3. the commander: the ruler leads the biggest army (a cowardly ruler is better left at home)
  if (myArmies.length) {
    const ruler = state.characters?.[st.rulerId];
    const fit = !!ruler && ruler.alive !== false && ruler.stateId === me
      && (!P.pickyGeneral || traitMod(ruler, 'armyStrength') >= 0);
    let biggest = myArmies[0];
    for (const a of myArmies) if (unitTotal(a.units) > unitTotal(biggest.units)) biggest = a;
    // He stays with his army unless a clearly bigger one has formed (no musical chairs).
    let led = fit ? myArmies.find(a => a.generalId === ruler.id) ?? null : null;
    if (fit && (!led || unitTotal(led.units) < 0.6 * unitTotal(biggest.units))) led = biggest;
    for (const a of myArmies) {
      const wantedGeneral = a === led ? ruler.id : null;
      if ((a.generalId ?? null) !== wantedGeneral) cmds.push({ type: 'appointGeneral', stateId: me, armyId: a.id, charId: wantedGeneral });
    }
  }

  // A realm with an empty throne only looks after itself: no diplomacy and no attacks of choice,
  // but its armies still guard, hold, rescue and fall back.
  const passive = (st.leaderless ?? 0) > 0;

  // 4. diplomacy
  const allies = alliesOf(state, me);
  const myCall = activeCall(state, me);
  const lastOffer = state.coordination?.lastProposal?.[me];
  let courted = null; // whoever I am offering an alliance to today is not attacked today
  const mayOffer = lastOffer === undefined || state.day - lastOffer >= PROPOSAL_COOLDOWN_DAYS;
  if (!passive && mayOffer && allies.length < MAX_ALLIES && rivals.length > 1 && !isTraitor(state, me)) {
    const cnt = counts(world);
    if (world.leader === undefined) world.leader = leaderOf(state, cnt);
    const giant = world.leader && world.leader !== me && !areAllied(state, me, world.leader)
      && cnt[world.leader] >= LEADER_RATIO * own.length ? world.leader : null;
    const enemy = giant ?? (threatened ? threat : null); // whom the alliance is against
    if (enemy && (P.allyChance >= 1 || state.rng.next() < P.allyChance)) {
      const bordersEnemy = id => (world.owned[id] ?? []).some(p => land(p).some(n => prov(n)?.owner === enemy));
      let best = null, bestScore = -Infinity;
      for (const id of rivals) {
        if (id === enemy || myCall?.stateId === id || atWar(state, me, id)) continue;
        if (P.fear && (cnt[id] || 0) < own.length * MIN_PARTNER_RATIO) continue; // too small to be worth an alliance: leave him as prey
        const human = id === state.options?.playerStateId;
        if (!human && !wouldAcceptAlliance(state, id, me, cnt)) continue;
        const score = (bordersEnemy(id) ? 1000 : 0) + might(state, world, id);
        if (score > bestScore) { bestScore = score; best = id; }
      }
      if (best) { cmds.push({ type: 'proposeAlliance', stateId: me, to: best }); courted = best; }
    }
  }
  if (!passive && P.betray && !isTraitor(state, me)) {
    // An ally that is weak, next door, and the only soft target left: the hard bot takes the land and the shame.
    const blocked = rivals.every(id => might(state, world, id) >= myMight * 0.8);
    if (blocked) {
      for (const a of allies) {
        const since = state.coordination?.allianceSince?.[[me, a].sort().join('|')] ?? 0;
        if (!neighbours.has(a) || state.day - since < BETRAY_MIN_ALLIANCE_DAYS) continue;
        if (might(state, world, a) > myMight * BETRAY_WEAK_RATIO) continue;
        cmds.push({ type: 'breakAlliance', stateId: me, to: a });
        break;
      }
    }
  }

  // War and peace. Nobody may be attacked without a declared war.
  if (!passive) {
    const cnt = counts(world);
    const myWars = warsOf(state, me);
    const lastPeace = state.coordination?.lastPeaceOffer?.[me];
    if (lastPeace === undefined || state.day - lastPeace >= PEACE_OFFER_COOLDOWN_DAYS) {
      for (const foe of myWars) { // losing, or getting nowhere: ask for peace
        const war = state.wars[[me, foe].sort().join('|')];
        const losing = might(state, world, foe) > myMight * PEACE_LOSING_RATIO || (war.taken[foe] || 0) > (war.taken[me] || 0);
        const stuck = state.day - war.since >= 300 && (war.taken[me] || 0) === 0;
        if (!losing && !stuck) continue;
        if (foe !== state.options?.playerStateId && !wouldAcceptPeace(state, foe, me, cnt)) continue;
        cmds.push({ type: 'offerPeace', stateId: me, to: foe });
        break;
      }
    }
    if (state.options?.warDeclaration !== false && myWars.length < P.maxWars && myArmies.length) {
      let friends = myMight;
      for (const a of allies) friends += might(state, world, a);
      let victim = null, victimScore = Infinity;
      for (const id of rivals) {
        if (id === courted || !canDeclareWar(state, me, id)) continue;
        const theirs = might(state, world, id);
        // an ally's enemy is my enemy (we will hit him together); otherwise only somebody I can beat
        const allyWar = P.coordinate && allies.some(a => atWar(state, a, id));
        if (theirs * P.warEdge > (allyWar ? friends : myMight)) continue;
        if (P.fear && theirs > friends * P.fear) continue;
        const score = theirs / (allyWar ? 2 : 1);
        if (score < victimScore) { victimScore = score; victim = id; }
      }
      if (victim) cmds.push({ type: 'declareWar', stateId: me, to: victim });
    }
  }

  // 5. armies
  if (myArmies.length === 0) return cmds;
  const ownIds = new Set(own.map(p => p.id));
  const mayFight = id => !id || (id !== me && id !== courted && canAttack(state, me, id));

  // Provinces my allies are going for right now (their call to arms, or simply their army on the march).
  const joint = new Set();
  if (P.coordinate) {
    for (const a of allies) {
      const c = activeCall(state, a);
      if (c && prov(c.provinceId) && mayFight(prov(c.provinceId).owner) && prov(c.provinceId).owner !== a) joint.add(c.provinceId);
      for (const army of index.of[a] ?? []) {
        const t = army.targetProvinceId;
        if (t && prov(t) && prov(t).owner !== a && mayFight(prov(t).owner)) joint.add(t);
      }
    }
  }

  // Who I am already fighting: anyone marching on me, anyone I am marching on.
  const atWarWith = new Set();
  const underAttack = new Map(); // my province -> enemy armies marching on it
  for (const p of own) {
    const inc = index.incoming.get(p.id);
    if (!inc) continue;
    const foes = inc.filter(a => a.stateId !== me && mayFight(a.stateId));
    if (!foes.length) continue;
    underAttack.set(p.id, foes);
    for (const a of foes) if (!isPseudo(a.stateId)) atWarWith.add(a.stateId);
  }
  for (const a of myArmies) {
    const o = a.targetProvinceId ? prov(a.targetProvinceId)?.owner : null;
    if (o && o !== me && !isPseudo(o)) atWarWith.add(o);
  }
  let warMight = 0;
  for (const id of atWarWith) warMight += might(state, world, id);

  // Border defence. A province with no army in it falls to a single soldier, so part of the army
  // stands guard: on every border province facing somebody I am not allied with, and more of it
  // where a strong neighbour's armies are camped next door. (An easy bot only guards its capital.)
  const need = new Map(); // province -> soldiers that should stay there
  const share = Math.min(0.8, P.reserve + (own.length === 1 ? 0.25 : own.length === 2 ? 0.1 : 0)); // a small realm has nowhere to fall back to
  const budget = Math.floor(share * totalUnits(st));
  if (budget > 0) {
    if (P.guards === 'capital') {
      if (ownIds.has(st.capital)) need.set(st.capital, budget);
    } else {
      const rows = [];
      for (const p of frontier) {
        let danger = 0, hostile = false;
        for (const n of land(p)) {
          const q = prov(n);
          if (!q || q.owner === me || !mayFight(q.owner)) continue; // a border with an ally needs nobody
          hostile = true;
          for (const a of index.at.get(n) ?? []) if (a.stateId !== me && canAttack(state, me, a.stateId)) danger += unitTotal(a.units);
        }
        if (hostile) rows.push({ id: p.id, danger, home: p.id === st.capital });
      }
      // the capital first (losing the heart of the realm is how realms die), then wherever the enemy camps closest
      rows.sort((a, b) => (b.home - a.home) || b.danger - a.danger || (a.id < b.id ? -1 : 1));
      const perProvince = Math.max(GARRISON_MIN, Math.ceil(2 * budget / (rows.length || 1)));
      let left = budget;
      for (const r of rows) {
        const byDanger = Math.ceil(r.danger * GARRISON_DANGER_SHARE);
        const want = r.home
          ? Math.min(left, Math.max(Math.ceil(budget * CAPITAL_GUARD_SHARE), byDanger))
          : Math.min(left, perProvince, Math.max(GARRISON_MIN, byDanger));
        if (want < 1) break;
        need.set(r.id, want);
        left -= want;
      }
    }
  }
  const toKeep = new Map(need);  // what the armies standing there still have to leave behind
  const deficit = new Map(need); // what is missing, counting armies already there or marching there
  for (const a of myArmies) {
    const where = a.targetProvinceId ?? a.provinceId;
    if (deficit.has(where)) deficit.set(where, deficit.get(where) - unitTotal(a.units));
  }

  const strengthOf = (units, generalId, foe, terrain, defending) =>
    expectedStrength(state, { units, generalId, stateId: me }, foe, terrain, defending);

  /** The enemy armies I would have to beat to take `target` (everyone standing there who is not my friend). */
  const defendersOf = target => (index.at.get(target.id) ?? []).filter(a => a.stateId !== me && canAttack(state, me, a.stateId));

  /** Score one possible attack with this force. Null when the province is not a legal target. */
  function assess(force, generalId, target) {
    if (!target || target.owner === me || !mayFight(target.owner)) return null;
    const defs = defendersOf(target);
    let defence = 0, biggest = null;
    for (const d of defs) {
      defence += expectedStrength(state, d, { units: force }, target.terrain, true);
      if (!biggest || unitTotal(d.units) > unitTotal(biggest.units)) biggest = d;
    }
    const owner = target.owner;
    defence += militiaStrength(state, target, { units: force }); // the province's own militia fights too
    // A capital is where fresh soldiers appear: a careful bot counts what the owner can still hire before I arrive.
    if (P.countsRecruits && owner && !isPseudo(owner) && state.states[owner]?.capital === target.id) {
      defence += Math.min(RECRUIT_GUESS_MAX, Math.max(0, state.states[owner].gold) / 10);
    }
    const attack = strengthOf(force, generalId, biggest, target.terrain, false);
    const ratio = defence > 0 ? attack / defence : Infinity;
    let value = defence > 0 ? 6 - 3 * Math.min(2, defence / (attack || 1e-9)) : 10; // the weaker the defence, the better
    if (owner && isPseudo(owner)) value += 3;                 // rebels and raiders on the border: easy land
    if (joint.has(target.id)) value += 12;                    // strike together with an ally: that comes before any free grab
    if (owner && owner === weakest) value += 2;               // keep hitting the weakest neighbour
    if (owner && state.states[owner]?.capital === target.id) value += 1.5;
    if (P.exploits && owner && !isPseudo(owner)) {
      const o = state.states[owner];
      if ((o.leaderless ?? 0) > 0 || (o.modifiers?.length ?? 0) > 0) value += 1.5; // kick them while they are down
    }
    if (target.terrain === 'coast') value += 0.3;
    value -= 0.1 * marchDays(target);
    return { target, defence, attack, ratio, value, defended: defence > 0 };
  }

  /** Would this attack open a second war I cannot afford? (hard bots only) */
  function secondFront(a) {
    const owner = a.target.owner;
    if (!P.twoFronts || !owner || isPseudo(owner) || atWarWith.has(owner) || atWarWith.size === 0) return false;
    return warMight + might(state, world, owner) > myMight * TWO_FRONT_RATIO;
  }
  // Do not poke a bear: a state far stronger than me and my allies is left alone - unless an ally is
  // already hitting that very province, the bear is in trouble at home, or it is the giant of the
  // whole map and I have allies (then the world gangs up on it).
  let coalition = myMight;
  for (const a of allies) coalition += might(state, world, a);
  const giantId = (() => {
    const cnt = counts(world);
    if (world.leader === undefined) world.leader = leaderOf(state, cnt);
    const total = Object.keys(state.provinces).length;
    return world.leader && world.leader !== me && cnt[world.leader] >= total * HEGEMON_SHARE ? world.leader : null;
  })();
  const feared = new Map();
  function tooScary(owner) {
    if (!P.fear || !owner || isPseudo(owner)) return false;
    if (!feared.has(owner)) {
      const o = state.states[owner];
      const troubled = (o.leaderless ?? 0) > 0 || (o.modifiers?.length ?? 0) > 0;
      const scary = might(state, world, owner) > coalition * P.fear * (troubled ? 1.5 : 1);
      feared.set(owner, scary && !(owner === giantId && allies.length > 0));
    }
    return feared.get(owner);
  }
  const worthIt = a => !passive && a.ratio >= (joint.has(a.target.id) ? P.margin * COORDINATED_MARGIN : P.margin)
    && !secondFront(a) && (joint.has(a.target.id) || !tooScary(a.target.owner));

  let armyCount = myArmies.length;
  const maxArmies = 4 + own.length;
  let called = false;

  // Armies of mine that stand together become one army (they give no other orders this time).
  const hosts = new Map(), merging = new Set();
  for (const army of myArmies) {
    if (army.targetProvinceId) continue;
    const host = hosts.get(army.provinceId);
    if (!host) { hosts.set(army.provinceId, army); continue; }
    cmds.push({ type: 'mergeArmies', stateId: me, armyId: host.id, fromArmyId: army.id });
    merging.add(host.id); merging.add(army.id);
  }

  for (const army of myArmies) {
    if (army.targetProvinceId || merging.has(army.id)) continue;
    const here = prov(army.provinceId);
    if (!here || here.owner !== me) continue;
    let units = { ...army.units }; // what is left of this army after the orders given so far
    let size = unitTotal(units);
    /** Send `n` soldiers of this army (all that is left of it, or a part that the command layer splits off). */
    const order = (type, targetId, n, route) => {
      const cmd = { type, stateId: me, armyId: army.id, targetProvinceId: targetId };
      if (route?.length) cmd.route = route;
      if (n < size) {
        cmd.units = takeUnits(units, n);
        for (const t of Object.keys(cmd.units)) units[t] -= cmd.units[t];
        armyCount += 1;
      } else units = {};
      size -= n;
      cmds.push(cmd);
    };

    // Somebody is marching on the province this army stands on.
    const foes = underAttack.get(here.id);
    if (foes && P.holds) {
      let hit = 0, big = foes[0];
      for (const f of foes) {
        hit += expectedStrength(state, f, army, here.terrain, false);
        if (unitTotal(f.units) > unitTotal(big.units)) big = f;
      }
      const stand = strengthOf(units, army.generalId, big, here.terrain, true);
      if (stand >= hit || !P.retreats) continue; // hold the line
      // Hopeless: fall back (to friends if possible) and keep the army alive.
      let refuge = null, refugeScore = -Infinity;
      for (const n of land(here).slice().sort()) {
        if (!ownIds.has(n) || underAttack.has(n)) continue;
        let friends = 0;
        for (const a of index.at.get(n) ?? []) if (a.stateId === me) friends += unitTotal(a.units);
        if (friends > refugeScore) { refugeScore = friends; refuge = n; }
      }
      if (refuge) order('move', refuge, size);
      continue;
    }

    const keep = Math.min(size, Math.max(0, toKeep.get(here.id) ?? 0));
    if (keep) toKeep.set(here.id, toKeep.get(here.id) - keep);
    let avail = size - keep;
    if (avail < 1) continue;

    // A neighbouring province of mine is about to be hit, nobody is there, and I can arrive in time and win: go.
    if (P.intercepts) {
      let saved = false;
      for (const n of land(here).slice().sort()) {
        const inc = underAttack.get(n);
        if (!inc || marchDays(prov(n)) > Math.min(...inc.map(a => a.daysLeft))) continue;
        let friends = 0;
        for (const a of index.at.get(n) ?? []) if (a.stateId === me) friends += unitTotal(a.units);
        if (friends > 0) continue;
        const force = takeUnits(units, avail);
        let hit = 0;
        for (const f of inc) hit += expectedStrength(state, f, { units: force }, prov(n).terrain, false);
        if (strengthOf(force, null, inc[0], prov(n).terrain, true) < hit * 1.1) continue;
        order('move', n, avail);
        underAttack.delete(n); // one rescue party is enough
        saved = true;
        break;
      }
      if (saved) continue;
    }

    // Fresh recruits wait in the capital until there are enough of them to matter.
    if (here.id === st.capital && avail < P.minStrike && canStillHire) continue;

    let force = takeUnits(units, avail);
    const options = [];
    for (const n of land(here).slice().sort()) {
      const a = assess(force, army.generalId, prov(n));
      if (a) options.push(a);
    }

    let picks = [];
    if (!passive && options.length && P.blunder > 0 && state.rng.next() < P.blunder) {
      // The mistake of a weak player: march on whatever is nearest, with everything, without counting the defenders.
      picks = [{ a: options.slice().sort((x, y) => marchDays(x.target) - marchDays(y.target) || byId(x.target, y.target))[0], n: avail }];
    } else {
      const good = options.filter(worthIt);
      good.sort((x, y) => y.value - x.value || byId(x.target, y.target));
      // Send to each target what it takes (with room to spare) and use the rest elsewhere.
      // An easy bot throws its whole army at one province.
      let left = avail;
      for (const a of good) {
        if (picks.length >= P.targets || left < 1 || (picks.length && armyCount + picks.length >= maxArmies)) break;
        let n = a.defended
          ? Math.ceil(avail * Math.min(1, (P.margin * FORCE_SPARE * a.defence) / (a.attack || 1e-9)))
          : Math.min(P.party, avail);
        if (n > left && picks.length) continue; // not enough left for this one
        if (P.targets === 1 || n > left || left - n < 2) n = left;
        if (a.defended && n < left && strengthOf(takeUnits(units, n), army.generalId, null, a.target.terrain, false) < a.defence * P.margin) n = left;
        picks.push({ a, n });
        left -= n;
      }
    }

    // Border provinces that are short of guards get theirs first, nearest first.
    let spare = avail;
    for (const p of picks) spare -= p.n;
    let paths = null;
    const march = (toId, n) => { const road = roadTo(paths, toId); order('move', road[0], n, road.slice(1)); };
    if (spare > 0 && deficit.size) {
      paths = ownPaths(state, me, here.id);
      const short = [];
      for (const [id, d] of deficit) if (d > 0 && id !== here.id && paths.has(id)) short.push(id);
      short.sort((a, b) => paths.get(a).dist - paths.get(b).dist || (a < b ? -1 : 1));
      for (const id of short) {
        if (spare < 1) break;
        const n = Math.min(spare, deficit.get(id));
        march(id, n);
        deficit.set(id, deficit.get(id) - n);
        spare -= n; avail -= n;
      }
    }

    if (picks.length) {
      picks[0].n += spare; // nobody stands idle while there is a war on
      const first = picks[0].a, owner = first.target.owner;
      const callDone = !myCall || prov(myCall.provinceId)?.owner === me || !mayFight(prov(myCall.provinceId)?.owner);
      if (P.coordinate && !called && allies.length && owner && !isPseudo(owner) && !joint.has(first.target.id)
          && (first.defended || state.states[owner]?.capital === first.target.id) && callDone) {
        cmds.push({ type: 'callToArms', stateId: me, targetProvinceId: first.target.id });
        called = true;
      }
      for (let i = picks.length - 1; i >= 0; i--) order('attack', picks[i].a.target.id, picks[i].n); // the main thrust last: it takes whatever is left
      continue;
    }
    if (avail < 1) continue;

    // Nothing worth attacking from here: go where the army is needed.
    paths ??= ownPaths(state, me, here.id);
    if (paths.size <= 1) continue;
    // b) otherwise: border provinces with something I can take, or a bigger army of mine to join
    force = takeUnits(units, avail);
    const dests = [];
    for (const [id, node] of paths) {
      if (id === here.id) continue;
      const p = prov(id);
      let friends = 0;
      for (const a of index.at.get(id) ?? []) if (a.stateId === me && !a.targetProvinceId) friends += unitTotal(a.units);
      let opening = false, edge = false;
      for (const n of land(p)) {
        const q = prov(n);
        if (!q || q.owner === me || !mayFight(q.owner)) continue;
        edge = true;
        const a = assess(force, army.generalId, q);
        if (a && worthIt(a)) { opening = true; break; }
      }
      let score;
      if (opening) score = 200;                                        // something I can take from there
      else if (edge && friends > avail && options.length) score = 100; // stuck here: join a bigger army of mine
      else if (edge && options.length === 0) score = 50;               // deep inside my land: walk to the border
      else continue;
      dests.push({ id, score: score - node.dist * 4 });
    }
    if (!dests.length) continue;
    dests.sort((x, y) => y.score - x.score || (x.id < y.id ? -1 : 1));
    // A big army fans out to several places; a small one stays together.
    const columns = Math.max(1, Math.min(P.columns, dests.length, Math.floor(avail / COLUMN_MIN)));
    const each = Math.floor(avail / columns);
    for (let i = 0; i < columns; i++) {
      const n = i === columns - 1 ? avail : each;
      march(dests[i].id, n);
      avail -= n;
    }
  }
  return cmds;
}

/**
 * What would this state do today? Returns commands for applyCommand; does not change the game
 * (an easy bot may roll state.rng for its mistakes).
 * @param {import('./state.js').GameState} state
 * @param {string} stateId
 * @param {'easy'|'normal'|'hard'} difficulty
 * @returns {Array<{type:string,stateId:string}>}
 */
export function botCommands(state, stateId, difficulty = 'normal') {
  if (!state?.states?.[stateId]) return [];
  return think(state, stateId, difficulty, scanWorld(state));
}

export function difficultyOf(state, stateId) {
  const d = state.states[stateId]?.difficulty ?? state.options?.botDifficulty;
  return DIFFICULTY[d] ? d : 'normal';
}

/**
 * Daily: every computer-run state whose turn it is thinks and acts. States take turns on different
 * days (by their place in the list), so one day costs only a handful of thinks.
 */
export function runBots(state) {
  expireOffers(state);
  expireTruces(state);
  if (state.options?.bots === false) return;
  const ids = Object.keys(state.states);
  const player = state.options?.playerStateId ?? null;
  let world = null;
  for (let i = 0; i < ids.length; i++) {
    const id = ids[i], st = state.states[id];
    if (id === player || st.pseudo || st.eliminated) continue;
    const difficulty = difficultyOf(state, id);
    if ((state.day + i) % (st.botThinkDays ?? DIFFICULTY[difficulty].think) !== 0) continue;
    world ??= scanWorld(state);
    const cmds = think(state, id, difficulty, world);
    let changed = false;
    for (const c of cmds) changed = applyCommand(state, c) || changed;
    if (changed) world.armies = null; // armies were hired, split or sent: look again for the next bot
  }
}
