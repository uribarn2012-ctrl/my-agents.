import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { Worker } from 'node:worker_threads';
import { availableParallelism } from 'node:os';
import { createGame, tick, CLASSIC_RULES } from '../src/sim/state.js';
import { botCommands, runBots, difficultyOf, DIFFICULTY } from '../src/sim/bots.js';
import { applyCommand } from '../src/sim/commands.js';
import { wouldAcceptAlliance, wouldAcceptPeace, OFFER_EXPIRY_DAYS, PEACE_MIN_WAR_DAYS } from '../src/sim/botDiplomacy.js';
import { ordersMove, splitArmy, advanceArmies, captureProvince, militiaMax, militiaOf, siegeDays,
  MILITIA_REGEN_DAYS } from '../src/sim/military.js';
import { areAllied, proposeAlliance, isTraitor, canAttack, atWar, truceUntil, inGrace,
  GRACE_DAYS, WAR_DELAY_DAYS, TRUCE_DAYS } from '../src/sim/diplomacy.js';
import { TITLES, REGIONS } from '../src/sim/titles.js';
import { serialize, deserialize } from '../src/sim/save.js';
import { computeIncome } from '../src/sim/economy.js';

const load = p => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const total = u => Object.values(u || {}).reduce((s, n) => s + n, 0);

/**
 * A small world. `layout`: {provinceId: [owner, [land neighbours], terrain?]} (links are made two-way).
 * Every state starts with no gold unless `gold` says otherwise, so a test sees army orders only.
 * Classic rules (no opening peace, no declared wars, no militia) unless `rules: {}` asks for the full game.
 */
const always = v => ({ next: () => v, int: a => a, pick: a => a[0] });
function world(layout, { gold = {}, seed = 1, player = null, traits = {}, difficulty, dice = false, rules = CLASSIC_RULES } = {}) {
  const links = {};
  for (const [id, [, ns]] of Object.entries(layout)) for (const n of ns) { (links[id] ??= new Set()).add(n); (links[n] ??= new Set()).add(id); }
  const owners = [...new Set(Object.values(layout).map(v => v[0]))];
  const g = createGame({
    provinces: Object.entries(layout).map(([id, [owner, , terrain]]) => ({
      id, name: id, owner, terrain: terrain ?? 'plains', landNeighbours: [...(links[id] ?? [])].sort(), seaNeighbours: [],
    })),
    states: owners.map(id => ({ id, name: `ממלכת ${id}`, gold: gold[id] ?? 0, rulerId: `c${id}` })),
    characters: owners.map(id => ({ id: `c${id}`, stateId: id, traits: traits[id] ?? [], birthYear: -80 })),
  }, { ...rules, seed, winPercent: 101, playerStateId: player, ...(difficulty ? { botDifficulty: difficulty } : {}) });
  // Unless a test asks for real dice, the dice never say "blunder": a decision test must not depend on luck.
  if (!dice) g.rng = always(0.99);
  return g;
}

let armySeq = 0;
/** Put an army on the map (and its soldiers on the state's books). */
function place(g, stateId, provinceId, units) {
  const id = `t_${String(++armySeq).padStart(4, '0')}`;
  g.armies[id] = { id, stateId, provinceId, units: { ...units }, generalId: null, targetProvinceId: null, daysLeft: 0 };
  for (const [t, n] of Object.entries(units)) g.states[stateId].units[t] += n;
  return id;
}
const attacks = cmds => cmds.filter(c => c.type === 'attack');
const targets = cmds => [...new Set(attacks(cmds).map(c => c.targetProvinceId))].sort();

function realGame(seed, options = {}, overrides = {}) {
  const map = load('../data/map_52bc.json'), start = load('../data/start_52bc.json');
  const g = createGame({ provinces: map.provinces, states: start.states, characters: start.characters },
    { seed, winPercent: 40, playerStateId: null, ...options });
  for (const [id, d] of Object.entries(overrides)) g.states[id].difficulty = d;
  return g;
}

// ---------------------------------------------------------------- choosing a victim

test('a bot attacks the weakly defended neighbour, not the strong one', () => {
  for (const difficulty of ['normal', 'hard']) {
    // the strong neighbour comes first in every list (id order), so "first found" would be the wrong answer
    const g = world({ a0: ['A', ['b0', 'c0']], b0: ['B', []], c0: ['C', []] });
    place(g, 'A', 'a0', { infantry: 30 });
    place(g, 'B', 'b0', { infantry: 28 });
    place(g, 'C', 'c0', { infantry: 3 });
    const cmds = botCommands(g, 'A', difficulty);
    assert.deepEqual(targets(cmds), ['c0'], `${difficulty}: goes for the weak province only`);
    for (const c of cmds) assert.equal(applyCommand(g, c), true, `${difficulty}: ${c.type} is accepted`);
    assert.ok(Object.values(g.armies).some(a => a.stateId === 'A' && a.targetProvinceId === 'c0'));
  }
});

test('it could beat either neighbour but not both at once: it takes the weaker one', () => {
  for (const difficulty of ['normal', 'hard']) {
    const mk = (b, c) => {
      const g = world({ a0: ['A', ['b0', 'c0']], b0: ['B', []], c0: ['C', []] });
      place(g, 'A', 'a0', { infantry: 30 });
      place(g, 'B', 'b0', { infantry: b });
      place(g, 'C', 'c0', { infantry: c });
      return targets(botCommands(g, 'A', difficulty));
    };
    assert.deepEqual(mk(5, 4), ['c0'], `${difficulty}: the weaker C is the one`);
    assert.deepEqual(mk(4, 5), ['b0'], `${difficulty}: and the other way round`);
  }
});

test('an easy bot blunders: it marches on the nearest province without counting the defenders', () => {
  const g = world({ a0: ['A', ['b0', 'c0']], b0: ['B', []], c0: ['C', []] });
  place(g, 'A', 'a0', { infantry: 30 });
  place(g, 'B', 'b0', { infantry: 28 });
  place(g, 'C', 'c0', { infantry: 3 });
  g.rng = always(0); // the dice say "blunder"
  assert.deepEqual(targets(botCommands(g, 'A', 'easy')), ['b0']);
  g.rng = always(0.99); // no blunder: even the easy bot sees which one is weak
  assert.deepEqual(targets(botCommands(g, 'A', 'easy')), ['c0']);
  g.rng = always(0); // a hard bot never rolls for a blunder
  assert.deepEqual(targets(botCommands(g, 'A', 'hard')), ['c0']);
});

test('nobody is strong enough to beat: the bot stays home instead of throwing its army away', () => {
  const g = world({ a0: ['A', ['b0']], b0: ['B', []] });
  place(g, 'A', 'a0', { infantry: 5 });
  place(g, 'B', 'b0', { infantry: 9 });
  for (const d of ['normal', 'hard']) assert.deepEqual(attacks(botCommands(g, 'A', d)), []);
});

test('terrain counts: cavalry will not charge a mountain it cannot take, infantry will', () => {
  const mk = units => {
    const g = world({ a0: ['A', ['b0']], b0: ['B', [], 'mountains'] });
    place(g, 'A', 'a0', units);
    place(g, 'B', 'b0', { infantry: 4 });
    return targets(botCommands(g, 'A', 'hard'));
  };
  assert.deepEqual(mk({ cavalry: 8 }), [], '8 cavalry are worth little in the mountains');
  assert.deepEqual(mk({ infantry: 16 }), ['b0']);
});

test('rebel-held land next door is retaken first', () => {
  const g = world({ a0: ['A', ['b0', 'r0']], b0: ['B', []], r0: ['rebels', []] });
  g.states.rebels.pseudo = true;
  place(g, 'A', 'a0', { infantry: 12 });
  place(g, 'B', 'b0', { infantry: 3 });
  place(g, 'rebels', 'r0', { infantry: 3 });
  const cmds = attacks(botCommands(g, 'A', 'easy')); // even the one-target bot picks the rebels
  g.rng = always(0.99);
  assert.deepEqual(targets(attacks(botCommands(g, 'A', 'easy'))), ['r0']);
  assert.ok(cmds.length <= 1);
  // and rebels are never asked for an alliance
  for (const d of ['easy', 'normal', 'hard']) assert.ok(!botCommands(g, 'A', d).some(c => c.type === 'proposeAlliance' && c.to === 'rebels'));
});

// ---------------------------------------------------------------- allies

test('two allied bots go for the same province within the window', () => {
  // A and B both touch C's province c1. B alone is too weak for it and would only take the empty d0.
  const mk = () => {
    const g = world({ a0: ['A', ['c1']], b0: ['B', ['c1', 'd0']], c1: ['C', ['c2']], c2: ['C', []], d0: ['D', ['d1']], d1: ['D', []] });
    place(g, 'A', 'a0', { infantry: 40 });
    place(g, 'B', 'b0', { infantry: 12 });
    place(g, 'C', 'c1', { infantry: 6 });
    return g;
  };
  const alone = mk();
  alone.coordination = { lastProposal: { B: 0 } }; // not busy with diplomacy today
  assert.deepEqual(targets(botCommands(alone, 'B', 'normal')), ['d0'], 'alone, B leaves c1 alone');

  const g = mk();
  assert.equal(proposeAlliance(g, 'A', 'B'), true);
  const fromA = botCommands(g, 'A', 'normal');
  assert.ok(fromA.some(c => c.type === 'callToArms' && c.targetProvinceId === 'c1'), 'A tells its ally where it strikes');
  assert.deepEqual(targets(fromA), ['c1']);
  for (const c of fromA) assert.equal(applyCommand(g, c), true);
  assert.deepEqual(g.coordination.calls.A, { provinceId: 'c1', stateId: 'C', day: 0 });
  const fromB = botCommands(g, 'B', 'normal');
  assert.ok(targets(fromB).includes('c1'), 'B joins the attack on c1');
  for (const c of fromB) assert.equal(applyCommand(g, c), true);
  const marching = Object.values(g.armies).filter(a => a.targetProvinceId === 'c1').map(a => a.stateId).sort();
  assert.deepEqual([...new Set(marching)], ['A', 'B']);
});

test('a call to arms is followed for 10 days, then forgotten', () => {
  const mk = age => {
    const g = world({ a0: ['A', ['c1']], b0: ['B', ['c1']], c1: ['C', ['c2']], c2: ['C', []] });
    place(g, 'A', 'a0', { infantry: 40 });
    place(g, 'B', 'b0', { infantry: 12 });
    place(g, 'C', 'c1', { infantry: 6 });
    proposeAlliance(g, 'A', 'B');
    g.day = 50;
    g.coordination = { calls: { A: { provinceId: 'c1', stateId: 'C', day: 50 - age } } };
    return targets(botCommands(g, 'B', 'normal'));
  };
  assert.deepEqual(mk(0), ['c1']);
  assert.deepEqual(mk(10), ['c1']);
  assert.deepEqual(mk(11), []);
  // an easy bot does not coordinate at all
  const g = world({ a0: ['A', ['c1']], b0: ['B', ['c1']], c1: ['C', []] });
  place(g, 'B', 'b0', { infantry: 12 });
  place(g, 'C', 'c1', { infantry: 7 });
  proposeAlliance(g, 'A', 'B');
  g.coordination = { calls: { A: { provinceId: 'c1', stateId: 'C', day: 0 } } };
  g.rng = always(0.99);
  assert.deepEqual(targets(botCommands(g, 'B', 'easy')), []);
});

test('bots never attack an ally, their own land, or across the sea', () => {
  const g = world({ a0: ['A', ['a1', 'b0']], a1: ['A', []], b0: ['B', []], isle: ['C', []] });
  g.provinces.a1.seaNeighbours = ['isle'];
  g.provinces.isle.seaNeighbours = ['a1'];
  place(g, 'A', 'a0', { infantry: 20 });
  proposeAlliance(g, 'A', 'B');
  for (const d of ['easy', 'normal', 'hard']) {
    g.rng = always(0);
    assert.deepEqual(attacks(botCommands(g, 'A', d)), [], d);
  }
});

test('alliances are sought against the giant, and the giant is turned away', () => {
  // G owns 8 of 12 provinces; A, B and C are its small neighbours.
  const layout = { a0: ['A', ['b0', 'g0']], b0: ['B', ['c0', 'g1']], c0: ['C', ['g2']], c1: ['C', ['c0']] };
  for (let i = 0; i < 8; i++) layout[`g${i}`] = ['G', i ? [`g${i - 1}`] : []];
  const g = world(layout);
  const offer = botCommands(g, 'A', 'normal').filter(c => c.type === 'proposeAlliance');
  assert.deepEqual(offer, [{ type: 'proposeAlliance', stateId: 'A', to: 'B' }], 'A asks the neighbour that also borders the giant');
  assert.equal(wouldAcceptAlliance(g, 'A', 'G'), false, 'nobody signs with the giant');
  assert.equal(applyCommand(g, { type: 'proposeAlliance', stateId: 'G', to: 'A' }), false);
  assert.equal(applyCommand(g, offer[0]), true);
  assert.equal(areAllied(g, 'A', 'B'), true);
  assert.equal(g.news.at(-1).kind, 'alliance');
  // no second offer for a while (and none that would just be refused)
  assert.deepEqual(botCommands(g, 'A', 'normal').filter(c => c.type === 'proposeAlliance'), []);
  // a bot that is about to attack you does not sign with you
  const h = world(layout);
  h.coordination = { calls: { B: { provinceId: 'a0', stateId: 'A', day: 0 } } };
  assert.equal(wouldAcceptAlliance(h, 'B', 'A'), false);
});

test('only a hard bot betrays, and only a weak ally that blocks its way', () => {
  const mk = () => {
    const g = world({ a0: ['A', ['a1', 'b0']], a1: ['A', ['c0']], b0: ['B', []], c0: ['C', []] });
    place(g, 'A', 'a0', { infantry: 20 });
    place(g, 'C', 'c0', { infantry: 30 });
    assert.equal(proposeAlliance(g, 'A', 'B'), true);
    g.coordination = { allianceSince: { 'A|B': 0 } };
    return g;
  };
  const breaks = (g, d) => botCommands(g, 'A', d).filter(c => c.type === 'breakAlliance');
  const young = mk();
  young.day = 30;
  assert.deepEqual(breaks(young, 'hard'), [], 'not right after signing');
  const g = mk();
  g.day = 200;
  assert.deepEqual(breaks(g, 'easy'), []);
  assert.deepEqual(breaks(g, 'normal'), []);
  assert.deepEqual(breaks(g, 'hard'), [{ type: 'breakAlliance', stateId: 'A', to: 'B' }]);
  assert.equal(applyCommand(g, breaks(g, 'hard')[0]), true);
  assert.equal(areAllied(g, 'A', 'B'), false);
  assert.equal(isTraitor(g, 'A'), true);
  assert.equal(g.news.at(-1).kind, 'betrayal');
  assert.deepEqual(breaks(g, 'hard'), [], 'nothing left to break');
  assert.ok(targets(botCommands(g, 'A', 'hard')).includes('b0'), 'and then it takes the land');
  // a strong ally is kept
  const s = mk();
  s.day = 200;
  place(s, 'B', 'b0', { infantry: 15 });
  assert.deepEqual(breaks(s, 'hard'), []);
});

// ---------------------------------------------------------------- caution

test('a hard bot does not open a second front it cannot afford; a normal bot walks into it', () => {
  const mk = () => {
    const g = world({ a0: ['A', ['c0', 'd0']], c0: ['C', ['c1']], c1: ['C', []], d0: ['D', []] });
    place(g, 'A', 'a0', { infantry: 12 });
    place(g, 'C', 'c1', { infantry: 14 }); // C is strong, but its border province c0 stands empty
    const d = place(g, 'D', 'd0', { infantry: 6 });
    g.armies[d].targetProvinceId = 'a0'; g.armies[d].daysLeft = 3; // D is already marching on A
    return g;
  };
  assert.deepEqual(targets(botCommands(mk(), 'hard')), []);
  assert.deepEqual(targets(botCommands(mk(), 'normal')), []);
  // not under attack: both take the empty province
  const calm = d => { const g = mk(); for (const a of Object.values(g.armies)) a.targetProvinceId = null; return targets(botCommands(g, 'A', d)); };
  assert.deepEqual(calm('hard'), ['c0']);
  // under attack by a weak raider while facing a strong neighbour: normal still grabs, hard holds everything back
  const mk2 = () => {
    const g = world({ a0: ['A', ['a1']], a1: ['A', ['c0']], a2: ['A', ['a0', 'd0']], c0: ['C', ['c1']], c1: ['C', []], d0: ['D', []] });
    place(g, 'A', 'a1', { infantry: 12 });
    place(g, 'C', 'c1', { infantry: 14 });
    const d = place(g, 'D', 'd0', { infantry: 6 });
    g.armies[d].targetProvinceId = 'a2'; g.armies[d].daysLeft = 3;
    return g;
  };
  assert.deepEqual(targets(botCommands(mk2(), 'A', 'normal')), ['c0']);
  assert.deepEqual(targets(botCommands(mk2(), 'A', 'hard')), []);
});

test('border guards: normal and hard bots leave soldiers behind, most of them facing the strong neighbour', () => {
  const mk = () => {
    const g = world({ a0: ['A', ['a1', 'b0']], a1: ['A', ['c0', 'x0']], b0: ['B', []], c0: ['C', []], x0: ['X', []] });
    place(g, 'A', 'a1', { infantry: 20 });
    place(g, 'C', 'c0', { infantry: 30 });
    return g;
  };
  for (const d of ['normal', 'hard']) {
    const g = mk();
    const cmds = botCommands(g, 'A', d);
    for (const c of cmds) assert.equal(applyCommand(g, c), true);
    const home = Object.values(g.armies).filter(a => a.stateId === 'A' && a.provinceId === 'a1' && !a.targetProvinceId);
    assert.ok(total(home[0]?.units) >= 2, `${d}: guards stay on a1 next to the strong army`);
    assert.ok(Object.values(g.armies).some(a => a.stateId === 'A' && a.targetProvinceId === 'x0'), `${d}: the rest takes the empty province`);
    assert.ok(Object.values(g.armies).some(a => a.stateId === 'A' && a.targetProvinceId === 'a0'), `${d}: and the open border at a0 gets guards too`);
  }
});

test('an army that cannot win where it stands holds; a hard bot pulls back from a hopeless stand', () => {
  const mk = () => {
    const g = world({ a0: ['A', ['a1']], a1: ['A', ['c0']], c0: ['C', []] });
    place(g, 'A', 'a1', { infantry: 4 });
    const c = place(g, 'C', 'c0', { infantry: 30 });
    g.armies[c].targetProvinceId = 'a1'; g.armies[c].daysLeft = 2;
    return g;
  };
  assert.deepEqual(botCommands(mk(), 'A', 'normal').filter(c => c.type === 'move' || c.type === 'attack'), []);
  const moves = botCommands(mk(), 'A', 'hard').filter(c => c.type === 'move');
  assert.equal(moves.length, 1);
  assert.equal(moves[0].targetProvinceId, 'a0');
  // a defence that can be won is held by everybody
  const g = mk();
  place(g, 'A', 'a1', { infantry: 60 });
  assert.deepEqual(botCommands(g, 'A', 'hard').filter(c => c.type === 'move'), []);
});

test('a rebel band about to rise in an empty province: the army next door marches in to meet it', () => {
  const mk = () => {
    const g = world({ a0: ['A', ['a1']], a1: ['A', ['a2']], a2: ['A', []], b0: ['B', []] });
    place(g, 'A', 'a0', { infantry: 20 });
    g.states.rebels = { id: 'rebels', name: 'מורדים', pseudo: true, gold: 0, units: { infantry: 0, cavalry: 0, archers: 0, siege: 0 } };
    const r = place(g, 'rebels', 'a1', { infantry: 6 });
    g.armies[r].targetProvinceId = 'a1'; g.armies[r].daysLeft = 8; // as events.js spawns it
    return g;
  };
  for (const d of ['normal', 'hard']) {
    const g = mk();
    const moves = botCommands(g, 'A', d).filter(c => c.type === 'move');
    assert.equal(moves.length, 1, d);
    assert.equal(moves[0].targetProvinceId, 'a1');
    for (const c of botCommands(g, 'A', d)) applyCommand(g, c);
    for (let i = 0; i < 9; i++) advanceArmies(g);
    assert.equal(g.provinces.a1.owner, 'A', `${d}: the uprising is put down`);
    assert.ok(total(g.states.rebels.units) <= 2, 'the band is broken (the daily clean-up in events.js then removes what is left)');
  }
  const lazy = mk();
  lazy.rng = always(0.99);
  assert.deepEqual(botCommands(lazy, 'A', 'easy').filter(c => c.type === 'move'), [], 'an easy bot lets it happen');
});

// ---------------------------------------------------------------- economy, titles, generals

test('no neighbours, or no gold: nothing to do, returns []', () => {
  const island = world({ a0: ['A', []], b0: ['B', []] }, { gold: { A: 500 } });
  const poor = world({ a0: ['A', ['b0']], b0: ['B', []] });
  for (const d of ['easy', 'normal', 'hard']) {
    assert.deepEqual(botCommands(island, 'A', d), [], `${d}: island`);
    assert.deepEqual(botCommands(poor, 'A', d), [], `${d}: no gold`);
  }
  assert.deepEqual(botCommands(poor, 'nobody', 'hard'), []);
  assert.deepEqual(botCommands(poor, 'A', 'nonsense'), [], 'an unknown difficulty plays as normal');
});

test('hiring: up to the cap, keeping gold back, never into the red', () => {
  const g = world({ a0: ['A', ['b0']], a1: ['A', ['a0']], b0: ['B', []] }, { gold: { A: 100000 } });
  for (let i = 0; i < 20; i++) for (const c of botCommands(g, 'A', 'hard')) assert.equal(applyCommand(g, c), true);
  assert.equal(total(g.states.A.units), 13, 'hard fills the cap (5 + 4 x 2)');
  const e = world({ a0: ['A', ['b0']], a1: ['A', ['a0']], b0: ['B', []] }, { gold: { A: 100000 } });
  e.rng = always(0.99);
  for (let i = 0; i < 20; i++) for (const c of botCommands(e, 'A', 'easy')) applyCommand(e, c);
  assert.equal(total(e.states.A.units), 7, 'easy fills 60% of it');
  assert.deepEqual(Object.keys(e.states.A.units).filter(t => e.states.A.units[t] > 0), ['infantry']);
  // a reserve stays in the treasury
  const p = world({ a0: ['A', ['b0']], b0: ['B', []] }, { gold: { A: 44 } });
  const hire = botCommands(p, 'A', 'normal').find(c => c.type === 'raiseArmy');
  assert.ok(hire.count >= 1);
  applyCommand(p, hire);
  assert.ok(p.states.A.gold >= DIFFICULTY.normal.goldReserve, `gold left: ${p.states.A.gold}`);
  // a year of play: nobody ever hires himself into a loss
  const y = world({ a0: ['A', ['b0']], b0: ['B', ['c0']], c0: ['C', []] }, { gold: { A: 50, B: 50, C: 50 }, difficulty: 'hard', dice: true });
  for (let i = 0; i < 365; i++) {
    const before = Object.fromEntries(Object.values(y.states).map(s => [s.id, total(s.units)]));
    tick(y);
    for (const s of Object.values(y.states)) {
      if (total(s.units) > before[s.id]) assert.ok(computeIncome(y, s.id) > 0 && s.gold >= 0, `day ${y.day}: ${s.id} hired with gold ${s.gold}, income ${computeIncome(y, s.id)}`);
    }
  }
});

test('a hard bot hires what beats the enemy; a normal bot hires a fixed mix', () => {
  const mk = enemy => {
    const g = world({ a0: ['A', ['b0']], a1: ['A', ['a0']], a2: ['A', ['a0']], a3: ['A', ['a0']], b0: ['B', []] }, { gold: { A: 100000 } });
    place(g, 'B', 'b0', enemy);
    for (let i = 0; i < 30; i++) for (const c of botCommands(g, 'A', 'hard')) if (c.type === 'raiseArmy') applyCommand(g, c);
    return g.states.A.units;
  };
  const vsCavalry = mk({ cavalry: 10 }), vsArchers = mk({ archers: 10 });
  assert.ok(vsCavalry.infantry > vsCavalry.cavalry, JSON.stringify(vsCavalry));
  assert.ok(vsArchers.cavalry > vsArchers.infantry, JSON.stringify(vsArchers));
});

test('titles are claimed as soon as they are earned, once', () => {
  const title = TITLES.find(t => t.requires.percentOfRegion);
  const ids = REGIONS[title.requires.percentOfRegion.region];
  const layout = { z0: ['B', []] };
  ids.forEach((id, i) => { layout[id] = ['A', i ? [ids[i - 1]] : ['z0']]; });
  const g = world(layout);
  const claims = () => botCommands(g, 'A', 'easy').filter(c => c.type === 'claimTitle');
  assert.ok(claims().some(c => c.titleId === title.id));
  for (const c of claims()) assert.equal(applyCommand(g, c), true);
  assert.ok(g.states.A.titles.includes(title.id));
  assert.deepEqual(claims(), []);
  assert.ok(g.news.some(n => n.kind === 'title'));
});

test('the ruler leads the biggest army; a cowardly ruler is left at home by normal and hard bots', () => {
  const mk = traits => {
    const g = world({ a0: ['A', ['b0']], b0: ['B', []] }, { traits: { A: traits } });
    place(g, 'A', 'a0', { infantry: 3 });
    place(g, 'B', 'b0', { infantry: 30 });
    return g;
  };
  const brave = mk(['brave']);
  const cmd = botCommands(brave, 'A', 'hard').find(c => c.type === 'appointGeneral');
  assert.equal(cmd.charId, 'cA');
  assert.equal(applyCommand(brave, cmd), true);
  assert.equal(botCommands(brave, 'A', 'hard').filter(c => c.type === 'appointGeneral').length, 0, 'no repeat');
  assert.equal(botCommands(mk(['craven']), 'A', 'hard').filter(c => c.type === 'appointGeneral').length, 0);
  assert.equal(botCommands(mk(['craven']), 'A', 'easy').filter(c => c.type === 'appointGeneral').length, 1);
  // a dead ruler leads nobody
  const dead = mk(['brave']);
  dead.characters.cA.alive = false;
  assert.equal(botCommands(dead, 'A', 'hard').filter(c => c.type === 'appointGeneral').length, 0);
});

// ---------------------------------------------------------------- edge cases

test('eliminated, pseudo and leaderless states', () => {
  const g = world({ a0: ['A', ['b0']], b0: ['B', ['c0']], c0: ['C', []], c1: ['C', ['c0']], c2: ['C', ['c0']], c3: ['C', ['c0']] }, { gold: { A: 500 }, dice: true });
  place(g, 'A', 'a0', { infantry: 40 });
  g.states.B.eliminated = true;
  assert.deepEqual(botCommands(g, 'B', 'hard'), []);
  g.states.B.eliminated = false;
  g.states.B.pseudo = true;
  assert.deepEqual(botCommands(g, 'B', 'hard'), []);
  g.states.B.pseudo = false;
  // an empty throne: the realm still hires and guards, but starts nothing
  g.states.A.leaderless = 200;
  const types = new Set(botCommands(g, 'A', 'hard').map(c => c.type));
  assert.ok(!types.has('attack') && !types.has('proposeAlliance') && !types.has('breakAlliance'), [...types].join());
  g.states.A.leaderless = 0;
  assert.ok(new Set(botCommands(g, 'A', 'hard').map(c => c.type)).has('attack'));
  // a state whose capital and ruler are missing altogether does not crash anybody
  g.states.A.capital = null; g.states.A.rulerId = undefined;
  assert.doesNotThrow(() => botCommands(g, 'A', 'hard'));
  assert.doesNotThrow(() => { for (let i = 0; i < 30; i++) tick(g); });
});

test('applyCommand: every command type works, and bad commands are refused without a throw or a change', () => {
  const g = world({ a0: ['A', ['a1', 'b0']], a1: ['A', ['a2']], a2: ['A', []], b0: ['B', ['c0']], c0: ['C', []], isle: ['A', []], r0: ['rebels', []] },
    { gold: { A: 1000, B: 1000, rebels: 1000 }, traits: { A: ['brave'] }, dice: true });
  g.states.rebels.pseudo = true; // even with gold and land, a rebel band takes no orders
  g.states.dead = { id: 'dead', name: 'x', eliminated: true, gold: 500, units: { infantry: 0, cavalry: 0, archers: 0, siege: 0 } };
  const ok = c => assert.equal(applyCommand(g, c), true, JSON.stringify(c));
  ok({ type: 'raiseArmy', stateId: 'A', unitType: 'infantry', count: 8 });
  ok({ type: 'raiseArmy', stateId: 'B', unitType: 'archers', count: 3 });
  const army = Object.values(g.armies).find(a => a.stateId === 'A').id;
  const theirs = Object.values(g.armies).find(a => a.stateId === 'B').id;
  ok({ type: 'appointGeneral', stateId: 'A', armyId: army, charId: 'cA' });
  ok({ type: 'proposeAlliance', stateId: 'B', to: 'C' });
  ok({ type: 'callToArms', stateId: 'A', targetProvinceId: 'b0' });

  const before = serialize(g);
  const bad = [
    null, undefined, 7, 'attack', [], {}, { type: 'attack' }, { stateId: 'A' }, { type: 'dance', stateId: 'A' },
    { type: 'raiseArmy', stateId: 'nobody', unitType: 'infantry', count: 1 },
    { type: 'raiseArmy', stateId: '__proto__', unitType: 'infantry', count: 1 },
    { type: 'raiseArmy', stateId: 'dead', unitType: 'infantry', count: 1 },
    { type: 'raiseArmy', stateId: 'rebels', unitType: 'infantry', count: 1 },
    { type: 'claimTitle', stateId: 'rebels', titleId: TITLES[0].id },
    { type: 'callToArms', stateId: 'rebels', targetProvinceId: 'a0' },
    { type: 'callToArms', stateId: 'dead', targetProvinceId: 'a0' },
    { type: 'raiseArmy', stateId: 'A', unitType: 'dragons', count: 1 },
    { type: 'raiseArmy', stateId: 'A', unitType: 'infantry', count: -3 },
    { type: 'raiseArmy', stateId: 'A', unitType: 'infantry', count: 1.5 },
    { type: 'raiseArmy', stateId: 'A', unitType: 'infantry', count: 500 },
    { type: 'raiseArmy', stateId: 'A' },
    { type: 'attack', stateId: 'A', armyId: 'nope', targetProvinceId: 'b0' },
    { type: 'attack', stateId: 'A', armyId: theirs, targetProvinceId: 'c0' },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'c0' },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'a1' },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'isle' },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'atlantis' },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: '__proto__' },
    { type: 'attack', stateId: 'A', armyId: army },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0', units: { infantry: 99 } },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0', units: { infantry: -1 } },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0', units: { cavalry: 1 } },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0', units: {} },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0', units: 'all' },
    { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'c0', units: { infantry: 2 } },
    { type: 'attack', stateId: 'B', armyId: theirs, targetProvinceId: 'c0' },
    { type: 'move', stateId: 'A', armyId: army, targetProvinceId: 'b0' },
    { type: 'move', stateId: 'A', armyId: army, targetProvinceId: 'a2' },
    { type: 'move', stateId: 'A', armyId: army, targetProvinceId: 'a1', route: ['b0'] },
    { type: 'move', stateId: 'A', armyId: army, targetProvinceId: 'a1', route: 'a2' },
    { type: 'move', stateId: 'A', armyId: army, targetProvinceId: 'a1', units: { infantry: 2 }, route: ['isle'] },
    { type: 'appointGeneral', stateId: 'A', armyId: army, charId: 'cA' },
    { type: 'appointGeneral', stateId: 'A', armyId: army, charId: 'cB' },
    { type: 'appointGeneral', stateId: 'A', armyId: army, charId: 'ghost' },
    { type: 'appointGeneral', stateId: 'A', armyId: theirs, charId: 'cA' },
    { type: 'appointGeneral', stateId: 'A', armyId: 'nope', charId: null },
    { type: 'proposeAlliance', stateId: 'A', to: 'A' },
    { type: 'proposeAlliance', stateId: 'A', to: 'rebels' },
    { type: 'proposeAlliance', stateId: 'A', to: 'dead' },
    { type: 'proposeAlliance', stateId: 'A', to: 'nobody' },
    { type: 'proposeAlliance', stateId: 'A' },
    { type: 'proposeAlliance', stateId: 'B', to: 'C' },
    { type: 'respondAlliance', stateId: 'A', from: 'B', accept: true },
    { type: 'breakAlliance', stateId: 'A', to: 'B' },
    { type: 'breakAlliance', stateId: 'A' },
    { type: 'claimTitle', stateId: 'A', titleId: TITLES[0].id },
    { type: 'claimTitle', stateId: 'A', titleId: 'emperor_of_mars' },
    { type: 'claimTitle', stateId: 'A' },
    { type: 'callToArms', stateId: 'A', targetProvinceId: 'a1' },
    { type: 'callToArms', stateId: 'A', targetProvinceId: 'atlantis' },
    { type: 'callToArms', stateId: 'A', targetProvinceId: 'b0' },
    { type: 'callToArms', stateId: 'B', targetProvinceId: 'c0' },
  ];
  for (const c of bad) {
    let result;
    assert.doesNotThrow(() => { result = applyCommand(g, c); }, JSON.stringify(c));
    assert.equal(result, false, JSON.stringify(c));
    assert.equal(serialize(g), before, `state changed by ${JSON.stringify(c)}`);
  }
  assert.equal(applyCommand(null, { type: 'raiseArmy', stateId: 'A' }), false);

  // sending a part of an army splits it; the rest stays
  ok({ type: 'move', stateId: 'A', armyId: army, targetProvinceId: 'a1', route: ['a2'], units: { infantry: 3 } });
  ok({ type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0', units: { infantry: 2 } });
  assert.equal(g.armies[army].units.infantry, 3);
  assert.equal(g.armies[army].targetProvinceId, null);
  assert.equal(Object.values(g.armies).filter(a => a.stateId === 'A').length, 3);
  assert.equal(total(g.states.A.units), 8, 'splitting creates no soldiers');
  for (let i = 0; i < 8; i++) advanceArmies(g);
  assert.ok(Object.values(g.armies).some(a => a.stateId === 'A' && a.provinceId === 'a2' && a.units.infantry === 3 && !a.targetProvinceId), 'the column walked a1 -> a2');
  ok({ type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0' });
  assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0' }), false, 'an army on the march takes no new order');
  ok({ type: 'appointGeneral', stateId: 'A', armyId: army, charId: null });
  ok({ type: 'breakAlliance', stateId: 'B', to: 'C' });
  assert.ok(g.stats.attack >= 2 && g.stats.raiseArmy === 2 && g.stats.breakAlliance === 1);
  assert.doesNotThrow(() => deserialize(serialize(g)));
});

test('an offer to the player waits for his answer; the bot does not nag', () => {
  const layout = { a0: ['A', ['b0', 'g0']], b0: ['B', ['g1']] };
  for (let i = 0; i < 8; i++) layout[`g${i}`] = ['G', i ? [`g${i - 1}`] : []];
  const g = world(layout, { player: 'B' });
  const offer = botCommands(g, 'A', 'normal').find(c => c.type === 'proposeAlliance');
  assert.equal(offer.to, 'B');
  assert.equal(applyCommand(g, offer), true);
  assert.equal(areAllied(g, 'A', 'B'), false, 'not signed until the player says yes');
  assert.deepEqual(g.coordination.pending, [{ kind: 'alliance', from: 'A', to: 'B', day: 0 }]);
  assert.equal(applyCommand(g, offer), false, 'no duplicate offer');
  assert.equal(botCommands(g, 'A', 'normal').some(c => c.type === 'proposeAlliance'), false);
  assert.equal(applyCommand(g, { type: 'respondAlliance', stateId: 'B', from: 'A', accept: true }), true);
  assert.equal(areAllied(g, 'A', 'B'), true);
  assert.deepEqual(g.coordination.pending, []);
});

test('marching through your own land: multi-step routes, joining an army at the end, splitting', () => {
  const g = world({ a0: ['A', ['a1']], a1: ['A', ['a2']], a2: ['A', ['b0']], b0: ['B', []] });
  const x = place(g, 'A', 'a0', { infantry: 6, cavalry: 2 });
  const y = place(g, 'A', 'a2', { infantry: 1 });
  assert.equal(ordersMove(g, x, 'a2'), false, 'not a neighbour');
  assert.equal(ordersMove(g, x, 'a1', ['b0']), false, 'a route may not leave your land');
  assert.equal(splitArmy(g, x, { infantry: 6, cavalry: 2 }), null, 'somebody must stay');
  assert.equal(splitArmy(g, x, { infantry: 7 }), null);
  const part = splitArmy(g, x, { infantry: 2 });
  assert.deepEqual(g.armies[part].units, { infantry: 2 });
  assert.deepEqual(g.armies[x].units, { infantry: 4, cavalry: 2 });
  assert.equal(ordersMove(g, x, 'a1', ['a2']), true);
  for (let i = 0; i < 3; i++) advanceArmies(g);
  assert.equal(g.armies[x].provinceId, 'a1');
  assert.equal(g.armies[x].targetProvinceId, 'a2', 'keeps walking');
  for (let i = 0; i < 3; i++) advanceArmies(g);
  assert.equal(g.armies[x], undefined, 'joined the army that stood on a2');
  assert.deepEqual(g.armies[y].units, { infantry: 5, cavalry: 2 });
  assert.equal(total(g.states.A.units), 9, 'nobody got lost on the way');
});

// ---------------------------------------------------------------- the daily run

test('runBots: the player is left alone, states take turns, difficulty can be set per state', () => {
  const layout = {};
  const ids = 'ABCDEFGHIJ'.split('');
  ids.forEach((id, i) => { layout[`p${i}`] = [id, i ? [`p${i - 1}`] : []]; });
  const gold = Object.fromEntries(ids.map(id => [id, 200]));
  const g = world(layout, { gold, player: 'A', dice: true });
  g.states.J.difficulty = 'hard';
  assert.equal(difficultyOf(g, 'J'), 'hard');
  assert.equal(difficultyOf(g, 'B'), 'normal');
  g.states.I.difficulty = 'silly';
  assert.equal(difficultyOf(g, 'I'), 'normal');
  const firstDay = {};
  for (let d = 1; d <= 14; d++) {
    tick(g);
    for (const id of ids) if (firstDay[id] === undefined && total(g.states[id].units) > 0) firstDay[id] = g.day;
  }
  assert.equal(firstDay.A, undefined, 'the player hires his own soldiers');
  assert.equal(total(g.states.A.units), 0);
  ids.slice(1, 9).forEach(id => {
    const i = ids.indexOf(id);
    assert.equal((firstDay[id] + i) % DIFFICULTY.normal.think, 0, `${id} acts on its own days (first on day ${firstDay[id]})`);
  });
  assert.ok(new Set(Object.values(firstDay)).size >= 4, 'not everybody thinks on the same day');
  assert.ok(firstDay.J <= 2, 'a hard bot thinks every other day');
  // bots can be switched off altogether
  const still = world(layout, { gold, dice: true });
  still.options.bots = false;
  for (let d = 0; d < 30; d++) tick(still);
  assert.equal(Object.keys(still.armies).length, 0);
  assert.doesNotThrow(() => runBots(still));
});

test('bots never send a command that is refused (300 days, small world, all three levels)', () => {
  for (const difficulty of ['easy', 'normal', 'hard']) {
    const layout = {};
    const owners = 'ABCDEF'.split('');
    for (let i = 0; i < 24; i++) {
      const ns = [];
      if (i % 6) ns.push(`p${i - 1}`);
      if (i >= 6) ns.push(`p${i - 6}`);
      layout[`p${i}`] = [owners[Math.floor(i / 4)], ns, ['plains', 'hills', 'mountains', 'forest'][i % 4]];
    }
    const g = world(layout, { gold: Object.fromEntries(owners.map(o => [o, 100])), seed: 3, dice: true });
    g.options.bots = false; // drive the bots by hand so every answer can be checked
    let sent = 0;
    for (let d = 0; d < 300; d++) {
      tick(g);
      for (const id of owners) {
        if (g.states[id].eliminated) continue;
        for (const c of botCommands(g, id, difficulty)) {
          sent += 1;
          assert.equal(applyCommand(g, c), true, `${difficulty} day ${g.day}: refused ${JSON.stringify(c)}`);
        }
      }
    }
    assert.ok(sent > 20, `${difficulty}: ${sent} commands`);
  }
});

// ---------------------------------------------------------------- the full rules: militia, sieges, declared wars, truces

const FULL = {};                                              // every rule on, as in a real game
const DEFENCE_ONLY = { graceDays: 0, warDeclaration: false }; // militia and sieges, no paperwork
const days = (g, n) => { for (let i = 0; i < n; i++) { g.day += 1; advanceArmies(g); } };

test('one soldier never takes a province: the militia must be beaten, then the place besieged; militia grows back', () => {
  const g = world({ a0: ['A', ['b1']], b0: ['B', ['b1']], b1: ['B', []] }, { rules: DEFENCE_ONLY, dice: true });
  assert.equal(militiaMax(g, g.provinces.b1), 3);
  assert.equal(militiaMax(g, g.provinces.b0), 7, 'the capital has more');
  const scout = place(g, 'A', 'a0', { infantry: 1 });
  assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: scout, targetProvinceId: 'b1' }), true);
  days(g, 30);
  assert.equal(g.provinces.b1.owner, 'B', 'an empty province is not free land');
  assert.ok(!g.armies[scout] || total(g.armies[scout].units) === 0 || g.armies[scout].provinceId === 'a0');

  const host = place(g, 'A', 'a0', { infantry: 20 });
  assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: host, targetProvinceId: 'b1' }), true);
  let siegeBegan = null, fell = null;
  for (let i = 0; i < 40 && fell === null; i++) {
    days(g, 1);
    if (siegeBegan === null && g.armies[host].sieging) {
      siegeBegan = g.day;
      assert.equal(g.provinces.b1.owner, 'B', 'beating the militia is not yet taking the province');
      assert.equal(g.provinces.b1.militia, 0);
    }
    if (g.provinces.b1.owner === 'A') fell = g.day;
  }
  assert.ok(siegeBegan !== null && fell !== null, 'the big army gets in');
  assert.equal(fell - siegeBegan, siegeDays(g, { stateId: 'A', units: { infantry: 20 } }, { id: 'x', owner: 'B', terrain: 'plains' }));
  assert.ok(total(g.armies[host].units) < 20, 'the militia took some of them with it');
  assert.equal(militiaOf(g, g.provinces.b1), 0, 'a freshly taken province has no militia yet');
  days(g, MILITIA_REGEN_DAYS * 2);
  const half = militiaOf(g, g.provinces.b1);
  assert.ok(half > 0 && half < 3, `militia is growing back (${half})`);
  days(g, MILITIA_REGEN_DAYS * 3);
  assert.equal(militiaOf(g, g.provinces.b1), 3);
  assert.equal(g.provinces.b1.militia, undefined, 'full again: nothing extra kept in the save');
  assert.doesNotThrow(() => deserialize(serialize(g)));
});

test('sieges: longer for mountains and capitals, shorter with siege engines, never under a day; rebels do not besiege', () => {
  const g = world({ a0: ['A', ['b0']], b0: ['B', ['b1', 'b2']], b1: ['B', []], b2: ['B', [], 'mountains'], r0: ['rebels', ['b1']] }, { rules: DEFENCE_ONLY });
  g.states.rebels.pseudo = true;
  const inf = { stateId: 'A', units: { infantry: 10 } };
  const plain = siegeDays(g, inf, g.provinces.b1);
  assert.ok(plain >= 2);
  assert.ok(siegeDays(g, inf, g.provinces.b2) > plain, 'mountains');
  assert.ok(siegeDays(g, inf, g.provinces.b0) > plain, 'capital');
  assert.ok(siegeDays(g, { stateId: 'A', units: { infantry: 10, siege: 4 } }, g.provinces.b1) < plain, 'siege engines');
  assert.equal(siegeDays(g, { stateId: 'A', units: { siege: 400 } }, g.provinces.b1), 1);
  assert.equal(siegeDays(g, { stateId: 'rebels', units: { infantry: 10 } }, g.provinces.b1), 0);
  assert.equal(militiaMax(g, g.provinces.r0), 0, 'rebel land has no militia');
  g.provinces.b1.development = 6;
  assert.equal(militiaMax(g, g.provinces.b1), 8, 'a rich province has more men to call up');
  assert.equal(siegeDays({ ...g, options: { ...g.options, provinceDefence: false } }, inf, g.provinces.b0), 0);
});

test('every state starts with an army in its capital, sized to its land', () => {
  const g = realGame(1);
  const land = {};
  for (const p of Object.values(g.provinces)) land[p.owner] = (land[p.owner] || 0) + 1;
  for (const s of Object.values(g.states)) {
    if (s.pseudo || !land[s.id]) continue;
    const mine = Object.values(g.armies).filter(a => a.stateId === s.id);
    assert.equal(mine.length, 1, `${s.id} has one army`);
    assert.equal(mine[0].provinceId, s.capital, `${s.id}: in the capital`);
    const n = total(mine[0].units);
    assert.equal(n, total(s.units), `${s.id}: the army is what the books say`);
    assert.ok(n >= 3 && n <= 5 + 4 * land[s.id], `${s.id}: ${n} soldiers for ${land[s.id]} provinces`);
  }
  assert.ok(total(g.states.rome.units) > 5 * total(g.states.numidia.units));
});

test('the opening peace: nobody attacks or declares war before day 180, except on rebels', () => {
  const g = world({ a0: ['A', ['b0', 'r0']], b0: ['B', []], r0: ['rebels', []] }, { rules: FULL });
  g.states.rebels.pseudo = true;
  const army = place(g, 'A', 'a0', { infantry: 30 });
  assert.equal(inGrace(g), true);
  assert.equal(canAttack(g, 'A', 'B'), false);
  assert.equal(canAttack(g, 'A', 'rebels'), true);
  const before = serialize(g);
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), false);
  assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0' }), false);
  assert.equal(serialize(g), before, 'refused commands change nothing');
  for (const d of ['easy', 'normal', 'hard']) {
    const cmds = botCommands(g, 'A', d);
    assert.ok(!cmds.some(c => c.type === 'declareWar' || (c.type === 'attack' && c.targetProvinceId === 'b0')), `${d} keeps the peace`);
  }
  g.day = GRACE_DAYS - 1;
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), false);
  g.day = GRACE_DAYS;
  assert.equal(inGrace(g), false);
  assert.equal(canAttack(g, 'A', 'B'), false, 'still no war');
});

test('war must be declared, and the first blow waits a few days', () => {
  const g = world({ a0: ['A', ['b0']], b0: ['B', []] }, { rules: FULL });
  g.day = GRACE_DAYS;
  const army = place(g, 'A', 'a0', { infantry: 30 });
  assert.equal(atWar(g, 'A', 'B'), false);
  assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0' }), false, 'no war, no attack');
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), true);
  assert.equal(atWar(g, 'A', 'B'), true);
  assert.equal(atWar(g, 'B', 'A'), true);
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'B', to: 'A' }), false, 'already at war');
  assert.equal(g.news.at(-1).kind, 'war');
  assert.equal(canAttack(g, 'A', 'B'), false);
  assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0' }), false, 'the herald has not arrived yet');
  g.day += WAR_DELAY_DAYS;
  assert.equal(canAttack(g, 'A', 'B'), true);
  assert.equal(canAttack(g, 'B', 'A'), true, 'the defender may strike back');
  assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: army, targetProvinceId: 'b0' }), true);
  assert.equal(JSON.parse(JSON.stringify(g.wars))['A|B'].by, 'A');
});

test('a bot declares war on the neighbour it can beat, waits out the delay, then attacks', () => {
  for (const difficulty of ['normal', 'hard']) {
    const g = world({ a0: ['A', ['b0', 'c0']], b0: ['B', []], c0: ['C', []] }, { rules: FULL });
    g.day = GRACE_DAYS;
    place(g, 'A', 'a0', { infantry: 40 });
    place(g, 'B', 'b0', { infantry: 30 });
    place(g, 'C', 'c0', { infantry: 2 });
    const cmds = botCommands(g, 'A', difficulty);
    assert.deepEqual(cmds.filter(c => c.type === 'declareWar').map(c => c.to), ['C'], `${difficulty}: the weak one`);
    assert.deepEqual(attacks(cmds), [], `${difficulty}: no attack before the war is on`);
    for (const c of cmds) assert.equal(applyCommand(g, c), true);
    assert.deepEqual(attacks(botCommands(g, 'A', difficulty)), []);
    g.day += WAR_DELAY_DAYS;
    assert.deepEqual(targets(botCommands(g, 'A', difficulty)), ['c0'], `${difficulty}: now it marches`);
  }
});

test('peace: a truce follows, a bot agrees when it is not winning, and losing a third of the land ends the war', () => {
  const layout = { a0: ['A', ['b0']], b0: ['B', ['b1']], b1: ['B', ['b2']], b2: ['B', []] };
  const g = world(layout, { rules: FULL, dice: true });
  g.day = GRACE_DAYS;
  place(g, 'A', 'a0', { infantry: 30 });
  assert.equal(applyCommand(g, { type: 'offerPeace', stateId: 'B', to: 'A' }), false, 'no war to end');
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), true);
  assert.equal(wouldAcceptPeace(g, 'A', 'B'), false, 'too early');
  g.day += PEACE_MIN_WAR_DAYS;
  assert.equal(wouldAcceptPeace(g, 'A', 'B'), false, 'the stronger side wants to go on');
  assert.equal(applyCommand(g, { type: 'offerPeace', stateId: 'B', to: 'A' }), false);
  assert.equal(g.coordination?.lastPeaceOffer?.B, undefined, 'a refused offer starts no waiting time');
  assert.equal(wouldAcceptPeace(g, 'B', 'A'), true, 'the weaker side is glad to stop');
  assert.equal(applyCommand(g, { type: 'offerPeace', stateId: 'A', to: 'B' }), true);
  assert.equal(atWar(g, 'A', 'B'), false);
  assert.equal(truceUntil(g, 'A', 'B'), g.day + TRUCE_DAYS);
  assert.equal(truceUntil(g, 'B', 'A'), g.day + TRUCE_DAYS);
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), false, 'a truce holds');
  assert.equal(canAttack(g, 'A', 'B'), false);
  assert.ok(!botCommands(g, 'A', 'hard').some(c => c.type === 'declareWar'), 'bots respect it too');
  const saved = deserialize(serialize(g));
  assert.equal(truceUntil(saved, 'A', 'B'), g.day + TRUCE_DAYS, 'the truce is in the save');
  g.day += TRUCE_DAYS;
  assert.equal(truceUntil(g, 'A', 'B'), 0);
  // second war: B had 3 provinces, so losing 2 of them (more than a third) ends it by itself
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), true);
  captureProvince(g, 'b0', 'A');
  assert.equal(atWar(g, 'A', 'B'), true);
  captureProvince(g, 'b1', 'A');
  assert.equal(atWar(g, 'A', 'B'), false, 'enough land lost: the war is over');
  assert.equal(truceUntil(g, 'A', 'B'), g.day + TRUCE_DAYS);
  assert.equal(g.provinces.b2.owner, 'B', 'the loser lives on');
});

test('a losing bot asks for peace; an offer to the player waits on his desk', () => {
  const layout = { a0: ['A', ['b0']], a1: ['A', ['a0']], b0: ['B', []] };
  const g = world(layout, { rules: FULL, player: 'A' });
  g.day = GRACE_DAYS;
  place(g, 'A', 'a0', { infantry: 40 });
  place(g, 'B', 'b0', { infantry: 5 });
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), true);
  g.day += PEACE_MIN_WAR_DAYS;
  const offer = botCommands(g, 'B', 'normal').find(c => c.type === 'offerPeace');
  assert.deepEqual(offer, { type: 'offerPeace', stateId: 'B', to: 'A' });
  assert.equal(applyCommand(g, offer), true);
  assert.equal(atWar(g, 'A', 'B'), true, 'the player has not answered');
  assert.deepEqual(g.coordination.pending, [{ kind: 'peace', from: 'B', to: 'A', day: g.day }]);
  assert.ok(!botCommands(g, 'B', 'normal').some(c => c.type === 'offerPeace'), 'no nagging');
  assert.equal(applyCommand(g, { type: 'respondPeace', stateId: 'A', from: 'B', accept: true }), true);
  assert.equal(atWar(g, 'A', 'B'), false);
  assert.ok(truceUntil(g, 'A', 'B') > g.day);
  assert.equal(applyCommand(g, { type: 'respondPeace', stateId: 'A', from: 'B', accept: true }), false, 'nothing left to answer');
});

test('an unanswered offer to the player is withdrawn after 30 days and the bot may ask again', () => {
  const layout = { a0: ['A', ['b0', 'g0']], b0: ['B', ['g1']] };
  for (let i = 0; i < 8; i++) layout[`g${i}`] = ['G', i ? [`g${i - 1}`] : []];
  const g = world(layout, { player: 'B' });
  const offer = botCommands(g, 'A', 'normal').find(c => c.type === 'proposeAlliance');
  assert.equal(applyCommand(g, offer), true);
  assert.equal(g.coordination.lastProposal.A, 0, 'the waiting time starts when the offer goes out');
  g.day = OFFER_EXPIRY_DAYS - 1;
  runBots(g);
  assert.equal(g.coordination.pending.length, 1, 'still on the desk');
  g.day = OFFER_EXPIRY_DAYS;
  runBots(g);
  assert.ok(!g.coordination.pending.some(p => p.day === 0), 'the old offer is gone');
  assert.equal(applyCommand(g, { type: 'respondAlliance', stateId: 'B', from: 'A', accept: true }) && g.coordination.pending.length === 0
    && g.coordination.lastProposal.A === 0, false, 'an expired offer cannot be accepted');
  // a refused proposal starts no waiting time
  const h = world({ a0: ['A', ['b0']], b0: ['B', []] });
  h.states.B.leaderless = 50; // nobody there to sign
  assert.equal(applyCommand(h, { type: 'proposeAlliance', stateId: 'A', to: 'B' }), false);
  assert.equal(h.coordination?.lastProposal?.A, undefined);
});

test('militia counts when a bot weighs a target: an undefended province is no longer a free lunch', () => {
  const layout = { a0: ['A', ['b0']], b0: ['B', []] };
  const open = world(layout);                                 // classic rules: empty means free
  place(open, 'A', 'a0', { infantry: 6 });
  assert.deepEqual(targets(botCommands(open, 'A', 'hard')), ['b0']);
  const held = world(layout, { rules: DEFENCE_ONLY });        // 7 militia behind the walls of a capital
  place(held, 'A', 'a0', { infantry: 6 });
  assert.deepEqual(targets(botCommands(held, 'A', 'hard')), [], 'six men do not storm a defended capital');
  const strong = world(layout, { rules: DEFENCE_ONLY });
  place(strong, 'A', 'a0', { infantry: 30 });
  assert.deepEqual(targets(botCommands(strong, 'A', 'hard')), ['b0']);
});

test('an empty throne: the realm still hires and marches to meet an attack, it only starts nothing', () => {
  const g = world({ a0: ['A', ['a1', 'c0']], a1: ['A', ['b0']], b0: ['B', []], c0: ['C', []] }, { gold: { A: 300 } });
  place(g, 'A', 'a0', { infantry: 9 });
  const band = place(g, 'B', 'b0', { infantry: 3 });
  place(g, 'C', 'c0', { infantry: 1 });
  g.states.A.leaderless = 100;
  for (const difficulty of ['normal', 'hard']) {
    const idle = botCommands(g, 'A', difficulty);
    assert.deepEqual(attacks(idle), [], `${difficulty}: no attack of choice, even on the weak C`);
    assert.ok(!idle.some(c => ['declareWar', 'proposeAlliance', 'breakAlliance', 'offerPeace'].includes(c.type)));
    assert.ok(idle.some(c => c.type === 'raiseArmy'), `${difficulty}: it still hires`);
  }
  g.armies[band].targetProvinceId = 'a1'; g.armies[band].daysLeft = 9; // B marches on our empty province
  const cmds = botCommands(g, 'A', 'hard');
  const rescue = cmds.find(c => c.type === 'move' && c.targetProvinceId === 'a1');
  assert.ok(rescue, `the army goes to meet them: ${JSON.stringify(cmds)}`);
  assert.deepEqual(attacks(cmds), []);
  for (const c of cmds) assert.equal(applyCommand(g, c), true, `${c.type} is legal`);
  assert.ok(Object.values(g.armies).some(a => a.stateId === 'A' && a.targetProvinceId === 'a1'));
});

test('a besieger beaten in the field loses its siege: no free capture next time', () => {
  const g = world({ a0: ['A', ['b1', 'b2']], b0: ['B', ['b1', 'b2']], b1: ['B', []], b2: ['B', []] }, { rules: DEFENCE_ONLY, dice: true });
  const host = place(g, 'A', 'a0', { infantry: 20 });
  assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: host, targetProvinceId: 'b1' }), true);
  for (let i = 0; i < 20 && !g.armies[host].sieging; i++) days(g, 1);
  assert.equal(g.armies[host].sieging, true);
  assert.equal(g.armies[host].siegeOwner, 'B');
  // B's main army falls on the besiegers' camp: A is beaten and thrown back (in this engine: it stays home)
  const relief = place(g, 'B', 'b0', { infantry: 60 });
  g.armies[relief].targetProvinceId = 'a0'; g.armies[relief].daysLeft = 1;
  days(g, 1);
  const a = Object.values(g.armies).find(x => x.stateId === 'A');
  if (a) {
    assert.equal(a.sieging, undefined, 'the flag does not survive the defeat');
    assert.equal(a.siegeOwner, undefined);
  }
  // the safety net: any new order drops a siege flag, so the militia of b2 is always fought
  const g2 = world({ a0: ['A', ['b1', 'b2', 'a1']], a1: ['A', []], b0: ['B', ['b1', 'b2']], b1: ['B', []], b2: ['B', []] }, { rules: DEFENCE_ONLY, dice: true });
  const h = place(g2, 'A', 'a0', { infantry: 9 });
  g2.armies[h].sieging = true; g2.armies[h].siegeOwner = 'B';   // a stale flag, as the old bug left it
  assert.equal(applyCommand(g2, { type: 'attack', stateId: 'A', armyId: h, targetProvinceId: 'b2' }), true);
  assert.equal(g2.armies[h].sieging, undefined);
  let arrived = null;
  for (let i = 0; i < 10 && arrived === null; i++) { days(g2, 1); if (g2.armies[h]?.sieging || g2.provinces.b2.militia !== undefined) arrived = g2.day; }
  assert.ok(arrived !== null);
  assert.equal(g2.provinces.b2.owner, 'B', 'not taken on arrival');
  assert.ok(total(g2.armies[h].units) < 9, 'the militia was fought');
  g2.armies[h].targetProvinceId = null; g2.armies[h].daysLeft = 0; g2.armies[h].sieging = true;
  assert.equal(applyCommand(g2, { type: 'move', stateId: 'A', armyId: h, targetProvinceId: 'a1' }), true);
  assert.equal(g2.armies[h].sieging, undefined, 'a march order drops it too');
});

test('a siege only counts against the owner it was laid against', () => {
  const mk = () => {
    const g = world({ a0: ['A', ['b1']], b0: ['B', ['b1']], b1: ['B', ['c0']], c0: ['C', []] }, { rules: { graceDays: 0 }, dice: true });
    const host = place(g, 'A', 'a0', { infantry: 30 });
    assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), true);
    g.day += WAR_DELAY_DAYS;
    assert.equal(applyCommand(g, { type: 'attack', stateId: 'A', armyId: host, targetProvinceId: 'b1' }), true);
    for (let i = 0; i < 20 && !g.armies[host].sieging; i++) days(g, 1);
    assert.equal(g.armies[host].sieging, true);
    captureProvince(g, 'b1', 'C');                              // a third state slips in during the siege
    delete g.provinces.b1.militia;                              // and mans the walls
    return { g, host };
  };
  // not at war with the new owner: the siege is called off
  const one = mk();
  const men = total(one.g.armies[one.host].units);
  days(one.g, 20);
  assert.equal(one.g.provinces.b1.owner, 'C');
  assert.equal(one.g.armies[one.host].sieging, undefined);
  assert.equal(one.g.armies[one.host].provinceId, 'a0');
  assert.equal(total(one.g.armies[one.host].units), men, 'and nobody was hurt');
  // at war with the new owner too: everything starts again - his militia first, then a fresh siege
  const two = mk();
  assert.equal(applyCommand(two.g, { type: 'declareWar', stateId: 'A', to: 'C' }), true);
  two.g.armies[two.host].daysLeft += WAR_DELAY_DAYS;            // the war is on by the time the old siege would end
  const before = total(two.g.armies[two.host].units);
  let restarted = false;
  for (let i = 0; i < 12 && !restarted; i++) {
    days(two.g, 1);
    if (two.g.provinces.b1.militia === 0 && two.g.armies[two.host].sieging) restarted = true;
    else assert.equal(two.g.provinces.b1.owner, 'C', 'no free capture');
  }
  assert.ok(restarted, 'a new siege against C');
  assert.equal(two.g.armies[two.host].siegeOwner, 'C');
  assert.ok(total(two.g.armies[two.host].units) < before, 'C\'s militia was fought');
  days(two.g, 10);
  assert.equal(two.g.provinces.b1.owner, 'A');
});

test('offers on the player\'s desk: no alliance with an enemy, nothing lost by a failed signature, no peace offer after the war', () => {
  const layout = { a0: ['A', ['b0', 'g0']], b0: ['B', ['g1']] };
  for (let i = 0; i < 8; i++) layout[`g${i}`] = ['G', i ? [`g${i - 1}`] : []];
  // 1. an alliance offer is withdrawn when the two go to war
  const g = world(layout, { player: 'B', rules: { graceDays: 0 } });
  assert.equal(applyCommand(g, { type: 'proposeAlliance', stateId: 'A', to: 'B' }), true);
  assert.equal(g.coordination.pending.length, 1);
  assert.equal(applyCommand(g, { type: 'declareWar', stateId: 'A', to: 'B' }), true);
  assert.deepEqual(g.coordination.pending, [], 'the offer left with the herald');
  assert.equal(applyCommand(g, { type: 'respondAlliance', stateId: 'B', from: 'A', accept: true }), false);
  assert.equal(applyCommand(g, { type: 'proposeAlliance', stateId: 'A', to: 'B' }), false, 'no new offer in wartime');
  assert.equal(proposeAlliance(g, 'A', 'B'), false);
  assert.equal(areAllied(g, 'A', 'B'), false);
  assert.equal(atWar(g, 'A', 'B'), true);
  // 2. a signature that fails leaves the offer on the desk and the world unchanged
  const h = world(layout, { player: 'B', dice: true });
  assert.equal(applyCommand(h, { type: 'proposeAlliance', stateId: 'A', to: 'B' }), true);
  h.states.A.traitorUntil = undefined;
  const stolen = h.alliances; h.alliances = ['A|B'];             // already allied by some other road: signing must fail
  const snap = serialize(h);
  assert.equal(applyCommand(h, { type: 'respondAlliance', stateId: 'B', from: 'A', accept: true }), false);
  assert.equal(serialize(h), snap, 'refused = unchanged');
  h.alliances = stolen;
  assert.equal(applyCommand(h, { type: 'respondAlliance', stateId: 'B', from: 'A', accept: true }), true, 'and it can still be accepted');
  assert.deepEqual(h.coordination.pending, []);
  // 3. a peace offer disappears when the war ends another way
  const k = world({ a0: ['A', ['b0']], a1: ['A', ['a0']], b0: ['B', ['b1']], b1: ['B', ['b2']], b2: ['B', []] }, { rules: { graceDays: 0 }, player: 'A', dice: true });
  assert.equal(applyCommand(k, { type: 'declareWar', stateId: 'A', to: 'B' }), true);
  assert.equal(applyCommand(k, { type: 'offerPeace', stateId: 'B', to: 'A' }), true);
  assert.equal(k.coordination.pending.length, 1);
  captureProvince(k, 'b0', 'A'); captureProvince(k, 'b1', 'A'); // forced peace: B lost two of three
  assert.equal(atWar(k, 'A', 'B'), false);
  assert.deepEqual(k.coordination.pending, [], 'nothing left to answer');
  const snap2 = serialize(k);
  assert.equal(applyCommand(k, { type: 'respondPeace', stateId: 'A', from: 'B', accept: true }), false);
  assert.equal(serialize(k), snap2);
  // and when the offering state is wiped out
  const m = world({ a0: ['A', ['b0']], b0: ['B', []] }, { rules: { graceDays: 0 }, player: 'A', dice: true });
  assert.equal(applyCommand(m, { type: 'declareWar', stateId: 'A', to: 'B' }), true);
  assert.equal(applyCommand(m, { type: 'offerPeace', stateId: 'B', to: 'A' }), true);
  captureProvince(m, 'b0', 'A');
  assert.equal(m.states.B.eliminated, true);
  assert.deepEqual(m.coordination.pending, []);
});

// ---------------------------------------------------------------- the real map

test('real map, every state a bot: three years without a crash or a NaN; deterministic; save/load mid-game', () => {
  const g = realGame(11);
  let twin = realGame(11), copy = null, copyFrom = -1, copyUntil = -1;
  const seen = { wars: false, truces: false, sieges: false, militia: false };
  for (let d = 0; d < 3 * 365; d++) {
    tick(g);
    if (g.day <= 200) {
      tick(twin);
      if (g.day === 200) assert.equal(serialize(twin), serialize(g), 'same seed, same world after 200 days');
    }
    const wars = Object.keys(g.wars ?? {}).length, truces = Object.keys(g.truces ?? {}).length;
    const sieges = Object.values(g.armies).filter(a => a.sieging).length;
    for (const a of Object.values(g.armies)) if (a.sieging || a.siegeOwner !== undefined) assert.ok(a.sieging === true && a.targetProvinceId && a.daysLeft > 0 && a.siegeOwner, `day ${g.day}: army ${a.id} carries a siege flag without a siege`);
    const worn = Object.values(g.provinces).filter(p => p.militia !== undefined).length;
    if (g.day < GRACE_DAYS) assert.equal(wars + sieges, 0, 'the opening peace holds on the real map');
    seen.wars ||= wars > 0; seen.truces ||= truces > 0; seen.sieges ||= sieges > 0; seen.militia ||= worn > 0;
    // save in the middle of the action: a war, a truce, a siege and a worn-down militia all in the file
    if (copyUntil < 0 && g.day >= 400 && wars && truces && sieges && worn) {
      const text = serialize(g);
      const inside = JSON.parse(text).state;
      assert.ok(Object.keys(inside.wars).length && Object.keys(inside.truces).length);
      assert.ok(Object.values(inside.armies).some(a => a.sieging === true) && Object.values(inside.provinces).some(p => p.militia !== undefined));
      copy = deserialize(text); copyFrom = g.day; copyUntil = g.day + 100;
    }
    if (copy && g.day <= copyUntil) {
      if (g.day > copyFrom) tick(copy);
      if (g.day === copyUntil) { assert.equal(serialize(copy), serialize(g), 'a loaded game plays on identically for 100 days'); copy = null; }
    }
  }
  assert.deepEqual(seen, { wars: true, truces: true, sieges: true, militia: true });
  assert.ok(copyUntil > 0, 'the mid-war save was taken');
  twin = null;
  const owned = {};
  for (const p of Object.values(g.provinces)) {
    assert.ok(g.states[p.owner], `province ${p.id} has a real owner`);
    owned[p.owner] = (owned[p.owner] || 0) + 1;
  }
  const inArmies = {};
  for (const a of Object.values(g.armies)) {
    assert.ok(g.provinces[a.provinceId], `army ${a.id} stands on a real province`);
    for (const [t, n] of Object.entries(a.units)) {
      assert.ok(Number.isInteger(n) && n >= 0, `army ${a.id} ${t}=${n}`);
      (inArmies[a.stateId] ??= {})[t] = (inArmies[a.stateId][t] || 0) + n;
    }
  }
  for (const s of Object.values(g.states)) {
    assert.ok(Number.isFinite(s.gold), `${s.id} gold ${s.gold}`);
    for (const [t, n] of Object.entries(s.units)) {
      assert.ok(Number.isInteger(n) && n >= 0, `${s.id} ${t}=${n}`);
      assert.ok((inArmies[s.id]?.[t] || 0) <= n, `${s.id}: more ${t} in armies than on the books`);
    }
    if (s.eliminated) assert.equal(owned[s.id], undefined);
  }
  assert.ok(g.stats.attack > 100 && g.stats.raiseArmy > 100 && g.stats.proposeAlliance > 0 && g.stats.declareWar > 10 && g.stats.offerPeace > 0, JSON.stringify(g.stats));
  assert.doesNotThrow(() => JSON.parse(serialize(g)));
});

// The headline. Three states play seven three-year games each on the real map, twice: once run by a
// hard bot and once by an easy bot, everybody else normal. Two of the three (the Arverni in the middle
// of Gaul, Thrace in the Balkans) sit right on Rome's border; Parthia is a big power far to the east.
// BOTH bots think every 2 days here (botThinkDays), so the gap is skill - whom to fight, with what,
// when to stop - and not the easy bot's slow clock. "Hard is harder" must show for every one of them:
// more provinces at the end in at least 5 of its 7 games, 17 of the 21 overall, and on average at
// least half as much land again. 42 full games run in parallel threads (tools/duel_worker.mjs).
test('difficulty is real: at the same think clock a hard bot out-plays an easy bot in three different seats, two of them on Rome\'s border', async () => {
  const subjects = ['arverni', 'thrace', 'parthia'];
  const all = subjects.flatMap(subject => Array.from({ length: 7 }, (_, i) => ({ subject, seed: i + 1 })));
  const threads = Math.max(1, Math.min(8, availableParallelism() - 1, all.length));
  const parts = Array.from({ length: threads }, (_, t) => all.filter((_, i) => i % threads === t));
  const results = (await Promise.all(parts.map(jobs => new Promise((resolve, reject) => {
    const w = new Worker(new URL('../tools/duel_worker.mjs', import.meta.url), { workerData: { jobs, days: 3 * 365, sameClock: true } });
    w.once('message', resolve);
    w.once('error', reject);
  })))).flat();
  assert.equal(results.length, 21);
  let wins = 0;
  const lines = [];
  for (const subject of subjects) {
    const mine = results.filter(r => r.subject === subject).sort((x, y) => x.seed - y.seed);
    const won = mine.filter(r => r.hard > r.easy).length;
    const mean = k => mine.reduce((s, r) => s + r[k], 0) / mine.length;
    const table = `${subject}: ${won}/7, mean ${mean('hard').toFixed(1)} vs ${mean('easy').toFixed(1)} (seed:hard/easy ${mine.map(r => `${r.seed}:${r.hard}/${r.easy}`).join(' ')})`;
    lines.push(table);
    wins += won;
    assert.ok(won >= 5, table);
    assert.ok(mean('hard') >= 1.5 * mean('easy'), table);
  }
  assert.ok(wins >= 17, lines.join('\n'));
});
