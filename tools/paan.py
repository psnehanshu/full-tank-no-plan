"""Paints the paan stains, 4 x 2 cells: spat on the ground above, run down a wall below.   python tools/paan.py game/assets/paan.png"""
import sys,numpy as np
from PIL import Image,ImageFilter
from scipy.ndimage import gaussian_filter,zoom
S=256;g=np.random.default_rng(5);Y,X=np.mgrid[0:S,0:S]/S*2-1;out=np.zeros((2*S,4*S,4))
def noise(s):n=gaussian_filter(g.standard_normal((S,S)),s,mode='wrap');return n/n.std()
def blob(cx,cy,r,wob,ax=1.,rot=0.):   # a pool with an uneven rim; > 0 inside
    c,s=np.cos(rot),np.sin(rot);u=((X-cx)*c+(Y-cy)*s)/ax;v=(-(X-cx)*s+(Y-cy)*c)*ax;a=np.arctan2(v,u);q=sum(g.normal(0,wob/k**.8)*np.cos(k*a+g.uniform(0,7)) for k in range(2,11));return 1-np.hypot(u,v)/(r*(1+q))
for i in range(8):
    wall=i>3;f=np.full((S,S),-1.);hx,hy=g.uniform(-.12,.12),-.45 if wall else g.uniform(-.12,.12);R=g.uniform(.20,.30) if wall else g.uniform(.24,.38);dr=g.uniform(0,6.3)
    for _ in range(3 if wall else 4):f=np.maximum(f,blob(hx+g.normal(0,R*.40),hy+g.normal(0,R*.30),R*g.uniform(.5,1),.10,g.uniform(1,1.35),dr)*R*4)
    for _ in range(90):   # spatter, thrown mostly one way
        d=R*(.7+abs(g.normal(0,.9)));a=dr+g.normal(0,.9 if not wall else 2.4);x,y=hx+d*np.cos(a),hy+d*np.sin(a)*(.7 if wall else 1)
        if max(abs(x),abs(y))<.88:f=np.maximum(f,blob(x,y,g.uniform(.008,.045)*(1.5-min(1.2,d)),.12,g.uniform(1,1.6),a)*.6)
    if wall:
        for _ in range(g.integers(5,10)):   # drips
            x=hx+g.normal(0,R*.55);L=g.uniform(.25,1.15);w=g.uniform(.010,.024);y0=hy;y1=min(.9,y0+L);t=np.clip((Y-y0)/(y1-y0),0,1);c=x+.012*np.sin(Y*9+g.uniform(0,6));inside=(Y>y0)&(Y<y1);k=1-np.abs(X-c)/(w*(1.25-.6*t));f=np.maximum(f,np.where(inside,k*.4,-1));f=np.maximum(f,blob(x+.012*np.sin(y1*9),y1,w*1.5,.05)*.4)
    e=np.clip(f*3.2+.12*noise(1.2)*(f>-.12)+.02,0,1);e*=np.clip((1-np.maximum(abs(X),abs(Y)))/.06,0,1);A=gaussian_filter(e,.7)
    depth=np.clip(gaussian_filter(np.clip(f,0,1),5)*2.2,0,1);rim=np.clip(gaussian_filter((f>0).astype(float),2.2),0,1);rim=np.exp(-((rim-.62)/.16)**2)   # dried darker at the edge
    n=noise(2.5)*.07+noise(9)*.10;l=np.clip(.80-.34*depth-.20*rim+n,.2,1.15);C=np.stack([l,l*(.92+.10*(1-depth)),l*(.92+.12*(1-depth))],-1)
    y,x=(i//4)*S,(i%4)*S;out[y:y+S,x:x+S,:3]=C;out[y:y+S,x:x+S,3]=A
out=np.clip(out,0,1);Image.fromarray((out*255).astype('uint8')).save(sys.argv[1])
