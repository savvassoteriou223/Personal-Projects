"""New-look phone screens (390x693 at 1080 wide) for the week-2 Reels. Café on 4996, bakery on 4997."""
import json
from playwright.sync_api import sync_playwright
OUT='/home/claude/reels2/shots';S=1080/390;shots={}
CLEAN="for(const e of document.querySelectorAll('main *'))if(e.children.length<3&&/^Backups are only/.test(e.textContent.trim()))e.closest('div,p').remove()"
def shot(pg,name,tap=None,keep_toast=False):
    pg.mouse.move(2,2);pg.wait_for_timeout(400);pg.evaluate(CLEAN)
    if not keep_toast:pg.evaluate("document.getElementById('toast')&&(document.getElementById('toast').textContent='')")
    f=f'{OUT}/{name}.jpg';pg.screenshot(path=f,type='jpeg',quality=92);t=None
    if tap:
        b=pg.locator(tap).first.bounding_box();t=[(b['x']+b['width']/2)*S,(b['y']+b['height']/2)*S]
    shots[name]={'file':f,'tap':t}
def owner(pg,url,typ,name):
    pg.goto(url);pg.fill('#auth [name=name]','Maria');pg.fill('#auth [name=password]','secret123');pg.fill('#auth [name=again]','secret123');pg.check('#auth [name=agree]');pg.click('[data-auth]')
    pg.wait_for_selector('dialog .code');pg.click('dialog [data-x]');pg.wait_for_selector('#setup');pg.fill('#setup [name=name]',name);pg.select_option('#setup [name=type]',typ);pg.check('#setup [name=sample]');pg.click('#setup [data-submit]');pg.wait_for_selector('.stats');pg.wait_for_timeout(500)
def iid(pg,rx):return pg.evaluate(f"list('items').find(i=>/{rx}/i.test(i.name)).id")
with sync_playwright() as p:
    b=p.chromium.launch();ctx=lambda:b.new_context(viewport={'width':390,'height':693},device_scale_factor=S)
    # ---------- café ----------
    pg=ctx().new_page();owner(pg,'http://127.0.0.1:4996/','cafe','Café Nicosia')
    shot(pg,'cafe-home','main [data-act=receive]')
    pg.click('main [data-act=receive]');pg.wait_for_selector('dialog[open]');pg.select_option('dialog [name=itemId]',iid(pg,'coffee'));pg.fill('dialog [name=qty]','5')
    shot(pg,'cafe-receive','dialog [data-go]')
    pg.click('dialog [data-go]');pg.wait_for_selector('dialog',state='hidden');shot(pg,'cafe-received',None,keep_toast=True)
    shot(pg,'cafe-tocount','main :text("Count now")')
    pg.evaluate("location.hash='count'");pg.wait_for_timeout(400);shot(pg,'cafe-count')
    ins=pg.locator('#countTable input')
    for i,v in enumerate(['8.6','44','40','3.4'][:ins.count()]):ins.nth(i).fill(v)
    shot(pg,'cafe-count-typed','button:has-text("Post count")')
    pg.locator('button:has-text("Post count")').first.click();pg.wait_for_timeout(600)
    if pg.locator('dialog[open] [data-go]').count():pg.click('dialog[open] [data-go]');pg.wait_for_timeout(600)
    pg.evaluate("location.hash='reports'");pg.wait_for_timeout(600);shot(pg,'cafe-reports')
    # ---------- bakery ----------
    pg=ctx().new_page();owner(pg,'http://127.0.0.1:4997/','bakery','Bakery Nicosia')
    shot(pg,'bakery-home')
    pg.evaluate("location.hash='count'");pg.wait_for_timeout(400);ins=pg.locator('#countTable input')
    names=pg.eval_on_selector_all('#countTable tbody tr','r=>r.map(x=>x.innerText.split("\\n")[0])')
    vals={'Flour':'18','Butter':'9','Yeast':'0.9','Eggs':'150'}
    for i,n in enumerate(names):
        for k,v in vals.items():
            if n.startswith(k):ins.nth(i).fill(v)
    pg.locator('button:has-text("Post count")').first.click();pg.wait_for_timeout(600)
    if pg.locator('dialog[open] [data-go]').count():pg.click('dialog[open] [data-go]');pg.wait_for_timeout(600)
    pg.evaluate("location.hash='dashboard'");pg.wait_for_timeout(500);pg.evaluate(CLEAN)
    pg.locator('h2:has-text("Running low")').first.evaluate("e=>e.scrollIntoView({block:'start'})");pg.mouse.wheel(0,-60);pg.wait_for_timeout(300)
    shot(pg,'bakery-low','button:has-text("Create orders")')
    pg.locator('button:has-text("Create orders")').first.click();pg.wait_for_timeout(800)
    if pg.locator('dialog[open]').count():shot(pg,'bakery-order-dialog','dialog[open] [data-go]')
    if pg.locator('dialog[open] [data-go]').count():pg.click('dialog[open] [data-go]');pg.wait_for_timeout(700)
    pg.evaluate("location.hash='orders'");pg.wait_for_timeout(600);shot(pg,'bakery-orders')
json.dump(shots,open('/home/claude/reels2/shots.json','w'),indent=1);print(list(shots))
