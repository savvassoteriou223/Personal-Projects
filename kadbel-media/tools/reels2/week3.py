"""Week 3 Reels (21 to 27 Dec 2026). Run: REELS_OUT=<repo>/kadbel-media/week3 python3 week3.py [name ...]
Tue is German, Thu is Spanish (text-only: no German or Spanish app screens in shots/ yet).
Sat uses the warehouse screens from ../../app-screens (warehouse sample data only)."""
import sys
from PIL import Image, ImageDraw
import render
from render import slide_text, phone_scene, kenburns, end, F, BLACK, BOLD, HAND, WH, OR, GR

# extra screens: cafe waste and warehouse (taps measured on the 1080x1919 images)
render.SH.update({
    'cafe-waste': {'file': render.os.path.join(render.HERE, '..', '..', 'app-screens', 'cafe-waste.png'), 'tap': None},
    'wh-home': {'file': render.os.path.join(render.HERE, '..', '..', 'app-screens', 'warehouse-home.png'), 'tap': [795, 435]},
    'wh-pick': {'file': render.os.path.join(render.HERE, '..', '..', 'app-screens', 'warehouse-pick-list.png'), 'tap': [780, 1581]},
    'wh-bin': {'file': render.os.path.join(render.HERE, '..', '..', 'app-screens', 'warehouse-count-by-bin.png'), 'tap': [753, 219]},
})

HEADING = {'value': 'Stock count'}
def paper(lines):
    """same paper as render.paper, with a heading in the Reel's language"""
    pw, ph = 860, 1100; im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, pw - 1, ph - 1], 18, fill=(250, 246, 232, 255))
    for y in range(280, ph - 40, 92): d.line([(40, y), (pw - 40, y)], fill=(170, 200, 230, 255), width=3)
    d.line([(110, 0), (110, ph)], fill=(230, 150, 150, 255), width=3)
    d.text((140, 70), HEADING['value'], font=F(HAND, 76), fill=(30, 40, 90, 255))
    for i, (item, qty, bad) in enumerate(lines):
        y = 280 + i * 92 - 8; d.text((140, y), item, font=F(HAND, 64), fill=(30, 40, 90, 255), anchor='ls'); d.text((pw - 70, y), qty, font=F(HAND, 64), fill=(200, 40, 40, 255) if bad else (30, 40, 90, 255), anchor='rs')
    return im.rotate(-2.5, resample=Image.BICUBIC, expand=True)
render.paper = paper

M = 'music/'
render.REELS = {
 '1-mon-fact': ([
   slide_text([('27%', F(BLACK, 300), OR), ('of retail stock loss is process errors, not theft.', F(BLACK, 72), WH),
               ('Source: NRF National Retail Security Survey', F(BOLD, 42), GR)], 3.8, label='FACT'),
   kenburns('cafe-count-typed', 'Count it. Catch the gap.', 3.0),
   end()], M + 'lofi-s3.wav'),
 '2-tue-tip': ([
   slide_text([('Zählen Sie immer zur gleichen Zeit.', F(BLACK, 92), WH)], 2.2, label='LAGER-TIPP'),
   slide_text([('1', F(BLACK, 150), OR), ('Ein fester Tag pro Woche, zum Beispiel Montag früh.', F(BLACK, 76), WH)], 2.4),
   slide_text([('2', F(BLACK, 150), OR), ('Zählen Sie vor der Lieferung, nicht danach.', F(BLACK, 80), WH)], 2.3),
   slide_text([('3', F(BLACK, 150), OR), ('Jedes Mal dieselbe Reihenfolge, Regal für Regal.', F(BLACK, 76), WH)], 2.4),
   end()], M + 'funk-s3.wav'),
 '3-wed-feature': ([
   phone_scene('cafe-tocount', 'Count day? Start here.', 2.8, tap_at=1.8),
   phone_scene('cafe-count-typed', 'Type what is on the shelf. Post it.', 3.2, tap_at=2.2),
   phone_scene('cafe-reports', 'See what went missing, in euros.', 3.0),
   end()], M + 'trap-s3.wav'),
 '4-thu-mistake': ([
   ('paper', {'title': ('Antes:', 'pedir de memoria.'),
              'lines': [('Leche', '¿20 L?', True), ('Café', 'como siempre', True), ('Azúcar', '¿?', True), ('Vasos', '2 cajas', False)]}),
   slide_text([('Después:', F(BLACK, 96), OR), ('pide según tu stock real.', F(BLACK, 88), WH)], 2.6),
   slide_text([('Importa tu lista de Excel.', F(BLACK, 80), WH), ('Cuenta en el móvil.', F(BLACK, 80), OR), ('Listo en minutos.', F(BOLD, 56), GR)], 2.8),
   end()], M + 'house-s3.wav'),
 '5-fri-offer': ([
   slide_text([('€19', F(BLACK, 300), OR), ('a month for early customers', F(BLACK, 72), WH), ('Try it free for 30 days first.', F(BOLD, 54), GR)], 3.2, label='OFFER'),
   kenburns('cafe-receive', 'Receive in seconds', 1.9),
   kenburns('cafe-waste', 'Record waste', 1.9),
   kenburns('cafe-reports', 'Stock value reports', 2.2),
   end()], M + 'afro-s3.wav'),
 '6-sat-warehouses': ([
   slide_text([('For warehouses.', F(BLACK, 104), WH), ('Bins. Pick lists. Counts.', F(BLACK, 66), OR)], 1.8),
   phone_scene('wh-home', 'Goods out? Get a pick list.', 2.8, tap_at=1.8),
   phone_scene('wh-pick', 'Sorted by bin. One walk per aisle.', 2.8, tap_at=1.8),
   phone_scene('wh-bin', 'Count one bin at a time.', 2.6, tap_at=1.6),
   end(2.4)], M + 'disco-s3.wav'),
 '7-sun-question': ([
   ('question', {'lines': ('How long', 'does your', 'stock count', 'take?'), 'orange': 3}),
   slide_text([('Tell us in the comments.', F(BLACK, 80), WH), ('Minutes or hours? We read every answer.', F(BOLD, 50), GR)], 2.6),
   end(2.4)], M + 'synthwave-s3.wav'),
}

if __name__ == '__main__':
    for n in (sys.argv[1:] or render.REELS):
        HEADING['value'] = 'Pedido del jueves' if n == '4-thu-mistake' else 'Stock count'
        render.render(n)
