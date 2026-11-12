import pandas as pd, numpy as np, base64, html
o=pd.read_pickle('out_final.pkl')
def img(n,alt):
    b=base64.b64encode(open(f'web/{n}.webp','rb').read()).decode()
    return f'<figure><img src="data:image/webp;base64,{b}" alt="{html.escape(alt)}" loading="lazy"><figcaption>{alt}</figcaption></figure>'
def tab(d,fmt=None,cls=''):
    fmt=fmt or {}
    th=''.join(f'<th>{html.escape(str(c))}</th>' for c in d.columns)
    rows=''
    for _,r in d.iterrows():
        tds=''
        for c in d.columns:
            v=r[c]
            if c in fmt and pd.notna(v): s=fmt[c].format(v)
            elif isinstance(v,float): s='' if pd.isna(v) else f'{v:,.1f}'
            else: s=html.escape(str(v))
            tds+=f'<td class="{"num" if isinstance(v,(int,float,np.number)) else ""}">{s}</td>'
        rows+=f'<tr>{tds}</tr>'
    return f'<div class="tw"><table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table></div>'
# tables
U=o['uniformidad'].copy(); U['Corporación']=U.corp.map({'ALCALDE':'Alcaldía','GOBERNADOR':'Gobernación'})
U=U[['municipio','anio','Corporación','ganador','pct_ganador_municipal','pct_puestos_ganados','p10_pct_puesto','p90_pct_puesto','coef_variacion','moran_I','corr_con_ISE']]
U.columns=['Municipio','Año','Corporación','Ganador','% válidos','% puestos ganados','P10 % en puesto','P90 % en puesto','Coef. variación','I de Moran','Corr. con ISE']
U['Municipio']=U.Municipio.str.title(); U=U.sort_values(['Municipio','Corporación','Año'],ascending=[False,True,True])
z=o['zonas']; zs=z[(z.municipio=='SOLEDAD')&(z.anio==2023)&(z.zona<90)].sort_values('zona')
ZT=zs[['zona','potencial','votos_ALCALDE','peso_votos_alcalde_pct','particip_ALCALDE','ganador_ALCALDE','pct_ganador_ALCALDE','margen_ALCALDE','pct_ganador_GOBERNADOR','partido_ganador_CONCEJO','NEP_concejo','pct_no_marcados_GOBERNADOR','estrato_promedio','pct_superior','pct_60_mas','inscritos_x_residente_18mas']].copy()
ZT.columns=['Zona','Inscritos','Votos alcaldía','% del total','% particip.','Ganador alcaldía','% ganador','Margen (pp)','% Verano (gob.)','Partido 1º concejo','NEP concejo','% no marcados gob.','Estrato prom.','% educ. sup.','% 60+','Inscritos/adulto residente']
FT={'Inscritos':'{:,.0f}','Votos alcaldía':'{:,.0f}','Estrato prom.':'{:.2f}','Inscritos/adulto residente':'{:.2f}','Zona':'{:.0f}'}
f=o['concejo_clanes']; fs=f[f.municipio=='SOLEDAD'].head(14).copy()
fs['Años']=fs.anios.map(lambda x:', '.join(map(str,x))); fs['Zona principal por año']=fs.zonas.map(lambda x:' → '.join(f'Z{v}' for v in x))
fs=fs[['apellidos','Años','candidatos','votos_total','Zona principal por año','partidos']]; fs.columns=['Apellidos','Años','Candidatos','Votos (suma)','Zona principal por año','Partidos']
fb=f[f.municipio=='BARRANQUILLA'].head(8).copy(); fb['Años']=fb.anios.map(lambda x:', '.join(map(str,x))); fb['Zona principal por año']=fb.zonas.map(lambda x:' → '.join(f'Z{v}' for v in x))
fb=fb[['apellidos','Años','candidatos','votos_total','Zona principal por año','partidos']]; fb.columns=fs.columns
AR=o['arrastre'].copy(); AR['municipio']=AR.municipio.str.title(); AR=AR[['municipio','anio','alcalde','partido','pct_alcalde','pct_concejo_partido','corr_puesto']]
AR.columns=['Municipio','Año','Alcalde','Partido','% alcalde (sobre candidatos)','% partido al concejo','Correlación por puesto']
soc=pd.read_csv('tab_socio_resumen.csv').rename(columns={'grupo':'Territorio'})
socT=soc.set_index('Territorio').T.reset_index().rename(columns={'index':'Indicador'})
for c in socT.columns[1:]: socT[c]=socT[c].map(lambda v: f'{v:,.0f}' if abs(v)>=1000 else f'{v:,.1f}')
CSS='''
:root{--surface:#fcfcfb;--ink:#0b0b0b;--ink2:#52514e;--muted:#8a8984;--line:#e4e3df;--accent:#2a78d6;--accent2:#eb6834;--card:#ffffff}
@media (prefers-color-scheme:dark){:root{--surface:#1a1a19;--ink:#f0efec;--ink2:#c3c2b7;--muted:#9a9893;--line:#383835;--accent:#3987e5;--card:#232322}}
*{box-sizing:border-box}body{margin:0;background:var(--surface);color:var(--ink);font:15.5px/1.6 "Inter",system-ui,-apple-system,Segoe UI,sans-serif}
header{padding:48px 6vw 28px;border-bottom:1px solid var(--line)}header h1{font-size:2.1rem;line-height:1.15;margin:0 0 8px;letter-spacing:-.02em}header p{color:var(--ink2);margin:0;max-width:900px}
nav{position:sticky;top:0;z-index:5;background:var(--surface);border-bottom:1px solid var(--line);padding:10px 6vw;display:flex;gap:18px;flex-wrap:wrap;font-size:.86rem}nav a{color:var(--ink2);text-decoration:none}nav a:hover{color:var(--accent)}
main{padding:10px 6vw 80px;max-width:1500px}section{margin-top:44px}h2{font-size:1.55rem;margin:0 0 6px;letter-spacing:-.01em;padding-top:10px}h3{font-size:1.12rem;margin:30px 0 6px}
.lead{color:var(--ink2);max-width:980px}figure{margin:18px 0 26px;background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px;overflow:hidden}figure img{width:100%;height:auto;display:block}
figcaption{font-size:.83rem;color:#52514e;padding:8px 4px 2px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px;margin:18px 0}.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px}.kpi b{display:block;font-size:1.6rem;letter-spacing:-.02em}.kpi span{color:var(--ink2);font-size:.85rem}
.find{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:14px;margin-top:16px}.f{background:var(--card);border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:8px;padding:14px 16px}.f.o{border-left-color:var(--accent2)}.f h4{margin:0 0 6px;font-size:1rem}.f p{margin:0;color:var(--ink2);font-size:.92rem}
.tw{overflow-x:auto;margin:12px 0 22px;border:1px solid var(--line);border-radius:8px}table{border-collapse:collapse;width:100%;font-size:.82rem}th{background:var(--card);text-align:left;font-weight:600;padding:8px 10px;border-bottom:1px solid var(--line);position:sticky;top:0;white-space:nowrap}td{padding:6px 10px;border-bottom:1px solid var(--line);vertical-align:top}td.num{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.note{background:var(--card);border:1px dashed var(--line);border-radius:8px;padding:12px 16px;color:var(--ink2);font-size:.88rem}ul.tight li{margin:4px 0}
'''
H=[]
H.append(f'''<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Geografía electoral de Barranquilla y Soledad 2015–2023</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet"><style>{CSS}</style></head><body>
<header><h1>Geografía electoral de Barranquilla y Soledad, 2015–2023</h1>
<p>Alcaldía, gobernación y concejo en las elecciones territoriales de 2015, 2019 y 2023, cruzados con el Censo Nacional de Población y Vivienda 2018 (DANE) a nivel de manzana. Zonas, puestos, clusters sociodemográficos, perfil del votante de cada candidato y patrones ocultos. Énfasis en Soledad.</p></header>
<nav><a href="#resumen">Hallazgos</a><a href="#metodo">Datos y método</a><a href="#territorio">Territorio (censo 2018)</a><a href="#soledad">Soledad</a><a href="#sol-concejo">Soledad · Concejo</a><a href="#barranquilla">Barranquilla</a><a href="#oculto">Lo que está oculto</a><a href="#advertencias">Advertencias</a></nav><main>''')
H.append('''<section id="resumen"><h2>Hallazgos principales</h2>
<div class="kpis">
<div class="kpi"><b>331.112</b><span>inscritos en Soledad 2023 (+26% frente a 2015)</span></div>
<div class="kpi"><b>62,9%</b><span>participación en alcaldía en Soledad 2023 (Barranquilla: 55,4%)</span></div>
<div class="kpi"><b>97%</b><span>de viviendas de Soledad son estrato 1–2: el ingreso hay que medirlo con otras variables</span></div>
<div class="kpi"><b>r = 0,85</b><span>coincidencia territorial entre el voto de Ucrós 2019 y el de Elvira Gutiérrez 2023</span></div>
</div>
<div class="find">
<div class="f"><h4>1. En Soledad, los más pobres votan más</h4><p>La participación cae a medida que sube el índice socioeconómico (correlación −0,41 en 2015, −0,58 en 2019 y −0,49 en 2023). En 2023, el cluster popular y joven (estrato 1) votó al 66,7%; el consolidado (estrato 2, mayor y más educado), al 57,1%. Es la firma de un voto movilizado, no de opinión.</p></div>
<div class="f"><h4>2. El municipio tiene un eje territorial estable: Ucrós frente a Joao Herrera</h4><p>En las manzanas, el voto de Ucrós 2015 se opone casi perfectamente al de Joao Herrera 2015 (r = −0,87). Ucrós 2019 repite su mapa de 2015 (r = 0,91) y Elvira Gutiérrez 2023 lo hereda (r = 0,85–0,88). Joao Herrera 2023 vuelve a su territorio de 2015 (r = 0,71).</p></div>
<div class="f o"><h4>3. ¿Es uniforme quién elige al alcalde? Depende del año</h4><p>2019 fue la elección más territorial: Ucrós ganó con 32,6% y solo en el 55% de los puestos (coef. de variación 0,37; I de Moran 0,84). 2023 fue un barrido parejo: Alcira Sandoval ganó el 98% de los puestos, con entre 40% y 51% en casi todos y sin relación con el nivel socioeconómico (r = 0,02).</p></div>
<div class="f o"><h4>4. Alcira sumó el voto alternativo y le quitó a todos</h4><p>Su mapa se parece al de Beatriz Barraza 2019 (r = 0,44) y es el opuesto del de Elvira Gutiérrez (r = −0,61). Sacó entre 43% y 46% en los tres tipos de territorio: no tiene un nicho socioeconómico, y eso explica su victoria.</p></div>
<div class="f"><h4>5. El perfil del votante de Ucrós y Elvira: popular y envejecido</h4><p>Por cada desviación estándar más de índice socioeconómico, Ucrós 2019 pierde 9,2 puntos; por cada desviación estándar más de población mayor de 60, gana 9,8 (WLS por puesto). Cambio Radical (Herrera y Torres) rinde más en el cinturón denso de clase media-baja y en barrios más jóvenes.</p></div>
<div class="f"><h4>6. En el concejo el territorio es de las familias, no de los partidos</h4><p>Orozco Llerena (zona 5 en tres elecciones), Arraut Varelo (zona 2 → 11, con tres partidos distintos), Castro Faillace, Pulgar, Vega Fabregas, Montalvo y Miranda Benavides retienen la misma zona aunque cambien de nombre o de partido. En 2023 el Partido Liberal ganó 12 de las 13 zonas.</p></div>
<div class="f o"><h4>7. La gobernación en Soledad se gana en el territorio de Ucrós</h4><p>Noguera 2019 y Verano 2023, ambos ganadores, sacaron sus mejores resultados donde votaba Ucrós (r = 0,55 y 0,56). La oposición departamental (Nicolás Petro 2019, Varela 2023) rinde donde votó Barraza (r = 0,55 y 0,52).</p></div>
<div class="f"><h4>8. El voto "no marcado" a gobernación es un marcador de pobreza</h4><p>Va de 4% en el norte de Barranquilla a 22% en el sur popular. En Soledad llega a 24,6% en la zona 12 y a 22% en la zona 8 (correlación con el índice socioeconómico entre −0,55 y −0,87). Ahí se pierde más voto válido.</p></div>
<div class="f o"><h4>9. Se vota donde no se vive</h4><p>El centro histórico de Soledad (zonas 1, 2, 3 y 11) tiene casi 2 inscritos por cada adulto residente; la periferia sur y occidental (zonas 6, 7 y 13), entre 0,44 y 0,6. Miles de electores de los barrios nuevos votan lejos de su casa: la logística del día D es decisiva.</p></div>
<div class="f"><h4>10. En Barranquilla, Char gana parejo; la gobernación divide por clase</h4><p>Char ganó el 100% de los puestos en 2023, con entre 66% y 81%. La gobernación sí está estratificada: Verano sacó 42,5% en el sur popular y 63,6% en el norte alto (R² = 0,71). El territorio de Bohórquez, Nicolás Petro y Varela 2023 es el mismo (r ≈ 0,6–0,7).</p></div>
</div></section>''')
H.append('''<section id="metodo"><h2>Datos y método</h2>
<ul class="tight">
<li><b>Resultados:</b> votos por mesa de 2015 (base de escrutinio de la Registraduría que procesamos antes) y de 2019 y 2023 (archivos MMV), para alcaldía, gobernación, concejo, asamblea y JAL. Censo electoral por puesto: de 2015, la base de escrutinio; de 2019 y 2023, los archivos de autoridades territoriales, que traen sexo y rangos de edad.</li>
<li><b>Ubicación de los puestos:</b> los puestos de cada elección se cruzaron por nombre (comparación aproximada) con el archivo <i>puestos de votación.txt</i>. Quedaron ubicados por nombre el 95% (Barranquilla) y el 98% (Soledad) del potencial no especial en 2023, y entre el 86% y el 96% en 2015 y 2019. Los puestos sin coincidencia se ubicaron en el centroide de los demás puestos de su zona. Las zonas 90 (puestos censo), 98 (cárceles) y 99 (rural) se analizan en los resultados, pero no se cruzan con el censo.</li>
<li><b>Área de influencia:</b> cada una de las 14.948 manzanas urbanas del CNPV 2018 (8.984 de Barranquilla y 5.964 de Soledad) se asignó a su puesto más cercano en cada elección. Uniendo manzanas se reconstruyeron las <b>zonas electorales</b>, porque la capa <i>zonas .shp</i> de la carpeta está vacía (0 polígonos).</li>
<li><b>Índice socioeconómico (ISE):</b> primer componente principal de % con educación superior, % con internet, estrato promedio, % en apartamento, personas por hogar, % sin educación o con solo primaria y % con alcantarillado. Explica el 69% de la variación en Barranquilla y el 60% en Soledad, y está estandarizado por municipio. Hacía falta porque en Soledad el estrato casi no varía.</li>
<li><b>Clusters:</b> k-means sobre el ISE, la densidad, la estructura de edad, el % de mujeres, el uso mixto y el % de estrato 1, con las variables recortadas en los percentiles 5 y 95. Se ajustó con los puestos de 2023 y se aplicó a 2015 y 2019. El número de grupos se eligió por silueta: 4 en Barranquilla y 3 en Soledad.</li>
<li><b>Perfil del votante:</b> promedio de las características del área de influencia, ponderado por los votos de cada candidato en cada puesto, más regresiones ponderadas (WLS, con errores robustos) del % del candidato sobre el ISE, el % de 60+ y la densidad.</li>
<li><b>Continuidad territorial:</b> el % de cada candidato se lleva a cada manzana (por su puesto) y se correlacionan los candidatos de distintos años, ponderando por población. Así se pueden comparar elecciones aunque cambien los puestos y la numeración de las zonas.</li>
</ul></section>''')
H.append('<section id="territorio"><h2>El territorio: perfil sociodemográfico (CNPV 2018)</h2><p class="lead">Soledad es casi enteramente estrato 1–2, joven (33,7% menores de 20 años) y densa (18.282 hab/km² urbanos). Barranquilla tiene un norte de estratos altos y envejecido (Norte-Centro Histórico: 70,7% estrato 4–6 y 20,8% de mayores de 60) frente a un sur-occidente y una Metropolitana jóvenes y populares. Dentro de Soledad, las diferencias de ingreso se ven en la educación superior, el internet y la división entre estrato 1 y 2: el noreste y el occidente están más consolidados; el sur y el suroriente, más rezagados.</p>')
H.append(tab(socT,cls=''))
H.append(img('socio_mapas_soledad','Soledad: 9 indicadores por manzana. Densidad, estrato, edades, educación, internet, sexo y uso mixto.'))
H.append(img('socio_mapas_barranquilla','Barranquilla: los mismos 9 indicadores por manzana.'))
H.append(img('socio_edades_municipio','Distribución por edad: Soledad es más joven que Barranquilla.'))
H.append(img('socio_edades_localidad','% de población por grupo de edad, en cada localidad de Barranquilla y en Soledad.'))
H.append(img('socio_estratos','Estrato de las viviendas según la factura de energía.'))
H.append(img('socio_densidad_estrato','Densidad frente a estrato, por manzana: los estratos bajos son los más densos.'))
H.append('</section>')
H.append('<section id="soledad"><h2>Soledad</h2><p class="lead">Inscritos: 261.829 (2015), 302.582 (2019) y 331.112 (2023). La participación es estable, entre 62% y 64%, siete a diez puntos por encima de Barranquilla. En 2023 la Registraduría pasó de 10 a 13 zonas, así que la numeración no es idéntica entre años; para comparar en el tiempo usamos la continuidad por manzana.</p>')
H.append(img('mapa_zonas_soledad','Zonas electorales de Soledad reconstruidas desde las manzanas del censo (2023). Puntos = puestos, del tamaño del potencial.'))
H.append('<h3>¿Qué zona vota más y cuál participa más?</h3><p class="lead">En 2023 las zonas que más votos pusieron fueron la 3 (23.024 votos, 11,1% del total), la 10 (21.189) y la 5 (20.721). Las de mayor participación, la 12 y la 13 (67,4%) y la 8 (66,5%); las de menor, la 2 (52,7%) y la 5 (57,6%). La zona 8 es la más pobre (estrato promedio 1,1; 16–22% con educación superior) y la que más participa en las tres elecciones (71,5%, 69,1% y 66,5%). En el concejo la participación sigue el mismo orden que en la alcaldía: casi no hay votantes que voten solo una de las dos.</p>')
H.append(img('ranking_zonas_soledad','Votos a la alcaldía por zona, con participación y ganador.'))
H.append(img('heat_participacion_zona_soledad','Participación por zona y año, en alcaldía y concejo.'))
H.append(img('mapa_participacion_soledad','Participación por área de influencia de puesto.'))
H.append('<h3>Ficha por zona, 2023</h3>'+tab(ZT,FT))
H.append('<h3>Alcaldía: ¿dónde se gana y qué tan uniforme es?</h3><p class="lead">2015: Joao Herrera (Cambio Radical) ganó 28 puestos; Ucrós se quedó con el corredor central-oriental. 2019: el municipio se partió en tres. Ucrós ganó el occidente-sur y el oriente (19 puestos), Torres (Cambio Radical) el centro (14) y Barraza el noroccidente (4). 2023: Alcira Sandoval ganó 46 de 47 puestos; Elvira Gutiérrez solo uno, en el borde oriental.</p>')
H.append(img('mapa_alcalde_soledad','Arriba: ganador por puesto. Abajo: % del ganador municipal en cada área de puesto.'))
H.append(tab(U[U.Municipio=='Soledad']))
H.append('<p class="note">Cómo leer la tabla: el <b>% de puestos ganados</b> y el rango <b>P10–P90</b> miden si el triunfo fue parejo. La <b>I de Moran</b> (de 0 a 1) mide si los puestos fuertes y débiles se agrupan en el espacio: un valor alto indica voto territorial, de bastiones. La <b>correlación con el ISE</b> muestra si el candidato rinde más en zonas de mayor (positiva) o menor (negativa) nivel socioeconómico.</p>')
H.append('<h3>Gobernación</h3>'+img('mapa_gobernador_soledad','Gobernación en Soledad: ganador por puesto y % del ganador.'))
H.append('<h3>Tipo de votante de cada candidato</h3><p class="lead">En rojo, lo que está por encima del electorado promedio de Soledad; en azul, lo que está por debajo. El patrón más nítido es el de Ucrós (2015, 2019) y Elvira Gutiérrez (2023): más estrato 1, menos educación superior e internet, más población de 60 años y menos densidad. Torres y Joao Herrera tienen el perfil opuesto: más jóvenes y más densidad. Barraza (2019) y Nicolás Petro (2019) sacan más en las áreas con más educación e internet. El votante de Alcira es casi idéntico al promedio del municipio.</p>')
H.append(img('perfil_votante_soledad','Perfil del votante por candidato frente al electorado promedio. ISE en unidades z; densidad en hab/km²; el resto en puntos porcentuales.'))
H.append(img('scatter_ise_soledad','% del candidato por puesto frente al índice socioeconómico, con recta ponderada por potencial.'))
H.append('<h3>Clusters: tres Soledades</h3><p class="lead"><b>C1 Popular joven</b> (19 puestos, 105.729 inscritos): estrato 1, muchos menores de 20 años, la mayor participación (66,7%). <b>C2 Medio muy denso</b> (17 puestos, 124.663 inscritos): mezcla de estratos 1 y 2, la mayor densidad; es el bastión de Cambio Radical (Herrera 51,6% en 2015 y 32,7% en 2023; Torres 33,1% en 2019) y donde peor le va a Ucrós y Elvira (22,4% y 7,0%). <b>C3 Consolidado</b> (11 puestos, 86.866 inscritos): estrato 2, mayor y más educado; vota menos (57,1%) y reparte su voto entre Ucrós y Elvira y la oposición. Alcira 2023 sacó lo mismo en los tres: 44,3%, 45,9% y 43,5%.</p>')
H.append(img('mapa_clusters_soledad','Clusters sociodemográficos de las áreas de puesto (2023).'))
H.append(img('clusters_voto_soledad','Votación por cluster, alcaldía y gobernación, 2015–2023.'))
H.append('<h3>Continuidad territorial entre elecciones</h3>'+img('continuidad_soledad','Correlación ponderada por población del % de cada candidato en 5.219 manzanas habitadas.')+'</section>')
H.append('<section id="sol-concejo"><h2>Soledad · Concejo</h2><p class="lead">El concejo de Soledad es mucho más fragmentado que el de Barranquilla: el número efectivo de partidos por zona va de 6 a 9 (en Barranquilla, de 4 a 6). Cambio Radical fue el primer partido en 2015 (19,2%) y 2019 (16,9%); en 2023 cayó al 12,6% y el Partido Liberal saltó al 23,8%, ganando 12 de las 13 zonas (la 12 la ganó el Centro Democrático). Entre los 20 más votados casi nadie es un enclave puro (35% o más de sus votos en una zona): predomina el voto semiterritorial, con base en una zona y apoyos repartidos.</p>')
H.append(img('heat_concejo_partido_zona_soledad','% de votos válidos al concejo por partido y zona.'))
H.append(img('concejo_concentracion_soledad','Concentración territorial de los 25 candidatos más votados: % de sus votos en su zona principal.'))
H.append('<h3>Clanes electorales: el mismo apellido en la misma zona</h3>'+tab(fs,{'Votos (suma)':'{:,.0f}'}))
H.append('<p class="note">Arraut Varelo pasó por Opción Ciudadana, La U y el Partido Liberal, y Cabrera Carrillo por Cambio Radical y el Conservador, sin perder su zona. El paso de la zona 2 a la 11 coincide con la renumeración de 2023, que partió las zonas del centro. Que haya varios candidatos con el mismo apellido indica relevo familiar, aunque el parentesco no está verificado.</p>')
H.append('<h3>Arrastre: ¿el alcalde arrastra a su lista al concejo?</h3>'+tab(AR,{'Año':'{:.0f}'})+'<p class="lead">La correlación por puesto entre el voto al alcalde y el de su partido al concejo es alta para Ucrós con el Conservador en 2015 (0,68) y para Torres con Cambio Radical en 2019 (0,62), pero baja para Joao Herrera en 2023 (0,32). El de Barraza en 2019 fue un voto personal: donde ella sacó más, la lista de MAIS sacó menos (−0,57).</p></section>')
H.append('<section id="barranquilla"><h2>Barranquilla</h2><p class="lead">La alcaldía la gana el mismo grupo (Char 2015, Pumarejo 2019, Char 2023) con entre 62% y 73% de los votos válidos y prácticamente en el 100% de los puestos. El voto de Char sube un poco con el nivel socioeconómico (2023: 73,0% en el sur popular y 79,2% en el norte alto), pero la diferencia es pequeña. La gobernación es mucho más de clase. El sur popular vota más (58–59%) que el norte (51–54%). Las zonas del centro (1, 2 y 5) son las de menor participación, entre 31% y 46%, porque tienen muchos inscritos que viven en otro lugar.</p>')
H.append(img('mapa_alcalde_barranquilla','Alcaldía de Barranquilla: ganador por puesto y % del ganador.'))
H.append(img('mapa_gobernador_barranquilla','Gobernación en Barranquilla: en 2015 la ciudad se partió entre Verano y Varela; en 2019 y 2023 fue un barrido, con el norte como bastión.'))
H.append(tab(U[U.Municipio=='Barranquilla']))
H.append(img('mapa_participacion_barranquilla','Participación por área de puesto (números = zona).'))
H.append(img('heat_participacion_zona_barranquilla','Participación por zona y año. Las zonas 33–38 son nuevas en 2023.'))
H.append(img('perfil_votante_barranquilla','Perfil del votante por candidato, Barranquilla.'))
H.append(img('scatter_ise_barranquilla','% del candidato frente al ISE, Barranquilla.'))
H.append(img('mapa_clusters_barranquilla','Clusters de Barranquilla: popular sur, medio denso, periferia de baja densidad y norte alto.'))
H.append(img('clusters_voto_barranquilla','Votación por cluster en Barranquilla.'))
H.append(img('continuidad_barranquilla','Continuidad territorial en Barranquilla: Bohórquez 2019 ≈ Nicolás Petro 2019 ≈ Bohórquez 2023 ≈ Varela 2023.'))
H.append('<h3>Concejo</h3><p class="lead">Cambio Radical crece de 19,2% (2015) a 23,3% (2019) y 26,5% (2023), y el Conservador baja de 26,5% a 18,4%. Los 20 candidatos más votados de cada año tienen voto disperso por toda la ciudad, sin enclaves, aunque varios concejales repiten en tres elecciones con base estable (Trocha Gómez en las zonas 3–4, Fuentes Pumarejo, Vergara Díaz).</p>')
H.append(img('heat_concejo_partido_zona_barranquilla','% al concejo por partido y zona, Barranquilla.'))
H.append(img('concejo_concentracion_barranquilla','Concentración territorial de los candidatos al concejo, Barranquilla.'))
H.append(tab(fb,{'Votos (suma)':'{:,.0f}'})+'</section>')
H.append('''<section id="oculto"><h2>Lo que está oculto en los datos</h2>''')
H.append(img('participacion_vs_ise','Participación frente al ISE: la pendiente negativa es más marcada en Soledad.'))
H.append('<p class="lead"><b>Voto movilizado.</b> En los dos municipios y en las tres elecciones, los puestos de menor nivel socioeconómico participan más. En Soledad, una desviación estándar menos de ISE equivale a entre 2,7 y 4,3 puntos más de participación (en Barranquilla, entre 2,3 y 3,1). Esto no es lo que pasa con el voto de opinión en el resto del país, donde votan más los de mayor educación: aquí la participación la sostienen estructuras que transportan y organizan votantes. También participan menos los puestos con más mayores de 60 y más mujeres.</p>')
H.append(img('mapa_inscritos_residente','Inscritos por adulto residente en cada zona (2023 frente al CNPV 2018).'))
H.append('<p class="lead"><b>Se vota donde no se vive.</b> En Soledad hay 0,89 inscritos por adulto residente; en Barranquilla, 1,42. Barranquilla atrae votantes del área metropolitana, entre ellos de Soledad. Dentro de Soledad, el centro histórico concentra puestos e inscritos, mientras la periferia sur y occidental, que creció con urbanizaciones nuevas, tiene pocos puestos. Quien controle el transporte desde los barrios nuevos hasta los puestos del centro tiene ventaja.</p>')
H.append('<p class="lead"><b>Votos que se pierden.</b> En gobernación los votos no marcados llegan al 18–22% en el cluster popular, frente a 4–11% en los de mayor nivel. Es un voto de alguien que fue a la urna (casi siempre por la alcaldía o el concejo) y dejó en blanco el tarjetón departamental: un mercado de 28.747 votos en Soledad en 2023 para quien logre que ese elector marque.</p>')
H.append('<p class="lead"><b>Pocas mesas atípicas.</b> Solo 7 mesas en seis elecciones tienen un resultado del candidato más de 3 desviaciones estándar por encima de su puesto (con 60% o más y al menos 50 votos). Las mesas donde el concejo tiene 10 o más votos que la alcaldía son entre 5 y 39 por elección. No hay señales de anomalías sistemáticas; el detalle está en el Excel.</p></section>')
H.append('''<section id="advertencias"><h2>Advertencias metodológicas</h2><ul class="tight">
<li><b>Inferencia ecológica:</b> el "perfil del votante" describe los territorios donde cada candidato saca más votos, no a las personas que votaron por él.</li>
<li><b>Áreas de influencia:</b> se asume que cada quien vota en el puesto más cercano a su casa. El indicador de inscritos por residente muestra que no siempre es así, sobre todo en el centro de Soledad y de Barranquilla.</li>
<li><b>Censo 2018 frente a 2023:</b> la población cambió (crecimiento urbano y llegada de migrantes venezolanos, que no votan). Las zonas de expansión pueden estar subrepresentadas.</li>
<li><b>Ubicación de puestos:</b> 8 puestos de 2023, 16 de 2019 y 20 de 2015 (sin contar las zonas especiales) se ubicaron en el centroide de su zona por falta de coincidencia de nombre (columna <i>precision_geo</i> en el Excel).</li>
<li><b>Clanes:</b> se identifican por dos apellidos iguales; el parentesco no está verificado.</li></ul>
<h3>Archivos entregados</h3><ul class="tight"><li><b>analisis_electoral_bquilla_soledad_2015_2023.xlsx</b>: 20 hojas con todas las tablas (zonas, puestos, perfiles, regresiones, clusters, concejo, clanes, continuidad, anomalías).</li>
<li><b>gis/zonas_reconstruidas.geojson</b>, <b>gis/areas_influencia_puestos.geojson</b> y <b>gis/puestos_votacion.geojson</b>: se abren en QGIS, con resultados y censo por año.</li></ul></section></main></body></html>''')
open('/home/claude/w/informe_bq_soledad.html','w').write(''.join(H))
import os; print(os.path.getsize('/home/claude/w/informe_bq_soledad.html')/1e6)
