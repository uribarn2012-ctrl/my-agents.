// Worker for the "difficulty is real" measurement: plays whole games on the real map and reports
// how many provinces one state holds at the end, once run by a hard bot and once by an easy bot.
// Used by tests/bots.test.js (in parallel threads) and by tools/bot_sim.mjs.
import { parentPort, workerData } from 'node:worker_threads';
import { readFileSync } from 'node:fs';
import { createGame, tick } from '../src/sim/state.js';

const load = p => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));

/**
 * @returns {{seed:number, hard:number, easy:number}} provinces held by `subject` after `days`; everybody else plays normal.
 * With `sameClock` the easy bot thinks as often as the hard one, so only the quality of the decisions differs.
 */
export function duel(scenario, subject, seed, days, sameClock = true) {
  const result = { seed };
  for (const difficulty of ['hard', 'easy']) {
    const g = createGame(scenario, { seed, winPercent: 40, playerStateId: null, botDifficulty: 'normal' });
    g.states[subject].difficulty = difficulty;
    if (sameClock) g.states[subject].botThinkDays = 2; // both think every 2 days: the result shows skill, not tempo
    for (let d = 0; d < days; d++) tick(g);
    let n = 0;
    for (const p of Object.values(g.provinces)) if (p.owner === subject) n += 1;
    result[difficulty] = n;
  }
  return result;
}

if (parentPort) {
  const map = load('../data/map_52bc.json'), start = load('../data/start_52bc.json');
  const scenario = { provinces: map.provinces, states: start.states, characters: start.characters };
  const { jobs, days, sameClock } = workerData; // jobs: [{subject, seed}]
  parentPort.postMessage(jobs.map(j => ({ subject: j.subject, ...duel(scenario, j.subject, j.seed, days, sameClock ?? true) })));
}
