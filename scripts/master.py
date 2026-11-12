import pandas as pd, numpy as np
mz=pd.read_parquet('manzanas_attr.parquet'); A=pd.read_parquet('asignacion_manzana_puesto.parquet')
M=pd.read_csv('puestos_geo_final.csv',dtype={'puesto':str}); M['puesto']=M.puesto.str.zfill(2)
r=pd.read_parquet('resultados_mesa.parquet'); c=pd.read_parquet('censo_puesto.parquet')
A['puesto']=A.puesto.astype(str).str.zfill(2)
V={'pob':'TP27_PERSO','hom':'TP32_1_SEX','muj':'TP32_2_SEX','viv':'TVIVIENDA','hog':'TP16_HOG',
 'e1':'TP19_EE_E1','e2':'TP19_EE_E2','e3':'TP19_EE_E3','e4':'TP19_EE_E4','e5':'TP19_EE_E5','e6':'TP19_EE_E6','e9':'TP19_EE_E9',
 'ed0':'TP51_13_ED','ed1':'TP51PRIMAR','ed2':'TP51SECUND','ed3':'TP51SUPERI','ed4':'TP51POSTGR',
 'inet1':'TP19_INTE1','inet2':'TP19_INTE2','gas1':'TP19_GAS_1','gas2':'TP19_GAS_2','alc1':'TP19_ALC_1','alc2':'TP19_ALC_2','acu1':'TP19_ACU_1','acu2':'TP19_ACU_2',
 'casa':'TP14_1_TIP','apto':'TP14_2_TIP','cuarto':'TP14_3_TIP','uso_viv':'TP9_1_USO','uso_mix':'TP9_2_USO','uso_nores':'TP9_3_USO','desoc':'TP15_4_OCU','area':'area_m2'}
for i in range(1,10): V[f'a{i}']=f'TP34_{i}_EDA'
Z=mz[['COD_DANE_A','municipio','NMB_LC_CM']+list(V.values())].rename(columns={v:k for k,v in V.items()})
def indic(g):
    o=pd.DataFrame(index=g.index)
    o['poblacion']=g.pob; o['area_km2']=g.area/1e6; o['densidad_hab_km2']=g.pob/(g.area/1e6)
    o['pct_mujeres']=100*g.muj/(g.hom+g.muj); o['razon_hombres_x100m']=100*g.hom/g.muj
    ed=sum(g[f'a{i}'] for i in range(1,10))
    o['pct_0_9']=100*g.a1/ed; o['pct_10_19']=100*g.a2/ed; o['pct_20_29']=100*g.a3/ed; o['pct_30_39']=100*g.a4/ed
    o['pct_40_59']=100*(g.a5+g.a6)/ed; o['pct_60_mas']=100*(g.a7+g.a8+g.a9)/ed
    o['indice_envejecimiento']=100*(g.a7+g.a8+g.a9)/(g.a1+g.a2)
    est=g[['e1','e2','e3','e4','e5','e6']].sum(axis=1)
    o['pct_estrato_1']=100*g.e1/est; o['pct_estrato_2']=100*g.e2/est; o['pct_estrato_12']=100*(g.e1+g.e2)/est; o['pct_estrato_3']=100*g.e3/est; o['pct_estrato_456']=100*(g.e4+g.e5+g.e6)/est
    o['estrato_promedio']=sum(k*g[f'e{k}'] for k in range(1,7))/est
    edu=g[['ed0','ed1','ed2','ed3','ed4']].sum(axis=1)
    o['pct_sin_educ_o_primaria']=100*(g.ed0+g.ed1)/edu; o['pct_secundaria']=100*g.ed2/edu; o['pct_superior']=100*(g.ed3+g.ed4)/edu; o['pct_posgrado']=100*g.ed4/edu
    o['pct_internet']=100*g.inet1/(g.inet1+g.inet2); o['pct_gas']=100*g.gas1/(g.gas1+g.gas2); o['pct_alcantarillado']=100*g.alc1/(g.alc1+g.alc2); o['pct_acueducto']=100*g.acu1/(g.acu1+g.acu2)
    o['pct_apartamento']=100*g.apto/(g.casa+g.apto+g.cuarto); o['pct_uso_mixto']=100*g.uso_mix/(g.uso_viv+g.uso_mix)
    o['personas_por_hogar']=g.pob/g.hog; o['pct_viv_desocupadas']=100*g.desoc/g.viv
    return o
Z.to_parquet('mz_vars.parquet')
cols=[k for k in V]
J=A.merge(Z,on=['COD_DANE_A','municipio'])
S=J.groupby(['anio','municipio','zona','puesto'])[cols].sum()
Pu=indic(S).reset_index()
Sz=J.groupby(['anio','municipio','zona'])[cols].sum(); Zo=indic(Sz).reset_index()
# electoral
r['tipo']=np.select([r.cod_cand==996,r.cod_cand==997,r.cod_cand==998],['blanco','nulo','no_marcado'],'candidato')
r['puesto']=r.puesto.astype(str).str.zfill(2)
key=['anio','municipio','zona','puesto']
E=r.groupby(key+['corp']).votos.sum().unstack('corp').add_prefix('votos_').reset_index()
c['puesto']=c.puesto.astype(str).str.zfill(2)
base=c.merge(E,on=key,how='outer').merge(M[key+['nom_puesto','geo_puesto','lat','lng','x','y','precision_geo','especial']].rename(columns={'nom_puesto':'nom_puesto_m'}),on=key,how='left')
base['nom_puesto']=base.nom_puesto.fillna(base.nom_puesto_m); base=base.drop(columns='nom_puesto_m')
for k in ['ALCALDE','GOBERNADOR','CONCEJO','ASAMBLEA','JAL']: base['particip_'+k]=100*base['votos_'+k]/base.potencial
# candidate shares alcalde/gob (sobre validos = candidatos+blanco)
rr=r[r.corp.isin(['ALCALDE','GOBERNADOR'])]
val=rr[rr.tipo.isin(['candidato','blanco'])].groupby(key+['corp']).votos.sum().rename('validos')
cand=rr.groupby(key+['corp','tipo','candidato']).votos.sum().reset_index()
cand=cand.merge(val.reset_index(),on=key+['corp'])
cand['pct_validos']=100*cand.votos/cand.validos
cand.to_parquet('cand_puesto.parquet')
base=base.merge(Pu,on=key,how='left')
base.to_parquet('master_puesto.parquet'); Zo.to_parquet('censo_zona_influencia.parquet')
print(base.shape); print(base.groupby(['anio','municipio']).agg(n=('puesto','size'),pot=('potencial','sum'),pob=('poblacion','sum'),pa=('particip_ALCALDE','median')))
print(base[base.potencial.isna()|base.votos_ALCALDE.isna()][key+['nom_puesto']])
