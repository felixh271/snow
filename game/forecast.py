"""Reads each model's public map files once and samples every arena, so players never have to ask the forecast service themselves.
Writes out/board.json, out/arenas.json, out/t/<arena>.json and out/m/<model>.json. Only models with a new run are read again."""
import json,os,time,datetime,threading,sys,shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np,requests
from omfiles import OmFileReader
S3='https://openmeteo.s3.amazonaws.com/data_spatial/';H=3600;NOW=time.time();AHEAD=168*H;OUT='out';PREV=sys.argv[1] if len(sys.argv)>1 else 'prev'
M={'HRRR':('ncep_hrrr_conus','hi'),'RRFS':('ncep_rrfs_conus','hi'),'HRDPS':('cmc_gem_hrdps','hi'),'RDPS':('cmc_gem_rdps_10km','ca'),'Euro':('ecmwf_ifs025','ec'),'Euro AI':('ecmwf_aifs025_single','ec'),'GFS':('ncep_gfs013','us'),'GFS AI':('ncep_aigfs025','us'),'Canada':('cmc_gem_gdps_15km','ca'),'UK Met':('ukmo_global_deterministic_10km','ot')}
AI={'Euro AI','GFS AI'};WT=[(18,dict(hi=60,ec=15,us=10,ca=5,ot=10)),(48,dict(hi=45,ec=25,us=10,ca=10,ot=10)),(84,dict(hi=20,ec=35,us=15,ca=15,ot=15)),(144,dict(hi=0,ec=45,us=20,ca=15,ot=20)),(1e9,dict(hi=0,ec=50,us=25,ca=15,ot=10))]
HERE=os.path.dirname(os.path.abspath(__file__));A=json.load(open(HERE+'/arenas.json'));IX=json.load(open(HERE+'/grid.json'));loc=threading.local()
sec=lambda s:datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
def web(u,**k):
    s=getattr(loc,'s',None)
    if s is None: s=loc.s=requests.Session()
    for i in range(4):
        try:
            r=s.get(u,timeout=60,**k)
            if r.status_code in(404,403): return None
            r.raise_for_status();return r
        except Exception:
            if i==3: raise
            time.sleep(1.5*(i+1))
class Blocks:
    """The reader asks for thousands of tiny pieces that sit next to each other. Fetch 1 MB blocks instead."""
    def __init__(s,u,size,b=1<<20): s.u,s.n,s.b,s.c,s.got=u,size,b,{},0
    def size(s,path): return s.n
    def cat_file(s,path,start=None,end=None,**k):
        start=start or 0;end=s.n if end is None else end
        if start<0: start+=s.n
        i,j=start//s.b,(end-1)//s.b;miss=[q for q in range(i,j+1) if q not in s.c]
        if miss:
            a,z=miss[0],miss[-1];d=web(s.u,headers={'Range':f'bytes={a*s.b}-{min((z+1)*s.b,s.n)-1}'}).content;s.got+=len(d)
            for q in range(a,z+1): s.c[q]=d[(q-a)*s.b:(q-a+1)*s.b]
        d=b''.join(s.c[q] for q in range(i,j+1));return d[start-i*s.b:end-i*s.b]
def pick(d):
    end=NOW+AHEAD-6*H;l=web(S3+d+'/latest.json').json();mk=lambda m,t:(t,[sec(x) for x in m['valid_times']],m['valid_times'],m.get('variables') or []);best=mk(l,sec(l['reference_time']))
    f=best[0]//21600*21600
    for t in(f,f-21600,f-43200):
        if best[1][-1]>=end: break
        r=web(S3+d+'/'+time.strftime('%Y/%m/%d/%H%MZ/',time.gmtime(t))+'meta.json') if t!=best[0] else None
        if r:
            m=mk(r.json(),t)
            if m[1][-1]>best[1][-1]: best=m
    return best
ramp=lambda t:np.clip((1.5-t)/1.5,0,1)
def read(k):
    d=M[k][0];ref,ts,names,vs=pick(d);old=None
    try: old=json.load(open(f'{PREV}/m/{k.replace(" ","_")}.json'))
    except Exception: pass
    if old and old['ref']==ref and old['ids']==[a['id'] for a in A] and old['ts'][-1]>=min(ts[-1],NOW+AHEAD-13*H): return k,old,'same run',0
    ij=IX[k];on=[i for i,x in enumerate(ij) if x];I=np.array([ij[i] for i in on]);est='snowfall_water_equivalent' not in vs;need=['precipitation']+(['temperature_2m','temperature_850hPa'] if est else ['snowfall_water_equivalent']);y0,x0=I.min(0);y1,x1=I.max(0)+1
    # a strip of the country at a time keeps each request to the rows that hold an arena
    S=[(ts[i],ts[i-1] if i else ref,names[i]) for i in range(len(ts)) if ts[i]>ref and ts[i]>NOW-12*H and ts[i]<=NOW+AHEAD];got=[0]
    def one(x):
        t,p,n=x;u=f"{S3}{d}/{time.strftime('%Y/%m/%d/%H%MZ/',time.gmtime(ref))}{n[:16].replace(':','')}.om"
        for go in range(2):
            try:
                h=web(u,headers={'Range':'bytes=0-0'})
                if h is None: return None
                b=Blocks(u,int(h.headers['Content-Range'].split('/')[1]));r=OmFileReader.from_fsspec(b,'x');o=[]
                for v in need: a=r.get_child_by_name(v)[int(y0):int(y1),int(x0):int(x1)];o.append(a[I[:,0]-y0,I[:,1]-x0].astype('f8'))
                got[0]+=b.got;return o
            except Exception as e: err=e
        print(k,n,repr(err)[:200]);return None
    with ThreadPoolExecutor(16) as e: Z=list(e.map(one,S))
    if sum(z is None for z in Z)>len(Z)*.08 or not Z: raise RuntimeError(f'{k}: {sum(z is None for z in Z)} of {len(Z)} files missing')
    P=[];W=[];T=[];Q=[]
    for i,(z,s) in enumerate(zip(Z,S)):
        if z is None: continue
        p=np.maximum(np.nan_to_num(z[0]),0)
        if est:
            q=Z[i-1][1] if i and Z[i-1] else z[1];w=p*ramp((q+z[1])/2);w[z[2]>.5]=0
        else: w=np.maximum(np.nan_to_num(z[1]),0);w=np.where(w>p*1.3,p,w)
        a=np.full(len(A),np.nan);b=a.copy();a[on]=p;b[on]=w;P.append(a);W.append(b);T.append(int(s[0]));Q.append(int(s[1]))
    f=lambda X:[None if np.isnan(c[0]) else [round(float(v)*100) for v in c] for c in np.array(X).T] # hundredths of a millimeter
    return k,{'k':k,'ref':ref,'ids':[a['id'] for a in A],'ts':T,'from':Q,'p':f(P),'w':f(W),'est':est},f'{len(T)} steps',got[0]
def total(D,i,key,a,b):
    v=D[key][i]
    if v is None or D['ts'][-1]<b-1.5*H: return None
    return sum(x*max(0,min(1,(min(t,b)-max(f,a))/(t-f))) for x,t,f in zip(v,D['ts'],D['from']) if t>a and f<b)/100
def wq(X,q):
    X=sorted(x for x in X if x[1]>0);s=sum(x[1] for x in X);c=0;p=[]
    for v,w in X: p.append((c+w/2)/s);c+=w
    return float(np.interp(q,p,[x[0] for x in X])) if X else None
def blend(X,lead):
    w=next(r[1] for r in WT if lead<=r[0]);F={}
    for k in X: F.setdefault(M[k][1],[]).append(k)
    V=[]
    for f,ks in F.items():
        u=[.5 if k in AI else 1 for k in ks];V+=[(X[k],w[f]*q/sum(u)) for k,q in zip(ks,u)]
    return [wq(V,q) for q in(.15,.5,.85)] if sum(F_ in F for F_ in('ec','us','ca','ot'))>=3 else None
if __name__=='__main__':
    shutil.rmtree(OUT,ignore_errors=True);os.makedirs(OUT+'/t');os.makedirs(OUT+'/m');R={}
    for k in M:
        t=time.time()
        try: _,D,s,n=read(k);R[k]=D;print(f'{k}: {s}, run {time.strftime("%d %HZ",time.gmtime(D["ref"]))}, {n/1e6:.0f} MB, {time.time()-t:.0f} s',flush=True)
        except Exception as e:
            print(k,'FAILED',repr(e)[:300],flush=True)
            try: R[k]=json.load(open(f'{PREV}/m/{k.replace(" ","_")}.json'));assert R[k]['ids']==[a['id'] for a in A]
            except Exception: R.pop(k,None)
    if len(R)<6: sys.exit('Too few models to publish')
    for k,D in R.items(): json.dump(D,open(f'{OUT}/m/{k.replace(" ","_")}.json','w'),separators=(',',':'))
    a0=int(NOW//H*H);B=[]
    for i,a in enumerate(A):
        o={'id':a['id']};inch=lambda x:round(x/25.4*10,1)
        for nm,h in(('d3',72),('d7',162)):
            X={k:v for k,D in R.items() if (v:=total(D,i,'w',a0,a0+h*H)) is not None};q=blend(X,60 if h==72 else 120)
            if q: o[nm]=[inch(x) for x in q];o[nm+'m']={k:inch(v) for k,v in X.items()}
        B.append(o);json.dump({**a,'at':int(NOW),'m':{k:{'ref':D['ref'],'ts':D['ts'],'from':D['from'],'p':D['p'][i],'w':D['w'][i]} for k,D in R.items() if D['p'][i]}},open(f'{OUT}/t/{a["id"]}.json','w'),separators=(',',':'))
    json.dump({'at':int(NOW),'from':a0,'runs':{k:D['ref'] for k,D in R.items()},'towns':B},open(OUT+'/board.json','w'),separators=(',',':'));shutil.copy(HERE+'/arenas.json',OUT)
    for o in sorted(B,key=lambda o:-(o.get('d3') or [0,0])[1])[:8]: print(o['id'],o.get('d3'),o.get('d7'))
