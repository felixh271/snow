"""Builds places.json, the list of Northeast towns the search bar knows by heart.
Needs: pip install geonamescache, and codes.js from the npm package "zipcodes" as the first argument. Places from GeoNames (CC BY 4.0).
Towns with population 0 come from ZIP codes, whose coordinates can be miles off, so the site looks up the exact spot when one is picked."""
import json,re,sys,unicodedata,geonamescache
JUNK=re.compile(r'\d|office|medical|firms|\birs\b|\bdept|\bva\b|univers|college$|bank|insur|company|\binc\b|mutual|electric|service|\bhosp|\bgov',re.I)
ST='VT NH ME MA CT RI NY'.split();X={'st':'saint','mt':'mount','e':'east','w':'west','n':'north','s':'south','ctr':'center','jct':'junction','ft':'fort','pt':'point','hts':'heights','spgs':'springs','spg':'spring','vly':'valley','hbr':'harbor','fls':'falls','lk':'lake','pk':'park','is':'island','bch':'beach','vlg':'village','cor':'corner','cors':'corners','brg':'bridge','crk':'creek'}
def full(n):
    w=re.sub(r'[.]','',n).split();return ' '.join(X.get(t.lower(),t).title() if t.lower() in X and len(w)>1 else t for t in w)
key=lambda n:re.sub(r'[^a-z0-9]+',' ',unicodedata.normalize('NFD',full(n)).encode('ascii','ignore').decode().lower()).strip()
G={s:{} for s in ST}
for c in geonamescache.GeonamesCache(min_city_population=500).get_cities().values():
    if c['countrycode']=='US' and c['admin1code'] in G and not JUNK.search(c['name']):
        k=key(c['name']);o=G[c['admin1code']].get(k)
        if not o or o[3]<c['population']: G[c['admin1code']][k]=[full(c['name']),round(c['latitude'],3),round(c['longitude'],3),c['population']]
Z={}
s=open(sys.argv[1]).read();codes=json.loads(s[s.index('{'):s.index('};')+1] if '};' in s else s[s.index('{'):s.rindex('}')+1])
for z in codes.values():
    if z.get('state') in G and z.get('latitude'): Z.setdefault((z['state'],key(z['city'])),[]).append(z)
for (t,k),v in Z.items():
    if k not in G[t] and not JUNK.search(v[0]['city']): v=sorted(v,key=lambda z:z['zip'])[0];G[t][k]=[full(v['city'].title() if v['city'].isupper() else v['city']),round(v['latitude'],3),round(v['longitude'],3),0]
G['NY'].pop('new york',None)
json.dump({t:sorted(v.values()) for t,v in G.items()},open(sys.argv[2],'w'),separators=(',',':'),ensure_ascii=False)
print({t:len(v) for t,v in G.items()})
