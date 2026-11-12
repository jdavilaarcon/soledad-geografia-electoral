import pandas as pd, numpy as np, geopandas as gpd
from style import *
SHORT={'ALEJANDRO CHAR CHALJUB':'Char','RAFAEL SEGUNDO SANCHEZ ANILLO':'Sánchez Anillo','JAIME ALBERTO PUMAREJO HEINS':'Pumarejo','ANTONIO EDUARDO BOHORQUEZ COLLAZOS':'Bohórquez',
'DIOGENES JOSE ROSERO DURANGO':'Rosero','HASSAN FARES HACHEM':'Hassan','EDUARDO IGNACIO VERANO DE LA ROSA':'Verano','ALFREDO ESTEBAN VARELA DE LA ROSA':'Varela',
'JUAN ALBERTO GARCIA ESTRADA':'García Estrada','ELSA MARGARITA NOGUERA DE LA ESPRIELLA':'Noguera','NICOLAS FERNANDO PETRO BURGOS':'Nicolás Petro','CARLOS JULIO DENNIS VEGA':'Dennis',
'CLAUDIA VERONICA PATIÑO JACOME':'Patiño','JOSE JOAO HERRERA IRANZO':'Joao Herrera','RODOLFO UCROS ROSALES':'Ucrós','IVAN GOMEZ ALVAREZ':'Iván Gómez','WILLIAM LEONARDO TORRES ARCILA':'Torres',
'BEATRIZ BARRAZA PARRA':'Barraza','ALCIRA PAOLA SANDOVAL IBAÑEZ':'Alcira Sandoval','ELVIRA PATRICIA GUTIERREZ HERNANDEZ':'Elvira Gutiérrez','NELSON NICANOR NAVARRO NAVARRO':'Navarro',
'VOTOS EN BLANCO':'Voto en blanco'}
COL={'Char':CAT[0],'Pumarejo':CAT[0],'Noguera':CAT[0],'Verano':CAT[0],'Joao Herrera':CAT[0],'Torres':CAT[0],
     'Sánchez Anillo':CAT[1],'Bohórquez':CAT[1],'Varela':CAT[1],'Nicolás Petro':CAT[1],'Ucrós':CAT[1],
     'García Estrada':CAT[2],'Rosero':CAT[2],'Hassan':CAT[2],'Patiño':CAT[2],'Barraza':CAT[2],'Elvira Gutiérrez':CAT[2],'Iván Gómez':CAT[2],'Dennis':CAT[2],
     'Alcira Sandoval':CAT[6],'Navarro':CAT[4],'Voto en blanco':GRAY,'Otros':'#c3c2b7'}
def short(n): return SHORT.get(n,n.title())
def load():
    B=pd.read_parquet('master_puesto.parquet'); C=pd.read_parquet('cand_puesto.parquet')
    C['puesto']=C.puesto.astype(str).str.zfill(2); C['nombre']=C.candidato.map(short)
    P=gpd.read_parquet('poly_puesto.parquet'); Z=gpd.read_parquet('poly_zona.parquet'); P['puesto']=P.puesto.astype(str).str.zfill(2)
    return B,C,P,Z
CLN={'BARRANQUILLA':{1:'C1 Popular sur (E1-2, joven)',2:'C2 Medio denso (E2-3)',3:'C3 Periferia baja densidad',4:'C4 Alto norte (E4-6, mayor)'},
     'SOLEDAD':{1:'C1 Popular joven (E1)',2:'C2 Medio muy denso (E1-2)',3:'C3 Consolidado (E2, mayor y educado)'}}
