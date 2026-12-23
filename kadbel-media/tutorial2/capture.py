# Records the tutorial as a list of crisp screenshots plus cursor moves, grouped by narration line.
# render.py turns it into a smooth 1080p video. Needs a fresh Kadbel server on 127.0.0.1:4995.
import json, os, re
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
    def spot(s, sel, at=None, pad=8):
        try: b = s.pg.locator(sel).first.bounding_box(timeout=2000)
        except Exception: b = None
        if not b: print('no box for', sel); return
        film[-1]['events'].append({'t': 'spot', 'box': [(b['x'] - pad) * s.k, (b['y'] - pad) * s.k, (b['width'] + 2 * pad) * s.k, (b['height'] + 2 * pad) * s.k], 'at': at, 'mode': s.mode})
    def unspot(s): film[-1]['events'].append({'t': 'unspot'})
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
    line(1); R.type('#setup [name=name]', 'Corner Café')
    R.spot('#setup label:has([name=type])', 'what kind of business'); R.select('#setup [name=type]', 'cafe')
    R.spot('#setup label:has([name=sample])', 'load some sample stock'); R.click('#setup [name=sample]', 0.9); R.unspot()
    R.click('#setup [data-submit]', 0.3); pg.wait_for_selector('.stats'); pg.evaluate("store.set('startDone',true);render()"); pg.wait_for_timeout(500); R.snap(0.8, toast=False)
    # 2 home
    line(2); R.move('.stats'); R.snap(1.2, toast=False)
    low = 'main .two .card:first-child'
    try: R.move(low); R.snap(1.0, toast=False)
    except Exception: pass
    R.spot('.stats .stat:first-child', 'what your stock is worth'); R.spot(low, "what's running low"); R.spot('main .two .card:nth-child(2)', 'about to expire')
    # 3 items
    line(3); R.click('nav [href="#items"]', 1.0)
    R.spot('nav [href="#items"]', 'Under Items', 4); R.move('#itemTable'); R.snap(1.0)
    R.spot('#itemTable', 'everything you keep'); R.spot('#itemTable thead', 'Each one has')
    # 4 new item
    line(4); R.click('[data-act=newitem]', 0.5); pg.wait_for_selector('dialog[open]')
    for f, v, w in [('name', 'Oat milk', 'A name'), ('unit', 'L', 'a unit'), ('cost', '2.10', 'the cost'), ('min', '6', 'the level')]:
        R.spot(f'dialog label:has([name={f}])', w); R.type(f'dialog [name={f}]', v)
    R.unspot()
    R.click('dialog details summary', 0.3)
    sup = pg.eval_on_selector_all('dialog [name=supplierId] option', 'o=>o.map(x=>x.value).filter(Boolean)')
    if sup: R.select('dialog [name=supplierId]', sup[0])
    R.click('dialog [data-go]', 1.0)
    # 5-7 receive
    line(5); R.click('nav [href="#dashboard"]', 0.4); R.move('main [data-act=receive]'); R.spot('main [data-act=receive]', 'tap Receive'); R.snap(1.3); R.unspot()
    R.click('main [data-act=receive]', 0.6); pg.wait_for_selector('dialog[open]')
    line(6)
    beans = pg.evaluate("list('items').find(i=>/bean/i.test(i.name)).id")
    R.spot('dialog label:has([name=itemId])', 'Pick the item'); R.select('dialog [name=itemId]', beans)
    if pg.locator('dialog [name=pack]').count():
        try: R.select('dialog [name=pack]', 'pack')
        except Exception: pass
    R.spot('dialog label:has([name=qty])', 'how many packs'); R.type('dialog [name=qty]', '2')
    R.spot('dialog label:has([name=cost])', 'check the price'); R.move('dialog [name=cost]'); R.snap(0.6)
    R.spot('dialog [data-go]', 'and save'); R.snap(0.5); R.unspot(); R.click('dialog [data-go]', 0.4)
    line(7); R.move('.stats'); R.snap(1.5); R.spot('.stats .stat:first-child', 'Your stock goes up')
    # 8-9 waste
    line(8); R.move('main [data-act=waste]'); R.spot('main [data-act=waste]', 'tap Waste'); R.snap(1.3); R.unspot()
    R.click('main [data-act=waste]', 0.5); pg.wait_for_selector('dialog[open]')
    milk = pg.evaluate("list('items').find(i=>i.name==='Milk').id"); R.select('dialog [name=itemId]', milk); R.type('dialog [name=qty]', '2')
    opts = pg.eval_on_selector_all('dialog [name=reason] option', 'o=>o.map(x=>x.value)'); pick = [o for o in opts if 'poil' in o] or opts[:1]
    R.spot('dialog label:has([name=reason])', 'pick a reason'); R.select('dialog [name=reason]', pick[0]); R.snap(0.6); R.unspot(); R.click('dialog [data-go]', 0.4)
    line(9); R.click('nav [href="#movements"]', 1.0); R.move('main table tr:nth-child(1)'); R.snap(1.2)
    R.spot('main .card:last-child table tbody tr:nth-child(1)', 'waste is tracked', 4)
    # 10 recipes
    line(10); pg.evaluate("document.getElementById('toast').textContent=''"); R.click('nav [href="#recipes"]', 0.8)
    R.spot('main table tbody tr:nth-child(1)', 'Add your recipes', 4)
    R.move('main [data-act=editrecipe]'); R.snap(0.6); R.click('main [data-act=editrecipe]', 0.6); pg.wait_for_selector('dialog[open]')
    R.spot('dialog[open] form', 'One cappuccino uses', 6); R.snap(3.0); R.unspot(); R.click('dialog[open] [data-x]', 0.4)
    # 11 till report
    line(11); R.move('main [data-act=salesimport]'); R.spot('main [data-act=salesimport]', 'load the sales report'); R.snap(1.0); R.unspot()
    R.click('main [data-act=salesimport]', 0.6); pg.wait_for_selector('dialog[open]')
    pg.fill('dialog [name=date]', pg.evaluate("day(Date.now())")); pg.dispatch_event('dialog [name=date]', 'change')
    R.move('dialog [name=t]'); film[-1]['events'].append({'t': 'click'})
    pg.fill('dialog [name=t]', 'Item,Qty\nCappuccino,42\nWater bottle,15'); pg.wait_for_timeout(300); R.snap(0.8)
    pg.evaluate("for(const e of [document.querySelector('dialog[open]'),...document.querySelectorAll('dialog[open] *')])if(e.scrollHeight>e.clientHeight+4&&getComputedStyle(e).overflowY!=='visible')e.scrollTop=1e5"); pg.wait_for_timeout(200); R.snap(0.5)
    R.spot('dialog [data-match]', 'Match each name once', 6)
    R.select('dialog [data-key="water bottle"]', '-', 1.2); R.unspot()
    R.click('dialog[open] [data-go]', 0.6); pg.wait_for_selector('dialog[open]', state='hidden')
    R.click('nav [href="#items"]', 1.2); R.spot('#itemTable', 'out of stock by itself')
    # 12-14 count, on a phone
    mob = b.new_context(viewport={'width': 390, 'height': 844}, device_scale_factor=2, is_mobile=True, has_touch=True).new_page(); M = Rec(mob, 2, 'phone')
    mob.goto('http://127.0.0.1:4995/'); mob.fill('#auth [name=name]', 'Maria'); mob.fill('#auth [name=password]', 'secret123'); mob.press('#auth [name=password]', 'Enter'); mob.wait_for_selector('.stats'); mob.evaluate("store.set('startDone',true);render()")
    line(12); M.snap(0.6, toast=False); mob.evaluate("location.hash='count'"); mob.wait_for_timeout(500); M.snap(1.0)
    M.spot('#countTable', 'walk the shelves', 4)
    line(13); ins = mob.locator('#countTable input')
    rows = mob.eval_on_selector_all('#countTable tbody tr', 'r=>r.map(x=>x.innerText)')[:3]; print(rows)
    says = [float(re.search(r'\n\D*?(-?[\d.,]+)', t).group(1).replace(',', '')) for t in rows]
    vals = [f'{v:g}' for v in [round(says[0] - 0.8, 1), round(says[1] - 6), round(says[2] - 1.5, 1)]]; print('count', says, vals)
    for i in range(min(ins.count(), 3)):
        M.spot(f'#countTable tbody tr:nth-child({i+1})', 'Type what you actually see' if i == 0 else None, 2); M.type(f'#countTable tbody tr:nth-child({i+1}) input', vals[i])
    M.unspot()
    line(14); M.move('button:has-text("Post count")'); M.spot('button:has-text("Post count")', 'Post the count', 4); M.snap(1.2); M.unspot()
    M.click('button:has-text("Post count")', 5.5)
    if mob.locator('dialog[open] [data-go]').count():
        M.spot('dialog[open] form > *:nth-child(2)', 'shows the difference', 6)
        M.unspot(); M.click('dialog[open] [data-go]', 0.5)
    mob.wait_for_timeout(600); M.snap(1.5)
    # 15-16 orders, back on the computer
    pg.reload(); pg.wait_for_selector('main h1')
    line(15); R.click('nav [href="#orders"]', 0.6); R.spot('nav [href="#orders"]', 'open Orders', 4); R.move('[data-act=autoorder]'); R.snap(0.8)
    R.spot('[data-act=autoorder]', 'tap Auto order'); R.snap(1.0); R.unspot(); R.click('[data-act=autoorder]', 0.6)
    if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.6)
    pg.wait_for_timeout(500); pg.evaluate("location.hash='dashboard'"); pg.evaluate("location.hash='orders'"); pg.wait_for_timeout(400); R.snap(1.2)
    R.spot('main table tbody tr:nth-child(1)', 'works out what to buy', 4)
    line(16); R.spot('main table tbody tr:nth-child(1)', 'Check it', 4); R.move('[data-act=markordered]'); R.snap(0.8)
    R.spot('[data-act=markordered]', 'send it to your supplier'); R.snap(0.9); R.unspot(); R.click('[data-act=markordered]', 0.5)
    if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.6)
    R.move('[data-act=receiveorder]'); R.spot('[data-act=receiveorder]', 'receive the whole order'); R.snap(0.9); R.unspot()
    R.click('[data-act=receiveorder]', 0.5)
    if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.8)
    # 17 reports
    line(17); R.click('nav [href="#reports"]', 1.5)
    for lab, w in [('Used or sold', 'what you used'), ('Thrown away', 'what you wasted'), ('Purchases', 'what your stock cost')]:
        R.spot(f'main .stat:has(> span:text-is("{lab}"))', w, 4)
    R.spot('main select', 'for any week or month', 4)
    # 18 loss report
    line(18); pg.locator('#loss').scroll_into_view_if_needed(); R.move('#loss h2'); R.snap(0.8)
    R.spot('#loss table', 'item by item', 6); R.spot('#loss p:first-of-type', 'The gap is in euros', 6)
    # 19 staff
    line(19); R.click('nav [href="#settings"]', 0.6); pg.locator('[data-act=newuser]').scroll_into_view_if_needed(); R.move('[data-act=newuser]'); R.snap(0.6)
    R.spot('main .card:has(h2:text-is("Staff accounts"))', 'Add your staff', 6); R.snap(1.0); R.unspot()
    R.click('[data-act=newuser]', 0.4); pg.wait_for_selector('dialog[open]')
    R.spot('dialog label:has([name=name])', 'their own login'); R.type('dialog [name=name]', 'Nikos')
    R.spot('dialog label:has([name=role])', 'who made it'); R.select('dialog [name=role]', 'staff'); R.move('dialog [data-go]'); R.snap(1.0)
    # 20 outro is drawn by render.py
    line(20)
    json.dump(film, open(f'{HERE}/film.json', 'w'), indent=1)
    print('frames', sum(sum(e['t'] == 'frame' for e in l['events']) for l in film))
