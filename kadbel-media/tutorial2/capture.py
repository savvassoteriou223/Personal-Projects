# Records the tutorial as a list of crisp screenshots plus cursor moves, grouped by narration line.
# render.py turns it into a smooth 1080p video. Needs a fresh Kadbel server on 127.0.0.1:4995.
import json, os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = f'{HERE}/frames'; os.makedirs(OUT, exist_ok=True)
CLEAN = """for(const e of document.querySelectorAll('main *'))if(e.children.length<3&&/^Backups are only/.test(e.textContent.trim()))e.closest('div,p').remove()"""
film = []  # [{line, events:[...]}]

class Rec:
    def __init__(s, pg, scale, mode): s.pg, s.k, s.mode, s.n = pg, scale, mode, 0
    def snap(s, hold, toast=True):
        s.pg.wait_for_timeout(120); s.pg.evaluate(CLEAN)
        if not toast: s.pg.evaluate("document.getElementById('toast')&&(document.getElementById('toast').textContent='')")
        f = f'{OUT}/{len(film):02d}-{s.mode}-{s.n:03d}.jpg'; s.n += 1
        s.pg.screenshot(path=f, type='jpeg', quality=92)
        film[-1]['events'].append({'t': 'frame', 'file': f, 'hold': hold, 'mode': s.mode})
    def at(s, sel):
        b = s.pg.locator(sel).first.bounding_box(); return [(b['x'] + b['width'] / 2) * s.k, (b['y'] + b['height'] / 2) * s.k]
    def move(s, sel): film[-1]['events'].append({'t': 'move', 'to': s.at(sel)})
    def click(s, sel, after=0.6, hold_before=0.15):
        s.move(sel); film[-1]['events'].append({'t': 'click'}); s.pg.locator(sel).first.click(); s.pg.wait_for_timeout(350); s.snap(after)
    def select(s, sel, value, after=0.5):
        s.move(sel); film[-1]['events'].append({'t': 'click'}); s.pg.select_option(sel, value); s.snap(after)
    def type(s, sel, text, after=0.4):
        s.move(sel); film[-1]['events'].append({'t': 'click'}); s.pg.locator(sel).first.fill('')
        for ch in text: s.pg.locator(sel).first.press_sequentially(ch); s.snap(0.075)
        film[-1]['events'][-1]['hold'] = after

def line(i): film.append({'line': i, 'events': []})

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1.5).new_page(); R = Rec(pg, 1.5, 'desk')
    pg.goto('http://127.0.0.1:4995/')
    pg.fill('#auth [name=name]', 'Maria'); pg.fill('#auth [name=password]', 'secret123'); pg.fill('#auth [name=again]', 'secret123'); pg.check('#auth [name=agree]'); pg.click('[data-auth]')
    pg.wait_for_selector('dialog .code'); pg.click('dialog [data-x]'); pg.wait_for_selector('#setup')
    # 0 intro: the setup screen as a calm opening
    line(0); R.snap(1.0)
    # 1 setup
    line(1); R.type('#setup [name=name]', 'Corner Café'); R.select('#setup [name=type]', 'cafe')
    R.click('#setup [name=sample]', 0.5); R.click('#setup [data-submit]', 0.3); pg.wait_for_selector('.stats'); pg.wait_for_timeout(500); R.snap(0.8, toast=False)
    # 2 home
    line(2); R.move('.stats'); R.snap(1.2, toast=False)
    low = 'main .card:has-text("low"), main .card:has-text("Low")'
    try: R.move(low); R.snap(1.0, toast=False)
    except Exception: pass
    # 3 items
    line(3); R.click('nav [href="#items"]', 1.0)
    R.move('#itemTable'); R.snap(1.0)
    # 4 new item
    line(4); R.click('[data-act=newitem]', 0.5); pg.wait_for_selector('dialog[open]')
    R.type('dialog [name=name]', 'Oat milk'); R.type('dialog [name=unit]', 'L'); R.type('dialog [name=cost]', '2.10'); R.type('dialog [name=min]', '6')
    sup = pg.eval_on_selector_all('dialog [name=supplierId] option', 'o=>o.map(x=>x.value).filter(Boolean)')
    if sup: R.select('dialog [name=supplierId]', sup[0])
    R.click('dialog [data-go]', 1.0)
    # 5-7 receive
    line(5); R.click('nav [href="#dashboard"]', 0.4); R.click('main [data-act=receive]', 0.6); pg.wait_for_selector('dialog[open]')
    line(6)
    beans = pg.evaluate("list('items').find(i=>/bean/i.test(i.name)).id")
    R.select('dialog [name=itemId]', beans)
    if pg.locator('dialog [name=pack]').count():
        try: R.select('dialog [name=pack]', 'pack')
        except Exception: pass
    R.type('dialog [name=qty]', '2'); R.move('dialog [name=cost]'); R.snap(0.6); R.click('dialog [data-go]', 0.4)
    line(7); R.move('.stats'); R.snap(1.5)
    # 8-9 waste
    line(8); R.click('main [data-act=waste]', 0.5); pg.wait_for_selector('dialog[open]')
    milk = pg.evaluate("list('items').find(i=>i.name==='Milk').id"); R.select('dialog [name=itemId]', milk); R.type('dialog [name=qty]', '2')
    opts = pg.eval_on_selector_all('dialog [name=reason] option', 'o=>o.map(x=>x.value)'); pick = [o for o in opts if 'poil' in o] or opts[:1]
    R.select('dialog [name=reason]', pick[0]); R.click('dialog [data-go]', 0.4)
    line(9); R.click('nav [href="#movements"]', 1.0); R.move('main table tr:nth-child(1)'); R.snap(1.2)
    # 10-12 count, on a phone
    mob = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True).new_page(); M = Rec(mob, 2, 'phone')
    mob.goto('http://127.0.0.1:4995/'); mob.fill('#auth [name=name]', 'Maria'); mob.fill('#auth [name=password]', 'secret123'); mob.press('#auth [name=password]', 'Enter'); mob.wait_for_selector('.stats')
    line(10); M.snap(0.6, toast=False); mob.evaluate("location.hash='count'"); mob.wait_for_timeout(500); M.snap(1.0)
    line(11); ins = mob.locator('#countTable input'); vals = ['7', '54', '19']
    for i in range(min(ins.count(), 3)): M.type(f'#countTable tbody tr:nth-child({i+1}) input', vals[i])
    line(12); M.click('button:has-text("Post count")', 2.2)
    if mob.locator('dialog[open] [data-go]').count(): M.click('dialog[open] [data-go]', 0.5)
    mob.wait_for_timeout(600); M.snap(1.5)
    # 13-14 orders, back on the computer
    pg.reload(); pg.wait_for_selector('main h1')
    line(13); R.click('nav [href="#orders"]', 0.6); R.click('[data-act=autoorder]', 0.6)
    if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.6)
    pg.wait_for_timeout(500); pg.evaluate("location.hash='dashboard'"); pg.evaluate("location.hash='orders'"); pg.wait_for_timeout(400); R.snap(1.2)
    line(14); R.click('[data-act=markordered]', 0.5)
    if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.6)
    R.click('[data-act=receiveorder]', 0.5)
    if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.8)
    # 15 reports
    line(15); R.click('nav [href="#reports"]', 1.5)
    # 16 staff
    line(16); R.click('nav [href="#settings"]', 0.6); R.click('[data-act=newuser]', 0.4); pg.wait_for_selector('dialog[open]')
    R.type('dialog [name=name]', 'Nikos'); R.select('dialog [name=role]', 'staff'); R.move('dialog [data-go]'); R.snap(1.0)
    # 17 outro is drawn by render.py
    line(17)
    json.dump(film, open(f'{HERE}/film.json', 'w'), indent=1)
    print('frames', sum(sum(e['t'] == 'frame' for e in l['events']) for l in film))
