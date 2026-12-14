"""Kadbel tutorial: 1080x1920, 30 fps. One file per segment, joined with concat, music added last."""
import json, subprocess, os, math
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
HERE = '/home/claude/tutorial'; KIT = '/home/claude/personal-projects/kadbel-media/tools/reel'
W, H, FPS = 1080, 1920, 30
BG = (11, 11, 11); ORANGE = (249, 115, 22); WHITE = (255, 255, 255); GREY = (163, 163, 163)
BOLD = f'{KIT}/Inter-Bold.otf'; BLACK = f'{KIT}/Inter-Black.otf'
SLOW = 1.4          # holds from the capture, stretched so captions can be read
FADE = 0.3
PH_W = 842; SC = PH_W / 1080; PH_H = int(1920 * SC); PH_X = (W - PH_W) // 2; PH_Y = 360
seg_dir = f'{HERE}/segments'; os.makedirs(seg_dir, exist_ok=True)

def font(path, size): return ImageFont.truetype(path, size)
def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        t = (cur + ' ' + w).strip()
        if d.textlength(t, font=f) <= width: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def rounded(im, r):
    m = Image.new('L', im.size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, im.size[0]-1, im.size[1]-1], r, fill=255); return m

def card(shot_file, caption):
    c = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(c)
    step = caption.split('. ', 1) if caption[:1].isdigit() else (None, caption)
    f = font(BOLD, 58); y = 120
    if step[0]:
        d.rounded_rectangle([90, y, 160, y + 70], 12, fill=ORANGE); d.text((125, y + 35), step[0], font=font(BLACK, 44), fill=BG, anchor='mm')
        lines = wrap(d, step[1], f, W - 270); x = 190
    else:
        lines = wrap(d, step[1], f, W - 180); x = 90
    for i, l in enumerate(lines[:3]): d.text((x, y + 8 + i * 72), l, font=f, fill=WHITE)
    ph = Image.open(shot_file).convert('RGB').resize((PH_W, PH_H), Image.LANCZOS)
    d.rounded_rectangle([PH_X - 3, PH_Y - 3, PH_X + PH_W + 2, PH_Y + PH_H + 2], 34, fill=(48, 48, 48))
    c.paste(ph, (PH_X, PH_Y), rounded(ph, 32))
    return np.array(c)

def title_card(lines):
    c = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(c)
    logo = Image.open(f'{KIT}/logo.png').convert('RGBA').resize((200, 200)); c.paste(logo, ((W - 200) // 2, 560), logo)
    y = 840
    for text, size, col, fp in lines:
        for l in wrap(d, text, font(fp, size), W - 160):
            d.text((W // 2, y), l, font=font(fp, size), fill=col, anchor='mt'); y += int(size * 1.25)
        y += 24
    return np.array(c)

def encode(name, frames_fn, n):
    tmp = f'{seg_dir}/{name}.part.mp4'; out = f'{seg_dir}/{name}.mp4'
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(FPS), tmp], stdin=subprocess.PIPE)
    for i in range(n): p.stdin.write(np.ascontiguousarray(frames_fn(i)).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)
    else: raise SystemExit('encode failed ' + name)
    return out

def ring(img, tap, t):
    """an expanding orange tap mark; t runs 0..1"""
    if not tap: return img
    x, y = int(PH_X + tap[0] * SC), int(PH_Y + tap[1] * SC)
    o = img.copy(); r = int(26 + 34 * t); a = max(0.0, 1 - t)
    cv2.circle(o, (x, y), r, ORANGE, 7, cv2.LINE_AA)
    return cv2.addWeighted(o, 0.85 * a + 0.15, img, 1 - (0.85 * a + 0.15), 0)

shots = json.load(open(f'{HERE}/shots.json'))
import wave
LEAD = 0.3
def vo_len(i):
    w = wave.open(f'{HERE}/vo{i:02d}.wav'); return w.getnframes() / w.getframerate()
DUR = [max(2.4, LEAD + vo_len(i) + 0.6) for i in range(len(shots) + 2)]  # intro, shots, outro
segs = []
intro = title_card([('How Kadbel works', 84, WHITE, BLACK), ('Stock control for cafés, bars and restaurants', 46, GREY, BOLD)])
segs.append(encode('00-intro', lambda i: intro, int(DUR[0] * FPS)))
prev = intro
for k, s in enumerate(shots):
    cur = card(s['file'], s['cap']); n = int(DUR[k + 1] * FPS); nf = int(FADE * FPS)
    tap_start = n - int(1.0 * FPS) if s['tap'] else n
    def fr(i, cur=cur, prev=prev, s=s, n=n, nf=nf, tap_start=tap_start):
        img = cur if i >= nf else cv2.addWeighted(cur, i / nf, prev, 1 - i / nf, 0)
        if i >= tap_start: img = ring(img, s['tap'], (i - tap_start) / max(1, n - tap_start))
        return img
    segs.append(encode(f'{k+1:02d}-{os.path.basename(s["file"])[3:-4]}', fr, n)); prev = cur
outro = title_card([('Try it free for 30 days', 76, WHITE, BLACK), ('No card needed. We set it up for you.', 44, GREY, BOLD), ('kadbel.com', 64, ORANGE, BLACK), ('Instagram @get.kadbel', 40, GREY, BOLD)])
nf = int(FADE * FPS)
segs.append(encode('99-outro', lambda i: outro if i >= nf else cv2.addWeighted(outro, i / nf, prev, 1 - i / nf, 0), int((DUR[-1] + 0.8) * FPS)))
with open(f'{seg_dir}/list.txt', 'w') as f:
    for p in segs: f.write(f"file '{p}'\n")
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', f'{seg_dir}/list.txt', '-c', 'copy', f'{HERE}/silent.mp4'], check=True)
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f'{HERE}/silent.mp4'], capture_output=True, text=True).stdout)
# voice-over: each line starts LEAD seconds into its segment; segments are cut on whole frames, so place lines by frame count
import numpy as np
RATE = 22050; track = []; t = 0
for i, p in enumerate(segs):
    frames = int(float(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_frames', '-of', 'csv=p=0', p], capture_output=True, text=True).stdout))
    seg = np.zeros(int(round(frames / FPS * RATE)), np.int16); w = wave.open(f'{HERE}/vo{i:02d}.wav'); v = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    o = int(LEAD * RATE); seg[o:o + len(v)] = v[:len(seg) - o]; track.append(seg)
out = wave.open(f'{HERE}/voice.wav', 'wb'); out.setnchannels(1); out.setsampwidth(2); out.setframerate(RATE); out.writeframes(np.concatenate(track).tobytes()); out.close()
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f'{HERE}/silent.mp4', '-i', f'{HERE}/voice.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', f'{HERE}/Kadbel tutorial.mp4'], check=True)
print('done', round(dur, 1), 's')
