import json,time,urllib.request,urllib.parse,os
from concurrent.futures import ThreadPoolExecutor
os.makedirs('out',exist_ok=True)
def J(u,d=None):
    with urllib.request.urlopen(urllib.request.Request(u,data=d,headers={'User-Agent':'snow-models github.com/felixh271/snow'}),timeout=90) as r: return json.load(r)
ST='ME NH VT MA RI CT NY PA NJ DE MD VA WV NC TN KY OH IN MI IL WI MN IA MO KS NE SD ND MT WY CO NM UT AZ NV ID WA OR CA AK'.split()
def st(x):
    try:
        j=J('https://data.rcc-acis.org/MultiStnData',urllib.parse.urlencode({'params':json.dumps({'state':x,'date':'2025','elems':[{'name':'snow','interval':'yly','duration':'yly','reduce':'sum','normal':'1'}],'meta':'name,ll,elev'})}).encode())
        return [[x,q['meta']['name'],q['meta']['ll'][1],q['meta']['ll'][0],q['meta'].get('elev'),float(q['data'][0])] for q in j.get('data',[]) if q['data'] and str(q['data'][0]).replace('.','').isdigit() and q['meta'].get('ll')]
    except Exception as z: return repr(z)[:300]
out=[]
with ThreadPoolExecutor(4) as p:
    for x,o in zip(ST,p.map(st,ST)):
        if isinstance(o,list): out+=o;print(x,len(o))
        else: print(x,o)
json.dump(out,open('out/normals.json','w'))
import s3fs,numpy as np
from omfiles import OmFileReader
L=[]
def say(*a): L.append(' '.join(map(str,a)));print(*a)
fs=s3fs.S3FileSystem(anon=True)
B='openmeteo/data_spatial/'
for d,(y0,y1,x0,x1) in {'ncep_gfs013':(980,1200,470,990),'ukmo_global_deterministic_10km':(1220,1510,390,810),'ncep_rrfs_conus':(100,1059,0,1799),'ecmwf_ifs025':(488,562,216,456)}.items():
    l=J('https://openmeteo.s3.amazonaws.com/data_spatial/'+d+'/latest.json');r=l['reference_time'];p=f"{B}{d}/{r[:10].replace('-','/')}/{r[11:16].replace(':','')}Z/"
    ks=[p+t[:16].replace(':','')+'.om' for t in l['valid_times'][1:25]]
    for bs in ('none','readahead'):
        def one(k):
            f=fs.open(k,'rb',cache_type=bs,block_size=262144);rd=OmFileReader(f) if False else OmFileReader.from_fsspec(fs,k) if bs=='none' else OmFileReader(f)
            a=[rd.get_child_by_name(v)[y0:y1,x0:x1] for v in ('precipitation','temperature_2m')];return float(np.nanmax(a[0])),a[0].shape
        try:
            t=time.time()
            with ThreadPoolExecutor(12) as e: z=list(e.map(one,ks))
            say(d,bs,len(ks),'files',round(time.time()-t,1),'s',z[3])
        except Exception as e: say(d,bs,repr(e)[:300])
try:
    a=open('/proc/net/dev').read();say(a.split('eth0:')[1].split()[0],'bytes in')
except Exception as e: say(repr(e))
open('out/speed.txt','w').write('\n'.join(L))
