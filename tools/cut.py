"""Cuts big section files of the world into several small ones (s10a.glb, s10a1.glb, ...), so that the game can load them in bites without a hitch.  big meshes are divided where they lie.
world.py calls section() for what it has just written; usage for all of a folder: cut.py <folder>"""
import sys,os,json,glob,struct,re,numpy as np
MOST=900_000;BIG=9000   # bytes per file, triangles per mesh
CT={5121:np.uint8,5123:np.uint16,5125:np.uint32,5126:np.float32,5122:np.int16,5120:np.int8};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}
def cut(f):
    b=open(f,'rb').read()
    if len(b)<MOST*1.4:return 0
    n=struct.unpack('<I',b[12:16])[0];j=json.loads(b[20:20+n]);B=b[28+n:]
    def arr(i):
        a=j['accessors'][i];v=j['bufferViews'][a['bufferView']];t=CT[a['componentType']];c=NC[a['type']];assert 'byteStride' not in v and 'sparse' not in a
        return np.frombuffer(B,t,a['count']*c,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,c),a
    L=[]   # every mesh, in pieces: name, node, [(material, {attribute: (values, accessor)}, indices)]
    for o in j['nodes']:
        if 'mesh' not in o:assert 'children' not in o;continue
        P=[({k:arr(i) for k,i in p['attributes'].items()},arr(p['indices'])[0].reshape(-1,3).astype(np.int64),p.get('material')) for p in j['meshes'][o['mesh']]['primitives']]
        C=np.concatenate([a['POSITION'][0][t].mean(1) for a,t,_ in P]);S=[np.arange(len(C))]
        while max(map(len,S))>BIG:
            i=max(range(len(S)),key=lambda i:len(S[i]));s=S.pop(i);x=C[s];k=np.ptp(x,0).argmax();r=np.argsort(x[:,k],kind='stable');S+=[s[r[:len(r)//2]],s[r[len(r)//2:]]]
        for q,s in enumerate(S):
            m=np.zeros(len(C),bool);m[s]=1;at=0;Q=[];size=0
            for a,t,mat in P:
                u=t[m[at:at+len(t)]];at+=len(t)
                if not len(u):continue
                v,w=np.unique(u,return_inverse=True);d={k:(x[v],c) for k,(x,c) in a.items()};Q.append((d,w.reshape(-1,3),mat));size+=sum(x.nbytes for x,_ in d.values())+u.size*2
            g=re.match(r'(.*?)(-\w+)?$',o['name']);L.append((size*(1.8 if g[2] else 1),g[1]+('p%d'%q if q else '')+(g[2] or ''),o,Q))
    L.sort(key=lambda e:-e[0]);k=max(2,int(np.ceil(sum(e[0] for e in L)/MOST)));bins=[[0,[]] for _ in range(k)]
    for e in L:z=min(bins,key=lambda z:z[0]);z[0]+=e[0];z[1].append(e)
    for i,(_,E) in enumerate(bins):
        out=bytearray();J={'asset':j['asset'],'scene':0,'scenes':[{'nodes':list(range(len(E)))}],'nodes':[],'meshes':[],'materials':j.get('materials',[]),'accessors':[],'bufferViews':[]}
        def put(x,a,tgt):
            while len(out)%4:out.append(0)
            J['bufferViews'].append({'buffer':0,'byteOffset':len(out),'byteLength':x.nbytes,'target':tgt});out.extend(x.tobytes());c={k:a[k] for k in('componentType','type','normalized') if k in a};c.update(bufferView=len(J['bufferViews'])-1,count=len(x))
            if 'min' in a and tgt==34962:c.update(min=x.min(0).tolist(),max=x.max(0).tolist())
            J['accessors'].append(c);return len(J['accessors'])-1
        for _,nm,o,Q in E:
            pr=[]
            for d,t,mat in Q:
                w=np.uint16 if t.max()<65535 else np.uint32;p={'attributes':{k:put(x,a,34962) for k,(x,a) in d.items()},'indices':put(t.ravel().astype(w),{'componentType':5123 if w==np.uint16 else 5125,'type':'SCALAR'},34963)}
                if mat is not None:p['material']=mat
                pr.append(p)
            J['meshes'].append({'name':nm,'primitives':pr});J['nodes'].append({**{k:v for k,v in o.items() if k not in('mesh','name')},'name':nm,'mesh':len(J['meshes'])-1})
        while len(out)%4:out.append(0)
        J['buffers']=[{'byteLength':len(out)}];h=json.dumps(J,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
        open(f[:-4]+(str(i) if i else '')+'.glb','wb').write(struct.pack('<4sII',b'glTF',2,28+len(h)+len(out))+struct.pack('<I4s',len(h),b'JSON')+h+struct.pack('<I4s',len(out),b'BIN\0')+out)
    return k
def section(d,k):
    for f in glob.glob('%s/s%02d[abc][0-9]*.glb'%(d,k)):os.remove(f)   # parts of an earlier build
    for f in glob.glob('%s/s%02d[abc].glb'%(d,k)):
        n=cut(f)
        if n:print(os.path.basename(f),'->',n,'files')
if __name__=='__main__':[section(sys.argv[1],k) for k in range(100)]
