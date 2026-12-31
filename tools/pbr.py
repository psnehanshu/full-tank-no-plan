"""Procedural PBR textures: albedo, normal and ORM (occlusion, roughness, metal) painted together from noise and height.
usage: python pbr.py <assets dir>   (run after textures.js, which renders the Assamese shop boards)"""
import sys,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import gaussian_filter as gf,map_coordinates
O=sys.argv[1];rng=np.random.default_rng(5)
def fbm(n,b=2.0,lo=2,m=None):   # tileable noise, 1/f^b spectrum, 0..1
    m=m or n;f=np.fft.fft2(rng.normal(size=(m,n)));k=np.hypot(np.fft.fftfreq(m)[:,None]*m,np.fft.fftfreq(n)*n);k[0,0]=1
    a=np.where(k<lo,0,k**(-b/2));r=np.fft.ifft2(f*a).real;r=(r-r.mean())/r.std();return np.clip(.5+r*.2,0,1)
def cells(n,c):                 # tileable worley: distance to nearest and 2nd nearest stone
    from scipy.spatial import cKDTree
    p=rng.random((c,2))*n;t=cKDTree(p,boxsize=n);y,x=np.mgrid[:n,:n];d,i=t.query(np.c_[y.ravel(),x.ravel()],k=2)
    return d[:,0].reshape(n,n),(d[:,1]-d[:,0]).reshape(n,n),i[:,0].reshape(n,n)
def save(name,alb,h,rough,metal=0,strength=2.,q=90,cav=9):
    dx=np.roll(h,-1,1)-np.roll(h,1,1);dy=np.roll(h,-1,0)-np.roll(h,1,0)
    n=np.dstack([-dx*strength,dy*strength,np.ones_like(h)]);n/=np.linalg.norm(n,axis=2)[...,None]
    ao=np.clip(1-np.maximum(gf(h,cav,mode='wrap')-h,0)*3.0,.25,1)
    sv=lambda a,s:Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).convert('RGB').save(f'{O}/{name}{s}.png')
    sv(alb,'');sv(n*.5+.5,'_n');sv(np.dstack([ao,np.broadcast_to(rough,h.shape),np.broadcast_to(metal,h.shape)]),'_orm')
C=lambda *c:np.array(c,float)
mix=lambda a,b,t:a*(1-t[...,None])+b*t[...,None]
# --- asphalt: 3 lanes and shoulders, 1 tile = 13.5 m wide x 12 m long.  u = 0 is the outer (left) edge
n=1024;ST_=(cells(n,60000),rng.random(60000),fbm(n,2.4,1),fbm(n,.8,8),cells(n,22)[1],[fbm(n,2,3) for _ in range(2)],fbm(n,2.2,1),fbm(n,1.6,4),fbm(n,1.8,3),fbm(n,2,2))
def asphalt(nm,RW,LN,solid,dash,edge,maps,k=1.):   # width in metres, lane centres, painted lines, dust at both edges
    (d,e,i),t_,big,fine,e2,(w1,w2),cm,wear,du,dp=ST_;tone=t_[i]
    h=np.clip(1-d/3,0,1)*.35+fine*.3;a=mix(np.ones((n,n,1))*C(.415,.41,.40)*k,C(.52,.51,.49)*k,np.clip(tone*1.3-.35,0,1)*np.clip(1-d/3.,0,1))
    a*=(.94+.13*big)[...,None];X=np.broadcast_to((np.arange(n)+.5)/n,(n,n));ro=.93-.08*fine
    for c in LN:
        for o in(-.85,.85):w=np.exp(-((X-(c+o)/RW)*RW/.324)**2);a*=(1-.07*w)[...,None];ro=ro-.06*w;h=h-.04*w   # tyre tracks
        w=np.exp(-((X-c/RW)*RW/.243)**2)*(.4+dp);a*=(1-.12*w)[...,None]                                       # drip line
    wx=map_coordinates(e2,[(np.mgrid[:n,:n][0]+(w1-.5)*90)%n,(np.mgrid[:n,:n][1]+(w2-.5)*90)%n],order=1,mode='wrap')
    cr=np.clip(1-wx/1.6,0,1)*(cm>.60);a*=(1-.42*cr)[...,None];h=h-cr*.6
    for x0,y0,w0,h0 in((.30,.55,.10,.2),(.70,.12,.09,.14)):
        m=np.zeros((n,n));m[int(y0*n):int((y0+h0)*n),int(x0*n):int((x0+w0)*n)]=1;m=gf(m,1.5);a=a*(1-m*.12)[...,None];h=h+m*.1
    for x,w,y1,q in [(x,.15,1,q) for x,q in solid]+[(x,.14,.26,1.) for x in dash]:
        m=((np.abs(X-x/RW)<w/2/RW)&(np.arange(n)[:,None]/n<y1)).astype(float);m=gf(m,.7)*np.clip((wear-.27)*7,0,1)*q;a=mix(a,C(.86,.85,.80),m*.92);ro=ro-.12*m;h=h+m*.08
    dust=np.clip(np.maximum((edge[0]-X*RW)/(edge[0]*.8),(X*RW-RW+edge[1])/(edge[1]*.8)),0,1)*(.45+.9*du);a=mix(a,C(.60,.53,.42),np.clip(dust,0,1)*.85)
    if maps:save(nm,a,h,ro,strength=2.0)
    else:Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(f'{O}/{nm}.png')
asphalt('road',13.5,[4.15,7.65,11.15],[(2.4,1.),(12.9,.85)],[5.9,9.4],(1.9,.75),True)      # u = 0 is the outer (left) edge
asphalt('road3',12.6,[2.6,6.2,9.8],[(.75,1.),(11.9,.9)],[4.4,8.0],(.7,.6),False,1.04)       # new Saraighat bridge
asphalt('road2',10.,[3.15,6.75],[(1.3,.9),(8.9,.85)],[4.95],(1.1,.9),False)                 # two lanes
asphalt('roadt',7.6,[1.95,5.55],[(.35,.7)],[3.75],(.5,.5),False,.86)                         # old truss bridge
# --- side roads and lanes
n=512
for nm,base in(('side',C(.44,.425,.40)),('lane',C(.50,.46,.40))):
    d,e,i=cells(n,14000);big=fbm(n,2.4,1);X=np.broadcast_to((np.arange(n)+.5)/n,(n,n));a=np.ones((n,n,1))*base*(.86+.28*big)[...,None]*(.90+.2*rng.random(14000)[i])[...,None]
    ed=np.clip((.09+.08*fbm(n,1.8,3)-np.minimum(X,1-X))/.05,0,1);a=mix(a,C(.55,.48,.37),ed)
    if nm=='side':
        m=((np.abs(X-.5)<.012)&(np.arange(n)[:,None]<n*.45))*np.clip((fbm(n,1.4,5)-.36)*6,0,1);a=mix(a,C(.62,.61,.57),gf(m,.7))
    save(nm,a,np.clip(1-d/3,0,1)*.4+fbm(n,1,6)*.4,.9-.1*big,strength=2)
# --- grass and soil
n=1024;f1=fbm(n,2,2);f2=fbm(n,.9,10);bl=gf(rng.normal(size=(n,n)),(2.6,.7),mode='wrap');bl2=gf(rng.normal(size=(n,n)),(.7,2.6),mode='wrap');s=np.maximum(bl/bl.std(),bl2/bl2.std());s=np.clip(.45+s*.22,0,1)
a=mix(np.ones((n,n,1))*C(.12,.145,.055),C(.31,.36,.15),s);a=mix(a,C(.55,.47,.28),np.clip((f1-.42)*2.4,0,.75)*s);save('grass',a,s*.8+f2*.3,.95,strength=2.2)
d,e,i=cells(n,9000);st=np.clip(1-d/5,0,1)*(rng.random(9000)[i]>.72);a=np.ones((n,n,1))*C(.56,.47,.35)*(.70+.5*f1+.25*(f2-.5))[...,None];a=mix(a,C(.62,.57,.50),st);save('dirt',a,f2*.5+f1*.6+st*.5,.95,strength=2.4)
# --- plaster facades: 4x4 windows on 12.8 m
class Pt:
    def __init__(s,w,h,al,ro=.9):s.a=np.ones((h,w,3))*al;s.h=np.full((h,w),.5);s.r=np.full((h,w),ro);s.w=w;s.H=h
    def R(s,x,y,w,h,c=None,z=None,r=None):
        q=np.s_[max(0,int(y)):max(0,int(y+h)),max(0,int(x)):max(0,int(x+w))]
        if c is not None:s.a[q]=c
        if z is not None:s.h[q]=z
        if r is not None:s.r[q]=r
def grime(p,n,m=None):
    st=gf(rng.normal(size=(p.H,p.w)),(60,2.2),mode='wrap');st=np.clip(st/st.std()*.5,0,1);b=fbm(p.w,2.2,2,p.H)
    p.a*=(1-.20*st-.35*np.clip(b-.5,0,1))[...,None];p.a*=(1+.05*(rng.random((p.H,p.w))-.5))[...,None];p.h+=fbm(p.w,1.1,20,p.H)*.05
def window(p,x,y,w,h,grill):
    p.R(x-7,y-7,w+14,h+14,C(.80,.78,.73),.56);p.R(x,y,w,h,None,.12,.12)
    g=np.linspace(0,1,int(h))[:,None,None];dk=rng.uniform(.5,1);p.a[int(y):int(y+h),int(x):int(x+w)]=(C(.20,.25,.29)*(1-g)+C(.045,.055,.06)*g)*dk
    if rng.random()<.45:cw=w*rng.uniform(.2,.45);p.R(x,y,cw,h,rng.choice([[.45,.22,.16],[.50,.46,.36],[.18,.30,.34]])*np.ones(3),.14,.6)
    fr=C(.30,.19,.11) if rng.random()<.5 else C(.62,.62,.60)
    for k in(0,.5,1):p.R(x+k*(w-8),y,8,h,fr,.3,.5)
    p.R(x,y,w,7,fr,.3,.5);p.R(x,y+h-7,w,7,fr,.3,.5);p.R(x,y+h*.3,w,5,fr,.28,.5)
    if grill:
        for k in range(1,9):p.R(x+k*w/9,y,3,h,C(.16,.16,.17),.36,.5)
    p.R(x-14,y+h+7,w+28,10,C(.62,.60,.56),.85);p.R(x-18,y-34,w+36,14,C(.66,.64,.60),1.0);sh=p.a[int(y-20):int(y+26),int(x-18):int(x+w+18)];sh*=np.linspace(.45,1,len(sh))[:,None,None]
for nm in('flats','house'):
    p=Pt(1024,1024,C(.80,.79,.77))
    for r in range(4):
        y=r*256;p.R(0,y,1024,12,C(.66,.65,.62),.8)
        if nm=='flats':p.R(0,y,18,256,C(.70,.69,.67),.7);p.R(512,y,18,256,C(.70,.69,.67),.7)
        for c in range(4):
            x=c*256
            if nm=='flats' and (c+r)%2==0:   # balcony with door and rail
                p.R(x+40,y+40,180,212,C(.26,.25,.24),.08,.8);window(p,x+60,y+70,64,150,False);p.R(x+140,y+64,64,186,C(.24,.13,.07),.16,.6)
                for k in range(15):p.R(x+32+k*13,y+168,4,78,C(.25,.25,.26),.7,.5)
                p.R(x+28,y+160,204,9,C(.33,.33,.34),.8,.4);p.R(x+24,y+240,212,16,C(.72,.70,.66),1)
                if rng.random()<.6:
                    for k in range(4):p.R(x+50+k*40,y+172,26,rng.integers(34,60),rng.uniform(.25,.7,3),.6,.95)
            else:
                window(p,x+66,y+70,124,116,rng.random()<.6)
                if nm=='flats' and rng.random()<.45:p.R(x+200,y+190,46,34,C(.74,.74,.72),.9,.5);p.R(x+206,y+196,24,22,C(.2,.2,.2),.7,.6)
        if nm=='flats':p.R(236,y,9,256,C(.45,.44,.42),.9,.5)
    grime(p,1024);save(nm,p.a,p.h,p.r,strength=3.2)
# --- shop row: keep the lettered boards, add relief
im=np.asarray(Image.open(O+'/shop.png').convert('RGB').resize((2048,512),Image.LANCZOS)).astype(float)/255;p=Pt(2048,512,1.);p.a=im**1.15
p.h[:]=.6;p.r[:]=.85
for i in range(4):
    x=i*512;p.R(x+12,16,488,124,None,.95,.35)
    if i%3==1:
        yy=np.arange(156,512);p.h[156:512,x+28:x+484]=(.3+.14*np.abs(np.sin(yy*np.pi/20)))[:,None];p.r[156:512,x+28:x+484]=.42
        p.a[156:512,x+28:x+484]*=(.62+.3*fbm(456,2,2,356))[...,None]
    else:
        g=np.linspace(.38,.8,356)[:,None,None];p.a[156:512,x+28:x+484]*=g;p.R(x+28,156,456,356,None,.1,.6);p.R(x+44,408,424,104,None,.5,.6)
grime(p,0);save('shop',p.a,p.h,p.r,strength=3)
# --- concrete, tin roof, bark
n=512;b=fbm(n,2,2);f=fbm(n,.9,8);pit=(fbm(n,.5,40)>.74)*1.;st=gf(rng.normal(size=(n,n)),(50,2),mode='wrap');st=np.clip(st/st.std()*.4,0,1)
save('concrete',np.ones((n,n,1))*C(.86,.85,.82)*(.72+.42*b+.1*(f-.5)-.22*st-.15*pit)[...,None],f*.3-pit*.4+.4,.92-.1*b,strength=1.6)
x=np.arange(n);w=.5+.5*np.sin(x/n*2*np.pi*12);h=np.broadcast_to(w,(n,n)).copy();rust=np.clip((fbm(n,2.1,2)-.52)*5,0,1)*(.5+f*.8)
sh=((np.arange(n)%256)<4)[:,None]*1.;a=mix(np.ones((n,n,1))*C(.88,.88,.88)*(.8+.3*b)[...,None],C(.42,.22,.11),np.clip(rust,0,.85));a*=(1-.4*sh)[...,None]*np.ones((n,n,1));save('tin',a,h-sh*.3,.42+.45*np.clip(rust,0,1),.35*(1-np.clip(rust,0,1)),strength=6)
bk=gf(rng.normal(size=(n,n)),(14,1.6),mode='wrap');bk=np.clip(.5+bk/bk.std()*.25,0,1);save('bark',mix(np.ones((n,n,1))*C(.13,.10,.075),C(.40,.33,.26),bk),bk,.95,strength=4)
Image.fromarray((np.dstack([fbm(512,2,2),fbm(512,1.6,4),fbm(512,2.6,1)])*255).astype('u1')).save(O+'/noise.png')
# --- foliage cards (alpha): leaf cluster, palm frond, banana leaf, grass tuft
def leaf(dr,x,y,L,W,an,c):
    t=np.linspace(0,1,9);w=W*np.sin(np.pi*t**.8)**.9;ca,sa=np.cos(an),np.sin(an);px=x+t*L*ca;py=y+t*L*sa
    l=[(a-k*sa,b+k*ca) for a,b,k in zip(px,py,w)];r=[(a+k*sa,b-k*ca) for a,b,k in zip(px,py,w)]
    dr.polygon(l+r[::-1],fill=tuple(int(v) for v in c)+(255,));dr.polygon(r+list(zip(px,py))[::-1],fill=tuple(int(v*.82) for v in c)+(255,));dr.line(list(zip(px,py)),fill=tuple(int(min(255,v*1.35)) for v in c)+(255,),width=2)
def fin(im,nm,bg,s):
    im=im.resize((s,s*im.height//im.width),Image.LANCZOS);A=np.asarray(im).astype(float);al=A[...,3:]/255;w=gf(al,(6,6,0))+1e-4;fill=gf(A[...,:3]*al,(6,6,0))/w;fill=np.where(w>.01,fill,C(*bg))
    A[...,:3]=np.where(al>.6,A[...,:3],fill);Image.fromarray(A.astype('u1'),'RGBA').save(f'{O}/{nm}.png')
im=Image.new('RGBA',(1024,1024),(0,0,0,0));dr=ImageDraw.Draw(im)
for k in range(9):
    a=rng.uniform(0,6.28);dr.line([(512,512),(512+400*np.cos(a),512+400*np.sin(a))],fill=(70,55,38,255),width=7)
for k in range(330):
    r=420*np.sqrt(rng.random());a=rng.uniform(0,6.28);sh=.45+.55*k/330;leaf(dr,512+r*np.cos(a),512+r*np.sin(a),rng.uniform(46,84),rng.uniform(10,16),a+rng.normal(0,.9),C(88,116,58)*sh*rng.uniform(.8,1.2)+C(rng.uniform(0,16),0,0))
fin(im,'leaf',(48,68,22),512)
im=Image.new('RGBA',(512,1024),(0,0,0,0));dr=ImageDraw.Draw(im)
for s in(-1,1):
    for k in range(64):
        y=1010-k*15.4;L=235*np.sin(np.pi*min(.97,.14+k/64*.86))**.6;c=C(92,122,40)*rng.uniform(.7,1.15);leaf(dr,256,y,L,7.5,(-.42 if s>0 else np.pi+.42)+rng.normal(0,.07),c)
dr.line([(256,1024),(256,20)],fill=(150,150,80,255),width=9);fin(im,'palm',(70,95,30),256)
im=Image.new('RGBA',(512,1024),(0,0,0,0));dr=ImageDraw.Draw(im);y=np.arange(0,1024,4)
pr=[230*np.sin(np.pi*min(.985,max(.03,v/1024)))**.45 for v in y];dr.polygon([(256-w,v) for w,v in zip(pr,y)]+[(256+w,v) for w,v in zip(pr,y)][::-1],fill=(104,142,44,255))
for k in range(150):v=rng.integers(20,1000);s=rng.choice([-1,1]);c=rng.uniform(.75,1.15);dr.line([(256,v),(256+s*240,v-60)],fill=(int(104*c),int(142*c),int(44*c),255),width=int(rng.integers(2,8)))
for k in range(16):v=rng.integers(120,960);s=rng.choice([-1,1]);dr.polygon([(256+s*60,v-12),(256+s*250,v-74),(256+s*250,v-48)],fill=(0,0,0,0))
dr.line([(256,1024),(256,10)],fill=(176,190,96,255),width=13);fin(im,'banana',(100,138,44),256)
im=Image.new('RGBA',(1024,512),(0,0,0,0));dr=ImageDraw.Draw(im)
for k in range(230):
    x=rng.uniform(60,964);H=rng.uniform(150,470)*(1-.45*abs(x-512)/512);b=rng.normal(0,70);w=rng.uniform(4,8);c=C(112,134,58)*rng.uniform(.7,1.2)+C(rng.uniform(0,40),rng.uniform(0,18),0)
    dr.polygon([(x-w,512),(x+w,512),(x+b*.4+w*.6,512-H*.6),(x+b,512-H),(x+b*.4-w*.6,512-H*.6)],fill=tuple(int(v) for v in c)+(255,))
fin(im,'tuft',(92,114,44),512)
# --- highway furniture. image x = up the profile, image y = along the road
def stripes(w,h_,L,seg,k0,k1,dirt):
    y=np.arange(h_)[:,None]/h_*L;x=np.arange(w)[None]/w;s=np.broadcast_to((np.floor(y/seg)%2),(h_,w));s=gf(s,(1.,0),mode='wrap');b=fbm(w,2,2,h_);f=fbm(w,.9,6,h_);wr=np.clip((b-.60)*6,0,1)
    a=mix(np.ones((h_,w,1))*C(*k0),C(*k1),s);a=mix(a,C(.55,.53,.49),wr*.7);st=gf(rng.normal(size=(h_,w)),(1.6,w*.12),mode='wrap');st=np.clip(st/st.std()*.5,0,1);a*=(1-.30*st)[...,None];low=np.clip(1-np.minimum(x,1-x)/.13,0,1);a=mix(a,C(.52,.45,.35),np.broadcast_to(low,(h_,w))*(.35+dirt*f));return a*(.90+.2*f)[...,None],f*.3
a,h=stripes(256,1024,4.,.5,(.10,.10,.10),(.85,.84,.80),.6);save('jersey',a,h,.85,strength=1.2)
a,h=stripes(128,512,4.,.5,(.12,.12,.12),(.84,.83,.78),.9);save('kerb',a,h,.9,strength=1.2)
def alpha(nm,a,al):Image.fromarray((np.clip(np.dstack([a,al]),0,1)*255+.5).astype('u1'),'RGBA').save(f'{O}/{nm}.png')
w=128;hh=512;x=np.arange(w)[None]/w;y=np.arange(hh)[:,None];al=np.broadcast_to(((y%(hh/16))<9),(hh,w))|np.broadcast_to((np.abs(x-.08)<.035)|(np.abs(x-.80)<.035),(hh,w));alpha('fence',np.ones((hh,w,3))*(.75+.3*fbm(w,2,2,hh))[...,None],al*1.)
w=256;hh=512;x=np.arange(w)[None]/w;y=np.arange(hh)[:,None]/hh;fr=(np.minimum(y%.5,.5-y%.5)<.012)|(np.abs(x-.03)<.03)|(np.abs(x-.985)<.02);b=fbm(w,2.2,1,hh);st=np.clip(gf(rng.normal(size=(hh,w)),(3,40),mode='wrap')*18+.4,0,1)
tn=np.where(y<.5,1.,.93);a=np.ones((hh,w,1))*C(.36,.60,.47)*(tn*(.82+.3*b)*(1-.18*st))[...,None];a=mix(a,C(.62,.70,.62),np.clip(.35-np.broadcast_to(x,(hh,w)),0,.35));a=mix(a,C(.70,.70,.66),np.broadcast_to(fr,(hh,w))*1.);save('panel',a,np.broadcast_to(fr,(hh,w))*.5+b*.05,np.where(fr,.5,.30),strength=1.5)
# --- curtain wall and bare brick
p=Pt(512,512,C(.55,.62,.66),.10)
for r in range(4):
    for c in range(8):g=np.linspace(1,.72,128)[:,None,None];p.a[r*128:(r+1)*128,c*64:(c+1)*64]=C(.60,.70,.74)*rng.uniform(.62,1.12)*g
    p.R(0,r*128,512,20,C(.42,.46,.48),.6,.35);p.R(0,r*128+20,512,4,C(.72,.73,.73),.8,.4)
for c in range(8):p.R(c*64,0,5,512,C(.72,.73,.73),.8,.4)
p.a*=(.88+.24*fbm(512,2,2))[...,None];save('glassw',p.a,p.h,p.r,.0,strength=2)
n=512;y,x=np.mgrid[:n,:n];ro_=(y//16);xx=(x+(ro_%2)*16)%32;mo=(y%16<2)|(xx<2);k=rng.random((32,17))[ro_%32,((x+(ro_%2)*16)//32)%17];a=np.ones((n,n,1))*C(.56,.28,.19)*(.7+.45*k)[...,None];a=mix(a,C(.62,.59,.54),mo*1.);a*=(.8+.4*fbm(n,2,2))[...,None];save('brick',a,(~mo)*.5+fbm(n,1,8)*.2,.93,strength=2.)
# --- worn road paint (alpha)
def paint(nm,im,cols,k=.24):
    A=np.asarray(im).astype(float)/255;w=fbm(A.shape[1],1.5,4,A.shape[0]);al=np.zeros(A.shape[:2]);a=np.ones(A.shape[:2]+(3,))*C(*cols[0])
    for q,c in enumerate(cols):m=A[...,q];a=mix(a,C(*c),m);al=np.maximum(al,m)
    alpha(nm,a*(.85+.3*w)[...,None],al*np.clip((w-k)*7,0,.92))
from PIL import ImageFont
def txt(rows):   # letters are stretched along the road, as painted ones are
    im=Image.new('RGB',(1024,1024),(255,0,0));F=ImageFont.load_default(150)
    for j,r in enumerate(rows):
        for c in range(3):
            l=Image.new('L',(400,170),0);ImageDraw.Draw(l).text((200,85),r,fill=255,font=F,anchor='mm',stroke_width=5);l=l.crop(l.getbbox()).resize((230 if len(r)>2 else 150,int(760/len(rows))),Image.LANCZOS);x=170+c*340-l.width//2;y=int(1024*(j+.5)/len(rows)-l.height/2);im.paste(Image.composite(Image.new('RGB',l.size,(0,255,0)),im.crop((x,y,x+l.width,y+l.height)),l),(x,y))
    return im.resize((512,512),Image.LANCZOS)
paint('slow60',txt(['60']),[(.68,.17,.18),(.80,.77,.73)]);paint('slow1',txt(['GO']),[(.68,.17,.18),(.80,.77,.73)]);paint('slow',txt(['GO','SLOW']),[(.68,.17,.18),(.80,.77,.73)])
im=Image.new('RGB',(256,256));ImageDraw.Draw(im).rectangle((0,0,255,26),fill=(255,0,0));paint('bars',im,[(.86,.62,.16)],.2);paint('barsw',im,[(.86,.85,.80)],.2)
im=Image.new('RGB',(512,512));dr=ImageDraw.Draw(im)
for k in range(-2,4):dr.line([(0,k*256),(512,k*256+512)],fill=(255,0,0),width=20);dr.line([(512,k*256),(0,k*256+512)],fill=(255,0,0),width=20)
paint('hatch',im,[(.84,.72,.50)],.22);im=Image.new('RGB',(512,512));dr=ImageDraw.Draw(im)
for k in range(-2,3):dr.line([(20,k*256+230),(256,k*256),(492,k*256+230)],fill=(255,0,0),width=44)
for x in(8,503):dr.line([(x,0),(x,512)],fill=(255,0,0),width=16)
paint('gore',im,[(.86,.85,.80)],.2)
# --- green shade net
n=256;b=fbm(n,2.2,1);f=gf(rng.normal(size=(n,n)),(14,1.2),mode='wrap');f=f/f.std();alpha('net',np.ones((n,n,1))*C(.05,.23,.18)*(.7+.5*b+.12*f)[...,None],np.where((fbm(n,.4,30)>.27),1.,0.))
# --- laced steel members (battens between two channels), and a flat colour for joints
w=128;hh=512;im=Image.new('L',(w*2,hh*2));dr=ImageDraw.Draw(im)
for k in range(-1,9):y=k*128;dr.line([(20,y),(236,y+64)],fill=255,width=15);dr.line([(236,y+64),(20,y+128)],fill=255,width=15)
dr.rectangle((0,0,34,hh*2),fill=255);dr.rectangle((221,0,255,hh*2),fill=255);al=np.asarray(im.resize((w,hh),Image.LANCZOS))/255.;b=fbm(w,2,2,hh);r_=np.clip((b-.60)*5,0,1);alpha('lace',mix(np.ones((hh,w,1))*C(.70,.71,.70)*(.82+.32*b)[...,None],C(.40,.27,.18),r_*.7),al)
print('pbr textures ok')
# --- clean front of hospitals, offices and the campus: 4 bays x 4 floors, wide aluminium windows
p=Pt(1024,1024,C(.90,.895,.88))
for r in range(4):
    y=r*256;p.R(0,y,1024,14,C(.80,.79,.77),.8)
    for c in range(4):
        x=c*256;p.R(x+26,y+58,204,10,C(.84,.83,.81),1.);p.R(x+34,y+72,188,112,C(.80,.81,.82),.4,.4);p.R(x+28,y+186,200,8,C(.82,.81,.79),.95)
        for k in range(3):
            q=rng.uniform(.75,1.25);a_,b_,g_=y+78,y+178,np.linspace(1.35,.8,100)[:,None,None];p.R(x+40+k*61,a_,55,100,C(.07,.10,.13),.12,.12);p.a[a_:b_,x+40+k*61:x+95+k*61]=C(.085,.12,.155)*q*g_
            if rng.random()<.35:p.a[a_:a_+int(rng.integers(26,90)),x+40+k*61:x+95+k*61]=C(.52,.52,.50)*rng.uniform(.5,.9)   # blinds
        if rng.random()<.3:p.R(x+92,y+204,52,34,C(.80,.80,.78),1.,.5);p.R(x+99,y+209,26,24,C(.25,.25,.25),.8,.6)
p.a*=(1.-.12*np.clip(fbm(1024,2.2,2)-.45,0,1))[...,None];save('office',p.a,p.h,p.r,strength=2.6)
# --- one storey of a white South Indian temple tower, 3.2 m wide: mouldings, pilasters, niches with figures, eave, a row of small shrines
H_,W_t=768,1024;y,x=np.mgrid[:H_,:W_t];v=1-y/H_;h=np.full((H_,W_t),.30);px=x/W_t*8
def arch(cx,y0,w,hh,z,ring=0.):   # horseshoe shape standing on height y0 (0..1), centre cx in bays
    global h
    d=np.abs((px-cx+4)%8-4)/w;u=(v-y0)/hh;q=np.where(u<.45,d<1-.12*np.cos(u*7),(d**2+((u-.45)/.55)**2)<1)&(u>0);
    if ring:q2=np.where(u<.42,d<1-ring,(d**2+((u-.42)/.5)**2)<(1-ring)**2)&(u>0);h=np.where(q&~q2,z,h);return q2
    h=np.where(q,z,h);return q
for a,b,z in((0,.045,.62),(.045,.07,.38),(.07,.105,.56),(.105,.12,.36)):h=np.where((v>=a)&(v<b),z*(.85+.15*np.sin((v-a)/(b-a)*np.pi)),h)
for c in range(8):   # pilasters with capitals
    d=np.abs((px-c+4)%8-4);b_=(v>.12)&(v<.60);h=np.where(b_&(d<.085),.52+.05*np.cos(d/.085*1.5),h);h=np.where((v>.52)&(v<.60)&(d<.085+(v-.52)*1.2),.60,h);h=np.where((v>.30)&(v<.33)&(d<.11),.58,h)
for c in range(8):   # niches: figures in every other bay, plain slabs and pots in between
    m=c+.5
    if c%2==0:
        arch(m,.14,.27,.44,.50);i_=arch(m,.15,.27,.42,.50,.24);h=np.where(i_,.14,h)
        for cx,cy,rx,ry,z in((0,.25,.075,.10,.46),(0,.36,.055,.035,.50),(0,.40,.036,.036,.44),(-.085,.31,.03,.07,.40),(.085,.31,.03,.07,.40),(-.035,.19,.03,.06,.42),(.035,.19,.03,.06,.42)):
            e=((px-m-cx)/rx)**2+((v-cy)/ry)**2;h=np.maximum(h,np.where(e<1,z*np.sqrt(np.clip(1-e*.6,0,1)),0))
    else:
        d=np.abs(px-m);h=np.where((d<.20)&(v>.17)&(v<.50),.40,h);h=np.where((d<.14)&(v>.20)&(v<.47),.33,h);e=(d/.09)**2+((v-.32)/.07)**2;h=np.maximum(h,np.where(e<1,.46*np.sqrt(np.clip(1-e*.5,0,1)),0))
e=np.clip((v-.60)/.13,0,1);k=(v>=.60)&(v<.73);h=np.where(k,.98-.42*e**1.6,h);h=np.where((v>=.585)&(v<.60),.16,h)   # the drooping eave
for c in range(16):
    d=np.abs((px-c/2-.25+4)%8-4);r_=np.hypot(d/.11,(v-.655)/.045);h=np.where(k&(r_<1),1.02-.25*(r_<.55),h)
h=np.where((v>=.73)&(v<.765),.50,h);h=np.where(v>=.765,.10,h)
for c in range(8):   # little shrines along the top
    if c%2:arch(c+.5,.765,.30,.215,.56);i_=arch(c+.5,.775,.28,.18,.60,.30);h=np.where(i_,.34,h);e=((px-c-.5)/.07)**2+((v-.835)/.045)**2;h=np.maximum(h,np.where(e<1,.52,0))
    else:
        d=np.abs(px-c-.5);h=np.where((d<.24)&(v>.765)&(v<.86),.52,h);h=np.where((d<.10)&(v>.775)&(v<.85),.26,h);h=np.where((d<.30)&(v>=.855)&(v<.875),.66,h);r_=np.hypot(d/.23,(v-.875)/.085);h=np.where((v>=.875)&(r_<1),.60*np.sqrt(np.clip(1.15-r_,0,1)),h);h=np.where((v>.95)&(d<.03),.5,h)
h=gf(h,1.1,mode=('nearest','wrap'))+.02*fbm(1024,1.,8)[:H_,:W_t];ca=np.clip(gf(h,14,mode=('nearest','wrap'))-h,0,1);dr=gf(rng.normal(size=(H_,W_t)),(40,2.),mode='wrap');dr=np.clip(dr/dr.std()*.5,0,1)
a=np.ones((H_,W_t,1))*C(.955,.95,.925)*(1-.55*np.clip(ca*3.2,0,1)-.09*dr)[...,None];a=mix(a,C(.52,.53,.50),np.clip(ca*2.0-.05,0,.55));save('carved',a,h,.82,strength=5.,cav=8)
# --- lime-washed plaster, 1 tile = 4 m: nearly white, soft patches, faint streaks below the edges
n=512;a_,b_=fbm(n,2.2,2),fbm(n,1.2,10);dr=gf(rng.normal(size=(n,n)),(60,2.2),mode='wrap');dr=np.clip(dr/dr.std()*.5-.1,0,1);k=np.clip((a_-.52)*3,0,1)
save('plaster',np.ones((n,n,1))*C(.94,.935,.915)*(.93+.10*b_-.10*k*(.4+.6*dr)-.05*dr)[...,None],.5+.10*a_+.05*b_,.88,strength=1.2)
n=256;x=np.arange(n)[None];y=np.arange(n)[:,None];al=np.broadcast_to((x%32)<4,(n,n))|np.broadcast_to((y%32)<4,(n,n));alpha('mesh',np.ones((n,n,3))*(.80+.2*fbm(n,2,3))[...,None],al*1.)   # welded mesh, eight cells across
