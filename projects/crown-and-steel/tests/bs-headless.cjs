// Headless test of the battle simulation. Run: node projects/crown-and-steel/tests/bs-headless.cjs [fileOverride]
// It lifts only the BS section out of index.html and runs it in an empty sandbox with no
// game state, page, drawing or clock, so any forbidden access inside BS fails immediately.
const fs = require('fs'), path = require('path'), vm = require('vm');
const file = process.argv[2] || path.join(__dirname, '..', 'index.html');
const src = fs.readFileSync(file, 'utf8');
const a = src.indexOf('// BS: PURE BATTLE SIMULATION'), b = src.indexOf('// END OF BS');
if (a < 0 || b < 0) { console.error('BS section not found'); process.exit(2); }
const start = src.lastIndexOf('\n', src.lastIndexOf('// ====', a)) + 1;
const code = src.slice(start, b);
for (const bad of ['Math.random', 'performance.now', 'document.', 'window.', 'THREE.', 'localStorage', 'AudioContext', 'Date.now'])
  if (code.includes(bad)) { console.error('FAIL: BS uses forbidden ' + bad); process.exit(1); }
const box = Object.create(null); box.console = console; box.Math = Object.create(Math);
box.Math.random = () => { throw new Error('Math.random called inside BS'); };
for (const k of ['Float32Array', 'Uint8Array', 'Int16Array', 'Array', 'Object', 'JSON']) box[k] = globalThis[k];
const BS = vm.runInNewContext(code + '\n;BS', box);

let fails = 0;
const check = (name, ok, extra) => { console.log((ok ? 'ok   ' : 'FAIL ') + name + (extra ? '  ' + extra : '')); if (!ok) fails++; };
const mk = (P, E, o = {}) => BS.assemble(Object.assign({ seed: o.seed || 1, cls: o.cls || 'p', per: o.per || 1, attacker: o.attacker || 0,
  weather: { kind: o.wx || 'clear', wind: [0, 0] }, hour: o.hour || 'day', terrOpt: o.terrOpt,
  sides: [{ men: P, mods: { mor: 1, fat: 1, atk: 1 }, ai: true, cmd: { hp: 330, atk: 22, skill: 5, named: { id: 'p', side: 0, role: 'cmd' } } },
          { men: E, mods: { mor: 1, fat: 1, atk: 1 }, ai: true, cmd: { hp: 330, atk: 22, skill: 5, named: { id: 'e', side: 1, role: 'cmd' } } }] }, o.extra || {}));
const fair = { lev: 60, inf: 50, arc: 40, cav: 30 };
const finger = s => { let h = 0; const mix = v => { h = (Math.imul(h, 31) + (v * 100 | 0)) | 0; }; for (let i = 0; i < s.N; i++) { mix(s.x[i]); mix(s.z[i]); mix(s.hp[i]); mix(s.mor[i]); } return h + ':' + s.tick + ':' + s.won; };
const sane = s => { const bad = []; for (const n of ['x', 'z', 'vx', 'vz', 'fx', 'fz', 'hp', 'st', 'mor', 'coh']) for (let i = 0; i < s.N; i++) if (!Number.isFinite(s[n][i])) bad.push(n + i); return bad; };

// 1. determinism
let same = true;
for (let k = 1; k <= 8; k++) { const u = mk(fair, fair, { seed: k * 31 }); if (finger(BS.runOne(u)) !== finger(BS.runOne(u))) same = false; }
check('deterministic: same seed gives identical battle (8 seeds)', same);

// 2. many varied battles: end, no NaN, sane results
const kinds = 'pfhmdsw', wxs = ['clear', 'overcast', 'rain', 'storm', 'fog', 'snow', 'heat'], hours = ['day', 'dawn', 'dusk', 'night'];
const armies = [{ lev: 36, inf: 30, arc: 24, cav: 18 }, { lev: 110 }, { inf: 55, arc: 55 }, { spr: 36, xbw: 24, hcv: 18, hba: 18 }, { cav: 70 }, { lev: 5 }, { arc: 30 }, { hba: 50, inf: 24 }, { ally: 36, lev: 48, inf: 18 }];
let n = 0, ended = 0, nan = 0, dur = 0, maxT = 0, jsonOk = 0, shortB = 0, t0 = Date.now(), steps = 0;
for (let k = 0; k < 200; k++) {
  const s = BS.runOne(mk(armies[k % armies.length], armies[(k * 5 + 2) % armies.length], { seed: 1000 + k, cls: kinds[k % 7], wx: wxs[(k * 3) % 7], hour: hours[k % 4], attacker: k % 2 }));
  n++; if (s.over) ended++; nan += sane(s).length; dur += s.t; maxT = Math.max(maxT, s.t); steps += s.tick; if (s.t < 30) shortB++;
  const r = BS.result(s); if (JSON.stringify(JSON.parse(JSON.stringify(r))) === JSON.stringify(r) && typeof r.won === 'boolean') jsonOk++;
}
const ms = (Date.now() - t0) / steps;
check('200 varied battles all end', ended === n, `ended ${ended}/${n}, avg ${Math.round(dur / n)}s, longest ${Math.round(maxT)}s`);
check('no NaN positions or stats', nan === 0, 'bad values: ' + nan);
check('every result is JSON-safe', jsonOk === n);
check('sim step under 6 ms on this PC', ms < 6, ms.toFixed(3) + ' ms per step (mixed sizes)');

// 3. balance
const rate = (P, E, o = {}, cnt = 30) => { let w = 0, d = 0, lossP = 0; for (let k = 0; k < cnt; k++) { const s = BS.runOne(mk(P, E, Object.assign({}, o, { seed: 5000 + k * 13 }))); if (s.won) w++; d += s.t; lossP += BS.result(s).fracP; } return { w: w / cnt, d: Math.round(d / cnt), lp: lossP / cnt }; };
const mirror = rate(fair, fair, { attacker: 0 }), strong = rate({ lev: 110, inf: 95, arc: 70, cav: 55 }, fair), weak = rate(fair, { lev: 110, inf: 95, arc: 70, cav: 55 });
const full = rate({ lev: 45, inf: 55, arc: 45, cav: 35 }, { lev: 45, inf: 55, arc: 45, cav: 35 }, { attacker: 1 }, 24);
check('fair fight is winnable, not lopsided (25-75%)', mirror.w >= .25 && mirror.w <= .75, `player win ${Math.round(mirror.w * 100)}%, avg ${mirror.d}s`);
check('stronger army usually wins (>=75%)', strong.w >= .75, `${Math.round(strong.w * 100)}%, avg ${strong.d}s`);
check('weaker army usually loses (<=25%)', weak.w <= .25, `${Math.round(weak.w * 100)}%`);
check('typical battle lasts 90-540 s', full.d >= 90 && full.d <= 540, `${full.d}s`);

// 4. terrain matters: same armies, defender on or off a hill
const hillF = { lev: 60, inf: 60, arc: 30, cav: 10 };
const flat = rate(hillF, hillF, { attacker: 1, cls: 's', terrOpt: { river: false } });
const hill = rate(hillF, hillF, { attacker: 1, cls: 's', terrOpt: { river: false, hillZ: 80, hillH: 18 } });
check('holding a hill raises the defender win rate', hill.w > flat.w, `flat ${Math.round(flat.w * 100)}% -> hill ${Math.round(hill.w * 100)}%`);

// 5. a formed spear hedge repels horse from the front
let rep = 0, imp = 0;
for (let k = 0; k < 20; k++) {
  // the hedge is wider than the horse, so every rider arrives at its front and none rides round a flank
  const su = mk({ spr: 60 }, { cav: 8 }, { seed: 900 + k, cls: 's', terrOpt: { river: false } }); su.sides[0].ai = false; su.sides[1].ai = false;
  const s = BS.create(su); const g0 = s.groups[0], g1 = s.groups[1]; BS.input(s, { t: 'place', g: 0, x: 0, z: 50, fx: 0, fz: -1 }); BS.input(s, { t: 'form', g: 0, f: 'hedge' }); BS.input(s, { t: 'place', g: 1, x: 0, z: -50, fx: 0, fz: 1 }); BS.input(s, { t: 'begin' });
  g0.beh = 'hold'; g0.order = 'hold'; BS.input(s, { t: 'order', g: 1, o: 'charge' }); for (let q = 0; q < 900 && !s.over; q++) BS.step(s, .05);
  rep += s.repel || 0; imp += s.impacts || 0;
}
check('spear hedge repels most frontal charges', rep / Math.max(1, rep + imp) >= .8, `repelled ${rep}, broke through ${imp}`);

// 6. commander fates reach the result
let dn = 0, tot = 0;
for (let k = 0; k < 40; k++) { const s = BS.runOne(mk({ arc: 10 }, { cav: 60, inf: 60 }, { seed: 300 + k })); const r = BS.result(s); tot++; if (r.named.some(x => x.side === 0 && x.fate !== 'ok') || r.cmdDown) dn++; }
const sNo = BS.runOne(mk(fair, fair, { seed: 77 })); check('result names both commanders', BS.result(sNo).named.length === 2, `commander-down in a rout: ${dn}/${tot}`);

console.log(fails ? `\n${fails} FAILED` : '\nall passed'); process.exit(fails ? 1 : 0);
