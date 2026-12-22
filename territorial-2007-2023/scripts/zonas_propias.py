"""Asigna cada barrio a una de las seis zonas propias (proyecto QGIS "zonas soledad").

- zonas_user.json: barrios marcados (render="true") en la simbología de cada capa del .qgz.
- Zona Industrial (3 polígonos): el que cae >= 50 % dentro de la capa Nororiente dibujada
  (Consultorias/Atlantico/zonas.gpkg, capa z) va a Nororiente; los demás a Suroriente.
- Nueva Esperanza (2 polígonos): cada uno a la zona candidata más cercana (Sur o Suroccidente).
- Barrios que no están en ninguna capa: zona con la que más frontera comparten.
Salida: zona_user.parquet (id de barrio, zona, método).
"""
import json, geopandas as gpd, unicodedata, re
Z=json.load(open('zonas_user.json'))
key=lambda s: re.sub(r'[^A-Z0-9]','',unicodedata.normalize('NFKD',str(s).upper()).encode('ascii','ignore').decode())
B=gpd.read_parquet('barrios.parquet'); B['k']=B.nombre.map(key)
cand={}
for z,L in Z.items():
    for n in L: cand.setdefault(key(n),[]).append(z)
B['cz']=B.k.map(lambda k: cand.get(k,[]))
B['zu']=B.cz.map(lambda c: c[0] if len(c)==1 else None); B['zu_m']=B.cz.map(lambda c: 'lista' if len(c)==1 else '')
NO=gpd.read_file('zonas.gpkg',layer='z').geometry.union_all().buffer(0)
for i in B.index[B.k=='ZONAINDUSTRIAL']:
    g=B.at[i,'geometry']; sh=g.intersection(NO).area/g.area
    B.at[i,'zu']='Nororiente' if sh>=0.5 else 'Suroriente'; B.at[i,'zu_m']=f'capa Nororiente dibujada ({100*sh:.0f} % dentro)'
core={z:B[(B.zu==z)&(B.zu_m=='lista')].geometry.union_all() for z in Z}
for i in B.index[B.k=='NUEVAESPERANZA']:
    g=B.at[i,'geometry']; d={z:g.distance(core[z]) for z in ['Sur','Suroccidente']}
    B.at[i,'zu']=min(d,key=d.get); B.at[i,'zu_m']='barrio homónimo: zona más cercana ('+', '.join(f'{k} {v:.0f} m' for k,v in d.items())+')'
core={z:B[B.zu==z].geometry.union_all() for z in Z}
for i in B.index[B.zu.isna()]:
    g=B.at[i,'geometry']; nb=B[B.zu.notna()&B.geometry.intersects(g.buffer(30))]
    if len(nb): sh=nb.assign(l=nb.geometry.intersection(g.buffer(30)).length+nb.geometry.intersection(g.buffer(30)).area).groupby('zu').l.sum(); z=sh.idxmax()
    else: d={z:g.distance(core[z]) for z in Z}; z=min(d,key=d.get)
    B.at[i,'zu']=z; B.at[i,'zu_m']='no estaba en ninguna zona: zona vecina'
B['zu_m']=B.zu_m.replace('lista','listado en el proyecto de QGIS')
B[['id','zu','zu_m']].to_parquet('zona_user.parquet')
