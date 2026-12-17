# Renders the 13 side-menu clips (1920x1080, 30 fps) from <clip>/film.json, scripts.json and kadbel-clips-voice.pcm.
import json, os, sys, subprocess, wave, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); FPS = 30; W, H = 1920, 1080; RATE = 24000
OUT = f'{HERE}/out'; os.makedirs(OUT, exist_ok=True)
ORANGE = (22, 115, 249)
FONT = '/home/claude/app/src/web/fonts/manrope-latin-800-normal.woff2'
def font(size):
    for f in [FONT, '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf']:
        if os.path.exists(f): return ImageFont.truetype(f, size)
    return ImageFont.load_default()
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
    if x1 - x0 < 8 or y1 - y0 < 8: return img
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


# ---------- voice ----------
def energy(a):
    win = RATE // 50; return np.abs(a[:len(a) // win * win].reshape(-1, win).astype(np.int32)).mean(1)
def trim(seg):
    loud = np.where(np.abs(seg) > 400)[0]
    return seg[max(0, loud[0] - RATE // 20):loud[-1] + RATE // 10] if len(loud) else seg
def pauses(e, min_len):
    runs, s0 = [], None
    for i, q in enumerate(e < 300):
        if q and s0 is None: s0 = i
        if not q and s0 is not None:
            if i - s0 >= min_len: runs.append((s0, i))
            s0 = None
    return runs
def one_line(a, words):
    """a single sentence; if the model read it twice (speech much longer than the words need), keep the first reading"""
    e = energy(a); need = words / 2.6 * 50
    for s0, s1 in pauses(e, 50):
        if (e[:s0] > 300).sum() >= 0.75 * need: return trim(a[:s0 * (RATE // 50)])
    return trim(a)
def split_take(a, words):
    """one take of n numbered lines, paused between: cut at the n-1 longest pauses, in order"""
    e = energy(a); win = RATE // 50; n = len(words)
    runs = sorted(pauses(e, 30), key=lambda r: r[1] - r[0], reverse=True)
    cuts = sorted((r[0] + r[1]) // 2 * win for r in runs[:n - 1])
    bounds = [0] + cuts + [len(a)]
    out = [trim(a[x:y]) for x, y in zip(bounds, bounds[1:])]
    # check: each piece should be roughly as long as its words need
    for k, (o, w) in enumerate(zip(out, words)):
        r = len(o) / RATE / (w / 2.6)
        if not 0.55 < r < 1.6: print(f'  ! line {k} length looks off: {len(o) / RATE:.1f}s for {w} words')
    return out
SCRIPTS = json.load(open(f'{HERE}/scripts.json')); CUTS = json.load(open(f'{HERE}/cuts.json'))
SRC = {}
def load(path, index, key_of):
    raw = np.fromfile(path, np.int16); pos = 0
    for row in index:
        nb = row[2] if row[0] in ('line', 'clip') else row[1]
        SRC[key_of(row)] = raw[pos // 2:(pos + nb) // 2]; pos += nb
    assert pos == len(raw) * 2, (path, pos, len(raw) * 2)
load(f'{HERE}/kadbel-clips-voice.pcm', json.load(open(f'{HERE}/voice_index.json')), lambda r: ('A', r[1]) if r[0] == 'line' else ('C', r[1]))
load(f'{HERE}/kadbel-clips-voice-2.pcm', json.load(open(f'{HERE}/voice_index2.json')), lambda r: ('N', r[0]))
load(f'{HERE}/kadbel-clips-voice-4.pcm', json.load(open(f'{HERE}/voice_index4.json')), lambda r: ('V', r[0]))
if os.path.exists(f'{HERE}/kadbel-clips-voice-3.pcm'): load(f'{HERE}/kadbel-clips-voice-3.pcm', json.load(open(f'{HERE}/voice_index3.json')), lambda r: ('R', r[0]))
def snap(e, t, lo, hi, side):
    """move a cut to the nearest quiet 20 ms frame between t+lo and t+hi"""
    i0, i1 = max(0, int((t + lo) * 50)), min(len(e) - 1, int((t + hi) * 50))
    quiet = [i for i in range(i0, i1 + 1) if e[i] < 300]
    return min(quiet, key=lambda i: abs(i - t * 50)) / 50 if quiet else t
VOICE = {}
for cid, rows in CUTS.items():
    VOICE[cid] = []
    for kind, key, s, e in rows:
        a = SRC[(kind, key)]; en = energy(a)
        s2 = snap(en, s, -0.6, 0.2, 'start') if s > 0 else 0
        e2 = snap(en, e, -0.2, 0.6, 'end') if e is not None else len(a) / RATE
        VOICE[cid].append(trim(a[int(s2 * RATE):int(e2 * RATE)]))
    c = next(c for c in SCRIPTS if c['id'] == cid)
    print(cid, [f"{len(v) / RATE:.1f}/{len(l.split()) / 2.6:.1f}" for v, l in zip(VOICE[cid], c['lines'])])

def encode(path, frames_iter, n):
    tmp = path + '.tmp.mp4'
    pr = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', tmp], stdin=subprocess.PIPE)
    for i in range(n): pr.stdin.write(frames_iter(i).tobytes())
    pr.stdin.close(); assert pr.wait() == 0; os.replace(tmp, path); return path

def clip(c):
    cid = c['id']; film = json.load(open(f'{HERE}/{cid}/film.json')); lines = VOICE[cid]; assert len(film) == len(lines) == len(c['lines']), cid
    seg = f'{HERE}/{cid}/segs'; os.makedirs(seg, exist_ok=True)
    first = place(next(e['file'] for L in film for e in L['events'] if e['t'] == 'frame'), 'desk')
    INTRO = title(c['title'], c['sub'], base=first)
    OUTRO = title('Kadbel', 'Stock control for cafés, bars and restaurants', [('kadbel.com', (249, 115, 22)), ('Free for 30 days', (170, 170, 170))])
    LEAD = 0.35; segs, audio = [], []
    n = int(1.8 * FPS); segs.append(encode(f'{seg}/intro.mp4', lambda f: INTRO, n)); audio.append(np.zeros(int(round(n / FPS * RATE)), np.int16))
    img, pos, mode = INTRO, [W * 0.6, H * 0.6], 'desk'; NARR = c['lines']
    for i, L in enumerate(film):
        v = lines[i]; vdur = len(v) / RATE
        pieces, nimg, npos, nmode, spots = timeline(L['events'], img, pos, mode)
        if not pieces:  # nothing moves on screen in this line: hold the last picture, with the cursor
            def hold(t, im=img, p=list(pos)): o = im.copy(); cursor(o, *p); return o
            pieces = [(0.1, hold)]
        total = sum(d for d, _ in pieces); need = LEAD + vdur + 1.0
        if need > total: pieces[-1] = (pieces[-1][0] + need - total, pieces[-1][1])
        total = sum(d for d, _ in pieces); text = NARR[i]; nw = len(text.split())
        for s in spots:
            s['t0'] = s['t']
            if s['at']:
                k = text.lower().find(s['at'].lower())
                if k < 0: print('  ! phrase not in line', cid, i, s['at']); k = 0
                s['t'] = max(s['t'], LEAD + vdur * len(text[:k].split()) / nw - 0.2)
        for s in spots:
            s['hard'] = total - 0.3 if s['end'] is None else min(s['end'], total - 0.3)
            if s['t'] > s['hard'] - 0.6: s['t'] = s['t0']
        for a, b in zip([None] + spots, spots):
            if a: b['t'] = max(b['t'], a['t'] + 0.6)
        for a, b in zip(spots, spots[1:] + [None]):
            a['end'] = min(a['hard'], b['t'] if b else 1e9)
        nfr = int(round(total * FPS)); starts = np.cumsum([0] + [d for d, _ in pieces])
        def frame(f, pieces=pieces, starts=starts, i=i, prev=img, spots=spots):
            t = f / FPS; k = min(len(pieces) - 1, int(np.searchsorted(starts, t, 'right') - 1)); o = pieces[k][1](t - starts[k])
            if i == 0 and t < 0.5: o = cv2.addWeighted(o, t / 0.5, prev, 1 - t / 0.5, 0)
            for s in spots:
                if s['t'] <= t < s['end']:
                    a = min(1, (t - s['t']) / 0.25, (s['end'] - t) / 0.25)
                    o = light(o, s['box'], a * a * (3 - 2 * a), t - s['t'], s['phone']); break
            return o
        segs.append(encode(f'{seg}/{i:02d}.mp4', frame, nfr)); img, pos, mode = nimg, npos, nmode
        a = np.zeros(int(round(nfr / FPS * RATE)), np.int16); o = int(LEAD * RATE); a[o:o + len(v)] = v[:len(a) - o]; audio.append(a)
    last = img; n = int(2.6 * FPS)
    segs.append(encode(f'{seg}/outro.mp4', lambda f: cv2.addWeighted(OUTRO, min(1, f / FPS / 0.5), last, 1 - min(1, f / FPS / 0.5), 0), n)); audio.append(np.zeros(int(round(n / FPS * RATE)), np.int16))
    with open(f'{seg}/list.txt', 'w') as f:
        for p in segs: f.write(f"file '{p}'\n")
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{seg}/list.txt', '-c', 'copy', f'{seg}/silent.mp4'], check=True)
    w = wave.open(f'{seg}/voice.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(np.concatenate(audio).tobytes()); w.close()
    name = f"{OUT}/Kadbel how-to {cid[:2]} {c['title']}.mp4"
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{seg}/silent.mp4', '-i', f'{seg}/voice.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', name + '.tmp.mp4'], check=True)
    os.replace(name + '.tmp.mp4', name); print(cid, round(sum(len(a) for a in audio) / RATE, 1), 's')

for c in SCRIPTS:
    if len(sys.argv) < 2 or c['id'] in sys.argv[1:]: clip(c)
