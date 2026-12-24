// Builds dist/index.html: the whole game (code, data, styles) in ONE file that opens with a
// double-click, with no server and no network. No dependencies: plain Node.
//
//   node tools/bundle.mjs            writes dist/index.html
//
// How: every module that src/main.js reaches becomes a function in a small registry. `import` lines
// are rewritten to registry look-ups and `export` lines to assignments; JSON files are inlined as
// data. This is not a general bundler: it supports exactly the import/export forms this project
// uses and stops with a clear error on anything else.
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve, relative, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const idOf = file => relative(ROOT, file).replaceAll('\\', '/');

const IMPORT_RE = /^import\s+([\s\S]*?)\s+from\s+'([^']+)'(?:\s+with\s*\{[^}]*\})?\s*;[ \t]*$/gm;
const DYNAMIC_JSON_RE = /await\s+import\(\s*'([^']+\.json)'\s*(?:,\s*\{[^()]*\})?\s*\)/g;
const EXPORT_DECL_RE = /^export\s+(async\s+function\*?|function\*?|const|let|var|class)\s+([A-Za-z_$][\w$]*)/gm;
const EXPORT_LIST_RE = /^export\s*\{([^}]*)\}\s*;[ \t]*$/gm;

/** Turn one ES module into the body of a registry function. Returns {code, deps}. */
export function transformModule(source, file) {
  const deps = [];
  const dep = spec => {
    if (!spec.startsWith('.')) throw new Error(`${idOf(file)}: only relative imports are supported, got '${spec}'`);
    const target = resolve(dirname(file), spec);
    deps.push(target);
    return JSON.stringify(idOf(target));
  };
  const exports = [];
  let code = source.replace(IMPORT_RE, (_, clause, spec) => {
    const from = `__req(${dep(spec)})`;
    clause = clause.trim();
    if (clause.startsWith('{')) { // import { a, b as c } from
      const names = clause.slice(1, clause.lastIndexOf('}')).split(',').map(s => s.trim()).filter(Boolean)
        .map(s => s.replace(/^(\S+)\s+as\s+(\S+)$/, '$1: $2'));
      return `const { ${names.join(', ')} } = ${from};`;
    }
    if (clause.startsWith('* as ')) return `const ${clause.slice(5).trim()} = ${from};`;
    if (/^[A-Za-z_$][\w$]*$/.test(clause)) return `const ${clause} = ${from}.default;`;
    throw new Error(`${idOf(file)}: unsupported import form: import ${clause}`);
  });
  code = code.replace(DYNAMIC_JSON_RE, (_, spec) => `__req(${dep(spec)})`);
  code = code.replace(EXPORT_DECL_RE, (_, kind, name) => {
    if (kind === 'let' || kind === 'var') throw new Error(`${idOf(file)}: 'export ${kind} ${name}' is not supported (exports are copied once)`);
    exports.push([name, name]);
    return `${kind} ${name}`;
  });
  code = code.replace(EXPORT_LIST_RE, (_, list) => {
    for (const part of list.split(',').map(s => s.trim()).filter(Boolean)) {
      const m = /^(\S+)(?:\s+as\s+(\S+))?$/.exec(part);
      exports.push([m[2] ?? m[1], m[1]]);
    }
    return '';
  });
  const left = /^\s*(import\s[^(]|export\s)/m.exec(code);
  if (left) throw new Error(`${idOf(file)}: an import/export line the bundler does not understand: "${code.slice(left.index, left.index + 80).trim()}"`);
  if (/(^|[^{.\w])import\s*\(/m.test(code)) // ({import('./x.js').T} in a JSDoc comment is fine)
    throw new Error(`${idOf(file)}: dynamic import() of code is not supported`);
  code += '\n' + exports.map(([as, name]) => `__exp.${as} = ${name};`).join('\n');
  return { code, deps };
}

/** Walk the import graph from `entry`; returns modules in dependency order (dependencies first). */
export function collect(entry) {
  const done = new Map(), visiting = new Set(), order = [];
  const visit = (file, chain) => {
    if (done.has(file)) return;
    if (visiting.has(file)) throw new Error(`circular import: ${[...chain, file].map(idOf).join(' -> ')}`);
    visiting.add(file);
    let mod;
    if (file.endsWith('.json')) {
      mod = { id: idOf(file), json: JSON.stringify(JSON.parse(readFileSync(file, 'utf8'))), deps: [] };
    } else {
      const t = transformModule(readFileSync(file, 'utf8'), file);
      mod = { id: idOf(file), code: t.code, deps: t.deps };
      for (const d of t.deps) visit(d, [...chain, file]);
    }
    visiting.delete(file);
    done.set(file, mod);
    order.push(mod);
  };
  visit(entry, []);
  return order;
}

/** The whole program as one classic script. */
export function bundleScript(entry = join(ROOT, 'src/main.js')) {
  const mods = collect(entry);
  const parts = mods.map(m => (m.json !== undefined
    ? `__def(${JSON.stringify(m.id)}, function (__req, __exp) { __exp.default = ${m.json}; });`
    : `__def(${JSON.stringify(m.id)}, function (__req, __exp) {\n${m.code}\n});`));
  return `(function () {
'use strict';
var __mods = {}, __cache = {};
function __def(id, fn) { __mods[id] = fn; }
function __req(id) {
  if (__cache[id]) return __cache[id];
  if (!__mods[id]) throw new Error('missing module ' + id);
  var exp = __cache[id] = {};
  __mods[id](__req, exp);
  return exp;
}
${parts.join('\n')}
var __main = __req(${JSON.stringify(idOf(entry))});
if (typeof globalThis !== 'undefined') globalThis.__agesBundle = __main;
})();`;
}

export function buildHtml() {
  let html = readFileSync(join(ROOT, 'index.html'), 'utf8');
  const css = readFileSync(join(ROOT, 'src/ui/styles.css'), 'utf8');
  const js = bundleScript().replace(/<\/(script)/gi, '<\/$1').replace(/<!--/g, '<\!--')
    .replace(new RegExp(String.fromCharCode(0x2028), 'g'), '\u2028').replace(new RegExp(String.fromCharCode(0x2029), 'g'), '\u2029');
  const linkTag = '<link rel="stylesheet" href="src/ui/styles.css">';
  const scriptTag = '<script type="module" src="src/main.js"></script>';
  if (!html.includes(linkTag) || !html.includes(scriptTag)) throw new Error('index.html no longer has the stylesheet/script tags the bundler replaces');
  html = html.replace(linkTag, () => `<style>\n${css}</style>`).replace(scriptTag, () => `<script>\n${js}\n</script>`);
  return html;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const html = buildHtml();
  mkdirSync(join(ROOT, 'dist'), { recursive: true });
  writeFileSync(join(ROOT, 'dist/index.html'), html);
  console.log(`dist/index.html written: ${(Buffer.byteLength(html) / 1024).toFixed(0)} KB, one file, no network needed`);
}
