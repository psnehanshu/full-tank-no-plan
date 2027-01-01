"""Mixes the crash sounds from real recordings of single knocks, all CC0 (public domain):
  Kenney, "Impact Sounds"      https://github.com/Boyquotes/kenney-impact-sounds-for-godot  (folder KENNEY, .ogg)
  car_crash-1, car_crash-2, splash-3 of https://github.com/ChrisWu132/game-sfx, from recordings on OpenGameArt  (folder OGA, decoded to .ogg)
python tools/crashes.py KENNEY OGA game/assets/hit        needs numpy and soundfile
A crash in reality: one dull blow of the whole body, then sheet metal folding in many small cracks that die away within half a second, then glass and loose bits that keep falling.
The harder the crash the more of each, so there is one file for each strength, and game/bang.gd picks by momentum."""
import sys,glob,os,wave,numpy as np,soundfile as sf
K,A,OUT=sys.argv[1:4];SR=24000;g=np.random.default_rng(11);os.makedirs(OUT,exist_ok=True)
def band(x,lo,hi):
    F=np.fft.rfft(x);f=np.fft.rfftfreq(x.size,1/SR);F*=1/(1+(lo/np.maximum(f,1))**6)/(1+(f/hi)**6);return np.fft.irfft(F,x.size)
def read(f):
    x,r=sf.read(f,always_2d=True);x=x.mean(1);n=int(x.size*SR/r);F=np.fft.rfft(x);m=n//2+1;F=F[:m] if m<=F.size else np.r_[F,np.zeros(m-F.size)];x=np.fft.irfft(F,n);return x/np.abs(x).max()
S={}
for f in glob.glob(K+'/**/impact_*.ogg',recursive=True):S.setdefault(os.path.basename(f)[7:-8],[]).append(read(f))
REAL=[read(A+'/car_crash-%d.ogg'%i) for i in(1,2)];WATER=read(A+'/splash-3.ogg')
class Mix:
    def __init__(s,sec):s.x=np.zeros(int(sec*SR))
    def put(s,x,t,a,p=1.):   # at t seconds, a: how loud, p: pitch
        y=np.interp(np.arange(0,x.size-1,p),np.arange(x.size),x) if p!=1 else x;i=int(t*SR);y=y[:max(0,s.x.size-i)];s.x[i:i+y.size]+=a*y
    def one(s,k,t,a,p=1.):s.put(S[k][g.integers(len(S[k]))],t,a,p*g.uniform(.94,1.06))
    def many(s,ks,n,t0,t1,a,die,p0,p1,late=1.6):   # cracks: dense at first, then fewer and weaker
        for _ in range(n):
            t=t0+(t1-t0)*g.random()**late;s.one(ks[g.integers(len(ks))],t,a*np.exp(-(t-t0)/die)*g.uniform(.35,1),g.uniform(p0,p1))
    def noise(s,lo,hi,t0,a,die,rough=0.,up=.004):   # sheet metal bending, or dragging over something
        n=s.x.size-int(t0*SR);t=np.arange(n)/SR;y=band(g.standard_normal(n),lo,hi);y/=y.std()*3
        if rough:m=band(g.standard_normal(n),3,rough*3);y*=np.clip(.62+.38*m/m.std(),.1,2.)
        s.x[-n:]+=a*y*np.exp(-t/die)*(1-np.exp(-t/up))
    def save(s,name,drive,peak,wet=.12,low=.62):   # low: how much of the boom stays, a phone cannot play it anyway
        s.x=s.x-(1-low)*band(s.x,20,140)
        n=int(.30*SR);r=band(g.standard_normal(n)*np.exp(-np.arange(n)/SR/.075),180,3200);r/=np.sqrt((r**2).sum());d=int(.012*SR);e=np.fft.irfft(np.fft.rfft(s.x,2*s.x.size)*np.fft.rfft(r,2*s.x.size))[:s.x.size];x=s.x.copy();x[d:]+=wet*e[:-d]   # the road and the walls around throw it back
        x=band(x,38,11000);x=np.tanh(drive*x/np.abs(x).max());q=min(.25,x.size/SR*.3);t=np.arange(x.size)/SR;x*=np.minimum(1,t/.0008)*np.minimum(1,(t[-1]-t)/q);x*=peak/np.abs(x).max()
        with wave.open(f'{OUT}/{name}.wav','wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes((x*32767).astype('<i2').tobytes())
TIN=['plate_medium','tin_medium','metal_medium','plate_heavy'];BITS=['metal_light','plate_light','glass_light','metal_medium']
m=Mix(.34);m.one('punch_medium',0,.9,1.15);m.one('plate_light',.002,1.1,1.);m.one('generic_light',.0,.6,.9);m.one('tin_medium',.02,.4,1.1);m.noise(500,3200,.002,.22,.03);m.save('tap',1.2,.75,.06)                       # bumper against bumper
for v in(0,1):
    m=Mix(.80);m.one('punch_heavy',0,1.,1.05);m.one('plate_heavy',.003,.8,.85);m.one('metal_heavy',.0,.5,.8);m.many(TIN,20,.006,.30,.85,.12,.7,1.3);m.noise(350,4200,.003,.62,.075,70);m.many(BITS,5,.18,.6,.13,.3,.9,1.5,1);m.save('dent%d'%v,1.7,.88)
for v in(0,1):
    m=Mix(1.25);m.one('mining',0,.9,.95);m.one('punch_heavy',.002,1.,.82);m.one('metal_heavy',0,.8,.7);m.put(REAL[v],0,.75,.97);m.many(TIN,38,.006,.46,.92,.16,.55,1.25);m.noise(300,4600,.004,.80,.12,60);m.noise(90,420,.03,.35,.16,25);m.many(BITS,13,.22,1.0,.17,.45,.8,1.6,1.1);m.save('crunch%d'%v,2.1,.94)
m=Mix(1.95);m.one('mining',0,1.1,.74);m.one('soft_heavy',0,1.,.8);m.one('punch_heavy',.006,1.,.68);m.one('metal_heavy',0,.9,.58);m.one('plate_heavy',.004,.9,.6);m.put(REAL[0],0,.9,.88);m.put(REAL[1],.055,.6,.80);m.many(TIN,58,.008,.70,.85,.21,.42,.92);m.noise(220,4200,.005,.90,.19,48);m.noise(70,360,.03,.55,.24,18);m.put(band(REAL[1],2400,11000),.11,1.1,1.);m.many(['glass_light','metal_light'],30,.12,1.5,.20,.50,1.2,2.2,1.3);m.many(BITS,18,.4,1.7,.20,.7,.7,1.4,1);m.save('smash',2.6,.97,.18)
m=Mix(.95);m.one('punch_heavy',0,.9,1.);m.one('mining',0,.5,1.1);m.one('plate_heavy',.002,.55,.9);m.many(TIN,8,.01,.35,.35,.14,.7,1.1);m.noise(700,6500,.012,.62,.26,95,.02);m.noise(260,1500,.012,.36,.20,45,.02);m.save('wall',1.6,.90,.10)                                       # flank along concrete
m=Mix(.75);m.one('metal_medium',0,.8,1.);m.one('plate_light',.002,.7,1.1);m.one('tin_medium',.01,.5,1.2)
for t,a in((.13,.55),(.27,.42),(.36,.25),(.47,.14)):m.one('metal_medium',t,a*.8,g.uniform(.8,1.25));m.one('metal_light',t+.008,a*.6,g.uniform(.65,1.));m.one('plate_light',t,a,g.uniform(.9,1.4))
m.save('bike0',1.4,.82,.10)
m=Mix(1.3);m.one('punch_heavy',0,.8,1.15);m.one('metal_heavy',0,.7,.95);m.one('plate_medium',.002,.9,1.);m.many(['metal_medium','tin_medium','plate_light'],12,.01,.25,.5,.12,.8,1.3)
for t,a in((.30,.75),(.46,.55),(.58,.40),(.70,.26),(.83,.15)):m.one('metal_medium',t,a*.75,g.uniform(.7,1.15));m.one('metal_light',t+.006,a*.5,g.uniform(.6,1.));m.one('plate_light',t,a,g.uniform(.8,1.3));m.one('plate_medium',t,a*.6,g.uniform(.9,1.2));m.one('tin_medium',t+.02,a*.4,1.1)
m.noise(900,5200,.34,.26,.30,60,.03);m.save('bike1',1.6,.88,.12)                             # a two-wheeler: lighter, rings more, bounces and slides
m=Mix(.38);m.one('soft_medium',0,1.,1.);m.one('punch_medium',.002,.7,.85);m.one('soft_heavy',.0,.5,1.1);m.save('soft',1.1,.72,.05)
m=Mix(1.3);n=int(.42*SR);w=WATER[n:].copy();w[:200]*=np.linspace(0,1,200);m.put(w,0,1.,.9);m.x*=np.exp(-np.arange(m.x.size)/SR/.42);m.one('soft_heavy',0,.5,.9);m.save('splash',1.1,.85,.10)
for f in sorted(glob.glob(OUT+'/*.wav')):
    x,_=sf.read(f);F=np.abs(np.fft.rfft(x))**2;q=np.fft.rfftfreq(x.size,1/SR);e=np.cumsum(x**2);e/=e[-1]
    print('%-12s %3d KB %.2f s rms %.3f half in %.3f 90%% in %.2f s | %s'%(os.path.basename(f),os.path.getsize(f)//1024,x.size/SR,np.sqrt((x**2)[:int(.3*SR)].mean()),np.searchsorted(e,.5)/SR,np.searchsorted(e,.9)/SR,' '.join('%2.0f'%(100*F[(q>=a)&(q<b)].sum()/F.sum()) for a,b in((0,150),(150,600),(600,2500),(2500,12000)))))
