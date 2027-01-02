"""Week 5 Reels (4 to 10 Jan 2027), English only. Run: REELS_OUT=<repo>/kadbel-media/week5 python3 week5.py [name ...]
Music: new seed-5 tracks (../reel/make_music.py STYLE music/STYLE-s5.wav 5), styles shifted one day from week 4.
Phone-screen and paper Reels start with a short text card so the grid cover (middle 1080x1440) shows the headline."""
import sys
import render
from render import slide_text, phone_scene, kenburns, end, F, BLACK, BOLD, WH, OR, GR

AS = render.os.path.join(render.HERE, '..', '..', 'app-screens')
render.SH.update({
    'cafe-waste': {'file': f'{AS}/cafe-waste.png', 'tap': [879, 1738]},              # Save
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
 '1-mon-problem': ([
   slide_text([('Out of flour.', F(BLACK, 130), OR), ('Saturday, 7 in the morning.', F(BLACK, 76), WH), ('Nobody saw it coming.', F(BOLD, 58), GR)], 4.0),
   kenburns('bakery-low', 'See what runs low', 3.2),
   end()], M + 'trap-s5.wav'),
 '2-tue-tip': ([
   slide_text([('When should you reorder?', F(BLACK, 96), WH)], 2.1, label='STOCK TIP'),
   slide_text([('1', F(BLACK, 150), OR), ('Know how much you use in a week.', F(BLACK, 84), WH)], 2.2),
   slide_text([('2', F(BLACK, 150), OR), ('Add the days a delivery takes.', F(BLACK, 86), WH)], 2.1),
   slide_text([('3', F(BLACK, 150), OR), ('That is your reorder level. Order when you hit it.', F(BLACK, 80), WH)], 2.5),
   end(2.3)], M + 'house-s5.wav'),
 '3-wed-feature': ([
   slide_text([('Delivery in?', F(BLACK, 130), OR), ('Log it on your phone.', F(BLACK, 84), WH)], 2.0, label='RECEIVE STOCK'),
   phone_scene('cafe-home', 'Tap Receive.', 2.4, tap_at=1.4),
   phone_scene('cafe-receive', 'Item, amount, storage area.', 3.0, tap_at=2.0),
   phone_scene('cafe-received', 'Stock goes up straight away.', 2.4),
   end()], M + 'afro-s5.wav'),
 '4-thu-mistake': ([
   slide_text([('Counting by eye.', F(BLACK, 120), WH), ('"About half a bag."', F(BLACK, 80), OR)], 2.0, label='COMMON MISTAKE'),
   ('paper', {'dur': 3.0, 'title': ('Before:', 'guessing the amounts.'),
              'lines': [('Coffee beans', 'half a bag?', True), ('Milk', 'a few', True), ('Croissants', '40ish', True), ('Sugar', '4 kg', False)]}),
   phone_scene('cafe-count-typed', 'After: type exact totals. Post the count.', 3.0, tap_at=2.0),
   phone_scene('cafe-reports', 'Missing stock, shown in euros.', 2.4),
   end(2.4)], M + 'disco-s5.wav'),
 '5-fri-offer': ([
   slide_text([('€19', F(BLACK, 300), OR), ('a month for early customers', F(BLACK, 72), WH), ('Try every feature free for 30 days.', F(BOLD, 52), GR)], 3.2, label='EARLY CUSTOMERS'),
   kenburns('cafe-receive', 'Log deliveries', 1.9),
   kenburns('cafe-waste', 'Record waste', 1.9),
   kenburns('cafe-reports', 'Spot missing stock', 2.2),
   end()], M + 'synthwave-s5.wav'),
 '6-sat-bakeries': ([
   slide_text([('For bakeries.', F(BLACK, 110), WH), ('Before the ovens go on.', F(BLACK, 68), OR)], 1.8),
   phone_scene('bakery-home', 'Your stock on one screen.', 2.2),
   phone_scene('bakery-low', 'Flour low? Create orders.', 2.6, tap_at=1.6),
   phone_scene('bakery-order-dialog', 'Tap Create. Drafts made.', 2.5, tap_at=1.5),
   phone_scene('bakery-orders', 'Check the order. Send it.', 2.2),
   end(2.4)], M + 'lofi-s5.wav'),
 '7-sun-question': ([
   ('question', {'lines': ('What do you', 'still count', 'on paper?'), 'orange': 1}),
   slide_text([('Tell us in the comments.', F(BLACK, 80), WH), ('Every answer helps us.', F(BOLD, 52), GR)], 2.4),
   end(2.4)], M + 'funk-s5.wav'),
}

if __name__ == '__main__':
    for n in (sys.argv[1:] or render.REELS): render.render(n)
