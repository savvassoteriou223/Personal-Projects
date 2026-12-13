"""Make one animated Kadbel Reel (1080x1920, 12.5 s, with beat).
Usage: python3 make_reel.py config.json out.mp4
config.json keys (all optional, defaults = the "WHERE DID €68 GO?" stock count reel):
  hook:  4 [word, orange 0/1] pairs, slammed in one by one; an orange word with digits counts up to "num"
  num:   number to count up to in the orange hook word
  cap1:  [white line, orange chip] caption over scene 2 (phone flies in)
  s2:    list of [screen file, seconds] shown in the phone in scene 2 (total about 4.45 s); default = the stock count typing frames
  taps:  list of [x, y, time] tap circles in phone pixels (phone is 842x1497) and seconds after scene 2 starts
  cap2:  caption over scene 3
  s3:    screen file for scene 3; hl: [left, top, width, height] pulsing orange box in phone pixels, or null
  words: 3 short words for the fast colour-flash cuts
  music: audio file relative to this folder (default music-mixkit-872.mp3); music_start: seconds into it (default 55.68 for the Mixkit track, else 0).
         Use a different track every day: music/*.wav are original tracks made with make_music.py (styles: house funk trap disco lofi synthwave afro).
Screens live in screens/. Needs: pip install playwright --break-system-packages; python3 -m playwright install chromium; ffmpeg; numpy.
"""
import sys,os,json,subprocess
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__))
cfg=json.load(open(sys.argv[1])) if sys.argv[1]!='-' else {}
out=sys.argv[2];tmp=out+'.video.mp4'
with sync_playwright() as pw:
  b=pw.chromium.launch();pg=b.new_page(viewport={'width':1080,'height':1920})
  pg.add_init_script('window.CFG='+json.dumps(cfg))
  pg.goto('file://'+HERE+'/template.html');pg.wait_for_timeout(800)
  imgs=['logo.png']+['screens/'+f for f in os.listdir(os.path.join(HERE,'screens'))]
  pg.evaluate("l=>Promise.all(l.map(s=>{const i=new Image();i.src=s;(window._keep=window._keep||[]).push(i);return i.decode().catch(()=>0)}))",imgs)
  ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p',tmp],stdin=subprocess.PIPE)
  for i in range(375):
    pg.evaluate(f'render({i/30})');ff.stdin.write(pg.screenshot(type='jpeg',quality=92))
  ff.stdin.close();ff.wait()
subprocess.run(['ffmpeg','-y','-loglevel','error','-i',tmp,'-ss',str(cfg.get('music_start',55.68 if 'music' not in cfg else 0)),'-t','12.5','-i',os.path.join(HERE,cfg.get('music','music-mixkit-872.mp3')),'-map','0:v','-map','1:a','-c:v','copy','-af','afade=t=in:d=0.05,afade=t=out:st=11.6:d=0.9,volume=0.9','-c:a','aac','-b:a','192k','-shortest','-movflags','+faststart',out],check=True)
os.remove(tmp);print(out)
