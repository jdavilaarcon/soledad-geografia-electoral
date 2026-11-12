import pandas as pd, numpy as np, geopandas as gpd
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
g=gpd.read_parquet('manzanas_geom.parquet'); A=pd.read_parquet('asignacion_manzana_puesto.parquet'); A['puesto']=A.puesto.astype(str).str.zfill(2)
B=pd.read_parquet('master_puesto.parquet')
# polygons: puesto catchment & zona per year
import os
pp=[];zz=[]
for y in ([] if os.path.exists('poly_zona.parquet') else [2015,2019,2023]):# [2015,2019,2023]:
    G=g.merge(A[A.anio==y],on=['COD_DANE_A','municipio'])
    G['geometry']=G.geometry.buffer(25)
    p=G.dissolve(by=['municipio','zona','puesto']).reset_index()[['municipio','zona','puesto','geometry']]; p['anio']=y
    z=G.dissolve(by=['municipio','zona']).reset_index()[['municipio','zona','geometry']]; z['anio']=y
    p['geometry']=p.buffer(-25); z['geometry']=z.buffer(-25)
    pp.append(p); zz.append(z)
if pp:
    P=gpd.GeoDataFrame(pd.concat(pp),crs=g.crs); Z=gpd.GeoDataFrame(pd.concat(zz),crs=g.crs)
    P.to_parquet('poly_puesto.parquet'); Z.to_parquet('poly_zona.parquet')
# ISE per municipio (PCA) on puesto catchments
feat_ise=['pct_superior','pct_internet','estrato_promedio','pct_apartamento','personas_por_hogar','pct_sin_educ_o_primaria','pct_alcantarillado']
B['pct_0_19']=B.pct_0_9+B.pct_10_19
B['ISE']=np.nan
for mun in ['BARRANQUILLA','SOLEDAD']:
    m=(B.municipio==mun)&B.poblacion.notna()
    X=B.loc[m,feat_ise]; sc=StandardScaler().fit(X[B.loc[m,'anio']==2023]); p=PCA(1).fit(sc.transform(X[B.loc[m,'anio']==2023]))
    s=p.transform(sc.transform(X))[:,0]
    if np.corrcoef(s,X.pct_superior)[0,1]<0: s=-s
    s=(s-s.mean())/s.std()
    B.loc[m,'ISE']=s
    print(mun,'var expl',p.explained_variance_ratio_.round(2),dict(zip(feat_ise,np.round(p.components_[0],2))))
# clusters
feat_cl=['ISE','densidad_hab_km2','pct_0_19','pct_60_mas','pct_20_29','pct_mujeres','pct_uso_mixto','pct_estrato_1']
B['cluster']=np.nan
for mun in ['BARRANQUILLA','SOLEDAD']:
    m=(B.municipio==mun)&B.poblacion.notna()
    X=B.loc[m,feat_cl].copy(); X['densidad_hab_km2']=np.log(X.densidad_hab_km2)
    tr=B.loc[m,'anio']==2023
    lo,hi=X[tr].quantile(.05),X[tr].quantile(.95); X=X.clip(lo,hi,axis=1)
    sc=StandardScaler().fit(X[tr]); Xs=sc.transform(X)
    res={k:silhouette_score(Xs[tr.values],KMeans(k,n_init=50,random_state=7).fit_predict(Xs[tr.values])) for k in range(3,7)}
    print(mun,{k:round(v,3) for k,v in res.items()})
    k=max(res,key=res.get) if mun=='BARRANQUILLA' else max(res,key=res.get)
    km=KMeans(k,n_init=50,random_state=7).fit(Xs[tr.values])
    lab=km.predict(Xs)
    # order clusters by ISE mean
    cen=pd.Series(sc.inverse_transform(km.cluster_centers_)[:,0]).sort_values()
    order={c:i+1 for i,c in enumerate(cen.index)}
    B.loc[m,'cluster']=[order[l] for l in lab]
    print(B.loc[m&(B.anio==2023)].groupby('cluster')[feat_cl+['potencial']].agg('mean').round(2).to_string())
B.to_parquet('master_puesto.parquet')
