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
# --- asphalt, 1 tile = 9.4 m wide x 12 m long
n=1024;d,e,i=cells(n,42000);tone=rng.random(42000)[i];big=fbm(n,2.4,1);fine=fbm(n,.8,8)
h=np.clip(1-d/4,0,1)*.35+fine*.3;a=mix(np.ones((n,n,1))*C(.135,.135,.14),C(.27,.26,.25),np.clip(tone*1.3-.35,0,1)*np.clip(1-d/3.5,0,1))
a*=(.78+.5*big)[...,None];u=(np.arange(n)+.5)/n;X=np.broadcast_to(u,(n,n));ro=.88-.12*fine
for c in(.18,.37,.62,.81):w=np.exp(-((X-c)/.035)**2);a*=(1-.20*w)[...,None];ro=ro-.12*w;h=h-.05*w     # tyre polish
for c in(.275,.715):w=np.exp(-((X-c)/.03)**2)*(.4+fbm(n,2,2));a*=(1-.28*w)[...,None]                 # oil line
_,e2,_=cells(n,26);wx=map_coordinates(e2,[(np.mgrid[:n,:n][0]+(fbm(n,2,3)-.5)*90)%n,(np.mgrid[:n,:n][1]+(fbm(n,2,3)-.5)*90)%n],order=1,mode='wrap')
cr=np.clip(1-wx/2.2,0,1)*(fbm(n,2.2,1)>.56);a*=(1-.75*cr)[...,None];h=h-cr*.8
for x0,y0,w0,h0 in((.42,.55,.17,.2),(.08,.1,.13,.12)):    # repair patches
    m=np.zeros((n,n));m[int(y0*n):int((y0+h0)*n),int(x0*n):int((x0+w0)*n)]=1;m=gf(m,1.5);a=a*(1-m*.33)[...,None];h=h+m*.12
wear=fbm(n,1.6,4)
def line(x,w,y0=0,y1=1):
    global a,ro,h
    m=((np.abs(X-x)<w/2)&(np.arange(n)[:,None]/n>=y0)&(np.arange(n)[:,None]/n<y1)).astype(float);m=gf(m,.8)*np.clip((wear-.30)*7,0,1);a=mix(a,C(.70,.69,.64),m*.9);ro=ro-.2*m;h=h+m*.08
line(.075,.016);line(.955,.016);line(.505,.014,0,.36)
dust=np.clip(np.maximum(1-X/.06,1-(1-X)/.035),0,1)*(.5+fbm(n,1.8,3));a=mix(a,C(.36,.31,.24),np.clip(dust,0,1)*.85)
save('road',a,h,ro,strength=2.6)
# --- side roads and lanes
n=512
for nm,base in(('side',C(.22,.22,.22)),('lane',C(.38,.36,.33))):
    d,e,i=cells(n,14000);big=fbm(n,2.4,1);X=np.broadcast_to((np.arange(n)+.5)/n,(n,n));a=np.ones((n,n,1))*base*(.65+.7*big)[...,None]*(.8+.4*rng.random(14000)[i])[...,None]
    ed=np.clip((.09+.08*fbm(n,1.8,3)-np.minimum(X,1-X))/.05,0,1);a=mix(a,C(.36,.32,.23),ed)
    if nm=='side':
        m=((np.abs(X-.5)<.012)&(np.arange(n)[:,None]<n*.45))*np.clip((fbm(n,1.4,5)-.36)*6,0,1);a=mix(a,C(.62,.61,.57),gf(m,.7))
    save(nm,a,np.clip(1-d/3,0,1)*.4+fbm(n,1,6)*.4,.9-.1*big,strength=2)
# --- grass and soil
n=1024;f1=fbm(n,2,2);f2=fbm(n,.9,10);bl=gf(rng.normal(size=(n,n)),(2.6,.7),mode='wrap');bl2=gf(rng.normal(size=(n,n)),(.7,2.6),mode='wrap');s=np.maximum(bl/bl.std(),bl2/bl2.std());s=np.clip(.45+s*.22,0,1)
a=mix(np.ones((n,n,1))*C(.065,.105,.025),C(.25,.33,.09),s);a=mix(a,C(.36,.33,.16),np.clip((f1-.5)*2.2,0,.6)*s);save('grass',a,s*.8+f2*.3,.95,strength=2.2)
d,e,i=cells(n,9000);st=np.clip(1-d/5,0,1)*(rng.random(9000)[i]>.72);a=np.ones((n,n,1))*C(.40,.32,.22)*(.65+.6*f1+.25*(f2-.5))[...,None];a=mix(a,C(.46,.42,.37),st);save('dirt',a,f2*.5+f1*.6+st*.5,.95,strength=2.4)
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
    r=420*np.sqrt(rng.random());a=rng.uniform(0,6.28);sh=.45+.55*k/330;leaf(dr,512+r*np.cos(a),512+r*np.sin(a),rng.uniform(62,100),rng.uniform(13,20),a+rng.normal(0,.7),C(74,104,34)*sh*rng.uniform(.8,1.2)+C(rng.uniform(0,16),0,0))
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
    x=rng.uniform(60,964);H=rng.uniform(150,470)*(1-.45*abs(x-512)/512);b=rng.normal(0,70);w=rng.uniform(4,8);c=C(86,116,44)*rng.uniform(.6,1.15)+C(rng.uniform(0,34),rng.uniform(0,14),0)
    dr.polygon([(x-w,512),(x+w,512),(x+b*.4+w*.6,512-H*.6),(x+b,512-H),(x+b*.4-w*.6,512-H*.6)],fill=tuple(int(v) for v in c)+(255,))
fin(im,'tuft',(84,100,38),512)
print('pbr textures ok')
