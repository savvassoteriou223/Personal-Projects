"""Kadbel Reels, 1080x1920 at 30 fps: one brand, a different format per weekday.
python3 render.py [name ...]   writes ../../weekN/<name>-v2.mp4 (folder from REELS_OUT, default ../../week2).
Formats: slide_text (text cards), phone_scene (app screen in a phone with caption and tap ring), kenburns (full-screen
screen with a slow zoom and an orange label), paper_scene (hand-written count), question_scene, end() (shared end card).
App screens (new black and orange look) are in shots/ with tap points in shots.json; capture.py remakes them from a
local Kadbel. Scenes ('paper', {lines, title}) and ('question', {lines, orange}) take options.
To make another week: in weekN.py do `import render; render.REELS = {...}; [render.render(n) for n in render.REELS]`.
Each Reel has its own track from ../reel/music; never the same track twice in a week."""
import json, subprocess, os, sys, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); KIT = os.path.join(HERE, '..', 'reel')
OUT = os.environ.get('REELS_OUT', os.path.join(HERE, '..', '..', 'week2'))
W, H, FPS = 1080, 1920, 30
BG = (11, 11, 11); OR = (249, 115, 22); WH = (255, 255, 255); GR = (163, 163, 163)
BLACK = f'{KIT}/Inter-Black.otf'; BOLD = f'{KIT}/Inter-Bold.otf'; HAND = f'{HERE}/Caveat-700.ttf'
SH = {k: {**v, 'file': os.path.join(HERE, v['file'])} for k, v in json.load(open(f'{HERE}/shots.json')).items()}
F = lambda p, s: ImageFont.truetype(p, s)
ease = lambda x: 1 - (1 - min(max(x, 0), 1)) ** 3

def wrap(text, f, width):
    d = ImageDraw.Draw(Image.new('RGB', (1, 1))); out, cur = [], ''
    for w in text.split():
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: out.append(cur); cur = w
    return out + [cur]

def text_layer(lines, width=W, align='mm', gap=1.18):
    """lines: [(text, font, colour)] -> RGBA image, centred"""
    rows = [(l, f, c) for t, f, c in lines for l in wrap(t, f, width - 140)]
    hs = [int(f.size * gap) for _, f, _ in rows]; im = Image.new('RGBA', (width, sum(hs) + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im); y = 0
    for (l, f, c), h in zip(rows, hs):
        x = width // 2 if align == 'mm' else 90
        d.text((x, y), l, font=f, fill=c, anchor='mt' if align == 'mm' else 'lt'); y += h
    return im

def paste(base, layer, x, y, a=1.0):
    """alpha-blend an RGBA PIL layer onto a uint8 frame at (x, y) with opacity a"""
    if a <= 0: return base
    L = np.asarray(layer); h, w = L.shape[:2]; x0, y0 = max(x, 0), max(y, 0); x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0: return base
    src = L[y0 - y:y1 - y, x0 - x:x1 - x]; al = src[..., 3:4].astype(np.float32) / 255 * a
    roi = base[y0:y1, x0:x1].astype(np.float32); base[y0:y1, x0:x1] = (roi * (1 - al) + src[..., :3] * al).astype(np.uint8); return base

def blank(): return np.full((H, W, 3), BG, np.uint8)
LOGO = Image.open(f'{KIT}/logo.png').convert('RGBA').resize((150, 150))

# ---------- shared pieces ----------
def phone_card(shot, caption):
    c = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(c); f = F(BLACK, 66)
    for i, l in enumerate(wrap(caption, f, W - 160)[:2]): d.text((W // 2, 120 + i * 80), l, font=f, fill=WH, anchor='mt')
    pw = 860; ph = int(1920 * pw / 1080); x = (W - pw) // 2; y = 330
    im = Image.open(SH[shot]['file']).convert('RGB').resize((pw, ph), Image.LANCZOS)
    m = Image.new('L', (pw, ph), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, pw - 1, ph - 1], 34, fill=255)
    d.rounded_rectangle([x - 3, y - 3, x + pw + 2, y + ph + 2], 36, fill=(52, 52, 52)); c.paste(im, (x, y), m)
    return np.array(c), (x, y, pw / 1080)

def ring(img, shot, geo, t):
    tap = SH[shot]['tap']
    if not tap or t < 0: return img
    x0, y0, s = geo; x, y = int(x0 + tap[0] * s), int(y0 + tap[1] * s); o = img.copy()
    cv2.circle(o, (x, y), int(26 + 34 * min(t, 1)), OR, 7, cv2.LINE_AA); a = 0.9 * (1 - min(t, 1)) + 0.1
    return cv2.addWeighted(o, a, img, 1 - a, 0)

def end_card():
    c = blank(); paste(c, LOGO, (W - 150) // 2, 560)
    paste(c, text_layer([('Free for 30 days', F(BLACK, 84), WH), ('Message us STOCK', F(BLACK, 64), OR), ('@get.kadbel', F(BOLD, 44), GR)]), 0, 780)
    return c
END = end_card()

def phone_scene(shot, caption, dur, tap_at=None):
    card, geo = phone_card(shot, caption)
    def fr(t):
        return ring(card, shot, geo, (t - tap_at) / 0.9) if tap_at is not None and t >= tap_at else card
    return dur, fr

def still(img, dur): return dur, lambda t: img
def end(dur=2.6): return still(END, dur)

def slide_text(lines, dur, y=None, label=None):
    L = text_layer(lines); yy = y if y is not None else (H - L.size[1]) // 2
    Lb = text_layer([(label, F(BLACK, 40), OR)]) if label else None
    def fr(t):
        c = blank(); k = ease(t / 0.45)
        if Lb: paste(c, Lb, 0, yy - 110, k)
        return paste(c, L, 0, int(yy + 60 * (1 - k)), k)
    return dur, fr

def kenburns(shot, chip, dur):
    im = cv2.imread(SH[shot]['file'])[:, :, ::-1].copy(); chipL = text_layer([(chip, F(BLACK, 58), WH)])
    pill = Image.new('RGBA', (chipL.size[0], chipL.size[1] + 40), (0, 0, 0, 0)); ImageDraw.Draw(pill).rounded_rectangle([170, 0, chipL.size[0] - 170, chipL.size[1] + 30], 24, fill=OR + (255,))
    pill.alpha_composite(chipL, (0, 22))
    def fr(t):
        s = 1.0 + 0.06 * (t / dur); M = cv2.getRotationMatrix2D((W / 2, H * 0.35), 0, s)
        c = cv2.warpAffine(im, M, (W, H), borderMode=cv2.BORDER_REPLICATE)
        return paste(c, pill, 0, H - 380, ease(t / 0.35))
    return dur, fr

def paper(lines):
    """a hand-written stock count on lined paper"""
    pw, ph = 860, 1100; im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, pw - 1, ph - 1], 18, fill=(250, 246, 232, 255))
    for y in range(280, ph - 40, 92): d.line([(40, y), (pw - 40, y)], fill=(170, 200, 230, 255), width=3)
    d.line([(110, 0), (110, ph)], fill=(230, 150, 150, 255), width=3)
    d.text((140, 70), 'Stock count 14/12', font=F(HAND, 76), fill=(30, 40, 90, 255))
    for i, (item, qty, bad) in enumerate(lines):
        y = 280 + i * 92 - 8; d.text((140, y), item, font=F(HAND, 64), fill=(30, 40, 90, 255), anchor='ls'); d.text((pw - 70, y), qty, font=F(HAND, 64), fill=(200, 40, 40, 255) if bad else (30, 40, 90, 255), anchor='rs')
    return im.rotate(-2.5, resample=Image.BICUBIC, expand=True)

# ---------- the six Reels ----------
REELS = {
 '2-tue-tip': ([
   slide_text([('Oldest stock out first.', F(BLACK, 96), WH)], 2.3, label='STOCK TIP'),
   slide_text([('1', F(BLACK, 150), OR), ('Put a date on every delivery.', F(BLACK, 88), WH)], 2.4),
   slide_text([('2', F(BLACK, 150), OR), ('Use the oldest batch first.', F(BLACK, 88), WH)], 2.4),
   slide_text([('3', F(BLACK, 150), OR), ("Check what's close to its date before you order more.", F(BLACK, 80), WH)], 2.8),
   end()], 'music/lofi.wav'),
 '3-wed-feature': ([
   phone_scene('cafe-home', 'Boxes just arrived?', 2.8, tap_at=1.8),
   phone_scene('cafe-receive', 'Pick the item. Type how much.', 3.2, tap_at=2.2),
   phone_scene('cafe-received', 'Saved, with the date and amount.', 2.8),
   end()], 'music/funk.wav'),
 '4-thu-mistake': ([
   ('paper',),
   phone_scene('cafe-tocount', 'After: Kadbel lists what nobody counted.', 3.6, tap_at=2.5),
   phone_scene('cafe-count', 'Nothing gets skipped.', 2.6),
   end()], 'music/trap.wav'),
 '5-fri-offer': ([
   slide_text([('€19', F(BLACK, 300), OR), ('a month', F(BLACK, 80), WH), ('Every feature. Free for 30 days.', F(BOLD, 54), GR)], 3.2, label='LAUNCH OFFER'),
   kenburns('cafe-home', 'Log deliveries', 1.9),
   kenburns('cafe-count-typed', 'Count on your phone', 1.9),
   kenburns('cafe-reports', 'See losses in euros', 2.2),
   end()], 'music/house.wav'),
 '6-sat-bakeries': ([
   slide_text([('For bakeries.', F(BLACK, 110), WH), ('Flour. Butter. Eggs.', F(BLACK, 70), OR)], 2.2),
   phone_scene('bakery-low', 'Running low? Kadbel sees it.', 3.2, tap_at=2.2),
   phone_scene('bakery-orders', 'The order is ready to send.', 2.8),
   end()], 'music/afro.wav'),
 '7-sun-question': ([
   ('question',),
   slide_text([('Tell us in the comments.', F(BLACK, 80), WH), ('We read every answer.', F(BOLD, 52), GR)], 2.4),
   end(2.4)], 'music/disco.wav'),
}

def paper_scene(dur=3.8, lines=None, title=('Before:', 'the shelf nobody counts.')):
    """lines: [(item, quantity, wrong?)] written on the paper; wrong ones are red"""
    P = paper(lines or [('Coffee beans', '8.6 kg', False), ('Croissants', '44', False), ('Milk', '?', True), ('Sugar', "didn't check", True), ('Cups', '?', True)])
    lab = text_layer([(title[0], F(BLACK, 66), WH), (title[1], F(BLACK, 66), OR)])
    def fr(t):
        c = blank(); paste(c, lab, 0, 110, ease(t / 0.4)); k = ease((t - 0.2) / 0.5)
        return paste(c, P, (W - P.size[0]) // 2, int(380 + 80 * (1 - k)), k)
    return dur, fr

def question_scene(dur=4.0, lines=('What runs', 'out first', 'in your business?'), orange=1):
    """lines appear one by one; lines[orange] is orange"""
    f = F(BLACK, 118); layers = [text_layer([(w, f, OR if i == orange else WH)]) for i, w in enumerate(lines)]
    def fr(t):
        c = blank(); y = 620
        for i, L in enumerate(layers):
            k = ease((t - 0.55 * i) / 0.35); paste(c, L, 0, int(y + 30 * (1 - k)), k); y += L.size[1] + 10
        return c
    return dur, fr

def render(name):
    scenes, track = REELS[name]; scenes = [s if not (isinstance(s, tuple) and isinstance(s[0], str)) else (paper_scene if s[0] == 'paper' else question_scene)(**(s[1] if len(s) > 1 else {})) for s in scenes]
    total = sum(d for d, _ in scenes); FADE = 0.25
    os.makedirs(OUT, exist_ok=True); tmp = f'{OUT}/{name}.part.mp4'; silent = f'{OUT}/{name}-silent.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    prev = None
    for k, (d, fn) in enumerate(scenes):
        n = int(round(d * FPS))
        for i in range(n):
            t = i / FPS; img = fn(t)
            if prev is not None and t < FADE: img = cv2.addWeighted(img, t / FADE, prev, 1 - t / FADE, 0)
            p.stdin.write(np.ascontiguousarray(img).tobytes())
        prev = fn((n - 1) / FPS)
    p.stdin.close()
    if p.wait(): raise SystemExit('encode failed ' + name)
    os.replace(tmp, silent)
    out = f'{OUT}/{name}-v2.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', silent, '-i', os.path.join(KIT, track), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', f'apad,atrim=0:{total:.2f},afade=out:st={total - 1:.2f}:d=1', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-t', f'{total:.2f}', out], check=True)
    os.remove(silent); print(name, round(total, 1), 's ->', out)

if __name__ == '__main__':
    for n in (sys.argv[1:] or REELS): render(n)
