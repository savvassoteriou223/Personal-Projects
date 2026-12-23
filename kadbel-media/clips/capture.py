# Records the 13 side-menu clips as screenshots + cursor moves + highlight boxes, one film.json per clip.
# Needs a fresh Kadbel server on 127.0.0.1:4995.
import json, os, re, sys, datetime
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = """for(const e of document.querySelectorAll('main *'))if(e.children.length<3&&/^Backups are only/.test(e.textContent.trim()))e.closest('div,p').remove();document.getElementById('toast').textContent='';for(const c of document.querySelectorAll('main .card')){const h=c.querySelector('h2');if(h&&/^(Phones and other computers|Backups|This computer|Kadbel Cloud|Licence|Data)$/.test(h.textContent.trim()))c.remove()}"""
ONLY = sys.argv[1:]  # optional clip ids to record
film = []

class Rec:
    def __init__(s, pg, scale, out): s.pg, s.k, s.out, s.n = pg, scale, out, 0
    def snap(s, hold):
        s.pg.wait_for_timeout(150); s.pg.evaluate(CLEAN)
        f = f'{s.out}/f{s.n:03d}.jpg'; s.n += 1
        s.pg.screenshot(path=f, type='jpeg', quality=92)
        film[-1]['events'].append({'t': 'frame', 'file': f, 'hold': hold, 'mode': 'desk'})
    def at(s, sel):
        b = s.pg.locator(sel).first.bounding_box(); return [(b['x'] + b['width'] / 2) * s.k, (b['y'] + b['height'] / 2) * s.k]
    def move(s, sel): film[-1]['events'].append({'t': 'move', 'to': s.at(sel)})
    def click(s, sel, after=0.6):
        s.move(sel); film[-1]['events'].append({'t': 'click'}); s.pg.locator(sel).first.click(); s.pg.wait_for_timeout(350); s.snap(after)
    def select(s, sel, value=None, label=None, after=0.5):
        s.move(sel); film[-1]['events'].append({'t': 'click'})
        s.pg.select_option(sel, value) if label is None else s.pg.select_option(sel, label=label); s.pg.wait_for_timeout(250); s.snap(after)
    def check(s, sel, after=0.4):
        s.move(sel); film[-1]['events'].append({'t': 'click'}); s.pg.locator(sel).first.check(); s.pg.wait_for_timeout(250); s.snap(after)
    def type(s, sel, text, after=0.4):
        s.move(sel); film[-1]['events'].append({'t': 'click'}); s.pg.locator(sel).first.fill('')
        for ch in text: s.pg.locator(sel).first.press_sequentially(ch); s.snap(0.075)
        film[-1]['events'][-1]['hold'] = after
    def fill(s, sel, text, after=0.5):
        s.move(sel); film[-1]['events'].append({'t': 'click'}); s.pg.fill(sel, text); s.pg.dispatch_event(sel, 'change'); s.pg.wait_for_timeout(200); s.snap(after)
    def scroll(s, sel, after=0.6):
        s.unspot(); s.pg.locator(sel).first.evaluate("e=>{e.scrollIntoView({block:'start'});scrollBy(0,-20)}"); s.pg.wait_for_timeout(250); s.snap(after)
    def go(s, page, after=0.8): s.unspot(); s.click(f'nav [href="#{page}"]', after)
    def spot(s, sel, at=None, pad=8):
        try: b = s.pg.locator(sel).first.bounding_box(timeout=2000)
        except Exception: b = None
        if not b: print('  no box for', sel); return
        film[-1]['events'].append({'t': 'spot', 'box': [(b['x'] - pad) * s.k, (b['y'] - pad) * s.k, (b['width'] + 2 * pad) * s.k, (b['height'] + 2 * pad) * s.k], 'at': at, 'mode': 'desk'})
    def unspot(s): film[-1]['events'].append({'t': 'unspot'})
    def close(s, after=0.4):
        if s.pg.locator('dialog[open] [data-x]').count(): s.click('dialog[open] [data-x]', after)

def line(i): film.append({'line': i, 'events': []})
def dlg_go(pg):
    pg.wait_for_selector('dialog[open]'); pg.click('dialog[open] [data-go]'); pg.wait_for_timeout(500)
    if pg.locator('dialog[open] [data-go]').count(): pg.click('dialog[open] [data-go]'); pg.wait_for_timeout(500)

def move_form(pg, act, item, qty, reason=None, cost=None):
    pg.evaluate("location.hash='dashboard'"); pg.wait_for_timeout(300); pg.click(f'main [data-act={act}]'); pg.wait_for_selector('dialog[open]')
    pg.select_option('dialog [name=itemId]', pg.evaluate(f"list('items').find(i=>i.name==={json.dumps(item)}).id")); pg.fill('dialog [name=qty]', str(qty))
    if reason: pg.select_option('dialog [name=reason]', label=reason)
    if cost is not None and pg.locator('dialog [name=cost]').count(): pg.fill('dialog [name=cost]', str(cost))
    pg.click('dialog [data-go]'); pg.wait_for_timeout(400)

def seed(pg):
    pg.goto('http://127.0.0.1:4995/')
    pg.fill('#auth [name=name]', 'Maria'); pg.fill('#auth [name=password]', 'secret123'); pg.fill('#auth [name=again]', 'secret123'); pg.check('#auth [name=agree]'); pg.click('[data-auth]')
    pg.wait_for_selector('dialog .code'); pg.click('dialog [data-x]'); pg.wait_for_selector('#setup')
    pg.fill('#setup [name=name]', 'Corner Café'); pg.select_option('#setup [name=type]', 'cafe'); pg.check('#setup [name=sample]'); pg.click('#setup [data-submit]'); pg.wait_for_selector('.stats')
    # barcodes and minimum levels
    pg.evaluate("""async()=>{const set={'Coffee beans':['5201000000017'],'Milk':['5201000000024',30,40],'Croissant (frozen)':['5201000000031',80,120],'Sugar':['5201000000048']};
      for(const i of list('items')){const v=set[i.name];if(!v)continue;const n={...i,sku:v[0]};if(v[1]!=null){n.min=v[1];n.par=v[2]}await put('items',n)}}""")
    pg.reload(); pg.wait_for_selector('.stats')
    # oranges for fresh juice: 0.6 kg raw per glass, 0.25 kg of it is peel
    pg.evaluate("""async()=>{const sup=list('suppliers')[0];const id=uid();await put('items',{id,name:'Oranges',category:'Fruit',unit:'kg',packName:'box',packSize:10,min:5,par:15,cost:1.6,sku:'',supplierId:sup?sup.id:''});
      await put('recipes',{id:uid(),name:'Fresh orange juice',price:4,yields:1,lines:[{itemId:id,qty:0.6,trim:0.25}]})}""")
    pg.reload(); pg.wait_for_selector('.stats'); move_form(pg, 'receive', 'Oranges', 10, cost=1.6)
    pg.evaluate("async()=>{await put('settings',{...S.settings,vat:9})}")
    # 30 days of believable history before today: weekly deliveries, daily coffees and juices, some waste
    pg.evaluate("""async()=>{
      const st=list('locations').find(l=>l.name==='Store room').id, it=n=>list('items').find(i=>i.name===n).id, rec=n=>list('recipes').find(r=>r.name===n);
      const D=864e5, b=new Date(); b.setHours(0,0,0,0); const day=d=>b.getTime()-d*D; let seed=7; const r=()=>(seed=(seed*16807)%2147483647)/2147483647;
      const ms=[]; const mv=(d,h,o)=>ms.push({id:uid(),ts:day(d)+h*36e5+Math.floor(r()*36e5),user:'Maria',note:'',...o});
      const buy=(d,n,q,c)=>mv(d,8,{type:'receive',itemId:it(n),qty:q,to:st,cost:c,note:'Weekly delivery'});
      for(const [d,f] of [[30,1],[23,1],[16,1.04],[9,1.04],[2,1.08]]){buy(d,'Coffee beans',d===30?6:4.5,18*f);buy(d,'Milk',d===30?48:38,1.1);buy(d,'Croissant (frozen)',d===30?90:70,0.45);buy(d,'Sugar',d===30?4:1.5,1.2);buy(d,'Oranges',d===30?20:18,1.6)}
      const cap=rec('Cappuccino'), oj=rec('Fresh orange juice');
      for(let d=29;d>=1;d--){const n=Math.round(22+r()*18), j=Math.round(2+r()*3), c=Math.round(5+r()*6);
        mv(d,13,{type:'sale',itemId:it('Coffee beans'),qty:+(n*0.018).toFixed(3),from:st,recipeId:cap.id,revenue:n*3.5,note:n+' × Cappuccino'});
        mv(d,13,{type:'sale',itemId:it('Milk'),qty:+(n*0.15).toFixed(3),from:st,recipeId:cap.id,revenue:0,note:n+' × Cappuccino'});
        mv(d,14,{type:'sale',itemId:it('Oranges'),qty:+(j*0.35).toFixed(3),from:st,recipeId:oj.id,revenue:j*4,note:j+' × Fresh orange juice'});
        mv(d,14,{type:'waste',itemId:it('Oranges'),qty:+(j*0.25).toFixed(3),from:st,recipeId:oj.id,reason:'Trim',note:j+' × Fresh orange juice'});
        mv(d,15,{type:'use',itemId:it('Croissant (frozen)'),qty:c,from:st,note:'Sold at the counter'});
        mv(d,15,{type:'use',itemId:it('Sugar'),qty:+(0.08+r()*0.06).toFixed(3),from:st});
        if(d%6===0)mv(d,17,{type:'waste',itemId:it('Milk'),qty:1,from:st,reason:'Spoiled'});
        if(d%5===0)mv(d,18,{type:'waste',itemId:it('Croissant (frozen)'),qty:2,from:st,reason:'Stale or unsold'})}
      ms.sort((a,b)=>a.ts-b.ts); for(let i=0;i<ms.length;i+=60)await addMoves(ms.slice(i,i+60))}""")
    pg.reload(); pg.wait_for_selector('.stats')
    move_form(pg, 'waste', 'Milk', 2, 'Spoiled'); move_form(pg, 'use', 'Coffee beans', 0.4); move_form(pg, 'waste', 'Croissant (frozen)', 4)
    move_form(pg, 'receive', 'Sugar', 2, cost=1.3)
    # till report: 42 cappuccinos today
    pg.evaluate("location.hash='recipes'"); pg.wait_for_timeout(300); pg.click('main [data-act=salesimport]'); pg.wait_for_selector('dialog[open]')
    pg.fill('dialog [name=date]', pg.evaluate("day(Date.now())")); pg.dispatch_event('dialog [name=date]', 'change')
    pg.fill('dialog [name=t]', 'Item,Qty\nCappuccino,42'); pg.wait_for_timeout(300); pg.click('dialog[open] [data-go]'); pg.wait_for_timeout(500)
    pg.evaluate("""async()=>{const C=compute();for(const i of list('items'))if(i.name==='Milk'||i.name==='Croissant (frozen)'){const t=C.total[i.id]||0,step=i.name==='Milk'?12:30;await put('items',{...i,min:Math.ceil((t+5)/step)*step,par:Math.ceil((t+5)/step)*step+2*step})}}""")
    # a count with small differences
    pg.evaluate("location.hash='count'"); pg.wait_for_timeout(400)
    names = [t.split('\n')[0].split('\t')[0].strip() for t in pg.eval_on_selector_all('#countTable tbody tr', 'r=>r.map(x=>x.innerText)')]
    says = pg.evaluate("ns=>{const C=compute();return ns.map(n=>{const i=list('items').find(x=>x.name===n);return i?+((C.stock[i.id]||{})[ui.countLoc]||0).toFixed(3):0})}", names); print('  count', names, says)
    for i, v in enumerate([round(says[0] - 0.3, 2), says[1] - 3, round(says[2] - 1, 1), says[3]][:len(says)]): pg.fill(f'#countTable tbody tr:nth-child({i+1}) input', f'{v:g}')
    pg.click('main [data-act=postcount]'); dlg_go(pg)
    # an expiry date on the croissants, a changed minimum on sugar, a second staff member
    pg.evaluate("location.hash='expiry'"); pg.wait_for_timeout(300); pg.click('main tr:has-text("Croissant") [data-act=setdate]'); pg.wait_for_selector('dialog[open]')
    pg.fill('dialog [name=d]', (datetime.date.today() + datetime.timedelta(days=4)).isoformat()); pg.click('dialog [data-go]'); pg.wait_for_timeout(400)
    pg.evaluate("location.hash='items'"); pg.wait_for_timeout(300); pg.click('main tr:has-text("Sugar") [data-act=edititem]'); pg.wait_for_selector('dialog[open]')
    pg.fill('dialog [name=min]', '3'); pg.click('dialog [data-go]'); pg.wait_for_timeout(400)
    pg.evaluate("location.hash='settings'"); pg.wait_for_timeout(300); pg.click('[data-act=newuser]'); pg.wait_for_selector('dialog[open]')
    pg.fill('dialog [name=name]', 'Nikos'); pg.fill('dialog [name=password]', 'secret123'); pg.select_option('dialog [name=role]', 'staff'); pg.click('dialog [data-go]'); pg.wait_for_timeout(500)
    if pg.locator('dialog[open]').count(): pg.click('dialog[open] [data-x]')
    pg.evaluate("location.hash='dashboard'"); pg.wait_for_timeout(400); pg.evaluate("scrollTo(0,0)")

def card(h): return f'main .card:has(h2:text-is("{h}"))'

def clips(R, pg):
    C = {}
    def c01():
        line(0); R.go('dashboard', 1.5); R.spot('main .head h1', 'first thing you see', 6)
        line(1); R.move('main .quick'); R.snap(0.6); R.spot('main .quick', 'The buttons at the top')
        line(2); R.spot('.stats .stat:nth-child(1)', 'what your stock is worth'); R.spot('.stats .stat:nth-child(3)', 'need reordering')
        R.spot('.stats .stat:nth-child(4)', 'what expires'); R.spot('.stats .stat:nth-child(5)', 'what you threw away')
        line(3); R.scroll('main .two'); R.spot('main .two .card:first-child', "what's running low"); R.spot('main .two .card:nth-child(2)', 'about to expire')
        R.spot(card('Latest activity'), 'the latest activity')
    def c02():
        line(0); R.go('count', 1.2); R.spot('#countTable', 'check what')
        line(1); R.spot('#countLoc', 'Pick the storage area'); R.select('#countLoc', label='Fridge', after=0.8); R.select('#countLoc', label='Store room', after=0.6); R.unspot()
        exp = pg.evaluate("()=>{const C=compute(),st=n=>{const i=list('items').find(x=>x.name===n);return {t:(C.stock[i.id]||{})[ui.countLoc]||0,p:i.packSize||1,n:i.packName||'pack'}};return [st('Coffee beans'),st('Milk')]}")
        beans = f"{max(0, round(exp[0]['t'] - 0.2, 1)):g}"; m = exp[1]; packs = int(m['t'] // m['p']) if m['p'] > 1 else 0
        milk = f"{packs} {m['n']} + {max(0, round(m['t'] - packs * m['p'] - 1)):g}" if packs else f"{max(0, round(m['t'] - 1)):g}"; print('  count clip', beans, milk)
        R.spot('#countTable tbody tr:nth-child(1)', 'type what you see'); R.type('#countTable tbody tr:nth-child(1) input', beans)
        R.spot('#countTable tbody tr:nth-child(3)', 'You can type packs'); R.type('#countTable tbody tr:nth-child(3) input', milk, 0.8)
        line(2); R.move('main [data-act=walk]'); R.spot('main [data-act=walk]', 'Set shelf order'); R.snap(1.0); R.unspot()
        line(3); R.move('main [data-act=postcount]'); R.spot('main [data-act=postcount]', 'post the count'); R.snap(0.6); R.unspot()
        R.click('main [data-act=postcount]', 0.6); pg.wait_for_selector('dialog[open]'); R.spot('dialog[open] form > *:nth-child(2)', 'records any difference', 6); R.snap(2.5); R.unspot()
        R.click('dialog[open] [data-go]', 0.6)
        if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.6)
    def c03():
        line(0); R.go('scan', 1.2); R.spot('main .card.qs', 'fastest way')
        line(1); R.spot('main .seg', 'Choose what each scan does'); R.click('[data-qsmode=receive]', 0.5); R.click('[data-qsmode=use]', 0.6); R.unspot()
        R.spot('#qs-in', 'Then scan'); R.type('#qs-in', '5201000000024', 0.2); pg.press('#qs-in', 'Enter'); pg.wait_for_timeout(400); R.snap(0.8)
        R.type('#qs-in', '5201000000017', 0.2); pg.press('#qs-in', 'Enter'); pg.wait_for_timeout(400); R.snap(0.6); R.spot('#qs-last', 'booked straight away')
        line(2); R.scroll('#qs-log', 0.6); R.spot('#qs-log button:has-text("Undo")', 'Press Undo', 6); R.snap(1.2)
    def c04():
        line(0); R.go('expiry', 1.2); R.spot('main .card:has-text("Dated stock")', 'dated stock')
        line(1); R.spot('main tr:has-text("Milk")', 'Add the date'); R.click('main tr:has-text("Milk") [data-act=setdate]', 0.6); pg.wait_for_selector('dialog[open]'); R.unspot()
        R.spot('dialog[open] label', 'add it later'); R.fill('dialog [name=d]', (datetime.date.today() + datetime.timedelta(days=6)).isoformat(), 0.8)
        R.unspot(); R.click('dialog[open] [data-go]', 0.8)
        line(2); R.spot('main .card:has-text("Dated stock")', 'oldest stock is used first'); R.go('dashboard', 0.8); R.scroll('main .two', 0.8); R.spot('main .two .card:nth-child(2)', 'warns you a week before')
    def c05():
        line(0); R.go('recipes', 1.0); R.spot('main table tbody tr:has-text("Cappuccino")', 'what one sale uses up', 4); R.move('main tr:has-text("Cappuccino") [data-act=editrecipe]'); R.snap(1.2); R.unspot()
        R.click('main tr:has-text("Cappuccino") [data-act=editrecipe]', 0.6); pg.wait_for_selector('dialog[open]'); R.spot('dialog[open] form', 'A cappuccino', 6); R.snap(1.5); R.unspot(); R.close()
        line(1); R.click('main tr:has-text("orange") [data-act=editrecipe]', 0.6); pg.wait_for_selector('dialog[open]')
        R.spot('dialog[open] .line [data-k=qty]', 'Use the raw amount', 6); R.snap(2.0)
        R.spot('dialog[open] .line [data-k=trim]', 'trimmed off', 6); R.snap(4.0); R.spot('dialog[open] p:has-text("Use the raw amount")', 'counts as waste', 6); R.snap(3.5); R.unspot(); R.close()
        line(2); R.spot('main table', 'works out what each one costs', 4)
        line(3); R.move('main [data-act=salesimport]'); R.spot('main [data-act=salesimport]', 'Load the sales report'); R.snap(0.6); R.unspot()
        R.click('main [data-act=salesimport]', 0.6); R.spot('dialog[open] form', 'comes out of stock', 6); R.snap(1.5); R.unspot(); R.close()
        line(4); R.spot(card('Made in-house'), 'Made in-house', 4); R.move('main [data-act=newprep]'); R.snap(0.8)
    def c06():
        line(0); R.go('orders', 1.2); R.spot('main .head', 'buy from your suppliers', 4)
        line(1); R.move('main [data-act=autoorder]'); R.spot('main [data-act=autoorder]', 'Auto-fill'); R.snap(0.6); R.unspot(); R.click('main [data-act=autoorder]', 0.6)
        if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.6)
        pg.evaluate("location.hash='dashboard'"); pg.evaluate("location.hash='orders'"); pg.wait_for_timeout(400); R.snap(1.0)
        R.spot('main table tbody tr:nth-child(1)', 'makes one order', 4)
        line(2); R.spot('main table tbody tr:nth-child(1) button:has-text("Send")', 'Send it by WhatsApp'); R.click('main table tbody tr:nth-child(1) button:has-text("Send")', 0.6)
        if pg.locator('dialog[open]').count(): R.spot('dialog[open] form', 'by WhatsApp or email', 6); R.snap(1.2); R.unspot(); R.close()
        R.move('[data-act=markordered]'); R.spot('[data-act=markordered]', 'mark it as sent'); R.snap(0.7); R.unspot(); R.click('[data-act=markordered]', 0.5)
        if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.6)
        R.unspot()
        line(3); R.move('[data-act=receiveorder]'); R.spot('[data-act=receiveorder]', 'receive the whole order'); R.snap(0.8); R.unspot(); R.click('[data-act=receiveorder]', 0.5)
        if pg.locator('dialog[open] [data-go]').count(): R.click('dialog[open] [data-go]', 0.8)
        R.unspot(); R.spot('main table tbody tr:nth-child(1)', 'in one tap', 4)
    def c07():
        line(0); R.go('items', 1.2); R.spot('#itemTable', 'full list', 4)
        line(1); R.spot('main .row.card', 'Search, or filter', 4); R.type('#f-search', 'milk', 0.8); R.fill('#f-search', '', 0.3)
        R.select('#f-stat', 'low', after=1.0); R.select('#f-stat', '', after=0.4); R.unspot()
        line(2); R.spot('main [data-act=newitem]', 'Add new items'); R.move('main [data-act=newitem]'); R.snap(0.5); R.spot('main [data-act=import]', 'import your whole list'); R.move('main [data-act=import]'); R.snap(0.5); R.unspot()
        line(3); R.click('main tr:has-text("Milk") [data-act=viewitem]', 0.6); pg.wait_for_selector('dialog[open]'); R.spot('dialog[open] form', "where it's stored", 6); R.snap(2.0); R.unspot(); R.close()
    def c08():
        line(0); R.go('suppliers', 0.8); R.click('main [data-act=newsupplier]', 0.5); pg.wait_for_selector('dialog[open]')
        R.spot('dialog[open] form', 'with a contact name', 6)
        R.type('dialog [name=name]', 'Fresh Dairy Ltd'); R.type('dialog [name=contact]', 'Andreas'); R.type('dialog [name=phone]', '+357 99 123456'); R.type('dialog [name=email]', 'orders@freshdairy.cy', 0.6)
        R.snap(0.8); R.unspot(); R.click('dialog[open] [data-go]', 1.5); R.spot('main table tbody tr:has-text("Fresh Dairy")', 'keeps the people', 4); R.snap(1.0)
        line(1); R.go('items', 0.6); R.click('main tr:has-text("Milk") [data-act=edititem]', 0.6); pg.wait_for_selector('dialog[open]')
        R.spot('dialog label:has([name=supplierId])', 'Link your items'); R.select('dialog [name=supplierId]', label='Fresh Dairy Ltd', after=0.8); R.unspot(); R.click('dialog[open] [data-go]', 0.6)
        line(2); R.go('reports', 0.6); R.scroll(card('Spend by supplier'), 0.8); R.spot(card('Spend by supplier'), 'how much you spend')
    def c09():
        line(0); R.go('reports', 1.0); R.spot('main .head select', 'Pick the last week'); R.select('main .head select', label='Last 7 days', after=0.6); R.select('main .head select', label='Last 30 days', after=0.6); R.unspot()
        line(1)
        for lab, w in [('Purchases', 'what you bought'), ('Used or sold', 'what you used'), ('Thrown away', 'what you threw away'), ('Missing at counts', 'went missing')]:
            R.spot(f'main .stat:has(> span:text-is("{lab}"))', w, 4)
        line(2); R.scroll(card('Where your stock went'), 0.8); R.spot(card('Where your stock went'), 'where your stock went'); R.spot(card('Running out soon'), 'what runs out soon')
        R.scroll(card('Slow stock'), 0.6); R.spot(card('Slow stock'), "what isn't moving")
        line(3); pg.evaluate('scrollTo(0,0)'); R.snap(0.6); R.move('main button:has-text("Print")'); R.spot('main button:has-text("Print")', 'Print it'); R.snap(1.0)
    def c10():
        line(0); R.go('movements', 1.2); R.spot('main .card:last-child table', 'every stock movement', 4)
        line(1); R.spot('#f-mtype', 'Filter by type'); R.select('#f-mtype', 'waste', after=1.0); R.select('#f-mtype', '', after=0.5); R.unspot()
        R.move('main [data-act=expmoves]'); R.spot('main [data-act=expmoves]', 'export everything'); R.snap(0.8); R.unspot()
        line(2); R.spot('main .card:last-child tbody tr:has([data-act=correct]) td:last-child', 'Correct it, or undo it', 6); R.move('main .card:last-child tbody tr:has([data-act=correct]) [data-act=correct]'); R.snap(1.5)
    def c11():
        pg.evaluate("async()=>{for(const i of list('items'))if(i.name==='Sugar'||i.name==='Coffee beans')await put('items',{...i,min:Math.ceil((compute().total[i.id]||0)+2)})}"); pg.wait_for_timeout(300)
        line(0); R.go('lists', 1.0); R.spot('main details[data-cols] .row', 'the columns', 4); R.spot('main .card .row:first-child', 'filters', 4)
        line(1); R.check('main input[data-v=low]', 0.6); R.check('main input[data-col=supplier]', 0.5); R.check('main input[data-col=min]', 0.8); R.spot('main .card:last-of-type', 'only what', 4)
        line(2); R.spot('main [data-act=saveview]', 'Save it'); R.move('main [data-act=saveview]'); R.snap(0.6); R.spot('main [data-act=expxlsx]', 'export it to Excel'); R.move('main [data-act=expxlsx]'); R.snap(0.6)
    def c12():
        line(0); R.go('changes', 1.2); R.spot('#changeList', 'records every edit', 4)
        line(1); R.spot('#changeList tbody tr:has-text("Warning level")', 'who changed what', 4); R.move('#changeList tbody tr:has-text("Warning level")'); R.snap(1.0)
        R.spot('#changeList thead', 'the old value', 4); R.snap(0.6)
        line(2); pg.locator('main p:has-text("Nothing here can be edited")').first.evaluate("e=>e.scrollIntoView({block:'center'})"); pg.wait_for_timeout(300); R.snap(0.8); R.spot('main p:has-text("Nothing here can be edited")', 'Nothing here can be edited', 6)
    def c13():
        line(0); R.go('settings', 0.6); R.scroll(card('Business'), 0.8); R.spot('#biz label:first-child', 'business name'); R.spot('#biz label:has([name=type])', 'and type'); R.spot('#biz fieldset', 'switches on the features')
        line(1); R.scroll(card('Staff accounts'), 0.8); R.spot(card('Staff accounts'), 'Add your staff'); R.move('[data-act=newuser]'); R.snap(0.8)
        line(2); R.scroll(card('My account'), 0.8); R.spot('main label:has([data-theme-pick])', 'day or night'); R.spot('main label:has([data-lang-pick])', 'your language'); R.move('main [data-lang-pick]'); R.snap(0.8)
    for cid, fn in [('01-dashboard', c01), ('02-stock-count', c02), ('03-quick-scan', c03), ('04-expiry', c04), ('05-recipes', c05), ('06-orders', c06), ('07-items', c07),
                    ('08-suppliers', c08), ('09-reports', c09), ('10-history', c10), ('11-stock-lists', c11), ('12-changes', c12), ('13-settings', c13)]:
        global film
        out = f'{HERE}/{cid}/frames'; os.makedirs(out, exist_ok=True)
        for f in os.listdir(out): os.remove(f'{out}/{f}')
        film = []; R.out, R.n = out, 0
        pg.evaluate("location.hash='dashboard'"); pg.wait_for_timeout(300); pg.evaluate('scrollTo(0,0)')
        fn(); json.dump(film, open(f'{HERE}/{cid}/film.json', 'w'), indent=1)
        print(cid, 'lines', len(film), 'frames', R.n, 'spots', sum(e['t'] == 'spot' for l in film for e in l['events']))

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_context(viewport={'width': 1280, 'height': 720}, device_scale_factor=1.5).new_page()
    seed(pg); R = Rec(pg, 1.5, HERE); clips(R, pg)
