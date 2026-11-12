import pandas as pd, numpy as np, geopandas as gpd, json
from common import short, COL, CLN
from shapely.geometry import mapping
o=pd.read_pickle('out_final.pkl'); B=pd.read_parquet('master_puesto.parquet'); C=pd.read_parquet('cand_puesto.parquet')
C['puesto']=C.puesto.astype(str).str.zfill(2); C['nombre']=C.candidato.map(short)
key=['anio','municipio','zona','puesto']
def pid(r): return f"{r['anio']}-{'B' if r['municipio']=='BARRANQUILLA' else 'S'}-{int(r['zona'])}-{r['puesto']}"
B['id']=B.apply(pid,axis=1)
R=lambda v,d=1: None if pd.isna(v) else round(float(v),d)
# candidates per election
cands={}
for (y,m,corp),c in C[C.tipo.isin(['candidato','blanco'])].groupby(['anio','municipio','corp']):
    t=c.groupby('nombre').votos.sum().sort_values(ascending=False); tot=t.sum()
    lst=[{'n':n,'v':int(v),'pct':R(100*v/tot,2)} for n,v in t.items() if (v/tot>=0.01 or n=='Voto en blanco')]
    cands[f"{y}|{m}|{corp}"]=lst
# per puesto votes for listed candidates
pv={}
for (y,m,corp),c in C.groupby(['anio','municipio','corp']):
    names=[d['n'] for d in cands[f"{y}|{m}|{corp}"]]
    for k,g in c.groupby(key):
        i=pid(dict(zip(key,k)))
        d={n:int(g[g.nombre==n].votos.sum()) for n in names}
        d['_otros']=int(g[(g.tipo=='candidato')&~g.nombre.isin(names)].votos.sum())
        d['_nulo']=int(g[g.tipo=='nulo'].votos.sum()); d['_nm']=int(g[g.tipo=='no_marcado'].votos.sum())
        pv.setdefault(i,{})[corp[:3]]=d
pue=[]
for _,r in B.iterrows():
    pue.append({'id':r.id,'a':int(r.anio),'m':'B' if r.municipio=='BARRANQUILLA' else 'S','z':int(r.zona),'p':r.puesto,'n':str(r.nom_puesto).strip().title(),
      'lat':R(r.lat,5),'lng':R(r.lng,5),'geo':r.precision_geo if pd.notna(r.precision_geo) else None,'esp':bool(r.especial) if pd.notna(r.especial) else True,
      'pot':int(r.potencial),'h':R(r.hombres,0),'mu':R(r.mujeres,0),
      'vA':R(r.votos_ALCALDE,0),'vG':R(r.votos_GOBERNADOR,0),'vC':R(r.votos_CONCEJO,0),'part':R(r.particip_ALCALDE),'partC':R(r.particip_CONCEJO),
      'ise':R(r.ISE,2),'cl':None if pd.isna(r.cluster) else int(r.cluster),'pob':R(r.poblacion,0),'estr':R(r.estrato_promedio,2),'sup':R(r.pct_superior),'inet':R(r.pct_internet),
      'p60':R(r.pct_60_mas),'p019':R(r.pct_0_19),'dens':R(r.densidad_hab_km2,0),'e1':R(r.pct_estrato_1),'e12':R(r.pct_estrato_12),'mix':R(r.pct_uso_mixto),'pm':R(r.pct_mujeres),
      'j':R(r.get('pct_elect_18_25'),1),'v':pv.get(r.id,{})})
# geometry simplified
P=gpd.read_parquet('poly_puesto.parquet'); P['puesto']=P.puesto.astype(str).str.zfill(2)
P['geometry']=P.geometry.simplify(18,preserve_topology=True)
P=P.to_crs(4326); P['id']=P.apply(pid,axis=1)
from shapely.geometry.polygon import orient
from shapely.geometry import MultiPolygon, Polygon
def cw(geom):
    if geom.geom_type=='Polygon': return orient(geom,sign=-1.0)
    if geom.geom_type=='MultiPolygon': return MultiPolygon([orient(p,sign=-1.0) for p in geom.geoms])
    return geom
def rnd(geom):
    g=mapping(cw(geom))
    def rc(c):
        if isinstance(c[0],(float,int)): return [round(c[0],5),round(c[1],5)]
        return [rc(x) for x in c]
    g['coordinates']=rc(g['coordinates']); return g
geoP={'type':'FeatureCollection','features':[{'type':'Feature','id':r.id,'properties':{},'geometry':rnd(r.geometry)} for _,r in P.iterrows()]}
Z=gpd.read_parquet('poly_zona.parquet'); Z['geometry']=Z.geometry.simplify(25,preserve_topology=True); Z=Z.to_crs(4326)
geoZ={'type':'FeatureCollection','features':[{'type':'Feature','id':f"{r.anio}-{'B' if r.municipio=='BARRANQUILLA' else 'S'}-{r.zona}",'properties':{'a':int(r.anio),'m':'B' if r.municipio=='BARRANQUILLA' else 'S','z':int(r.zona)},'geometry':rnd(r.geometry)} for _,r in Z.iterrows()]}
# zonas
z=o['zonas']
zon=[{'a':int(r.anio),'m':'B' if r.municipio=='BARRANQUILLA' else 'S','z':int(r.zona),'pot':int(r.potencial),'vA':int(r.votos_ALCALDE),'vC':int(r.votos_CONCEJO),'part':R(r.particip_ALCALDE),'partC':R(r.particip_CONCEJO),
      'gA':r.ganador_ALCALDE,'pgA':R(r.pct_ganador_ALCALDE),'mgA':R(r.margen_ALCALDE),'gG':r.ganador_GOBERNADOR,'pgG':R(r.pct_ganador_GOBERNADOR),'pC':r.get('partido_ganador_CONCEJO'),'ppC':R(r.get('pct_partido_ganador_CONCEJO')),
      'nep':R(r.get('NEP_concejo'),2),'nmG':R(r.pct_no_marcados_GOBERNADOR),'blA':R(r.pct_blanco_ALCALDE),'estr':R(r.estrato_promedio,2),'sup':R(r.pct_superior),'p60':R(r.pct_60_mas),'pob':R(r.poblacion,0),
      'ixr':R(r.inscritos_x_residente_18mas,2),'peso':R(r.peso_votos_alcalde_pct,2)} for _,r in z.iterrows()]
# perfil
PR=o['perfil_votante']
prof=[{k:(R(v,3) if isinstance(v,(float,np.floating)) else (int(v) if isinstance(v,(np.integer,)) else v)) for k,v in r.items() if not str(k).startswith('idx_')} for r in PR.to_dict('records')]
# concejo
pz=o['concejo_partidos_zona']; pm=o['concejo_partidos_municipio']
conP=[{'a':int(r.anio),'m':'B' if r.municipio=='BARRANQUILLA' else 'S','z':int(r.zona),'pa':r.partido_n,'v':int(r.votos),'pct':R(r.pct,2)} for _,r in pz.iterrows() if r.partido_n]
conM=[{'a':int(r.anio),'m':'B' if r.municipio=='BARRANQUILLA' else 'S','pa':r.partido_n,'v':int(r.votos),'pct':R(r.pct,2)} for _,r in pm.iterrows() if r.partido_n]
CC=o['concejo_candidatos']; CC['rk']=CC.groupby(['anio','municipio']).votos.rank(ascending=False)
conC=[{'a':int(r.anio),'m':'B' if r.municipio=='BARRANQUILLA' else 'S','c':r.candidato.split(' (')[0],'pa':r.partido,'v':int(r.votos),'zp':int(r.zona_principal),'pz':R(r.pct_en_zona_principal),'t3':R(r.pct_en_top3_puestos),'hhi':R(r.HHI_zonas,3),'rk':int(r.rk)} for _,r in CC[CC.rk<=60].iterrows()]
f=o['concejo_clanes']
clan=[{'m':'B' if r.municipio=='BARRANQUILLA' else 'S','ap':r.apellidos.title(),'anios':[int(x) for x in r.anios],'cands':r.candidatos.title(),'v':int(r.votos_total),'zonas':[int(x) for x in r.zonas],'pa':r.partidos} for _,r in f.iterrows()]
cont={k:{'labels':list(o[f'continuidad_{n}'].index),'m':np.round(o[f'continuidad_{n}'].values,3).tolist()} for k,n in [('S','soledad'),('B','barranquilla')]}
U=o['uniformidad']; uni=[{k:(R(v,3) if isinstance(v,float) else (int(v) if isinstance(v,np.integer) else v)) for k,v in r.items()} for r in U.to_dict('records')]
CLb=o['clusters_comportamiento']; clb=[{k:(R(v,2) if isinstance(v,float) else (int(v) if isinstance(v,np.integer) else v)) for k,v in r.items() if not (isinstance(v,float) and np.isnan(v))} for r in CLb.to_dict('records')]
AR=o['arrastre']; arr=[{k:(R(v,2) if isinstance(v,float) else (int(v) if isinstance(v,np.integer) else v)) for k,v in r.items()} for r in AR.to_dict('records')]
soc=pd.read_csv('tab_socio_resumen.csv'); socj=json.loads(soc.round(2).to_json(orient='records',force_ascii=False))
res=o['resumen_municipal']; resj=json.loads(res.round(2).to_json(orient='records'))
colors={k:v for k,v in COL.items()}
D={'meta':{'fuente':'Registraduría Nacional (resultados por mesa y censo electoral), DANE CNPV 2018 (MGN manzana)','clusters':{'B':CLN['BARRANQUILLA'],'S':CLN['SOLEDAD']}},'colores':colors,'cands':cands,'puestos':pue,'zonas':zon,'perfil':prof,'uniformidad':uni,'clusters':clb,
   'concejoPartidosZona':conP,'concejoPartidosMpio':conM,'concejoCandidatos':conC,'clanes':clan,'continuidad':cont,'arrastre':arr,'socio':socj,'resumen':resj}
json.dump(D,open('datos_bq_soledad.json','w'),ensure_ascii=False,separators=(',',':'),default=lambda x: None if (isinstance(x,float) and np.isnan(x)) else str(x))
json.dump({'puestos':geoP,'zonas':geoZ},open('geo_bq_soledad.json','w'),separators=(',',':'))
import os; print(os.path.getsize('datos_bq_soledad.json')/1e6, os.path.getsize('geo_bq_soledad.json')/1e6)
