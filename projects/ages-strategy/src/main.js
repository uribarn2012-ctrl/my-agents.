// The game loop and the glue between the simulation, the map and the panels.
// The simulation is only ever changed in two ways: tick(state) once per game day, and
// applyCommand(state, command) for every order of the player.
import mapData from '../data/map_52bc.json' with { type: 'json' };
import startData from '../data/start_52bc.json' with { type: 'json' };
import { makeRng } from './sim/rng.js';
import { createGame, tick } from './sim/state.js';
import { applyCommand } from './sim/commands.js';
import { checkEnd } from './sim/win.js';
import { newSession, packSave, unpackSave, NOTES_CAP } from './ui/savefile.js';
import { provinceLabel } from './sim/events.js';
import { drawMap, provinceAt, armyAt, geometryOf } from './ui/render.js';
import { makeCamera, screenToWorld, zoomAt, clampCamera, centreOn, fitBox, fitWorld } from './ui/camera.js';
import { createUI } from './ui/panels.js';
import { snapshot, diff } from './ui/observer.js';
import {
  dateHe, yearHe, worldShare, graceLeft, provinceActions, armyTargets, armyView, pendingOffers, timeLeftMs,
  leaderByLand, LENGTHS, DIFFICULTY_HE, scaleTextHe,
} from './ui/viewmodel.js';

export { makeRng, createGame, tick };

const SAVE_KEY = 'ages-strategy-save-v1';
const DAYS_PER_SECOND = { 1: 2, 2: 4, 5: 10 }; // game days per real second at each speed
const AUTOSAVE_DAYS = 60;

const scenario = () => ({ provinces: mapData.provinces, states: startData.states, characters: startData.characters });

function boot() {
  const root = document.getElementById('app');
  const game = { state: null, session: null, me: null, paused: true, speed: 1, acc: 0, over: null, mode: 'start', wasRunning: false };
  const view = { tab: 'province', selectedProvinceId: null, selectedArmyId: null, hoverProvinceId: null, share: 'all', dipSel: null, dipAll: false, logMine: true, confirm: null, incomeOpen: false };
  const seen = new WeakSet(); // log and news lines the player was already told about
  const seenOffers = new Set();
  let dirty = true, lastPanel = 0, glide = null, startScreen = null, previewState = null;
  const cam = makeCamera(), startCam = makeCamera();

  const api = {
    command(cmd) {
      if (!game.state || game.over?.locked) return false;
      const ok = applyCommand(game.state, cmd);
      if (!ok) ui.toast('הפקודה לא בוצעה: התנאים השתנו. הסיבה מופיעה ליד הכפתור.', { kind: 'bad', ms: 4000 });
      else if (cmd.type === 'raiseArmy' && !view.selectedArmyId) {
        const cap = game.state.states[game.me].capital;
        const a = Object.values(game.state.armies).find(x => x.stateId === game.me && x.provinceId === cap && !x.targetProvinceId);
        if (a) view.selectedArmyId = a.id;
      }
      dirty = true;
      return ok;
    },
    selectProvince(id) { view.selectedProvinceId = id; view.confirm = null; if (id) view.tab = 'province'; dirty = true; },
    selectArmy(id, jump = false) {
      const a = game.state.armies[id];
      if (!a) return;
      view.selectedArmyId = id; dirty = true;
      if (jump) { view.selectedProvinceId = a.provinceId; api.jumpToProvince(a.provinceId, false); }
    },
    jumpToProvince(id, select = true) {
      const g = geometryOf(game.state).byId[id];
      if (!g) return;
      if (select) api.selectProvince(id);
      const zoom = Math.max(cam.zoom, 1.6);
      glide = { x: g.cx - cam.w / (2 * zoom), y: g.cy - cam.h / (2 * zoom), zoom };
    },
    jumpToState(id) {
      const st = game.state.states[id];
      const box = realmBox(game.state, id);
      if (!box) return;
      const c = fitBox({ ...cam }, box, 0.3, 2.4);
      glide = { x: c.x, y: c.y, zoom: c.zoom };
      if (st?.capital) { view.selectedProvinceId = st.capital; dirty = true; }
    },
    setSpeed(s) { if (game.over?.locked) return; game.speed = s; game.paused = false; dirty = true; },
    togglePause() { if (game.over?.locked) return; game.paused = !game.paused; if (game.paused) save(); dirty = true; },
    save(tell) { const ok = save(); if (tell) ui.toast(ok ? 'המשחק נשמר.' : 'לא הצלחתי לשמור: אין מקום בדפדפן.', { kind: ok ? 'good' : 'bad', ms: 3000 }); },
    openMenu() {
      game.wasRunning = !game.paused; game.paused = true; save();
      const o = game.state.options, len = game.session.freePlay ? 'endless' : game.session.length;
      ui.showMenu({ textHe: `${game.state.states[game.me].name} · ${dateHe(game.state.day)} · יריבים: ${DIFFICULTY_HE[o.botDifficulty] ?? 'רגיל'} · אורך: ${LENGTHS[len]?.labelHe ?? 'מתמשך'} · מספר מזל ${o.seed}` });
    },
    closeOverlay() { ui.hideOverlay(); if (game.wasRunning) game.paused = false; game.wasRunning = false; dirty = true; },
    setUi(patch) {
      for (const [k, v] of Object.entries(patch)) view[k] = v === 'toggle' ? !view[k] : v;
      if ('tab' in patch || 'dipSel' in patch) view.confirm = patch.confirm ?? null;
      dirty = true;
    },
    startGame(opts) {
      const state = createGame(scenario(), { seed: opts.seed, winPercent: opts.winPercent, playerStateId: opts.playerStateId, botDifficulty: opts.botDifficulty });
      begin(state, newSession({ length: opts.length }));
      save();
    },
    continueSaved() { const s = loadSaved(); if (s) begin(s.state, s.session); },
    toStart() { if (game.state && !game.over) save(); showStart(); },
    keepPlaying() {
      game.session.freePlay = true; // the clock and the win rule stop ending the game; the sim state is not touched
      game.over = null; ui.hideOverlay(); dirty = true;
    },
  };
  const ui = createUI(root, api);
  const ctx = ui.canvas.getContext('2d');

  // ---------------------------------------------------------------- saving
  function save() {
    if (!game.state || game.mode !== 'game') return false;
    try { localStorage.setItem(SAVE_KEY, packSave(game.state, game.session)); return true; } catch { return false; }
  }
  function loadSaved() {
    try {
      return unpackSave(localStorage.getItem(SAVE_KEY));
    } catch { return null; }
  }

  // ---------------------------------------------------------------- starting and ending
  function realmBox(state, id) {
    const geo = geometryOf(state);
    let box = null;
    for (const g of geo.list) {
      if (state.provinces[g.id].owner !== id) continue;
      box = box ?? { minX: Infinity, minY: Infinity, maxX: -Infinity, maxY: -Infinity };
      box.minX = Math.min(box.minX, g.minX); box.maxX = Math.max(box.maxX, g.maxX);
      box.minY = Math.min(box.minY, g.minY); box.maxY = Math.max(box.maxY, g.maxY);
    }
    return box;
  }

  function begin(state, session) {
    game.state = state; game.session = session; game.me = state.options.playerStateId; game.mode = 'game';
    game.paused = true; game.speed = 1; game.acc = 0; game.over = null;
    for (const e of state.log ?? []) seen.add(e);
    for (const e of state.news ?? []) seen.add(e);
    seenOffers.clear();
    Object.assign(view, { tab: 'province', selectedProvinceId: state.states[game.me].capital ?? null, selectedArmyId: null, hoverProvinceId: null, dipSel: null, confirm: null, incomeOpen: false });
    const own = Object.values(state.armies).find(a => a.stateId === game.me);
    if (own) view.selectedArmyId = own.id;
    startScreen = null;
    ui.hideOverlay(); ui.setGameVisible(true);
    resize();
    const box = realmBox(state, game.me);
    if (box) fitBox(cam, box, 0.45, 2.2); else fitWorld(cam);
    glide = null; dirty = true;
    const end = judge();
    if (end) finish(end);
  }

  function showStart() {
    game.mode = 'start'; game.paused = true; game.over = null;
    ui.setGameVisible(false);
    previewState = createGame(scenario(), { seed: 1, winPercent: 40, playerStateId: null });
    const saved = loadSaved();
    startScreen = ui.showStart({
      state: previewState, pick: 'arverni', seed: rollSeed(), rollSeed,
      saved: saved ? { nameHe: saved.state.states[saved.state.options.playerStateId].name, dateHe: dateHe(saved.state.day) } : null,
      onPick(id) { const box = realmBox(previewState, id); if (box) { const c = fitBox({ ...startCam }, box, 1.1, 1.6); startGlide = { x: c.x, y: c.y, zoom: c.zoom }; } },
    });
    controls(startScreen.canvas, startCam, {
      click(wx, wy) { const p = provinceAt(previewState, wx, wy); if (p) startScreen.setSelected(previewState.provinces[p].owner); },
    });
    resize();
    fitWorld(startCam);
    startScreen.setSelected('arverni');
  }
  let startGlide = null;
  const rollSeed = () => 1 + Math.floor(Math.random() * 999999); // only picks which game to deal; the game itself never uses Math.random

  /** Is the game over? The simulation's own rule first, then the clock of a timed game. */
  function judge() {
    const s = game.state;
    const end = checkEnd(s);
    if (end.playerDefeated) return { kind: 'lose', winner: end.winner ?? null };
    if (game.session.freePlay) return null;
    if (end.winner) return { kind: end.winner === game.me ? 'win' : 'other', winner: end.winner };
    if (timeLeftMs(game.session) === 0) { const w = leaderByLand(s); return { kind: 'time', winner: w }; }
    return null;
  }

  function finish(end) {
    const s = game.state, me = game.me;
    game.over = { ...end, locked: end.kind === 'lose' };
    game.paused = true;
    save();
    const sh = worldShare(s, me);
    const wName = end.winner ? s.states[end.winner].name : '';
    const mine = end.winner === me;
    const text = {
      win: `${s.states[me].name} שולטת ב־${Math.round(sh.percent)}% מהעולם, יותר מהיעד (${sh.target}%). העולם העתיק שלך.`,
      lose: `איבדת את המחוז האחרון שלך. ${s.states[me].name} נמחקה מהמפה.`,
      other: `${wName} הגיעה ל־${Math.round(worldShare(s, end.winner).percent)}% מהעולם לפניך, וניצחה.`,
      time: mine ? `הזמן נגמר, ואתה מחזיק הכי הרבה אדמה בעולם: ${sh.owned} מחוזות.` : `הזמן נגמר. ${wName} מחזיקה הכי הרבה אדמה (${worldShare(s, end.winner).owned} מחוזות), ואתה ${sh.owned}.`,
    }[end.kind];
    ui.showEnd({
      kind: end.kind === 'time' ? (mine ? 'win' : 'other') : end.kind,
      titleHe: end.kind === 'win' || (end.kind === 'time' && mine) ? 'ניצחון!' : end.kind === 'lose' ? 'הובסת' : 'המשחק נגמר',
      textHe: text,
      facts: [['תאריך', dateHe(s.day)], ['שנים ששיחקת', String(Math.floor(s.day / 365))], ['המחוזות שלך', `${sh.owned} מתוך ${sh.total}`], ['יריבים', DIFFICULTY_HE[s.options.botDifficulty] ?? 'רגיל']],
      canContinue: end.kind !== 'lose',
    });
  }

  // ---------------------------------------------------------------- one game day
  function stepDay() {
    const s = game.state, me = game.me, notes = game.session.notes;
    const before = snapshot(s, me);
    const hadGrace = graceLeft(s) > 0;
    tick(s);
    for (const n of diff(before, s, me)) {
      notes.push(n);
      ui.toast(n.textHe, { kind: n.good ? 'good' : 'bad', onClick: n.provinceId ? () => api.jumpToProvince(n.provinceId) : undefined });
    }
    if (notes.length > NOTES_CAP) notes.splice(0, notes.length - NOTES_CAP);
    for (let i = (s.log?.length ?? 0) - 1; i >= 0 && !seen.has(s.log[i]); i--) {
      const e = s.log[i]; seen.add(e);
      if (e.stateId === me) ui.toast(scaleTextHe(e.textHe), { kind: 'event', ms: 12000, onClick: () => api.jumpToProvince(e.provinceId) });
    }
    for (let i = (s.news?.length ?? 0) - 1; i >= 0 && !seen.has(s.news[i]); i--) {
      const e = s.news[i]; seen.add(e);
      if (e.otherId === me) ui.toast(e.textHe, { kind: e.kind === 'war' || e.kind === 'betrayal' ? 'bad' : 'good', ms: 10000, onClick: () => api.setUi({ tab: 'diplomacy', dipSel: e.stateId }) });
    }
    for (const o of pendingOffers(s, me)) {
      const key = `${o.kind}|${o.from}|${s.day - (30 - o.daysLeft)}`;
      if (seenOffers.has(key)) continue;
      seenOffers.add(key);
      ui.toast(`${o.textHe} לחץ כדי לענות.`, { kind: 'event', ms: 12000, onClick: () => api.setUi({ tab: 'diplomacy', dipSel: null }) });
    }
    if (hadGrace && graceLeft(s) === 0) ui.toast('תקופת השקט נגמרה. מעכשיו אפשר להכריז מלחמה, וגם עליך.', { kind: 'event', ms: 10000 });
    if (view.selectedArmyId && !s.armies[view.selectedArmyId]) {
      const next = Object.values(s.armies).find(a => a.stateId === me && a.provinceId === view.selectedProvinceId) ?? null;
      view.selectedArmyId = next ? next.id : null;
    }
    const end = judge();
    if (end) finish(end);
    else if (s.day % AUTOSAVE_DAYS === 0) save();
    dirty = true;
  }

  // ---------------------------------------------------------------- map controls (mouse, wheel, touch)
  function controls(canvas, camera, on) {
    const pts = new Map();
    let moved = 0, pinch = 0;
    const pos = ev => { const r = canvas.getBoundingClientRect(); return [ev.clientX - r.left, ev.clientY - r.top]; };
    canvas.addEventListener('pointerdown', ev => {
      if (ev.button > 0) return;
      canvas.setPointerCapture?.(ev.pointerId);
      pts.set(ev.pointerId, pos(ev)); moved = 0;
      if (pts.size === 2) { const [a, b] = [...pts.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); }
    });
    canvas.addEventListener('pointermove', ev => {
      const p = pos(ev), old = pts.get(ev.pointerId);
      if (!old) { on.hover?.(...screenToWorld(camera, p[0], p[1])); return; }
      pts.set(ev.pointerId, p);
      if (pts.size === 1) {
        moved += Math.abs(p[0] - old[0]) + Math.abs(p[1] - old[1]);
        if (moved > 5) { camera.x -= (p[0] - old[0]) / camera.zoom; camera.y -= (p[1] - old[1]) / camera.zoom; clampCamera(camera); on.moved?.(); }
      } else if (pts.size === 2) {
        const [a, b] = [...pts.values()];
        const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        if (pinch > 0 && d > 0) zoomAt(camera, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, d / pinch, true);
        pinch = d; moved = 99; on.moved?.();
      }
    });
    const up = ev => {
      const had = pts.delete(ev.pointerId);
      if (had && pts.size === 0 && moved <= 5 && ev.type === 'pointerup') { const p = pos(ev); on.click?.(...screenToWorld(camera, p[0], p[1]), p[0], p[1]); }
    };
    canvas.addEventListener('pointerup', up);
    canvas.addEventListener('pointercancel', up);
    canvas.addEventListener('pointerleave', () => on.hover?.(NaN, NaN));
    canvas.addEventListener('wheel', ev => {
      ev.preventDefault();
      const p = pos(ev);
      zoomAt(camera, p[0], p[1], Math.exp(-Math.max(-120, Math.min(120, ev.deltaY)) * 0.0022), true);
      on.moved?.();
    }, { passive: false });
    canvas.addEventListener('contextmenu', ev => { ev.preventDefault(); const p = pos(ev); on.order?.(...screenToWorld(camera, p[0], p[1])); });
  }

  /** "Send it there": the chosen army attacks or marches to the province, or a toast says why not. */
  function order(provinceId) {
    const s = game.state;
    const a = view.selectedArmyId ? armyView(s, view.selectedArmyId) : null;
    if (!a || a.stateId !== game.me) { ui.toast('בחר קודם צבא שלך: לחץ על הדגל שלו במפה.', { ms: 4000 }); return; }
    const act = provinceActions(s, game.me, provinceId, a.id).find(x => x.id === 'attack' || x.id === 'move');
    api.selectProvince(provinceId);
    if (!act) return;
    if (!act.enabled) { ui.toast(act.reasonHe, { kind: 'bad', ms: 6000 }); return; }
    let command = act.command;
    if (view.share === 'half' && a.total >= 2) {
      const units = {};
      for (const [t, n] of Object.entries(a.raw)) units[t] = Math.floor(n / 2);
      if (Object.values(units).some(n => n > 0)) command = { ...command, units };
    }
    if (api.command(command)) ui.toast(`${a.nameHe} יצא ${act.id === 'attack' ? 'לתקוף את' : 'אל'} ${provinceLabel(s, provinceId)}.`, { kind: 'good', ms: 3500 });
  }

  controls(ui.canvas, cam, {
    moved() { glide = null; },
    hover(wx, wy) { const id = provinceAt(game.state, wx, wy); if (id !== view.hoverProvinceId) view.hoverProvinceId = id; },
    click(wx, wy, sx, sy) {
      if (!game.state || game.mode !== 'game') return;
      const m = armyAt(game.state, cam, { playerId: game.me }, sx, sy);
      if (m && m.mine) { view.selectedArmyId = m.armyIds[0]; api.selectProvince(m.provinceId); return; }
      api.selectProvince(m ? (m.kind === 'idle' ? m.provinceId : m.targetId ?? m.provinceId) : provinceAt(game.state, wx, wy));
    },
    order(wx, wy) { const id = provinceAt(game.state, wx, wy); if (id && game.mode === 'game' && !game.over?.locked) order(id); },
  });

  window.addEventListener('keydown', ev => {
    if (game.mode !== 'game' || ev.ctrlKey || ev.metaKey || ev.altKey) return;
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(ev.target?.tagName ?? '')) return;
    if (ev.key === 'Escape') {
      if (ui.overlayOpen()) { if (!game.over) api.closeOverlay(); else ui.hideOverlay(); }
      else if (view.incomeOpen) api.setUi({ incomeOpen: false });
      else if (view.selectedArmyId) api.setUi({ selectedArmyId: null });
      else api.selectProvince(null);
      return;
    }
    if (ui.overlayOpen()) return;
    if (ev.code === 'Space') { ev.preventDefault(); api.togglePause(); }
    else if (ev.key === '1') api.setSpeed(1);
    else if (ev.key === '2') api.setSpeed(2);
    else if (ev.key === '3') api.setSpeed(5);
  });

  document.addEventListener('visibilitychange', () => {
    if (game.mode !== 'game') return;
    if (document.hidden) { game.wasHiddenRunning = !game.paused; game.paused = true; save(); }
    else if (game.wasHiddenRunning) { game.paused = false; game.wasHiddenRunning = false; }
    dirty = true;
  });
  window.addEventListener('pagehide', () => { if (!game.over) save(); });

  function sizeCanvas(canvas, camera) {
    const r = canvas.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    camera.w = r.width; camera.h = r.height; camera.dpr = dpr;
    const W = Math.round(r.width * dpr), H = Math.round(r.height * dpr);
    if (canvas.width !== W || canvas.height !== H) { canvas.width = W; canvas.height = H; }
    clampCamera(camera);
  }
  function resize() {
    sizeCanvas(ui.canvas, cam);
    if (startScreen) sizeCanvas(startScreen.canvas, startCam);
  }
  window.addEventListener('resize', resize);
  if (typeof ResizeObserver !== 'undefined') new ResizeObserver(resize).observe(ui.mapWrap);

  const ease = (camera, to) => {
    camera.x += (to.x - camera.x) * 0.18; camera.y += (to.y - camera.y) * 0.18; camera.zoom += (to.zoom - camera.zoom) * 0.18;
    return Math.abs(to.x - camera.x) < 0.5 && Math.abs(to.y - camera.y) < 0.5 && Math.abs(to.zoom - camera.zoom) < 0.002;
  };

  // ---------------------------------------------------------------- the frame
  let last = performance.now();
  function frame(now) {
    requestAnimationFrame(frame);
    const dt = Math.min(250, now - last); // a long gap (hidden tab, slow frame) never turns into a burst of days
    last = now;
    if (game.mode === 'start') {
      if (!startScreen) return;
      if (startGlide && ease(startCam, startGlide)) startGlide = null;
      drawMap(startScreen.canvas.getContext('2d'), previewState, startCam, { playerId: startScreen.selected() });
      return;
    }
    const s = game.state;
    if (!game.paused && !game.over) {
      game.session.playedMs += dt;
      game.acc += dt * DAYS_PER_SECOND[game.speed] / 1000;
      let n = 0;
      while (game.acc >= 1 && n < 6 && !game.over && !game.paused) { stepDay(); game.acc -= 1; n += 1; }
      if (game.acc > 2) game.acc = 0;
      if (timeLeftMs(game.session) !== null) dirty = true;
    }
    if (glide && ease(cam, glide)) glide = null;
    drawMap(ctx, s, cam, {
      playerId: game.me, selectedProvinceId: view.selectedProvinceId, hoverProvinceId: view.hoverProvinceId, selectedArmyId: view.selectedArmyId,
      targets: view.selectedArmyId ? armyTargets(s, game.me, view.selectedArmyId) : null,
    });
    if (dirty && now - lastPanel > 110) {
      dirty = false; lastPanel = now;
      ui.update({ state: s, me: game.me, session: game.session, ui: view, paused: game.paused, speed: game.speed, over: game.over });
    }
  }

  // a handle for tests and for poking at the game from the browser console
  window.__ages = { game, view, cam, api, ui, step: n => { for (let i = 0; i < n && !game.over; i++) stepDay(); } };

  showStart();
  requestAnimationFrame(frame);
}

if (typeof document !== 'undefined' && document.getElementById('app')) boot();
