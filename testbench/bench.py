"""Ruffle test bench driver (Playwright + Chrome headless).

    from bench import Bench
    b = Bench(); b.start(); b.wait(8); b.shot('shot.png'); print(b.missing()); b.close()

 b.get('toolBar_mc._visible')   b.list('screenMng_mc')   b.info('toolBar_mc')   b.click(x, y)   b.key('F8')
"""
import asyncio, json, os, re
from playwright.async_api import async_playwright
URL = os.environ.get('BENCH_URL', 'http://127.0.0.1:8770/')
class Bench:
    def __init__(s, w=800, h=600): s.w, s.h = w, h; s.logs = []; s.url = URL + '?w=%d&h=%d' % (w, h)
    async def _start(s):
        s.pw = await async_playwright().start()
        s.br = await s.pw.chromium.launch(executable_path=os.environ.get('BENCH_CHROME') or None, args=['--no-sandbox', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--autoplay-policy=no-user-gesture-required'])
        s.pg = await s.br.new_page(viewport={'width': s.w, 'height': s.h})
        s.pg.on('console', lambda m: s.logs.append(m.text) if not m.text.startswith(('%cINFO', 'Failed to load', '[.WebGL')) and 'AudioContext' not in m.text else None)
        s.pg.on('pageerror', lambda e: s.logs.append('PAGEERR ' + str(e)))
        await s.pg.goto(s.url)
    def start(s): asyncio.get_event_loop().run_until_complete(s._start())
    def run(s, coro): return asyncio.get_event_loop().run_until_complete(coro)
    def wait(s, sec): s.run(s.pg.wait_for_timeout(int(sec * 1000)))
    def shot(s, path): s.run(s.pg.screenshot(path=path))
    def js(s, code, arg=None): return s.run(s.pg.evaluate(code, arg))
    def call(s, fn, *a): return s.js('([f,a])=>window.__p[f](...a)', [fn, list(a)])
    def get(s, path): return s.call('h_get', path)
    def set(s, path, v): return s.call('h_set', path, v)
    def list(s, path): return [x for x in (s.call('h_list', path) or '').split('|') if x]
    def info(s, path): return s.call('h_info', path)
    def key(s, code): return s.call('h_key', code)
    # Playwright's own mouse clicks do not reach Ruffle (hover works, press/release do not): send the events straight to its canvas
    _EV = '''([t,x,y,b])=>{const c=window.__p.shadowRoot.querySelector('canvas');const r=c.getBoundingClientRect();
      const sc=Math.min(r.width/800,r.height/600),ox=(r.width-800*sc)/2,oy=(r.height-600*sc)/2;const o={bubbles:true,cancelable:true,composed:true,clientX:r.left+ox+x*sc,clientY:r.top+oy+y*sc,button:0,buttons:b,pointerId:1,pointerType:'mouse',isPrimary:true};
      c.dispatchEvent(new PointerEvent('pointer'+t,o)); c.dispatchEvent(new MouseEvent('mouse'+t,o));}'''
    def move(s, x, y): s.js(s._EV, ['move', x, y, 0]); s.wait(0.15)
    def down(s, x, y): s.js(s._EV, ['down', x, y, 1])
    def up(s, x, y): s.js(s._EV, ['up', x, y, 0])
    def click(s, x, y, hold=0.12):
        s.move(x, y); s.down(x, y); s.wait(hold); s.up(x, y); s.wait(0.2)
    def drag(s, x0, y0, x1, y1, steps=8):
        s.move(x0, y0); s.down(x0, y0)
        for i in range(1, steps + 1): s.js(s._EV, ['move', x0 + (x1 - x0) * i / steps, y0 + (y1 - y0) * i / steps, 1]); s.wait(0.05)
        s.up(x1, y1); s.wait(0.2)
    def fs(s): return s.js('window.__fs')
    def missing(s): return s.js("fetch('/__missing',{method:'POST',body:'{}'}).then(r=>r.json())")
    def traces(s): return [l for l in s.logs if 'ERROR' in l or 'WARN' not in l]
    def close(s): s.run(s.br.close()); s.run(s.pw.stop())

def login(b, wait=10):
    """title screen -> LOGIN -> user XP -> OK (coordinates for 800x600)"""
    b.click(240, 300); b.wait(3); b.click(495, 218); b.wait(.8); b.click(400, 330); b.wait(.8); b.click(300, 327); b.wait(wait)
Bench.login = login
