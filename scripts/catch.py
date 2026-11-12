import pandas as pd, numpy as np, geopandas as gpd
from scipy.spatial import cKDTree
U='/mnt/user-data/uploads/Atlantico/analisis_bq_sol/insumos/'
mz=gpd.read_file(U+'manzanas_bq_sol.shp').to_crs(3116)
mz['municipio']=mz.MPIO_CDPMP.map({'08001':'BARRANQUILLA','08758':'SOLEDAD'})
num=[c for c in mz.columns if c.startswith('TP') or c in ['TVIVIENDA','AREA','CTNENCUEST','PERSONAS_L','PERSONAS_S']]
for c in num: mz[c]=pd.to_numeric(mz[c],errors='coerce').fillna(0)
mz['area_m2']=mz.geometry.area
mz['cx']=mz.geometry.centroid.x; mz['cy']=mz.geometry.centroid.y
M=pd.read_csv('match_puestos.csv')
M['geo_ok']=M.score>=85
bad=M.nom_puesto.str.upper().str.strip().isin(['COL.JORGE ISAAC','IE DISTRITAL LA ESMERALDA SEDE 2'])
M.loc[bad,'geo_ok']=False
pts=gpd.GeoDataFrame(M,geometry=gpd.points_from_xy(M.lng,M.lat),crs=4326).to_crs(3116)
M['x']=pts.geometry.x; M['y']=pts.geometry.y
# fallback: zona centroid
zc=M[M.geo_ok].groupby(['anio','municipio','zona'])[['x','y']].mean()
for i in M.index[~M.geo_ok]:
    k=(M.anio[i],M.municipio[i],M.zona[i])
    if k in zc.index: M.loc[i,['x','y']]=zc.loc[k].values
    else: M.loc[i,['x','y']]=np.nan
M['precision_geo']=np.where(M.geo_ok,'nombre','centroide_zona')
M.loc[M.x.isna(),'precision_geo']='sin_ubicacion'
M['especial']=M.zona.isin([90,98,99])
print(M.groupby(['anio','municipio','precision_geo']).size().unstack())
print(M[(~M.geo_ok)&(~M.especial)].groupby(['anio','municipio']).potencial.sum(), M[~M.especial].groupby(['anio','municipio']).potencial.sum())
# assign manzanas to nearest puesto (non special)
asig=[]
for (y,mun),P in M[(~M.especial)&M.x.notna()].groupby(['anio','municipio']):
    Z=mz[mz.municipio==mun]
    t=cKDTree(P[['x','y']].values); d,j=t.query(Z[['cx','cy']].values)
    asig.append(pd.DataFrame({'anio':y,'COD_DANE_A':Z.COD_DANE_A.values,'municipio':mun,'zona':P.zona.values[j],'puesto':P.puesto.values[j],'dist_m':d}))
A=pd.concat(asig); A.to_parquet('asignacion_manzana_puesto.parquet')
print(A.groupby(['anio','municipio']).dist_m.describe())
M.to_csv('puestos_geo_final.csv',index=False)
mz.drop(columns='geometry').to_parquet('manzanas_attr.parquet')
mz[['COD_DANE_A','municipio','NMB_LC_CM','geometry']].to_parquet('manzanas_geom.parquet')
