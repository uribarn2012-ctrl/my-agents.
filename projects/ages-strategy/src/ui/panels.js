// The screen around the map: top bar, side panel with tabs, start screen, end screen, toasts.
// Plain DOM, no framework. All numbers and sentences come from viewmodel.js; all changes to the
// game leave through `api.command(cmd)`, which the game loop passes to applyCommand.
import {
  dateHe, yearHe, gold, num1, signed1, clockHe, timeLeftMs, worldShare, graceLeft, incomeBreakdown, rulerView,
  stateSummary, armyView, armiesOf, attackPreview, recruitOptions, generalOptions, mergeOptions, provinceInfo,
  provinceActions, diplomacyActions, diplomacyRows, pendingOffers, titlesView, logEntries, relationOf,
  LENGTHS, DIFFICULTY_HE, signPct, MEN_PER_UNIT, formatMen, formatStrength,
} from './viewmodel.js';
import { armyCap, totalUnits } from '../sim/economy.js';
import { isTraitor } from '../sim/diplomacy.js';

const esc = s => String(s ?? '').replace(/[&<>"']/g, ch => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[ch]));
const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html !== undefined) e.innerHTML = html; return e; };

export const TABS = [
  ['province', 'מחוז'], ['army', 'צבא'], ['realm', 'ממלכה'], ['diplomacy', 'דיפלומטיה'], ['titles', 'תארים'], ['log', 'יומן'],
];
const REL_CLASS = { war: 'rel-war', ally: 'rel-ally', truce: 'rel-truce', neutral: 'rel-neutral', self: 'rel-self', dead: 'rel-dead' };
const CAT_HE = { plague: 'מגפה', revolt: 'מרד', invasion: 'פלישה', battle: 'קרב', war: 'מלחמה', peace: 'הסכם', title: 'תואר', good: 'שלך', bad: 'שלך', other: 'אירוע' };

/**
 * Build the whole interface inside `root`.
 * @param {HTMLElement} root
 * @param {object} api  callbacks into the game loop: command, selectProvince, selectArmy, jumpToProvince,
 *   jumpToState, setSpeed, togglePause, save, openMenu, closeOverlay, startGame, continueSaved, toStart, setUi, keepPlaying
 */
export function createUI(root, api) {
  root.innerHTML = '';
  root.dir = 'rtl';
  root.lang = 'he';
  const top = el('header', 'topbar');
  const mapWrap = el('main', 'mapwrap');
  const canvas = el('canvas', 'map');
  canvas.setAttribute('aria-label', 'מפת העולם');
  const banner = el('div', 'banner');
  const legend = el('div', 'legend', `
    <div><i class="lg lg-me"></i>המדינה שלך</div><div><i class="lg lg-war"></i>במלחמה איתך</div>
    <div><i class="lg lg-ally"></i>בעל ברית</div><div><i class="lg lg-truce"></i>הפסקת אש</div>`);
  const toasts = el('div', 'toasts');
  toasts.setAttribute('aria-live', 'polite');
  mapWrap.append(canvas, banner, legend, toasts);
  const side = el('aside', 'side');
  const tabs = el('nav', 'tabs');
  const panel = el('div', 'panel');
  side.append(tabs, panel);
  const overlay = el('div', 'overlay hidden');
  root.append(top, mapWrap, side, overlay);

  // ---------------------------------------------------------------- top bar (built once, text updated in place)
  top.innerHTML = `
    <button class="chip realm" data-k="realm" title="המדינה שלך"><i class="dot"></i><b></b></button>
    <div class="chip date" data-k="date"></div>
    <div class="chip-wrap">
      <button class="chip gold" data-k="gold" aria-expanded="false" title="לחץ כדי לראות למה"></button>
      <div class="pop" data-k="pop"></div>
    </div>
    <button class="chip" data-k="army" title="חיילים מתוך תקרת הצבא"></button>
    <button class="chip share" data-k="share" title="החלק שלך בעולם מול היעד לניצחון"><span></span><i class="bar"><i class="fill"></i><i class="goal"></i></i></button>
    <div class="chip clock hidden" data-k="clock"></div>
    <div class="spacer"></div>
    <div class="speed" role="group" aria-label="מהירות המשחק">
      <button data-s="0" title="רווח">עצור</button><button data-s="1" title="מקש 1">×1</button><button data-s="2" title="מקש 2">×2</button><button data-s="5" title="מקש 3">×5</button>
    </div>
    <button class="chip btn-top" data-k="save">שמור</button>
    <button class="chip btn-top" data-k="menu">תפריט</button>`;
  const T = {};
  for (const n of top.querySelectorAll('[data-k]')) T[n.dataset.k] = n;
  T.realm.onclick = () => api.setUi({ tab: 'realm' });
  T.army.onclick = () => api.setUi({ tab: 'army' });
  T.share.onclick = () => api.setUi({ tab: 'realm' });
  T.gold.onclick = () => api.setUi({ incomeOpen: 'toggle' });
  T.save.onclick = () => api.save(true);
  T.menu.onclick = () => api.openMenu();
  for (const b of top.querySelectorAll('.speed button')) b.onclick = () => (b.dataset.s === '0' ? api.togglePause() : api.setSpeed(Number(b.dataset.s)));
  const setText = (node, text) => { if (node.textContent !== text) node.textContent = text; };

  function updateTop(c) {
    const { state, me, ui } = c;
    const st = state.states[me];
    T.realm.querySelector('.dot').style.background = st.color;
    setText(T.realm.querySelector('b'), st.name);
    setText(T.date, dateHe(state.day));
    const inc = incomeBreakdown(state, me);
    setText(T.gold, `זהב ${gold(st.gold)} (${signed1(inc.net)} ליום)`);
    T.gold.classList.toggle('neg', inc.net < 0);
    T.gold.setAttribute('aria-expanded', String(!!ui.incomeOpen));
    T.pop.classList.toggle('open', !!ui.incomeOpen);
    const popHtml = incomeTable(inc);
    if (T.pop._html !== popHtml) { T.pop.innerHTML = popHtml; T.pop._html = popHtml; }
    setText(T.army, `צבא ${formatMen(totalUnits(st))} / ${formatMen(armyCap(state, me))}`);
    const sh = worldShare(state, me);
    setText(T.share.querySelector('span'), `עולם ${num1(sh.percent)}% · יעד ${sh.target}%`);
    T.share.querySelector('.fill').style.width = `${Math.min(100, sh.percent)}%`;
    T.share.querySelector('.goal').style.insetInlineStart = `${Math.min(100, sh.target)}%`;
    const left = timeLeftMs(c.session);
    T.clock.classList.toggle('hidden', left === null);
    if (left !== null) setText(T.clock, `נותרו ${clockHe(left)}`);
    for (const b of top.querySelectorAll('.speed button')) {
      const s = Number(b.dataset.s);
      b.classList.toggle('on', s === 0 ? c.paused : !c.paused && s === c.speed);
    }
    // banner over the map: the opening peace, or the pause
    const g = graceLeft(state);
    let text = '', cls = 'banner';
    if (c.paused && !c.over) { text = state.day === 0 ? 'המשחק מחכה לך. לחץ רווח או ×1 כדי להתחיל.' : 'המשחק עצור. רווח כדי להמשיך.'; cls += ' paused'; }
    if (g > 0) { text = `תקופת שקט: נותרו ${g} ימים. עד אז אף מדינה לא יכולה לתקוף.` + (text ? ` ${text}` : ''); cls += ' grace'; }
    setText(banner, text);
    if (banner.className !== cls) banner.className = cls;
    banner.classList.toggle('hidden', !text);
  }

  function incomeTable(inc) {
    return `<div class="pop-title">למה ${signed1(inc.net)} זהב ליום?</div><table class="money">${inc.lines.map(l =>
      `<tr><td>${esc(l.labelHe)}${l.noteHe ? `<small>${esc(l.noteHe)}</small>` : ''}</td><td class="${l.value < 0 ? 'neg' : 'pos'}">${signed1(l.value)}</td></tr>`).join('')}
      <tr class="sum"><td>סך הכול ליום</td><td class="${inc.net < 0 ? 'neg' : 'pos'}">${signed1(inc.net)}</td></tr></table>`;
  }

  // ---------------------------------------------------------------- side panel
  let acts = [];
  const on = fn => { acts.push(fn); return `data-a="${acts.length - 1}"`; };
  let lastPanelHtml = '', lastTabsHtml = '', pointerDown = false;
  // While a button in the panel is held down the panel is not redrawn, so the click lands on the button that was pressed.
  side.addEventListener('pointerdown', () => { pointerDown = true; });
  const release = () => { if (pointerDown) { pointerDown = false; setTimeout(() => api.setUi({}), 0); } };
  window.addEventListener('pointerup', release);
  window.addEventListener('pointercancel', release);
  let liveActs = [];
  side.addEventListener('click', ev => {
    const t = ev.target.closest('[data-a]');
    if (!t || t.disabled) return;
    const fn = liveActs[Number(t.dataset.a)];
    if (fn) fn(ev);
  });

  let cur = null; // the context of the render in progress
  const cmd = command => () => api.command(command);

  /** A button for an action from the view model, with its reason or note under it. */
  function actBtn(a, cls = '') {
    if (!a) return '';
    const key = `${a.id}:${JSON.stringify(a.command ?? '')}`;
    let btn;
    if (!a.enabled) btn = `<button class="btn ${cls}" disabled>${esc(a.labelHe)}</button>`;
    else if ((a.confirm || a.danger) && cur.ui.confirm === key) {
      btn = `<div class="confirm"><span>בטוח?</span><button class="btn danger" ${on(() => { api.setUi({ confirm: null }); api.command(a.command); })}>כן, ${esc(a.labelHe)}</button>
        <button class="btn ghost" ${on(() => api.setUi({ confirm: null }))}>ביטול</button></div>`;
    } else if (a.confirm || a.danger) btn = `<button class="btn danger ${cls}" ${on(() => api.setUi({ confirm: key }))}>${esc(a.labelHe)}</button>`;
    else btn = `<button class="btn ${cls}" ${on(cmd(a.command))}>${esc(a.labelHe)}</button>`;
    const under = !a.enabled && a.reasonHe ? `<div class="why">${esc(a.reasonHe)}</div>` : a.noteHe ? `<div class="note">${esc(a.noteHe)}</div>` : '';
    return `<div class="act">${btn}${under}</div>`;
  }

  const stateChip = (state, id, click = true) => {
    const st = state.states[id];
    if (!st) return '<span class="statechip">אף אחד</span>';
    const attr = click && !st.pseudo && id !== cur.me ? on(() => api.setUi({ tab: 'diplomacy', dipSel: id })) : '';
    return `<${attr ? 'button' : 'span'} class="statechip" ${attr}><i class="dot" style="background:${esc(st.color)}"></i>${esc(st.name)}</${attr ? 'button' : 'span'}>`;
  };
  const relBadge = r => (r ? `<span class="badge ${REL_CLASS[r.kind] ?? ''}">${esc(r.labelHe)}</span>` : '');
  const unitsHe = list => list.map(u => `${esc(u.menHe)} ${esc(u.nameHe)}`).join(' · ') || 'ריק';

  function partOf(army) { // "send half": the part of the army to send
    if (cur.ui.share !== 'half' || !army || army.total < 2) return undefined;
    const part = {};
    let n = 0;
    for (const [t, c] of Object.entries(army.raw)) { part[t] = Math.floor(c / 2); n += part[t]; }
    if (n < 1) { const t = Object.keys(army.raw).find(k => army.raw[k] > 0); part[t] = 1; }
    return part;
  }

  function armyCard(a, { selectable = true, full = false } = {}) {
    const { state, me, ui } = cur;
    const sel = ui.selectedArmyId === a.id;
    let h = `<div class="card army ${sel ? 'selected' : ''}">
      <div class="row"><b>${esc(a.nameHe)}</b><span class="muted">${formatMen(a.total)} חיילים</span>
      ${selectable ? (sel ? '<span class="badge rel-self">נבחר</span>' : `<button class="btn small" ${on(() => api.selectArmy(a.id, true))}>בחר</button>`) : ''}</div>
      <div class="units">${unitsHe(a.units)}</div>
      <div class="status st-${a.status}">${esc(a.statusHe)}</div>`;
    if (full) {
      h += `<div class="general">מפקד: ${a.general ? `<b>${esc(a.general.nameHe)}</b> (כוח הצבא ${signPct(a.general.armyBonus)})` : 'אין. צבא בלי מפקד נלחם בכוח רגיל.'}</div>`;
      for (const g of generalOptions(state, me, a.id)) {
        if (g.current) continue;
        const label = g.charId ? `מנה את ${g.nameHe}${g.isRuler ? ' (השליט)' : ''} למפקד: כוח הצבא ${signPct(g.bonus)}` : g.labelHe;
        h += actBtn({ ...g, id: 'general', labelHe: label }, 'small ghost');
      }
      for (const m of mergeOptions(state, me, a.id)) h += actBtn(m, 'small ghost');
    }
    return h + '</div>';
  }

  function previewBox(pv) {
    if (!pv) return '';
    const rows = pv.steps.map(s => `<tr><td>${esc(s.labelHe)}</td><td>${formatStrength(s.attack)}</td><td>${formatStrength(s.defence)}</td><td class="${s.win ? 'pos' : 'neg'}">${s.win ? 'ניצחון' : 'הפסד'}</td></tr>`).join('');
    return `<div class="preview lv-${pv.level}">
      <div class="pv-title">תחזית: ${esc(pv.verdictHe)}</div>
      ${rows ? `<table class="odds"><tr><th>מול</th><th>הכוח שלך</th><th>הכוח שלהם</th><th></th></tr>${rows}</table>` : ''}
      <div class="pv-facts">שולחים ${formatMen(pv.sent)} חיילים · צעידה ${pv.marchDays} ימים${pv.win ? ` · אחר כך מצור ${pv.siegeDays} ימים` : ''}${pv.steps.length ? ` · אבדות צפויות ${formatMen(pv.losses)}` : ''}</div>
      ${pv.bonusHe ? `<div class="pv-facts">${esc(pv.bonusHe)}</div>` : ''}
    </div>`;
  }

  const HOWTO = `<div class="card howto"><h3>איך משחקים</h3><ol>
    <li><b>המטרה:</b> להחזיק את אחוז העולם שנקבע (למעלה: "עולם · יעד").</li>
    <li><b>גיוס:</b> בלשונית "צבא" קונים חיילים בזהב, ${formatMen(1)} בכל פעם. הם מופיעים בבירה.</li>
    <li><b>פקודות:</b> בוחרים צבא (לחיצה על הדגל שלו), ואז לוחצים על מחוז שכן ובוחרים "תקוף" או "הזז". קליק ימני על מחוז עושה את זה מיד.</li>
    <li><b>מלחמה:</b> קודם מכריזים מלחמה (לשונית "דיפלומטיה" או בלוח המחוז), ו־5 ימים אחר כך אפשר לתקוף.</li>
    <li><b>מפה:</b> גרירה מזיזה, גלגלת מקרבת. רווח = עצור/המשך, 1/2/3 = מהירות, Esc = ביטול בחירה.</li></ol></div>`;

  function provinceTab() {
    const { state, me, ui } = cur;
    const info = ui.selectedProvinceId ? provinceInfo(state, ui.selectedProvinceId, me) : null;
    if (!info) return `<p class="lead">לחץ על מחוז במפה כדי לראות מי שולט בו ומה אפשר לעשות בו.</p>${HOWTO}`;
    const army = ui.selectedArmyId ? armyView(state, ui.selectedArmyId) : null;
    const myArmy = army && army.stateId === me ? army : null;
    let h = `<h2>${esc(info.nameHe)} <small>${esc(info.nameLatin ?? '')}</small>${info.isCapital ? ' <span class="badge cap">בירה</span>' : ''}</h2>
      <div class="row wrap">${stateChip(state, info.ownerId)} ${info.mine ? '<span class="badge rel-self">שלך</span>' : relBadge(info.relation)}</div>
      <dl class="facts">
        <dt>שטח</dt><dd>${esc(info.terrainHe)}<small>${esc(info.terrainNotesHe)}</small></dd>
        <dt>פיתוח</dt><dd>רמה ${info.development}<small>מחוז מפותח נותן יותר זהב ויותר מיליציה</small></dd>
        <dt>הכנסה</dt><dd>${num1(info.income)} זהב ליום<small>לפני בונוסים של השליט ושל אירועים</small></dd>
        <dt>מיליציה</dt><dd>${formatMen(info.militia)} מתוך ${formatMen(info.militiaMax)}<small>לוחמים מקומיים שמגינים על המחוז גם בלי צבא${info.militia < info.militiaMax ? '. היא מתאוששת לאט אחרי קרב' : ''}</small></dd>
      </dl>`;
    for (const s of info.sieges) h += `<div class="alert">${s.raid ? 'פשיטה מתקרבת' : 'מצור'}: ${esc(s.stateNameHe)} (${formatMen(s.total)} חיילים). ${s.raid ? 'הם יתקפו' : 'המחוז ייפול'} בעוד ${s.daysLeft} ימים${info.mine ? '. שלח לכאן צבא חזק מהם כדי לעצור אותם' : ''}.</div>`;
    for (const s of info.incoming) h += `<div class="${s.mine ? 'notice' : 'alert'}">${s.mine ? 'הצבא שלך' : `צבא של ${esc(s.stateNameHe)}`} (${formatMen(s.total)} חיילים) בדרך לכאן: יגיע בעוד ${s.daysLeft} ימים.</div>`;
    if (info.isolatedHe) h += `<div class="notice">${esc(info.isolatedHe)}</div>`;

    h += `<h3>צבאות במחוז</h3>`;
    if (!info.armies.length) h += `<p class="muted">אין כאן צבא${info.militia ? ', רק המיליציה' : ''}.</p>`;
    for (const a of info.armies) {
      h += a.mine ? armyCard(a, { full: true })
        : `<div class="card army"><div class="row">${stateChip(state, a.stateId)}<span class="muted">${formatMen(a.total)} חיילים</span></div><div class="units">${unitsHe(a.units)}</div><div class="status">${esc(a.statusHe)}</div></div>`;
    }

    // what can be done here
    const part = partOf(myArmy);
    const actions = provinceActions(state, me, info.id, ui.selectedArmyId).map(a => (part && a.command && (a.id === 'attack' || a.id === 'move') ? { ...a, command: { ...a.command, units: part } } : a));
    if (actions.length) {
      h += `<h3>פעולות</h3>`;
      if (myArmy) {
        h += `<div class="chosen">הצבא הנבחר: <b>${esc(myArmy.nameHe)}</b>, ${formatMen(myArmy.total)} חיילים ב${esc(myArmy.provinceHe)}.
          <span class="seg"><button class="${ui.share !== 'half' ? 'on' : ''}" ${on(() => api.setUi({ share: 'all' }))}>שלח את כולו</button><button class="${ui.share === 'half' ? 'on' : ''}" ${on(() => api.setUi({ share: 'half' }))}>שלח חצי</button></span></div>`;
      }
      const attack = actions.find(a => a.id === 'attack');
      if (attack && myArmy && !/לא גובל|כבר בדרך/.test(attack.reasonHe)) h += previewBox(attackPreview(state, myArmy.id, info.id, part ?? null));
      for (const a of actions) h += actBtn(a, a.id === 'attack' || a.id === 'move' ? 'primary' : '');
    } else if (info.mine) {
      h += `<p class="muted">${info.isCapital ? 'זו הבירה שלך: חיילים חדשים מופיעים כאן. לגיוס עבור ללשונית "צבא".' : 'מחוז שלך. כדי להביא לכאן צבא, בחר צבא ולחץ שוב על המחוז.'}</p>`;
    }
    return h;
  }

  function armyTab() {
    const { state, me } = cur;
    const r = recruitOptions(state, me);
    let h = `<h2>הצבא שלך</h2>
      <p class="lead">${formatMen(r.total)} חיילים מתוך ${formatMen(r.cap)}. <small>${esc(r.capHe)}</small></p>
      <h3>גיוס חיילים</h3>
      <p class="muted">חיילים חדשים מצטרפים לצבא שעומד בבירה${r.capitalHe ? ` (${esc(r.capitalHe)})` : ''}. יש לך ${gold(r.gold)} זהב.</p>`;
    for (const u of r.units) {
      const btn = (n, label = `+${formatMen(n)}`) => `<button class="btn small" title="${formatMen(n)} חיילים ב־${u.cost * n} זהב" ${u.max >= n && n > 0 ? on(cmd(u.command(n))) : 'disabled'}>${label}<small> (${u.cost * n} זהב)</small></button>`;
      h += `<div class="card unit"><div class="row"><b>${esc(u.nameHe)}</b><span class="muted">גיוס ${formatMen(1)} חיילים: ${u.cost} זהב</span></div>
        <div class="units">כוח בקרב ×${u.strength} · אחזקה ${u.upkeep} זהב ליום לכל ${formatMen(1)} · ${esc(u.notesHe)}</div>
        <div class="row wrap">${btn(1)}${btn(5)}${btn(10)}${u.max > 10 ? btn(u.max, `מקסימום: ${formatMen(u.max)}`) : ''}</div>
        ${u.reasonHe ? `<div class="why">${esc(u.reasonHe)}</div>` : ''}</div>`;
    }
    const list = armiesOf(state, me);
    h += `<h3>הצבאות שלך (${list.length})</h3>`;
    if (!list.length) h += '<p class="muted">אין לך צבא. גייס חיילים למעלה.</p>';
    for (const a of list) h += armyCard(a, { full: true });
    h += `<p class="note">כדי לתת פקודה: בחר צבא, ואז לחץ במפה על מחוז שכן. ירוק = אפשר לזוז, אדום = אפשר לתקוף, אפור = אי אפשר כרגע (הסיבה כתובה בלוח המחוז).</p>`;
    return h;
  }

  function traitsHtml(v) {
    return v.traits.map(t => `<li><b>${esc(t.nameHe)}</b> <span>${esc(t.descHe)}</span>
      <ul>${t.effects.map(e => `<li class="${e.active ? (e.good ? 'pos' : 'neg') : 'inactive'}">${esc(e.textHe)}</li>`).join('')}</ul></li>`).join('');
  }

  function realmTab() {
    const { state, me } = cur;
    const st = state.states[me];
    const v = rulerView(state, me);
    const sh = worldShare(state, me);
    const inc = incomeBreakdown(state, me);
    let h = `<h2><i class="dot big" style="background:${esc(st.color)}"></i>${esc(st.name)}</h2>
      <p class="lead">${sh.owned} מחוזות מתוך ${sh.total} (${num1(sh.percent)}%). לניצחון צריך ${sh.target}%: ${sh.need} מחוזות.</p>`;
    if (isTraitor(state, me)) h += `<div class="alert">סומנת כבוגד עד ${esc(dateHe(st.traitorUntil))}: האמון של כל המדינות בך נמוך, וקשה לכרות בריתות.</div>`;
    if (v) {
      h += `<h3>השליט</h3><div class="card ruler">
        <div class="ruler-name">${esc(v.nameHe)}<small>${esc(v.nameLatin)}</small></div>
        <div>${v.dynastyHe ? `שושלת ${esc(v.dynastyHe)} · ` : ''}${esc(v.ageHe)}</div>
        ${v.leaderless > 0 ? `<div class="alert">המדינה בלי מנהיג מוכר עוד ${v.leaderless} ימים: אף מדינה לא תכרות איתך ברית עד אז.</div>` : ''}
        <h4>תכונות האופי שלו ומה הן עושות</h4><ul class="traits">${traitsHtml(v)}</ul>
        <h4>ירושה</h4><p>${esc(v.heirHe)}</p></div>`;
    }
    h += `<h3>האוצר</h3><div class="card">${incomeTable(inc)}</div>`;
    return h;
  }

  function offersHtml() {
    const { state, me } = cur;
    return pendingOffers(state, me).map(o => `<div class="card offer"><div class="row"><i class="dot" style="background:${esc(o.color)}"></i><b>${esc(o.textHe)}</b></div>
      <div class="note">${esc(o.noteHe)} ההצעה בתוקף עוד ${o.daysLeft} ימים.</div>
      <div class="row"><button class="btn primary" ${on(cmd(o.accept))}>קבל</button><button class="btn ghost" ${on(cmd(o.decline))}>דחה</button>
      <button class="btn small ghost" ${on(() => api.setUi({ dipSel: o.from }))}>מי הם?</button></div></div>`).join('');
  }

  function diplomacyTab() {
    const { state, me, ui } = cur;
    let h = `<h2>דיפלומטיה</h2>${offersHtml()}`;
    const sel = ui.dipSel && state.states[ui.dipSel] && !state.states[ui.dipSel].pseudo ? ui.dipSel : null;
    if (sel) {
      const s = stateSummary(state, sel);
      const rel = relationOf(state, me, sel);
      const row = diplomacyRows(state, me).find(r => r.id === sel);
      h += `<button class="btn small ghost" ${on(() => api.setUi({ dipSel: null }))}>חזרה לרשימת המדינות</button>
        <div class="card"><h3><i class="dot big" style="background:${esc(s.color)}"></i>${esc(s.nameHe)}</h3>
        <div class="row wrap">${relBadge(rel)}${row?.traitor ? '<span class="badge rel-war">בוגד: ביטל ברית</span>' : ''}${row?.neighbour ? '<span class="badge">שכן שלך</span>' : ''}</div>
        <dl class="facts">
          <dt>גודל</dt><dd>${s.provinces} מחוזות · ${formatMen(s.soldiers)} חיילים</dd>
          <dt>שליט</dt><dd>${esc(s.ruler?.nameHe ?? '')}${s.ruler ? `, בן ${s.ruler.age}` : ''}<small>${(s.ruler?.traits ?? []).map(t => esc(t.nameHe)).join(' · ')}</small></dd>
          <dt>אמון</dt><dd>הם סומכים עליך ${row?.trustOfMe ?? 50} מתוך 100<small>ברית דורשת לפחות 30. אמון יורד למי שבגד בברית</small></dd>
          <dt>בעלי ברית</dt><dd>${row?.allies.length ? row.allies.map(esc).join(', ') : 'אין'}</dd>
        </dl>
        <button class="btn small ghost" ${on(() => api.jumpToState(sel))}>הצג במפה</button></div>`;
      if (row?.dead) h += '<p class="muted">המדינה הזאת נכחדה.</p>';
      for (const a of diplomacyActions(state, me, sel)) h += actBtn(a);
      return h;
    }
    const rows = diplomacyRows(state, me);
    const shown = ui.dipAll ? rows : rows.filter(r => r.order <= 4);
    h += `<p class="muted">לחץ על מדינה כדי לראות מה אפשר לעשות איתה.</p>
      <div class="seg wide"><button class="${!ui.dipAll ? 'on' : ''}" ${on(() => api.setUi({ dipAll: false }))}>שכנים ויחסים (${rows.filter(r => r.order <= 4).length})</button><button class="${ui.dipAll ? 'on' : ''}" ${on(() => api.setUi({ dipAll: true }))}>כל העולם (${rows.length})</button></div>
      <div class="list">`;
    for (const r of shown) {
      h += `<button class="rowbtn ${r.dead ? 'dead' : ''}" ${on(() => api.setUi({ dipSel: r.id }))}>
        <i class="dot" style="background:${esc(r.color)}"></i><span class="nm">${esc(r.nameHe)}</span>
        ${r.offer ? '<span class="badge cap">הצעה</span>' : ''}${relBadge(r.relation)}${r.traitor ? '<span class="badge rel-war">בוגד</span>' : ''}
        <span class="muted sm">${r.dead ? '' : `${r.provinces} מחוזות · אמון ${r.trustOfMe}`}</span></button>`;
    }
    return h + '</div>';
  }

  function titlesTab() {
    const { state, me } = cur;
    let h = `<h2>תארים</h2><p class="lead">תארים הם רשות. הם נותנים בונוס קטן למי שמחזיק אזור שלם, ולא משפיעים על הניצחון.</p>`;
    const order = { available: 0, active: 1, lapsed: 2, locked: 3 };
    for (const t of titlesView(state, me).sort((a, b) => order[a.status] - order[b.status] || (b.owned / b.need) - (a.owned / a.need))) {
      h += `<div class="card title st-${t.status}"><div class="row"><b>${esc(t.nameHe)}</b><span class="badge ${t.status === 'active' ? 'rel-ally' : t.status === 'available' ? 'cap' : ''}">${esc(t.statusHe)}</span></div>
        <div>${esc(t.requirementHe)}</div>
        <div class="progress"><i style="width:${Math.min(100, t.owned * 100 / Math.max(1, t.need))}%"></i><span>יש לך ${t.owned} מתוך ${t.need}</span></div>
        <div class="units">בונוס: ${t.bonuses.map(b => `<span class="${b.active ? '' : 'inactive'}">${esc(b.textHe)}</span>`).join(' · ')}</div>
        ${t.status === 'available' ? actBtn(t, 'primary') : ''}</div>`;
    }
    return h;
  }

  function logTab() {
    const { state, me, ui } = cur;
    const list = logEntries(state, me, { onlyMine: ui.logMine, limit: 120, notes: cur.session?.notes });
    let h = `<h2>יומן</h2><div class="seg wide"><button class="${ui.logMine ? 'on' : ''}" ${on(() => api.setUi({ logMine: true }))}>מה שנוגע לי</button><button class="${!ui.logMine ? 'on' : ''}" ${on(() => api.setUi({ logMine: false }))}>כל העולם</button></div>`;
    if (!list.length) h += `<p class="muted">${ui.logMine ? 'עוד לא קרה לך כלום. אירועים, קרבות והסכמים שלך יופיעו כאן.' : 'עוד לא קרה כלום בעולם.'}</p>`;
    h += '<div class="log">';
    for (const e of list) {
      const jump = e.provinceId ? on(() => api.jumpToProvince(e.provinceId)) : e.stateId && state.states[e.stateId] ? on(() => api.jumpToState(e.stateId)) : '';
      h += `<button class="entry cat-${e.cat} ${e.mine ? 'mine' : ''}" ${jump || 'disabled'}><span class="when">${esc(dateHe(e.day))} · ${CAT_HE[e.cat] ?? 'אירוע'}</span>${esc(e.textHe)}</button>`;
    }
    return h + '</div>';
  }

  const RENDER = { province: provinceTab, army: armyTab, realm: realmTab, diplomacy: diplomacyTab, titles: titlesTab, log: logTab };

  function updatePanel(c) {
    if (pointerDown) return;
    cur = c;
    acts = [];
    const offers = pendingOffers(c.state, c.me).length;
    const tabsHtml = TABS.map(([id, label]) => `<button class="tab ${c.ui.tab === id ? 'on' : ''}" data-tab="${id}">${label}${id === 'diplomacy' && offers ? `<span class="count">${offers}</span>` : ''}</button>`).join('');
    if (tabsHtml !== lastTabsHtml) { tabs.innerHTML = tabsHtml; lastTabsHtml = tabsHtml; }
    const html = (RENDER[c.ui.tab] ?? provinceTab)();
    liveActs = acts;
    if (html === lastPanelHtml) return;
    const where = `${c.ui.tab}:${c.ui.dipSel ?? ''}:${c.ui.selectedProvinceId ?? ''}`;
    const keepScroll = panel.dataset.where === where ? panel.scrollTop : 0;
    panel.innerHTML = html;
    panel.dataset.where = where;
    panel.scrollTop = keepScroll;
    lastPanelHtml = html;
  }
  tabs.addEventListener('click', ev => { const t = ev.target.closest('[data-tab]'); if (t) api.setUi({ tab: t.dataset.tab }); });

  // ---------------------------------------------------------------- toasts
  function toast(text, opts = {}) {
    const t = el('button', `toast ${opts.kind ?? ''}`);
    t.textContent = text;
    t.onclick = () => { opts.onClick?.(); t.remove(); };
    for (const old of [...toasts.children]) if (old.textContent === text) old.remove(); // never the same line twice
    toasts.prepend(t);
    while (toasts.children.length > 4) toasts.lastChild.remove();
    setTimeout(() => t.classList.add('out'), opts.ms ?? 7000);
    setTimeout(() => t.remove(), (opts.ms ?? 7000) + 600);
  }

  // ---------------------------------------------------------------- overlays
  const hideOverlay = () => { overlay.classList.add('hidden'); overlay.innerHTML = ''; overlay.className = 'overlay hidden'; };

  /**
   * The start screen. `model`: {state (a fresh game for looking at), saved: {nameHe, dateHe}|null, pick}
   * Returns {canvas, setSelected(id)} so the game loop can draw the preview map and react to clicks on it.
   */
  function showStart(model) {
    overlay.className = 'overlay start';
    const opt = { stateId: model.pick, difficulty: 'normal', length: 'medium', winPercent: 40, seed: model.seed, search: '' };
    const sums = Object.keys(model.state.states).map(id => stateSummary(model.state, id)).sort((a, b) => b.provinces - a.provinces);
    overlay.innerHTML = `
      <div class="start-head"><h1>תקופות</h1><p>משחק אסטרטגיה בעולם העתיק · שנת 52 לפנה״ס · 85 מדינות אמיתיות</p></div>
      <div class="start-body">
        <section class="start-list"><h3>1. בחר מדינה</h3>
          <input type="search" class="search" placeholder="חיפוש מדינה..." aria-label="חיפוש מדינה">
          <div class="states" role="listbox"></div></section>
        <section class="start-map"><canvas aria-label="מפה לבחירת מדינה"></canvas><div class="hint">אפשר גם ללחוץ על מדינה במפה. גרירה מזיזה, גלגלת מקרבת.</div></section>
        <section class="start-opts">
          <div class="pick"></div>
          <h3>2. הגדרות</h3>
          <div class="field"><label>רמת הקושי של היריבים</label><div class="seg wide" data-f="difficulty">${Object.entries(DIFFICULTY_HE).map(([k, v]) => `<button data-v="${k}">${v}</button>`).join('')}</div></div>
          <div class="field"><label>אורך המשחק</label><div class="seg wide" data-f="length">${Object.entries(LENGTHS).map(([k, v]) => `<button data-v="${k}">${v.labelHe}<small>${v.noteHe}</small></button>`).join('')}</div>
            <div class="note len-note"></div></div>
          <div class="field"><label for="winp">אחוז העולם שצריך כדי לנצח: <b class="winv"></b></label><input id="winp" type="range" min="15" max="80" step="5" value="40"></div>
          <div class="field"><label for="seed">מספר מזל (אותו מספר = אותו משחק)</label><div class="row"><input id="seed" type="number" min="1" max="999999999" value="${opt.seed}"><button class="btn small ghost" data-k="dice">הגרל</button></div></div>
          <button class="btn primary big" data-k="go">התחל משחק</button>
          <div class="confirm hidden" data-k="ask" role="alertdialog" aria-label="למחוק את המשחק השמור?"><span>יש משחק שמור. להתחיל חדש ולמחוק אותו?</span><button class="btn danger" data-k="yes">כן, התחל חדש</button><button class="btn ghost" data-k="no">ביטול</button></div>
          ${model.saved ? `<button class="btn big ghost" data-k="cont">המשך משחק שמור<small>${esc(model.saved.nameHe)} · ${esc(model.saved.dateHe)}</small></button>` : ''}
        </section>
      </div>`;
    const q = s => overlay.querySelector(s);
    const list = q('.states'), pick = q('.pick');
    const drawList = () => {
      const s = opt.search.trim();
      list.innerHTML = sums.filter(x => !s || x.nameHe.includes(s) || x.id.includes(s.toLowerCase())).map(x =>
        `<button role="option" class="rowbtn ${x.id === opt.stateId ? 'on' : ''}" data-id="${x.id}" aria-selected="${x.id === opt.stateId}"><i class="dot" style="background:${esc(x.color)}"></i><span class="nm">${esc(x.nameHe)}</span><span class="muted sm">${x.provinces} מחוזות</span></button>`).join('') || '<p class="muted">לא נמצאה מדינה כזאת.</p>';
    };
    const drawPick = () => {
      const s = sums.find(x => x.id === opt.stateId);
      if (!s) { pick.innerHTML = ''; return; }
      const v = s.ruler;
      pick.innerHTML = `<div class="card"><h2><i class="dot big" style="background:${esc(s.color)}"></i>${esc(s.nameHe)}</h2>
        <div class="hintline">${esc(s.hintHe)}</div>
        <dl class="facts"><dt>גודל</dt><dd>${s.provinces} מחוזות · ${formatMen(s.soldiers)} חיילים · ${signed1(s.income)} זהב ליום</dd>
        <dt>בירה</dt><dd>${esc(s.capitalHe)}</dd>
        <dt>שליט</dt><dd>${esc(v?.nameHe ?? '')}${v ? `, בן ${v.age}` : ''}<small>${esc(v?.nameLatin ?? '')}${v?.dynastyHe ? ` · שושלת ${esc(v.dynastyHe)}` : ''}</small></dd>
        <dt>שכנים</dt><dd>${s.neighbours.length ? s.neighbours.slice(0, 6).map(n => esc(n.nameHe)).join(', ') + (s.neighbours.length > 6 ? ` ועוד ${s.neighbours.length - 6}` : '') : 'אין ביבשה'}</dd></dl>
        ${v ? `<ul class="traits compact">${v.traits.map(t => `<li><b>${esc(t.nameHe)}</b>: ${t.effects.map(e => `<span class="${e.active ? (e.good ? 'pos' : 'neg') : 'inactive'}">${esc(e.textHe)}</span>`).join(', ')}</li>`).join('')}</ul>` : ''}</div>`;
    };
    const drawOpts = () => {
      for (const seg of overlay.querySelectorAll('.seg[data-f]')) for (const b of seg.children) b.classList.toggle('on', b.dataset.v === opt[seg.dataset.f]);
      q('.winv').textContent = `${opt.winPercent}%`;
      q('.len-note').textContent = LENGTHS[opt.length].minutes
        ? `אחרי ${LENGTHS[opt.length].noteHe} של משחק (בלי זמן העצירה) המשחק נגמר, ומי שמחזיק הכי הרבה אדמה מנצח. מי שמגיע ל־${opt.winPercent}% קודם מנצח מיד.`
        : `אין שעון: משחקים עד שמישהו מגיע ל־${opt.winPercent}% מהעולם. המשחק נשמר לבד ואפשר לחזור אליו.`;
    };
    const setSelected = id => {
      if (!model.state.states[id] || model.state.states[id].pseudo) return;
      opt.stateId = id; drawList(); drawPick();
      list.querySelector('.on')?.scrollIntoView({ block: 'nearest' });
      model.onPick?.(id);
    };
    list.addEventListener('click', ev => { const b = ev.target.closest('[data-id]'); if (b) setSelected(b.dataset.id); });
    q('.search').addEventListener('input', ev => { opt.search = ev.target.value; drawList(); });
    for (const seg of overlay.querySelectorAll('.seg[data-f]')) seg.addEventListener('click', ev => { const b = ev.target.closest('[data-v]'); if (b) { opt[seg.dataset.f] = b.dataset.v; drawOpts(); } });
    q('#winp').addEventListener('input', ev => { opt.winPercent = Number(ev.target.value); drawOpts(); });
    q('#seed').addEventListener('input', ev => { opt.seed = Math.max(1, Math.floor(Number(ev.target.value)) || 1); });
    q('[data-k=dice]').onclick = () => { opt.seed = model.rollSeed(); q('#seed').value = opt.seed; };
    const go = () => api.startGame({ playerStateId: opt.stateId, botDifficulty: opt.difficulty, length: opt.length, winPercent: opt.winPercent, seed: opt.seed });
    const ask = q('[data-k=ask]');
    // A new game takes the one save slot, so with a saved game the player is asked first.
    q('[data-k=go]').onclick = () => {
      if (!model.saved) { go(); return; }
      ask.classList.remove('hidden'); ask.scrollIntoView({ block: 'nearest' }); q('[data-k=no]').focus();
    };
    q('[data-k=yes]').onclick = go;
    q('[data-k=no]').onclick = () => { ask.classList.add('hidden'); q('[data-k=go]').focus(); };
    if (model.saved) q('[data-k=cont]').onclick = () => api.continueSaved();
    drawList(); drawPick(); drawOpts();
    return { canvas: q('.start-map canvas'), setSelected, selected: () => opt.stateId };
  }

  /** The end of a game. `m`: {kind:'win'|'lose'|'other'|'time', titleHe, textHe, facts:[[label, value]], canContinue} */
  function showEnd(m) {
    overlay.className = `overlay end end-${m.kind}`;
    overlay.innerHTML = `<div class="dialog"><h1>${esc(m.titleHe)}</h1><p class="lead">${esc(m.textHe)}</p>
      <dl class="facts">${m.facts.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>
      <div class="row center"><button class="btn primary big" data-k="new">משחק חדש</button>
      ${m.canContinue ? '<button class="btn big ghost" data-k="keep">המשך לשחק בכל זאת</button>' : ''}
      <button class="btn big ghost" data-k="look">הסתכל על המפה</button></div></div>`;
    overlay.querySelector('[data-k=new]').onclick = () => api.toStart();
    overlay.querySelector('[data-k=look]').onclick = () => hideOverlay();
    const keep = overlay.querySelector('[data-k=keep]');
    if (keep) keep.onclick = () => api.keepPlaying();
  }

  function showMenu(m) {
    overlay.className = 'overlay menu';
    overlay.innerHTML = `<div class="dialog"><h1>תפריט</h1>
      <p class="lead">${esc(m.textHe)}</p>
      <div class="col"><button class="btn primary big" data-k="back">חזרה למשחק</button>
      <button class="btn big ghost" data-k="save">שמור עכשיו</button>
      <button class="btn big ghost" data-k="new">משחק חדש (המשחק הזה נשמר)</button></div>${HOWTO}</div>`;
    overlay.querySelector('[data-k=back]').onclick = () => api.closeOverlay();
    overlay.querySelector('[data-k=save]').onclick = () => { api.save(true); api.closeOverlay(); };
    overlay.querySelector('[data-k=new]').onclick = () => api.toStart();
  }

  return {
    canvas, mapWrap, overlay,
    update(c) { updateTop(c); updatePanel(c); },
    toast, showStart, showEnd, showMenu, hideOverlay,
    overlayOpen: () => !overlay.classList.contains('hidden'),
    setGameVisible(v) { for (const n of [top, mapWrap, side]) n.classList.toggle('hidden', !v); },
  };
}
