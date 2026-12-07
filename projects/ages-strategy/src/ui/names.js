// Hebrew spelling for the names of rulers and dynasties (the data keeps them in Latin letters).
// Display only. Famous names are written the way Hebrew history books write them; the rest are
// spelled out letter by letter with simple rules.

const KNOWN = {
  'Gaius Julius Caesar': 'גאיוס יוליוס קיסר', Vercingetorix: 'ורקינגטוריקס', 'Ptolemy XII Auletes': 'תלמי ה־12 אולטס',
  Juba: 'יובא', Burebista: 'בורביסטה', Hyrcanus: 'הורקנוס', Orodes: 'אורודס', Deiotarus: 'דיוטרוס',
  Pharnaces: 'פרנקס', Darius: 'דריווש', Artavasdes: 'ארטווזד', Cassivellaunus: 'קסיבלאונוס', Commius: 'קומיוס',
  Diviciacus: 'דיביקיאקוס', Abgar: 'אבגר', Malichus: 'מליכו', Bocchus: 'בוכוס', Ariobarzanes: 'אריוברזנס',
  Cotys: 'קוטיס', Amanirenas: 'אמנירנס', Vasudeva: 'וסודווה', Mandubracius: 'מנדוברקיוס', Xenokles: 'קסנוקלס',
  Dionysodoros: 'דיוניסודורוס', Zenodoros: 'זנודורוס', Eudamos: 'אודמוס', Leucon: 'לאוקון', Orgetorix: 'אורגטוריקס',
  // dynasties
  Julii: 'יוליוס', Ptolemies: 'תלמי', Hasmoneans: 'חשמונאי', Arsacids: 'ארשק', Arsacid: 'ארשק',
  Mithridatids: 'מיתרידטס', Artaxiads: 'ארטשס', Artaxiad: 'ארטשס', Bagratuni: 'בגרטוני', Abgarids: 'אבגר',
  Satavahana: 'סטבהאנה', Saka: 'סאקה', Sogdian: 'סוגד', Cimbri: 'קימברי', Arverni: 'ארוורני', Haedui: 'אדואי',
};

const PAIRS = [['sch', 'ש'], ['ph', 'פ'], ['th', 'ת'], ['ch', 'כ'], ['sh', 'ש'], ['kh', 'ח'], ['qu', 'קו'], ['ae', 'אי'], ['ou', 'ו'], ['oe', 'וי']];
const CONS = { b: 'ב', c: 'ק', d: 'ד', f: 'פ', g: 'ג', h: 'ה', j: 'י', k: 'ק', l: 'ל', m: 'מ', n: 'נ', p: 'פ', q: 'ק', r: 'ר', s: 'ס', t: 'ט', v: 'ו', w: 'ו', x: 'קס', z: 'ז' };
const FINAL = { 'מ': 'ם', 'נ': 'ן', 'כ': 'ך' };
const isVowel = ch => 'aeiouy'.includes(ch);
const ROMAN = { I: 1, II: 2, III: 3, IV: 4, V: 5, VI: 6, VII: 7, VIII: 8, IX: 9, X: 10, XI: 11, XII: 12, XIII: 13, XIV: 14 };

function word(w) {
  if (ROMAN[w]) return `ה־${ROMAN[w]}`;
  const s = w.toLowerCase().replace(/[^a-z']/g, '');
  let out = '';
  for (let i = 0; i < s.length;) {
    const pair = PAIRS.find(([p]) => s.startsWith(p, i));
    if (pair) { out += pair[1]; i += pair[0].length; continue; }
    const ch = s[i], prev = s[i - 1], next = s[i + 1];
    if (ch === prev && !isVowel(ch)) { i += 1; continue; } // double letters are written once
    if (CONS[ch]) out += (ch === 'v' || ch === 'w') && i > 0 && next !== undefined && !isVowel(prev) ? 'וו' : (ch === 'v' && i > 0 ? 'ב' : CONS[ch]);
    else if (ch === 'a') out += i === 0 ? 'א' : next === undefined ? 'ה' : (isVowel(prev) || isVowel(next)) ? 'א' : '';
    else if (ch === 'e') out += i === 0 ? 'א' : (next === undefined && isVowel(prev)) ? 'ה' : '';
    else if (ch === 'i' || ch === 'y') out += i === 0 ? 'אי' : 'י';
    else if (ch === 'o' || ch === 'u') out += i === 0 ? 'או' : (out.endsWith('ו') && !isVowel(prev)) ? '' : 'ו';
    i += 1;
  }
  const last = out.at(-1);
  if (FINAL[last]) out = out.slice(0, -1) + FINAL[last];
  return out || w;
}

const cache = new Map();

/** A Latin-letter name in Hebrew letters. Text that already has Hebrew in it is returned unchanged. */
export function nameHe(latin) {
  if (typeof latin !== 'string' || !latin) return '';
  if (/[֐-׿]/.test(latin)) return latin;
  let out = cache.get(latin);
  if (out) return out;
  out = KNOWN[latin] ?? latin.split(/\s+/).map(w => KNOWN[w] ?? word(w)).join(' ');
  cache.set(latin, out);
  return out;
}
