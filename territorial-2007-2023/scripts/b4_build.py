import pandas as pd, numpy as np, geopandas as gpd, json, pickle
from helpers import r1, censo, mediano, med_groups
CRS=9377
ZPN=['Norte','Noroccidente','Nororiente','Suroriente','Sur','Suroccidente']
B=gpd.read_parquet('barrios.parquet').merge(pd.read_parquet('zona_user.parquet'),on='id')
B['zp']=B.zu.map({n:i+1 for i,n in enumerate(ZPN)}).astype(int)
M=gpd.read_parquet('manzanas.parquet'); A=pd.read_parquet('adultos.parquet')
MP=pd.read_parquet('manz_pu.parquet'); E=pickle.load(open('elec.pkl','rb')); cand,PU=E['cand'],E['PU']
YRS=list(PU.keys())
for k in [c for c in MP.columns if c.startswith('pu')]: M[k]=MP[k].values
bm=B.set_index('id')
M['zp']=M.b.map(bm.zp).astype(int); M['zo']=M.b.map(bm.zo).astype(int); M['ti']=M.b.map(bm.s)%10
M['st']=M.SETU_CCDGO.astype(int); M['sc']=M.st*100+M.SECU_CCDGO.astype(int)
mk=M.set_index('COD_DANE_A')
A=A[A.COD_DANE_ANM.isin(mk.index)].copy()
for c in ['zp','zo','st','sc']: A[c]=A.COD_DANE_ANM.map(mk[c]).astype(int)
def mode_w(df,key,val,w='TP27_PERSO'):
    return df.groupby([key,val])[w].sum().reset_index().sort_values(w).groupby(key)[val].last()
# barrio -> sector principal ; sector / sección -> zona propia principal
B['st']=B.id.map(mode_w(M,'b','st'))
m=B.st.isna()
if m.any():
    nn=gpd.sjoin_nearest(B[m][['id','geometry']],M[['st','geometry']]).drop_duplicates('id').set_index('id').st
    B.loc[m,'st']=B.loc[m,'id'].map(nn)
B['st']=B.st.astype(int)
st_zp=mode_w(M,'st','zp'); sc_zp=mode_w(M,'sc','zp')
TIN={1:'Popular joven',2:'Medio muy denso',3:'Consolidado'}
BINS=['e18_20','e21_25','e26_30','e31_35','e36_40','e41_45','e46_50','e51_55','e56_60','e60mas']
ELO=[18,21,26,31,36,41,46,51,56,61]; EHI=[21,26,31,36,41,46,51,56,61,85]

# ---------- puestos: zona propia, sector y sección (manzana más cercana)
Mpt=M[['st','sc','geometry']].copy()
for y in YRS:
    D=PU[y]; D['zp']=D.b.map(bm.zp)
    g=gpd.GeoDataFrame(D[['id']],geometry=gpd.points_from_xy(D.x,D.yy),crs=CRS)
    nn=gpd.sjoin_nearest(g,Mpt,distance_col='d').drop_duplicates('id').set_index('id')
    D['st']=D.id.map(nn.st); D['sc']=D.id.map(nn.sc)
    D.loc[D.esp,['zp','st','sc']]=np.nan

def elrec(D,y):
    if len(D)==0: return None
    av=np.vstack(D.av).sum(0); cv=np.vstack(D.cv).sum(0); pv=np.vstack(D.pv).sum(0); cb=np.vstack(D.cb).sum(0)
    pot=int(D.h.sum()); vot=int(av.sum())
    o=np.argsort(-av); r=dict(pot=pot,vot=vot,pa=r1(100*vot/pot) if pot else None,np=int(len(D)),alc=[[int(i),int(av[i])] for i in o if av[i]>0])
    oc=np.argsort(-cv); r['con']=[[int(i),int(cv[i])] for i in oc[:19] if cv[i]>0]
    r['vc']=int(pv.sum()); r['cb']=[int(x) for x in cb]; r['par']={int(i):int(v) for i,v in enumerate(pv) if v>0}
    eb=[x for x in D.eb if x is not None and np.isfinite(x).all() and x.sum()>0]
    if eb and len(eb)==len(D):
        s=np.vstack(eb).sum(0); t=s.sum(); mu=sum(x for x in D.muj if x is not None and np.isfinite(x))
        r['ee']=dict(edad_med=r1(med_groups(s,ELO,EHI)),p1825=r1(100*(s[0]+s[1])/t),p60=r1(100*s[-1]/t),pmuj=r1(100*mu/t))
    return r

# ---------- unidades
U={}
U['zp']=[dict(id=i+1,n=n,c=censo(M[M.zp==i+1]),mv=mediano(A[A.zp==i+1]),nb=int((B.zp==i+1).sum()),el={}) for i,n in enumerate(ZPN)]
U['zr']=[dict(id=int(z),n=f'Zona registral {z}',zp=int(mode_w(M,'zo','zp')[z]),c=censo(M[M.zo==z]),mv=mediano(A[A.zo==z]),el={}) for z in sorted(M.zo.unique())]
U['st']=[dict(id=int(s),n=f'Sector {s:02d}',zp=int(st_zp[s]),c=censo(M[M.st==s]),mv=mediano(A[A.st==s]),el={}) for s in sorted(M.st.unique())]
U['sc']=[dict(id=int(s),n=f'Sección {s//100:02d}-{s%100:02d}',st=int(s//100),zp=int(sc_zp[s]),c=censo(M[M.sc==s]),mv=mediano(A[A.sc==s]),el={}) for s in sorted(M.sc.unique())]
U['bar']=[]
for _,b in B.sort_values('id').iterrows():
    mm=M[M.b==b.id]
    U['bar'].append(dict(id=int(b.id),n=b.n,zp=int(b.zp),zo=int(b.zo),st=int(b.st),ti=int(b.s)%10,zm=b.zu_m,c=censo(mm) if len(mm) else None,mv=mediano(A[A.b==b.id]),nmz=int(len(mm)),el={}))
ESP=dict(id=90,n='Puestos especiales (zona 90)',el={})
KEY={'zp':'zp','zr':'zo','st':'st','sc':'sc','bar':'b'}
Ud={k:{u['id']:u for u in v} for k,v in U.items()}
CITY={}; PUO={}; TIP={}
for y in YRS:
    D=PU[y]; CITY[y]=elrec(D,y); N=D[~D.esp]
    for k,col in KEY.items():
        for v,g in N.groupby(col): Ud[k][int(v)]['el'][y]=elrec(g,y)
    if D.esp.any(): ESP['el'][y]=elrec(D[D.esp],y)
    TIP[y]={int(t):elrec(g,y) for t,g in N.assign(ti=N.s%10).groupby('ti')}
    L=[]
    for _,p in D.iterrows():
        r=elrec(D[D.id==p.id],y)
        r.update(id=p.id,n=p.n,z=int(p.z),esp=bool(p.esp),lat=p.lat,lon=p.lon,bm=p.bm,
                 **({k:None for k in ['zp','zo','st','sc','b','ti']} if p.esp else dict(zp=int(p.zp),zo=int(p.zo),st=int(p.st),sc=int(p.sc),b=int(p.b),ti=int(p.s)%10)))
        mm=M[M['pu'+y]==p.id]; r['c']=censo(mm) if len(mm) and not p.esp else None
        L.append(r)
    PUO[y]=L
TIPC={t:censo(M[M.ti==t]) for t in [1,2,3]}; TIPM={t:mediano(A[A.b.map(bm.s)%10==t]) for t in [1,2,3]}

# ---------- bisagras
def topcodes(y,k=4): return [cand[y]['alc'][i]['c'] for i,v in CITY[y]['alc'] if cand[y]['alc'][i]['c'].startswith('A')][:k]
def isval(C,i): return C[i]['c'].startswith('A') or C[i]['c']=='B'
BIS={}
for y in YRS:
    C=cand[y]['alc']; W,Rr=topcodes(y,2); wi,ri=int(W[1:]),int(Rr[1:])
    cv=dict(CITY[y]['alc']); valid=sum(v for i,v in CITY[y]['alc'] if isval(C,i)); Mg=cv.get(wi,0)-cv.get(ri,0)
    def level(units):
        rows=[]
        for uid,el in units:
            if not el: continue
            d=dict(el['alc']); vw=d.get(wi,0); vr=d.get(ri,0); val=sum(v for i,v in el['alc'] if isval(C,i)); net=vw-vr
            rows.append([uid,vw,vr,net,r1(100*net/val) if val else None,r1(100*net/Mg),0,1 if val and abs(100*net/val)<5 else 0,r1(50*Mg/val) if val else None,r1(100*val/valid),val])
        rows.sort(key=lambda r:-r[3]); cum=0; k=0
        for r in rows:
            if cum>Mg or r[3]<=0: break
            cum+=r[3]; r[6]=1; k+=1
        if cum<=Mg:
            for r in rows: r[6]=0
            k=0
        return dict(rows=[r[:10] for r in rows],k=k,npos=sum(1 for r in rows if r[3]>0),n=len(rows),ren=sum(r[7] for r in rows),
                    flip=sum(1 for r in rows if r[8] is not None and r[8]<=100))
    lv={k:level([(u['id'],u['el'].get(y)) for u in U[k]]) for k in U}
    lv['pu']=level([(p['id'],p) for p in PUO[y]])
    BIS[y]=dict(W=W,R=Rr,M=int(Mg),valid=int(valid),sw=r1(50*Mg/valid,2),lv=lv)

# ---------- otros análisis
def nep(v):
    v=np.array([x for x in v if x>0],float); s=v/v.sum(); return r1(1/(s**2).sum(),2)
EX={}
for y in YRS:
    C=cand[y]['alc']; tc=topcodes(y,4); ti=[int(c[1:]) for c in tc]
    P=[p for p in PUO[y] if not p['esp'] and p['c']]
    df=pd.DataFrame([dict(id=p['id'],pot=p['pot'],vot=p['vot'],pa=p['pa'],ipm=p['c']['ipm'],sup=p['c']['pct_ed_superior'],
        val=sum(v for i,v in p['alc'] if isval(C,i)),**{c:dict(p['alc']).get(i,0) for c,i in zip(tc,ti)}) for p in P])
    for c in tc: df['sh_'+c]=100*df[c]/df.val
    df['q']=pd.qcut(df.ipm,5,labels=False,duplicates='drop')
    rows=[[f'Q{k+1}: IPM {g.ipm.min():.0f}–{g.ipm.max():.0f}']+[r1(100*g[c].sum()/g.val.sum()) for c in tc]+[r1(100*g.vot.sum()/g.pot.sum()),int(g.vot.sum()),int(len(g))] for k,g in df.groupby('q')]
    part={k:{u['id']:[u['el'][y]['pot'],u['el'][y]['vot'],u['el'][y]['pa'],u['el'][y]['np']] for u in U[k] if u['el'].get(y)} for k in ['zp','zr','st']}
    if ESP['el'].get(y): e=ESP['el'][y]; part['zr'][90]=[e['pot'],e['vot'],e['pa'],e['np']]
    ins={k:{u['id']:[u['el'][y]['pot'],u['mv']['n'],r1(u['el'][y]['pot']/u['mv']['n'],2)] for u in U[k] if u['el'].get(y) and u['mv']} for k in ['zp','zr','st']}
    cy=CITY[y]; d=dict((C[i]['c'],v) for i,v in cy['alc'])
    bl=dict(blanco=d.get('B',0),nulo=d.get('N',0),nomarc=d.get('M',0),tot=cy['vot'])
    CC=cand[y]['con']; potz=np.array([u['el'][y]['pot'] if u['el'].get(y) else 0 for u in U['zp']],float); potz/=potz.sum()
    conc=[]
    raw=PU[y]
    for i,c in enumerate(CC):
        if not c['e']: continue
        vz=np.zeros(6); vs={}; vp=[]
        for _,p in raw.iterrows():
            if p.esp: continue
            v=p.cv[i]; vz[int(p.zp)-1]+=v; vs[int(p.st)]=vs.get(int(p.st),0)+v; vp.append((v,p.n))
        tot=vz.sum()+sum(raw[raw.esp].cv.map(lambda a:a[i]))
        if vz.sum()<=0: continue
        sh=vz/vz.sum(); Dd=0.5*np.abs(sh-potz).sum(); zi=int(np.argmax(vz)); si=max(vs,key=vs.get); vp.sort(reverse=True)
        conc.append([c['n'],cand[y]['par'][c['p']]['n'],int(tot),r1(Dd,2),ZPN[zi],r1(100*vz[zi]/vz.sum()),f'Sector {si:02d}',r1(100*vs[si]/vz.sum()),vp[0][1],r1(100*sum(v for v,_ in vp[:3])/vz.sum()),
                     'Dispersa' if Dd<.2 else 'Intermedia' if Dd<.35 else 'Concentrada'])
    conc.sort(key=lambda r:-r[2])
    EX[y]=dict(grad=dict(c=tc,rows=rows),ce={c:r1(np.corrcoef(df['sh_'+c],df.ipm)[0,1],2) for c in tc},cpe=r1(np.corrcoef(df.pa,df.ipm)[0,1],2),
               part=part,ins=ins,bl=bl,nepa=nep([v for i,v in cy['alc'] if C[i]['c'].startswith('A')]),nepc=nep(list(cy['par'].values())),conc=conc)
old=json.load(open('data.json'))  # salida de b3_build.py (persistencia territorial y nombres)
FIX={'Rodolfo Ucros Rosales':'Rodolfo Ucrós Rosales','Elvira Patricia Gutierrez Hernandez':'Elvira Patricia Gutiérrez Hernández','Alcira Paola Sandoval Ibañez':'Alcira Paola Sandoval Ibáñez','Jose Joao Herrera Iranzo':'José Joao Herrera Iranzo','Jose Alberto Zapata Guerrero':'José Alberto Zapata Guerrero','Franco Asis Castellanos Niebles':'Franco Asís Castellanos Niebles'}
for y in old['cand']:
    for c in old['cand'][y]['alc']: c['n']=FIX.get(c['n'],c['n'])
DATA=dict(years=YRS,zpn=ZPN,cand=old['cand'],city=CITY,cityc=censo(M),citymv=mediano(A),U=U,esp=ESP,pu=PUO,bis=BIS,ex=EX,pers=old['pers'],tip=TIP,tipc=TIPC,tipm=TIPM)
for y in YRS: DATA['cand'][y]['con']=cand[y]['con']
json.dump(DATA,open('site/data.json','w'),ensure_ascii=False,separators=(',',':'),default=lambda o:int(o) if isinstance(o,np.integer) else float(o))

# ---------- geometrías
def gj(g,props,tol=0.00004,nd=5):
    g=g.to_crs(4326); g['geometry']=g.geometry.simplify(tol,preserve_topology=True)
    feats=[]
    for _,r in g.iterrows():
        geo=json.loads(gpd.GeoSeries([r.geometry]).to_json())['features'][0]['geometry']
        def rnd(c): return [rnd(x) for x in c] if isinstance(c[0],list) else [round(c[0],nd),round(c[1],nd)]
        geo['coordinates']=rnd(geo['coordinates'])
        feats.append(dict(type='Feature',properties={k:(int(r[k]) if isinstance(r[k],(np.integer,int)) else r[k]) for k in props},geometry=geo))
    return dict(type='FeatureCollection',features=feats)
def dis(df,col):
    d=df[[col,'geometry']].copy(); d['geometry']=d.geometry.buffer(8); d=d.dissolve(col).reset_index().rename(columns={col:'id'})
    d['geometry']=d.geometry.buffer(-8).buffer(0); return d[['id','geometry']]
Bg=B[['id','zp','zo','geometry']].copy()
GEO=dict(bar=gj(Bg,['id']),zp=gj(Bg[['zp','geometry']].dissolve('zp').reset_index().rename(columns={'zp':'id'}),['id']),
         zr=gj(Bg[['zo','geometry']].dissolve('zo').reset_index().rename(columns={'zo':'id'}),['id']),
         st=gj(dis(M,'st'),['id']),sc=gj(dis(M,'sc'),['id']))
GEO['inf']={}
for y in YRS: GEO['inf'][y]=gj(dis(M,'pu'+y),['id'])
json.dump(GEO,open('site/geo.json','w'),separators=(',',':'))
# ---------- manzanas (capa de consulta)
ag=np.vstack([M[f'TP34_{k}_EDA'].values for k in range(1,10)]).T
EDL=[0,10,20,30,40,50,60,70,80]; EDH=[10,20,30,40,50,60,70,80,95]
est=np.vstack([M[f'TP19_EE_E{k}'].values for k in range(1,7)]).T; et=est.sum(1)
edu=M.TP51_13_ED+M.TP51PRIMAR+M.TP51SECUND+M.TP51SUPERI+M.TP51POSTGR
inet=M.TP19_INTE1+M.TP19_INTE2
MZ=[]
for i,(_,m) in enumerate(M.iterrows()):
    MZ.append([m.COD_DANE_A,int(m.b),int(m.st),int(m.sc),int(m.zp),int(m.TP27_PERSO),int(m.TVIVIENDA),int(m.TP16_HOG),
        r1(med_groups(ag[i],EDL,EDH)) if ag[i].sum() else None,r1((est[i]*np.arange(1,7)).sum()/et[i],2) if et[i] else None,
        r1(100*(m.TP51SUPERI+m.TP51POSTGR)/edu.iloc[i]) if edu.iloc[i] else None,r1(100*m.TP19_INTE1/inet.iloc[i]) if inet.iloc[i] else None,
        r1(m.ipm),m.LABEL,r1(100*m.TP34_7_EDA/m.TP27_PERSO+100*(m.TP34_8_EDA+m.TP34_9_EDA)/m.TP27_PERSO) if m.TP27_PERSO else None,TIN.get(int(m.ti)),int(m.zo)])
Mg=M[['geometry']].copy(); Mg['i']=range(len(M))
mzg=gj(Mg,['i'],tol=0.00001,nd=6)
json.dump(dict(cols=['cod','b','st','sc','zp','pob','viv','hog','edad_med','estrato','pct_sup','pct_inet','ipm','label','pct_60m','tipo','zr'],rows=MZ,geo=mzg),open('site/mz.json','w'),ensure_ascii=False,separators=(',',':'))
import os
for f in ['data','geo','mz']: print(f,round(os.path.getsize(f'site/{f}.json')/1e6,2),'MB')
for y in YRS:
    b=BIS[y]; print(y,'M',b['M'],{k:(v['k'],v['npos'],v['n'],v['ren'],v['flip']) for k,v in b['lv'].items()})
    print('  zp rows',[(ZPN[r[0]-1],r[3],r[4],r[5],r[8],r[9]) for r in b['lv']['zp']['rows']])
print({u['n']:(u['nb'],u['c']['pob'],u['c']['ipm'],u['mv']['edad_med'],u['el']['2023']['np'],u['el']['2023']['pot'],u['el']['2023']['pa']) for u in U['zp']})
