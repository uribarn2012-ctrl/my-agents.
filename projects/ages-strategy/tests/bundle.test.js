// The single-file build must be the same game as the modules: build it in memory, run it in a
// bare sandbox (no browser), and compare a few months of play with the module version.
import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
import { bundleScript, buildHtml, transformModule } from '../tools/bundle.mjs';
import { createGame, tick } from '../src/sim/state.js';

const load = p => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const map = load('../data/map_52bc.json'), start = load('../data/start_52bc.json');
const scenario = () => ({ provinces: map.provinces, states: start.states, characters: start.characters });
const opts = { seed: 77, winPercent: 40, playerStateId: null, botDifficulty: 'hard' };
const flat = g => JSON.stringify({ ...g, rng: g.rng.a });

test('the bundle runs without a browser and plays exactly like the modules', () => {
  const sandbox = { console, structuredClone, performance };
  sandbox.globalThis = sandbox;
  vm.runInNewContext(bundleScript(), sandbox);
  const b = sandbox.__agesBundle;
  assert.equal(typeof b.createGame, 'function');
  const g1 = createGame(scenario(), opts), g2 = b.createGame(scenario(), opts);
  for (let i = 0; i < 240; i++) { tick(g1); b.tick(g2); }
  assert.equal(flat(g2), flat(g1));
  assert.ok(g1.log.length > 0 && /[\u0590-\u05ff]/.test(g1.log[0].textHe));
});

test('dist/index.html is one self-contained file', () => {
  const html = buildHtml();
  assert.ok(!/<script[^>]+src=/.test(html), 'no external scripts');
  assert.ok(!/<link[^>]+href=/.test(html), 'no external stylesheets');
  assert.ok(!/https?:\/\//.test(html.replace(/http:\/\/www\.w3\.org\S*/g, '')), 'no network addresses');
  assert.ok(!/^\s*import\s.+from\s/m.test(html), 'no import statements left');
  assert.equal(html.match(/<script>/g).length, 1);
  assert.ok(html.includes('"roma"') && html.includes('רומא'), 'map data and Hebrew names are inside');
  const committed = readFileSync(new URL('../dist/index.html', import.meta.url), 'utf8');
  const lf = s => s.split(String.fromCharCode(13)).join('');
  assert.equal(lf(committed), lf(html), 'dist/index.html is stale: run "npm run bundle"');
});

test('the bundler refuses what it does not understand', () => {
  assert.throws(() => transformModule("import x from 'left-pad';\n", '/a/b.js'), /only relative imports/);
  assert.throws(() => transformModule("export let a = 1;\n", '/a/b.js'), /not supported/);
  assert.throws(() => transformModule("export default 5;\n", '/a/b.js'), /does not understand/);
});
