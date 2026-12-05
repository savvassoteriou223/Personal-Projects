import asyncio, html, base64
B=lambda p,m:'data:'+m+';base64,'+base64.b64encode(open(p,'rb').read()).decode()
from playwright.async_api import async_playwright
import os,sys,json
HERE=os.path.dirname(os.path.abspath(__file__))
FD=os.path.join(HERE,'fonts')+'/'
os.chdir(HERE)
# usage: python3 make.py posts.json OUTDIR
# posts.json: [[name, tag, headline_html, subline, screenshot_or_null], ...]  (headline may use <b>..</b> for orange words)
posts=json.load(open(sys.argv[1]));OUT=sys.argv[2];os.makedirs(OUT,exist_ok=True)
css=f"""@font-face{{font-family:I;src:url({B(FD+'inter-latin-400-normal.woff2','font/woff2')})}}@font-face{{font-family:I;font-weight:600;src:url({B(FD+'inter-latin-600-normal.woff2','font/woff2')})}}@font-face{{font-family:I;font-weight:700;src:url({B(FD+'inter-latin-700-normal.woff2','font/woff2')})}}
*{{margin:0;box-sizing:border-box}}body{{width:1080px;height:1350px;background:#0A0A0A;color:#fff;font-family:I,sans-serif;padding:96px 88px;display:flex;flex-direction:column}}.mid{{flex:1;display:flex;flex-direction:column;justify-content:center}}
.tag{{color:#F97316;font-weight:700;font-size:30px;letter-spacing:4px}}h1{{font-size:118px;line-height:1.08;font-weight:700;letter-spacing:-2px;margin-top:40px}}h1 b{{color:#F97316}}
p{{font-size:42px;line-height:1.4;color:#c9c9c4;margin-top:40px}}.shot{{margin:56px auto 0;border-radius:24px;width:60%;display:block;border:2px solid #2a2a28}}
.grow{{flex:1}}.foot{{display:flex;align-items:center;justify-content:space-between;border-top:2px solid #2a2a28;padding-top:36px}}
.brand{{display:flex;align-items:center;gap:20px;font-size:44px;font-weight:700;color:#F97316}}.brand img{{width:72px;height:72px;border-radius:16px}}.cta{{font-size:30px;color:#c9c9c4}}"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch();pg=await b.new_page(viewport={'width':1080,'height':1350})
    for name,tag,head,sub,img in posts:
      h1size='' if len(head)<60 else ' style="font-size:100px"'
      shot=f'<img class="shot" src="{B(img,'image/png')}">' if img else ''
      doc=f'<html><head><style>{css}</style></head><body><div class="mid"><div class="tag">{tag}</div><h1{h1size}>{head}</h1><p>{html.escape(sub)}</p>{shot}</div><div class="foot"><div class="brand"><img src="{B('logo.png','image/png')}">Kadbel</div><div class="cta">Free for 30 days · DM us</div></div></body></html>'
      await pg.set_content(doc);await pg.wait_for_timeout(300);await pg.screenshot(path=f'{OUT}/{name}.png')
    await b.close()
asyncio.run(main())
