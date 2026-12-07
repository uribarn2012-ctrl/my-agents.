// The browser game's save file: the simulation part must stay clean. Saving through the UI wrapper,
// loading and playing on has to give exactly the game a straight run gives, whatever the UI kept
// on its own side (time played, notes, game length).
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createGame, tick } from '../src/sim/state.js';
import { applyCommand } from '../src/sim/commands.js';
import { serialize } from '../src/sim/save.js';
import { newSession, packSave, unpackSave, NOTES_CAP } from '../src/ui/savefile.js';
import { diplomacyActions, timeLeftMs, logEntries } from '../src/ui/viewmodel.js';
import { snapshot, diff } from '../src/ui/observer.js';

const load = p => JSON.parse(readFileSync(new URL(p, import.meta.url), 'utf8'));
const map = load('../data/map_52bc.json'), start = load('../data/start_52bc.json');
const ME = 'arverni';
const newGame = () => createGame(
  { provinces: map.provinces, states: start.states, characters: start.characters },
  { seed: 4242, winPercent: 40, playerStateId: ME, botDifficulty: 'hard' });

// The player's script: on these days declare war on the first state the UI offers a war with.
const WAR_DAYS = [190, 240];
function playerOrders(g, done) {
  if (!WAR_DAYS.includes(g.day)) return;
  for (const other of Object.keys(g.states).sort()) {
    const act = diplomacyActions(g, ME, other).find(a => a.id === 'declareWar' && a.enabled);
    if (!act) continue;
    assert.equal(applyCommand(g, act.command), true);
    done.push(g.day);
    return;
  }
}
/** Plays like the browser loop does: orders, one tick, the observer's notes into the session. */
function play(g, session, days, done) {
  for (let i = 0; i < days; i++) {
    playerOrders(g, done);
    const before = snapshot(g, ME);
    tick(g);
    session.notes.push(...diff(before, g, ME));
    session.playedMs += 500;
  }
}

test('save through the UI wrapper, load, play on: the same game as a straight run', () => {
  const N = 215, M = 150;
  const straight = newGame(), sA = newSession({ length: 'medium' }), doneA = [];
  play(straight, sA, N + M, doneA);

  const first = newGame(), sB = newSession({ length: 'medium' }), doneB = [];
  play(first, sB, N, doneB);
  sB.notes.push({ day: first.day, kind: 'gain', textHe: 'הערה של המסך', good: true });
  const simBefore = serialize(first);
  const raw = packSave(first, sB);
  assert.equal(serialize(first), simBefore, 'saving does not change the game');

  const back = unpackSave(raw);
  assert.ok(back);
  assert.notEqual(back.state, first);
  assert.equal(serialize(back.state), simBefore, 'the loaded game is the saved game');
  assert.equal(back.session.playedMs, N * 500, 'time played comes back');
  assert.equal(back.session.length, 'medium');
  assert.equal(back.session.notes.at(-1).textHe, 'הערה של המסך');
  play(back.state, back.session, M, doneB);

  assert.deepEqual(doneB, doneA, 'the same orders went in on the same days');
  assert.deepEqual(doneA, WAR_DAYS, 'an order before the save and one after it');
  assert.equal(back.state.day, N + M);
  assert.equal(serialize(back.state), serialize(straight));
});

test('the UI fields live in the ui part of the save, never in the sim part', () => {
  const g = newGame(), session = newSession({ length: 'long' });
  play(g, session, 30, []);
  session.freePlay = true;
  const data = JSON.parse(packSave(g, session));
  assert.deepEqual(Object.keys(data).sort(), ['format', 'sim', 'ui', 'version']);
  assert.equal(data.sim, serialize(g), 'the sim part is the sim\'s own save, untouched');
  assert.deepEqual(data.ui, { length: 'long', playedMs: 15000, freePlay: true, notes: session.notes });
  for (const key of ['playedMs', 'uiNotes', 'freePlay']) assert.ok(!(key in g), `${key} is not on the game state`);
  assert.ok(!('length' in g.options), 'the game length is not a sim option');
  // two runs with the same seed and orders save the same sim text, however long each took on the clock
  const g2 = newGame(), s2 = newSession({ length: 'medium' });
  play(g2, s2, 30, []);
  s2.playedMs = 987654;
  assert.equal(JSON.parse(packSave(g2, s2)).sim, data.sim);
});

test('the clock and the log read the session, not the game state', () => {
  const g = newGame();
  assert.equal(timeLeftMs(newSession({ length: 'endless' })), null);
  assert.equal(timeLeftMs({ ...newSession({ length: 'medium' }), playedMs: 60000 }), 44 * 60000);
  assert.equal(timeLeftMs({ ...newSession({ length: 'medium' }), playedMs: 9e9 }), 0);
  assert.equal(timeLeftMs({ ...newSession({ length: 'medium' }), playedMs: 9e9, freePlay: true }), null, 'keep playing stops the clock');
  const notes = [{ day: 0, kind: 'gain', textHe: 'כבשת מחוז', good: true }];
  assert.ok(logEntries(g, ME, { notes }).some(e => e.textHe === 'כבשת מחוז'));
  assert.ok(!logEntries(g, ME, {}).some(e => e.textHe === 'כבשת מחוז'));
});

test('unpackSave: broken text is "no save"; a save in the old shape is moved over', () => {
  for (const bad of [null, undefined, '', 'not json', '[]', '{}', '{"format":"ages-strategy-ui-save","version":2}',
    '{"format":"ages-strategy-ui-save","version":99,"sim":"{}","ui":{}}', '{"format":"ages-strategy-ui-save","version":2,"sim":"{}","ui":{}}']) {
    assert.equal(unpackSave(bad), null);
  }
  // a game with no player is not something to continue
  const noPlayer = createGame({ provinces: map.provinces, states: start.states, characters: start.characters }, { seed: 1, winPercent: 40, playerStateId: null });
  assert.equal(unpackSave(packSave(noPlayer, newSession())), null);
  // a broken ui part falls back to defaults instead of failing
  const g = newGame();
  const odd = JSON.parse(packSave(g, newSession()));
  odd.ui = { length: 'forever', playedMs: -5, notes: 'x' };
  assert.deepEqual(unpackSave(JSON.stringify(odd)).session, { length: 'endless', playedMs: 0, freePlay: false, notes: [] });

  // the old shape: the UI fields sat inside the game state
  const old = newGame();
  for (let i = 0; i < 20; i++) tick(old);
  const clean = serialize(old);
  const dirty = { ...old, playedMs: 1234, freePlay: true, uiNotes: [{ day: 3, kind: 'gain', textHe: 'ישן', good: true }], options: { ...old.options, length: 'long' } };
  const moved = unpackSave(serialize(dirty));
  assert.ok(moved);
  assert.equal(serialize(moved.state), clean, 'the moved game has no UI fields left in it');
  assert.deepEqual(moved.session, { length: 'long', playedMs: 1234, freePlay: true, notes: dirty.uiNotes });
  // notes are capped
  const many = { ...newSession(), notes: Array.from({ length: NOTES_CAP + 40 }, (_, i) => ({ day: i, textHe: `n${i}` })) };
  const capped = unpackSave(packSave(g, many)).session.notes;
  assert.equal(capped.length, NOTES_CAP);
  assert.equal(capped.at(-1).textHe, `n${NOTES_CAP + 39}`);
});
