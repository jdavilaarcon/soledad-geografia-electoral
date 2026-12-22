import pandas as pd, numpy as np, geopandas as gpd, json, unicodedata
from scipy.spatial import cKDTree
U='/mnt/user-data/uploads/'
G='gpkg/gis_soledad_alcaldia_concejo.gpkg'
CRS=9377

# ---------- barrios, zonas
B=gpd.read_file(U+'Atlantico/herramientas/cc_barrio/cc_barrio.shp').to_crs(CRS)
B['geometry']=B.geometry.buffer(0)
B=B.reset_index(drop=True); B['id']=B.index+1
def tit(s):
    s=str(s).strip()
    if s.lower().startswith('barrio ') and s.split()[-1].isdigit(): return 'Sin nombre ('+s.split()[-1]+')'
    small={'de','del','la','las','los','el','y','e'}
    w=[x.capitalize() if (i==0 or x.lower() not in small) else x.lower() for i,x in enumerate(s.split())]
    return ' '.join(w).replace('A.h.i','A.H.I').replace('A.s.d','A.S.D')
B['n']=B.nombre.map(tit)
dup=B.n.duplicated(keep=False); B.loc[dup,'n']=B.loc[dup,'n']+' ('+B.loc[dup,'codigo'].astype(str)+')'
Z=gpd.read_file(G,layer='zonas_registrales'); Z=Z[Z.anio==2023].to_crs(CRS)[['zona','geometry']]; Z['geometry']=Z.geometry.buffer(0)
ov=gpd.overlay(B[['id','geometry']],Z,how='intersection'); ov['a']=ov.area
B['zo']=B.id.map(ov.sort_values('a').groupby('id').zona.last())
print('barrios sin zona',B.zo.isna().sum())
if B.zo.isna().any():
    zc=Z.copy(); m=B.zo.isna()
    B.loc[m,'zo']=gpd.sjoin_nearest(B[m][['id','geometry']],zc).zona.values

# ---------- manzanas: MGN integrado (Soledad) + tipología + IPM
M=gpd.read_file(U+'Atlantico/analisis_bq_sol/insumos/manzanas_bq_sol.shp',where="MPIO_CDPMP='08758'").to_crs(CRS)
T=gpd.read_file(G,layer='manzanas_2023',ignore_geometry=True)[['COD_DANE_A','tipo','zona','puesto']].rename(columns={'zona':'zona_pu23','puesto':'puesto23'})
M=M.merge(T,on='COD_DANE_A',how='left')
IP=gpd.read_file(U+'FSDF/VULNRB_IPMxMZ.dbf',where="COD_MPIO='08758'",ignore_geometry=True)[['COD_DANE','ipm','LABEL']]
M=M.merge(IP.rename(columns={'COD_DANE':'COD_DANE_A'}),on='COD_DANE_A',how='left')
print('manzanas',len(M),'con tipo',M.tipo.notna().sum(),'con ipm',M.ipm.notna().sum(),'pob',M.TP27_PERSO.sum())
cen=M.copy(); cen['geometry']=M.geometry.representative_point()
j=gpd.sjoin(cen[['COD_DANE_A','geometry']],B[['id','geometry']],predicate='within',how='left').drop_duplicates('COD_DANE_A')
M['b']=M.COD_DANE_A.map(j.set_index('COD_DANE_A').id)
out=M.b.isna(); print('manzanas fuera de barrios',out.sum(),'pob',M.loc[out,'TP27_PERSO'].sum())
nn=gpd.sjoin_nearest(cen[out.values][['COD_DANE_A','geometry']],B[['id','geometry']],distance_col='d').drop_duplicates('COD_DANE_A')
M.loc[out,'b']=M.loc[out,'COD_DANE_A'].map(nn.set_index('COD_DANE_A').id); M.loc[out,'bdist']=M.loc[out,'COD_DANE_A'].map(nn.set_index('COD_DANE_A').d)
print('dist max a barrio (m)',nn.d.describe().round(0).to_dict())
M['b']=M.b.astype(int)
# tipología del barrio = mayoría ponderada por población
M['tipo']=M.tipo.fillna('S2 Medio muy denso')
tb=M.groupby(['b','tipo']).TP27_PERSO.sum().reset_index().sort_values('TP27_PERSO').groupby('b').tipo.last()
B['ti']=B.id.map(tb)
# barrios sin manzanas: tipología de la manzana más cercana
m=B.ti.isna()
if m.any():
    t=cKDTree(np.c_[cen.geometry.x,cen.geometry.y]); _,ii=t.query(np.c_[B[m].geometry.centroid.x,B[m].geometry.centroid.y])
    B.loc[m,'ti']=M.tipo.iloc[ii].values
# zona del barrio = zona registral 2023 mayoritaria (por población) de sus manzanas
zb=M.groupby(['b','zona_pu23']).TP27_PERSO.sum().reset_index().sort_values('TP27_PERSO').groupby('b').zona_pu23.last()
B['zo_ov']=B.zo; B['zo']=B.id.map(zb).fillna(B.zo_ov).astype(int)
print('barrios que cambian de zona',(B.zo!=B.zo_ov).sum())
TI={'S1 Popular joven':1,'S2 Medio muy denso':2,'S3 Consolidado':3}
B['s']=(B.zo.astype(int)*10+B.ti.map(TI)).astype(int)
print(B.groupby('zo').s.nunique().to_dict(), B.ti.value_counts().to_dict())

# ---------- microdatos CNPV: personas 18+ y viviendas, a manzana
mg=pd.read_csv('cnpv/CNPV2018_MGN_A2_08.CSV',dtype=str); mg=mg[mg.U_MPIO=='758'][['COD_ENCUESTAS','U_VIVIENDA','COD_DANE_ANM']].drop_duplicates(['COD_ENCUESTAS','U_VIVIENDA'])
pe=pd.read_csv('cnpv/CNPV2018_5PER_A2_08.CSV',dtype=str,usecols=['U_MPIO','UA_CLASE','COD_ENCUESTAS','U_VIVIENDA','P_SEXO','P_EDADR','P_NIVEL_ANOSR','P_TRABAJO','PA_LUG_NAC','PA_VIVIA_5ANOS','PA1_GRP_ETNIC']); pe=pe[pe.U_MPIO=='758']
vi=pd.read_csv('cnpv/CNPV2018_1VIV_A2_08.CSV',dtype=str,usecols=['U_MPIO','COD_ENCUESTAS','U_VIVIENDA','VA1_ESTRATO','VF_INTERNET']); vi=vi[vi.U_MPIO=='758'].drop_duplicates(['COD_ENCUESTAS','U_VIVIENDA'])
pe=pe.merge(mg,on=['COD_ENCUESTAS','U_VIVIENDA'],how='left').merge(vi[['COD_ENCUESTAS','U_VIVIENDA','VA1_ESTRATO','VF_INTERNET']],on=['COD_ENCUESTAS','U_VIVIENDA'],how='left')
pe['e']=pe.P_EDADR.astype(int)
A=pe[pe.e>=4].copy()   # 15+; el grupo 15-19 entra con peso 0,4 (18 y 19 años)
A['w']=np.where(A.e==4,0.4,1.0)
A['b']=A.COD_DANE_ANM.map(M.set_index('COD_DANE_A').b)
print('adultos',A.w.sum().round(),'con barrio',A[A.b.notna()].w.sum().round())
A=A[A.b.notna()].copy(); A['b']=A.b.astype(int)
A['ocu']=A.P_TRABAJO.isin(['1','2','3']); A['bus']=A.P_TRABAJO=='4'; A['est']=A.P_TRABAJO=='6'; A['hog']=A.P_TRABAJO=='7'; A['pen']=A.P_TRABAJO=='5'
A['sup']=A.P_NIVEL_ANOSR.isin(['7','8','9']); A['uni']=A.P_NIVEL_ANOSR.isin(['8','9'])
A['ext']=A.PA_LUG_NAC=='3'; A['otm']=A.PA_LUG_NAC=='2'; A['loc']=A.PA_LUG_NAC=='1'; A['l5']=A.PA_VIVIA_5ANOS=='4'
A['afro']=A.PA1_GRP_ETNIC.isin(['3','4','5'])
A['inet']=A.VF_INTERNET=='1'
A['estr']=pd.to_numeric(A.VA1_ESTRATO,errors='coerce').where(lambda x:x.between(1,6))
A['niv']=A.P_NIVEL_ANOSR.map({'10':0,'1':0,'2':1,'3':2,'4':3,'5':3,'6':3,'7':4,'8':5,'9':6})
A['mujer']=A.P_SEXO=='2'
A[['COD_DANE_ANM','b','w','e','mujer','ocu','bus','est','hog','pen','sup','uni','ext','otm','loc','l5','afro','inet','estr','niv']].to_parquet('adultos.parquet')

M.to_parquet('manzanas.parquet'); B.to_parquet('barrios.parquet'); Z.to_parquet('zonas.parquet')
print('ok')
