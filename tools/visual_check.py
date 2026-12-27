"""Visual regression check for Malysh ryadom.

Usage:
  python3 tools/visual_check.py capture OUT_DIR   # save screenshots of every screen and state
  python3 tools/visual_check.py compare BASE_DIR NEW_DIR   # report pixel differences per shot

Needs: playwright (chromium), Pillow. Open index.html through a local http server.
"""
import asyncio, sys, pathlib, os
from playwright.async_api import async_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
TABS = ['today', 'development', 'calendar', 'sleep', 'more', 'history']
SHEETS = ['feeding', 'sleep', 'diaper', 'note']
import datetime
FIXED_TIME = datetime.datetime(2026, 12, 27, 10, 0, 0)  # frozen clock so time-dependent fields are stable

async def capture(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(args=['--no-sandbox'])
        for dark in (False, True):
            tag = 'dark' if dark else 'light'
            pg = await b.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=1)
            await pg.route('**/*', lambda r: r.abort() if r.request.url.startswith('https://') and 'fonts' not in r.request.url else r.continue_())
            try:
                await pg.clock.set_fixed_time(FIXED_TIME)
            except Exception:
                pass
            await pg.goto('file://' + str(ROOT / 'index.html'))
            await pg.wait_for_timeout(1200)
            await pg.evaluate("(d)=>{document.getElementById('appSplash')?.remove();document.documentElement.classList.toggle('dark-theme',d)}", dark)
            await pg.wait_for_timeout(300)
            for t in TABS:
                await pg.evaluate("(t)=>document.querySelector(`.nav-btn[data-tab=\"${t}\"]`)?.click()", t)
                await pg.wait_for_timeout(450)
                await pg.screenshot(path=str(out / f'{tag}_tab_{t}.png'))
            await pg.evaluate("()=>document.querySelector('.nav-btn[data-tab=\"today\"]').click()")
            await pg.wait_for_timeout(350)
            for a in SHEETS:
                await pg.evaluate("(a)=>document.querySelector(`[data-action=\"${a}\"]`)?.click()", a)
                await pg.wait_for_timeout(550)
                await pg.screenshot(path=str(out / f'{tag}_sheet_{a}.png'))
                await pg.keyboard.press('Escape'); await pg.wait_for_timeout(350)
                await pg.evaluate("()=>document.querySelector('#modalRoot .close-btn')?.click()")
                await pg.wait_for_timeout(300)
            await pg.close()
        await b.close()
    print('captured', len(list(out.glob('*.png'))), 'shots into', out)

def compare(base, new):
    from PIL import Image, ImageChops
    base, new = pathlib.Path(base), pathlib.Path(new)
    bad = 0; total = 0
    for f in sorted(base.glob('*.png')):
        total += 1
        g = new / f.name
        if not g.exists():
            print('MISSING', f.name); bad += 1; continue
        a = Image.open(f).convert('RGB'); c = Image.open(g).convert('RGB')
        if a.size != c.size:
            print('SIZE', f.name, a.size, c.size); bad += 1; continue
        diff = ImageChops.difference(a, c).convert('L').point(lambda v: 255 if v > 8 else 0)
        n = sum(1 for v in diff.get_flattened_data() if v) if hasattr(diff,'get_flattened_data') else sum(1 for v in diff.getdata() if v)
        if n:
            print(f'DIFF {f.name}: {n} px'); bad += 1
    print(f'{total - bad}/{total} identical')
    return bad

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'capture':
        asyncio.run(capture(sys.argv[2]))
    elif cmd == 'compare':
        sys.exit(1 if compare(sys.argv[2], sys.argv[3]) else 0)
