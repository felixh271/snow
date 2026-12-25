import json,time,urllib.request,urllib.parse,datetime,os,sys
from concurrent.futures import ThreadPoolExecutor
import fsspec,numpy as np
from omfiles import OmFileReader
B='https://openmeteo.s3.amazonaws.com/data_spatial/'
DOM={'HRRR':'ncep_hrrr_conus','RRFS':'ncep_rrfs_conus','HRDPS':'cmc_gem_hrdps','RDPS':'cmc_gem_rdps_10km','Euro':'ecmwf_ifs025','Euro AI':'ecmwf_aifs025_single','GFS':'ncep_gfs013','GFS AI':'ncep_aigfs025','Canada':'cmc_gem_gdps_15km','UK Met':'ukmo_global_deterministic_10km'}
os.makedirs('out',exist_ok=True);R={}
def J(u,d=None):
    with urllib.request.urlopen(urllib.request.Request(u,data=d,headers={'User-Agent':'snow-models github.com/felixh271/snow'}),timeout=60) as r: return json.load(r)
for k,d in DOM.items():
    try:
        l=J(B+d+'/latest.json');ref=datetime.datetime.fromisoformat(l['reference_time'].replace('Z','+00:00'));t=l['valid_times'][min(6,len(l['valid_times'])-1)]
        u=f"{B}{d}/{ref:%Y/%m/%d/%H%M}Z/{t[:16].replace(':','')}.om".replace('Z.om','.om')
        n=int(urllib.request.urlopen(urllib.request.Request(u,method='HEAD')).headers['Content-Length'])
        t0=time.time();b=urllib.request.urlopen(u).read();t1=time.time();open('/tmp/x.om','wb').write(b)
        f=OmFileReader('/tmp/x.om');v={}
        for q in ('precipitation','snowfall_water_equivalent','temperature_2m','temperature_850hPa'):
            try:
                c=f.get_child_by_name(q);a=c[tuple(slice(None) for _ in c.shape)];v[q]=[list(c.shape),float(np.nanmin(a)),float(np.nanmax(a)),int(np.isnan(a).sum())]
            except Exception as e: v[q]=repr(e)[:80]
        R[k]={'ref':l['reference_time'],'times':len(l['valid_times']),'last':l['valid_times'][-1],'first3':l['valid_times'][:3],'bytes':n,'dl_s':round(t1-t0,2),'v':v}
    except Exception as e: R[k]=repr(e)[:300]
json.dump(R,open('out/probe.json','w'),indent=1)
ST='ME NH VT MA RI CT NY PA NJ DE MD VA WV NC TN KY OH IN MI IL WI MN IA MO KS NE SD ND MT WY CO NM UT AZ NV ID WA OR CA'.split()
e=datetime.date.today();s=e-datetime.timedelta(45);out=[]
def st(x):
    try:
        j=J('https://data.rcc-acis.org/MultiStnData',urllib.parse.urlencode({'params':json.dumps({'state':x,'sdate':str(s),'edate':str(e),'elems':'snow','meta':'name,ll,elev,sids'})}).encode());o=[]
        for q in j.get('data',[]):
            c=sum(1 for r in q['data'] if r[0] not in('M','S','') and not str(r[0]).endswith(('A','S')))
            if c>=20 and q['meta'].get('ll'): o.append([x,q['meta']['name'],round(q['meta']['ll'][1],4),round(q['meta']['ll'][0],4),q['meta'].get('elev'),c])
        return x,o
    except Exception as z: return x,repr(z)[:200]
with ThreadPoolExecutor(4) as p:
    for x,o in p.map(st,ST):
        print(x,len(o) if isinstance(o,list) else o)
        if isinstance(o,list): out+=o
json.dump(out,open('out/observers.json','w'))
print(json.dumps(R)[:3000]);print(len(out))
