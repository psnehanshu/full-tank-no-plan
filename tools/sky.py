"""HDR sky: Blender's physical atmosphere rendered to a panorama, plus lit procedural clouds.
Stored as sqrt(v/(v+1)) so the shader can recover values above 1. Image u = compass azimuth / 360.  usage: sky.py <assets dir>"""
import bpy,sys,math,numpy as np,os,tempfile
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter as gf
O=sys.argv[1];AZ,EL=183.,48.   # hazy midday, as on the survey day
bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;w=bpy.data.worlds.new('w');sc.world=w
try:w.use_nodes=True
except Exception:pass
nt=w.node_tree;bg=next(n for n in nt.nodes if n.type=='BACKGROUND');s=nt.nodes.new('ShaderNodeTexSky');types=[i.identifier for i in s.bl_rna.properties['sky_type'].enum_items]
s.sky_type=next(t for t in('MULTIPLE_SCATTERING','SINGLE_SCATTERING','NISHITA') if t in types);s.sun_disc=False;s.sun_elevation=math.radians(EL);s.sun_rotation=0
for k,v in(('air_density',1.0),('aerosol_density',5.),('dust_density',5.),('ozone_density',1.)):
    if hasattr(s,k):setattr(s,k,v)
nt.links.new(s.outputs[0],bg.inputs[0]);c=bpy.data.cameras.new('c');co=bpy.data.objects.new('c',c);sc.collection.objects.link(co);sc.camera=co;co.rotation_euler=(math.pi/2,0,0);c.type='PANO'
(c if hasattr(c,'panorama_type') else c.cycles).panorama_type='EQUIRECTANGULAR'
sc.render.engine='CYCLES';sc.cycles.samples=4;sc.cycles.use_denoising=False;sc.render.resolution_x,sc.render.resolution_y=512,256;sc.render.resolution_percentage=100
f=os.path.join(tempfile.mkdtemp(),'s.exr');sc.render.image_settings.file_format='OPEN_EXR';sc.render.filepath=f;bpy.ops.render.render(write_still=True)
im=bpy.data.images.load(f);a=np.array(im.pixels[:]).reshape(256,512,-1)[::-1,:,:3]
row=a[60:125].sum((0,2));sx=int(np.argmax(gf(row,6,mode='wrap')));a=np.roll(a,int(round(AZ/360*512))-sx,1)
H,W=1024,2048;yy,xx=np.mgrid[:H,:W];A=np.dstack([map_coordinates(np.pad(a[...,k],((0,0),(0,1)),mode='wrap'),[np.clip(yy/4-.375,0,255),(xx/4)],order=1) for k in range(3)])
hor=A[H//2-14:H//2-6].mean();A*=1./hor;print('sky type',s.sky_type,'horizon scaled by',round(1./hor,3))
az=(xx+.5)/W*2*np.pi;el=(0.5-(yy+.5)/H)*np.pi;D=np.dstack([np.sin(az)*np.cos(el),np.cos(az)*np.cos(el),np.sin(el)]);sd=np.array([math.sin(math.radians(AZ))*math.cos(math.radians(EL)),math.cos(math.radians(AZ))*math.cos(math.radians(EL)),math.sin(math.radians(EL))])
rng=np.random.default_rng(12);n=1024
def fb(b,lo):
    f=np.fft.fft2(rng.normal(size=(n,n)));k=np.hypot(np.fft.fftfreq(n)[:,None]*n,np.fft.fftfreq(n)*n);k[0,0]=1;r=np.fft.ifft2(f*np.where(k<lo,0,k**(-b/2))).real;return (r-r.mean())/r.std()
N1=fb(3.1,4);N2=fb(3.4,2)
up=np.maximum(D[...,2],.012);mu=np.clip((D*sd).sum(2),-1,1)
def lay(N,sc_,stx=1.):
    q=1/(up+.09);px=D[...,0]*q*sc_*stx;py=D[...,1]*q*sc_;return px,py
def smp(N,px,py):return map_coordinates(N,[(py*n)%n,(px*n)%n],order=1,mode='wrap')
px,py=lay(N1,.085);den=np.clip((smp(N1,px,py)-.75)*.16,0,.25);st=sd[:2]/np.linalg.norm(sd[:2])*.0065
occ=sum(np.clip((smp(N1,px+st[0]*k,py+st[1]*k)-.75)*.16,0,.25) for k in(1,2,3,5))/4
lit=np.exp(-occ*2.3);al=(1-np.exp(-den*3.2))*np.clip((D[...,2]-.015)/.10,0,1)
hg=.55+1.5*np.clip(mu,0,1)**8;sun=np.array([1.,.86,.66])
col=(lit*1.55*hg*(1-.45*np.clip(den,0,1)))[...,None]*sun+np.array([.34,.40,.50])*.95
A=A*(1-al[...,None])+col*al[...,None]
cx,cy=lay(N2,.05,.35);ci=np.clip(smp(N2,cx,cy)*.35-.05,0,.45)*np.clip((D[...,2]-.05)/.25,0,1)*(1-al);A=A*(1-ci[...,None])+ci[...,None]*np.array([1.02,.98,.92])*(1+.8*np.clip(mu,0,1)**6)[...,None]
veil=np.exp(-np.clip(D[...,2],0,1)*1.35)*.96;A=A*(1-veil[...,None])+veil[...,None]*np.array([1.00,1.03,1.05])*(1+.25*np.clip(mu,0,1)**4)[...,None]   # dust and smoke whiten the lower sky
gnd=D[...,2]<0;hz=A[H//2-6];hz=np.dstack([gf(hz[:,k],40,mode='wrap') for k in range(3)]);t=np.clip(-D[...,2]*5,0,1)[...,None];A=np.where(gnd[...,None],hz*(1-t)+np.array([.30,.29,.25])*t,A)
E=np.sqrt(np.clip(A,0,60)/(1+np.clip(A,0,60)));E=np.clip(E*255+rng.random(E.shape),0,255).astype('u1');Image.fromarray(E).save(O+'/sky.png');Image.fromarray((np.clip(A/(1+A*.35),0,1)**(1/2.2)*255).astype('u1')).resize((1024,512)).save(sys.argv[2])
print('sky ok, max',round(float(A.max()),2))
