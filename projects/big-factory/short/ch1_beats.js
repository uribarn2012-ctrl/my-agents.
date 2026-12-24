const CH1_4 = (g, u) => {
  const sc = scenery(g, { sky: 'dusk', hill: HDUSK, sun: [260, 560], sunC: '#ffb26b', clouds: 3, grassC: '#4d5530' });
  const yes = P(g, C.yes), tem = P(g, C.tem), bubs = [0, 1, 2, 3].map(() => mk(g, '<circle r="14" fill="#7bd66b" stroke="#1a1a1a" stroke-width="4"/>'));
  const a = tagG(u, 'A FEW DAYS LATER', 58), st = stampG(u, 'L'), b = tagG(u, 'THE STORY GOES: POISONED', 70, { fill: '#555' });
  return (lt, p, d) => {
    sc(lt);
    const fall = lin(lt, 1.7, 2.1), x = lerp(260, 900, lin(lt, 0, 1.7)), mv = lt < 1.7;
    yes.skin(lt > .5 ? '#a7c47f' : '#d9a273'); yes.place(x, 900, 1.1, 1, fall * 88, mv ? yes.walk(lt, 6, 14, true) : 0); if (mv) yes.tilt(Math.sin(lt * 4) * 10); yes.face(lt > 2.0 ? 'x' : (lt > 1.0 ? 'o' : 'n'));
    tem.place(lerp(-100, 500, easeOut(lin(lt, .4, 1.8))), 920, 1.25, 1, 0, tem.walk(lt, 9, 20, lt < 1.8)); if (lt > 2.2) tem.face('o');
    tem.mark('!', lt, 2.0, 3.6); yes.mark('s', lt, .8, 1.7);
    bubs.forEach((bb, i) => { const kk = (lt * .9 + i / 4) % 1; bb.setAttribute('opacity', lt > .5 && lt < 1.9 ? 1 - kk : 0); setT(bb, x + 20 + Math.sin(lt * 5 + i * 2) * 26, 600 - kk * 120, 0, .5 + kk * .7); });
    stampShow(st, lt, 2.4, 1290, 330, -10); show(b, lt, 2.7, 960, 1010);
  };
};
const CH1_5 = (g, u) => {
  const sc = scenery(g, { sky: 'grey', hill: HGREY, clouds: 4, wind: 1 }), g1 = gerG(g), g2 = gerG(g);
  const sheep = Array.from({ length: 12 }, (_, i) => ({ s: sheepG(g, .9), x: 700 + rnd() * 700, y: 760 + rnd() * 190, ph: rnd() * 6, v: 130 + rnd() * 50 }));
  const cart = cartG(g), ger3 = gerG(cart.load), horse = H(g, { coat: '#6b6b6b', rider: C.chief }), cart2 = cartG(g), hz2 = H(g, { coat: '#a0703c' });
  const hoe = P(g, C.hoe), tem = P(g, C.tem), kha = P(g, C.kha), tmn = P(g, C.tmn);
  const el1 = P(g, C.eld), el2 = P(g, C.eld2);
  const a = tagG(u, 'NO CHIEF', 62, { fill: '#7b241c' }), b = tagG(u, 'THEY LEAVE', 62);
  return (lt, p, d) => {
    sc(lt); const h1 = 1 - lin(lt, .4, 1.5), h2 = 1 - lin(lt, .8, 1.9);
    g1.g.setAttribute('display', h1 > .02 ? 'inline' : 'none'); g2.g.setAttribute('display', h2 > .02 ? 'inline' : 'none'); g1.set(1000, 800, 1.1, h1); g2.set(1350, 820, 1.15, h2);
    sheep.forEach(s => s.s.set(s.x + Math.max(0, lt - .5) * s.v * 1.3, s.y, lt, s.ph));
    const m = Math.max(0, lt - .8);
    ger3.set(-10, -70, .6, 1); cart.set(500 + m * 150, 880, .9, m * 3); horse.place(500 + m * 150 + 330, 880, .9, 1, 0, horse.gallop(lt, 8, 20, m > 0));
    horse.rider.place(-8, -182 + 112, 1, 1, 0, 0); cart2.set(120 + m * 140, 960, .75, m * 3); hz2.place(120 + m * 140 + 260, 960, .75, 1, 0, hz2.gallop(lt + .3, 8, 20, m > 0));
    el1.place(1300 + m * 120, 900, 1, 1, 0, el1.walk(lt, 8, 18, m > 0)); el2.place(1500 + m * 120, 930, 1, 1, 0, el2.walk(lt + 1, 8, 18, m > 0));
    hoe.place(1560, 930, 1, -1, 0, 0); hoe.walk(lt, 9, 0, false); tem.place(1650, 950, 1.1, -1, 0, 0); tem.walk(lt, 9, 0, false); kha.place(1740, 960, 1.1, -1); kha.walk(lt, 9, 0, false); tmn.place(1810, 975, 1.1, -1); tmn.walk(lt, 9, 0, false);
    hoe.mark('?', lt, 1.6, 3.0); tem.mark('s', lt, 2.2, 3.8); hoe.mark('a', lt, 3.1, 4.9);
    show(a, lt, .2, 960, 100, -2, 2.4); show(b, lt, 2.5, 960, 100, 2);
  };
};
const CH1_22 = (g, u) => {
  const sc = scenery(g, { sky: 'grey', hill: HGREY, clouds: 4, wind: 1 });
  const tem = P(g, Object.assign({}, C.temT, { cangue: true })), g1 = P(g, C.guard), g2 = P(g, C.guard), cl = mk(u, '', {});
  const a = tagG(u, 'CAPTURED', 90, { fill: '#7b241c' }), b = tagG(u, 'A CANGUE', 80, { fill: '#8a5a2b' }), c = tagG(u, 'A PORTABLE PRISON', 62, { fill: '#555' }), ck = tagG(u, 'CLUNK!', 100, { fill: '#c0392b' });
  return (lt, p, d) => {
    sc(lt); const walk1 = lin(lt, 0, 2.0), seized = lt > 2.3, mv = lin(lt, 3.6, 6.4); let x = lt < 3.6 ? lerp(300, 780, walk1) : lerp(780, 1500, mv);
    const drop = lt < 2.7 ? -420 : (-420 * (1 - lin(lt, 2.7, 3.0)));
    tem.cg.setAttribute('transform', `translate(0 ${lt < 2.7 ? -420 : drop})`); tem.cg.setAttribute('opacity', lt >= 2.6 ? 1 : 0);
    const sq = lt > 3.0 && lt < 3.4 ? Math.sin(Math.PI * lin(lt, 3.0, 3.4)) * .1 : 0; tem.place(x, 930, 1.5 * (1 - sq), 1, lt > 3.4 ? Math.sin(lt * 7) * 2 : 0, tem.walk(lt, 8, lt > 3.6 ? 14 : 22, lt < 2.3 || lt > 3.6)); tem.face(lt > 2.3 ? 'o' : 'n'); if (lt > 3.0) tem.face('a');
    tem.mark('s', lt, 3.2, 6.0);
    const gx1 = lt < 2.3 ? lerp(2100, 1000, easeOut(lin(lt, .2, 2.3))) : x + 240, gx2 = lt < 2.3 ? lerp(-300, 640, easeOut(lin(lt, .4, 2.3))) : x - 240;
    g1.place(gx1, 960, 1.3, -1, 0, g1.walk(lt, 10, 24, lt < 2.3 || lt > 3.6)); g2.place(gx2, 960, 1.3, 1, 0, g2.walk(lt + .3, 10, 24, lt < 2.3 || lt > 3.6)); if (seized) { g1.arm('R', 60); g2.arm('L', -60); }
    show(a, lt, .2, 960, 120, -2, 1.9); show(ck, lt, 2.8, 960, 330, -5, 3.6, 1, true); show(b, lt, 3.8, 1250, 640, 3, 5.6); show(c, lt, 4.8, 1000, 1010, 0);
  };
};
const CH1_24 = (g, u) => {
  const sc = scenery(g, { sky: 'night', hill: HNIGHT, moon: [1500, 150], clouds: 2, cloudC: '#3a4562', cloudO: .4, h: 560, grassC: '#1c2a24' });
  const tem = P(g, Object.assign({}, C.temT, { cangue: true })), sr = [0, 1, 2].map(() => P(g, C.srch)), torch = [0, 1, 2].map(() => mk(g, '<rect x="-4" y="-50" width="8" height="50" fill="#6b4423"/><path d="M-12 -50 Q-16 -86 0 -100 Q16 -86 12 -50 Z" fill="#ff9a2e" stroke="#1a1a1a" stroke-width="3"/>'));
  const wat = mk(g, '<rect x="-100" y="0" width="2120" height="700" fill="#16406f" opacity=".92"/>'), waves = mk(g, Array.from({ length: 12 }, (_, i) => `<path d="M${100 + i * 170} ${60 + (i % 4) * 70} q30 -12 60 0 t60 0" stroke="#7fb4e6" stroke-width="5" fill="none" opacity=".7"/>`).join(''));
  const rip = [0, 1, 2].map(() => mk(g, '<ellipse rx="60" ry="14" fill="none" stroke="#bfe0ff" stroke-width="4"/>')), bub = [0, 1, 2, 3].map(() => mk(g, '<circle r="8" fill="none" stroke="#bfe0ff" stroke-width="3"/>')), a = tagG(u, 'HE HIDES IN THE RIVER', 60, { fill: '#2f63c9' });
  return (lt, p, d) => {
    sc(lt); const wy = 740; tem.place(900, wy + 296 + Math.sin(lt * 2) * 3, 1.5, 1, 0, 0); tem.walk(lt, 9, 0, false); tem.arm('L', 0); tem.arm('R', 0); tem.face(lt > 1.4 && lt < 2.4 ? 'o' : 'n'); tem.mark('s', lt, 1.2, 3.2);
    sr.forEach((s, i) => { const x = lerp(-200 - i * 420, 2000 - i * 100, lin(lt, 0, 3.4)), mv = true; s.place(x, 668 + i * 6, .62, 1, 0, s.walk(lt + i, 7, 18, mv)); setT(torch[i], x + 40, 620 + i * 6, Math.sin(lt * 8 + i) * 4, 1); });
    setT(wat, 0, wy); setT(waves, Math.sin(lt * 1.5) * 20, wy + 40);
    rip.forEach((r, i) => { const k = (lt * .6 + i / 3) % 1; r.setAttribute('opacity', 1 - k); setT(r, 900, wy + 20, 0, 1 + k * 2, 1 + k * 2); });
    bub.forEach((b2, i) => { const k = (lt * .9 + i / 4) % 1; b2.setAttribute('opacity', 1 - k); setT(b2, 960 + Math.sin(lt * 4 + i) * 20, wy + 120 - k * 110, 0, .6 + k * .6); });
    show(a, lt, .2, 960, 110);
  };
};
const CH1_25 = (g, u) => {
  const sc = scenery(g, { sky: 'dusk', hill: HDUSK, sun: [260, 560], sunC: '#ffb26b', clouds: 3, grassC: '#4d5530' });
  const cart = cartG(g), hz = H(g, { coat: '#a0703c' }), tem = P(g, Object.assign({}, C.temT, { cangue: true })), stg = P(g, C.stg);
  const wool = mk(g, '<g fill="#fbf3e0" stroke="#1a1a1a" stroke-width="5"><circle cx="-70" cy="-30" r="52"/><circle cx="0" cy="-60" r="62"/><circle cx="70" cy="-30" r="54"/><circle cx="-30" cy="-20" r="56"/><circle cx="30" cy="-20" r="56"/></g>'), tufts = [0, 1, 2, 3].map(() => mk(g, '<circle r="20" fill="#fbf3e0" stroke="#1a1a1a" stroke-width="4"/>'));
  const a = tagG(u, 'A STRANGER', 64, { fill: '#16a085' }), b = tagG(u, 'SHHH!', 80, { fill: '#555' });
  return (lt, p, d) => {
    sc(lt); const cx = 1230; cart.set(cx, 900, 1.1, 0); hz.place(cx + 380, 900, .9, 1, 0, hz.gallop(lt, 5, 3, false) + Math.sin(lt * 3) * 2); hz.rider;
    const sk = lin(lt, 0, 1.3); stg.place(lerp(1750, 880, easeOut(sk)), 930, 1.2, -1, 0, stg.walk(lt, 9, 20, sk < 1)); stg.mark('!', lt, 1.3, 2.2); if (lt > 1.5) { stg.arm('R', -150); stg.face('n'); }
    const tk = lin(lt, 2.0, 3.4), jump = Math.sin(Math.PI * lin(lt, 3.0, 3.5)) * 120; const tx = lt < 2.0 ? lerp(-100, 300, lin(lt, 0, 2.0)) : lerp(300, cx - 40, easeIO(tk));
    tem.cg.setAttribute('opacity', 1); tem.place(tx, 940 - (lt > 3.0 ? lerp(0, 60, lin(lt, 3.0, 3.5)) : 0) - jump, 1.45, 1, 0, tem.walk(lt, 9, 18, lt < 3.4)); tem.g.setAttribute('display', lt > 4.2 ? 'none' : 'inline');
    const wk = lin(lt, 3.5, 4.6); wool.setAttribute('opacity', wk > 0 ? 1 : 0); setT(wool, cx - 10, 790, 0, 1.1 * easeOut(wk) + .1);
    tufts.forEach((t, i) => { const k = lin(lt, 3.6 + i * .2, 4.4 + i * .1); t.setAttribute('opacity', k > 0 && k < 1 ? 1 : 0); setT(t, lerp(1180, cx - 10 + (i - 1.5) * 20, k), 760 - Math.sin(Math.PI * k) * 200, k * 300, .8); });
    show(a, lt, .2, 960, 110, 0, 2.0); show(b, lt, 1.9, 1000, 480, -4, 3.0, 1, true);
  };
};
