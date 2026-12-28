"""Greek ad 1 (28 Dec 2026): cafés, bars, restaurants in Cyprus and Greece. Text stays between 14% and 65% of the height, clear of Instagram's own buttons. In the feed Meta shows only the middle 1350 px (285 to 1635): captions start at 345.
Run: REELS_OUT=. python3 ad1.py [stills]"""
import os,sys,json
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','tools','reels2'))
import render as RR
from render import *
A=os.path.dirname(os.path.abspath(__file__));TAP=json.load(open(A+'/shots.json')) if os.path.exists(A+'/shots.json') else {}
def phone(name,cap,dur,tap=None,at=1.6,note=None,mark=None):
    c=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(c);f=F(BLACK,74)
    for i,l in enumerate(wrap(cap,f,W-60)):d.text((W//2,345+i*94),l,font=f,fill=WH,anchor='mt')
    pw=1000;ph=int(1920*pw/1080);x=(W-pw)//2;y=510
    im=Image.open(f'{A}/{name}.jpg').convert('RGB').resize((pw,ph),Image.LANCZOS);m=Image.new('L',(pw,ph),0);ImageDraw.Draw(m).rounded_rectangle([0,0,pw-1,ph-1],36,fill=255)
    d.rounded_rectangle([x-3,y-3,x+pw+2,y+ph+2],38,fill=(52,52,52));c.paste(im,(x,y),m);k=pw/1080;base=np.array(c);N=text_layer([(note,F(BOLD,34),GR)]) if note else None
    if N is not None:paste(base,N,0,445)
    def fr(t):
        o=base
        if tap and t>=at:
            q=min((t-at)/.9,1);z=o.copy();cv2.circle(z,(int(x+tap[0]*k),int(y+tap[1]*k)),int(26+44*q),OR,8,cv2.LINE_AA);a=.9*(1-q)+.1;o=cv2.addWeighted(z,a,o,1-a,0)
        if mark and t>=at:
            q=ease((t-at)/.4);z=o.copy();x0,y0,x1,y1=[int(v) for v in (x+mark[0]*k,y+mark[1]*k,x+mark[2]*k,y+mark[3]*k)];cv2.rectangle(z,(x0,y0),(x1,y1),OR,7,cv2.LINE_AA);o=cv2.addWeighted(z,q,o,1-q,0)
        return o
    return dur,fr
def last(dur):
    c=blank();paste(c,LOGO,(W-150)//2,430);paste(c,text_layer([('30 ημέρες δωρεάν',F(BLACK,96),WH),('Μετά €19 τον μήνα.',F(BOLD,56),WH),('Ακύρωση όποτε θέλετε.',F(BOLD,56),WH),(' ',F(BOLD,30),WH),('kadbel.com',F(BLACK,84),OR)]),0,640);return still(c,dur)
def first(dur):
    lab=text_layer([('ΓΙΑ ΚΑΦΕ, ΜΠΑΡ ΚΑΙ ΕΣΤΙΑΤΟΡΙΑ',F(BLACK,42),OR)]);a=text_layer([('Πόσα λεφτά',F(BLACK,124),WH),('λείπουν',F(BLACK,168),OR),('από τα ράφια σας;',F(BLACK,90),WH)])
    def fr(t):c=blank();paste(c,lab,0,520);k=ease((t+.25)/.45);return paste(c,a,0,int(640+40*(1-k)),k)
    return dur,fr
T=TAP.get('count',{}).get('tap')
scenes=[first(2.4),phone('count','Μετρήστε με το κινητό.',2.8,tap=T),phone('gap','Δείτε σε ευρώ τι λείπει.',3.6,at=.7,note='Στοιχεία παραδείγματος',mark=(65,365,395,460)),last(3.4)]
if len(sys.argv)>1:
    for i,(d,f) in enumerate(scenes):cv2.imwrite(f'/tmp/ad{i}.jpg',f(d-.1)[:,:,::-1])
else:RR.REELS={'ad1-el':(scenes,'music/house-s4.wav')};RR.render('ad1-el')
