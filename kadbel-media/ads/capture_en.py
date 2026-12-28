import json,subprocess,os
from playwright.sync_api import sync_playwright
S=1080/390;OUT='/home/claude/ad1/shots-en';shots={}
CLEAN="for(const e of document.querySelectorAll('main *'))if(e.children.length<3&&/^(Backups are only|Τα αντίγραφα)/.test(e.textContent.trim()))e.closest('div,p').remove();var t=document.getElementById('toast');if(t)t.textContent=''"
srv=subprocess.Popen(['node','src/server.js'],cwd='/home/claude/app',env={**os.environ,'DATA_DIR':'/tmp/adsd-en','PORT':'4996'},stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True);srv.stdout.readline()
def shot(pg,n,tap=None):
    pg.mouse.move(2,2);pg.wait_for_timeout(500);pg.evaluate(CLEAN);f=f'{OUT}/{n}.jpg';pg.screenshot(path=f,type='jpeg',quality=93);t=None
    if tap:b=pg.locator(tap).first.bounding_box();t=[(b['x']+b['width']/2)*S,(b['y']+b['height']/2)*S]
    shots[n]={'file':f,'tap':t}
try:
  with sync_playwright() as p:
    b=p.chromium.launch();pg=b.new_context(viewport={'width':390,'height':693},device_scale_factor=S,locale='en-GB').new_page()
    pg.goto('http://127.0.0.1:4996/?lang=en');pg.fill('#auth [name=name]','Maria');pg.fill('#auth [name=password]','secret123');pg.fill('#auth [name=again]','secret123');pg.check('#auth [name=agree]');pg.click('[data-auth]')
    pg.wait_for_selector('dialog .code');pg.click('dialog [data-x]');pg.wait_for_selector('#setup');pg.fill('#setup [name=name]','Corner Cafe');pg.select_option('#setup [name=type]','cafe');pg.check('#setup [name=sample]');pg.click('#setup [data-submit]');pg.wait_for_selector('.stats');pg.wait_for_timeout(700)
    shot(pg,'home');pg.evaluate("location.hash='count'");pg.wait_for_timeout(500);ins=pg.locator('#countTable input');print(ins.count(),pg.eval_on_selector_all('#countTable tbody tr','r=>r.map(x=>x.innerText.replace(/\\n/g," / "))'))
    for i,v in enumerate(['5.2','52','21','3.4']):ins.nth(i).fill(v)
    shot(pg,'count','#countForm button.pri, main button.pri')
    pg.locator('main button.pri').first.click();pg.wait_for_timeout(700)
    if pg.locator('dialog[open] [data-go]').count():pg.click('dialog[open] [data-go]');pg.wait_for_timeout(700)
    pg.evaluate("location.hash='reports'");pg.wait_for_timeout(800);shot(pg,'reports');pg.locator('h2:has-text("Should be left")').first.evaluate("e=>e.scrollIntoView({block:'start'})");pg.mouse.wheel(0,-26);pg.wait_for_timeout(400);shot(pg,'gap');pg.screenshot(path=OUT+'/reports-full.png',full_page=True)
finally:srv.kill()
json.dump(shots,open('shots-en.json','w'),indent=1,ensure_ascii=False)
