"""Phone-size app screenshots (1080x1920) for Reels and posts.
Needs two Kadbel servers running: warehouse on 4981, cafe on 4982 (empty data folders). Usage: python3 app_screens.py <out dir>"""
import sys
from playwright.sync_api import sync_playwright
OUT=sys.argv[1]
HIDE="for(const e of document.querySelectorAll('main .banner,main .warn,main [role=status]'))if(/Backups are only/.test(e.textContent))e.remove();for(const e of document.querySelectorAll('main *'))if(e.children.length<3&&/^Backups are only/.test(e.textContent.trim()))e.closest('div,p').remove()"
def owner(pg,url,typ,name,expires=None):
    pg.goto(url);pg.fill('#auth [name=name]','Owner');pg.fill('#auth [name=password]','secret123');pg.fill('#auth [name=again]','secret123');pg.check('#auth [name=agree]');pg.click('[data-auth]')
    pg.wait_for_selector('dialog .code');pg.click('dialog [data-x]');pg.wait_for_selector('#setup');pg.fill('#setup [name=name]',name);pg.select_option('#setup [name=type]',typ)
    if expires is not None: pg.select_option('#setup [name=expires]','1' if expires else '')
    pg.check('#setup [name=sample]');pg.click('#setup [data-submit]');pg.wait_for_selector('.stats');pg.wait_for_timeout(500)
def shot(pg,name):pg.evaluate(HIDE);pg.wait_for_timeout(100);pg.screenshot(path=f'{OUT}/{name}.png')
with sync_playwright() as p:
    b=p.chromium.launch();ctx=lambda:b.new_context(viewport={'width':390,'height':693},device_scale_factor=1080/390)
    pg=ctx().new_page();owner(pg,'http://127.0.0.1:4981/','warehouse','Limassol Logistics',True);ev=pg.evaluate
    it=ev("list('items').find(i=>i.name==='Packing tape').id");b1,b2=ev("['B-1-1','A-1-1'].map(c=>list('locations').find(l=>l.code===c).id)")
    ev(f"""addMoves([{{id:'late',ts:Date.now(),type:'receive',itemId:'{it}',qty:40,to:'{b2}',cost:1.2,expiry:'2027-06-01',user:'Owner'}},{{id:'soon',ts:Date.now()+1,type:'receive',itemId:'{it}',qty:24,to:'{b1}',cost:1.2,expiry:'2027-01-10',user:'Owner'}}]).then(render)""");pg.wait_for_timeout(400)
    shot(pg,'warehouse-home')
    pg.click('main [data-act=picklist]');pg.fill('dialog [name=ref]','SO-1042');pg.select_option('dialog [data-k=itemId]',it);pg.fill('dialog [data-k=qty]','30');pg.click('dialog [data-go]');pg.wait_for_selector('dialog h2:has-text("Pick list")');pg.wait_for_timeout(300)
    shot(pg,'warehouse-pick-list');pg.click('dialog [data-x]')
    ev("location.hash='count'");pg.wait_for_timeout(300);pg.select_option('#countLoc',b2);pg.wait_for_timeout(300);shot(pg,'warehouse-count-by-bin')
    ev("location.hash='settings'");pg.wait_for_timeout(300);pg.locator('#biz').scroll_into_view_if_needed();shot(pg,'settings-business-type')
    pg=ctx().new_page();owner(pg,'http://127.0.0.1:4982/','cafe','Ermou Café');shot(pg,'cafe-home')
    pg.click('main [data-act=waste]');pg.wait_for_timeout(300);shot(pg,'cafe-waste')
