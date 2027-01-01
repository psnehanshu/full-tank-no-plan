"""The people on the two-wheelers, made from Microsoft's Rocketbox avatars (MIT licence, see game/assets/people-LICENSE.txt):
seated, hands on the grips, with helmets, and a small skeleton so they can fall off.
usage: people.py <Microsoft-Rocketbox/Assets/Avatars/Adults> <out dir> [kinds]   -> people.glb, people.png, people_n.png
All but the riders of the Speed 400 and the Ntorq and those of the same bikes in the traffic; those are made with the kinds "met tri nto" in another directory and saved as assets/more/riders.glb
Written with y forward, x right, z up."""
import bpy,bmesh,sys,math,colorsys,numpy as np
from mathutils import Vector
from PIL import Image,ImageFilter
from scipy.ndimage import distance_transform_edt
SRC,OUT=sys.argv[1:3];KINDS=sys.argv[3:]
AV={'m014':'Male_Adult_08','m017':'Male_Adult_09','m012':'Male_Adult_14','m019':'Male_Adult_16','f005':'Female_Adult_05','f008':'Female_Adult_08'};CELL=list(AV)
TONE={'m014':(.70,.62,.56),'m017':(.74,.67,.60),'m012':(.55,.50,.48),'m019':(.66,.58,.52),'f005':(.80,.73,.67),'f008':(.76,.69,.63)}
# ---- one picture for everybody: 4 x 2 cells, each a 512 body over a 256 head; the last two cells are other shirts
def hsv(a):
    mx,mn=a.max(-1),a.min(-1);d=np.maximum(mx-mn,1e-6);r,g,b=a[...,0],a[...,1],a[...,2]
    h=np.where(mx==r,((g-b)/d)%6,np.where(mx==g,(b-r)/d+2,(r-g)/d+4))*60;return h,(mx-mn)/np.maximum(mx,1e-6),mx
def soft(m,r=1.2):return np.asarray(Image.fromarray((np.clip(m,0,1)*255).astype('uint8')).filter(ImageFilter.GaussianBlur(r)),float)[...,None]/255
def load(c,k,n):return np.asarray(Image.open(f'{SRC}/{AV[c]}/Textures/{c}_{k}.tga').convert('RGB').resize((n,n),Image.LANCZOS),float)/255
def hair(a,c):   # fair hair turns black
    if c not in('m014','m019'):return a
    y,x=np.mgrid[:256,:256]/256.;u=np.abs(x-.5);m=(y<np.where(u<(.175 if c=='m019' else .20),.16 if c=='m019' else .135,.44)).astype(float);m[(np.abs(u-.255)<.045)&(np.abs(y-.35)<.085)]=0;m=soft(m,3);l=a.mean(-1,keepdims=True)
    return a*(1-m)+np.clip(l*np.array([.34,.27,.23])*(.62 if c=='m019' else 1.),0,1)*m
def fill(a,ref):   # no black gaps between the pieces, they would bleed in at a distance
    i=distance_transform_edt(ref.max(-1)<.03,return_distances=False,return_indices=True);return a[i[0],i[1]]
C=np.zeros((1536,2048,3));N=np.zeros((1536,2048,3));N[:]=(.5,.5,1)
def cell(i,c,shirt=None):
    x,y=i%4*512,i//4*768;b=load(c,'body_color',512);raw=b.copy();h,s,v=hsv(b);sk=soft(np.clip((h-7)/4,0,1)*np.clip((31-h)/4,0,1)*np.clip((s-.20)/.08,0,1)*np.clip((v-.30)/.1,0,1));b=b*(1-sk)+b*np.array(TONE[c])*sk
    if shirt is not None:
        m=soft((h>185)&(h<235)&(s>.10)&(v>.36)) if c=='m014' else soft((s<.26)&(v>.16)&(sk[...,0]<.3));l=b.mean(-1,keepdims=True);b=b*(1-m)+np.clip(l*np.array(shirt),0,1)*m
    C[y:y+512,x:x+512]=fill(b,raw);N[y:y+512,x:x+512]=load(c,'body_normal',512);d=hair(load(c,'head_color',256),c);C[y+512:y+768,x:x+256]=fill(d*np.array(TONE[c]),d);N[y+512:y+768,x:x+256]=load(c,'head_normal',256)
for i,c in enumerate(CELL):cell(i,c)
cell(6,'m014',(1.22,1.19,1.12));cell(7,'m012',(1.05,.40,.38))
for a,n in((C,'people'),(N,'people_n')):Image.fromarray((np.clip(a,0,1)*255).astype('uint8')).save(f'{OUT}/{n}.png')
# ---- posing
A=lambda *v:np.array(v,float);nz=lambda v:v/np.linalg.norm(v)
def rx(t):c,s=math.cos(t),math.sin(t);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def rz(t):c,s=math.cos(t),math.sin(t);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def about(u,t):u=nz(u);K=np.array([[0,-u[2],u[1]],[u[2],0,-u[0]],[-u[1],u[0],0]]);return np.eye(3)+math.sin(t)*K+(1-math.cos(t))*K@K
def swing(a,b):
    a,b=nz(a),nz(b);v=np.cross(a,b);c=a@b
    return np.eye(3) if np.linalg.norm(v)<1e-8 else about(v,math.atan2(np.linalg.norm(v),c))
def ik(a,t,l1,l2,hint):   # where the knee or elbow goes
    d=t-a;L=min(np.linalg.norm(d),(l1+l2)*.997);d=nz(d);x=(l1*l1-l2*l2+L*L)/(2*L);h=hint-d*(hint@d);return a+d*x+nz(h)*math.sqrt(max(0,l1*l1-x*x)),a+d*L
r=math.radians
POSE={'bike':dict(seat=(-.24,.845),lean=(r(-16),r(2),r(10),r(17),r(6),r(2)),hand=(.325,.285,1.045),hd=(-.10,.90,-.42),foot=(.165,.03,.40),toe=r(4),kn=.10),
      'scoot':dict(seat=(-.30,.795),lean=(r(-14),r(0),r(7),r(13),r(5),r(2)),hand=(.305,.285,1.03),hd=(-.10,.92,-.38),foot=(.115,.17,.385),toe=r(0),kn=.12),
      'met':dict(seat=(-.375,.772),lean=(r(-15),r(1),r(8),r(13),r(5),r(3)),hand=(.345,.165,1.107),hd=(.30,.87,-.38),foot=(.255,.000,.385),toe=r(6),kn=.50),   # the player's motorcycle: low seat, wide bars, feet forward, and a heavy man
      'tri':dict(seat=(-.350,.806),lean=(r(-9),r(5),r(10),r(13),r(1),r(-2)),hand=(.325,.210,1.026),hd=(.34,.86,-.38),foot=(.222,-.272,.425),toe=r(-4),kn=.36),   # Speed 400: pegs further back, leaning forward a little
      'nto':dict(seat=(-.245,.768),lean=(r(-14),r(1),r(7),r(12),r(4),r(2)),hand=(.288,.362,1.057),hd=(.30,.88,-.36),foot=(.112,.125,.362),toe=r(0),kn=.30),   # Ntorq: feet on the floorboard
      'drv':dict(seat=(0,.36),lean=(r(-10),r(3),r(8),r(11),r(4),r(2)),hand=(.27,.435,.665),hd=(-.12,.92,-.36),foot=(.17,.43,.10),toe=r(0),kn=.22),
      'sit':dict(seat=(0,.36),lean=(r(-14),r(2),r(6),r(9),r(5),r(3)),hand=None,foot=(.115,.40,.095),toe=r(0),kn=.10),
      'pill':dict(seat=(-.60,.875),lean=(r(-12),r(2),r(9),r(14),r(6),r(3)),hand=None,foot=(.185,-.40,.485),toe=r(6),kn=.30)}
DN=(.235,.015,-.515,(-.05,.10,-1),(1,.12,.05))   # wrist from the shoulder's height, where the fingers point, where the back of the hand faces
ARM=[dict(L=DN,R=DN),dict(L=DN,R=(.10,.27,-.24,(-.55,.45,.70),(.75,.35,.35))),dict(L=(.12,.20,-.30,(-.98,.16,-.05),(.1,.95,.2)),R=(.12,.23,-.33,(-.98,.16,.02),(.1,.95,.2))),dict(L=DN,R=(.17,.02,.02,(-.25,.30,.92),(.9,-.2,.2))),dict(L=(.235,-.05,-.505,(-.05,-.05,-1),(1,.1,0)),R=(.235,.10,-.50,(-.05,.28,-1),(1,.12,.05))),dict(L=(.10,.24,-.32,(-.8,.55,.10),(.3,.5,.75)),R=DN)]
def upright(a,k):   # somebody standing: waiting, on the phone, arms folded
    h=a['h'];p=h['Bip01 Pelvis'];f=h['Bip01 R Foot'];return dict(stand=1,arm=ARM[k],seat=(0,p[2]-.105-.012),lean=(r(1),r(1),r(0),r(-1),r(3),r(2 if k!=1 else 16)),foot=(abs(f[0])*(1.15 if k%2 else 1.),f[1]-p[1],f[2]),toe=0,kn=.1)
JO=['pelvis','chest','head','uaL','faL','uaR','faR','thL','caL','thR','caR'];EX=['top','haL','haR','foL','foR']
def joint(n):   # which of the eleven joints follows which of the avatar's eighty bones
    n=n.replace('Bip01 ','');s=n[0] if n[:2] in('L ','R ') else '';q=n[2:] if s else n
    if n=='Pelvis':return {'pelvis':1}
    if n=='Spine':return {'pelvis':.55,'chest':.45}
    if n=='Spine1':return {'pelvis':.2,'chest':.8}
    if n=='Spine2' or q=='Clavicle':return {'chest':1}
    if n=='Neck':return {'chest':.5,'head':.5}
    if s and q.startswith(('UpperArm','UpArm')):return {'ua'+s:1}
    if s and q.startswith(('Fore','Hand','Finger')):return {'fa'+s:1}
    if s and q.startswith('Thigh'):return {'th'+s:1}
    if s and q.startswith(('Calf','Foot','Toe')):return {'ca'+s:1}
    return {'head':1}
def avatar(c,ratio=.62):
    bpy.ops.wm.fbx_import(filepath=f'{SRC}/{AV[c]}/Export/{AV[c]}.fbx');new=list(bpy.context.selected_objects);arm=next(o for o in bpy.data.objects if o.type=='ARMATURE' and o.name.startswith('Bip01') and not o.get('done'));o=next(x for x in arm.children if x.type=='MESH')
    F=np.diag([-1,-1,1]);T=lambda v,m:F@np.array(m@v);h={b.name:T(b.head_local,arm.matrix_world) for b in arm.data.bones};par={b.name:b.parent and b.parent.name for b in arm.data.bones}
    e=(h['Bip01 LEye']+h['Bip01 REye'])/2;hc=e+A(0,-.082,.022)
    bm=bmesh.new();bm.from_mesh(o.data);bm.transform(o.matrix_world);bm.transform(__import__('mathutils').Matrix.Rotation(math.pi,4,'Z'))
    names=[m.name.split('.')[0][5:] for m in o.data.materials];kill=[f for f in bm.faces if names[f.material_index]=='opacity']
    bmesh.ops.delete(bm,geom=kill,context='FACES');me=bpy.data.meshes.new(c);bm.to_mesh(me);bm.free();p=bpy.data.objects.new(c,me);bpy.context.scene.collection.objects.link(p)
    for m in o.data.materials:me.materials.append(m)
    for g in o.vertex_groups:p.vertex_groups.new(name=g.name)
    m=p.modifiers.new('d','DECIMATE');m.ratio=ratio;m2=bpy.data.meshes.new_from_object(p.evaluated_get(bpy.context.evaluated_depsgraph_get()));p.modifiers.clear();p.data=m2
    G=[g.name for g in p.vertex_groups];W=np.zeros((len(m2.vertices),len(G)))
    for v in m2.vertices:
        for g in v.groups:W[v.index,g.group]=g.weight
    W/=np.maximum(W.sum(1,keepdims=True),1e-9);V=np.array([v.co[:] for v in m2.vertices]);FA=[tuple(f.vertices) for f in m2.polygons];mi=np.array([names[f.material_index]=='head' for f in m2.polygons]);uv=m2.uv_layers[0].data;UV=[[tuple(uv[l].uv) for l in f.loop_indices] for f in m2.polygons]
    for x in {o,arm,p,*new}:bpy.data.objects.remove(x)
    return dict(c=c,h=h,par=par,G=G,W=W,V=V,F=FA,head=mi,UV=UV,hc=hc)
def litres(a,V):   # volume inside the surface
    T=np.array([(f[0],f[i],f[i+1]) for f in a['F'] for i in range(1,len(f)-1)]);p=V[T]-a['V'].mean(0);return abs(np.einsum('ij,ij->i',p[:,0],np.cross(p[:,1],p[:,2])).sum()/6)*1000
def waist(a,V,cloth=.011):   # a tape round the belly and the back at its widest, under the shirt, in metres
    from scipy.spatial import ConvexHull
    h=a['h'];z0,z1=h['Bip01 Pelvis'][2],h['Bip01 Neck'][2];T=sum(a['W'][:,i] for i,g in enumerate(a['G']) if g[6:] in('Pelvis','Spine','Spine1','Spine2'));best=0
    E=np.array(sorted({tuple(sorted((f[i],f[i-1]))) for f in a['F'] for i in range(len(f))}));E=E[(T[E]>.6).all(1)];P,Q=V[E[:,0]],V[E[:,1]]
    for u in np.arange(.12,.42,.03):
        z=z0+(z1-z0)*u;m=(P[:,2]-z)*(Q[:,2]-z)<0;t=((z-P[m,2])/(Q[m,2]-P[m,2]))[:,None];best=max(best,ConvexHull((P[m]+(Q[m]-P[m])*t)[:,:2]).area-math.tau*cloth)   # in the plane "area" is the length round it
    return best
def heavy(a,bmi):   # the same person with more weight: mostly belly and waist, less towards hands and feet. Solved for the volume that the added kilograms take up
    h,V0=a['h'],a['V'];B=lambda n:h['Bip01 '+n];tall=np.ptp(V0[:,2]);w=lambda *k:sum(a['W'][:,i] for i,g in enumerate(a['G']) if any(g[6:]==q or g[6:-1]==q for q in k))
    z0,z1=B('Pelvis')[2],B('Neck')[2];u=(V0[:,2]-z0)/(z1-z0);yc=B('Pelvis')[1]+(B('Neck')[1]-B('Pelvis')[1])*np.clip(u,0,1)
    #         height  sides front back: how much wider
    K=np.array([(-.50,.26,.06,.34),(-.20,.34,.06,.40),(-.08,.40,.06,.36),(.02,.56,.26,.34),(.12,.72,.80,.34),(.22,.76,1.50,.32),(.32,.68,1.95,.30),(.42,.52,1.80,.28),(.53,.38,1.20,.27),(.66,.28,.58,.26),(.86,.18,.18,.20),(1.05,.12,.10,.12)]);q=[np.interp(u,K[:,0],K[:,i]) for i in(1,2,3)]
    D=w('Pelvis','Spine','Spine1','Spine2','L Clavicle','R Clavicle')[:,None]*np.stack([V0[:,0]*q[0],(V0[:,1]-yc)*np.where(V0[:,1]>yc,q[1],q[2]),-.02*np.exp(-((u-.34)/.14)**2)*(V0[:,1]>yc)],1)
    for s in 'LR':
        for n,m,k0,k1 in(('UpperArm','Forearm',.36,.32),('Forearm','Hand',.30,.06),('Thigh','Calf',.36,.24),('Calf','Foot',.24,.06)):
            p,d=B(f'{s} {n}'),B(f'{s} {m}')-B(f'{s} {n}');l=np.linalg.norm(d);d=d/l;v=V0-p;t=v@d;D+=w(f'{s} {n}')[:,None]*(v-t[:,None]*d)*(k0+(k1-k0)*np.clip(t/l,0,1))[:,None]
    v=V0-B('Neck');v[:,2]=0;D+=w('Neck')[:,None]*v*.24;goal=litres(a,V0)+(bmi-23.5)*tall**2/.94   # the avatars are of normal build; fat weighs .9 kg a litre, with some muscle .94
    lo,hi=0,2.5
    for _ in range(30):k=(lo+hi)/2;lo,hi=(k,hi) if litres(a,V0+D*k)<goal else (lo,k)
    print(f'height {tall:.2f} m, body mass index {bmi}: {bmi*tall**2:.0f} kg, waist {waist(a,V0)*100:.0f} -> {waist(a,V0+D*k)*100:.0f} cm, factor {k:.2f}');return dict(a,V=V0+D*k)
def pose(a,P,more=0):   # more: leans further forward until the hands reach the grips
    h,par=a['h'],a['par'];R={};H={};B=lambda n:'Bip01 '+n;l0,l1,l2,l3,l4,l5=P['lean'];sy,sz=P['seat'];l0,l1,l2,l3,sy=l0+more*.3,l1+more*.25,l2+more*.25,l3+more*.2,sy+more*.10
    def fk(n,Rn):
        q=par[n];R[n]=Rn;H[n]=H[q]+R[q]@(h[n]-h[q])
    R[B('Pelvis')]=rx(-l0);H[B('Pelvis')]=A(0,sy,sz+.105)
    for n,t in(('Spine',l1),('Spine1',l2),('Spine2',l3),('Neck',l4),('Head',l5)):fk(B(n),rx(-t))
    for s,S in(('L',-1),('R',1)):
        b=lambda n:B(f'{s} {n}')
        fk(b('Clavicle'),rz(S*r(7))@R[B('Spine2')]);sh=H[b('Clavicle')]+R[b('Clavicle')]@(h[b('UpperArm')]-h[b('Clavicle')])
        i,p,m,w=(h[b(k)] for k in('Finger1','Finger4','Finger2','Hand'));d0=nz(m-w);n0=nz(np.cross(i-p,d0))*(-S)   # out of the back of the hand
        if n0@A(0,0,1)<-.2:n0=-n0
        if P.get('stand'):   # on foot: arms hanging, or one hand busy
            hx,hy,hz_,dd,uu=P['arm'][s];d=nz(A(S*dd[0],*dd[1:]));up=nz(A(S*uu[0],*uu[1:]));wr=A(S*hx,hy,h[b('UpperArm')][2]+hz_);hint=A(S*.30,-1.,-.1);curl=(r(22),r(26),r(18)) if hz_<-.4 else (r(48),r(50),r(30))
        elif P['hand']:d=nz(A(S*P['hd'][0],*P['hd'][1:]));up=nz(A(0,.42,.90));wr=A(S*P['hand'][0],*P['hand'][1:])-d*.078+up*.026;hint=A(S*.55,-.25,-.8);curl=(r(52),r(62),r(38))
        else:d=nz(A(-S*.22,.93,-.12));up=nz(A(S*.25,.12,1));wr=A(S*.150,sy+.20,sz+.200);hint=A(S*.8,-.55,-.35);curl=(r(14),r(16),r(10))
        up=nz(up-d*(up@d));F0=np.array([d0,nz(n0-d0*(n0@d0)),np.cross(d0,nz(n0-d0*(n0@d0)))]).T;F1=np.array([d,up,np.cross(d,up)]).T;RH=F1@F0.T
        if P.get('hand') and more<r(30) and np.linalg.norm(wr-sh)>.975*(np.linalg.norm(h[b('Forearm')]-h[b('UpperArm')])+np.linalg.norm(w-h[b('Forearm')])):return pose(a,P,more+r(2))
        el,wr=ik(sh,wr,np.linalg.norm(h[b('Forearm')]-h[b('UpperArm')]),np.linalg.norm(w-h[b('Forearm')]),hint);Rc=R[b('Clavicle')]
        R[b('UpperArm')]=swing(Rc@(h[b('Forearm')]-h[b('UpperArm')]),el-sh)@Rc;H[b('UpperArm')]=sh;R[b('Forearm')]=swing(R[b('UpperArm')]@(w-h[b('Forearm')]),wr-el)@R[b('UpperArm')];H[b('Forearm')]=el;R[b('Hand')]=RH;H[b('Hand')]=wr
        ax=nz(np.cross(d,up))   # bending towards the palm turns the finger from d towards -up
        if (about(ax,.1)@d)@up>0:ax=-ax
        for f in range(5):
            t=0
            for k,(j,q) in enumerate(zip((f'Finger{f}',f'Finger{f}1',f'Finger{f}2'),curl)):
                if b(j) in h:t+=q*(.35 if f==0 else 1);fk(b(j),about(ax,t)@RH)
        hp=H[B('Pelvis')]+R[B('Pelvis')]@(h[b('Thigh')]-h[B('Pelvis')]);fo=A(S*P['foot'][0],*P['foot'][1:]);kn,fo=ik(hp,fo,np.linalg.norm(h[b('Calf')]-h[b('Thigh')]),np.linalg.norm(h[b('Foot')]-h[b('Calf')]),A(S*P['kn'],1,.35) if not P.get('stand') else A(S*.12,1,0))
        Rp=R[B('Pelvis')];R[b('Thigh')]=swing(Rp@(h[b('Calf')]-h[b('Thigh')]),kn-hp)@Rp;H[b('Thigh')]=hp;R[b('Calf')]=swing(R[b('Thigh')]@(h[b('Foot')]-h[b('Calf')]),fo-kn)@R[b('Thigh')];H[b('Calf')]=kn;R[b('Foot')]=rz(-S*r(9))@rx(-P['toe']);H[b('Foot')]=fo
    todo=[n for n in h if n not in R]
    while todo:
        for n in todo[:]:
            if par[n] in R:fk(n,R[par[n]]);todo.remove(n)
    V=np.zeros_like(a['V'])
    for k,n in enumerate(a['G']):
        if n in R:V+=a['W'][:,k:k+1]*((a['V']-h[n])@R[n].T+H[n])
    hd=B('Head');return V,(lambda p:R[hd]@(p-h[hd])+H[hd]),R[hd],{k:H[B(n)] for k,n in dict(pelvis='Pelvis',chest='Spine2',head='Head',uaL='L UpperArm',faL='L Forearm',uaR='R UpperArm',faR='R Forearm',thL='L Thigh',caL='L Calf',thR='R Thigh',caR='R Calf',haL='L Finger2',haR='R Finger2',foL='L Foot',foR='R Foot').items()}
# ---- helmets, round the head as it stands in the avatar
def shell(full):
    V=[];F=[];M=[];az=32;E=np.r_[np.linspace(-50,60,19),70,80] if full else np.r_[np.linspace(-34,60,17),70,80]
    def pt(a,e,k=0):
        ca,sa,ce,se=math.cos(a),math.sin(a),math.cos(e),math.sin(e);x,y,z=sa*ce,ca*ce,se;n=2.35;q=(abs(x/.128)**n+abs(y/(.158 if y>0 else .150))**n+abs(z/(.137 if z>0 else .165))**n)**(-1/n)+k;p=A(x*q,y*q,z*q)
        if full and e<0:p[1]+=.030*max(0,ca)**2*min(1,-e/.45);p[0]*=1-.10*min(1,-e/.8)*max(0,ca)   # chin bar
        return p
    def add(ks,m):F.append(ks[::-1]);M.append(m)   # listed as seen from inside
    def grid(rows,cols,k,m,flip=False):
        o=len(V);V.extend(pt(a,e,k) for e in rows for a in cols);n=len(cols)
        for i in range(len(rows)-1):
            for j in range(n-1):q=(o+i*n+j,o+i*n+j+1,o+i*n+n+j+1,o+i*n+n+j);add(q[::-1] if flip else q,m if not callable(m) else m(i,j))
        return o
    ring=[i*math.tau/az for i in range(az+1)];Er=[r(e) for e in E]
    if full:
        vis=lambda a,e:abs((a+math.pi)%math.tau-math.pi)<r(64) and r(-17)<e<r(25)
        grid(Er,ring,0,lambda i,j:'glass' if vis((ring[j]+ring[j+1])/2,(Er[i]+Er[i+1])/2) else 'dark' if i==0 else 'helmet');grid([Er[-1],r(89.9)],ring,0,'helmet');grid([Er[0],Er[0]-.02],ring,-.03,'dark')
        grid([r(-19),r(27)],[r(-66),r(-64)],.003,'dark');grid([r(-19),r(27)],[r(64),r(66)],.003,'dark');grid([r(25),r(28)],[r(q) for q in range(-66,67,12)],.0035,'dark');grid([r(-20),r(-17)],[r(q) for q in range(-66,67,12)],.0035,'dark')
        for s in(-1,1):grid([r(-2),r(8)],[r(s*72-5),r(s*72),r(s*72+5)],.006,'dark')   # hinge
    else:
        op=lambda a,e:abs((a+math.pi)%math.tau-math.pi)<r(72) and e<r(24)
        for k,m,fl in((0,'helmet',False),(-.014,'dark',True)):
            o=len(V);V.extend(pt(a,e,k) for e in Er for a in ring);n=az+1
            for i in range(len(Er)-1):
                for j in range(az):
                    if not op((ring[j]+ring[j+1])/2,(Er[i]+Er[i+1])/2):q=(o+i*n+j,o+i*n+j+1,o+i*n+n+j+1,o+i*n+n+j);add(q[::-1] if fl else q,m)
        grid([Er[-1],r(89.9)],ring,0,'helmet');co=[r(q) for q in range(-60,61,10)]
        for k0,k1,e0,e1,m in((.001,.052,24,17,'dark'),(.001,.052,22.5,15.5,'dark')):   # peak
            o=len(V);V.extend(pt(a,r(e0),k0) for a in co);V.extend(pt(a,r(e1),k0+(k1-k0)*max(.05,math.cos(a*1.35))) for a in co);n=len(co)
            for j in range(n-1):q=(o+j,o+j+1,o+n+j+1,o+n+j);add(q if e0<24 else q[::-1],m)
        st=[(-.118,.012,-.055),(-.100,.030,-.105),(-.05,.050,-.142),(0,.058,-.150),(.05,.050,-.142),(.100,.030,-.105),(.118,.012,-.055)];o=len(V)
        for p in st:V.extend((A(*p)+A(0,.010,0),A(*p)-A(0,.010,0)))
        for j in range(len(st)-1):q=(o+2*j,o+2*j+1,o+2*j+3,o+2*j+2);add(q,'dark');add(q[::-1],'dark')
    return np.array(V),F,M
bpy.ops.wm.read_factory_settings(use_empty=True);SC=bpy.context.scene.collection;MT={n:bpy.data.materials.new(n) for n in('people','helmet','glass','dark')};LIST=list(MT)
AVS={c:avatar(c) for c in CELL};LOW={c:avatar(c,.34) for c in CELL};FAR={c:avatar(c,.15) for c in CELL};SH={True:shell(True),False:shell(False)}
KI=(('met',(('m014',True),('m017',True))),('tri',(('m014',True),('m012',True))),('nto',(('m014',True),('f008',True))),('bike',(('m014',False),('m017',True),('m012',False),('m019',True))),('scoot',(('m012',False),('f008',False),('m014',True))),('pill',(('f005',False),('m017',False),('f008',True))),
               ('drv',(('m014',None),('m017',None),('m012',None),('m019',None))),('sit',(('m017',None),('f005',None),('m012',None),('f008',None),('m019',None),('m014',None))),
               ('walk',tuple((c,None) for c in CELL)),('ppl',tuple((c,None) for c in CELL)))   # None: no helmet; drv and sit belong in three-wheelers
for kind,cs in KI:
    if kind not in KINDS if KINDS else kind in('tri','nto'):continue   # the riders of the later bikes go into a file of their own
    for c,full in cs:
        if kind=='met' and (c=='m014')==bool(KINDS):continue   # the player's own rider is in people.glb, the other one with the later riders
        a=(FAR if kind=='ppl' else LOW if full is None else AVS)[c];a=heavy(a,34) if kind in('met','tri','nto') and c=='m014' else a;V,hd,RH,J=pose(a,POSE[kind] if kind in POSE else upright(a,CELL.index(c) if kind=='ppl' else 0));hc=a['hc'];i0=CELL.index(c);cx,cy=i0%4*512,i0//4*768;keep=[]
        d=(a['V']-hc);el=np.degrees(np.arctan2(d[:,2],np.hypot(d[:,0],d[:,1])));az=np.degrees(np.arctan2(d[:,0],d[:,1]));near=np.linalg.norm(d,axis=1)<.21
        inside=near&((el>-30) if full else ((el>-24)&((np.abs(az)>62)|(el>16))))   # what the helmet hides
        if full is None:inside[:]=False
        for k,f in enumerate(a['F']):
            if not all(inside[v] for v in f):keep.append(k)
        use=sorted({v for k in keep for v in a['F'][k]});ix={v:i for i,v in enumerate(use)};HV,HF,HM=SH[full] if full is not None else (np.zeros((0,3)),[],[]);n=len(use);verts=np.vstack([V[use],np.array([hd(p+hc) for p in HV]).reshape(-1,3)]);faces=[tuple(ix[v] for v in a['F'][k]) for k in keep]+[tuple(n+v for v in f) for f in HF]
        me=bpy.data.meshes.new(f'{kind}_{c}');me.from_pydata(verts.tolist(),[],faces);[me.materials.append(MT[m]) for m in LIST];me.polygons.foreach_set('material_index',[0]*len(keep)+[LIST.index(m) for m in HM]);uv=me.uv_layers.new(name='UVMap')
        for p,k in zip(me.polygons,keep):
            z=256 if a['head'][k] else 512;oy=cy+(512 if a['head'][k] else 0)
            for l,(u,v) in zip(p.loop_indices,a['UV'][k]):u,v=min(max(u%1.00001,.004),.996),min(max(v%1.00001,.004),.996);uv.data[l].uv=((cx+u*z)/2048,1-(oy+(1-v)*z)/1536)
        me.validate();me.shade_smooth();me.set_sharp_from_angle(angle=r(70));o=bpy.data.objects.new(f'{kind}_{c}_mesh',me);SC.objects.link(o)
        if kind in('sit','ppl'):o.name=f'sit_{c}' if kind=='sit' else f'ppl{CELL.index(c)}';print(kind,c,'triangles',sum(len(f)-2 for f in faces));continue   # passengers never move by themselves, so they need no bones
        W=np.zeros((len(use),len(JO)))
        for k,g in enumerate(a['G']):
            for j,q in joint(g).items():W[:,JO.index(j)]+=a['W'][use,k]*q
        for k,j in enumerate(JO):
            g=o.vertex_groups.new(name=j)
            for v in np.nonzero(W[:,k]>.01)[0]:g.add([int(v)],float(W[v,k]),'REPLACE')
        o.vertex_groups['head'].add(list(range(n,len(verts))),1.0,'REPLACE');J['top']=hd(hc+A(0,0,.02))
        ar=bpy.data.armatures.new(f'{kind}_{c}_a');q=bpy.data.objects.new(f'{kind}_{c}',ar);SC.objects.link(q);bpy.context.view_layer.objects.active=q;bpy.ops.object.mode_set(mode='EDIT')
        for j in JO+EX:b=ar.edit_bones.new(j);b.head=J[j];b.tail=J[j]+A(0,.08,0)
        bpy.ops.object.mode_set(mode='OBJECT');o.parent=q;m=o.modifiers.new('a','ARMATURE');m.object=q;print(kind,c,'triangles',sum(len(f)-2 for f in faces),'hand',np.round(J['haR'],2),'knee',np.round(J['caR'],2))
bpy.ops.export_scene.gltf(filepath=f'{OUT}/people.glb',export_format='GLB',export_animations=False,export_skins=True,export_def_bones=False,export_yup=True,export_image_format='NONE')
