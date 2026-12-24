"""short/page_tall.html: 1080x1920 vertical page. Scene (1920x1080 world) is shown through a 1080x1004 window in the middle, captions above, watermark top-left, bottom ~20% left free."""
import base64, json, os, re
B = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(B, '..'); A = os.path.join(R, 'assets'); C8 = os.path.join(R, 'ch8')
font = base64.b64encode(open(os.path.join(A, 'lilita.woff2'), 'rb').read()).decode()
wm = base64.b64encode(open(os.path.join(R, 'brand', 'watermark.png'), 'rb').read()).decode()
logo = open(os.path.join(A, 'tick_logo.svg')).read()
s = logo.index('<g transform="translate('); e = logo.index('\n    </g>', s); tick_inner = logo[logo.index('>', s) + 1:e]
TICK_LEGS = '''<rect x="-100" y="680" width="82" height="225" fill="#2f3b4c" stroke="#1a1a1a" stroke-width="12"/>
<rect x="18" y="680" width="82" height="225" fill="#2f3b4c" stroke="#1a1a1a" stroke-width="12"/>
<rect x="-118" y="895" width="108" height="58" rx="14" fill="#2a1d14" stroke="#1a1a1a" stroke-width="12"/>
<rect x="10" y="895" width="108" height="58" rx="14" fill="#2a1d14" stroke="#1a1a1a" stroke-width="12"/>'''
TICK = f'<g transform="translate(0 -953)"><g stroke-linejoin="round" stroke-linecap="round">{TICK_LEGS}{tick_inner}</g></g>'
meta = json.load(open(f'{B}/timeline.json'))
TL = {'starts': meta['starts'], 'durs': meta['durs'], 'end': meta['times']['end'], 'caps': meta['caps']}
# reuse ch1 beats 4,5,22,24,25 verbatim
c1 = open(os.path.join(R, 'ch1', 'scene.js'), encoding='utf-8').read(); ch1 = ''
for n in (4, 5, 22, 24, 25):
    i = c1.index(f'\nB({n}, (g, u) => {{'); j = c1.index('\n});', i) + 4
    ch1 += 'const CH1_%d = ' % n + c1[i + 1 + len(f'B({n}, '):j].rstrip().rstrip(');').rstrip() + ';\n' if False else ''
    body = c1[i + 1:j]; body = body.replace(f'B({n}, ', f'const CH1_{n} = ', 1); body = body.rstrip()
    assert body.endswith('});'); body = body[:-3] + '};'
    if n == 4:
        body = body.replace("show(a, lt, .1, 960, 90, 0, 1.9); ", "").replace("stampShow(st, lt, 2.4, 1450, 330, -10)", "stampShow(st, lt, 2.4, 1290, 330, -10)").replace("'THE STORY GOES: POISONED', 54", "'THE STORY GOES: POISONED', 70")
    ch1 += body + '\n'
open(f'{B}/ch1_beats.js', 'w', encoding='utf-8').write(ch1)
js = open(f'{C8}/engine.js', encoding='utf-8').read() + '\n' + '\n'.join(open(f, encoding='utf-8').read() for f in [f'{C8}/scene.js', f'{C8}/scene2.js', f'{B}/ch1_beats.js', f'{B}/scene_short.js'])
geo3 = json.load(open(os.path.join(C8, 'geo3.json'))); geo = json.load(open(os.path.join(R, 'coldopen', 'geo.json')))
html = f'''<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:Lil;src:url(data:font/woff2;base64,{font}) format('woff2')}}
html,body{{margin:0;background:#000}}
.t{{font-family:Lil}}
.big{{fill:#fff;stroke:#1a1a1a;stroke-width:16;paint-order:stroke fill;text-anchor:middle;stroke-linejoin:round}}
#frame{{position:relative;width:1080px;height:1920px;overflow:hidden;background:#0f1424}}
#vp{{position:absolute;left:0;top:500px;width:1080px;height:1004px;overflow:hidden;background:#000}}
#wm{{position:absolute;left:34px;top:150px;width:112px;opacity:.9}}
#capbox{{position:absolute;left:44px;top:236px;width:992px;height:252px;display:flex;align-items:center;justify-content:center}}
#cap{{font-family:Lil;font-size:82px;line-height:1.04;color:#fff;text-align:center;text-transform:uppercase;letter-spacing:1px;-webkit-text-stroke:15px #1a1a1a;paint-order:stroke fill;text-shadow:0 6px 0 #1a1a1a}}
#cap span{{display:inline-block;margin:0 .08em}}
#cap span.on{{color:#ff8a1f}}
</style></head><body><div id="frame"><div id="vp"><svg id="scene" viewBox="379.5 0 1161 1080" width="1080" height="1004" preserveAspectRatio="xMidYMid slice"><defs id="defs"></defs><g id="stage"></g><rect id="black" x="-200" y="-100" width="2400" height="1300" fill="#000" opacity="0"/></svg></div>
<img id="wm" src="data:image/png;base64,{wm}"><div id="capbox"><div id="cap"></div></div></div>
<script>window.TL={json.dumps(TL)};window.TICK_SVG={json.dumps(TICK)};window.GEO={json.dumps(geo)};window.GEO3={json.dumps(geo3)};</script>
<script>{js}</script><script>document.fonts.ready.then(()=>{{render(0);window.READY=true}})</script></body></html>'''
open(f'{B}/page_tall.html', 'w', encoding='utf-8').write(html); print('page ok', len(html))
