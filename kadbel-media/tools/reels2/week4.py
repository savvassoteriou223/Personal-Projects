"""Week 4 Reels (28 Dec 2026 to 3 Jan 2027), English only. Run: REELS_OUT=<repo>/kadbel-media/week4 python3 week4.py [name ...]
Music: new seed-4 tracks (../reel/make_music.py STYLE music/STYLE-s4.wav 4), styles shifted one day from week 3."""
import sys
import render
from render import slide_text, phone_scene, kenburns, end, F, BLACK, BOLD, WH, OR, GR

AS = render.os.path.join(render.HERE, '..', '..', 'app-screens')
render.SH.update({
    'cafe-waste': {'file': f'{AS}/cafe-waste.png', 'tap': [879, 1738]},            # Save
    'cafe-home-waste': {'file': render.SH['cafe-home']['file'], 'tap': [282, 680]},  # Waste tile
})

# paper heading without a date (render.paper writes 'Stock count 14/12')
from PIL import Image, ImageDraw
from render import HAND
def paper(lines):
    pw, ph = 860, 1100; im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, pw - 1, ph - 1], 18, fill=(250, 246, 232, 255))
    for y in range(280, ph - 40, 92): d.line([(40, y), (pw - 40, y)], fill=(170, 200, 230, 255), width=3)
    d.line([(110, 0), (110, ph)], fill=(230, 150, 150, 255), width=3)
    d.text((140, 70), 'Stock count', font=F(HAND, 76), fill=(30, 40, 90, 255))
    for i, (item, qty, bad) in enumerate(lines):
        y = 280 + i * 92 - 8; d.text((140, y), item, font=F(HAND, 64), fill=(30, 40, 90, 255), anchor='ls'); d.text((pw - 70, y), qty, font=F(HAND, 64), fill=(200, 40, 40, 255) if bad else (30, 40, 90, 255), anchor='rs')
    return im.rotate(-2.5, resample=Image.BICUBIC, expand=True)
render.paper = paper

M = 'music/'
render.REELS = {
 '1-mon-fact': ([
   # 28 Dec 2026: no other company or organisation is named in posts any more, so no quoted statistics
   slide_text([('Food you paid for.', F(BLACK, 100), WH), ('In the bin.', F(BLACK, 130), OR), ('Do you know how much?', F(BOLD, 60), GR)], 4.0),
   kenburns('cafe-waste', 'Log every loss.', 3.0),
   end()], M + 'funk-s4.wav'),
 '2-tue-tip': ([
   slide_text([('Count at the same time every week.', F(BLACK, 92), WH)], 2.1, label='STOCK TIP'),
   slide_text([('1', F(BLACK, 150), OR), ('Pick one fixed slot, like Monday at 8.', F(BLACK, 84), WH)], 2.2),
   slide_text([('2', F(BLACK, 150), OR), ('Count before deliveries arrive.', F(BLACK, 88), WH)], 2.1),
   slide_text([('3', F(BLACK, 150), OR), ('Same route every time, shelf by shelf.', F(BLACK, 84), WH)], 2.2),
   slide_text([('Now your weeks compare.', F(BLACK, 88), OR)], 1.6),
   end(2.3)], M + 'trap-s4.wav'),
 '3-wed-feature': ([
   phone_scene('bakery-low', 'Running low? Tap Create orders.', 3.0, tap_at=2.0),
   phone_scene('bakery-order-dialog', 'One draft order per supplier.', 2.8, tap_at=1.8),
   phone_scene('bakery-orders', 'Check it. Then send it.', 2.8),
   end()], M + 'house-s4.wav'),
 '4-thu-mistake': ([
   ('paper', {'title': ('Before:', 'only one person knows the stock.'),
              'lines': [('Milk', 'ask Nikos', True), ('Coffee beans', '?', True), ('Cups', 'he knows', True), ('Sugar', '4 kg', False)]}),
   phone_scene('cafe-tocount', 'After: the list shows what to count.', 2.9, tap_at=1.9),
   phone_scene('cafe-count-typed', 'Anyone on the team can count. Post it.', 3.1, tap_at=2.1),
   end()], M + 'afro-s4.wav'),
 '5-fri-offer': ([
   slide_text([('€19', F(BLACK, 300), OR), ('a month for early customers', F(BLACK, 72), WH), ('Free for 30 days before you pay.', F(BOLD, 54), GR)], 3.2, label='OFFER'),
   kenburns('cafe-home', 'Stock at a glance', 1.9),
   kenburns('cafe-count-typed', 'Count on your phone', 1.9),
   kenburns('cafe-reports', 'See your stock value', 2.2),
   end()], M + 'disco-s4.wav'),
 '6-sat-cafes': ([
   slide_text([('For cafes.', F(BLACK, 110), WH), ('Milk. Beans. Cups.', F(BLACK, 70), OR)], 1.8),
   phone_scene('cafe-home-waste', 'Spilt milk? Tap Waste.', 2.8, tap_at=1.8),
   phone_scene('cafe-waste', 'Pick the item, the amount, the reason.', 3.0, tap_at=2.0),
   phone_scene('cafe-reports', 'Waste and stock value, in one report.', 2.5),
   end(2.4)], M + 'synthwave-s4.wav'),
 '7-sun-question': ([
   ('question', {'lines': ('Would you', 'try Kadbel?', 'Why or', 'why not?'), 'orange': 1}),
   slide_text([('Tell us in the comments.', F(BLACK, 80), WH), ('Honest answers help us most.', F(BOLD, 50), GR)], 2.6),
   end(2.4)], M + 'lofi-s4.wav'),
}

if __name__ == '__main__':
    for n in (sys.argv[1:] or render.REELS): render.render(n)
