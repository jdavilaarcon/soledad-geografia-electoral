# Soledad territorial 2007–2023: de la zona a la manzana

Análisis electoral y sociodemográfico de Soledad (Atlántico) para las elecciones de Alcaldía y Concejo de 2007, 2011, 2015, 2019 y 2023. Los resultados mesa a mesa se cruzan con el censo 2018 manzana por manzana, el índice de pobreza multidimensional (IPM) del DANE y los microdatos censales, para identificar en cada territorio al votante mediano y a los territorios que deciden la Alcaldía.

**Ver el explorador interactivo:** abre `territorial-2007-2023/index.html` publicado con GitHub Pages (necesita servirse por HTTP, porque carga `data.json`, `geo.json` y `mz.json`).

## Unidades territoriales

| Unidad | Cuántas | Origen |
|---|---|---|
| Zonas | 6 (Norte, Noroccidente, Nororiente, Suroriente, Sur, Suroccidente) | Barrios marcados en el proyecto de QGIS "zonas soledad" |
| Zonas registrales | 13 | Zonas de la Registraduría de 2023 |
| Sectores urbanos | 40 | Marco Geoestadístico del DANE |
| Secciones urbanas | 284 | Marco Geoestadístico del DANE |
| Barrios | 224 | Capa de barrios de Soledad |
| Manzanas | 5.964 | MGN integrado con el CNPV 2018 |
| Puestos de votación | 24 (2007) a 49 (2023) | Registraduría, con coordenadas |

## Qué contiene

| Ruta | Contenido |
|---|---|
| `index.html` | Explorador: mapa por zona, sector, sección, barrio, manzana y puesto; las seis zonas; informe; bisagras y focalización; votante mediano; importancia de los puestos y otros análisis. |
| `data.json`, `geo.json`, `mz.json` | Datos, geometrías y manzanas de la página. |
| `tablas/` | CSV: resumen por zona y año, bisagras en todos los niveles, puestos, resultados de Alcaldía por puesto, 19 más votados al Concejo por puesto, censo y votante mediano por unidad, barrios con su zona y manzanas. |
| `gis/` | GeoJSON (WGS84) para QGIS: zonas, sectores, secciones, barrios con zona y puestos 2007–2023. |
| `scripts/` | Código en Python del análisis (como referencia; las rutas apuntan al entorno original). |

## Hallazgos principales

- En 2023, el Sur (84.372 habilitados) y el Suroriente (81.724) reúnen la mitad del censo electoral. El Suroriente tiene 1,96 inscritos por adulto residente; el Norte, con 142.501 residentes, 0,44.
- 2019 fue decidido en el Suroriente: Rodolfo Ucrós sacó allí 13.846 votos netos sobre William Torres, el 158 % de su ventaja municipal (bisagra individual). Un traslado de unos 10 puntos solo en el Sur o solo en el Suroriente habría volteado el resultado.
- 2015: el Sur, el Norte y el Nororiente bastaron para la victoria de Joao Herrera; Ucrós solo ganó el Suroriente.
- 2007, 2011 y 2023 no tuvieron bisagra: el ganador sacó entre 16 y 21 puntos de ventaja. En 2023 Alcira Sandoval ganó las seis zonas y los 49 puestos.
- La participación por puesto sube con el IPM de su área en todas las elecciones (correlación entre 0,38 y 0,51): votan más los territorios más pobres.
- En 2023, 16 de los 49 puestos concentran el 52 % del censo electoral.

## Método, en breve

1. **Resultados:** votos por mesa de la Registraduría agregados por puesto. Participación = votos totales de Alcaldía sobre habilitados. Votos válidos = candidatos + blanco.
2. **Zonas propias:** unión de los barrios de cada capa del proyecto de QGIS. Los barrios homónimos (Zona Industrial, Nueva Esperanza) se resolvieron con la capa Nororiente dibujada y con la cercanía a cada zona; tres barrios sin zona toman la de sus vecinos.
3. **Puestos:** cada puesto se ubica en su barrio y toma el sector y la sección de la manzana más cercana. Su área de influencia son las manzanas cuyo puesto más cercano es ese puesto.
4. **Bisagras:** aporte neto (ganador − segundo) por unidad, conjunto decisivo, bisagra individual (aporte mayor que la ventaja) y traslado para voltear (puntos que tendrían que pasar del ganador al segundo solo en esa unidad para empatar).
5. **Votante mediano:** microdatos de personas y viviendas del CNPV 2018 (adultos), unidos a cada manzana.
6. **Concejo:** cifra repartidora con umbral y curul de oposición; reproduce a los elegidos oficiales.

**Advertencia:** es inferencia ecológica. Describe territorios, no el voto de personas individuales.

## Fuentes

- Registraduría Nacional del Estado Civil: resultados por mesa y censo electoral.
- DANE: CNPV 2018 (MGN a nivel de manzana y microdatos), índice de pobreza multidimensional por manzana.

**Jose Dávila** · Dataland
