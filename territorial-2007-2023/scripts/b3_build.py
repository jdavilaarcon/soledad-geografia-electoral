import pandas as pd, numpy as np, geopandas as gpd, json, pickle
from helpers import r1, censo, mediano, med_groups
CRS=9377
B=gpd.read_parquet('barrios.parquet'); M=gpd.read_parquet('manzanas.parquet'); A=pd.read_parquet('adultos.parquet')
MP=pd.read_parquet('manz_pu.parquet'); E=pickle.load(open('elec.pkl','rb')); cand,PU=E['cand'],E['PU']
YRS=list(PU.keys())
for k in [c for c in MP.columns if c.startswith('pu')]: M[k]=MP[k].values
bm=B.set_index('id'); M['s']=M.b.map(bm.s); M['zo']=M.b.map(bm.zo).astype(int)
A['s']=A.b.map(bm.s); A['zo']=A.b.map(bm.zo).astype(int)
TIN={1:'Popular joven',2:'Medio muy denso',3:'Consolidado'}
BINS=['e18_20','e21_25','e26_30','e31_35','e36_40','e41_45','e46_50','e51_55','e56_60','e60mas']
ELO=[18,21,26,31,36,41,46,51,56,61]; EHI=[21,26,31,36,41,46,51,56,61,85]

def elrec(D,y,full=True):
    if len(D)==0: return None
    av=np.vstack(D.av).sum(0); cv=np.vstack(D.cv).sum(0); pv=np.vstack(D.pv).sum(0); cb=np.vstack(D.cb).sum(0)
    pot=int(D.h.sum()); vot=int(av.sum())
    o=np.argsort(-av); alc=[[int(i),int(av[i])] for i in o if av[i]>0]
    r=dict(pot=pot,vot=vot,pa=r1(100*vot/pot) if pot else None,np=int(len(D)),alc=alc)
    oc=np.argsort(-cv); r['con']=[[int(i),int(cv[i])] for i in oc[:45] if cv[i]>0]
    r['vc']=int(pv.sum()); r['cb']=[int(x) for x in cb]
    r['par']={int(i):int(v) for i,v in enumerate(pv) if v>0}
    eb=[x for x in D.eb if x is not None and np.isfinite(x).all() and x.sum()>0]
    if eb and len(eb)==len(D):
        s=np.vstack(eb).sum(0); t=s.sum()
        mu=sum(x for x in D.muj if x is not None and np.isfinite(x))
        r['ee']=dict(edad_med=r1(med_groups(s,ELO,EHI)),p1825=r1(100*(s[0]+s[1])/t),p60=r1(100*s[-1]/t),pmuj=r1(100*mu/t))
    return r

# ---------------- unidades
city_c=censo(M); city_mv=mediano(A)
ZON=[];SEC=[];BAR=[]
for z in sorted(M.zo.unique()):
    ZON.append(dict(id=int(z),n=f'Zona {z}',c=censo(M[M.zo==z]),mv=mediano(A[A.zo==z]),el={}))
for s in sorted(B.s.unique()):
    z,t=divmod(int(s),10)
    SEC.append(dict(id=int(s),zo=z,ti=t,n=f'Zona {z} · {TIN[t]}',c=censo(M[M.s==s]),mv=mediano(A[A.s==s]),el={}))
for _,b in B.sort_values('id').iterrows():
    m=M[M.b==b.id]
    BAR.append(dict(id=int(b.id),n=b.n,zo=int(b.zo),s=int(b.s),ti=int(b.s)%10,c=censo(m) if len(m) else None,mv=mediano(A[A.b==b.id]),el={}))
ESP=dict(id=90,n='Puestos especiales (zona 90)',c=None,mv=None,el={})
Zd={u['id']:u for u in ZON}; Sd={u['id']:u for u in SEC}; Bd={u['id']:u for u in BAR}
CITY={}; PUO={}
for y in YRS:
    D=PU[y]
    CITY[y]=elrec(D,y)
    for z,g in D[~D.esp].groupby('zo'): Zd[int(z)]['el'][y]=elrec(g,y)
    if D.esp.any(): ESP['el'][y]=elrec(D[D.esp],y)
    for s,g in D[~D.esp].groupby('s'): Sd[int(s)]['el'][y]=elrec(g,y)
    for b,g in D[~D.esp].groupby('b'): Bd[int(b)]['el'][y]=elrec(g,y)
    L=[]
    for _,p in D.iterrows():
        r=elrec(D[D.id==p.id],y)
        r.update(id=p.id,n=p.n,z=int(p.z),zo=None if p.esp else int(p.zo),s=None if p.esp else int(p.s),b=None if p.esp else int(p.b),
                 lat=p.lat,lon=p.lon,bm=p.bm,esp=bool(p.esp))
        mm=M[M['pu'+y]==p.id]
        r['c']=censo(mm) if len(mm) and not p.esp else None
        L.append(r)
    PUO[y]=L

# ---------------- bisagras
def topcodes(y,k=4):
    return [cand[y]['alc'][i]['c'] for i,v in CITY[y]['alc'] if cand[y]['alc'][i]['c'].startswith('A')][:k]
BIS={}
for y in YRS:
    C=cand[y]['alc']; W,Rr=topcodes(y,2); wi=int(W[1:]); ri=int(Rr[1:])
    cv=dict((i,v) for i,v in CITY[y]['alc'])
    valid=sum(v for i,v in CITY[y]['alc'] if C[i]['c'].startswith('A') or C[i]['c']=='B')
    Mg=cv.get(wi,0)-cv.get(ri,0)
    def level(units):
        rows=[]
        for uid,el in units:
            if not el: continue
            d=dict(el['alc']); vw=d.get(wi,0); vr=d.get(ri,0)
            val=sum(v for i,v in el['alc'] if C[i]['c'].startswith('A') or C[i]['c']=='B')
            net=vw-vr; rows.append([uid,vw,vr,net,r1(100*net/val) if val else None,r1(100*net/Mg),0,1 if val and abs(100*net/val)<5 else 0,val])
        rows.sort(key=lambda r:-r[3])
        cum=0;k=0
        for r in rows:
            if cum>Mg or r[3]<=0: break
            cum+=r[3]; r[6]=1; k+=1
        if cum<=Mg:
            for r in rows: r[6]=0
            k=0
        ren=sum(r[7] for r in rows); renv=sum(r[8] for r in rows if r[7])
        solo=sum(1 for r in rows if r[3]>Mg)
        return dict(rows=[r[:8] for r in rows],k=k,npos=sum(1 for r in rows if r[3]>0),n=len(rows),ren=ren,renv=renv,solo=solo)
    lv=dict(zon=level([(u['id'],u['el'].get(y)) for u in ZON]+([(90,ESP['el'].get(y))] if ESP['el'].get(y) else [])),
            sec=level([(u['id'],u['el'].get(y)) for u in SEC]),
            bar=level([(u['id'],u['el'].get(y)) for u in BAR]),
            pu=level([(p['id'],p) for p in PUO[y]]))
    BIS[y]=dict(W=W,R=Rr,M=int(Mg),valid=int(valid),sw=r1(50*Mg/valid,2),lv=lv)

# ---------------- otros análisis
def nep(v):
    v=np.array([x for x in v if x>0],float); s=v/v.sum(); return r1(1/(s**2).sum(),2)
EX={}
for y in YRS:
    C=cand[y]['alc']; tc=topcodes(y,4); ti=[int(c[1:]) for c in tc]
    P=[p for p in PUO[y] if not p['esp'] and p['c']]
    df=pd.DataFrame([dict(id=p['id'],pot=p['pot'],vot=p['vot'],pa=p['pa'],ipm=p['c']['ipm'],estr=p['c']['estrato_prom'],sup=p['c']['pct_ed_superior'],
        val=sum(v for i,v in p['alc'] if C[i]['c'].startswith('A') or C[i]['c']=='B'),**{c:dict(p['alc']).get(i,0) for c,i in zip(tc,ti)}) for p in P])
    for c in tc: df['sh_'+c]=100*df[c]/df.val
    q=pd.qcut(df.ipm,5,labels=False,duplicates='drop'); df['q']=q
    rows=[]
    for k,g in df.groupby('q'):
        rows.append([f'Q{k+1}: IPM {g.ipm.min():.0f}–{g.ipm.max():.0f}']+[r1(100*g[c].sum()/g.val.sum()) for c in tc]+[r1(100*g.vot.sum()/g.pot.sum()),int(g.vot.sum()),int(len(g))])
    ce={c:r1(np.corrcoef(df['sh_'+c],df.ipm)[0,1],2) for c in tc}
    cs={c:r1(np.corrcoef(df['sh_'+c],df.sup)[0,1],2) for c in tc}
    part={}
    for u in ZON:
        el=u['el'].get(y)
        if el: part[u['id']]=[el['pot'],el['vot'],el['pa']]
    if ESP['el'].get(y): e=ESP['el'][y]; part[90]=[e['pot'],e['vot'],e['pa']]
    cy=CITY[y]; d=dict((C[i]['c'],v) for i,v in cy['alc'])
    bl=dict(blanco=d.get('B',0),nulo=d.get('N',0),nomarc=d.get('M',0),tot=cy['vot'])
    nepa=nep([v for i,v in cy['alc'] if C[i]['c'].startswith('A')]); nepc=nep(list(cy['par'].values()))
    # concentración de concejales electos (por zona)
    CC=cand[y]['con']; potz=np.array([u['el'][y]['pot'] if u['el'].get(y) else 0 for u in ZON],float); potz=potz/potz.sum()
    conc=[]
    for i,c in enumerate(CC):
        if not c['e']: continue
        vz=np.array([dict(u['el'][y]['con']).get(i,0) if u['el'].get(y) else 0 for u in ZON],float)
        # 'con' solo guarda top 45; recalcular desde puestos
        vz=np.zeros(len(ZON)); vs={}; vp=[]
        for p,raw in zip(PUO[y],PU[y].itertuples()):
            v=raw.cv[i]
            if raw.esp: continue
            vz[[u['id'] for u in ZON].index(p['zo'])]+=v; vs[p['s']]=vs.get(p['s'],0)+v; vp.append((v,p['n']))
        tot=vz.sum()+sum(PU[y][PU[y].esp].cv.map(lambda a:a[i]))
        if tot<=0: continue
        sh=vz/vz.sum(); Dd=0.5*np.abs(sh-potz).sum()
        zi=int(np.argmax(vz)); si=max(vs,key=vs.get); vp.sort(reverse=True)
        cls='Dispersa' if Dd<.2 else 'Intermedia' if Dd<.35 else 'Concentrada'
        conc.append([c['n'],cand[y]['par'][c['p']]['n'],int(tot),r1(Dd,2),ZON[zi]['n'],r1(100*vz[zi]/vz.sum()),Sd[si]['n'],r1(100*vs[si]/vz.sum()),vp[0][1],r1(100*sum(v for v,_ in vp[:3])/vz.sum()),cls])
    conc.sort(key=lambda r:-r[2])
    ins={}
    for u in ZON:
        el=u['el'].get(y)
        if el and u['mv']: ins[u['id']]=[el['pot'],u['mv']['n'],r1(el['pot']/u['mv']['n'],2)]
    EX[y]=dict(grad=dict(c=tc,rows=rows),ce=ce,cs=cs,cpe=r1(np.corrcoef(df.pa,df.ipm)[0,1],2),part=part,bl=bl,nepa=nepa,nepc=nepc,conc=conc,ins=ins)

# persistencia territorial: correlación entre manzanas (ponderada por población) del % de candidatos entre años
shares={}
for y in YRS:
    C=cand[y]['alc']; tc=topcodes(y,3)
    pm={p['id']:p for p in PUO[y]}
    for c in tc:
        i=int(c[1:])
        sh={k:100*dict(p['alc']).get(i,0)/max(1,sum(v for j,v in p['alc'] if C[j]['c'].startswith('A') or C[j]['c']=='B')) for k,p in pm.items()}
        shares[(y,c)]=M['pu'+y].map(sh).values
w=M.TP27_PERSO.values
def wc(a,b):
    ma=np.average(a,weights=w); mb=np.average(b,weights=w)
    return np.average((a-ma)*(b-mb),weights=w)/np.sqrt(np.average((a-ma)**2,weights=w)*np.average((b-mb)**2,weights=w))
PERS=[]
keys=list(shares)
for i,(y1,c1) in enumerate(keys):
    for (y2,c2) in keys[i+1:]:
        if y2<=y1: continue
        PERS.append([y1,cand[y1]['alc'][int(c1[1:])]['n'],cand[y1]['alc'][int(c1[1:])]['p'],y2,cand[y2]['alc'][int(c2[1:])]['n'],cand[y2]['alc'][int(c2[1:])]['p'],r1(wc(shares[(y1,c1)],shares[(y2,c2)]),2)])
PERS.sort(key=lambda r:-abs(r[6]))

TIP={}
for y in YRS:
    D=PU[y]; D2=D[~D.esp].copy(); D2['ti']=D2.s%10
    TIP[y]={int(t):elrec(g,y) for t,g in D2.groupby('ti')}
TIPC={int(t):censo(M[M.s%10==t]) for t in [1,2,3]}; TIPM={int(t):mediano(A[A.s%10==t]) for t in [1,2,3]}
DATA=dict(tip=TIP,tipc=TIPC,tipm=TIPM,years=YRS,cand=cand,city=CITY,cityc=city_c,citymv=city_mv,zon=ZON,esp=ESP,sec=SEC,bar=BAR,pu=PUO,bis=BIS,ex=EX,pers=PERS[:40])
json.dump(DATA,open('data.json','w'),ensure_ascii=False,separators=(',',':'),default=lambda o:int(o) if isinstance(o,(np.integer,)) else float(o))

# ---------------- geometrías
def gj(g,props):
    g=g.to_crs(4326); g['geometry']=g.geometry.simplify(0.00004,preserve_topology=True)
    feats=[]
    for _,r in g.iterrows():
        geo=json.loads(gpd.GeoSeries([r.geometry]).to_json())['features'][0]['geometry']
        def rnd(c): return [rnd(x) for x in c] if isinstance(c[0],list) else [round(c[0],5),round(c[1],5)]
        geo['coordinates']=rnd(geo['coordinates'])
        feats.append(dict(type='Feature',properties={k:(int(r[k]) if isinstance(r[k],(np.integer,int)) else r[k]) for k in props},geometry=geo))
    return dict(type='FeatureCollection',features=feats)
Bg=B[['id','zo','s','geometry']].copy(); Bg['zo']=Bg.zo.astype(int)
GEO=dict(bar=gj(Bg,['id']),sec=gj(Bg[['s','geometry']].dissolve('s').reset_index().rename(columns={'s':'id'})[['id','geometry']],['id']),
         zon=gj(Bg[['zo','geometry']].dissolve('zo').reset_index().rename(columns={'zo':'id'})[['id','geometry']],['id']))
Mg=M[['geometry']+['pu'+y for y in YRS]].copy(); Mg['geometry']=Mg.geometry.buffer(8)
GEO['inf']={}
for y in YRS:
    d=Mg.dissolve('pu'+y).reset_index().rename(columns={'pu'+y:'id'}); d['geometry']=d.geometry.buffer(-8).buffer(0)
    GEO['inf'][y]=gj(d[['id','geometry']],['id'])
json.dump(GEO,open('geo.json','w'),separators=(',',':'))
import os; print('data',os.path.getsize('data.json')/1e6,'geo',os.path.getsize('geo.json')/1e6)
for y in YRS:
    b=BIS[y]; C=cand[y]['alc']; print(y,C[int(b['W'][1:])]['n'],'vs',C[int(b['R'][1:])]['n'],'M',b['M'],'pp',r1(100*b['M']/b['valid']),'sw',b['sw'],{k:(v['k'],v['npos'],v['n'],v['ren'],v['solo']) for k,v in b['lv'].items()},'part',CITY[y]['pa'],'nep',EX[y]['nepa'],EX[y]['nepc'])
