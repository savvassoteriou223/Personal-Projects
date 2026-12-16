# Builds "Kadbel tutorial.mp4" (1920x1080, 30 fps) from film.json (capture.py) and voice.pcm (Gemini, 24 kHz s16le).
import json, os, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30; W, H = 1920, 1080
SEG = f'{HERE}/segs'; os.makedirs(SEG, exist_ok=True)
ORANGE = (22, 115, 249)  # BGR of #f97316
FONT = '/home/claude/app/src/web/fonts/manrope-latin-800-normal.woff2'
def font(size):
    for f in [FONT, '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default()

# ---------- voice: split the one long take at its 17 longest pauses ----------
RATE = 24000
pcm = np.fromfile(f'{HERE}/voice.pcm', np.int16)
win = RATE // 50; e = np.abs(pcm[:len(pcm) // win * win].reshape(-1, win).astype(np.int32)).mean(1)
runs, s0 = [], None
for i, q in enumerate(e < 300):
    if q and s0 is None: s0 = i
    if not q and s0 is not None: runs.append((s0, i)); s0 = None
mid = lambda r: (r[0] + r[1]) // 2 * win
cuts = [mid(r) for r in runs if r[1] - r[0] >= 100]  # paragraph pauses (2 s or more)
words = [len(t.split()) for t in json.load(open(f'{HERE}/narration.v1.json'))]
while len(cuts) < 17:  # the model ran two paragraphs together: find which piece, split where the words say
    bd = [0] + sorted(cuts) + [len(pcm)]; dur = np.array([(e[x // win:y // win] > 300).sum() for x, y in zip(bd, bd[1:])], float); n = len(dur); rate = dur.sum() / sum(words)
    def err(k):  # piece k holds paragraphs k and k+1
        w = words[:k] + [words[k] + words[k + 1]] + words[k + 2:k + 2 + n - k - 1]
        return sum(((d - x * rate) / (x * rate)) ** 2 for d, x in zip(dur, w))
    k = min(range(n), key=err); a0, a1 = bd[k], bd[k + 1]; want = a0 + (a1 - a0) * words[k] / (words[k] + words[k + 1])
    cand = [r for r in runs if a0 < mid(r) < a1 and r[1] - r[0] >= 15]
    cuts.append(mid(min(cand, key=lambda r: abs(mid(r) - want) / (r[1] - r[0]) ** 0.5)))
bounds = [0] + sorted(cuts) + [len(pcm)]
lines = []
for a, b in zip(bounds, bounds[1:]):
    seg = pcm[a:b]; loud = np.where(np.abs(seg) > 400)[0]
    seg = seg[max(0, loud[0] - RATE // 20):loud[-1] + RATE // 10] if len(loud) else seg
    lines.append(seg)
assert len(lines) == 18, len(lines)
NEW = {10: 'vo-recipes.pcm', 11: 'vo-till.pcm', 18: 'vo-loss.pcm'}
def trim(seg):
    loud = np.where(np.abs(seg) > 400)[0]
    return seg[max(0, loud[0] - RATE // 20):loud[-1] + RATE // 10] if len(loud) else seg
for k in sorted(NEW): lines.insert(k, trim(np.fromfile(f'{HERE}/{NEW[k]}', np.int16)))
assert len(lines) == 21
print('voice lines', [round(len(l) / RATE, 1) for l in lines])

# ---------- drawing helpers ----------
ARROW = np.array([[0, 0], [0, 30], [7, 23], [12, 34], [17, 32], [12, 21], [22, 21]], np.int32)
def cursor(img, x, y):
    p = ARROW + [int(x), int(y)]
    cv2.fillPoly(img, [p], (0, 0, 0), cv2.LINE_AA); cv2.polylines(img, [p], True, (255, 255, 255), 2, cv2.LINE_AA)
def ring(img, x, y, t):
    o = img.copy(); cv2.circle(o, (int(x), int(y)), int(14 + 34 * t), ORANGE, 5, cv2.LINE_AA)
    return cv2.addWeighted(o, 0.9 * (1 - t), img, 1 - 0.9 * (1 - t), 0)
def dot(img, x, y, t):
    o = img.copy(); cv2.circle(o, (int(x), int(y)), int(24 + 20 * t), ORANGE, -1, cv2.LINE_AA)
    return cv2.addWeighted(o, 0.45 * (1 - t), img, 1 - 0.45 * (1 - t), 0)

def rrect(img, x0, y0, x1, y1, r, col, th):
    r = int(max(2, min(r, (x1 - x0) // 2, (y1 - y0) // 2)))
    for p, q in [((x0 + r, y0), (x1 - r, y0)), ((x0 + r, y1), (x1 - r, y1)), ((x0, y0 + r), (x0, y1 - r)), ((x1, y0 + r), (x1, y1 - r))]: cv2.line(img, p, q, col, th, cv2.LINE_AA)
    for c, a in [((x0 + r, y0 + r), 180), ((x1 - r, y0 + r), 270), ((x1 - r, y1 - r), 0), ((x0 + r, y1 - r), 90)]: cv2.ellipse(img, c, (r, r), a, 0, 90, col, th, cv2.LINE_AA)
GLOW = {}
def light(img, box, a, t, phone=False):
    # dims the rest of the screen and puts a soft, slowly breathing orange glow around box
    x, y, w, h = box; x0, y0, x1, y1 = int(max(4, x)), int(max(4, y)), int(min(W - 5, x + w)), int(min(H - 5, y + h))
    o = cv2.convertScaleAbs(img, alpha=1 - 0.42 * a); o[y0:y1, x0:x1] = img[y0:y1, x0:x1]
    if phone:  # dim only the phone screen, keep the title beside it bright
        keep = img.copy(); keep[PY:PY + PH_H, PX:PX + PH_W] = o[PY:PY + PH_H, PX:PX + PH_W]; o = keep
    m = 40; X0, Y0, X1, Y1 = max(0, x0 - m), max(0, y0 - m), min(W, x1 + m), min(H, y1 + m)
    key = (X0, Y0, X1, Y1)
    if key not in GLOW:
        g = np.zeros((Y1 - Y0, X1 - X0, 3), np.uint8); rrect(g, x0 - X0, y0 - Y0, x1 - X0, y1 - Y0, 14, ORANGE, 12)
        GLOW[key] = cv2.GaussianBlur(g, (0, 0), 11)
    pulse = 0.75 + 0.25 * np.cos(t * 2 * np.pi / 1.6)
    roi = o[Y0:Y1, X0:X1]; o[Y0:Y1, X0:X1] = cv2.addWeighted(roi, 1, GLOW[key], 1.6 * a * pulse, 0)
    e = o.copy(); rrect(e, x0, y0, x1, y1, 14, ORANGE, 4)
    return cv2.addWeighted(e, a, o, 1 - a, 0)

BG = np.zeros((H, W, 3), np.uint8); BG[:] = (12, 12, 12)
PH_H = 1000; PH_W = int(390 * PH_H / 844); PX = (W - PH_W) // 2 + 300; PY = (H - PH_H) // 2
def phone_bg():
    im = Image.fromarray(BG[:, :, ::-1].copy()); d = ImageDraw.Draw(im)
    d.rounded_rectangle([PX - 14, PY - 14, PX + PH_W + 14, PY + PH_H + 14], 46, fill=(38, 38, 38))
    d.text((170, 420), 'Stock count', font=font(76), fill=(255, 255, 255))
    d.text((172, 520), 'on your phone, shelf by shelf', font=font(40), fill=(170, 170, 170))
    d.rectangle([172, 600, 262, 608], fill=(249, 115, 22))
    return np.array(im)[:, :, ::-1].copy()
PHONE_BG = phone_bg()
MASK = np.zeros((PH_H, PH_W), np.uint8); cv2.rectangle(MASK, (0, 0), (PH_W, PH_H), 255, -1)
mm = Image.new('L', (PH_W, PH_H), 0); ImageDraw.Draw(mm).rounded_rectangle([0, 0, PH_W - 1, PH_H - 1], 34, fill=255); MASK = np.array(mm)[:, :, None] / 255.0
PK = PH_H / 1688
def place(file, mode):
    im = cv2.imread(file)
    if mode == 'desk': return cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA) if im.shape[:2] != (H, W) else im
    out = PHONE_BG.copy(); sm = cv2.resize(im, (PH_W, PH_H), interpolation=cv2.INTER_AREA)
    roi = out[PY:PY + PH_H, PX:PX + PH_W]; out[PY:PY + PH_H, PX:PX + PH_W] = (sm * MASK + roi * (1 - MASK)).astype(np.uint8)
    return out
def to_screen(pt, mode): return pt if mode == 'desk' else [PX + pt[0] * PK, PY + pt[1] * PK]

def title(big, small, extra=None, base=None):
    im = base.copy() if base is not None else BG.copy()
    if base is not None:
        im = cv2.GaussianBlur(cv2.resize(im, (W // 4, H // 4)), (0, 0), 6); im = cv2.resize(im, (W, H)); im = (im * 0.25).astype(np.uint8)
    p = Image.fromarray(im[:, :, ::-1]); d = ImageDraw.Draw(p)
    def c(t, f, y, col):
        w = d.textlength(t, font=f); d.text(((W - w) / 2, y), t, font=f, fill=col)
    c(big, font(104), 360, (255, 255, 255)); c(small, font(46), 500, (190, 190, 190))
    d.rectangle([W / 2 - 50, 590, W / 2 + 50, 598], fill=(249, 115, 22))
    for k, (t, col) in enumerate(extra or []): c(t, font(52 if k == 0 else 40), 650 + k * 80, col)
    return np.array(p)[:, :, ::-1].copy()

# ---------- frames ----------
STILLS = os.environ.get('STILLS')
def encode(name, frames_iter, n):
    if STILLS:
        for f in range(0, n, int(FPS * 1.5)):
            if int(name) in map(int, STILLS.split(',')): cv2.imwrite(f'/tmp/st/{name}-{f:04d}.jpg', frames_iter(f))
        return None
    tmp = f'{SEG}/{name}.tmp.mp4'
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for i in range(n): pr.stdin.write(frames_iter(i).tobytes())
    pr.stdin.close(); assert pr.wait() == 0; os.replace(tmp, f'{SEG}/{name}.mp4'); return f'{SEG}/{name}.mp4'

film = json.load(open(f'{HERE}/film.json')); LAST = len(film) - 1
_m = [next((e['mode'] for e in L['events'] if e['t'] == 'frame'), None) for L in film]
FADES = {1, LAST} | {i for i in range(2, LAST) if _m[i] and _m[i - 1] and _m[i] != _m[i - 1]}
NARR = json.load(open(f'{HERE}/narration.json'))
first_home = next(e['file'] for l in film if l['line'] == 2 for e in l['events'] if e['t'] == 'frame')
INTRO = title('How Kadbel works', 'Stock control for cafés, bars and restaurants', base=place(first_home, 'desk'))
OUTRO = title('Try it free for 30 days', 'No card needed. We set it up with you.', [('kadbel.com', (249, 115, 22)), ('Instagram @kadbel.app', (170, 170, 170))])

def timeline(events, start_img, start_pos, mode0):
    """turn events into a list of (seconds, draw(t)->img) pieces"""
    pieces = []; img, pos, mode = start_img, start_pos, mode0; pending_click = False; spots = []; shown = 0.0
    now = lambda: sum(d for d, _ in pieces)
    for ev in events:
        if ev['t'] == 'spot':
            b = ev['box']
            if ev['mode'] == 'phone': p = to_screen(b[:2], 'phone'); b = [p[0], p[1], b[2] * PK, b[3] * PK]
            spots.append({'box': b, 'at': ev['at'], 't': shown, 'end': None, 'phone': ev['mode'] == 'phone'}); continue
        if ev['t'] == 'unspot':
            for s in spots:
                if s['end'] is None: s['end'] = now()
            continue
        if ev['t'] == 'move':
            a = list(pos); b = to_screen(ev['to'], mode); d = min(0.7, max(0.3, np.hypot(b[0] - a[0], b[1] - a[1]) / 2400))
            def mv(t, img=img, a=a, b=b, d=d, mode=mode):
                k = min(1, t / d); k = k * k * (3 - 2 * k); x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
                o = img.copy(); (cursor if mode == 'desk' else lambda *_: None)(o, x, y); return o
            pieces.append((d + 0.08, mv)); pos = b
        elif ev['t'] == 'click': pending_click = True
        elif ev['t'] == 'frame':
            new = place(ev['file'], ev['mode'])
            if ev['mode'] != mode: pos = [W * 0.7, H * 0.6]
            mode = ev['mode']; click = pending_click; pending_click = False
            def fr(t, new=new, pos=list(pos), click=click, mode=mode):
                o = new.copy()
                if click and t < 0.4: o = (ring if mode == 'desk' else dot)(o, pos[0], pos[1], t / 0.4)
                if mode == 'desk': cursor(o, *pos)
                return o
            shown = now(); pieces.append((ev['hold'], fr)); img = new
    return pieces, img, pos, mode, spots

segs, audio = [], []; img, pos, mode = INTRO, [W * 0.6, H * 0.6], 'desk'; LEAD = 0.35
for L in film:
    i = L['line']; v = lines[i]; vdur = len(v) / RATE
    spots = []
    if i == LAST: pieces = [(0.1, lambda t: OUTRO)]
    elif i == 0: pieces = [(0.1, lambda t: INTRO)]
    else:
        pieces, nimg, npos, nmode, spots = timeline(L['events'], img, pos, mode)
    total = sum(d for d, _ in pieces); need = LEAD + vdur + (0.9 if i < LAST else 2.0)
    if need > total: pieces[-1] = (pieces[-1][0] + need - total, pieces[-1][1])
    total = sum(d for d, _ in pieces); text = NARR[i]; nw = len(text.split())
    for s in spots:
        s['t0'] = s['t']
        if s['at']:
            k = text.lower().find(s['at'].lower()); assert k >= 0, (i, s['at'])
            s['t'] = max(s['t'], LEAD + vdur * len(text[:k].split()) / nw - 0.2)
    for s in spots:  # hard end: the unspot, or the end of the line
        s['hard'] = total - 0.3 if s['end'] is None else min(s['end'], total - 0.3)
        if s['t'] > s['hard'] - 0.6: s['t'] = s['t0']  # the screen moves on before the voice gets there: follow the screen
    for a, b in zip([None] + spots, spots):  # one at a time, in order
        if a: b['t'] = max(b['t'], a['t'] + 0.6)
    for a, b in zip(spots, spots[1:] + [None]):
        a['end'] = min(a['hard'], b['t'] if b else 1e9)
    print('  spots', i, [(round(s['t'], 1), round(s['end'], 1)) for s in spots])
    n = int(round(sum(d for d, _ in pieces) * FPS)); starts = np.cumsum([0] + [d for d, _ in pieces])
    prev_last = img
    def frame(f, pieces=pieces, starts=starts, i=i, prev=prev_last, spots=spots):
        t = f / FPS; k = min(len(pieces) - 1, int(np.searchsorted(starts, t, 'right') - 1)); o = pieces[k][1](t - starts[k])
        if i in FADES and t < 0.4: o = cv2.addWeighted(o, t / 0.4, prev, 1 - t / 0.4, 0)
        for s in spots:
            if s['t'] <= t < s['end']:
                a = min(1, (t - s['t']) / 0.25, (s['end'] - t) / 0.25)
                o = light(o, s['box'], a * a * (3 - 2 * a), t - s['t'], s['phone']); break
        return o
    segs.append(encode(f'{i:02d}', frame, n))
    if i not in (0, LAST): img, pos, mode = nimg, npos, nmode
    else: img = INTRO if i == 0 else OUTRO
    a = np.zeros(int(round(n / FPS * RATE)), np.int16); o = int(LEAD * RATE); a[o:o + len(v)] = v[:len(a) - o]; audio.append(a)
    print(i, round(n / FPS, 1), 's')

if STILLS: raise SystemExit
with open(f'{SEG}/list.txt', 'w') as f:
    for p in segs: f.write(f"file '{p}'\n")
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{SEG}/list.txt', '-c', 'copy', f'{HERE}/silent.mp4'], check=True)
w = wave.open(f'{HERE}/voice.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(np.concatenate(audio).tobytes()); w.close()
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{HERE}/silent.mp4', '-i', f'{HERE}/voice.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest',
                f'{HERE}/Kadbel tutorial.mp4.tmp.mp4'], check=True)
os.replace(f'{HERE}/Kadbel tutorial.mp4.tmp.mp4', f'{HERE}/Kadbel tutorial.mp4'); print('done')
