import pandas as pd, numpy as np, geopandas as gpd
o=pd.read_pickle('out_final.pkl'); B=pd.read_parquet('master_puesto.parquet'); M=pd.read_csv('puestos_geo_final.csv')
soc=pd.read_csv('tab_socio_resumen.csv')
def r(d): 
    d=d.copy()
    for c in d.select_dtypes('float').columns: d[c]=d[c].round(3)
    return d
sheets={'LEEME':pd.DataFrame({'Hoja':['resumen_municipal','zonas','puestos','uniformidad','perfil_votante','clusters','concejo_partidos_mpio','concejo_partidos_zona','concejo_candidatos','concejo_clanes','arrastre','continuidad_soledad','continuidad_bquilla','particip_correlaciones','no_marcados_gob','mesas_atipicas','mesas_concejo>alcaldia','socio_censo2018','geocodificacion_puestos'],
 'Contenido':['Participación por municipio, año y corporación','Una fila por zona-año: potencial, votos, participación, ganador/segundo/margen alcaldía y gobernación, % blanco, % no marcados, partido ganador concejo, NEP, perfil censal del área (CNPV 2018), inscritos por residente',
 'Una fila por puesto-año: potencial (por sexo y edad 2019/2023), votos por corporación, participación, coordenadas, precisión de geocodificación, perfil censal del área de influencia, ISE, cluster',
 'Qué tan uniforme fue el triunfo: % puestos ganados, p10-p90, CV, I de Moran (autocorrelación espacial), correlación con ISE',
 'Perfil del votante de cada candidato (promedios ponderados por votos) y regresión WLS del % del candidato sobre ISE, % 60+ y densidad (coef. por 1 desv. est.)',
 'Comportamiento electoral por cluster sociodemográfico','Votos y % por partido al concejo, municipio','Votos y % por partido al concejo, zona','Cada candidato al concejo: votos, zona principal, % en su zona principal, HHI, tipo de voto','Apellidos que repiten en el concejo en ≥2 elecciones (≥800 votos)',
 'Correlación por puesto entre el % del alcalde y el % de su partido al concejo','Matriz de continuidad territorial (manzanas) Soledad','Matriz de continuidad territorial (manzanas) Barranquilla','Correlación de la participación con ISE, % 60+ y % mujeres','% no marcados en gobernación y su correlación con ISE',
 'Mesas con % atípico del candidato (z>3 frente a su puesto)','Mesas donde el concejo tuvo ≥10 votos más que la alcaldía','Resumen sociodemográfico CNPV 2018 por municipio/localidad','Cruce de los puestos de cada elección con el archivo de puestos georreferenciados (score de similitud del nombre)']}),
 'resumen_municipal':o['resumen_municipal'],'zonas':o['zonas'],'puestos':B.drop(columns=['x','y']),'uniformidad':o['uniformidad'],'perfil_votante':o['perfil_votante'],'clusters':o['clusters_comportamiento'],
 'concejo_partidos_mpio':o['concejo_partidos_municipio'],'concejo_partidos_zona':o['concejo_partidos_zona'],'concejo_candidatos':o['concejo_candidatos'],'concejo_clanes':o['concejo_clanes'].assign(anios=lambda d:d.anios.astype(str),zonas=lambda d:d.zonas.astype(str)),
 'arrastre':o['arrastre'],'continuidad_soledad':o['continuidad_soledad'].reset_index(),'continuidad_bquilla':o['continuidad_barranquilla'].reset_index(),'particip_correlaciones':o['correlaciones_participacion'],
 'no_marcados_gob':o['nm_corr'],'mesas_atipicas':o['mesas_atipicas'],'mesas_concejo>alcaldia':o['mesas_concejo_mayor_alcaldia'],'socio_censo2018':soc,'geocodificacion_puestos':M.drop(columns=['x','y'])}
with pd.ExcelWriter('/mnt/user-data/outputs/analisis_electoral_bquilla_soledad_2015_2023.xlsx',engine='openpyxl') as w:
    for k,d in sheets.items():
        r(d).to_excel(w,sheet_name=k[:31],index=False)
        ws=w.sheets[k[:31]]; ws.freeze_panes='A2'
        for col in ws.columns: ws.column_dimensions[col[0].column_letter].width=min(45,max(10,max(len(str(c.value or '')) for c in col[:50])+2))
# GIS
Z=gpd.read_parquet('poly_zona.parquet').to_crs(4326); P=gpd.read_parquet('poly_puesto.parquet').to_crs(4326)
z=o['zonas'][['anio','municipio','zona','potencial','votos_ALCALDE','particip_ALCALDE','ganador_ALCALDE','pct_ganador_ALCALDE','margen_ALCALDE','ganador_GOBERNADOR','pct_ganador_GOBERNADOR','partido_ganador_CONCEJO','poblacion','estrato_promedio','pct_superior','pct_60_mas','inscritos_x_residente_18mas']]
Z=Z.merge(z,on=['anio','municipio','zona'],how='left')
P['puesto']=P.puesto.astype(str).str.zfill(2)
P=P.merge(B[['anio','municipio','zona','puesto','nom_puesto','potencial','particip_ALCALDE','ISE','cluster','estrato_promedio','pct_superior','pct_60_mas']],on=['anio','municipio','zona','puesto'],how='left')
pts=gpd.GeoDataFrame(B.drop(columns=['x','y']),geometry=gpd.points_from_xy(B.lng,B.lat),crs=4326)
import os
os.makedirs('/mnt/user-data/outputs/gis',exist_ok=True)
for name,g in [('zonas_reconstruidas',Z),('areas_influencia_puestos',P),('puestos_votacion',pts)]:
    g=g.copy()
    for c in g.columns:
        if g[c].dtype==object and c!='geometry': g[c]=g[c].astype(str)
    g.to_file(f'/mnt/user-data/outputs/gis/{name}.geojson',driver='GeoJSON')
print('ok')
