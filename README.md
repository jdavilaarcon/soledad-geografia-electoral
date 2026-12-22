# Geografía electoral de Barranquilla y Soledad, 2015–2023

Análisis de las elecciones territoriales de 2015, 2019 y 2023 en Barranquilla y Soledad (Atlántico, Colombia): alcaldía, gobernación y concejo, cruzados con el Censo Nacional de Población y Vivienda 2018 (DANE) a nivel de manzana.

**Ver la visualización interactiva:** abre `index.html` publicado con GitHub Pages.

> **Nuevo: [Soledad territorial 2007–2023](territorial-2007-2023/).** Cinco elecciones de Alcaldía y Concejo por zona, sector y sección urbana del DANE, barrio, manzana y puesto, con censo 2018, IPM, votante mediano, bisagras y focalización. Explorador en `territorial-2007-2023/index.html`.

## Qué contiene

| Ruta | Contenido |
|---|---|
| `index.html` + `app.js` | Visualización interactiva en D3 con nueve vistas: hallazgos, curvas por puesto, mapas por candidato, zonas, potencial de movilización, perfil del votante, clusters territoriales, censo 2018, continuidad territorial y concejo. |
| `informe/` | Informe estático con 32 gráficos y mapas. |
| `redes/` | Cuatro piezas gráficas sobre Soledad (1080×1350). |
| `data/datos_bq_soledad.json` | Datos de la visualización: puestos, votos por candidato, perfil censal, zonas, concejo y continuidad. |
| `data/geo_bq_soledad.json` | Geometrías simplificadas de áreas de puesto y zonas. |
| `data/*.geojson` | Capas GIS (zonas reconstruidas, áreas de influencia, puestos) para QGIS. |
| `data/analisis_electoral_bquilla_soledad_2015_2023.xlsx` | Libro con 20 hojas de tablas y resultados. |
| `scripts/` | Código en Python del análisis (como referencia; las rutas apuntan al entorno original). |

## Método, en breve

1. **Resultados:** votos por mesa de la Registraduría (2015, 2019 y 2023) y censo electoral por puesto.
2. **Ubicación de los puestos:** los puestos de cada elección se cruzan por nombre (comparación aproximada) con un archivo de puestos georreferenciados. Se ubica así entre el 86% y el 98% del potencial electoral.
3. **Áreas de influencia:** cada una de las 14.948 manzanas urbanas del CNPV 2018 se asigna a su puesto más cercano. Uniendo manzanas se reconstruyen las zonas electorales.
4. **Índice socioeconómico (ISE):** primer componente principal de educación superior, internet, estrato, tipo de vivienda, hacinamiento y servicios.
5. **Clusters:** k-means sobre ISE, densidad, estructura de edad, sexo y uso mixto (4 en Barranquilla, 3 en Soledad).
6. **Perfil del votante:** promedios ponderados por votos y regresiones WLS por puesto.
7. **Continuidad territorial:** correlación, ponderada por población, del porcentaje de cada candidato en cada manzana.
8. **Concejo:** cifra repartidora con umbral y curul del Estatuto de la Oposición. El método reproduce a los 19 elegidos oficiales de 2015.

**Advertencia:** es inferencia ecológica. Describe territorios, no el voto de personas individuales.

## Fuentes

- Registraduría Nacional del Estado Civil: resultados por mesa y censo electoral.
- DANE: Censo Nacional de Población y Vivienda 2018, Marco Geoestadístico Nacional a nivel de manzana.

## Autor

**Jose Dávila** · Economista · Maestría en Economía Aplicada, Universidad de los Andes.

Diseño de la visualización inspirado en el trabajo de [John Alexis Guerra Gómez](https://johnguerra.co/).
