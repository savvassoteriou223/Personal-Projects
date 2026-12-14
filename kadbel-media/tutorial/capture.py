import json,sys
from playwright.sync_api import sync_playwright
OUT='/home/claude/tutorial/shots';import os;os.makedirs(OUT,exist_ok=True)
S=1080/390;shots=[]
CLEAN="for(const e of document.querySelectorAll('main *'))if(e.children.length<3&&/^Backups are only/.test(e.textContent.trim()))e.closest('div,p').remove()"
def shot(pg,name,tap=None,cap='',hold=2.5,keep_toast=False):
    pg.mouse.move(2,2);pg.wait_for_timeout(350);pg.evaluate(CLEAN)
    if not keep_toast:pg.evaluate("document.getElementById('toast')&&(document.getElementById('toast').textContent='')")
    f=f'{OUT}/{len(shots):02d}-{name}.jpg';pg.screenshot(path=f,type='jpeg',quality=92)
    t=None
    if tap:
        b=pg.locator(tap).first.bounding_box();t=[(b['x']+b['width']/2)*S,(b['y']+b['height']/2)*S]
    shots.append({'file':f,'tap':t,'cap':cap,'hold':hold})
with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_context(viewport={'width':390,'height':693},device_scale_factor=S).new_page()
    pg.goto('http://127.0.0.1:4995/');pg.fill('#auth [name=name]','Maria');pg.fill('#auth [name=password]','secret123');pg.fill('#auth [name=again]','secret123');pg.check('#auth [name=agree]');pg.click('[data-auth]')
    pg.wait_for_selector('dialog .code');pg.click('dialog [data-x]');pg.wait_for_selector('#setup');pg.fill('#setup [name=name]','Your Café');pg.select_option('#setup [name=type]','cafe');pg.check('#setup [name=sample]');pg.click('#setup [data-submit]');pg.wait_for_selector('.stats');pg.wait_for_timeout(500)
    pg.evaluate("for(const e of document.querySelectorAll('main *'))if(e.children.length<3&&/^Backups are only/.test(e.textContent.trim()))e.closest('div,p').remove()")
    shot(pg,'home',None,'Your stock, in euros. At a glance.',3.5)
    # receive
    shot(pg,'home-tap-receive','main [data-act=receive]','1. A delivery arrives: tap Receive',2.2)
    pg.click('main [data-act=receive]');pg.wait_for_selector('dialog[open]')
    milk=pg.evaluate("list('items').find(i=>i.name==='Milk').id");pg.select_option('dialog [name=itemId]',milk);pg.fill('dialog [name=qty]','24')
    shot(pg,'receive-form','dialog [data-go]','Pick the item, type how much, Save',3.2)
    pg.click('dialog [data-go]');pg.wait_for_selector('dialog',state='hidden')
    shot(pg,'receive-done',None,'Stock and value update straight away',2.4,keep_toast=True)
    # waste
    shot(pg,'home-tap-waste','main [data-act=waste]','2. Something spoiled? Tap Waste',2.2)
    pg.click('main [data-act=waste]');pg.wait_for_selector('dialog[open]')
    cr=pg.evaluate("list('items').find(i=>/Croissant/.test(i.name)).id");pg.select_option('dialog [name=itemId]',cr);pg.fill('dialog [name=qty]','6')
    opts=pg.eval_on_selector_all('dialog [name=reason] option','o=>o.map(x=>x.value)');pick=[o for o in opts if 'Spoil' in o or 'spoil' in o] or opts[:1];pg.select_option('dialog [name=reason]',pick[0])
    shot(pg,'waste-form','dialog [data-go]','Choose a reason. Waste stops hiding in the totals',3.4)
    pg.click('dialog [data-go]');pg.wait_for_selector('dialog',state='hidden')
    # count
    pg.evaluate("location.hash='count'");pg.wait_for_timeout(400)
    shot(pg,'count',None,'3. Count on your phone, shelf by shelf',2.6)
    ins=pg.locator('#countTable input');n=ins.count();vals=['5.2','44','45','1.2']
    for i in range(min(n,4)):ins.nth(i).fill(vals[i])
    shot(pg,'count-typed','[data-act=postcount], button:has-text("Post count")','Type what you see, then Post count',3.4)
    pg.locator('button:has-text("Post count")').first.click();pg.wait_for_timeout(600)
    if pg.locator('dialog[open] [data-go]').count():pg.click('dialog[open] [data-go]');pg.wait_for_timeout(600)
    # reports
    pg.evaluate("location.hash='reports'");pg.wait_for_timeout(600)
    shot(pg,'reports',None,'4. See exactly what went missing, in euros',3.8)
    # orders
    pg.evaluate("location.hash='dashboard'");pg.wait_for_timeout(500)
    pg.evaluate("for(const e of document.querySelectorAll('main *'))if(e.children.length<3&&/^Backups are only/.test(e.textContent.trim()))e.closest('div,p').remove()")
    pg.evaluate(CLEAN);lo=pg.locator('h2:has-text("Running low")').first
    if lo.count():lo.evaluate("e=>e.scrollIntoView({block:'center'})")
    btn='[data-act=autoorders], button:has-text("Create orders")'
    shot(pg,'orders',btn if pg.locator(btn).count() else None,'5. Running low? One tap makes the supplier order',3.4)
json.dump(shots,open('/home/claude/tutorial/shots.json','w'),indent=1);print(len(shots),'shots')
