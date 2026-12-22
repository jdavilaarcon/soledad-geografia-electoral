# Scripts del análisis territorial de Soledad 2007–2023

Se ejecutan en este orden, desde una carpeta con los insumos (las rutas apuntan al entorno original):

1. `b1_geo_censo.py`: barrios, zonas registrales 2023, tipologías, manzanas MGN-CNPV 2018 con IPM y microdatos de adultos del CNPV.
2. `b2_elec.py` (+ `helpers.py`): resultados por puesto 2007–2023 (Alcaldía y Concejo), ubicación de puestos en barrios, áreas de influencia y edad del electorado.
3. `zonas_propias.py` (+ `zonas_user.json`): asignación de los 224 barrios a las seis zonas del proyecto de QGIS "zonas soledad".
4. `b3_build.py`: primera versión (zona registral × tipología) y persistencia territorial entre candidaturas.
5. `b4_build.py`: versión final: zonas, sectores y secciones DANE, barrios, manzanas, bisagras, focalización, votante mediano y descriptivos. Genera `data.json`, `geo.json` y `mz.json`.

Insumos: `soledad-resultados.json` (atlas de Soledad), `cc_barrio.shp`, `manzanas_bq_sol.shp` (MGN integrado CNPV), `VULNRB_IPMxMZ` (IPM DANE), microdatos `08_Atlantico_CSV.zip` (CNPV 2018), `gis_soledad_alcaldia_concejo.gpkg` y `zonas.gpkg`.
