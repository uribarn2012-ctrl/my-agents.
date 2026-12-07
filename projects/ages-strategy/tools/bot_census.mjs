// Which states survive? All-normal games, seeds from..to, N years. Prints survival count and average provinces per state.
import { tick } from '../src/sim/state.js';
import { newGame, provinceCount } from './bot_sim.mjs';
const years = Number(process.argv[2] ?? 3), from = Number(process.argv[3] ?? 1), to = Number(process.argv[4] ?? 10);
const alive = {}, sum = {};
for (let seed = from; seed <= to; seed++) {
  const g = newGame(seed);
  for (let d = 0; d < years * 365; d++) tick(g);
  const c = provinceCount(g);
  for (const id of Object.keys(g.states)) { if (g.states[id].pseudo) continue; alive[id] = (alive[id] || 0) + (c[id] ? 1 : 0); sum[id] = (sum[id] || 0) + (c[id] || 0); }
}
const n = to - from + 1;
console.log(Object.keys(alive).sort((a, b) => alive[b] - alive[a] || sum[b] - sum[a]).map(id => `${id}:${alive[id]}/${n}(${(sum[id] / n).toFixed(0)})`).join(' '));
