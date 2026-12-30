import sys,time,re,urllib.request,urllib.parse,io
from concurrent.futures import ThreadPoolExecutor
import pyarrow as pa,pyarrow.parquet as pq,fsspec
theme,typ=sys.argv[1:3];t=time.time()
W,So,E_,N=91.645,26.088,91.735,26.172
B='https://overturemaps-us-west-2.s3.amazonaws.com/'
pre=f'release/2026-12-16.0/theme={theme}/type={typ}/'
keys=[];tok=None
while True:
    u=B+'?list-type=2&prefix='+urllib.parse.quote(pre)+('&continuation-token='+urllib.parse.quote(tok,safe='') if tok else '')
    x=urllib.request.urlopen(u,timeout=30).read().decode()
    keys+=re.findall(r'<Key>([^<]+)</Key><',x) or re.findall(r'<Key>([^<]+)</Key>',x)
    m=re.search(r'<NextContinuationToken>([^<]+)',x)
    if not m:break
    tok=m[1]
fs=fsspec.filesystem('https',client_kwargs={'trust_env':True})
def scan(k):
    f=pq.ParquetFile(fs.open(B+k,block_size=2**20));md=f.metadata;out=[]
    ix={md.schema.column(i).path:i for i in range(md.num_columns)}
    for g in range(md.num_row_groups):
        r=md.row_group(g);s=lambda n:r.column(ix['bbox.'+n]).statistics
        if s('xmin').min<E_ and s('xmax').max>W and s('ymin').min<N and s('ymax').max>So: out.append(g)
    return k,out
with ThreadPoolExecutor(24) as p: hits=[h for h in p.map(scan,keys) if h[1]]
print(typ,len(keys),'files; row groups to read',sum(len(h[1]) for h in hits),round(time.time()-t),'s',flush=True)
def rd(a):
    k,g=a;tb=pq.ParquetFile(fs.open(B+k,block_size=2**22)).read_row_group(g)
    b=tb['bbox'].combine_chunks();c=pa.compute
    f=lambda n:b.field(n)
    m=c.and_(c.and_(c.less(f('xmin'),E_),c.greater(f('xmax'),W)),c.and_(c.less(f('ymin'),N),c.greater(f('ymax'),So)))
    return tb.filter(m)
import pyarrow.compute
with ThreadPoolExecutor(6) as p: tb=pa.concat_tables(list(p.map(rd,[(k,g) for k,gs in hits for g in gs])),promote_options='default')
pq.write_table(tb,f'data/{typ}.parquet');print(typ,tb.num_rows,'rows',round(time.time()-t),'s')
