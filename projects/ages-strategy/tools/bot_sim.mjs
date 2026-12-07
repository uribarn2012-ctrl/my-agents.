// Bot laboratory: run all-bot games on the real map and print what happened.
//   node tools/bot_sim.mjs run [years=5] [seed=1] [difficulty=normal]
//   node tools/bot_sim.mjs duel <stateId> [years=3] [fromSeed=1] [toSeed=20]
import { readFileSync } from 'node:fs';
import { createGame, tick } from '../src/sim/state.js';
import { checkEnd } from '../src/sim/win.js';

const load = p => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const map = load('../data/map_52bc.json'), start = load('../data/start_52bc.json');

export function newGame(seed, botDifficulty = 'normal', overrides = {}) {
  const g = createGame({ provinces: map.provinces, states: start.states, characters: start.characters },
    { seed, winPercent: 40, playerStateId: null, botDifficulty });
  for (const [id, d] of Object.entries(overrides)) g.states[id].difficulty = d;
  return g;
}
export function provinceCount(g) {
  const c = {};
  for (const p of Object.values(g.provinces)) c[p.owner] = (c[p.owner] || 0) + 1;
  return c;
}

import { pathToFileURL } from 'node:url';
const isMain = import.meta.url === pathToFileURL(process.argv[1]).href;
const [mode = 'run', ...args] = isMain ? process.argv.slice(2) : ['none'];
if (mode === 'run') {
  const years = Number(args[0] ?? 5), seed = Number(args[1] ?? 1), diff = args[2] ?? 'normal';
  const g = newGame(seed, diff);
  const t0 = performance.now();
  let wonDay = null, winner = null;
  for (let d = 0; d < years * 365; d++) {
    tick(g);
    if (wonDay === null) { const e = checkEnd(g); if (e.over && e.winner) { wonDay = g.day; winner = e.winner; } }
    if (g.day % 365 === 0) {
      const c = provinceCount(g);
      const top = Object.entries(c).sort((a, b) => b[1] - a[1]).slice(0, 5).map(([k, v]) => `${k}:${v}`).join(' ');
      const alive = Object.values(g.states).filter(s => !s.eliminated && !s.pseudo).length;
      console.log(`year ${g.day / 365}: alive ${alive}, armies ${Object.keys(g.armies).length}, alliances ${g.alliances.length} | ${top}`);
    }
  }
  const ms = performance.now() - t0;
  const c = provinceCount(g);
  console.log('top 10:', Object.entries(c).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k, v]) => `${k}:${v}`).join(' '));
  console.log('stats (accepted commands):', JSON.stringify(g.stats));
  console.log('alliances now:', g.alliances.length, '| titles held:', Object.values(g.states).flatMap(s => (s.titles ?? []).map(t => `${s.id}:${t}`)).join(' ') || 'none');
  console.log('winner (40%):', winner ? `${winner} on day ${wonDay}` : 'nobody', '| rome:', c.rome ?? 0);
  console.log(`time ${ms.toFixed(0)} ms, ${(ms / (years * 365)).toFixed(2)} ms/tick`);
} else if (mode === 'duel') {
  // hard vs easy for one state, both thinking every 2 days (pass "clock" as 5th argument to give easy its own slow clock)
  const { duel } = await import('./duel_worker.mjs');
  const scenario = { provinces: map.provinces, states: start.states, characters: start.characters };
  const id = args[0], years = Number(args[1] ?? 3), from = Number(args[2] ?? 1), to = Number(args[3] ?? 20), sameClock = args[4] !== 'clock';
  let wins = 0, ties = 0, sumH = 0, sumE = 0;
  const rows = [];
  for (let seed = from; seed <= to; seed++) {
    const r = duel(scenario, id, seed, years * 365, sameClock);
    if (r.hard > r.easy) wins++; else if (r.hard === r.easy) ties++;
    sumH += r.hard; sumE += r.easy;
    rows.push(`${seed}:${r.hard}/${r.easy}`);
  }
  const n = to - from + 1;
  console.log(`${id}: hard beats easy in ${wins}/${n} (ties ${ties}), mean ${(sumH / n).toFixed(1)} vs ${(sumE / n).toFixed(1)} | seed:hard/easy ${rows.join(' ')}`);
}
