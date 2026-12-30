"""Scattered rubbish seen from above, for flat cut-out patches: four different scatters of about 3.6 m in one picture.
usage: python litter.py <out dir>"""
import sys,math,numpy as np
from PIL import Image,ImageDraw,ImageFilter
r=np.random.default_rng(5);SS=3;C=512*SS;W=Image.new('RGBA',(1024,1024))
def poly(d,x,y,n,a,b,rot,jit,col,edge=.72):
    t=np.linspace(0,math.tau,n+1)[:-1]+r.normal(0,.12,n);k=1+r.normal(0,jit,n);X=np.cos(t)*a*k;Y=np.sin(t)*b*k;c,s=math.cos(rot),math.sin(rot);P=[(x+(u*c-v*s)*SS,y+(u*s+v*c)*SS) for u,v in zip(X,Y)]
    d.polygon(P,fill=tuple(int(q*edge) for q in col)+(255,));P2=[(x+(px-x)*.86-SS*.6,y+(py-y)*.86-SS*.6) for px,py in P];d.polygon(P2,fill=col+(255,));return P
def rect(d,x,y,a,b,rot,col,edge=.7):
    c,s=math.cos(rot),math.sin(rot);f=lambda k,ox=0,oy=0:[(x+ox+((u*k)*c-(v*k)*s)*SS,y+oy+((u*k)*s+(v*k)*c)*SS) for u,v in((-a,-b),(a,-b),(a,b),(-a,b))];d.polygon(f(1),fill=tuple(int(q*edge) for q in col)+(255,));d.polygon(f(.84,-SS*.5,-SS*.5),fill=col+(255,));return f
BAG=[(226,226,222),(196,210,226),(70,70,74),(232,190,198),(214,214,150),(150,196,170),(236,236,236)];SACH=[(178,30,34),(196,170,60),(30,90,60),(200,200,206),(40,60,130),(206,96,30)]
for q in range(4):
    im=Image.new('RGBA',(C,C),(0,0,0,0));d=ImageDraw.Draw(im);k=[1.,.7,1.25,.5][q]
    pos=lambda:tuple((C/2+np.clip(r.normal(0,.21,2),-.44,.44)*C))
    for _ in range(int(150*k)):   # dry leaves and scraps
        x,y=pos();poly(d,x,y,6,r.uniform(3,8),r.uniform(1.6,3.6),r.uniform(0,6),.1,[(120,88,48),(94,70,42),(138,110,60),(84,86,48)][r.integers(4)],.7)
    for _ in range(int(62*k)):x,y=pos();rect(d,x,y,r.uniform(3,5),r.uniform(2,3.6),r.uniform(0,3),SACH[r.integers(6)])
    for _ in range(int(20*k)):   # crumpled plastic bags
        x,y=pos();c=BAG[r.integers(7)];P=poly(d,x,y,11,r.uniform(9,21),r.uniform(7,15),r.uniform(0,6),.24,c,.66)
        for _ in range(4):a,b=(P[r.integers(11)] for _ in 'ab');d.line([((a[0]+x)/2,(a[1]+y)/2),((b[0]+x)/2,(b[1]+y)/2)],fill=tuple(int(v*.78) for v in c)+(255,),width=SS)
    for _ in range(int(9*k)):   # bottles
        x,y=pos();t=r.uniform(0,3.1);c=[(170,196,206),(120,150,110),(190,200,200)][r.integers(3)];f=rect(d,x,y,13,4.6,t,c,.6);rect(d,x+math.cos(t)*15*SS,y+math.sin(t)*15*SS,3,2.4,t,[(40,70,160),(190,40,40),(230,230,230)][r.integers(3)])
    for _ in range(int(10*k)):x,y=pos();poly(d,x,y,10,6,5.4,0,.03,(224,218,206),.6);poly(d,x,y,9,3.6,3.2,0,.02,(150,120,90),.8)   # paper cups
    for _ in range(int(5*k)):   # newspaper
        x,y=pos();t=r.uniform(0,3.1);rect(d,x,y,r.uniform(16,27),r.uniform(12,18),t,(206,202,190),.74);c,s=math.cos(t),math.sin(t)
        for v in range(-9,10,4):d.line([(x+(-11*c-v*s)*SS,y+(-11*s+v*c)*SS),(x+(11*c-v*s)*SS,y+(11*s+v*c)*SS)],fill=(150,147,140,255),width=SS)
    for _ in range(int(5*k)):x,y=pos();poly(d,x,y,9,11,9,0,.06,(112,82,48),.6);poly(d,x,y,8,6,5,0,.05,(178,160,128),.8)   # coconut husks
    for _ in range(int(16*k)):x,y=pos();poly(d,x,y,6,r.uniform(3,9),r.uniform(3,7),0,.2,[(150,84,60),(128,122,112),(104,98,90)][r.integers(3)],.6)   # stones and brick
    W.paste(im.resize((512,512),Image.LANCZOS),(q%2*512,q//2*512))
a=np.asarray(W).astype(float);al=a[...,3]/255;rgb=np.asarray(W.convert('RGBa').filter(ImageFilter.GaussianBlur(5))).astype(float);bl=rgb[...,:3]/np.maximum(rgb[...,3:]/255,1e-3)   # colour runs out past the edges, no dark fringes
o=np.where((al>.5)[...,None],a[...,:3],np.where(rgb[...,3:]>1,bl,110));Image.fromarray(np.dstack([np.clip(o*.9,0,255),al*255]).astype('u1'),'RGBA').save(sys.argv[1]+'/litter.png');print('litter',(al>.5).mean())
