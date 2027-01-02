"""The streets of the old town, and wherever else houses stand wall to wall along AT Road: rows of narrow plots with shops below, flats above,
balconies, sun shades and signs.  FRONT says what the street-level photos show: from, to (stations), side, floors, how closed the row is,
how far back from the usual building line, and which kinds of house.  plots() puts them into world.py's list of houses, draw() builds them."""
import math,numpy as np,shapely
from types import SimpleNamespace as NSp
FRONT=[ # L towards Paltan Bazar on the left (north), R on the right
 (1000.5,1002.1,'L',2,4,.9,0,'t'),(1003.1,1005.2,'L',3,4,.95,0,'t'),(1005.3,1006.0,'L',2,3,.8,1.5,'t'),(1007.6,1008.7,'L',1,1,.7,0,'s'),(1009.,1010.2,'L',3,5,.9,0,'t'),(1010.3,1012.3,'L',2,4,.7,3,'t'),(1012.5,1017.,'L',2,5,.8,1.5,'t'),(1017.4,1019.2,'L',3,5,.8,2,'t'),(1019.3,1021.,'L',2,4,.7,3,'t'),(1022.1,1024.8,'L',3,5,.92,0,'t'),
 (1000.3,1001.8,'R',1,1,.5,1,'s'),(1002.,1003.7,'R',2,4,.9,0,'t'),(1004.,1006.2,'R',1,3,.6,2,'t'),(1008.6,1011.2,'R',3,5,.9,1,'t'),(1011.5,1012.3,'R',2,4,.8,1,'t'),(1013.6,1014.8,'R',1,2,.5,3,'s'),(1015.1,1017.,'R',3,5,.9,1,'m'),(1019.4,1021.9,'R',2,3,.85,2,'t'),(1022.,1024.8,'R',3,4,.85,1,'t'),
 (1025.6,1028.4,'L',3,5,.6,2,'t'),(1025.4,1028.,'R',2,4,.8,2,'t'),(1031.6,1034.2,'L',1,2,.6,3,'s'),(1031.4,1034.2,'R',2,4,.7,2,'t'),
 (1034.5,1037.6,'L',1,2,.85,0,'s'),(1034.3,1036.,'R',3,5,.95,0,'m'),(1036.1,1038.,'R',2,4,.9,0,'t'),(1038.,1043.9,'L',3,5,.97,0,'t'),(1038.1,1041.,'R',3,5,.97,0,'t'),(1041.2,1044.6,'R',1,1,.7,0,'s'),
 (1044.,1047.2,'L',3,5,.85,2,'m'),(1047.2,1050.2,'L',3,5,.95,0,'t'),(1052.6,1053.6,'L',2,3,.6,4,'t'),(1056.4,1059.,'L',2,4,.7,3,'m'),(1059.,1061.4,'L',2,4,.7,3,'t'),(1063.4,1065.6,'L',3,5,.9,1,'m'),(1065.7,1068.6,'L',2,3,.9,0,'m'),(1063.2,1065.,'R',4,5,.7,5,'m'),(1068.,1069.6,'R',2,3,.7,5,'m'),(1071.,1072.6,'L',1,2,.6,0,'s'),(1072.8,1075.,'L',2,3,.8,0,'t'),(1075.2,1077.,'L',1,1,.6,0,'s'),
 (1081.4,1082.5,'L',4,5,.9,2,'t'),(1083.,1087.4,'L',1,2,.55,0,'s'),(1087.6,1091.4,'L',2,3,.92,0,'t'),(1091.5,1092.6,'L',3,3,.95,0,'m'),(1093.4,1096.,'L',1,3,.8,0,'t'),(1097.6,1098.6,'L',1,2,.8,0,'s'),
 (1103.,1104.3,'R',3,3,.97,1,'t'),(1104.9,1105.5,'R',5,5,.95,1,'m'),(1107.1,1111.,'R',3,4,.95,0,'t'),(1106.5,1108.3,'L',1,1,.9,0,'s'),
 (1111.1,1113.9,'R',3,6,.97,0,'t'),(1113.9,1117.2,'R',3,5,.95,0,'t'),(1114.,1115.6,'L',2,3,.6,4,'t'),
 (1118.,1121.8,'L',3,5,.97,0,'t'),(1121.8,1123.2,'L',2,4,.5,4,'t'),(1123.2,1128.6,'L',3,5,.96,0,'t'),(1118.9,1122.,'R',3,6,.95,0,'t'),(1122.1,1123.8,'R',2,4,.6,4,'t'),(1123.8,1128.6,'R',3,5,.95,0,'t'),
 (1128.6,1132.3,'L',3,5,.97,0,'t'),(1128.6,1132.3,'R',3,5,.95,0,'t'),(1136.2,1140.8,'L',4,5,.97,0,'o'),(1136.4,1140.8,'R',4,5,.97,0,'o'),
 (1140.8,1144.4,'L',3,4,.98,0,'t'),(1140.8,1144.7,'R',3,5,.98,0,'t'),(1145.4,1151.2,'R',3,5,.97,0,'t'),(1149.5,1151.1,'L',4,4,.98,1,'t'),(1151.6,1155.8,'R',4,6,.9,5,'m'),
 (1158.2,1159.3,'R',3,5,.95,0,'t'),(1160.2,1162.,'R',4,6,.97,0,'m'),(1162.9,1166.3,'L',4,6,.98,0,'m'),(1162.9,1166.3,'R',4,6,.98,0,'t'),(1166.8,1171.,'L',3,5,.95,0,'m'),(1166.8,1171.,'R',3,5,.95,0,'t'),(1171.,1177.,'L',2,4,.85,1,'t'),(1171.,1177.,'R',2,4,.85,1,'t')]
CITY=[(1117.6,1200.)]                                 # paved up to the walls: nothing grows here
# walls: cream, ochre, pink, pale green, sky, grey cement, white, salmon, turquoise, weathered; o: the old blocks at Athgaon
WALL=np.array([[.93,.88,.74],[.90,.74,.42],[.90,.66,.62],[.72,.82,.66],[.66,.78,.86],[.70,.69,.66],[.95,.94,.91],[.92,.62,.46],[.52,.76,.74],[.80,.75,.66],[.86,.80,.52],[.78,.70,.80]])
OLD=np.array([[.66,.58,.48],[.58,.54,.48],[.62,.44,.36],[.74,.66,.52],[.56,.55,.53]]);TRIM=np.array([[.95,.94,.90],[.72,.22,.16],[.20,.40,.56],[.84,.60,.22],[.34,.46,.36],[.48,.45,.42]]);WALL=1-(1-WALL)*.52;OLD=1-(1-OLD)*.66;TRIM=1-(1-TRIM)*.62
GLASS=np.array([[.46,.60,.68],[.30,.36,.44],[.36,.55,.55],[.62,.66,.66]])
def spot(G,a,o):H,sta=G['H'],G['sta'];j=float(np.interp(a,sta,np.arange(H.n)));i=int(min(j,H.n-2));f=j-i;return H.X[i]*(1-f)+H.X[i+1]*f+H.L[i]*o
ADS=['hero','momo','legend','rhino','boat','','pitha','legend','tea','','astro','silk','legend','net','bihu','','chilli','legend','khorisa','tyre','','mosquito','legend','eyes','matri','','cruise','legend','paan','amb','','school','legend','hero']   # '': only the steel frame is left
def plots(G,own):   # own: ground that is taken
    r=np.random.default_rng(808);P_,sta,plot=G['P_'],G['sta'],G['plot'];lim={s:plot(s) for s in(1,-1)};rails=shapely.union_all([shapely.LineString(x) for x in P_['rails']]).buffer(8.5) if P_['rails'] else shapely.Polygon()
    ways=[]
    for X,ok,q,w,c in P_['roads']:
        e=np.flatnonzero(np.diff(np.r_[0,ok.astype(int),0]))
        for i,j in zip(e[::2],e[1::2]):
            if j-i>1:ways.append(shapely.LineString(X[i:j]).buffer(w/2+.9,cap_style='flat'))
    busy=shapely.union_all(ways+[own,rails]);shapely.prepare(busy);out=[]
    for a,b,sd,f0,f1,den,back,kind in FRONT:
        s=1 if sd=='L' else -1;t=a
        while t<b-.1:
            w=float(r.choice([5.2,7.,8.6,10.5,13.,16.],p=[.12,.25,.25,.2,.12,.06]))*(1.15 if kind=='m' else 1.);w=min(w,(b-t)*50);e=t+w/50;i=int(np.searchsorted(sta,(t+e)/2));i=min(i,G['H'].n-2)
            if r.random()<den and w>4.5:
                o=max(lim[s][i],lim[s][max(0,i-2)],lim[s][min(i+2,len(sta)-1)])+back+abs(r.normal(0,.5 if den>.9 else 1.2));d=float(r.uniform(8,15))
                for d_,o_ in((d,o),(8.,o),(6.,o),(8.,o+2.5),(7.,o+5)):
                    c=np.array([spot(G,x,s*y) for x,y in((t+.05/50,o_),(e-.05/50,o_),(e-.05/50,o_+d_),(t+.05/50,o_+d_))]);g=shapely.Polygon(c)
                    if g.is_valid and not busy.intersects(g) and G['samp'](G['river'],*c.T).max()<.1:break
                else:t+=.05;continue
                fl=int(r.integers(f0,f1+1));out.append(dict(c=c[[1,0,3,2]] if s<0 else c,pc=c.mean(0),ar=g.area,fl=fl,near=9.,i0=i,sd=s,ty='front',kind=kind,tc=np.ones(3),shop=True,sec=i//G['CH'],own=True))
                t=e+(0 if r.random()<.75 else r.uniform(.5,1.6)/50)
            else:t=e
    q=0;last=-9e9   # hoardings on the roofs, about every eighth house
    for w in sorted(out,key=lambda w:w['i0']):
        if w['fl']>=3 and w['i0']-last>7 and math.dist(w['c'][0],w['c'][1])>6 and r.random()<.3:w['ad']=ADS[q%len(ADS)];q+=1;last=w['i0']
    return out
def roofs(s):
    g=s.g
    for w in g.BL:
        if w['ty']!='front' or 'ad' not in w or not g.mine(w['sec']):continue
        A,B,D,E=w['c'];c=(A*.62+B*.38)*.52+(E*.62+D*.38)*.48;i=w['i0'];top=float(g.hz[i])+.06+3.55+(w['fl']-1)*3.25;yaw=math.atan2(*g.H.T[i][::-1]);x=NSp(p=c,l=g.H.L[i],t=g.H.T[i],z=top,yaw=yaw-math.pi/2,k=w['sec']);dep=math.dist(A,E);W=min(9.,dep-1.2);h=W*.64;z0=1.7+w['seed']%3*.5;col=(.34,.30,.27)
        for o in np.linspace(-W*.46,W*.46,4):
            s.box(x,o,.12,0,(.13,.13,z0+h),col,ob='bb');s.box(x,o,1.5,0,(.11,.11,z0+h*.55),col,ob='bb')
        for z in np.arange(.9,z0+h+.1,1.35):s.box(x,0,.12,z,(W,.09,.09),col,ob='bb')
        if w['ad']:s.board(x,0,-.05,z0,W,h,w['ad'],back=(w['ad'] if w['ad']=='legend' else {'hero':'momo','momo':'rhino','rhino':'boat','boat':'pitha','pitha':'tea','tea':'astro','astro':'silk','silk':'net','net':'bihu','bihu':'chilli','chilli':'khorisa','khorisa':'tyre','tyre':'mosquito','mosquito':'eyes','eyes':'matri','matri':'cruise','cruise':'paan','paan':'amb','amb':'school','school':'hero'}[w['ad']],(1,1,1)))
def blend(G):   # new rows in, mapped houses that stand in the same place out
    P_=G['P_'];return lambda own:_blend(P_,plots(G,own))
def _blend(P_,new):
    u=shapely.union_all([shapely.Polygon(b['c']).buffer(.4) for b in new]);shapely.prepare(u);n=len(P_['blds']);P_['blds']=[b for b in P_['blds'] if not u.intersects(shapely.Polygon(b['c']))];m=len(P_['blds']);P_['blds']+=new
    for k,b in enumerate(P_['blds']):b.setdefault('seed',k+5000)
    print('street fronts',len(new),'mapped houses they replace',n-m)
# ---------- one house: c[0] to c[1] is the front, from left to right as seen from the street
def quad(m,a,b,z0,z1,u=(0,0,1,1),c=(1,1,1)):m.add([[*a,z0],[*b,z0],[*b,z1],[*a,z1]],[[0,1,2],[0,2,3]],[[u[0],u[1]],[u[2],u[1]],[u[2],u[3]],[u[0],u[3]]],c)
def cell(i):r,q=divmod(i,8);e=.002;return (q/8+e/2,1-(r+1)/4+e,(q+1)/8-e/2,1-r/4-e)
def strip(i):r,q=divmod(i,4);return (q/4+.001,1-(r+13)/16+.002,(q+1)/4-.001,1-(r+12)/16-.002)
def draw(G,ch,co,w):   # ch: what one sees, co: plain walls to bump into
    r=np.random.default_rng(77+w['seed']);c=w['c'];boxm=G['boxm'];fl=w['fl'];kind=w['kind'];F=G['samp'](G['ter'],*c.T);b=float(F.min())-.5;z=float(w['z'] if 'z' in w else G['hz'][w['i0']])+.06;A,B,D,E=c;L=math.dist(A,B);t=(B-A)/L;n=np.array([t[1],-t[0]])
    dep=math.dist(A,E);yaw=math.atan2(t[1],t[0]);fh=3.25;g0=3.55;top=z+g0+(fl-1)*fh;at=lambda u,o:A+t*u*L+n*o
    tc=(OLD if kind=='o' else WALL)[r.integers(5 if kind=='o' else 12)]*r.uniform(.9,1.04);tr=TRIM[r.integers(6)];glass=kind=='m' and r.random()<.6 or kind=='t' and r.random()<.1
    if w.get('wall'):tc=np.array(w['wall'],float);glass=False
    if kind=='s' and fl==1:tc=np.array([[.62,.60,.56],[.80,.72,.55],[.55,.62,.58],[.70,.52,.42]][r.integers(4)])
    mat='glassw' if glass else 'office' if kind=='m' and r.random()<.5 else 'flats' if fl>=3 else 'house';wc=tuple(GLASS[r.integers(4)]) if glass else tuple(tc)
    # ground floor: one shop beside the other
    k=max(1,round(L/4.));p=r.permutation(24)[:k] if k<=24 else r.integers(0,24,k)
    for i in range(k):quad(ch['fronts'],at(i/k,0),at((i+1)/k,0),z-.02,z+g0,cell(int(p[i])))
    quad(ch['slab'],A+n*.02,B+n*.02,b,z-.02,(0,0,1,1),(.5,.48,.45))
    for x,y in((B,D),(D,E),(E,A)):m=max(1,round(math.dist(x,y)/3.2));quad(ch['house' if fl<3 else 'flats'] if fl>1 else ch['slab'],x,y,b,z+g0,(0,0,m/4,.25),tuple(tc*.92))
    H=top
    if fl>1:
        for j,(x,y) in enumerate(((A,B),(B,D),(D,E),(E,A))):m=max(1,round(math.dist(x,y)/3.2));o=r.integers(4)/4;quad(ch[mat if j==0 or not glass else 'flats'],x,y,z+g0,top,(o,0,o+m/4,(fl-1)*fh/12.8),wc if j==0 else tuple(tc))
    for x,y in((A,B),(B,D),(D,E),(E,A)):quad(co,x,y,b,top)
    # roof, and what stands on it
    shed=fl==1 or (kind in'to' and r.random()<.28)
    if shed:
        q=np.array([at(-.03,1.3),at(1.03,1.3),B+(D-B)*1.03+t*.3,A+(E-A)*1.03-t*.3]);h=np.array([.0,.0,1.,1.])+top+(.02 if fl==1 else 2.2);T=ch['tin'];col=tuple(np.array([[.58,.34,.28],[.70,.70,.69],[.52,.44,.38],[.40,.50,.58],[.36,.50,.42]])[r.integers(5)]);T.add(np.c_[q,h],[[0,1,2],[0,2,3]],[[0,0],[L/2.4,0],[L/2.4,2.4],[0,2.4]],col);T.add(np.c_[q,h-.05],[[0,2,1],[0,3,2]],[[0,0],[L/2.4,0],[L/2.4,2.4],[0,2.4]],tuple(.5*np.array(col)))
        if fl>1:
            for u in np.linspace(.03,.97,max(2,int(L/3.4)+1)):boxm(ch['plain'],[*at(u,-.15),top+1.1],(.1,.1,2.3),yaw,(.36,.33,.30))
        else:quad(ch['slab'],D,E,top,top+1.,(0,0,1,1),tuple(tc))
    ch['slab'].add(np.c_[c,np.full(4,top)],[[0,1,2],[0,2,3]],None,(.60,.58,.54))
    if fl>1:
        ph=.95
        for x,y in((A,B),(B,D),(D,E),(E,A)):quad(ch['slab'],x,y,top,top+ph,(0,0,2,.4),tuple(tr if r.random()<.3 else tc))
        for x,y in((A,B),(D,E)):quad(ch['slab'],y,x,top,top+ph,(0,0,2,.4),tuple(tc*.8))
        for _ in range(r.integers(1,3)):q=at(r.uniform(.15,.85),-r.uniform(2,max(2.1,dep-2)));boxm(ch['plain'],[*q,top+1.15],(1.15,1.15,1.35),yaw+r.uniform(-.3,.3),((.10,.10,.11),(.10,.10,.11),(.75,.74,.70))[r.integers(3)]);boxm(ch['plain'],[*q,top+.25],(1.3,1.3,.5),yaw,(.5,.48,.45))
        if r.random()<.45:q=at(r.uniform(.2,.8),-dep*.6);boxm(ch['slab'],[*q,top+1.35],(min(3.4,L*.5),3.,2.7),yaw,tuple(tc*.95))   # stair head
    # front of the upper floors
    if fl>1:
        st=r.random() if not glass else 2
        if kind=='o':st=r.uniform(0,.6)
        for f in range(1,fl):
            h=z+g0+(f-1)*fh
            if st<.5:   # balconies
                v0,v1=((0,1),(0,.55),(.45,1),(.05,.95))[int(st*8)%4];e=1.05;mid=at((v0+v1)/2,e/2);wd=(v1-v0)*L;boxm(ch['slab'],[*mid,h-.02],(wd,e,.16),yaw,tuple(tc*.85));col=tuple(tr if st<.3 else tc*.97);boxm(ch['slab'],[*at((v0+v1)/2,e-.06),h+.5],(wd,.10,.92),yaw,col)
                for v in(v0,v1):boxm(ch['slab'],[*at(v+(.06/L if v==v0 else -.06/L),e/2),h+.5],(.10,e,.92),yaw,col)
                if kind=='o' or st<.2:
                    for v in np.linspace(v0,v1,max(2,int(wd/3.4)+1)):boxm(ch['plain'],[*at(np.clip(v,.1/L,1-.1/L),e-.1),h+fh/2],(.16,.16,fh),yaw,tuple(tc*.8))
            elif st<.85:boxm(ch['slab'],[*at(.5,.28),h+2.45],(L*.98,.56,.09),yaw,tuple(tr));boxm(ch['slab'],[*at(.5,.05),h-.1],(L,.12,.3),yaw,tuple(tc*.8))   # sun shades
            elif st<1.5:boxm(ch['slab'],[*at(.5,.10),h-.12],(L,.22,.42),yaw,tuple(tr))
            for _ in range(r.integers(0,3)):boxm(ch['plain'],[*at(r.uniform(.1,.9),.25),h+.75],(.85,.34,.58),yaw,(.82,.82,.80))   # air conditioners
        if st>=.85 and not glass:
            for v in np.linspace(.01,.99,max(2,int(L/4)+1)):boxm(ch['slab'],[*at(v,.14),(z+g0+top)/2+.3],(.34,.30,top-z-g0+.6),yaw,tuple(tr))
        if glass:
            for v in(.012,.988):boxm(ch['slab'],[*at(v,.12),(z+g0+top)/2+.4],(.4,.3,top-z-g0+.9),yaw,tuple(tr))
            boxm(ch['slab'],[*at(.5,.12),top+.4],(L,.3,1.1),yaw,tuple(tr))
        # signs on the wall, and one that sticks out over the footpath
        out=1.16 if st<.5 else .62
        for f in range(1,min(fl,4)):
            if r.random()<(.8 if f==1 else .32):
                wd=min(L*.92,r.uniform(3.6,8.));hh=wd/8*r.uniform(1.,1.25);u=r.uniform(wd/2/L,1-wd/2/L) if wd<L else .5;h=z+g0+(f-1)*fh+(.0 if st<.5 else -.12);d=t*wd/2;q=at(u,out);quad(ch['fronts'],q-d,q+d,h,h+hh,strip(int(r.integers(16))));boxm(ch['plain'],[*at(u,out-.07),h+hh/2],(wd+.06,.1,hh+.06),yaw,(.16,.16,.17))
        if r.random()<.5 and fl>2:
            v=(.03,.97)[int(r.integers(2))];l=min(r.uniform(3.,5.5),(fl-1)*fh-.4);ww=l/7.;q0,q1=at(v,.15),at(v,.15+ww);h=z+g0+.3;U=strip(int(r.integers(16)));m=ch['fronts']   # written upwards
            for s in(1,-1):
                p0,p1=(q0,q1) if s>0 else (q1,q0);m.add([[*p0,h],[*p1,h],[*p1,h+l],[*p0,h+l]],[[0,1,2],[0,2,3]],[[U[0],U[3]],[U[0],U[1]],[U[2],U[1]],[U[2],U[3]]],(1,1,1))
    # awning over the shops
    a=r.random()
    if a<.62:
        col=((.16,.32,.60),(.62,.18,.14),(.24,.44,.30),(.60,.58,.55),(.72,.50,.20))[int(r.integers(5))];e=r.uniform(.9,1.7);q=[at(.01,.05),at(.99,.05),at(.99,e),at(.01,e)];h=[z+g0-.72+.05,z+g0-.72+.05,z+g0-1.05,z+g0-1.05];V=np.c_[q,h];M=ch['tin'];uv=[[0,0],[L/2.4,0],[L/2.4,.5],[0,.5]];M.add(V,[[0,1,2],[0,2,3]],uv,col);M.add(V,[[0,2,1],[0,3,2]],uv,tuple(.55*np.array(col)))
    elif a<.8:boxm(ch['slab'],[*at(.5,.55),z+g0+.02],(L,1.1,.14),yaw,tuple(tc*.8))
