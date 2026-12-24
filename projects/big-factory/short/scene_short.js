// ===== The Big FACTory: Mongol Empire, VERTICAL SHORT. Uses ch8 engine.js + scene.js + scene2.js helpers + ch1 beats =====
const ST = TL.starts, DU = TL.durs, TEND = TL.end;
const bs_ = k => ST[k] - .1, be_ = k => (k + 1 < ST.length ? ST[k + 1] - .1 : TEND);
const P0 = G3.pts;
Object.assign(C, {
  shj: { deel: '#f5f1e0', sash: '#d4a017', hat: 'turban', hatC: '#fdfaf0', hatT: '#1abc9c', beard: 1, long: 1, hair: '#2a1a10', skin: '#d9a273', s: 1.06, mh: 380 },
  dk: { deel: '#25252d', sash: '#25252d', hat: 'fur', hatC: '#16161c', hatT: '#16161c', skin: '#25252d', hair: '#16161c', pants: '#1d1d24', boot: '#101016', s: .9 },
});
const SQ = (lt, f, a = 1) => Math.sin(lt * f) * a;
const sparkMk = '<path d="M0 -26 L7 -7 L26 0 L7 7 L0 26 L-7 7 L-26 0 L-7 -7 Z" fill="#fff6b0" stroke="#fff" stroke-width="2"/>';
const birdG = parent => mk(parent, '<path class="bw" d="M-30 0 Q-15 -16 0 0 Q15 -16 30 0" stroke="#2b2b33" stroke-width="5" fill="none" stroke-linecap="round"/>');
function flap(b, t, x, y, s = 1) { setT(b, x, y, 0, s); b.querySelector('.bw').setAttribute('d', `M-30 ${8 * Math.sin(t * 9)} Q-15 ${-16 * Math.sin(t * 9) - 4} 0 0 Q15 ${-16 * Math.sin(t * 9) - 4} 30 ${8 * Math.sin(t * 9)}`); }
const wrap = (v, m) => ((v % m) + m) % m;

// ---------- segment builder with explicit times, pan and zoom ----------
function S2(bs, be, build, o = {}) {
  const g = el('g', { display: 'none' }, STAGE), cam = el('g', {}, g), ui = el('g', {}, g);
  window.__BG = []; const u0 = build(cam, ui), bgs = window.__BG; window.__BG = null;
  const seg = { g, cam, ui, bs, be, focus: o.focus || [960, 640], pan: o.pan == null ? 960 : o.pan, zoom: o.zoom || [1, 1.04], noCam: !!o.map, map: !!o.map, upd: (lt, ...r) => { for (const f of bgs) f(lt); return u0(lt, ...r); } };
  SEGS.push(seg); return seg;
}
const SS = (a, b, build, o) => S2(bs_(a), be_(b), build, o);

// ---------- ONE persistent map (created before any segment so overlays stay above it) ----------
const MAPG = el('g', { display: 'none' }, STAGE);
const M = mapG3(MAPG);
const rKor = rz(M, G3.kor, P0.korea[0] - 10, P0.korea[1]), rRus = rz(M, G3.rusZ, 700, 380), rHor = rz(M, G3.horde, 700, 400),
  rPol = rz(M, G3.pol, P0.poland[0] + 30, P0.poland[1]), rHun = rz(M, G3.hun, P0.hungary[0] + 30, P0.hungary[1]), rEmp = rz(M, G3.emp, 1120, 470);
const shieldMk = '<path d="M-30 -36 L30 -36 L30 6 Q30 34 0 48 Q-30 34 -30 6 Z" fill="#2a6fbf" stroke="#1a1a1a" stroke-width="6" stroke-linejoin="round"/><path d="M-30 -36 L30 -36 L30 -12 L-30 -12 Z" fill="#fff"/>';
const MI = {
  dot: M.add(P0.mongolia, '<circle r="11" fill="#e2362b" stroke="#1a1a1a" stroke-width="4"/>', { op: 0 }),
  lMon: M.label('MONGOLIA', P0.mongolia, 44, { dy: -34, op: 0 }),
  lChn: M.label('', [0, 0], 1, { op: 0 }),
  lKhw: M.label('KHWAREZM', [P0.khw[0], P0.khw[1] + 10], 30, { op: 0 }),
  sh1: M.add(P0.legnica, shieldMk, { op: 0 }), sh2: M.add(P0.mohi, shieldMk, { op: 0 }),
  lPol: M.label('POLAND', [P0.legnica[0], P0.legnica[1] - 20], 26, { op: 0 }), lHun: M.label('HUNGARY', [P0.mohi[0], P0.mohi[1] + 30], 26, { op: 0 }),
  q: M.add(P0.burkhan, '<text class="t big" font-size="120" y="40" style="fill:#ffd84a;stroke-width:14">?</text>', { op: 0 }),
};
// per-window camera keyframes [t, cx, cy, s]
const MW = [
  { a: ST[9] + 3.2, b: be_(9), kf: [[ST[9] + 3.2, 1335, 400, 5], [be_(9), 1250, 430, 1.7]] },
  { a: bs_(12), b: be_(12), kf: [[bs_(12), 1420, 440, 3.6], [be_(12), 1420, 440, 3.0]] },
  { a: bs_(14), b: be_(15), kf: [[bs_(14), 1040, 480, 1.9], [be_(14), 1000, 480, 1.5]] },
  { a: bs_(16), b: be_(20), kf: [[bs_(16), 520, 375, 3.2], [bs_(17) + 3.4, 520, 375, 2.9], [bs_(18) + 2.2, 1030, 450, .86], [bs_(19) + 1.5, 1015, 450, .89], [bs_(20), 1000, 450, .94], [be_(20), 1381, 382, 4]] },
];
function mapOnAt(t) { return MW.find(w => t >= w.a && t < w.b + .25); }
const mix01 = (a, b, k) => a + (b - a) * k;
function mapUpd(t, w) {
  const k = w.kf; let c = k[0], i = 0;
  for (; i < k.length - 1; i++) if (t < k[i + 1][0]) break;
  const A = k[Math.min(i, k.length - 1)], Bk = k[Math.min(i + 1, k.length - 1)], u = A === Bk ? 0 : easeIO(lin(t, A[0], Bk[0]));
  M.cam(mix01(A[1], Bk[1], u), mix01(A[2], Bk[2], u), mix01(A[3], Bk[3], u));
  const a12 = bs_(12), a14 = bs_(14), a16 = bs_(16), a17 = bs_(17), a18 = bs_(18), a20 = bs_(20), a21 = bs_(21), a9 = ST[9] + 3.2;
  M.mon(t >= a12 + .1 || t >= a18 ? RED : '#f3ad45');
  M.red('jin', 300 * easeOut(lin(t, a12 + .1, a12 + 1.7))); M.red('khw', 380 * easeOut(lin(t, a14 + .5, a14 + 2.7)));
  rKor(150 * easeOut(lin(t, a18 + .2, a18 + 1.0))); rRus(420 * easeOut(lin(t, a16, a16 + .9))); rHor(420 * easeOut(lin(t, a16, a16 + .9)), .8);
  const ret = easeIO(lin(t, a17 + 1.2, a17 + 2.8));
  rPol(135 * easeOut(lin(t, a16 + 1.5, a16 + 2.4)) * (1 - ret)); rHun(135 * easeOut(lin(t, a16 + 3.0, a16 + 3.8)) * (1 - ret));
  rEmp(1000 * easeIO(lin(t, a18 + .9, a18 + 3.7)));
  const op = (g, v) => g.setAttribute('opacity', clamp(v).toFixed(2));
  op(MI.dot, t < a12 ? lin(t, a9 + .3, a9 + .8) : 0); op(MI.lMon, t < a12 ? lin(t, a9 + .6, a9 + 1.1) : 0);
  op(MI.lChn, lin(t, a12 + .4, a12 + .8) * (1 - lin(t, a14 - .1, a14))); op(MI.lKhw, lin(t, a14 + .3, a14 + .8) * (1 - lin(t, a16 - .1, a16)));
  op(MI.sh1, lin(t, a16 + .3, a16 + .7) * (1 - lin(t, a16 + 2.0, a16 + 2.4))); op(MI.sh2, lin(t, a16 + .3, a16 + .7) * (1 - lin(t, a16 + 3.4, a16 + 3.8)));
  op(MI.lPol, lin(t, a16 + .3, a16 + .7) * (1 - lin(t, a17, a17 + .4))); op(MI.lHun, lin(t, a16 + .3, a16 + .7) * (1 - lin(t, a17, a17 + .4)));
  op(MI.q, lin(t, a20 + .2, a20 + .6) * (.75 + .25 * Math.sin(t * 7)));
}

// ================= 0 / 24: the SAME grassy hill (loop) =================
let HILL = null;
function hillBuild(g, u) {
  const sc = scenery(g, { sky: 'dawn', hill: HDAWN, h: 640, clouds: 5, cloudC: '#f7e6dc', cloudO: .65, wind: 1, grass: 130, sun: [1450, 560], sunC: '#ffd9a0' });
  const birds = [0, 1, 2].map(() => birdG(g)), hk = [['HIS GRAVE', 190], ['HAS NEVER', 345], ['BEEN FOUND', 500]].map(([s, y]) => [bigG(u, s, 150), y]);
  return (t, first) => {
    sc(t); birds.forEach((b, i) => flap(b, t + i * 1.7, 560 + wrap(i * 430 + t * 28, 900), 250 + i * 70 + SQ(t + i, 1.1, 14), .9));
    hk.forEach(([h, y], i) => { if (first) show(h, t, 1.0 + i * .45, 960, y, i % 2 ? 2 : -2, 6.0 + i * .1); else h.setAttribute('opacity', 0); });
  };
}
const s0 = S2(0, be_(0), (g, u) => { HILL = hillBuild(g, u); return lt => HILL(lt, true); }, { zoom: [1, 1.04] }); s0.first = true;
// (segment 24 is added at the end, sharing this exact group)

// ================= 1: Tick's watch spins backwards, Tick lands =================
const WATCH = `<circle r="270" fill="url(#gHalo)"/><rect x="-26" y="-252" width="52" height="46" rx="10" fill="#d4a017" stroke="#1a1a1a" stroke-width="8"/><circle r="200" fill="#f1c40f" stroke="#1a1a1a" stroke-width="10"/><circle r="168" fill="#fff6dc" stroke="#1a1a1a" stroke-width="6"/>${[...Array(12)].map((_, i) => `<line x1="0" y1="-150" x2="0" y2="${i % 3 ? -134 : -120}" stroke="#1a1a1a" stroke-width="${i % 3 ? 5 : 9}" transform="rotate(${i * 30})"/>`).join('')}<g class="hh"><path d="M-9 14 L0 -95 L9 14Z" fill="#1a1a1a"/></g><g class="mh"><path d="M-6 18 L0 -140 L6 18Z" fill="#c0392b"/></g><circle r="12" fill="#1a1a1a"/>`;
SS(1, 1, (g, u) => {
  const sc = scenery(g, { sky: 'night', hill: HNIGHT, stars: 1, moon: [1500, 150], clouds: 2, cloudC: '#3a4562', cloudO: .4, h: 640, grassC: '#1c2a24' });
  const w = mk(u, WATCH, { opacity: 0 }), hh = w.querySelector('.hh'), mh = w.querySelector('.mh'), yr = bigG(u, '2025', 220, { fill: '#ffd84a' }), tk = tickG(g), fl = mk(u, '<rect x="-100" y="-100" width="2200" height="1300" fill="#fff"/>', { opacity: 0 });
  return lt => {
    sc(lt); const k = easeIO(lin(lt, .05, 1.1));
    show(w, lt, .02, 960, 470, 0, 1e9, 1.1); hh.setAttribute('transform', `rotate(${-lt * 300})`); mh.setAttribute('transform', `rotate(${-lt * 1900})`);
    yr.querySelector('text').textContent = k >= .999 ? 'c. 1162' : Math.round(lerp(2025, 1162, k)); show(yr, lt, .02, 960, 860);
    const drop = lt < .8 ? -700 : lerp(-700, 1020, easeOut(lin(lt, .8, 1.15)));
    tickAt(tk, 1400, lt < .8 ? -700 : drop, .4, lt < .8 ? 0 : 1);
    fl.setAttribute('opacity', (lt > 1.1 && lt < 1.6) ? .85 * (1 - lin(lt, 1.1, 1.6)) : 0);
  };
}, { zoom: [1.04, 1] });

// ================= 2: young Temujin =================
SS(2, 2, (g, u) => {
  const sc = scenery(g, { sky: 'day', sun: [1500, 170], clouds: 4, grass: 100, wind: 1 });
  const tem = P(g, C.tem), tag = tagG(u, 'TEMÜJIN', 100, { fill: '#7b241c' }), yr = bigG(u, 'c. 1162', 140, { fill: '#ffd84a' }), tk = tickG(g);
  return lt => {
    sc(lt); const m = lin(lt, 0, 1.2), x = lerp(520, 960, easeOut(m));
    tem.place(x, 960, 1.9, 1, 0, tem.walk(lt, 9, 20, m < 1)); tem.face(m < 1 ? 'n' : 'h');
    show(yr, lt, .05, 960, 250, -2); show(tag, lt, .35, 960, 500, 2);
    tickAt(tk, 1380, 1030, .3, pop(lt, .4, .4));
  };
});

// ================= 3: father poisoned (ch1 beat 4) + clan leaves (ch1 beat 5) =================
SS(3, 3, (g, u) => {
  const ga = el('g', {}, g), ua = el('g', {}, u), gb = el('g', {}, g), ub = el('g', {}, u), f4 = CH1_4(ga, ua), f5 = CH1_5(gb, ub), cut = 4.1;
  return lt => {
    const A = lt < cut; for (const e of [ga, ua]) e.setAttribute('display', A ? 'inline' : 'none'); for (const e of [gb, ub]) e.setAttribute('display', A ? 'none' : 'inline');
    if (A) f4(lt, 0, 4); else f5(lt - cut, 0, 5);
  };
}, { pan: lt => lerp(960, 1220, easeIO(lin(lt, 3.6, 4.4))) });

// ================= 4: roots and fish =================
SS(4, 4, (g, u) => {
  const sc = scenery(g, { sky: 'day', sun: [1500, 160], clouds: 3, grass: 70 });
  mk(g, '<path d="M1060 700 Q1400 730 1960 700 L1960 800 Q1500 835 1020 780 Z" fill="#2f63c9"/><path d="M1200 735 q40 -10 80 0 t80 0 M1500 765 q40 -10 80 0 t80 0" stroke="#bfe0ff" stroke-width="5" fill="none"/>');
  const hoe = P(g, Object.assign({}, C.hoe, { holdR: '<line x1="0" y1="0" x2="50" y2="60" stroke="#6b4a2a" stroke-width="9" stroke-linecap="round"/>' })), tem = P(g, C.tem), bush = bushG(g), fish = mk(g, fishMk()), root = mk(g, '<path d="M0 0 L-6 40 M0 0 L8 36 M0 0 L0 46" stroke="#b5835a" stroke-width="9" stroke-linecap="round"/><circle r="9" fill="#8a6a40" stroke="#1a1a1a" stroke-width="3"/>');
  const a = tagG(u, 'ROOTS', 70, { fill: '#8a5a2b' }), b = tagG(u, '& FISH', 70, { fill: '#2f63c9' });
  return lt => {
    sc(lt); const dg = SQ(lt, 6); hoe.place(700, 940, 1.5, 1, 14, Math.abs(dg) * 3); hoe.walk(lt, 9, 0, false); hoe.arm('R', -20 + dg * 30); hoe.arm('L', 10); hoe.face('n');
    setT(root, 800, 940 - Math.max(0, dg) * 40, 0, 1.1); setT(bush, 560, 950, 0, 1.2);
    tem.place(1230, 900, 1.6, 1, 0, 0); tem.walk(lt, 9, 0, false); tem.arm('R', -50 + SQ(lt, 3, 10)); tem.face('n');
    const fk = (lt * 1.2) % 1; fish.setAttribute('opacity', fk > .35 && fk < .95 ? 1 : 0); setT(fish, 1420 + fk * 90, 780 - Math.sin(Math.PI * clamp((fk - .35) / .6)) * 170, fk * 300 - 150, 1.2);
    show(a, lt, .15, 700, 560, -3); show(b, lt, 1.0, 1260, 560, 3);
  };
}, { pan: 1000 });

// ================= 5: captured, wooden collar (ch1 beat 22, sped up) =================
SS(5, 5, (g, u) => { const f = CH1_22(g, u); return lt => f(lt * 1.6, 0, 6.4); }, { pan: 1000 });

// ================= 6: river hiding (ch1 24), wool cart (ch1 25) + spear one inch from his face =================
SS(6, 6, (g, u) => {
  const ga = el('g', {}, g), ua = el('g', {}, u), gb = el('g', {}, g), ub = el('g', {}, u), f24 = CH1_24(ga, ua), f25 = CH1_25(gb, ub), cut = 2.5;
  const inset = el('g', {}, u); mk(inset, '<clipPath id="spclip"><circle r="300"/></clipPath>');
  const cg = el('g', { 'clip-path': 'url(#spclip)' }, inset), face = portrait(cg, C.temT, 0, 0, 300, '#f1c40f'), spear = mk(cg, '<rect x="-10" y="-9" width="640" height="18" rx="5" fill="#6b4423" stroke="#1a1a1a" stroke-width="4"/><path d="M0 -26 L-90 0 L0 26 Z" fill="#cfd6dc" stroke="#1a1a1a" stroke-width="5" stroke-linejoin="round"/>');
  const tg = tagG(u, 'ONE INCH!', 96, { fill: '#c0392b' }), sw = tagG(u, 'SPEARS!', 80, { fill: '#555' });
  return lt => {
    const A = lt < cut; for (const e of [ga, ua]) e.setAttribute('display', A ? 'inline' : 'none'); for (const e of [gb, ub]) e.setAttribute('display', A ? 'none' : 'inline');
    if (A) f24(lt * 1.3, 0, 3.4); else f25(Math.min(4.4, (lt - cut) * 1.35), 0, 5.2);
    const s = pop(lt, 4.1, .3) * (1 - lin(lt, 5.9, 6.2)); inset.setAttribute('opacity', s > .02 ? 1 : 0); setT(inset, 960, 540, 0, s * .95);
    const k = easeOut(lin(lt, 4.3, 4.85)); setT(spear, lerp(900, 250, k) + (lt > 4.85 ? SQ(lt, 40, 2) : 0), SQ(lt, 3, 6), 0, 1); face.pp.face(lt > 4.4 ? 'o' : 'n');
    show(sw, lt, 4.3, 960, 150, -3, 4.9); show(tg, lt, 4.95, 960, 940, 2, 6.2);
  };
}, { pan: lt => lt < 2.5 ? 960 : 1090 });

// ================= 7: promoted for talent, not family =================
SS(7, 7, (g, u) => {
  const sc = scenery(g, { sky: 'day', sun: [1500, 170], clouds: 4, grass: 100, wind: 1 });
  const gen = P(g, C.yes), nob = P(g, C.guyK), h1 = P(g, C.nomM), h2 = P(g, Object.assign({}, C.nomM, { hat: 'tall', hatC: '#f1c40f', hatT: '#c0392b', sash: '#f1c40f', deel: '#2e86c1' }));
  const X = mk(u, xMark, { opacity: 0 }), pf = poof(u), sp = [0, 1, 2].map(() => mk(u, sparkMk));
  const t1 = tagG(u, 'FAMILY', 80, { fill: '#7d1f1f' }), t2 = tagG(u, 'TALENT', 80, { fill: '#1e8449' }), t3 = tagG(u, 'PROMOTED!', 80, { fill: '#ff6a00' });
  return lt => {
    sc(lt); const e1 = lin(lt, 0, .9), e2 = lin(lt, 2.3, 3.3), swap = lt > 4.3;
    gen.place(560, 960, 1.35, 1, 0, 0); gen.walk(lt, 9, 0, false); gen.face(lt > 2.8 ? 'h' : 'n'); if (lt > 3.0) gen.arm('R', -60 + SQ(lt, 4, 8)); else gen.free('R');
    const nx = lt < 2.0 ? lerp(1700, 1140, easeOut(e1)) : lerp(1140, 1900, easeIn3(lin(lt, 2.0, 3.0)));
    nob.place(nx, 960, 1.35, lt < 2.0 ? -1 : 1, 0, nob.walk(lt, 9, 22, lt < .9 || lt > 2.0)); nob.face(lt > 1.7 ? 's' : 'h'); nob.g.setAttribute('display', nx > 1850 ? 'none' : 'inline');
    h1.place(lerp(1800, 1140, easeOut(e2)), 960, 1.35, -1, 0, h1.walk(lt, 9, 22, e2 < 1)); h1.face(lt > 3.3 ? 'o' : 'n'); h1.g.setAttribute('display', lt > 2.2 && !swap ? 'inline' : 'none');
    h2.place(1140, 960, 1.35, -1, 0, SQ(lt, 8, 4)); h2.walk(0, 9, 0, false); h2.face('h'); h2.arm('L', -150); h2.arm('R', 150); h2.g.setAttribute('display', swap ? 'inline' : 'none');
    show(t1, lt, .6, 1140, 400, -3, 2.9); show(X, lt, 1.7, 1140, 760, 0, 2.6, 2); show(t2, lt, 3.0, 1140, 400, 3, 4.4); show(t3, lt, 4.5, 1140, 380, -2);
    show(pf, lt, 4.3, 1140, 780, 0, 4.9, .9); sp.forEach((s, i) => show(s, lt, 4.5 + i * .12, 1060 + i * 90, 650 - i * 60, i * 20, 5.4, 1.1));
  };
}, { pan: 1000 });
const easeIn3 = k => k * k * k;

// ================= 8: archer shot his horse -> general; JEBE = ARROW =================
SS(8, 8, (g, u) => {
  const sc = scenery(g, { sky: 'warm', clouds: 3, grass: 100, wind: 1, h: 620 });
  const hz = H(g, { coat: '#8b5a2b', blanket: '#c0392b', rider: Object.assign({}, C.yes, { s: 1 }) }), gen = P(g, C.yes), arc = P(g, Object.assign({}, C.nomM, { holdL: bowH })), arc2 = P(g, Object.assign({}, C.nomM, { hat: 'helmet', hatC: '#9aa0a6', sash: '#f1c40f', deel: '#c0392b' })), ar = mk(g, arrowMk), pf = poof(u), sp = [0, 1, 2].map(() => mk(u, sparkMk));
  const t1 = tagG(u, 'A GENERAL!', 80, { fill: '#ff6a00' }), jb = bigG(u, 'JEBE = ARROW', 120, { fill: '#ffd84a' });
  return lt => {
    sc(lt); const dr = easeIO(lin(lt, .3, 1.1)), fly = lin(lt, 1.1, 1.6), hit = lt > 1.6, run = easeIn3(lin(lt, 2.0, 3.6));
    const hx = hit ? 1250 + (lt < 2.0 ? Math.sin(Math.PI * lin(lt, 1.6, 2.0)) * 30 : 0) + run * 1100 : 1250;
    const by = hz.gallop(lt, 9, hit ? 16 : 0, hit); hz.place(hx, 960, 1.0, 1, 0, by + (lt > 1.6 && lt < 2.0 ? Math.sin(Math.PI * lin(lt, 1.6, 2.0)) * 60 : 0));
    if (hz.rider) { hz.rider.place(-8, -182 + 100, 1, 1, 0, 0); hz.rider.face(hit ? 'o' : 'n'); hz.rider.g.setAttribute('display', lt < 2.0 ? 'inline' : 'none'); }
    const swap = lt > 3.0; arc.g.setAttribute('display', swap ? 'none' : 'inline'); arc2.g.setAttribute('display', swap ? 'inline' : 'none');
    arc.place(560, 960, 1.35, 1, 0, 0); arc.walk(lt, 9, 0, false); archerPose(arc, dr); arc.face(lt > 1.8 ? 'o' : 'n');
    arc2.place(560, 960, 1.35, 1, 0, SQ(lt, 8, 3)); arc2.walk(0, 9, 0, false); arc2.face('h'); arc2.arm('L', -150); arc2.arm('R', 150);
    ar.setAttribute('opacity', fly > 0 && fly < 1 ? 1 : 0); setT(ar, lerp(660, 1180, fly), lerp(800, 760, fly) - Math.sin(Math.PI * fly) * 40, 4, 1.2);
    const gx = lt < 2.0 ? 1250 : lerp(1250, 900, easeIO(lin(lt, 2.2, 3.0))); gen.place(gx, 960, 1.35, -1, 0, gen.walk(lt, 9, 20, lt > 2.2 && lt < 3.0)); gen.face(lt > 3.0 ? 'h' : 'o'); gen.g.setAttribute('display', lt >= 2.0 ? 'inline' : 'none');
    gen.mark('!', lt, 2.0, 2.9); show(pf, lt, 1.6, 1250, 800, 0, 2.2, .9); show(pf, lt, 3.0, 560, 800, 0, 3.5, .9);
    sp.forEach((s, i) => show(s, lt, 3.1 + i * .12, 480 + i * 90, 640 - i * 50, i * 20, 4.0, 1.1));
    show(t1, lt, 3.3, 640, 380, -3, 5.6); show(jb, lt, 3.7, 960, 200, -2);
  };
}, { pan: 1000 });

// ================= 9a: 1206, every tribe, Genghis Khan =================
S2(bs_(9), ST[9] + 3.5, (g, u) => {
  const sc = scenery(g, { sky: 'day', sun: [1500, 170], clouds: 4, grass: 100, wind: 1 });
  mk(g, '<ellipse cx="960" cy="960" rx="260" ry="34" fill="#7d8a59" stroke="#1a1a1a" stroke-width="5"/>');
  const khan = P(g, C.yes), crowd = [C.mon, C.mon2, C.mong, C.tol, C.oge, C.per, C.nomM, C.war].map(c => P(g, c)), kt = tagG(u, 'TEMÜJIN', 90, { fill: '#7b241c' }), gk = bigG(u, 'GENGHIS KHAN', 130, { fill: '#ffd84a' }), yr = bigG(u, '1206', 150, { fill: '#fff' }), sp = [0, 1, 2, 3].map(() => mk(u, sparkMk));
  const pos = [[470, 930, .95], [620, 960, 1.05], [760, 985, 1.15], [1160, 985, 1.15], [1300, 960, 1.05], [1450, 930, .95], [540, 1000, 1.2], [1380, 1000, 1.2]];
  return lt => {
    sc(lt); khan.place(960, 925, 1.3, 1, 0, 0); khan.walk(lt, 9, 0, false); khan.face(lt > 1.4 ? 'h' : 'n'); if (lt > 1.4) { khan.arm('L', -160); khan.arm('R', 160); }
    crowd.forEach((c, i) => { const [x, y, s] = pos[i], j = lt > 1.4 ? Math.abs(SQ(lt + i, 7, 1)) * 14 : 0; c.place(x, y, s, x < 960 ? 1 : -1, 0, j); c.walk(0, 9, 0, false); c.face(lt > 1.4 ? 'h' : 'n'); if (lt > 1.4) { c.arm('L', -150); c.arm('R', 150); } });
    show(yr, lt, .1, 960, 200, -2, 1.4); show(kt, lt, .3, 960, 520, 2, 1.4); show(gk, lt, 1.5, 960, 320, -2, 1e9, 1, true);
    sp.forEach((s, i) => show(s, lt, 1.6 + i * .1, 640 + i * 230, 640 - (i % 2) * 90, i * 15, 2.8, 1.2));
  };
}, { pan: 960 });
// 9b: map, tiny red dot in Mongolia
S2(ST[9] + 3.2, be_(9), (g, u) => { const t = tagG(u, 'ONE TINY DOT', 80, { fill: '#7b241c' }); return lt => show(t, lt, .9, 960, 300, -2); }, { map: true });

// ================= 10: spare horses, shooting while galloping =================
SS(10, 10, (g, u) => {
  const sc = scenery(g, { sky: 'day', sun: [1560, 170], clouds: 4, grass: 60, wind: 1, h: 600 }), spd = speedG(g, 780, 1060, 16);
  const R = [[690, .62, C.mon, '#8b5a2b', '#a0703c'], [850, .82, C.mon2, '#6b4423', '#c9a066'], [1010, 1.02, C.tol, '#4a2f1a', '#8b5a2b']].map(([y, s, rc, coat, c2]) => ({ y, s, h: H(g, { coat, blanket: '#c0392b', rider: Object.assign({}, rc, { s: 1, holdL: bowH }) }), s1: H(g, { coat: c2 }), s2: H(g, { coat: '#d8d0c0' }), ar: mk(g, arrowMk) }));
  const a = tagG(u, 'SPARE HORSES', 70, { fill: '#8a5a2b' }), b = tagG(u, 'SHOOT WHILE GALLOPING', 62, { fill: '#c0392b' });
  return lt => {
    sc(lt); spd(lt, 1.4);
    R.forEach((r, i) => {
      const x0 = 1180 + SQ(lt * .9 + i, 1.3, 18); ride(r.h, lt + i * .25, x0, r.y, r.s, 1, true, 24);
      const k = ((lt * .9 + i * .33) % 1), draw = easeIO(lin(k, 0, .6)); archerPose(r.h.rider, draw); r.h.rider.face('h');
      r.s1.place(x0 - 330 * r.s, r.y, r.s * .95, 1, 0, r.s1.gallop(lt + i * .25 + .5, 8, 24, true)); r.s2.place(x0 - 640 * r.s, r.y, r.s * .9, 1, 0, r.s2.gallop(lt + i * .25 + 1, 8, 24, true));
      const f = lin(k, .62, 1); r.ar.setAttribute('opacity', f > 0 && f < 1 ? 1 : 0); setT(r.ar, x0 + 120 * r.s + f * 700, r.y - 270 * r.s - f * 40, 0, 1.1 * r.s + .3);
    });
    show(a, lt, .3, 960, 130, -2, 2.8); show(b, lt, 2.9, 960, 130, 2);
  };
}, { pan: 1000 });

// ================= 11: fake retreat =================
SS(11, 11, (g, u) => {
  const sc = scenery(g, { sky: 'warm', clouds: 3, grass: 60, wind: 1, h: 600 }), spd = speedG(g, 780, 1060, 16, '#7a6b3a');
  const mon = [0, 1].map(i => H(g, { coat: i ? '#6b4423' : '#8b5a2b', blanket: '#c0392b', rider: Object.assign({}, C.mon, { s: 1 }) })), amb = [0, 1].map(() => H(g, { coat: '#4a2f1a', blanket: '#c0392b', rider: Object.assign({}, C.tol, { s: 1 }) }));
  const foe = [0, 1].map(i => H(g, { coat: '#5d6d7e', blanket: '#2a6fbf', rider: Object.assign({}, C.tat, { s: 1, hat: 'helmet', hatC: '#9aa0a6', deel: '#2a6fbf' }) }));
  const a1 = arrowG(u), a2 = arrowG(u), t1 = tagG(u, 'FAKE RETREAT', 76, { fill: '#7b241c' }), t2 = tagG(u, 'TURN AROUND!', 76, { fill: '#c0392b' }), t3 = tagG(u, 'TRAPPED!', 90, { fill: '#555' }), pf = poof(u);
  return lt => {
    sc(lt); const flee = lt < 2.2, k = lin(lt, 0, 2.2); spd(lt, flee ? 1.6 : .2);
    mon.forEach((h, i) => { const x = flee ? lerp(930, 1260, k) + i * 210 : lerp(1260, 1230, easeOut(lin(lt, 2.2, 3.0))) + i * 210; ride(h, lt + i * .3, x, 930 + i * 40, 1, flee ? 1 : -1, true, 22); h.rider.face(flee ? 's' : 'h'); });
    foe.forEach((h, i) => { const x = flee ? lerp(330, 800, k) + i * 230 : 800 + i * 230; ride(h, lt + i * .2, x, 920 + i * 45, 1, 1, flee, 22); h.rider.face(flee ? 'a' : 'o'); if (!flee) h.rider.mark('!', lt, 2.4, 3.6); });
    const am = lin(lt, 2.4, 3.2); amb.forEach((h, i) => { ride(h, lt + i, lerp(-300, 430, easeOut(am)) + i * 190, 950 + i * 30, 1, 1, am < 1, 22); h.rider.face('a'); h.g.setAttribute('display', lt > 2.4 ? 'inline' : 'none'); });
    polyArrow(a1, partial([[560, 260], [1160, 260]], lin(lt, .2, 1.4)), '#f1c40f'); polyArrow(a2, partial([[1320, 420], [900, 420]], lin(lt, 2.2, 3.0)), RED);
    show(t1, lt, .2, 960, 130, -2, 2.1); show(t2, lt, 2.2, 960, 130, 2, 3.4); show(t3, lt, 3.5, 960, 130, -2); show(pf, lt, 2.2, 1100, 820, 0, 2.8, 1);
  };
}, { pan: 1000 });

// ================= 12: red spreads into northern China (map) =================
SS(12, 12, (g, u) => { const t = tagG(u, 'NORTHERN CHINA', 70, { fill: '#7b241c' }); return lt => show(t, lt, .35, 960, 210, -2); }, { map: true });

// ================= 13: shah, 450 merchants, ambassador =================
SS(13, 13, (g, u) => {
  const sc = scenery(g, { sky: 'warm', hill: HD, clouds: 3, grass: 70, wind: 1 });
  mk(g, '<g stroke="#1a1a1a" stroke-width="7" stroke-linejoin="round"><rect x="1130" y="760" width="240" height="190" rx="14" fill="#d4a017"/><rect x="1110" y="560" width="30" height="390" fill="#b8860b"/><rect x="1360" y="560" width="30" height="390" fill="#b8860b"/><path d="M1090 570 L1250 480 L1410 570 Z" fill="#c0392b"/></g>');
  const shah = P(g, C.shj), mer = [C.bou, C.cn, C.cap1, C.cap2].map(c => P(g, c)), cart = cartG(g), amb = P(g, Object.assign({}, C.per, { holdR: scrollMk(40, 60) })), X = mk(u, xMark, { opacity: 0 }), X2 = mk(u, xMark, { opacity: 0 }), pf = [0, 1, 2].map(() => poof(u));
  const t1 = tagG(u, '450 MERCHANTS', 76, { fill: '#8a5a2b' }), t2 = tagG(u, 'AN AMBASSADOR', 70, { fill: '#16a085' });
  return lt => {
    sc(lt); const w1 = easeOut(lin(lt, .1, 1.6)), gone = lt > 2.6; shah.place(1250, 950, 1.3, -1, 0, 0); shah.walk(0, 9, 0, false); shah.face(lt > 1.8 ? 'a' : 'n'); if (lt > 1.8) { shah.arm('R', -100 + SQ(lt, 9, 12)); } shah.mark('a', lt, 1.9, 4.6);
    cart.set(lerp(150, 480, w1), 960, .8, w1 * 6); cart.g.setAttribute('display', gone ? 'none' : 'inline');
    mer.forEach((m, i) => { m.place(lerp(380, 600, w1) + i * 110, 970, 1.05, 1, 0, m.walk(lt, 9, 20, w1 < 1)); m.face(lt > 1.8 ? 'o' : 'n'); m.g.setAttribute('display', gone ? 'none' : 'inline'); });
    const ax = lerp(150, 760, easeOut(lin(lt, 3.2, 4.4))); amb.place(ax, 960, 1.3, 1, 0, amb.walk(lt, 9, 22, lt > 3.2 && lt < 4.4)); amb.face(lt > 4.5 ? 'o' : 'n'); amb.g.setAttribute('display', lt > 3.1 && lt < 5.0 ? 'inline' : 'none');
    show(t1, lt, .3, 700, 340, -3, 2.5); show(X, lt, 2.0, 640, 820, 0, 3.4, 2.4); show(pf[0], lt, 2.6, 500, 840, 0, 3.1, 1.1); show(pf[1], lt, 2.75, 700, 860, 0, 3.2, 1.0);
    show(t2, lt, 3.3, 700, 340, 3, 4.9); show(X2, lt, 4.6, 760, 800, 0, 5.5, 2); show(pf[2], lt, 5.0, 760, 840, 0, 5.6, 1.1);
  };
}, { pan: 960 });

// ================= 14: BIG MISTAKE; red sweeps across Central Asia (map) =================
SS(14, 14, (g, u) => {
  const bm = bigG(u, 'BIG MISTAKE', 150, { fill: '#e2362b' }), tk = tickG(u), t2 = tagG(u, 'THAT EMPIRE: GONE', 62, { fill: '#7b241c' });
  return lt => { show(bm, lt, .15, 960, 230, -3, 1.9, 1, true); tickAt(tk, 1240, 1060, .26, pop(lt, .35, .4) * (1 - lin(lt, 1.9, 2.2))); show(t2, lt, 2.2, 960, 230, 2); };
}, { map: true });

// ================= 15: sons and grandsons =================
SS(15, 15, (g, u) => {
  const sc = scenery(g, { sky: 'dusk', hill: HDUSK, sun: [260, 560], sunC: '#ffb26b', clouds: 3, grass: 70, wind: 1, grassC: '#4d5530' }), spd = speedG(g, 800, 1060, 14);
  const gen = portrait(u, C.yes, 960, 300, 150, '#f1c40f'), yr = tagG(u, '1227', 70, { fill: '#555' });
  const sons = [[C.oge, '#4a2f1a', 1.0, 1080, 960], [C.tol, '#8b5a2b', .95, 760, 930], [C.mon, '#6b4423', .9, 1400, 930]].map(([c, coat, s, x, y]) => ({ h: H(g, { coat, blanket: '#c0392b', rider: Object.assign({}, c, { s: 1 }) }), s, x, y }));
  const kids = [C.kidA, C.kidB, C.kid2].map((c, i) => ({ h: H(g, { coat: '#a0703c', rider: Object.assign({}, c, { s: 1 }) }), x: 560 + i * 330, y: 820 }));
  const a = tagG(u, 'HIS SONS', 70, { fill: '#7d1f1f' }), b = tagG(u, '& GRANDSONS', 70, { fill: '#ff6a00' });
  return lt => {
    sc(lt); spd(lt, 1.2); const fade = 1 - lin(lt, .9, 1.5); gen.g.setAttribute('opacity', fade); show(yr, lt, .1, 960, 480, 0, 1.5);
    kids.forEach((k, i) => { ride(k.h, lt + i * .3, k.x + SQ(lt, 1.4 + i, 14), k.y, .6, 1, true, 20); k.h.rider.face('h'); });
    sons.forEach((s, i) => { ride(s.h, lt + i * .4, s.x + SQ(lt, 1.2 + i * .3, 16), s.y, s.s, 1, true, 24); s.h.rider.face('h'); });
    show(a, lt, 1.0, 960, 150, -2, 2.3); show(b, lt, 2.2, 960, 150, 2);
  };
}, { pan: 1000, focus: [960, 1000], zoom: [1.12, 1.18] });

// ================= 16 / 17: 1241 two armies, then Great Khan dies (map) =================
SS(16, 16, (g, u) => {
  const ar = [arrowG(u), arrowG(u)], y1 = tagG(u, '1241', 100, { fill: '#555' }), y2 = tagG(u, 'ONE WEEK', 90, { fill: '#c0392b' }), a = bigG(u, '2 ARMIES', 130, { fill: '#fff' });
  return lt => {
    marrow(M, ar[0], [P0.rus, [540, 335], [P0.legnica[0] + 30, P0.legnica[1]]], lin(lt, 1.0, 1.9));
    marrow(M, ar[1], [[P0.kiev[0] + 10, P0.kiev[1]], [520, 392], [P0.mohi[0] + 30, P0.mohi[1]]], lin(lt, 2.4, 3.3));
    show(y1, lt, .2, 960, 210, -2, 4.8); show(y2, lt, 4.5, 960, 210, 2); show(a, lt, 1.2, 960, 880, -2, 4.4);
  };
}, { map: true });
SS(17, 17, (g, u) => {
  const ar = [arrowG(u), arrowG(u)], t = tagG(u, 'THE GREAT KHAN DIED', 66, { fill: '#555' }), tg = tagG(u, 'GOING HOME', 80, { fill: '#c0392b' });
  return lt => {
    marrow(M, ar[0], [[P0.legnica[0] + 30, P0.legnica[1]], [540, 335], P0.rus], lin(lt, 1.6, 2.6), '#f1c40f'); marrow(M, ar[1], [[P0.mohi[0] + 30, P0.mohi[1]], [520, 392], P0.kiev], lin(lt, 1.8, 2.8), '#f1c40f');
    show(t, lt, .2, 960, 210, -2, 1.9); show(tg, lt, 2.1, 960, 210, 2);
  };
}, { map: true });

// ================= 18 / 19: full empire, 23,000,000 km2 (map) =================
SS(18, 18, (g, u) => { const t = tagG(u, 'KOREA  TO  EASTERN EUROPE', 54, { fill: '#7b241c' }); return lt => show(t, lt, 1.0, 960, 190, -2); }, { map: true });
SS(19, 19, (g, u) => {
  const n = bigG(u, '23,000,000 KM²', 120, { fill: '#ffd84a' }), t = tagG(u, 'BIGGEST LAND EMPIRE EVER', 56, { fill: '#7b241c' });
  return lt => { show(n, lt, .9, 960, 220, -2, 1e9, 1, true); show(t, lt, 2.4, 960, 860, 2); };
}, { map: true });

// ================= 20: where is he buried? (map zoom on Mongolia) =================
SS(20, 20, (g, u) => { const t = tagG(u, 'WHERE IS HE BURIED?', 66, { fill: '#7b241c' }); return lt => show(t, lt, .15, 960, 190, -2); }, { map: true });

// ================= 21: the funeral legend (silhouettes, LEGEND stamp) =================
SS(21, 21, (g, u) => {
  const sc = scenery(g, { sky: 'night', hill: HNIGHT, stars: 1, moon: [1500, 150], clouds: 2, cloudC: '#3a4562', cloudO: .4, h: 600, grassC: '#1c2a24' });
  const cart = cartG(g), walkers = [0, 1, 2, 3].map(() => P(g, C.dk)), vill = [C.nomM, C.nomW, C.kidA].map(c => P(g, c)), pf = [0, 1, 2].map(() => poof(u));
  const flat = mk(g, '<rect x="-100" y="900" width="2200" height="260" fill="#5b4a2e"/><path d="M-100 900 Q300 880 700 900 T1500 900 T2100 900" stroke="#3b2f1c" stroke-width="6" fill="none"/>', { opacity: 0 });
  const dust = [0, 1, 2, 3, 4].map(() => mk(g, '<ellipse rx="90" ry="40" fill="#b79b6a" opacity=".6"/>')), ride3 = [0, 1, 2].map(i => H(g, { coat: '#1d1d24', mane: '#0c0c10', rider: Object.assign({}, C.dk, { s: 1 }) }));
  const st = stampG(u, 'L'), a = tagG(u, 'ANYONE WHO SAW IT...', 62, { fill: '#555' }), b = tagG(u, 'HORSES FLATTENED THE GROUND', 54, { fill: '#7b5a2b' });
  return lt => {
    sc(lt); const w = lin(lt, 0, 3.0), cx = lerp(300, 1000, w), prog = w < 1;
    cart.set(cx, 930, .95, w * 4); cart.g.setAttribute('display', lt < 3.6 ? 'inline' : 'none');
    walkers.forEach((p, i) => { p.place(cx + 210 + i * 110, 960 + (i % 2) * 14, 1.15, 1, 0, p.walk(lt + i, 8, 16, prog)); p.face('n'); p.g.setAttribute('display', lt < 3.6 ? 'inline' : 'none'); });
    vill.forEach((p, i) => { p.place(1430 + i * 90, 960, 1.15 - i * .12, -1, 0, 0); p.walk(0, 9, 0, false); p.face('o'); p.g.setAttribute('display', lt > 1.9 && lt < 3.5 ? 'inline' : 'none'); });
    show(pf[0], lt, 3.4, 1500, 840, 0, 4.0, 1.2);
    const fa = lin(lt, 4.0, 6.4); flat.setAttribute('opacity', fa * .95);
    ride3.forEach((h, i) => { const x = wrap(lt * (700 + i * 120) + i * 500, 2600) - 450; ride(h, lt + i, x, 960 + i * 30, 1, 1, true, 24); h.g.setAttribute('display', lt > 3.7 ? 'inline' : 'none'); });
    dust.forEach((d, i) => { setT(d, wrap(lt * 400 + i * 450, 2200) - 100, 985 + (i % 3) * 20, 0, 1 + SQ(lt + i, 3, .2)); d.setAttribute('opacity', lt > 3.9 ? .55 : 0); });
    stampShow(st, lt, 2.3, 960, 330, -8); show(a, lt, 1.9, 960, 140, 0, 3.7); show(b, lt, 4.3, 960, 140, 0);
  };
}, { pan: 1000 });

// ================= 22: forbidden land =================
SS(22, 22, (g, u) => {
  const sc = scenery(g, { sky: 'grey', hill: HGREY, clouds: 5, cloudC: '#d9dde1', cloudO: .6, wind: 1, grass: 90, grassC: '#6d7a45', h: 620 });
  const stakes = mk(g, [...Array(8)].map((_, i) => `<rect x="${540 + i * 120}" y="800" width="22" height="190" rx="5" fill="#6b4423" stroke="#1a1a1a" stroke-width="5"/>`).join('') + '<path d="M551 830 L1391 830 M551 900 L1391 900" stroke="#c0392b" stroke-width="9"/>');
  const gd = [0, 1].map(() => P(g, C.guard)), sign = tagG(u, 'FORBIDDEN', 130, { fill: '#c0392b' }), sub = tagG(u, 'FOR CENTURIES', 70, { fill: '#555' });
  return lt => {
    sc(lt); gd.forEach((p, i) => { p.place(i ? 1400 : 500, 960, 1.35, i ? -1 : 1, 0, SQ(lt + i, 3, 2)); p.walk(0, 9, 0, false); p.face('a'); p.arm(i ? 'L' : 'R', i ? 40 : -40); });
    show(sign, lt, .3, 960, 520, -3, 1e9, 1, true); show(sub, lt, 1.5, 960, 700, 2);
  };
}, { pan: 960 });

// ================= 23: satellite + drones, NOTHING =================
SS(23, 23, (g, u) => {
  const sc = scenery(g, { sky: 'day', sun: [1500, 150], clouds: 3, grass: 90, wind: 1 });
  const sat = mk(g, '<g stroke="#1a1a1a" stroke-width="5" stroke-linejoin="round"><rect x="-120" y="-12" width="90" height="48" fill="#2a6fbf"/><rect x="30" y="-12" width="90" height="48" fill="#2a6fbf"/><rect x="-30" y="-24" width="60" height="72" rx="8" fill="#cfd6dc"/><circle cy="60" r="12" fill="#f1c40f"/></g>');
  const cone = mk(g, '<path d="M0 60 L-260 700 L260 700 Z" fill="#ffe680" opacity=".28"/>'), dr = [0, 1].map(() => mk(g, '<g stroke="#1a1a1a" stroke-width="5"><rect x="-34" y="-12" width="68" height="26" rx="10" fill="#444"/><path d="M-70 -22 H-20 M20 -22 H70" stroke-width="9" stroke-linecap="round"/><circle cy="30" r="8" fill="#e2362b"/></g>')), dc = dr.map(() => mk(g, '<path d="M0 20 L-130 400 L130 400 Z" fill="#9be4ff" opacity=".25"/>'));
  const sc1 = P(g, C.stg), tab = mk(g, '<rect x="-30" y="-20" width="60" height="40" rx="5" fill="#2c3e50" stroke="#1a1a1a" stroke-width="4"/>'), no = bigG(u, 'NOTHING.', 210, { fill: '#e2362b' }), t = tagG(u, 'SATELLITES + DRONES', 60, { fill: '#2a6fbf' });
  return lt => {
    sc(lt); const sx = lerp(520, 1400, lin(lt, 0, 3.4)); setT(sat, sx, 260 + SQ(lt, 2, 6), 0, .9); setT(cone, sx, 270, 0, 1); cone.setAttribute('opacity', lt < 3.0 ? 1 : 0);
    dr.forEach((d, i) => { const x = 900 + i * 360 + SQ(lt * .9 + i * 2, 1, 130), y = 520 + SQ(lt * 1.3 + i, 1.2, 40); setT(d, x, y, SQ(lt, 8, 3), .9); setT(dc[i], x, y + 10, 0, 1); dc[i].setAttribute('opacity', lt < 3.0 ? 1 : 0); });
    sc1.place(700, 960, 1.35, 1, 0, 0); sc1.walk(0, 9, 0, false); sc1.arm('R', -60); sc1.face(lt > 3.1 ? 's' : 'n'); setT(tab, 790, 840, 0, 1.4);
    show(t, lt, .3, 960, 140, -2, 3.0); show(no, lt, 3.2, 960, 400, -3, 1e9, 1, true);
  };
}, { pan: 960 });

// ================= 24: back to the SAME hill (shares segment 0's group => seamless loop) =================
{
  const last = { g: s0.g, cam: s0.cam, ui: s0.ui, bs: bs_(24), be: TEND, focus: s0.focus, pan: 960, zoom: [1.04, 1], noCam: false, map: false, last: true, upd: (lt) => HILL(lt - (TEND - bs_(24)), false) };
  SEGS.push(last);
}

// ================= CAPTIONS: chunked, current word lit orange =================
const CAPS = TL.caps.map(c => {
  const words = c.txt.split(/\s+/).filter(Boolean), wts = words.map(w => w.length + 2), tot = wts.reduce((a, b) => a + b, 0); let acc = 0;
  const ws = words.map((w, i) => { const a = c.t + c.d * acc / tot; acc += wts[i]; return { w, a, b: c.t + c.d * acc / tot }; });
  const ch = []; let cur = [];
  ws.forEach((x, i) => {
    cur.push(x); const chars = cur.map(q => q.w).join(' ').length, last = i === ws.length - 1, nxt = ws[i + 1], nxtLen = nxt ? chars + 1 + nxt.w.length : 0;
    if (last || (/[.,!?:;…]$/.test(x.w) && cur.length >= 3) || cur.length >= 6 || nxtLen > 34 || (/[.!?]$/.test(x.w) && cur.length >= 2)) { ch.push(cur); cur = []; }
  });
  return { t: c.t, d: c.d, ch };
});
const CAPEL = document.getElementById('cap'); let capKey = '', capSp = [];
function capUpd(t) {
  let li = -1; for (let i = 0; i < CAPS.length; i++) { const c = CAPS[i]; if (t >= c.t - .02 && t < c.t + c.d + .28) { li = i; break; } }
  if (li < 0) { if (capKey !== '') { CAPEL.innerHTML = ''; capKey = ''; } return; }
  const c = CAPS[li]; let ci = 0; for (let j = 0; j < c.ch.length; j++) if (t >= c.ch[j][0].a - .02) ci = j;
  const key = li + ':' + ci;
  if (key !== capKey) { capKey = key; CAPEL.innerHTML = c.ch[ci].map(x => `<span>${x.w}</span>`).join(' '); capSp = [...CAPEL.children]; }
  const ch = c.ch[ci]; let wi = 0; ch.forEach((x, i) => { if (t >= x.a) wi = i; });
  capSp.forEach((s, i) => s.className = i === wi ? 'on' : '');
  const k = 1 + .09 * (1 - easeOut(lin(t, ch[0].a, ch[0].a + .14))); CAPEL.style.transform = `scale(${k.toFixed(3)})`;
}

// ================= render =================
const SVGEL = document.getElementById('scene');
window.render = function (t) {
  window.__T = t; const mw = mapOnAt(t); MAPG.setAttribute('display', mw ? 'inline' : 'none'); if (mw) mapUpd(t, mw);
  let primary = null;
  for (const b of SEGS) {
    const on = t >= b.bs && t < b.be + .25 || (b.last && t >= b.bs);
    if (!on) { if (b.on !== false) { b.g.setAttribute('display', 'none'); b.on = false; } continue; }
    b.on = true; b.g.setAttribute('display', 'inline');
    const fin = b.first ? 1 : lin(t, b.bs, b.bs + .2), fout = b.last ? 1 : 1 - lin(t, b.be, b.be + .25); b.g.setAttribute('opacity', (fin * fout).toFixed(3));
    const lt = t - b.bs, d = b.be - b.bs;
    if (!b.noCam) { const s = lerp(b.zoom[0], b.zoom[1], clamp(lt / d)); b.cam.setAttribute('transform', `translate(${b.focus[0]} ${b.focus[1]}) scale(${s.toFixed(4)}) translate(${-b.focus[0]} ${-b.focus[1]})`); } else b.cam.setAttribute('transform', '');
    b.upd(lt, clamp(lt / d), d);
    if (t >= b.bs && t < b.be + (b.last ? 99 : 0)) primary = b;
  }
  let pan = 960;
  if (primary) { const i = SEGS.indexOf(primary), pn = b => typeof b.pan === 'function' ? b.pan(t - b.bs) : b.pan; pan = pn(primary); if (i > 0 && t < primary.bs + .35) { const pv = SEGS[i - 1]; pan = lerp(pn(pv), pan, easeIO(lin(t, primary.bs, primary.bs + .35))); } }
  SVGEL.setAttribute('viewBox', `${(pan - 580.5).toFixed(1)} 0 1161 1080`);
  $('black').setAttribute('opacity', 0);
  capUpd(t);
};
