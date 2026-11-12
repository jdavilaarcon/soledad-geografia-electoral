import pandas as pd, numpy as np
U='/mnt/user-data/uploads/Atlantico/'
# 2015
m=pd.read_csv(U+'2015/atlantico_2015_mesa_a_mesa.csv',dtype={'puesto':str})
m=m[m.mpio.isin([1,52])]
cmap={1:'GOBERNADOR',2:'ASAMBLEA',3:'ALCALDE',4:'CONCEJO',5:'JAL'}
r15=pd.DataFrame({'anio':2015,'municipio':m.desc_mpio,'zona':m.zona.astype(int),'puesto':m.puesto.astype(str).str.zfill(2),'nom_puesto':m.desc_puesto,
 'mesa':m.mesa,'corp':m.corp.map(cmap),'cod_partido':m.partido,'partido':m.desc_partido,'cod_cand':m.candidato,'candidato':m.desc_candidato,'votos':m.votos})
def mmv(y):
    d=pd.read_csv(U+f'analisis_bq_sol/insumos/mesas_{y}_bq_sol.csv',dtype=str)
    c=d['Nombre Corporación'].replace({'GOBERNACION':'GOBERNADOR','ALCALDIA':'ALCALDE'})
    return pd.DataFrame({'anio':y,'municipio':d['Nombre Municipio'],'zona':d['Código Zona'].astype(int),'puesto':d['Código Puesto'].str.zfill(2),'nom_puesto':d['Nombre Puesto'],
      'mesa':d['Mesa'].astype(int) if 'Mesa' in d else 0,'corp':c,'cod_partido':d['Código Partido'].astype(int),'partido':d['Nombre Partido'],'cod_cand':d['Código Candidato'].astype(int),'candidato':d['Nombre Candidato'],'votos':d['Total Votos'].astype(int)})
r=pd.concat([r15,mmv(2019),mmv(2023)])
r['partido']=r.partido.str.strip(); r['candidato']=r.candidato.str.strip()
print(r.groupby(['anio','municipio','corp']).votos.sum().unstack())
print(r.groupby(['anio','municipio']).apply(lambda x: x[['zona','puesto']].drop_duplicates().shape[0]))
print(r[r.anio==2019].cod_cand.value_counts().head(3), r[(r.anio==2019)&(r.cod_cand>=996)].candidato.unique())
r.to_parquet('resultados_mesa.parquet')
# censo electoral puesto
c15=pd.read_csv(U+'2015/atlantico_2015_censo_puesto.csv',dtype={'cod_puesto':str})
c15=c15[c15.cod_mpio.isin([1,52])]
c15=pd.DataFrame({'anio':2015,'municipio':c15.municipio,'zona':c15.cod_zona,'puesto':c15.cod_puesto.str.zfill(2),'nom_puesto':c15.puesto,'hombres':c15.censo_hombres,'mujeres':c15.censo_mujeres,'potencial':c15.censo_total})
cc=[c15]
for y in [2019,2023]:
    d=pd.read_csv(U+f'{y}/{y}-AUTORIDADES TERRITORIALES-ATLANTICO.csv',header=None,skiprows=2,dtype=str,encoding='utf-8-sig')
    d.columns=['anio','tipo','cdep','dep','cmun','municipio','zona','puesto','nom_puesto','hombres','mujeres','otros','potencial','e18_20','e21_25','e26_30','e31_35','e36_40','e41_45','e46_50','e51_55','e56_60','e60mas','sinfecha','extranjero']
    d=d[d.municipio.isin(['BARRANQUILLA','SOLEDAD'])]
    for k in d.columns[9:]: d[k]=d[k].str.replace('.','',regex=False).astype(int)
    d['anio']=y; d['zona']=d.zona.astype(int); d['puesto']=d.puesto.str.zfill(2)
    cc.append(d.drop(columns=['tipo','cdep','dep','cmun']))
c=pd.concat(cc); print(c.groupby(['anio','municipio'])[['potencial']].agg(['sum','size']))
c.to_parquet('censo_puesto.parquet')
