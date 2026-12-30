"""The referee. Runs after forecast.py: opens a contest when a town has snow coming, collects the sealed calls once it closes, grades them against
people with rulers, and writes the season. Writes out/storms.json, out/r/<storm>.json and out/season.json.
Ski mountains are graded only on the storm total the mountain itself reports, typed into game/official.json as {"storm id": [inches, "where it was reported"]}.
To move an old player's results onto a new one (new phone, new address), add {"old code": "new code"} to game/same.json.
To remove someone, add their player code (shown when you tap a name on the board) to game/blocked.json."""
import json,os,sys,time,math,re,hashlib,shutil,datetime,urllib.request,urllib.parse
from zoneinfo import ZoneInfo
import numpy as np
from forecast import M,blend,OUT,H,HERE
PREV=sys.argv[1] if len(sys.argv)>1 else 'prev';NOW=time.time();PROJ='snow-17096'
A={a['id']:a for a in json.load(open(HERE+'/arenas.json'))}
def load(p,d):
    try: return json.load(open(p))
    except FileNotFoundError: return d
def J(u,d=None):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u,data=d,headers={'User-Agent':'snow-models github.com/felixh271/snow'}),timeout=60) as r: return json.load(r)
        except Exception:
            if i==2: raise
            time.sleep(3)
inch=lambda mm:round(mm/25.4*10,1)
# ---------- contests ----------
class Snow:
    """Hour by hour snow (mm of water) for every town and model."""
    def __init__(s,R,ids):
        s.t0=int(NOW//H*H);s.n=150;s.h={}
        for k,D in R.items():
            ix={a:i for i,a in enumerate(D['ids'])};X=np.full((len(ids),s.n),np.nan)
            for j,a in enumerate(ids):
                w=D['w'][ix[a]] if a in ix else None
                if w is None: continue
                for v,t,f in zip(w,D['ts'],D['from']):
                    i,e=(f-s.t0)//H,(t-s.t0)//H
                    if e>0 and i<s.n: X[j,max(0,i):min(s.n,e)]=v/100/max(1,(t-f)/H)
            s.h[k]=X
    def totals(s,j,a,b):
        i,e=max(0,(a-s.t0)//H),min(s.n,(b-s.t0)//H);o={}
        for k,X in s.h.items():
            c=X[j,i:e]
            if len(c) and not np.isnan(c).any(): o[k]=float(c.sum())
        return o
    def spells(s,j):
        """Stretches when at least 40% of the weighted models are snowing; short breaks are bridged."""
        on=[]
        for i in range(0,120):
            X={}
            for k,x in s.h.items():
                c=x[j,max(0,i-1):i+2]
                if not np.isnan(c).any(): X[k]=1. if c.sum()>=.25 else 0.
            lead=i;w=share(X,lead) if len(X)>=3 else 0
            if w>=.4: on.append(i)
        S=[]
        for i in on:
            if S and i-S[-1][1]<=6 and i-S[-1][0]<60: S[-1][1]=i
            else: S.append([i,i])
        return [(s.t0+a*H,s.t0+(b+1)*H) for a,b in S]
def share(X,lead):
    from forecast import WT,AI
    w=next(r[1] for r in WT if lead<=r[0]);F={}
    for k in X: F.setdefault(M[k][1],[]).append(k)
    a=t=0
    for f,ks in F.items():
        u=[.5 if k in AI else 1 for k in ks]
        for k,q in zip(ks,u): z=w[f]*q/sum(u);t+=z;a+=z*X[k]
    return a/t if t else 0
def judge(sn,j,a,b):
    X=sn.totals(j,a-3*H,b+3*H);q=blend(X,min(130,max(0,(a-NOW)/H)))
    return (X,[inch(v) for v in q]) if q else None
def contests(T,sn,ids):
    for j,a in enumerate(ids):
        live=[s for s in T if s['town']==a and s['b']>NOW-6*H];sp=sn.spells(j)
        for s in live:
            if NOW>=min(s['lock'],s['st']): continue
            # the window may be refined, but it stays with the storm it was opened for, even when that storm fizzles
            o=s.setdefault('w0',[s['lock'],max(s['b'],s['lock']+6*H)]);near=[x for x in sp if x[0]<o[1] and x[1]>o[0] and abs(x[0]-o[0])<=12*H];g=None
            x=max(near,key=lambda x:min(x[1],o[1])-max(x[0],o[0])) if near else tuple(o);g=judge(sn,j,*x)
            if g: s['a'],s['b']=x;s['st']=x[0]
            if g: s['m']={k:inch(v) for k,v in g[0].items()};s['q']=g[1];s['upd']=int(NOW)
        if any(s['b']>NOW and s['town']==a and s.get('done')!=0 for s in T): continue
        for x in sp:
            if not 6*H<=x[0]-NOW<=96*H: continue
            g=judge(sn,j,*x)
            if not g or g[1][1]<1: continue
            i=f'{a}-{x[0]}'
            if any(s['id']==i or s['town']==a and s['b']>x[0]-6*H for s in T): break
            T.append({'id':i,'town':a,'lock':x[0],'st':x[0],'a':x[0],'b':x[1],'w0':list(x),'m':{k:inch(v) for k,v in g[0].items()},'q':g[1],'made':int(NOW),'upd':int(NOW)});break
# ---------- sealed calls ----------
BAD=re.compile('|'.join(['fuck','shit','cunt','nigg','fag','bitch','rape','nazi','hitler','penis','vagin','dick','cock','pussy','slut','whore','porn','retard','kike','spic','chink','kkk','jizz','cum','anus','twat','wank']))
def nick(n,pid):
    n=re.sub(r'[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2066-\u2069<>]','',str(n)).strip()[:16];k=re.sub('[^a-z]','',n.lower().translate(str.maketrans('013457@$!','oieastasi')))
    return n if n and not (BAD.search(k) and k not in('scunthorpe','dickinson','hancock','peacock','cucumber')) else 'Player '+pid[:4]
def calls(s):
    B=f'https://firestore.googleapis.com/v1/projects/{PROJ}/databases/(default)/documents/locks/{s["lock"]}/calls?pageSize=300';O=[];tok='';blk=set(load(HERE+'/blocked.json',[]));shut=min(s['lock'],s['st'])
    for _ in range(40):
        j=J(B+('&pageToken='+urllib.parse.quote(tok) if tok else ''))
        for d in j.get('documents',[]):
            f=d['fields'];u=f['u']['stringValue']
            if f['s']['stringValue']!=s['id']: continue
            v=float(f['v'].get('doubleValue',f['v'].get('integerValue',-1)));t=datetime.datetime.fromisoformat(re.sub(r'\.\d+','',f['t']['timestampValue']).replace('Z','+00:00')).timestamp();pid=hashlib.sha256(u.encode()).hexdigest()[:10]
            if 0<=v<=120 and t<=shut+60 and pid not in blk: O.append([pid,nick(f['n']['stringValue'],pid),round(v,1),int(t)])
        tok=j.get('nextPageToken')
        if not tok: break
    return sorted(O,key=lambda c:c[3])
# ---------- grading ----------
def num(v):
    v=str(v).strip()
    if v=='T': return 0.
    try: return float(v)
    except ValueError: return None # missing, or a total covering several days
def days(s,air):
    """Which daily reports cover the storm. Volunteers read the ruler about 7 AM, so their date covers the 24 hours before; airports go midnight to midnight."""
    z=ZoneInfo(A[s['town']]['tz']);C={}
    for t in range(s['a']-3*H,s['b']+3*H,H):
        d=(datetime.datetime.fromtimestamp(t,z)+datetime.timedelta(hours=0 if air else 17)).date();c=C.setdefault(d,[0,0]);c[0]+=1;c[1]+=s['a']<=t<s['b']
    return [d for d,c in C.items() if c[1]] or list(C)
def due(s): # when the last volunteer report is read
    d=max(days(s,False));return datetime.datetime(d.year,d.month,d.day,7,tzinfo=ZoneInfo(A[s['town']]['tz'])).timestamp()
def measure(s):
    a=A[s['town']];D=[days(s,False),days(s,True)];al=sorted(set(D[0]+D[1]));dy=15/69;dx=dy/math.cos(math.radians(a['lat']))
    j=J('https://data.rcc-acis.org/MultiStnData',urllib.parse.urlencode({'params':json.dumps({'bbox':f"{a['lon']-dx:.3f},{a['lat']-dy:.3f},{a['lon']+dx:.3f},{a['lat']+dy:.3f}",'sdate':str(al[0]),'edate':str(al[-1]),'elems':'snow,pcpn','meta':'name,ll,elev,sids'})}).encode());V=[]
    for q in j.get('data',[]):
        m=q['meta']
        if not m.get('ll') or m.get('elev') is None or abs(m['elev']-a['el'])>(900 if a.get('ski') else 700): continue
        if math.hypot((m['ll'][1]-a['lat'])*69,(m['ll'][0]-a['lon'])*69*math.cos(math.radians(a['lat'])))>15: continue
        air=any(re.search(r'^K?[A-Z]{3} 3$',x) for x in m.get('sids',[]));t=0
        for d in D[air]:
            i=(d-al[0]).days
            if i>=len(q['data']): t=None;break
            w,p=num(q['data'][i][0]),num(q['data'][i][1]);w=0. if w is None and p==0 else w
            if w is None: t=None;break
            t+=w
        if t is not None: V.append(t)
    return sorted(V)
score=lambda v,t:round(100*max(0,1-abs(v-t)/max(3,.75*t)))
def grade(r):
    t=r['truth'];mod=r['m'];E=[]
    for kind,k,n,v in [('p',c[0],c[1],c[2]) for c in r['calls']]+[('m',k,k,v) for k,v in mod.items()]+[('o','ours','Our forecast',r['q'][1])]:
        e=abs(v-t);beat=sum(abs(x-t)>e+1e-9 for q,x in mod.items() if not(kind=='m' and q==k));sc=score(v,t);E.append([kind,k,n,v,sc,sc+5*beat])
    r['e']=sorted(E,key=lambda x:(abs(x[3]-t),x[0]!='p'))
def run():
    os.makedirs(OUT+'/r',exist_ok=True);T=load(PREV+'/storms.json',{'storms':[]})['storms']
    if os.path.isdir(PREV+'/r'): shutil.copytree(PREV+'/r',OUT+'/r',dirs_exist_ok=True)
    R={k:json.load(open(f'{OUT}/m/{k.replace(" ","_")}.json')) for k in M if os.path.exists(f'{OUT}/m/{k.replace(" ","_")}.json')}
    OFF=load(HERE+'/official.json',{});SAME=load(HERE+'/same.json',{});ids=list(A);T=[s for s in T if s['town'] in A];contests(T,Snow(R,ids),ids)
    for s in T:
        p=f'{OUT}/r/{s["id"]}.json';r=load(p,None);shut=min(s['lock'],s['st'])
        if r is None and NOW>s['lock']+60:
            try: r={**{k:s[k] for k in('id','town','lock','st','a','b','m','q')},'calls':calls(s)};json.dump(r,open(p,'w'),separators=(',',':'))
            except Exception as e: print('calls',s['id'],repr(e)[:160]);continue
        if r: # one person, one call per storm: the newer player wins if both called it
            got={c[0] for c in r['calls']};r['calls']=[[SAME.get(c[0],c[0]),*c[1:]] for c in r['calls'] if SAME.get(c[0]) not in got]
            if 'e' in r: r['e']=[[e[0],SAME.get(e[1],e[1]),*e[2:]] for e in r['e'] if e[0]!='p' or SAME.get(e[1]) not in got]
        if r and s.get('done') is None and s['a']-s['lock']>12*H: s.update(done=0,why='moved')
        if r and A[s['town']].get('ski'):
            if s.get('why')=='moved': pass
            elif s['id'] in OFF and NOW>s['b']: r.pop('n',None);r.update(truth=round(float(OFF[s['id']][0]),1),src=str(OFF[s['id']][1]));grade(r);s.update(truth=r['truth'],done=1)
            else:
                for k in('truth','n','lo','hi','e','src'): r.pop(k,None)
                s.pop('truth',None);s.pop('done',None)
                if NOW>s['b']+7*86400: s.update(done=0,why='mountain')
        elif r and s.get('done') is None and NOW>due(s)+4*H:
            try: V=measure(s)
            except Exception as e: print('measure',s['id'],repr(e)[:160]);continue
            old=NOW-due(s)
            if len(V)>=3 or V and old>48*H: r.update(truth=round(float(np.median(V)),1),n=len(V),lo=V[0],hi=V[-1]);grade(r);s['truth']=r['truth']
            if old>40*H and 'truth' in r: s['done']=1
            elif old>96*H: s['done']=0 # nobody measured it, so it does not count
        if r: json.dump(r,open(p,'w'),separators=(',',':'))
        s['n']=len(r['calls']) if r else None
    T=[s for s in T if s['b']>NOW-21*86400]
    json.dump({'at':int(NOW),'storms':T},open(OUT+'/storms.json','w'),separators=(',',':'))
    # season: July to June, a player's ten best storms count
    d=datetime.datetime.fromtimestamp(NOW,datetime.timezone.utc);y0=datetime.datetime(d.year if d.month>=7 else d.year-1,7,1,tzinfo=datetime.timezone.utc).timestamp();P={};MT={}
    for f in sorted(os.listdir(OUT+'/r')):
        r=json.load(open(OUT+'/r/'+f))
        if 'truth' not in r or r['lock']<y0: continue
        pl=[e for e in r['e'] if e[0]=='p'];best=abs(pl[0][3]-r['truth']) if len(pl)>1 else None
        for kind,k,n,v,sc,pt in r['e']:
            if kind=='p':
                k=SAME.get(k,k);q=P.setdefault(k,{'n':n,'town':r['town'],'l':0,'pt':[],'sc':[],'w':0});q['pt'].append(pt);q['sc'].append(sc);q['w']+=best is not None and abs(v-r['truth'])<=best+1e-9
                if r['lock']>=q['l']: q.update(n=n,town=r['town'],l=r['lock'])
            else: q=MT.setdefault(r['town'],{}).setdefault(n,[]);q.append(pt)
    blk=set(load(HERE+'/blocked.json',[]));top=lambda x:sum(sorted(x,reverse=True)[:10])
    json.dump({'at':int(NOW),'p':sorted([[k,q['n'],q['town'],top(q['pt']),len(q['pt']),q['w'],round(sum(q['sc'])/len(q['sc']))] for k,q in P.items() if k not in blk],key=lambda x:-x[3]),'m':{t:{n:[top(v),len(v)] for n,v in m.items()} for t,m in MT.items()}},open(OUT+'/season.json','w'),separators=(',',':'))
    print(len(T),'contests,',sum(s['lock']>NOW for s in T),'open,',len(P),'players')
    for s in T[:6]: print(s['id'],time.strftime('%a %H:%MZ',time.gmtime(s['lock'])),round((s['b']-s['a'])/H),'h',s['q'],s.get('truth'))
if __name__=='__main__': run()
