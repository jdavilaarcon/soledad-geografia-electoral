import pandas as pd, numpy as np, re
from rapidfuzz import process, fuzz
from unidecode import unidecode
U='/mnt/user-data/uploads/Atlantico/analisis_bq_sol/insumos/'
g=pd.read_csv(U+'puestos_geo_bq_sol.csv')
c=pd.read_parquet('censo_puesto.parquet')
r=pd.read_parquet('resultados_mesa.parquet')
P=pd.concat([c[['anio','municipio','zona','puesto','nom_puesto','potencial']],
             r[['anio','municipio','zona','puesto','nom_puesto']].drop_duplicates()]).drop_duplicates(['anio','municipio','zona','puesto'])
STOP=r'\b(SEDE|NO|N|DE|DEL|LA|EL|LOS|LAS|Y|NRO|NUM)\b'
ABBR={'INSTITUCION EDUCATIVA':'IE','INST EDUCATIVA':'IE','INST EDUC':'IE','I E D':'IE','I E':'IE','IED':'IE','COLEGIO':'COL','COLEG':'COL','DISTRITAL':'DTAL','DIST':'DTAL','DPTAL':'DTAL','DEPARTAMENTAL':'DTAL','ESCUELA':'ESC','CENTRO EDUCATIVO':'CE','C E':'CE','UNIVERSIDAD':'UNIV','TECNICO':'TEC','TECNICA':'TEC','INSTITUTO':'INST','ESCUELA NORMAL SUPERIOR':'NORMAL','PUESTO CABECERA MUNICIPAL':'CABECERA','CARCEL':'CARCEL'}
def norm(s):
    s=unidecode(str(s).upper()); s=re.sub(r'[^A-Z0-9 ]',' ',s); s=re.sub(r'\s+',' ',s).strip()
    for k,v in sorted(ABBR.items(),key=lambda x:-len(x[0])): s=re.sub(r'\b'+k+r'\b',v,s)
    s=re.sub(STOP,' ',s); return re.sub(r'\s+',' ',s).strip()
g['n']=g.puesto.map(norm); P['n']=P.nom_puesto.map(norm)
out=[]
for mun in ['BARRANQUILLA','SOLEDAD']:
    gg=g[g.municipio==mun].reset_index(drop=True)
    for i,row in P[P.municipio==mun].iterrows():
        m=process.extractOne(row.n,gg.n,scorer=fuzz.token_set_ratio)
        m2=process.extractOne(row.n,gg.n,scorer=fuzz.ratio)
        best=m if m[1]>=m2[1] else m2
        j=best[2]
        out.append({**row.to_dict(),'geo_puesto':gg.puesto[j],'lat':gg.lat[j],'lng':gg.lng[j],'score':best[1],'score_ratio':m2[1],'geo_comuna':gg.comuna[j]})
M=pd.DataFrame(out)
pd.set_option('display.width',250)
print(M.groupby('anio').score.describe())
print(M[M.score<85].sort_values('score')[['anio','municipio','zona','puesto','nom_puesto','geo_puesto','score','potencial']].to_string())
M.to_csv('match_puestos.csv',index=False)
