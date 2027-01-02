"""The ground along AT Road: the terrain the highway's world already has, with a bed for the road, the slopes of the hills set back from
it (the elevation tiles smear them over the valley), the river Bharalu dug out, and the dusty ground of a town instead of grass."""
import os,pickle,numpy as np,shapely,pyarrow.parquet as pq,seam
from scipy.ndimage import gaussian_filter
def make(G):
    H,gx,gy,lerp,N,Z0,OUT,KT,sta,samp,g1,ST=(G[k] for k in('H','gx','gy','lerp','N','Z0','OUT','KT','sta','samp','g1','ST'));P=pickle.load(open(OUT+'/prep.pkl','rb'));nat=P['ter'].astype(float);hz=g1(lerp(N.LEVEL),6);hz[0]=N.LEVEL[0][1]
    X,Y=np.meshgrid(gx,gy);q=np.c_[X.ravel(),Y.ravel()];dist,ix=KT.query(q,k=6,workers=-1);w=1/(dist+2)**2;rz=((hz[ix]*w).sum(1)/w.sum(1)).reshape(X.shape);ii=ix[:,0];oo=((q-H.X[ii])*H.L[ii]).sum(1).reshape(X.shape);d=dist[:,0].reshape(X.shape);ii=ii.reshape(X.shape);s=sta[ii]
    own=seam.at(q).reshape(X.shape);ao=np.abs(oo)
    # how close the hills come: north (left) at Nilachal from the flyover to the bank of the river, south behind the railway
    L0=np.interp(s,[1000,1036,1040,1062,1066,1078,1082,1098,1104,1200],[60,60,46,44,26,24,20,22,60,60]);R0=np.interp(s,[1000,1034,1040,1060,1066,1070,1090,1104,1200],[70,70,70,74,58,62,80,90,60]);e=np.where(oo>0,L0,R0);st_=np.where(oo>0,np.interp(s,[1060,1066,1080,1098,1104],[.5,.7,.62,.62,.3]),.42)
    cap=rz+.6+np.maximum(0,ao-e)*st_;near=np.clip((420-d)/160,0,1);ter=np.where(near>0,nat*(1-near)+np.minimum(nat,cap)*near,nat);ter=np.where((d<260)&(P['river']<.05),np.maximum(ter,rz-4.5),ter)
    f=np.clip((d-27)/34,0,1);f=f*f*(3-2*f);f=np.maximum(f,np.clip(P['river']*3,0,1)*(d>20));f=np.where(X<seam.X0-2,1,f);t=(rz-.22)*(1-f)+gaussian_filter(ter,1.)*f;ter=np.where(own|(d<60)&(X>seam.X0),t,nat)
    col=P['col'].astype(float);n=P['noise'][...,None];town=np.clip((230-d)/90,0,1)*np.clip((.16-np.hypot(*np.gradient(ter,ST)))/.06,0,1)*(P['river']<.05);town=gaussian_filter(town*own,1.5)[...,None];dust=np.array([.50,.47,.37])*(1+.07*n);park=np.clip(.5+.9*n,0,1)*.55;col=col*(1-town)+(dust*(1-park)+np.array([.38,.44,.25])*park)*town
    # Bharalu
    B=np.array([(486,4985),(500,4940),(522,4880),(537,4800),(541,4772),(548,4720),(551.5,4690),(557,4640),(566,4590),(578,4520),(590,4440),(600,4370),(608,4290)],float);l=shapely.LineString(B);b=shapely.distance(shapely.points(X,Y),l);k=np.clip((17-b)/8,0,1)*np.clip((ao-9)/5,0,1);k=k*k*(3-2*k);ter=ter*(1-k)+np.minimum(ter,-1.2)*k;m=np.clip((21-b)/8,0,1)[...,None]*(d<400)[...,None];col=col*(1-.8*m)+np.array([.30,.29,.22])*.8*m
    P_={k:np.asarray(v,np.float32) for k,v in dict(ter=ter,d=d,col=np.clip(col,0,1),slope=np.hypot(*np.gradient(ter,ST)),noise=P['noise'],river=P['river'],lake=P['lake']).items()};P_|=dict(ii=ii.astype(np.int32),hz=hz,bharalu=B)
    np.savez(OUT+'/ground.npz',ter=P_['ter'],col=P_['col'],d=P_['d']);print('ground of AT Road, changed by up to %.1f m'%np.abs(ter-nat).max(),'level',hz.min().round(1),hz.max().round(1));return P_
