"""Rongmon, the baby rhino of the 2007 National Games in Guwahati: a painted statue in a muga shirt, dhoti and gamosa, waving.
Own sculpt made from rounded shapes melted into each other (distance fields), not a copy of the official drawing.
parts(tris) -> [(vertices, triangles, colour)], about 2 m tall, standing on z = 0 and looking along -y."""
import numpy as np
V3=lambda *a:np.array(a,float)
class Field:
    def __init__(s,lo,hi,h=.02):s.lo=np.array(lo,float);s.h=h;n=((np.array(hi)-lo)/h).astype(int)+1;s.p=np.stack(np.meshgrid(*[lo[i]+h*np.arange(n[i]) for i in range(3)],indexing='ij'),-1).astype('f4')
    def ball(s,c,r,rot=None):   # ellipsoid
        q=s.p-V3(*c).astype('f4');q=q@np.asarray(rot,'f4') if rot is not None else q;r=np.broadcast_to(np.asarray(r,'f4'),3);k0=np.linalg.norm(q/r,axis=-1);k1=np.linalg.norm(q/(r*r),axis=-1);return k0*(k0-1)/np.maximum(k1,1e-6)
    def rod(s,a,b,ra,rb):   # capsule with two radii
        a,b=V3(*a).astype('f4'),V3(*b).astype('f4');d=b-a;t=np.clip(((s.p-a)@d)/(d@d),0,1);return np.linalg.norm(s.p-a-t[...,None]*d,axis=-1)-(ra+(rb-ra)*t)
def melt(a,b,k):h=np.clip(.5+.5*(b-a)/k,0,1);return b+(a-b)*h-k*h*(1-h)
def turn(ax,a):c,s=np.cos(a),np.sin(a);return {0:np.array([[1,0,0],[0,c,-s],[0,s,c]]),1:np.array([[c,0,s],[0,1,0],[-s,0,c]]),2:np.array([[c,-s,0],[s,c,0],[0,0,1]])}[ax]
SKIN=(.47,.53,.60);SKIN2=(.62,.66,.70);SHIRT=(.86,.62,.16);TRIM=(.70,.09,.08);WHITE=(.95,.94,.90);HORN=(.93,.88,.74);DARK=(.05,.045,.05);PINK=(.78,.42,.42)
RA=((.33,.0,1.08),(.60,-.04,1.17),(.71,-.10,1.52));LA=((-.33,.0,1.08),(-.62,-.03,.92),(-.47,-.27,.80))   # raised and resting arm
def body(f,g=0.):
    d=melt(f.ball((0,.02,.80),(.40+g,.35+g,.44+g)),f.ball((0,-.05,.70),(.37+g,.35+g,.30+g)),.1);return d
def parts(tris=11000):
    from skimage import measure
    f=Field((-.95,-1.0,-.02),(.95,.65,2.12));x,y,z=np.moveaxis(f.p,-1,0);out={}
    head=f.ball((0,.02,1.50),(.37,.35,.33));snout=f.ball((0,-.36,1.38),(.27,.27,.215),turn(0,-.12));head=melt(head,snout,.16);head=melt(head,f.ball((0,-.52,1.44),(.18,.12,.12)),.08)   # nose bump that carries the horn
    for s in(1,-1):head=melt(head,f.ball((s*.23,-.22,1.36),(.14,.14,.12)),.08)   # cheeks
    ears=np.minimum(*[melt(f.ball((s*.29,.07,1.83),(.11,.055,.17),turn(1,s*.42)),f.ball((s*.22,.07,1.72),(.07,.06,.08)),.05) for s in(1,-1)]);inner=np.minimum(*[f.ball((s*.297,.028,1.84),(.065,.035,.115),turn(1,s*.42)) for s in(1,-1)])
    skin=melt(head,ears,.05);skin=melt(skin,f.rod((0,.03,1.1),(0,.02,1.32),.22,.22),.08)
    for A in(RA,LA):skin=np.minimum(skin,melt(f.rod(A[0],A[1],.125,.105),f.rod(A[1],A[2],.105,.09),.05))
    h=RA[2];hand=f.ball((h[0]+.01,h[1],h[2]+.07),(.105,.075,.115))
    for a in(-.55,-.05,.45):hand=melt(hand,f.rod((h[0]+.01+.07*np.sin(a),h[1],h[2]+.12),(h[0]+.01+.21*np.sin(a),h[1]-.01,h[2]+.12+.155*np.cos(a)),.047,.04),.03)
    hand=melt(hand,f.rod((h[0]-.05,h[1]-.02,h[2]+.06),(h[0]-.17,h[1]-.05,h[2]+.13),.045,.038),.03);skin=melt(skin,hand,.05);skin=melt(skin,f.ball((LA[2][0]+.03,LA[2][1]-.02,LA[2][2]-.02),(.115,.095,.10)),.05)
    feet=1e9
    for s in(1,-1):feet=np.minimum(feet,melt(f.rod((s*.19,.03,.12),(s*.19,.02,.36),.155,.16),f.ball((s*.20,-.08,.10),(.17,.23,.115)),.08))
    skin=np.minimum(skin,np.maximum(feet,.0-z));skin=np.minimum(skin,melt(f.rod((0,.36,.62),(.05,.50,.50),.05,.035),f.ball((.06,.53,.46),(.05,.05,.07)),.03))   # tail
    grin=np.maximum(np.maximum(z-1.312-1.25*x*x,1.236+2.35*x*x-z)*.75,y+.36);skin_=np.maximum(skin,-np.maximum(grin,-(skin+.05)))   # a wide smile, cut in
    out['skin']=(skin_,SKIN,.40);out['mouth']=(np.maximum(skin+.030,grin-.02),(.30,.05,.05),.03);out['teeth']=(np.maximum(skin+.012,np.maximum(np.maximum(grin+.002,1.285+1.25*x*x-z),y+.36)),(.97,.96,.92),.03)
    out['ear']=(np.maximum(inner,-(skin-.004)) if 0 else inner,PINK,.03)
    n=1e9
    for i in range(8):a,b=i/8,(i+1)/8;q=lambda t:(0,-.555-.13*t-.05*np.sin(t*2.2),1.50+.34*t**.9);n=np.minimum(n,f.rod(q(a),q(b),.086*(1-a)+.014,.086*(1-b)+.014))
    out['horn']=(n,HORN,.05)
    out['nail']=(np.maximum(np.minimum.reduce([f.ball((s*.20+dx,-.285+abs(dx)*.28,.075),(.045,.035,.05)) for s in(1,-1) for dx in(-.095,0,.095)]),-z),HORN,.04)
    out['eye']=(np.minimum(*[f.ball((s*.155,-.262,1.60),(.082,.055,.098),turn(2,s*.30)) for s in(1,-1)]),(.97,.97,.95),.05)
    out['pupil']=(np.minimum(*[f.ball((s*.140,-.302,1.59),(.045,.030,.058),turn(2,s*.30)) for s in(1,-1)]),DARK,.03)
    out['glint']=(np.minimum(*[f.ball((s*.140+.012,-.330,1.615),(.021,.018,.021)) for s in(1,-1)]),(1,1,1),.012)
    out['brow']=(np.minimum(*[f.rod((s*.09,-.292,1.725),(s*.215,-.235,1.728),.014,.012) for s in(1,-1)]),(.20,.22,.26),.02)
    out['nostril']=(np.minimum(*[f.ball((s*.125,-.600,1.415),(.022,.022,.018)) for s in(1,-1)]),(.18,.19,.22),.015)
    folds=.006*np.sin(np.arctan2(x,-y)*9+z*14)*np.clip((1.0-z)*3,0,1)
    top=np.maximum(np.maximum(body(f,.028)+folds,.56-z),z-1.17);sl=1e9
    for A in(RA,LA):m=np.array(A[0])+(np.array(A[1])-A[0])*.62;sl=np.minimum(sl,f.rod(A[0],m,.160,.150))
    d=1e9
    for A in(RA,LA):u=np.array(A[1])-A[0];L=np.linalg.norm(u);d=np.minimum(d,np.where(np.linalg.norm(f.p-np.array(A[0],'f4'),axis=-1)<.6,np.maximum(f.rod(A[0],A[1],.158,.150),((f.p-np.array(A[0],'f4'))@(u/L).astype('f4'))-L*.62),9))
    shirt=melt(top,d,.05);cuff=1e9
    for A in(RA,LA):u=np.array(A[1])-A[0];L=np.linalg.norm(u);t=(f.p-np.array(A[0],'f4'))@(u/L).astype('f4');cuff=np.minimum(cuff,np.maximum(f.rod(A[0],A[1],.166,.158),np.abs(t-L*.56)-.032))
    hem=np.maximum(body(f,.050)+folds,np.abs(z-.585)-.030);out['shirt']=(shirt,SHIRT,.30);out['trim']=(np.minimum(cuff,hem),TRIM,.10)
    pl=.007*np.sin(np.arctan2(x-np.sign(x)*.19,-(y-.02))*10);legs=np.minimum(*[f.rod((s*.195,.02,.20),(s*.17,.02,.62),.205,.235) for s in(1,-1)]);dh=np.maximum(melt(legs,body(f,.012),.05)+pl,np.maximum(z-.64,.20-z));dh=np.minimum(dh,np.maximum(np.maximum(np.abs(x+.02*np.sin(z*20))-.095+.05*z,np.abs(y+.335+.06*(z-.6)+.010*np.sin(x*70))-.018),np.maximum(z-.62,.20-z)))   # pleats in front
    out['dhoti']=(dh,WHITE,.22)
    rg=np.sqrt(x*x*.86+(y-.02)**2);neck=np.maximum(np.abs(rg-.285)-.050,np.abs(z-1.165-.10*(y-.02)+.015*np.sin(np.arctan2(x,y)*6))-.060);neck=neck-.012;ends=1e9;red=1e9;bd=body(f,.028)
    for s,b in((1,.70),(-1,.78)):
        cx=x-s*(.135+.03*(1.15-z));w=np.maximum(np.abs(cx)-.078,np.abs(bd-.026+.006*np.sin(cx*70))-.022);w=np.maximum(np.maximum(w,y+.02),np.maximum(z-1.17,b-z));e=np.maximum(w-.004,np.minimum(np.abs(z-b-.085)-.028,np.abs(z-b-.022)-.012));red=np.minimum(red,e);ends=np.minimum(ends,w)
    red=np.minimum(red,np.maximum(neck-.004,np.abs(np.arctan2(x,-y+.02))-9));red=np.minimum(red,np.maximum(neck-.005,np.abs(z-1.165-.10*(y-.02)+.015*np.sin(np.arctan2(x,y)*6)-.052)-.012)) if 1 else red
    red=np.maximum(red,-(np.maximum(neck-.0049,z-1.165-.10*(y-.02)+.015*np.sin(np.arctan2(x,y)*6)-.036)));out['gamosa']=(np.minimum(neck,ends),WHITE,.12);out['red']=(red,TRIM,.08)
    S=sum(v[2] for v in out.values());R=[]
    import bpy
    for nm,(d,c,share) in out.items():
        d=np.pad(d,1,constant_values=1.)
        if d.min()>0:print('rhino: empty',nm);continue
        v,t,_,_=measure.marching_cubes(d,0.,spacing=(f.h,)*3);v=v+f.lo-f.h;t=t[:,::-1];want=max(60,int(tris*share/S))
        me=bpy.data.meshes.new('r');me.from_pydata(v.tolist(),[],t.tolist());o=bpy.data.objects.new('r',me);bpy.context.scene.collection.objects.link(o)
        if len(t)>want:m=o.modifiers.new('d','DECIMATE');m.ratio=want/len(t)
        e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh();e.calc_loop_triangles();vv=np.array([q.co[:] for q in e.vertices]);tt=np.array([q.vertices[:] for q in e.loop_triangles])
        a=vv[tt];vol=np.einsum('ij,ij->',a[:,0],np.cross(a[:,1],a[:,2]));tt=tt if vol>0 else tt[:,::-1];R.append((vv,tt,c));bpy.data.objects.remove(o)
    return R
