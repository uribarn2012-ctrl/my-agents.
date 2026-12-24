"""usage: python shots.py name1=t1 name2=t2 ...   -> test_frames/<name>.png + sheet.png (contact sheet)"""
import sys, os, json, pathlib
from playwright.sync_api import sync_playwright
os.chdir(os.path.dirname(os.path.abspath(__file__))); os.makedirs('test_frames', exist_ok=True)
tl = json.load(open('timeline.json')); S = tl['starts']; END = tl['times']['end']
args = [a.split('=') for a in sys.argv[1:]]
names = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1080, 'height': 1920})
    pg.on('pageerror', lambda e: print('JS ERROR', e, flush=True)); pg.on('console', lambda m: print('CONSOLE', m.text) if m.type == 'error' else None)
    pg.goto(pathlib.Path('page_tall.html').resolve().as_uri()); pg.wait_for_function('window.READY===true', timeout=60000)
    for n, t in args:
        t = float(eval(t, {'S': S, 'END': END})); pg.evaluate(f'render({t})'); pg.screenshot(path=f'test_frames/{n}.png'); names.append(n); print(n, round(t, 2))
    b.close()
from PIL import Image
ims = [Image.open(f'test_frames/{n}.png').resize((360, 640)) for n in names]
cols = min(6, len(ims)); rows = (len(ims) + cols - 1) // cols
sh = Image.new('RGB', (360 * cols, 640 * rows), '#222')
for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 360, (i // cols) * 640))
sh.save('sheet.png'); print('sheet ok')
