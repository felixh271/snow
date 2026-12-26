"""Picks the towns people play in. Run by hand when the list should change; needs the inputs in /tmp/g (cities, ski, observers, normals, model grids).
A town qualifies when enough people within 15 miles, at a similar height, measured snow lately, and a normal winter brings 15 inches."""
import json,math,re,os
HERE=os.path.dirname(os.path.abspath(__file__))
import numpy as np
from scipy.spatial import cKDTree
G='/tmp/g/';C=json.load(open(G+'cities.json'));K=json.load(open(G+'ski.json'));O=json.load(open('/tmp/observers.json'));N=json.load(open('/tmp/normals.json'))
def xyz(la,lo):
    la,lo=np.radians(la),np.radians(lo);return np.c_[np.cos(la)*np.cos(lo),np.cos(la)*np.sin(lo),np.sin(la)]
R=3959;O=[o for o in O if o[4] is not None];N=[n for n in N if n[4] is not None]
oll=np.array([[o[2],o[3]] for o in O]);oe=np.array([o[4] for o in O]);ot=cKDTree(xyz(oll[:,0],oll[:,1]));nll=np.array([[n[2],n[3]] for n in N]);ne=np.array([n[4] for n in N]);nv=np.array([n[5] for n in N]);nt=cKDTree(xyz(nll[:,0],nll[:,1]))
def info(la,lo,el=None,tol=700):
    p=xyz(np.array([la]),np.array([lo]))[0]
    if el is None:
        q=ot.query_ball_point(p,5/R) or ot.query_ball_point(p,10/R)
        if not q: return None
        el=float(np.median(oe[q]))
    q=[i for i in ot.query_ball_point(p,15/R) if abs(oe[i]-el)<=tol];d,i=nt.query(p,12);ok=[(a*R,b) for a,b in zip(d,i) if a*R<35 and abs(ne[b]-el)<=1000][:4]
    return el,len(q),(float(np.average([nv[b] for _,b in ok],weights=[1/(a+3) for a,_ in ok])) if ok else None)
A=[]
def far(la,lo,mi): return all(math.hypot((a['lat']-la)*69,(a['lon']-lo)*69*math.cos(math.radians(la)))>=mi for a in A if not a.get('ski'))
for n,s,pop,la,lo,f in sorted(C,key=lambda c:-c[2]):
    if f=='PPLX' or s in('AK','HI') or not far(la,lo,28 if lo>-100 else 38): continue
    i=info(la,lo)
    if not i or i[1]<4 or i[2] is None or i[2]<15: continue
    A.append({'n':re.sub(r' \(.*\)','',n),'st':s,'lat':round(la,4),'lon':round(lo,4),'el':round(i[0]),'obs':i[1],'yr':round(i[2]),'pop':pop})
nt_=len(A)
for n,la,lo,base,top in K:
    i=info(la,lo,base,900)
    if not i or i[1]<3: print('ski skipped',n,i);continue
    if any(x['n']==n and abs(x['lat']-la)<.2 for x in A): print('already a town',n);continue
    s=O[ot.query(xyz(np.array([la]),np.array([lo]))[0])[1]][0]
    A.append({'n':n,'st':s,'lat':la,'lon':lo,'el':base,'top':top,'obs':i[1],'yr':round(i[2]) if i[2] else None,'ski':1})
seen=set()
for a in A:
    a['id']=re.sub('[^a-z0-9]+','-',(a['n']+' '+a['st']).lower()).strip('-');assert a['id'] not in seen,a;seen.add(a['id'])
P=xyz(np.array([a['lat'] for a in A]),np.array([a['lon'] for a in A]));ix={}
for k,nx in {'HRRR':1799,'RRFS':1799,'HRDPS':2540,'RDPS':1140,'Euro':1440,'Euro_AI':1440,'GFS':3072,'GFS_AI':1440,'Canada':2400,'UK_Met':2560}.items():
    g=np.fromfile(G+k+'.bin','f4').reshape(-1,2);m=(g[:,0]>22)&(g[:,0]<52)&(g[:,1]>-128)&(g[:,1]<-64);w=np.flatnonzero(m);d,i=cKDTree(xyz(g[w,0],g[w,1])).query(P);f=w[i]
    ix[k.replace('_',' ')]=[[int(j//nx),int(j%nx)] if q*R<18 else None for j,q in zip(f,d)];print(k,'miles off, worst',round(float(np.max(np.where(d*R<18,d*R,0))),1),'uncovered',sum(q*R>=18 for q in d))
from timezonefinder import TimezoneFinder
Z=TimezoneFinder()
for a in A: a['tz']=Z.timezone_at(lat=a['lat'],lng=a['lon'])
json.dump(A,open(HERE+'/arenas.json','w'),separators=(',',':'));json.dump(ix,open(HERE+'/grid.json','w'),separators=(',',':'))
from collections import Counter
print(nt_,'towns',len(A)-nt_,'mountains',Counter(a['st'] for a in A));print([a for a in A if a['st'] in('NH','VT')])
