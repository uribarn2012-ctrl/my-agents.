// UI smoke tests: only the pure helpers (no DOM, no canvas).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createGame, tick } from '../src/sim/state.js';
import { applyCommand } from '../src/sim/commands.js';
import { computeIncome } from '../src/sim/economy.js';
import { GRACE_DAYS } from '../src/sim/diplomacy.js';
import { pointInPolygon, provinceAt, hexToRgb, mixHex, fillFor, armyMarkers } from '../src/ui/render.js';
import { makeCamera, screenToWorld, worldToScreen, zoomAt } from '../src/ui/camera.js';
import {
  dateHe, incomeBreakdown, provinceActions, diplomacyActions, relationOf, rulerView, worldShare,
  graceLeft, attackPreview, titlesView, recruitOptions, movePath, diplomacyRows, stateSummary, logEntries,
  leaderByLand,
} from '../src/ui/viewmodel.js';
import { snapshot, diff } from '../src/ui/observer.js';
import { nameHe } from '../src/ui/names.js';
import { MEN_PER_UNIT, formatMen, formatMenShort, formatStrength, scaleTextHe, describeArmy } from '../src/ui/format.js';

const load = p => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const map = load('../data/map_52bc.json'), start = load('../data/start_52bc.json');

const newGame = (playerStateId = 'arverni', extra = {}) => createGame(
  { provinces: map.provinces, states: start.states, characters: start.characters },
  { seed: 5, winPercent: 40, playerStateId, botDifficulty: 'normal', ...extra });

const myArmy = (g, id) => Object.values(g.armies).find(a => a.stateId === id);

test('pointInPolygon: inside, on the edge, on a corner, outside', () => {
  const sq = [[0, 0], [10, 0], [10, 10], [0, 10]];
  assert.equal(pointInPolygon(sq, 5, 5), true);
  assert.equal(pointInPolygon(sq, 10, 5), true, 'a point on the edge counts as inside');
  assert.equal(pointInPolygon(sq, 0, 0), true, 'a corner counts as inside');
  assert.equal(pointInPolygon(sq, 10.01, 5), false);
  assert.equal(pointInPolygon(sq, -1, -1), false);
  const concave = [[0, 0], [10, 0], [10, 10], [5, 4], [0, 10]];
  assert.equal(pointInPolygon(concave, 5, 8), false, 'the notch of a concave polygon is outside');
  assert.equal(pointInPolygon(concave, 5, 2), true);
});

test('provinceAt: a point inside a province returns that province', () => {
  const g = newGame();
  const roma = g.provinces.roma;
  assert.equal(provinceAt(g, roma.x, roma.y), 'roma');
  let checked = 0;
  for (const p of Object.values(g.provinces)) {
    if (!pointInPolygon(p.polygon, p.x, p.y)) continue; // a few label points of odd shapes lie outside
    assert.equal(provinceAt(g, p.x, p.y), p.id);
    checked += 1;
  }
  assert.ok(checked > 500, `only ${checked} provinces have their centre inside`);
});

test('provinceAt: a point on a shared edge returns one of the two provinces, never null', () => {
  const g = newGame();
  const roma = g.provinces.roma;
  const [a, b] = [roma.polygon[0], roma.polygon[1]];
  const hit = provinceAt(g, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
  assert.ok(hit === 'roma' || roma.landNeighbours.includes(hit), `got ${hit}`);
  assert.ok(provinceAt(g, a[0], a[1]) !== null, 'a corner is still land');
});

test('provinceAt: outside every province (off the map, open sea, bad input) returns null', () => {
  const g = newGame();
  assert.equal(provinceAt(g, -50, -50), null);
  assert.equal(provinceAt(g, 99999, 99999), null);
  assert.equal(provinceAt(g, 1050, 1000), null, 'the Tyrrhenian sea, between Sardinia and Italy');
  assert.equal(provinceAt(g, NaN, 5), null);
  assert.equal(provinceAt({ provinces: {} }, 5, 5), null);
});

test('colour helpers', () => {
  assert.deepEqual(hexToRgb('#b22222'), [178, 34, 34]);
  assert.deepEqual(hexToRgb('#fff'), [255, 255, 255]);
  assert.deepEqual(hexToRgb('nonsense'), [128, 128, 128]);
  assert.equal(mixHex('#000000', '#ffffff', 0.5), '#808080');
  const g = newGame();
  assert.match(fillFor(g, 'rome'), /^#[0-9a-f]{6}$/);
  assert.notEqual(fillFor(g, 'rome'), fillFor(g, 'arverni'));
  assert.match(fillFor(g, 'nobody'), /^#[0-9a-f]{6}$/);
});

test('camera: screen <-> world round trip, and zoom keeps the point under the cursor', () => {
  const cam = makeCamera(800, 600);
  cam.x = 100; cam.y = 50; cam.zoom = 2;
  const [wx, wy] = screenToWorld(cam, 300, 200);
  assert.deepEqual([wx, wy], [250, 150]);
  assert.deepEqual(worldToScreen(cam, wx, wy), [300, 200]);
  zoomAt(cam, 300, 200, 1.5);
  const [wx2, wy2] = screenToWorld(cam, 300, 200);
  assert.ok(Math.abs(wx2 - 250) < 1e-6 && Math.abs(wy2 - 150) < 1e-6);
  assert.equal(cam.zoom, 3);
});

test('dateHe counts years BC down and days up', () => {
  assert.match(dateHe(0), /52 לפנה״ס/);
  assert.match(dateHe(0), /יום 1\b/);
  assert.match(dateHe(365), /51 לפנה״ס/);
  assert.match(dateHe(52 * 365), /1 לספירה/);
});

test('incomeBreakdown adds up to exactly what the simulation pays', () => {
  const g = newGame('rome');
  for (const id of ['rome', 'arverni', 'massalia', 'ptolemaic_egypt']) {
    const b = incomeBreakdown(g, id);
    assert.ok(Math.abs(b.net - computeIncome(g, id)) < 1e-9, id);
    assert.ok(b.lines.length >= 3);
    for (const l of b.lines) assert.equal(typeof l.labelHe, 'string');
  }
  g.states.rome.modifiers = [{ type: 'unrest', mult: 0.7, until: 500, eventId: 'plague_port' }];
  const b = incomeBreakdown(g, 'rome');
  assert.ok(Math.abs(b.net - computeIncome(g, 'rome')) < 1e-9);
  assert.ok(b.lines.some(l => /אירוע|אי־שקט|מגפה/.test(l.labelHe)));
});

test('provinceActions: an attack in the opening peace is refused with the number of days left', () => {
  const g = newGame('arverni');
  const army = myArmy(g, 'arverni');
  const here = g.provinces[army.provinceId];
  const foreign = here.landNeighbours.find(id => g.provinces[id].owner !== 'arverni');
  assert.ok(foreign, 'the test needs a foreign neighbour');
  const acts = provinceActions(g, 'arverni', foreign, army.id);
  const attack = acts.find(a => a.id === 'attack');
  assert.equal(attack.enabled, false);
  assert.match(attack.reasonHe, new RegExp(`תקופת השקט נמשכת עוד ${GRACE_DAYS} ימים`));
  assert.equal(applyCommand(g, attack.command), false, 'the simulation agrees');
});

test('provinceActions: after the peace you must declare war, wait, and then the attack is allowed', () => {
  const g = newGame('arverni', { bots: false });
  g.day = GRACE_DAYS + 1;
  const army = myArmy(g, 'arverni');
  const here = g.provinces[army.provinceId];
  const foreign = here.landNeighbours.find(id => g.provinces[id].owner !== 'arverni');
  const owner = g.provinces[foreign].owner;
  let attack = provinceActions(g, 'arverni', foreign, army.id).find(a => a.id === 'attack');
  assert.equal(attack.enabled, false);
  assert.match(attack.reasonHe, /צריך להכריז מלחמה קודם/);
  const war = diplomacyActions(g, 'arverni', owner).find(a => a.id === 'declareWar');
  assert.equal(war.enabled, true);
  assert.equal(applyCommand(g, war.command), true);
  assert.equal(relationOf(g, 'arverni', owner).kind, 'war');
  attack = provinceActions(g, 'arverni', foreign, army.id).find(a => a.id === 'attack');
  assert.equal(attack.enabled, false);
  assert.match(attack.reasonHe, /בעוד \d+ ימים/);
  g.day += 5;
  attack = provinceActions(g, 'arverni', foreign, army.id).find(a => a.id === 'attack');
  assert.equal(attack.enabled, true);
  assert.equal(attack.reasonHe, '');
  const pv = attackPreview(g, army.id, foreign);
  assert.ok(pv.attack > 0 && pv.marchDays >= 3 && typeof pv.verdictHe === 'string');
  assert.equal(applyCommand(g, attack.command), true, 'an enabled action must be accepted by the simulation');
  assert.equal(g.armies[army.id].targetProvinceId, foreign);
});

test('provinceActions: every enabled action is accepted by the simulation, every disabled one has a reason', () => {
  const g = newGame('arverni');
  for (let i = 0; i < 400; i++) tick(g);
  const army = myArmy(g, 'arverni');
  if (!army) return; // wiped out in this seed: nothing to check
  for (const pid of Object.keys(g.provinces).slice(0, 574)) {
    for (const a of provinceActions(g, 'arverni', pid, army.id)) {
      if (!a.enabled) { assert.ok(a.reasonHe.length > 3, `${a.id} on ${pid} has no reason`); continue; }
      if (!a.command) continue;
      const copy = structuredClone({ ...g, rng: undefined });
      copy.rng = g.rng;
      assert.equal(applyCommand(copy, a.command), true, `${a.id} on ${pid} was enabled but refused`);
    }
  }
});

test('diplomacyActions: reasons for the opening peace, truce and alliance', () => {
  const g = newGame('arverni', { bots: false });
  let acts = diplomacyActions(g, 'arverni', 'aedui');
  let war = acts.find(a => a.id === 'declareWar');
  assert.equal(war.enabled, false);
  assert.match(war.reasonHe, /תקופת השקט/);
  g.day = 200;
  g.truces = { 'aedui|arverni': 400 };
  war = diplomacyActions(g, 'arverni', 'aedui').find(a => a.id === 'declareWar');
  assert.equal(war.enabled, false);
  assert.match(war.reasonHe, /הפסקת אש/);
  assert.equal(relationOf(g, 'arverni', 'aedui').kind, 'truce');
  delete g.truces;
  for (const a of diplomacyActions(g, 'arverni', 'aedui')) {
    if (a.enabled) {
      const copy = structuredClone({ ...g, rng: undefined }); copy.rng = g.rng;
      assert.equal(applyCommand(copy, a.command), true, a.id);
    } else assert.ok(a.reasonHe.length > 3, a.id);
  }
  const rows = diplomacyRows(g, 'arverni');
  assert.equal(rows.length, 84);
  assert.ok(rows.every(r => typeof r.nameHe === 'string' && r.trustOfMe >= 0));
});

test('rulerView: name, age, traits with numeric effects, and an honest heir line', () => {
  const g = newGame('rome');
  const r = rulerView(g, 'rome');
  assert.equal(r.age, 48);
  assert.equal(r.traits.length, 3);
  const strategist = r.traits.find(t => t.id === 'strategist');
  assert.match(strategist.effects[0].textHe, /\+15%/);
  assert.equal(typeof r.heirHe, 'string');
  assert.match(nameHe('Gaius Julius Caesar'), /קיסר/);
  assert.match(nameHe('Bodvoc'), /^[֐-׿ ־'"]+$/);
});

test('worldShare, graceLeft, leaderByLand, stateSummary', () => {
  const g = newGame('rome');
  const s = worldShare(g, 'rome');
  assert.equal(s.owned, 152);
  assert.equal(s.total, 574);
  assert.equal(s.target, 40);
  assert.ok(Math.abs(s.percent - 152 / 574 * 100) < 1e-9);
  assert.equal(graceLeft(g), GRACE_DAYS);
  g.day = GRACE_DAYS; assert.equal(graceLeft(g), 0);
  assert.equal(leaderByLand(g), 'rome');
  const sum = stateSummary(g, 'arverni');
  assert.equal(sum.provinces, 9);
  assert.ok(sum.hintHe.length > 5);
  assert.match(stateSummary(g, 'rhodes').hintHe, /אי|ים/);
});

test('titlesView lists every title with a requirement and bonuses; recruitOptions explains refusals', () => {
  const g = newGame('ptolemaic_egypt');
  const t = titlesView(g, 'ptolemaic_egypt');
  assert.equal(t.length, 11);
  const egypt = t.find(x => x.id === 'kingdom_egypt');
  assert.equal(egypt.status, 'available');
  assert.equal(applyCommand(g, egypt.command), true);
  assert.equal(titlesView(g, 'ptolemaic_egypt').find(x => x.id === 'kingdom_egypt').status, 'active');
  const r = recruitOptions(g, 'ptolemaic_egypt');
  assert.equal(r.units.length, 4);
  g.states.ptolemaic_egypt.gold = 0;
  const poor = recruitOptions(g, 'ptolemaic_egypt');
  assert.equal(poor.units[0].canBuy, false);
  assert.match(poor.units[0].reasonHe, /זהב/);
});

test('movePath finds a road through your own land only', () => {
  const g = newGame('rome');
  const army = myArmy(g, 'rome');
  assert.deepEqual(movePath(g, army.id, 'roma'), []);
  const path = movePath(g, army.id, 'mediolanum');
  assert.ok(path.length >= 2 && path.at(-1) === 'mediolanum');
  let prev = 'roma';
  for (const id of path) { assert.ok(g.provinces[prev].landNeighbours.includes(id)); assert.equal(g.provinces[id].owner, 'rome'); prev = id; }
  assert.equal(movePath(g, army.id, 'gergovia'), null, 'foreign land is not a road');
});

test('observer: tells the player about land won and lost, and battles', () => {
  const g = newGame('arverni', { bots: false });
  const before = snapshot(g, 'arverni');
  g.provinces.bibracte.owner = 'arverni';
  g.provinces.gergovia.owner = 'aedui';
  const army = myArmy(g, 'arverni');
  army.units.infantry -= 4;
  const notes = diff(before, g, 'arverni');
  assert.ok(notes.some(n => n.kind === 'gain' && n.provinceId === 'bibracte'));
  assert.ok(notes.some(n => n.kind === 'loss' && n.provinceId === 'gergovia'));
  assert.ok(notes.some(n => n.kind === 'battle'));
  assert.deepEqual(diff(snapshot(g, 'arverni'), g, 'arverni'), []);
});

test('armyMarkers and logEntries work on a running game', () => {
  const g = newGame('arverni');
  for (let i = 0; i < 300; i++) tick(g);
  const cam = makeCamera(1200, 800);
  const marks = armyMarkers(g, cam, {});
  assert.ok(marks.length > 20);
  for (const m of marks) assert.ok(Number.isFinite(m.sx) && Number.isFinite(m.sy) && m.count > 0);
  const log = logEntries(g, 'arverni', {});
  assert.ok(log.length > 0);
  for (let i = 1; i < log.length; i++) assert.ok(log[i - 1].day >= log[i].day, 'newest first');
});

test('soldiers are shown as men: one unit of the simulation is MEN_PER_UNIT men', () => {
  assert.equal(MEN_PER_UNIT, 100);
  assert.equal(formatMen(37), '3,700');
  assert.equal(formatMen(0), '0');
  assert.equal(formatMen(5), '500');
  assert.equal(formatMen(12345), '1,234,500');
  assert.equal(formatMenShort(5), '500');
  assert.equal(formatMenShort(37), '3.7K');
  assert.equal(formatMenShort(124), '12.4K');
  assert.equal(formatMenShort(40), '4K');
  assert.equal(formatMenShort(1500), '150K');
  assert.equal(formatStrength(45.6), '4,560');
  assert.match(scaleTextHe('צבא של מורדים (8 יחידות) יכבוש את הפרובינציה בעוד 10 ימים'), /\(800 חיילים\).*10 ימים/);
  assert.equal(scaleTextHe('הצבא מאבד 10% מהיחידות שלו.'), 'הצבא מאבד 10% מהיחידות שלו.');
});

test('the panels speak in men, not in units', () => {
  const g = newGame('arverni', { bots: false });
  const r = recruitOptions(g, 'arverni');
  assert.match(r.capHe, /500 ועוד 400/);
  g.states.arverni.gold = 0;
  g.day = GRACE_DAYS + 10;
  const army = myArmy(g, 'arverni');
  const pv = attackPreview(g, army.id, 'bibracte');
  assert.match(pv.steps.at(-1).labelHe, /מיליציה מקומית \(700 לוחמים\)/);
  const before = snapshot(g, 'arverni');
  army.units.infantry -= 4;
  assert.match(diff(before, g, 'arverni')[0].textHe, /איבד 400 חיילים \(נשארו 2,100\)/);
});

test('describeArmy lists whatever kinds of soldiers the army holds, in men', () => {
  const d = describeArmy(null, { units: { archers: 6, infantry: 31, cavalry: 0, elephants: 2 } });
  assert.equal(d.total, 39);
  assert.equal(d.menHe, '3,900');
  assert.equal(d.shortHe, '3.9K');
  assert.deepEqual(d.entries.map(e => e.type), ['infantry', 'archers', 'elephants'], 'known kinds in data order, unknown kinds after them, empty ones left out');
  assert.equal(d.entries[0].menHe, '3,100');
  assert.equal(d.entries[2].nameHe, 'elephants', 'a kind the data does not know still shows');
  assert.match(d.compositionHe, /3,100 חיל רגלים · 600 קשתים/);
  assert.equal(describeArmy(null, {}).compositionHe, 'ריק');
});
