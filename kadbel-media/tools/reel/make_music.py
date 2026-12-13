"""Original backing tracks for Kadbel Reels (made in code, no licence needed).
Usage: python3 make_music.py STYLE OUT.wav [seed]
Styles: house funk trap disco lofi synthwave afro. All 120 BPM, 12.5 s, so beats land on the
Reel cuts (2.0 s phone in, 9.0 s word flashes, 10.5 s end card). Pick a different style each day."""
import sys,numpy as np,wave
SR=44100;BPM=120;B=60/BPM;N=int(SR*12.5);T=np.arange(N)/SR
def env(n,a=.005,d=.2,s=0.,r=.05):
  t=np.arange(n)/SR;e=np.where(t<a,t/a,np.maximum(s,1-(t-a)/d*(1-s)) if d>0 else 1.)
  rn=int(r*SR); 
  if rn and n>rn:e[-rn:]*=np.linspace(1,0,rn)
  return e
def lp(x,c):
  a=np.exp(-2*np.pi*c/SR);y=np.zeros_like(x);p=0.
  for i in range(len(x)):p=(1-a)*x[i]+a*p;y[i]=p
  return y
def lpf(x,c):  # faster: FFT brickwall-ish smooth lowpass
  X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);X*=1/np.sqrt(1+(f/c)**4);return np.fft.irfft(X,len(x))
def hpf(x,c):
  X=np.fft.rfft(x);f=np.fft.rfftfreq(len(x),1/SR);X*=1/np.sqrt(1+(c/np.maximum(f,1))**4);return np.fft.irfft(X,len(x))
rng=np.random.default_rng(int(sys.argv[3]) if len(sys.argv)>3 else 1)
def add(buf,sig,t,g=1.,pan=0.):
  i=int(t*SR);
  if i>=N:return
  s=sig[:N-i]*g;buf[0,i:i+len(s)]+=s*(1-pan)*0.5*2**.5;buf[1,i:i+len(s)]+=s*(1+pan)*0.5*2**.5
def mtof(m):return 440*2**((m-69)/12)
def kick(l=.35,f0=150,f1=45):
  n=int(l*SR);t=np.arange(n)/SR;f=f1+(f0-f1)*np.exp(-t*30);ph=2*np.pi*np.cumsum(f)/SR
  return np.sin(ph)*np.exp(-t*9)+0.3*np.exp(-t*200)*rng.standard_normal(n)*.3
def snare(l=.25,tone=190):
  n=int(l*SR);t=np.arange(n)/SR;return .5*np.sin(2*np.pi*tone*t)*np.exp(-t*25)+hpf(rng.standard_normal(n),1500)*np.exp(-t*18)*.7
def clap(l=.25):
  n=int(l*SR);t=np.arange(n)/SR;e=np.exp(-t*20)
  for k in (0.01,0.02):e+=np.where(t<k,0,np.exp(-(t-k)*60))*.6*(t<k+.02)
  return hpf(rng.standard_normal(n),1000)*e*.6
def hat(l=.05,op=False):
  n=int((.3 if op else l)*SR);t=np.arange(n)/SR;return hpf(rng.standard_normal(n),7000)*np.exp(-t*(12 if op else 70))*.35
def shaker(l=.08):
  n=int(l*SR);t=np.arange(n)/SR;return hpf(rng.standard_normal(n),5000)*np.sin(np.pi*t/l)**2*.25
def saw(f,l,det=0.):
  t=np.arange(int(l*SR))/SR;x=2*((f*t)%1)-1
  if det:x=.5*x+.5*(2*((f*(1+det)*t)%1)-1)
  return x
def sq(f,l):t=np.arange(int(l*SR))/SR;return np.sign(np.sin(2*np.pi*f*t))
def sine(f,l):t=np.arange(int(l*SR))/SR;return np.sin(2*np.pi*f*t)
def tri(f,l):t=np.arange(int(l*SR))/SR;return 2*np.abs(2*((f*t)%1)-1)-1
def ep(f,l):  # electric piano-ish FM
  t=np.arange(int(l*SR))/SR;return np.sin(2*np.pi*f*t+1.5*np.exp(-t*6)*np.sin(2*np.pi*f*2*t))*np.exp(-t*2.2)
def marimba(f,l=.4):t=np.arange(int(l*SR))/SR;return (np.sin(2*np.pi*f*t)+.3*np.sin(2*np.pi*f*4*t)*np.exp(-t*30))*np.exp(-t*9)
def pluck(f,l=.3,c=3000):return lpf(saw(f,l),c)*env(int(l*SR),.002,l*.8,0,.02)
def chord(root,kind):
  iv={'m':[0,3,7,10],'M':[0,4,7,11],'m7':[0,3,7,10],'M7':[0,4,7,11],'7':[0,4,7,10]}[kind];return [root+i for i in iv]
beats=np.arange(0,12.5,B)
def build(style):
  dr=np.zeros((2,N));ba=np.zeros((2,N));mu=np.zeros((2,N))
  P={'house':(57,[('m',0),('m',-4),('M',-9+12-7),('M',-2)]),'funk':(52,[('m7',0),('7',5),('m7',0),('7',7)]),
     'trap':(54,[('m',0),('M',-4),('M',-2),('m',-7)]),'disco':(50,[('M7',0),('m7',4),('m7',2),('7',7)]),
     'lofi':(58,[('M7',0),('m7',-3),('m7',2),('7',-5)]),'synthwave':(48,[('m',0),('M',-4),('M',3),('M',-2)]),
     'afro':(55,[('M',0),('M',5),('m',-3),('M',7)])}[style]
  root,prog=P
  bar=4*B
  for k in range(int(12.5/bar)+1):
    t0=k*bar;kind,off=prog[k%4];r=root+off;notes=chord(r,kind)
    if style=='house':
      for i in range(4):add(dr,kick(),t0+i*B,.9)
      for i in range(4):add(dr,hat(op=True),t0+i*B+B/2,.5,.3)
      for i in (1,3):add(dr,clap(),t0+i*B,.7)
      for i in range(4):
        st=sum(saw(mtof(n),.18,.01) for n in notes)/4;add(mu,lpf(st,1800)*env(len(st),.003,.15,0,.02),t0+i*B+B/2,.55,-.2)
      for i in range(8):b=sine(mtof(r-24),.2)*env(int(.2*SR),.005,.15,.3,.03);add(ba,b,t0+i*B/2+(B/4 if i%2 else 0),.6)
    if style=='funk':
      for i,s in ((0,1),(1.75,.7),(2.5,.8)):add(dr,kick(),t0+i*B,.85*s)
      for i in (1,3):add(dr,snare(),t0+i*B,.75)
      for i in range(16):add(dr,hat(),t0+i*B/4,.45 if i%2==0 else .25,.2)
      pat=[0,0,12,0,0,10,0,7,0,0,12,0,3,5,7,10]
      for i,n in enumerate(pat):
        if i in (1,4,9):continue
        b=lpf(sq(mtof(r-24+n),.11),900)*env(int(.11*SR),.002,.08,.4,.02);add(ba,b,t0+i*B/4,.5)
      for i in (1.5,2.25,3.5):
        st=sum(pluck(mtof(n+12),.14,2500) for n in notes[1:])/3;add(mu,st,t0+i*B,.5,.3)
    if style=='trap':
      add(dr,kick(.6,120,40),t0,1);add(dr,kick(.6,120,40),t0+2.75*B,.8)
      add(dr,clap(),t0+2*B,.85);add(dr,snare(),t0+2*B,.4)
      for i in range(16):add(dr,hat(),t0+i*B/4,.4 if i%4==0 else .25,.25)
      for j in range(6):add(dr,hat(),t0+3.5*B+j*B/12,.25,.25)
      b=sine(mtof(r-24),bar*.9)*env(int(bar*.9*SR),.005,1.2,.5,.1);add(ba,np.tanh(b*2)*.6,t0,.75)
      for i,n in enumerate([0,3,7,12,7,3,10,7]):
        add(mu,sine(mtof(r+12+[0,3,7,12,7,3,10,7][i]),.2)*env(int(.2*SR),.002,.18,0,.02)*.6+tri(mtof(r+24+n),.2)*.1*env(int(.2*SR),.002,.18,0,.02),t0+i*B/2,.45,.25 if i%2 else -.25)
    if style=='disco':
      for i in range(4):add(dr,kick(),t0+i*B,.85)
      for i in range(4):add(dr,hat(op=True),t0+i*B+B/2,.55,.2)
      for i in (1,3):add(dr,snare(.2,220),t0+i*B,.6)
      for i in range(8):b=lpf(saw(mtof(r-24+(12 if i%2 else 0)),.2),1200)*env(int(.2*SR),.002,.15,.3,.02);add(ba,b,t0+i*B/2,.5)
      st=sum(saw(mtof(n+12),bar,.006) for n in notes)/4;add(mu,lpf(st,2500)*env(len(st),.08,0,1,.2)*.5,t0,.35)
    if style=='lofi':
      sw=.08
      add(dr,lpf(kick(.4,110,45),2000),t0,.8);add(dr,lpf(kick(.4,110,45),2000),t0+2.5*B,.6)
      for i in (1,3):add(dr,lpf(snare(.3,180),4000),t0+i*B,.55)
      for i in range(8):add(dr,lpf(hat(),9000),t0+i*B/2+(sw if i%2 else 0),.3,.2)
      for j,n in enumerate(notes):add(mu,ep(mtof(n),bar),t0+j*.03,.22,(j-1.5)*.2)
      add(ba,lpf(sine(mtof(r-24),bar*.95),400)*env(int(bar*.95*SR),.01,0,1,.1),t0,.5)
    if style=='synthwave':
      for i in range(4):add(dr,kick(.4,130,50),t0+i*B,.8)
      for i in (1,3):add(dr,snare(.4,200),t0+i*B,.8)
      for i in range(8):add(dr,hat(),t0+i*B/2+B/4,.3)
      arp=notes[:3]+[notes[0]+12]
      for i in range(16):add(mu,pluck(mtof(arp[i%4]+12),.12,3500),t0+i*B/4,.35,.3 if i%2 else -.3)
      st=sum(saw(mtof(n),bar,.008) for n in notes[:3])/3;add(mu,lpf(st,1500)*env(len(st),.2,0,1,.2),t0,.25)
      for i in range(16):add(ba,lpf(saw(mtof(r-24),.12),700)*env(int(.12*SR),.002,.1,.2,.02),t0+i*B/4,.5)
    if style=='afro':
      for i in (0,1.5,2,3.5):add(dr,kick(.35,130,50),t0+i*B,.75)
      for i in (1,3):add(dr,snare(.15,330),t0+i*B+B*.0,.45);
      for i in range(16):add(dr,shaker(),t0+i*B/4,.5 if i%4==2 else .3,.3)
      for i in (.75,1.75,2.75,3.25):add(dr,sine(800,.08)*np.exp(-np.arange(int(.08*SR))/SR*40),t0+i*B,.3,-.4)
      mel=[0,4,7,4,9,7,4,2]
      for i,n in enumerate(mel):add(mu,marimba(mtof(r+12+n)),t0+i*B/2+(B/4 if i in (3,6) else 0),.45,.2)
      for i,n in enumerate([0,0,7,5]):add(ba,lpf(sine(mtof(r-24+n),.3),500)*env(int(.3*SR),.005,.25,.2,.03),t0+i*B,.6)
  # sidechain ducking from beats
  duck=np.ones(N)
  for b in beats:
    i=int(b*SR);n=min(int(.18*SR),N-i);duck[i:i+n]=np.minimum(duck[i:i+n],.55+.45*np.linspace(0,1,n)**.5)
  mix=dr+ (ba+mu)*duck
  # riser into 2.0 s and impact at 9.0
  rl=int(.8*SR);nz=hpf(rng.standard_normal(rl),2000)*np.linspace(0,1,rl)**2*.25;add(mix,nz,1.2,1)
  mix=np.tanh(mix*1.2)
  mix/=np.max(np.abs(mix))*1.12
  return mix
style=sys.argv[1];mix=build(style)
with wave.open(sys.argv[2],'wb') as w:
  w.setnchannels(2);w.setsampwidth(2);w.setframerate(SR);w.writeframes((mix.T*32767).astype('<i2').tobytes())
print(sys.argv[2])
