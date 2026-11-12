let D, G, geoP;
async function boot() {
  [D, G] = await Promise.all([fetch('data/datos_bq_soledad.json').then(r => r.json()), fetch('data/geo_bq_soledad.json').then(r => r.json())]);
  geoP = new Map(G.puestos.features.map(f => [f.id, f]));
  init();
}
const MUN = {S: 'SOLEDAD', B: 'BARRANQUILLA'}, MUNT = {S: 'Soledad', B: 'Barranquilla'};
const CORP = {ALCALDE: 'ALC', GOBERNADOR: 'GOB'}, CORPT = {ALCALDE: 'Alcaldía', GOBERNADOR: 'Gobernación'};
const YEARS = [2015, 2019, 2023];
const S = {m: 'S', a: 2023, corp: 'ALCALDE'};
const BLANK = 'Voto en blanco', GRAY = '#9a9893';
const EXTRA = ['#eda100', '#e87ba4', '#6250d6', '#008300', '#e34948', '#1baf7a', '#2a78d6', '#eb6834'];
const f0 = d3.format(',.0f'), f1 = d3.format(',.1f'), f2 = d3.format(',.2f');
const fmt0 = v => v == null ? '–' : f0(v).replace(/,/g, '.');
const fmt1 = v => v == null ? '–' : f1(v).replace(/,/g, '#').replace(/\./g, ',').replace(/#/g, '.');
const fmt2 = v => v == null ? '–' : f2(v).replace(/,/g, '#').replace(/\./g, ',').replace(/#/g, '.');
const pctf = v => v == null ? '–' : fmt1(v) + '%';

// ---------- helpers
function candList(a, m, corp) { return D.cands[`${a}|${MUN[m]}|${corp}`] || []; }
function colorMap(list) {
  const used = new Set(), out = {}; let k = 0;
  list.forEach(c => {
    if (c.n === BLANK) { out[c.n] = GRAY; return; }
    let col = D.colores[c.n];
    if (!col || used.has(col)) { while (used.has(EXTRA[k % EXTRA.length])) k++; col = EXTRA[k % EXTRA.length]; k++; }
    used.add(col); out[c.n] = col;
  });
  return out;
}
function puestos(a, m) { return D.puestos.filter(p => p.a === a && p.m === m); }
function shares(p, corp) {
  const v = p.v[CORP[corp]]; if (!v) return null;
  let val = 0; for (const k in v) if (k !== '_nulo' && k !== '_nm') val += v[k];
  const o = {_val: val, _tot: val + (v._nulo || 0) + (v._nm || 0)};
  for (const k in v) o[k] = val ? 100 * v[k] / val : null;
  o._votos = v; return o;
}
const tip = d3.select('#tip');
function showTip(ev, html) { tip.html(html).style('opacity', 1); moveTip(ev); }
function moveTip(ev) {
  const t = tip.node(), w = t.offsetWidth, h = t.offsetHeight;
  let x = ev.clientX + 14, y = ev.clientY + 14;
  if (x + w > innerWidth - 8) x = ev.clientX - w - 14;
  if (y + h > innerHeight - 8) y = ev.clientY - h - 14;
  tip.style('left', x + 'px').style('top', y + 'px');
}
function hideTip() { tip.style('opacity', 0); }
function el(parent, tag, cls, html) { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; parent.appendChild(e); return e; }
function seg(parent, label, opts, val, on) {
  const l = el(parent, 'label'); el(l, 'span', null, label);
  const s = el(l, 'div', 'seg');
  opts.forEach(([v, t]) => { const b = el(s, 'button', v === val ? 'on' : '', t); b.onclick = () => on(v); });
}
function sel(parent, label, opts, val, on) {
  const l = el(parent, 'label'); el(l, 'span', null, label);
  const s = el(l, 'select'); opts.forEach(([v, t]) => { const o = el(s, 'option', null, t); o.value = v; if (String(v) === String(val)) o.selected = true; });
  s.onchange = () => on(s.value); return s;
}
function width(node) { return Math.max(320, node.getBoundingClientRect().width); }
function legend(parent, items) {
  const l = el(parent, 'div', 'legend');
  items.forEach(([t, c]) => el(l, 'span', null, `<i style="background:${c}"></i>${t}`));
}
function projFor(features, w, h) { return d3.geoMercator().fitSize([w, h], {type: 'FeatureCollection', features}); }
function zonasGeo(a, m) { return G.zonas.features.filter(f => f.properties.a === a && f.properties.m === m); }
function stdControls(c, opt, rerender) {
  const ctl = el(c, 'div', 'controls');
  if (opt.m !== false) seg(ctl, 'Municipio', [['S', 'Soledad'], ['B', 'Barranquilla']], S.m, v => { S.m = v; rerender(); });
  if (opt.a !== false) seg(ctl, 'Año', YEARS.map(y => [y, String(y)]), S.a, v => { S.a = +v; rerender(); });
  if (opt.corp !== false) seg(ctl, 'Corporación', [['ALCALDE', 'Alcaldía'], ['GOBERNADOR', 'Gobernación']], S.corp, v => { S.corp = v; rerender(); });
  return ctl;
}
function drawZoneOutlines(g, path, a, m, labels) {
  const zs = zonasGeo(a, m);
  g.append('g').selectAll('path').data(zs).join('path').attr('d', path).attr('fill', 'none').attr('stroke', '#1b1e23').attr('stroke-width', .9).attr('stroke-opacity', .75).style('pointer-events', 'none');
  if (labels) g.append('g').selectAll('text').data(zs.filter(f => f.properties.z < 90)).join('text')
    .attr('transform', f => `translate(${path.centroid(f)})`).attr('text-anchor', 'middle').attr('dy', '.35em')
    .attr('font-size', m === 'S' ? 11 : 8.5).attr('font-weight', 700).attr('fill', '#1b1e23')
    .attr('paint-order', 'stroke').attr('stroke', '#faf5e5').attr('stroke-width', 3).style('pointer-events', 'none').text(f => f.properties.z);
}
function sortableTable(parent, cols, rows) {
  const tw = el(parent, 'div', 'tw'), t = el(tw, 'table', 't');
  const thead = el(t, 'thead'), tr = el(thead, 'tr'), tb = el(t, 'tbody');
  let key = null, asc = false;
  const draw = () => {
    const r = key == null ? rows : rows.slice().sort((x, y) => { const a = x[key], b = y[key]; if (a == null) return 1; if (b == null) return -1; return (a < b ? -1 : a > b ? 1 : 0) * (asc ? 1 : -1); });
    tb.innerHTML = r.map(d => '<tr>' + cols.map(c => `<td class="${c.n ? 'n' : ''}">${c.f ? c.f(d[c.k], d) : (d[c.k] ?? '–')}</td>`).join('') + '</tr>').join('');
  };
  cols.forEach(c => { const th = el(tr, 'th', null, c.t); th.onclick = () => { if (key === c.k) asc = !asc; else { key = c.k; asc = !c.n; } draw(); }; });
  draw();
}

// ---------- pages
const PAGES = [
  {id: 'resumen', t: 'Hallazgos: lo que dicen los datos', f: pageResumen},
  {sec: 'Elecciones'},
  {id: 'curvas', t: 'Curvas: ¿cómo votó cada puesto?', f: pageCurvas},
  {id: 'mapas', t: 'Mapas: ¿dónde está la fuerza de cada candidato?', f: pageMapas},
  {id: 'zonas', t: 'Zonas: ¿cuál vota más y cuál participa más?', f: pageZonas},
  {id: 'potencial', t: 'Potencial: dónde hay votos por movilizar', f: pagePotencial},
  {sec: 'Votantes y territorio'},
  {id: 'votante', t: 'Votante: ¿quién vota por quién?', f: pageVotante},
  {id: 'territorios', t: 'Territorios: tres Soledades, cuatro Barranquillas', f: pageTerritorios},
  {id: 'censo', t: 'Censo 2018: el territorio por dentro', f: pageCenso},
  {sec: 'Estructuras'},
  {id: 'continuidad', t: 'Continuidad: los mismos territorios, elección tras elección', f: pageContinuidad},
  {id: 'concejo', t: 'Concejo: partidos, barrios y clanes', f: pageConcejo},
  {id: 'metodo', t: 'Método y datos', f: pageMetodo},
];
const REAL = PAGES.filter(p => p.id);
let nav;
function init() {
  nav = document.getElementById('nav');
PAGES.forEach(p => { if (p.sec) el(nav, 'div', 'sec', p.sec); else { const a = el(nav, 'a', null, p.t); a.href = '#' + p.id; a.dataset.id = p.id; } });
document.getElementById('toggle').onclick = () => document.getElementById('sidebar').classList.toggle('open');
function route() {
  const id = (location.hash || '#resumen').slice(1);
  const page = REAL.find(p => p.id === id) || REAL[0];
  nav.querySelectorAll('a').forEach(a => a.classList.toggle('active', a.dataset.id === page.id));
  document.getElementById('sidebar').classList.remove('open');
  const main = document.getElementById('main'); main.innerHTML = '';
  const body = el(main, 'div');
  const render = () => { body.innerHTML = ''; page.f(body, render); };
  render();
  const i = REAL.indexOf(page), pg = el(main, 'div', 'pager');
  if (i > 0) { const a = el(pg, 'a', null, `<small>Anterior</small>${REAL[i - 1].t}`); a.href = '#' + REAL[i - 1].id; }
  if (i < REAL.length - 1) { const a = el(pg, 'a', 'next', `<small>Siguiente</small>${REAL[i + 1].t}`); a.href = '#' + REAL[i + 1].id; }
  el(main, 'footer', null, 'Datos: Registraduría Nacional del Estado Civil (resultados por mesa 2015, 2019 y 2023; censo electoral por puesto) · DANE, Censo Nacional de Población y Vivienda 2018 (MGN nivel manzana). Áreas de influencia: cada manzana asignada a su puesto más cercano. Diseño inspirado en las visualizaciones de <a href="https://johnguerra.co/">John Alexis Guerra Gómez</a>.');
  scrollTo(0, 0);
}
  addEventListener('hashchange', route);
  let rT; addEventListener('resize', () => { clearTimeout(rT); rT = setTimeout(route, 250); });
  route();
}

// ================= RESUMEN
function pageResumen(c) {
  el(c, 'h1', null, '¿Cómo votan Barranquilla y Soledad?');
  el(c, 'div', 'sub', 'Alcaldía, gobernación y concejo en 2015, 2019 y 2023, cruzados con el Censo 2018 manzana por manzana');
  el(c, 'p', 'lead', 'Cada puesto de votación se ubicó en el mapa y se le asignaron las manzanas más cercanas del censo. Así sabemos quién vive alrededor de cada puesto: edad, educación, estrato, internet, densidad. Con eso podemos preguntar dónde se gana, quién participa, qué tipo de votante tiene cada candidato y qué estructuras se repiten de una elección a otra.');
  const k = el(c, 'div', 'kpis');
  [['331.112', 'inscritos en Soledad en 2023 (+26% desde 2015)'], ['62,9%', 'participación en la alcaldía de Soledad 2023 (Barranquilla: 55,4%)'], ['97%', 'de las viviendas de Soledad son estrato 1–2'], ['r = 0,85', 'coincidencia territorial entre Ucrós 2019 y Elvira Gutiérrez 2023']]
    .forEach(([b, s]) => el(k, 'div', 'kpi', `<b>${b}</b><span>${s}</span>`));
  el(c, 'h2', null, 'Diez hallazgos');
  const cards = el(c, 'div', 'cards');
  [
    ['En Soledad, los más pobres votan más', 'La participación cae a medida que sube el nivel socioeconómico del barrio (r = −0,41 en 2015, −0,58 en 2019 y −0,49 en 2023). Es la firma de un voto movilizado, no de opinión.', 'potencial'],
    ['El eje Ucrós frente a Joao Herrera', 'Donde vota Ucrós no vota Herrera (r = −0,87 por manzana). Ucrós 2019 repite su mapa de 2015 (0,91) y Elvira Gutiérrez 2023 lo hereda (0,85).', 'continuidad'],
    ['2019: la elección más territorial; 2023: un barrido parejo', 'Ucrós ganó con 32,6% y solo en el 55% de los puestos (I de Moran 0,84). Alcira Sandoval ganó 46 de 47 puestos, con 40–51% en casi todos.', 'curvas'],
    ['Alcira no tuvo nicho: le quitó a todos', 'Sacó entre 43% y 46% en los tres tipos de territorio. Su mapa se parece al de Barraza 2019 (0,44) y es el opuesto del de Elvira (−0,61).', 'territorios'],
    ['El votante de Ucrós y Elvira: popular y envejecido', 'Por cada desviación estándar más de nivel socioeconómico, Ucrós 2019 pierde 9,2 puntos; por cada desviación estándar más de población mayor de 60, gana 9,8.', 'votante'],
    ['En el concejo, el territorio es de las familias', 'Orozco Llerena (zona 5, tres elecciones) o Arraut Varelo (zona 2 → 11, con tres partidos) conservan su zona aunque cambien de partido. Los Liberales ganaron 12 de las 13 zonas en 2023.', 'concejo'],
    ['La gobernación en Soledad se gana en el territorio de Ucrós', 'Noguera 2019 y Verano 2023 sacaron sus mejores resultados donde votaba Ucrós (r = 0,55 y 0,56). La oposición departamental rinde donde votó Barraza.', 'continuidad'],
    ['El voto no marcado es un marcador de pobreza', 'En la gobernación va de 4% en el norte de Barranquilla a 22–25% en las zonas más pobres de Soledad (la 8 y la 12).', 'zonas'],
    ['Se vota donde no se vive', 'El centro histórico de Soledad tiene casi 2 inscritos por cada adulto residente; la periferia, entre 0,4 y 0,6. La logística del día de elecciones es decisiva.', 'zonas'],
    ['Barranquilla: Char gana parejo; la gobernación divide por clase', 'Char ganó el 100% de los puestos en 2023. Verano sacó 42,5% en el sur popular y 63,6% en el norte (R² = 0,71).', 'mapas'],
  ].forEach(([h, p, l]) => { const d = el(cards, 'div', 'card', `<h4>${h}</h4><p>${p}</p>`); const a = el(d, 'a', 'go', 'Ver →'); a.href = '#' + l; });
  el(c, 'h2', null, 'Participación por municipio');
  const R = D.resumen;
  sortableTable(c, [{k: 'municipio', t: 'Municipio', f: v => v[0] + v.slice(1).toLowerCase()}, {k: 'anio', t: 'Año', n: 1}, {k: 'potencial', t: 'Inscritos', n: 1, f: fmt0}, {k: 'particip_ALCALDE', t: '% Alcaldía', n: 1, f: fmt1}, {k: 'particip_GOBERNADOR', t: '% Gobernación', n: 1, f: fmt1}, {k: 'particip_CONCEJO', t: '% Concejo', n: 1, f: fmt1}], R);
}

// ================= CURVAS
function pageCurvas(c, rerender) {
  el(c, 'h1', null, '¿Cómo votó cada puesto?');
  el(c, 'div', 'sub', `${CORPT[S.corp]} de ${MUNT[S.m]}, ${S.a}`);
  el(c, 'p', 'lead', 'Cada fila es un puesto de votación. Los puntos muestran el porcentaje de cada candidato en ese puesto y la línea la diferencia entre ambos. El tamaño del punto indica cuántos votos válidos hubo en el puesto. Arriba quedan los puestos donde gana el primer candidato; abajo, donde gana el segundo.');
  const ctl = stdControls(c, {}, rerender);
  const list = candList(S.a, S.m, S.corp), cmap = colorMap(list);
  const names = list.map(d => d.n);
  if (!S.cA || !names.includes(S.cA)) S.cA = names[0];
  if (!S.cB || !names.includes(S.cB) || S.cB === S.cA) S.cB = names.find(n => n !== S.cA);
  sel(ctl, 'Candidato A', names.map(n => [n, n]), S.cA, v => { S.cA = v; if (S.cB === v) S.cB = names.find(n => n !== v); rerender(); });
  sel(ctl, 'Candidato B', names.filter(n => n !== S.cA).map(n => [n, n]), S.cB, v => { S.cB = v; rerender(); });
  const A = S.cA, B = S.cB, ca = cmap[A], cb = cmap[B];
  const rows = puestos(S.a, S.m).map(p => { const s = shares(p, S.corp); return s && {p, a: s[A] || 0, b: s[B] || 0, val: s._val, s}; }).filter(d => d && d.val > 0);
  rows.forEach(d => d.d = d.a - d.b);
  rows.sort((x, y) => y.d - x.d);
  const nA = rows.filter(d => d.d > 0).length;
  const lg = el(c, 'div', 'legend'); lg.innerHTML = `<span><i style="background:${ca}"></i>${A}</span><span><i style="background:${cb}"></i>${B}</span><span class="muted">${A} supera a ${B} en <b>${nA}</b> de ${rows.length} puestos</span>`;
  const box = el(c, 'div', 'chart'); const W = width(box);
  const rowH = Math.max(5, Math.min(11, 760 / rows.length)), gap = 26;
  const m = {t: 34, r: 190, b: 34, l: 10}, H = m.t + m.b + rows.length * rowH + gap;
  const xmax = Math.min(100, Math.ceil((d3.max(rows, d => Math.max(d.a, d.b)) + 5) / 10) * 10);
  const x = d3.scaleLinear([0, xmax], [m.l, W - m.r]);
  const y = i => m.t + i * rowH + (i >= nA ? gap : 0) + rowH / 2;
  const r = d3.scaleSqrt([0, d3.max(rows, d => d.val)], [1.6, Math.max(4, rowH * .9)]);
  const svg = d3.select(box).append('svg').attr('width', W).attr('height', H);
  svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${m.t - 6})`).call(d3.axisTop(x).ticks(10).tickSize(-(H - m.t - m.b + 12)).tickFormat(d => d)).call(g => g.select('.domain').remove()).call(g => g.selectAll('line').attr('stroke', '#ebe3c9'));
  svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${H - m.b + 6})`).call(d3.axisBottom(x).ticks(10).tickFormat(d => d)).call(g => g.select('.domain').remove());
  svg.append('text').attr('x', (m.l + W - m.r) / 2).attr('y', 10).attr('text-anchor', 'middle').attr('font-size', 11).attr('font-weight', 600).text('% de votos válidos en el puesto');
  if (nA > 0 && nA < rows.length) {
    const ys = m.t + nA * rowH + gap / 2;
    svg.append('line').attr('x1', m.l).attr('x2', W - m.r + 150).attr('y1', ys).attr('y2', ys).attr('stroke', '#a9a59a').attr('stroke-dasharray', '3,3');
  }
  [[A, ca, 0, nA], [B, cb, nA, rows.length]].forEach(([n, col, i0, i1]) => { if (i1 > i0) svg.append('text').attr('x', W - 8).attr('y', (y(i0) + y(i1 - 1)) / 2).attr('text-anchor', 'end').attr('font-family', 'Georgia,serif').attr('font-weight', 700).attr('font-size', 15).attr('fill', col).text(`Ganó ${n}`); });
  const g = svg.append('g');
  const row = g.selectAll('g').data(rows).join('g').attr('transform', (d, i) => `translate(0,${y(i)})`);
  row.append('line').attr('x1', d => x(d.a)).attr('x2', d => x(d.b)).attr('stroke', '#b7ae93').attr('stroke-width', 1);
  row.append('circle').attr('cx', d => x(d.b)).attr('r', d => r(d.val)).attr('fill', cb).attr('fill-opacity', .85).attr('stroke', '#faf5e5').attr('stroke-width', .8);
  row.append('circle').attr('cx', d => x(d.a)).attr('r', d => r(d.val)).attr('fill', ca).attr('fill-opacity', .85).attr('stroke', '#faf5e5').attr('stroke-width', .8);
  const top = new Set(rows.slice().sort((p, q) => q.val - p.val).slice(0, Math.min(10, Math.ceil(rows.length / 6))).map(d => d.p.id));
  const lab = row.filter(d => top.has(d.p.id));
  lab.append('text').attr('x', d => x(Math.max(d.a, d.b)) + r(d.val) + 5).attr('dy', '.35em').attr('font-size', 10.5).attr('paint-order', 'stroke').attr('stroke', '#faf5e5').attr('stroke-width', 3).text(d => `${d.p.n.slice(0, 30)} · Z${d.p.z}`);
  lab.append('text').attr('x', d => x((d.a + d.b) / 2)).attr('dy', -4).attr('text-anchor', 'middle').attr('font-size', 9).attr('fill', '#6b6d70').text(d => (d.d > 0 ? '+' : '') + fmt1(d.d));
  row.append('rect').attr('x', m.l).attr('width', W - m.l).attr('y', -rowH / 2).attr('height', rowH).attr('fill', 'transparent')
    .on('mouseenter', function (ev, d) { d3.select(this.parentNode).selectAll('circle').attr('stroke', '#1b1e23').attr('stroke-width', 1.5); showTip(ev, tipPuesto(d.p, d.s, list, cmap)); })
    .on('mousemove', moveTip).on('mouseleave', function () { d3.select(this.parentNode).selectAll('circle').attr('stroke', '#faf5e5').attr('stroke-width', .8); hideTip(); });
  el(c, 'p', 'note', 'Las zonas 90 (puestos censo), 98 (cárceles) y 99 (rural) aparecen en esta vista pero no tienen área en los mapas.');
}
function tipPuesto(p, s, list, cmap) {
  let h = `<b>${p.n}</b><br><span class="muted">Zona ${p.z} · puesto ${p.p} · ${fmt0(p.pot)} inscritos · participación ${pctf(p.part)}</span><br>`;
  list.forEach(c => { if (s[c.n] != null) h += `<span class="swatch" style="background:${cmap[c.n]}"></span>${c.n}: <b>${pctf(s[c.n])}</b> (${fmt0(s._votos[c.n])})<br>`; });
  if (p.ise != null) h += `<span class="muted">ISE ${fmt2(p.ise)} · estrato ${fmt2(p.estr)} · educ. sup. ${pctf(p.sup)} · 60+ ${pctf(p.p60)}</span>`;
  return h;
}

// ================= MAPAS
function pageMapas(c, rerender) {
  el(c, 'h1', null, '¿Dónde está la fuerza de cada candidato?');
  el(c, 'div', 'sub', `${CORPT[S.corp]} de ${MUNT[S.m]}, ${S.a}`);
  el(c, 'p', 'lead', 'Cada polígono es el área de influencia de un puesto: las manzanas del censo más cercanas a él. El primer mapa muestra quién ganó cada puesto; los demás, el porcentaje de cada candidato, con su propia escala de color. Las líneas negras son las zonas electorales y los números, su código. Pase el cursor sobre un área para ver el detalle.');
  stdControls(c, {}, rerender);
  const list = candList(S.a, S.m, S.corp), cmap = colorMap(list);
  const show = list.filter(d => d.pct >= 3.5 || d.n === BLANK).slice(0, 5);
  const ps = puestos(S.a, S.m).filter(p => geoP.has(p.id)).map(p => ({p, s: shares(p, S.corp), f: geoP.get(p.id)})).filter(d => d.s);
  const feats = ps.map(d => d.f);
  const grid = el(c, 'div', 'flex'); const W0 = width(grid);
  const n = show.length + 1, cols = W0 > 1050 ? 3 : W0 > 700 ? 2 : 1, w = Math.floor((W0 - 18 * (cols - 1)) / cols), h = w * (S.m === 'S' ? .92 : 1.08);
  const proj = projFor(feats, w, h), path = d3.geoPath(proj);
  const panels = [];
  const mk = (title) => { const d = el(grid, 'div', 'mm'); d.style.flex = `0 0 ${w}px`; el(d, 'h4', null, title); const svg = d3.select(d).append('svg').attr('width', w).attr('height', h); panels.push(svg); return [d, svg]; };
  // winner
  const [dw, sw] = mk('Ganador por puesto');
  const win = d => { let best = null, bv = -1; list.forEach(c => { if (c.n !== BLANK && (d.s[c.n] || 0) > bv) { bv = d.s[c.n]; best = c.n; } }); return best; };
  const wc = d3.rollup(ps, v => v.length, win);
  sw.append('g').selectAll('path').data(ps).join('path').attr('d', d => path(d.f)).attr('fill', d => cmap[win(d)] || GRAY).attr('stroke', '#faf5e5').attr('stroke-width', .5).attr('class', d => 'pz p' + d.p.id.replace(/\W/g, '_'));
  drawZoneOutlines(sw, path, S.a, S.m, true);
  legend(dw, [...wc].sort((a, b) => b[1] - a[1]).map(([k, v]) => [`${k} (${v})`, cmap[k] || GRAY]));
  show.forEach(cd => {
    const [d, svg] = mk(`${cd.n} · ${pctf(cd.pct)} municipal`);
    const mx = d3.max(ps, x => x.s[cd.n] || 0);
    const col = d3.scaleSequential([0, Math.ceil(mx / 5) * 5], d3.interpolateRgb('#f4ecd2', d3.color(cmap[cd.n]).darker(.6)));
    svg.append('g').selectAll('path').data(ps).join('path').attr('d', x => path(x.f)).attr('fill', x => col(x.s[cd.n] || 0)).attr('stroke', '#faf5e5').attr('stroke-width', .5).attr('class', x => 'pz p' + x.p.id.replace(/\W/g, '_'));
    drawZoneOutlines(svg, path, S.a, S.m, false);
    const lw = Math.min(200, w - 20), ls = d3.scaleLinear(col.domain(), [0, lw]);
    const lgd = svg.append('g').attr('transform', `translate(10,${h - 22})`);
    const gr = svg.append('defs').append('linearGradient').attr('id', 'g' + cd.n.replace(/\W/g, '') + S.a);
    d3.range(0, 1.01, .1).forEach(t => gr.append('stop').attr('offset', t).attr('stop-color', col(col.domain()[1] * t)));
    lgd.append('rect').attr('width', lw).attr('height', 8).attr('fill', `url(#${'g' + cd.n.replace(/\W/g, '') + S.a})`);
    lgd.append('g').attr('class', 'axis').attr('transform', 'translate(0,8)').call(d3.axisBottom(ls).ticks(4).tickSize(3).tickFormat(v => v + '%')).call(g => g.select('.domain').remove());
  });
  panels.forEach(svg => svg.selectAll('path.pz')
    .on('mouseenter', (ev, d) => { d3.selectAll('path.p' + d.p.id.replace(/\W/g, '_')).attr('stroke', '#1b1e23').attr('stroke-width', 2).raise(); showTip(ev, tipPuesto(d.p, d.s, list, cmap)); })
    .on('mousemove', moveTip)
    .on('mouseleave', (ev, d) => { d3.selectAll('path.p' + d.p.id.replace(/\W/g, '_')).attr('stroke', '#faf5e5').attr('stroke-width', .5); hideTip(); }));
  const u = D.uniformidad.find(x => x.anio === S.a && x.municipio === MUN[S.m] && x.corp === S.corp);
  if (u) el(c, 'p', 'note', `<b>¿Qué tan uniforme fue el triunfo?</b> ${u.ganador} ganó el ${fmt1(u.pct_puestos_ganados)}% de los puestos. El 80% central de los puestos le dio entre ${fmt1(u.p10_pct_puesto)}% y ${fmt1(u.p90_pct_puesto)}% (coeficiente de variación ${fmt2(u.coef_variacion)}). I de Moran: ${fmt2(u.moran_I)}; cuanto más cerca de 1, más se agrupan sus puestos fuertes y débiles en bastiones. Correlación con el índice socioeconómico: ${fmt2(u.corr_con_ISE)}.`);
}

// ================= ZONAS
function pageZonas(c, rerender) {
  el(c, 'h1', null, '¿Qué zona vota más y cuál participa más?');
  el(c, 'div', 'sub', `${MUNT[S.m]}, ${S.a}`);
  el(c, 'p', 'lead', 'Cada círculo es una zona electoral. A la derecha están las que más participan y arriba las que más votos aportan a la alcaldía. El tamaño indica cuántos inscritos tiene y el color, quién ganó la alcaldía. Las líneas punteadas marcan los promedios.');
  stdControls(c, {corp: false}, rerender);
  const zs = D.zonas.filter(z => z.a === S.a && z.m === S.m && z.z < 90);
  const list = candList(S.a, S.m, 'ALCALDE'), cmap = colorMap(list);
  const box = el(c, 'div', 'chart'); const W = Math.min(width(box), 980), H = 460, m = {t: 20, r: 30, b: 44, l: 64};
  const x = d3.scaleLinear(d3.extent(zs, d => d.part), [m.l, W - m.r]).nice(), y = d3.scaleLinear([0, d3.max(zs, d => d.vA) * 1.08], [H - m.b, m.t]).nice();
  const r = d3.scaleSqrt([0, d3.max(zs, d => d.pot)], [0, S.m === 'S' ? 34 : 22]);
  const svg = d3.select(box).append('svg').attr('width', W).attr('height', H);
  svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickFormat(d => d + '%')).call(g => g.selectAll('.tick line').clone().attr('y2', -(H - m.t - m.b)).attr('stroke', '#ebe3c9'));
  svg.append('g').attr('class', 'axis').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).tickFormat(d => fmt0(d))).call(g => g.selectAll('.tick line').clone().attr('x2', W - m.l - m.r).attr('stroke', '#ebe3c9'));
  svg.append('text').attr('x', W - m.r).attr('y', H - 8).attr('text-anchor', 'end').attr('font-size', 11).attr('font-weight', 600).text('Participación en la alcaldía →');
  svg.append('text').attr('x', m.l - 50).attr('y', m.t - 6).attr('font-size', 11).attr('font-weight', 600).text('↑ Votos a la alcaldía');
  const mp = d3.sum(zs, d => d.vA) / d3.sum(zs, d => d.pot) * 100, mv = d3.mean(zs, d => d.vA);
  svg.append('line').attr('x1', x(mp)).attr('x2', x(mp)).attr('y1', m.t).attr('y2', H - m.b).attr('stroke', '#a9a59a').attr('stroke-dasharray', '4,3');
  svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(mv)).attr('y2', y(mv)).attr('stroke', '#a9a59a').attr('stroke-dasharray', '4,3');
  const g = svg.append('g').selectAll('g').data(zs.sort((a, b) => b.pot - a.pot)).join('g').attr('transform', d => `translate(${x(d.part)},${y(d.vA)})`);
  g.append('circle').attr('r', d => r(d.pot)).attr('fill', d => cmap[d.gA] || GRAY).attr('fill-opacity', .55).attr('stroke', d => d3.color(cmap[d.gA] || GRAY).darker(.6)).attr('stroke-width', 1.2);
  g.append('text').attr('text-anchor', 'middle').attr('dy', '.35em').attr('font-size', S.m === 'S' ? 12 : 9.5).attr('font-weight', 700).attr('paint-order', 'stroke').attr('stroke', '#faf5e5').attr('stroke-width', 3).text(d => 'Z' + d.z);
  g.on('mouseenter', (ev, d) => showTip(ev, tipZona(d))).on('mousemove', moveTip).on('mouseleave', hideTip);
  legend(c, [...new Set(zs.map(d => d.gA))].map(n => [`Ganó ${n}`, cmap[n] || GRAY]));
  // map participation
  el(c, 'h2', null, 'Mapa de la participación y de los inscritos por residente');
  el(c, 'p', 'lead', 'Izquierda: participación por zona. Derecha: inscritos por cada adulto residente según el censo 2018. Rojo significa que la zona tiene más inscritos que habitantes adultos: allí votan personas que viven en otros barrios. Azul significa que sus habitantes votan en otra parte.');
  const fl = el(c, 'div', 'flex'), W2 = Math.floor((width(fl) - 18) / 2), H2 = W2 * (S.m === 'S' ? .92 : 1.08);
  const zf = zonasGeo(S.a, S.m), zmap = new Map(zs.map(d => [d.z, d]));
  const proj = projFor(zf, W2, H2), path = d3.geoPath(proj);
  [['part', 'Participación (%)', d3.scaleSequential(d3.extent(zs, d => d.part), d3.interpolateRgb('#f4ecd2', '#184f95'))],
   ['ixr', 'Inscritos por adulto residente', d3.scaleDiverging([0.3, 1, 2.5], t => d3.interpolateRdBu(1 - t))]].forEach(([k, t, col]) => {
    const d = el(fl, 'div', 'mm'); d.style.flex = `0 0 ${W2}px`; el(d, 'h4', null, t);
    const svg = d3.select(d).append('svg').attr('width', W2).attr('height', H2);
    svg.selectAll('path').data(zf).join('path').attr('d', path).attr('fill', f => { const z = zmap.get(f.properties.z); return z && z[k] != null ? col(Math.max(col.domain()[0], Math.min(col.domain()[col.domain().length - 1], z[k]))) : '#eee'; })
      .attr('stroke', '#faf5e5').attr('stroke-width', 1).on('mouseenter', (ev, f) => { const z = zmap.get(f.properties.z); if (z) showTip(ev, tipZona(z)); }).on('mousemove', moveTip).on('mouseleave', hideTip);
    svg.selectAll('text').data(zf.filter(f => zmap.has(f.properties.z))).join('text').attr('transform', f => `translate(${path.centroid(f)})`).attr('text-anchor', 'middle').attr('font-size', S.m === 'S' ? 11 : 8).attr('font-weight', 700)
      .attr('paint-order', 'stroke').attr('stroke', '#faf5e5').attr('stroke-width', 3).style('pointer-events', 'none').text(f => { const z = zmap.get(f.properties.z); return k === 'part' ? fmt0(z.part) + '%' : fmt1(z.ixr); });
  });
  // heat table years
  el(c, 'h2', null, 'Participación por zona, año tras año');
  if (S.m === 'S') el(c, 'p', 'note', 'En 2023 la Registraduría reorganizó las zonas de Soledad: la 11 sale de las antiguas 1 y 2 (centro) y la 12 casi toda de la antigua 8. Las zonas no son idénticas entre años.');
  const all = D.zonas.filter(z => z.m === S.m), zz = [...new Set(all.map(d => d.z))].sort((a, b) => a - b);
  const hb = el(c, 'div', 'chart'), cw = 64, ch = 20, hm = {l: 70, t: 24};
  const hsvg = d3.select(hb).append('svg').attr('width', hm.l + cw * 6 + 40).attr('height', hm.t + ch * zz.length + 10);
  const colH = d3.scaleSequential([30, 75], d3.interpolateRgb('#f4ecd2', '#184f95'));
  [['part', 'Alcaldía'], ['partC', 'Concejo']].forEach(([k, t], j) => {
    hsvg.append('text').attr('x', hm.l + j * (cw * 3 + 20) + cw * 1.5).attr('y', 10).attr('text-anchor', 'middle').attr('font-size', 11).attr('font-weight', 600).text(t);
    YEARS.forEach((yv, i) => {
      const x0 = hm.l + j * (cw * 3 + 20) + i * cw;
      hsvg.append('text').attr('x', x0 + cw / 2).attr('y', hm.t - 2).attr('text-anchor', 'middle').attr('font-size', 10).attr('fill', '#6b6d70').text(yv);
      zz.forEach((z, r) => {
        const d = all.find(q => q.a === yv && q.z === z); if (!d) return;
        hsvg.append('rect').attr('x', x0 + 1).attr('y', hm.t + r * ch + 1).attr('width', cw - 2).attr('height', ch - 2).attr('rx', 3).attr('fill', colH(d[k])).on('mouseenter', ev => showTip(ev, tipZona(d))).on('mousemove', moveTip).on('mouseleave', hideTip);
        hsvg.append('text').attr('x', x0 + cw / 2).attr('y', hm.t + r * ch + ch / 2).attr('dy', '.35em').attr('text-anchor', 'middle').attr('font-size', 10.5).attr('fill', d[k] > 58 ? '#fff' : '#1b1e23').style('pointer-events', 'none').text(fmt1(d[k]));
      });
    });
  });
  zz.forEach((z, r) => hsvg.append('text').attr('x', hm.l - 8).attr('y', hm.t + r * ch + ch / 2).attr('dy', '.35em').attr('text-anchor', 'end').attr('font-size', 11).text(z >= 90 ? `Zona ${z}*` : `Zona ${z}`));
  el(c, 'p', 'note', '* Zonas 90 (puestos censo), 98 (cárceles) y 99 (rural).');
  el(c, 'h2', null, `Ficha por zona, ${S.a}`);
  sortableTable(c, [{k: 'z', t: 'Zona', n: 1}, {k: 'pot', t: 'Inscritos', n: 1, f: fmt0}, {k: 'vA', t: 'Votos alcaldía', n: 1, f: fmt0}, {k: 'peso', t: '% del total', n: 1, f: fmt1}, {k: 'part', t: '% particip.', n: 1, f: fmt1},
    {k: 'gA', t: 'Ganó alcaldía'}, {k: 'pgA', t: '%', n: 1, f: fmt1}, {k: 'mgA', t: 'Margen', n: 1, f: fmt1}, {k: 'gG', t: 'Ganó gobernación'}, {k: 'pC', t: '1º concejo'}, {k: 'nep', t: 'NEP', n: 1, f: fmt1},
    {k: 'nmG', t: '% no marcados gob.', n: 1, f: fmt1}, {k: 'estr', t: 'Estrato', n: 1, f: fmt2}, {k: 'sup', t: '% educ. sup.', n: 1, f: fmt1}, {k: 'p60', t: '% 60+', n: 1, f: fmt1}, {k: 'ixr', t: 'Inscr./residente', n: 1, f: fmt2}],
    D.zonas.filter(z => z.a === S.a && z.m === S.m));
}
function tipZona(z) {
  return `<b>Zona ${z.z}</b> · ${z.a}<br>${fmt0(z.pot)} inscritos · ${fmt0(z.vA)} votos a la alcaldía (${fmt1(z.peso)}% del municipio)<br>Participación: <b>${pctf(z.part)}</b> (concejo ${pctf(z.partC)})<br>Alcaldía: <b>${z.gA}</b> ${pctf(z.pgA)}, margen ${fmt1(z.mgA)} pp<br>Gobernación: ${z.gG} ${pctf(z.pgG)}<br>Concejo: ${z.pC || '–'} ${pctf(z.ppC)} · NEP ${fmt1(z.nep)}<br><span class="muted">Estrato ${fmt2(z.estr)} · educ. sup. ${pctf(z.sup)} · 60+ ${pctf(z.p60)} · no marcados gob. ${pctf(z.nmG)} · inscritos/residente ${fmt2(z.ixr)}</span>`;
}

// ================= POTENCIAL
function pagePotencial(c, rerender) {
  el(c, 'h1', null, '¿Dónde hay votos por movilizar?');
  el(c, 'div', 'sub', `${CORPT[S.corp]} de ${MUNT[S.m]}, ${S.a}`);
  el(c, 'p', 'lead', 'Un puesto tiene potencial para un candidato cuando allí le fue bien, pero mucha gente no votó. El potencial se calcula como los abstencionistas del puesto multiplicados por el porcentaje del candidato. Los puestos arriba a la izquierda (alto apoyo, baja participación) son los primeros a los que conviene ir.');
  const ctl = stdControls(c, {}, rerender);
  const list = candList(S.a, S.m, S.corp).filter(d => d.n !== BLANK), cmap = colorMap(candList(S.a, S.m, S.corp));
  if (!S.cP || !list.find(d => d.n === S.cP)) S.cP = list[0].n;
  sel(ctl, 'Candidato', list.map(d => [d.n, d.n]), S.cP, v => { S.cP = v; rerender(); });
  const cn = S.cP, col = cmap[cn];
  const rows = puestos(S.a, S.m).filter(p => !p.esp).map(p => { const s = shares(p, S.corp); if (!s) return null; const ab = p.pot - s._tot; return {p, s, pc: s[cn] || 0, part: 100 * s._tot / p.pot, ab, pv: Math.max(0, ab) * (s[cn] || 0) / 100}; }).filter(Boolean);
  const box = el(c, 'div', 'chart'); const W = Math.min(width(box), 980), H = 470, m = {t: 24, r: 24, b: 44, l: 54};
  const x = d3.scaleLinear(d3.extent(rows, d => d.part), [m.l, W - m.r]).nice(), y = d3.scaleLinear([0, d3.max(rows, d => d.pc) * 1.05], [H - m.b, m.t]).nice();
  const r = d3.scaleSqrt([0, d3.max(rows, d => d.pv)], [1.5, 22]);
  const svg = d3.select(box).append('svg').attr('width', W).attr('height', H);
  svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x).tickFormat(d => d + '%')).call(g => g.selectAll('.tick line').clone().attr('y2', -(H - m.t - m.b)).attr('stroke', '#ebe3c9'));
  svg.append('g').attr('class', 'axis').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).tickFormat(d => d + '%')).call(g => g.selectAll('.tick line').clone().attr('x2', W - m.l - m.r).attr('stroke', '#ebe3c9'));
  const mx = d3.sum(rows, d => d.s._tot) / d3.sum(rows, d => d.p.pot) * 100, my = (candList(S.a, S.m, S.corp).find(d => d.n === cn) || {}).pct;
  svg.append('rect').attr('x', m.l).attr('y', m.t).attr('width', x(mx) - m.l).attr('height', y(my) - m.t).attr('fill', col).attr('fill-opacity', .07);
  svg.append('text').attr('x', m.l + 8).attr('y', m.t + 16).attr('font-size', 12).attr('font-weight', 700).attr('fill', d3.color(col).darker(.8)).text('Alto apoyo, baja participación: potencial');
  svg.append('line').attr('x1', x(mx)).attr('x2', x(mx)).attr('y1', m.t).attr('y2', H - m.b).attr('stroke', '#a9a59a').attr('stroke-dasharray', '4,3');
  svg.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y(my)).attr('y2', y(my)).attr('stroke', '#a9a59a').attr('stroke-dasharray', '4,3');
  svg.append('text').attr('x', W - m.r).attr('y', H - 8).attr('text-anchor', 'end').attr('font-size', 11).attr('font-weight', 600).text('Participación del puesto →');
  svg.append('text').attr('x', m.l - 40).attr('y', m.t - 8).attr('font-size', 11).attr('font-weight', 600).text(`↑ % de ${cn}`);
  svg.append('g').selectAll('circle').data(rows.sort((a, b) => b.pv - a.pv)).join('circle').attr('cx', d => x(d.part)).attr('cy', d => y(d.pc)).attr('r', d => r(d.pv)).attr('fill', col).attr('fill-opacity', .5).attr('stroke', d3.color(col).darker(.5))
    .on('mouseenter', (ev, d) => showTip(ev, `<b>${d.p.n}</b> · zona ${d.p.z}<br>${cn}: <b>${pctf(d.pc)}</b> · participación ${pctf(d.part)}<br>Abstencionistas: ${fmt0(d.ab)}<br>Votos potenciales: <b>${fmt0(d.pv)}</b>`)).on('mousemove', moveTip).on('mouseleave', hideTip);
  const top = rows.slice().sort((a, b) => b.pv - a.pv);
  svg.append('g').selectAll('text').data(top.slice(0, 5)).join('text').attr('x', d => x(d.part) + r(d.pv) + 3).attr('y', d => y(d.pc)).attr('dy', '.35em').attr('font-size', 10).attr('paint-order', 'stroke').attr('stroke', '#faf5e5').attr('stroke-width', 3).text(d => d.p.n.slice(0, 26));
  el(c, 'p', 'note', `Total de votos potenciales de ${cn} en ${MUNT[S.m]}: <b>${fmt0(d3.sum(rows, d => d.pv))}</b>, si los abstencionistas de cada puesto votaran en la misma proporción que quienes sí votaron. El tamaño del círculo es proporcional a ese número.`);
  const fl = el(c, 'div', 'flex');
  const d1 = el(fl, 'div', 'mm'); el(d1, 'h4', null, 'Votos potenciales por área de puesto');
  const W2 = Math.min(560, width(fl) / 2 - 10), H2 = W2 * (S.m === 'S' ? .92 : 1.08);
  const geo = rows.filter(d => geoP.has(d.p.id)), proj = projFor(geo.map(d => geoP.get(d.p.id)), W2, H2), path = d3.geoPath(proj);
  const cs = d3.scaleSequential([0, d3.quantile(geo.map(d => d.pv).sort(d3.ascending), .95)], d3.interpolateRgb('#f4ecd2', d3.color(col).darker(.7))).clamp(true);
  const s2 = d3.select(d1).append('svg').attr('width', W2).attr('height', H2);
  s2.selectAll('path').data(geo).join('path').attr('d', d => path(geoP.get(d.p.id))).attr('fill', d => cs(d.pv)).attr('stroke', '#faf5e5').attr('stroke-width', .5)
    .on('mouseenter', (ev, d) => showTip(ev, `<b>${d.p.n}</b> · zona ${d.p.z}<br>Votos potenciales: <b>${fmt0(d.pv)}</b><br>${cn}: ${pctf(d.pc)} · participación ${pctf(d.part)}`)).on('mousemove', moveTip).on('mouseleave', hideTip);
  drawZoneOutlines(s2, path, S.a, S.m, true);
  const d2 = el(fl, 'div', 'mm'); el(d2, 'h4', null, 'Los 15 puestos con más votos potenciales');
  sortableTable(d2, [{k: 'n', t: 'Puesto'}, {k: 'z', t: 'Zona', n: 1}, {k: 'pc', t: '% cand.', n: 1, f: fmt1}, {k: 'part', t: '% particip.', n: 1, f: fmt1}, {k: 'ab', t: 'Abstención', n: 1, f: fmt0}, {k: 'pv', t: 'Potencial', n: 1, f: fmt0}],
    top.slice(0, 15).map(d => ({n: d.p.n.slice(0, 32), z: d.p.z, pc: d.pc, part: d.part, ab: d.ab, pv: d.pv})));
}

// ================= VOTANTE
const PVARS = [['ISE', 'Índice socioeconómico (z)', 2], ['pct_estrato_1', '% viviendas estrato 1', 1], ['pct_superior', '% con educación superior', 1], ['pct_internet', '% viviendas con internet', 1], ['pct_0_19', '% población 0–19 años', 1],
  ['pct_60_mas', '% población 60+ años', 1], ['pct_elect_18_25', '% del electorado de 18–25 años', 1], ['pct_elect_mujeres', '% mujeres en el censo electoral', 1], ['densidad_hab_km2', 'Densidad (hab/km²)', 0], ['pct_uso_mixto', '% uso mixto (negocio en casa)', 1], ['particip_ALCALDE', '% participación del puesto', 1]];
function pageVotante(c, rerender) {
  el(c, 'h1', null, '¿Quién vota por quién?');
  el(c, 'div', 'sub', `Perfil del votante de cada candidato · ${CORPT[S.corp]} de ${MUNT[S.m]}, ${S.a}`);
  el(c, 'p', 'lead', 'Cada fila es una característica del barrio según el censo 2018. Cada punto es un candidato, ubicado en el promedio de esa característica en los puestos donde votaron por él (ponderado por sus votos). La línea negra marca el promedio del electorado. Lo que importa es la distancia entre los puntos y la línea.');
  stdControls(c, {}, rerender);
  const pr = D.perfil.filter(d => d.anio === S.a && d.municipio === MUN[S.m] && d.corp === S.corp);
  const avg = pr.find(d => d.candidato === 'PROMEDIO ELECTORADO'), cs = pr.filter(d => d.candidato !== 'PROMEDIO ELECTORADO');
  const cmap = colorMap(candList(S.a, S.m, S.corp));
  legend(c, cs.map(d => [`${d.candidato} (${fmt1(d.pct_municipal)}%)`, cmap[d.candidato] || GRAY]).concat([['Promedio del electorado', '#1b1e23']]));
  const box = el(c, 'div', 'chart'); const W = Math.min(width(box), 1000), rh = 46, m = {l: 250, r: 30, t: 10};
  const vars = PVARS.filter(([k]) => avg && avg[k] != null);
  const svg = d3.select(box).append('svg').attr('width', W).attr('height', m.t + vars.length * rh + 10);
  vars.forEach(([k, t, dg], i) => {
    const vals = cs.map(d => d[k]).concat([avg[k]]).filter(v => v != null);
    let [lo, hi] = d3.extent(vals); const pad = (hi - lo) * .25 || 1; lo -= pad; hi += pad;
    const x = d3.scaleLinear([lo, hi], [m.l, W - m.r]); const y0 = m.t + i * rh + rh / 2;
    const g = svg.append('g');
    g.append('text').attr('x', m.l - 14).attr('y', y0).attr('dy', '.35em').attr('text-anchor', 'end').attr('font-size', 12.5).text(t);
    g.append('line').attr('x1', m.l).attr('x2', W - m.r).attr('y1', y0).attr('y2', y0).attr('stroke', '#e2d9bd');
    g.append('line').attr('x1', x(avg[k])).attr('x2', x(avg[k])).attr('y1', y0 - 13).attr('y2', y0 + 13).attr('stroke', '#1b1e23').attr('stroke-width', 2);
    g.append('text').attr('x', x(avg[k])).attr('y', y0 + 22).attr('text-anchor', 'middle').attr('font-size', 9.5).attr('fill', '#6b6d70').text(dg === 0 ? fmt0(avg[k]) : dg === 2 ? fmt2(avg[k]) : fmt1(avg[k]));
    const ds = cs.filter(d => d[k] != null).sort((a, b) => a.pct_municipal - b.pct_municipal);
    g.selectAll('circle').data(ds).join('circle').attr('cx', d => x(d[k])).attr('cy', y0).attr('r', d => 4 + Math.sqrt(d.pct_municipal) * 1.1).attr('fill', d => cmap[d.candidato] || GRAY).attr('fill-opacity', .85).attr('stroke', '#faf5e5')
      .on('mouseenter', (ev, d) => showTip(ev, `<b>${d.candidato}</b><br>${t}: <b>${dg === 0 ? fmt0(d[k]) : dg === 2 ? fmt2(d[k]) : fmt1(d[k])}</b><br>Promedio del electorado: ${dg === 0 ? fmt0(avg[k]) : dg === 2 ? fmt2(avg[k]) : fmt1(avg[k])}`)).on('mousemove', moveTip).on('mouseleave', hideTip);
  });
  // regression table
  el(c, 'h2', null, 'Lo que explica el voto: regresión por puesto');
  el(c, 'p', 'lead', 'Cuántos puntos porcentuales gana o pierde cada candidato en un puesto cuando la variable sube una desviación estándar, manteniendo las demás constantes (mínimos cuadrados ponderados por inscritos). En negrita, los efectos con p < 0,05.');
  const b = (v, p) => v == null ? '–' : (p < .05 ? `<b>${v > 0 ? '+' : ''}${fmt1(v)}</b>` : `${v > 0 ? '+' : ''}${fmt1(v)}`);
  sortableTable(c, [{k: 'candidato', t: 'Candidato'}, {k: 'pct_municipal', t: '% municipal', n: 1, f: fmt1}, {k: 'b_ISE', t: 'Nivel socioeconómico', n: 1, f: (v, d) => b(v, d.p_ISE)}, {k: 'b_pct_60_mas', t: '% 60+', n: 1, f: (v, d) => b(v, d.p_pct_60_mas)}, {k: 'b_log_dens', t: 'Densidad (log)', n: 1, f: (v, d) => b(v, d.p_log_dens)}, {k: 'R2', t: 'R²', n: 1, f: fmt2}], cs);
  // scatter
  el(c, 'h2', null, 'Cada puesto, según su nivel socioeconómico');
  const sb = el(c, 'div', 'controls'); const names = cs.map(d => d.candidato);
  if (!S.cV || !names.includes(S.cV)) S.cV = names[0];
  sel(sb, 'Candidato', names.map(n => [n, n]), S.cV, v => { S.cV = v; rerender(); });
  const rows = puestos(S.a, S.m).filter(p => p.ise != null).map(p => ({p, s: shares(p, S.corp)})).filter(d => d.s && d.s[S.cV] != null);
  const bx = el(c, 'div', 'chart'), W2 = Math.min(width(bx), 900), H2 = 400, mm = {l: 50, r: 20, t: 16, b: 40};
  const x = d3.scaleLinear(d3.extent(rows, d => d.p.ise), [mm.l, W2 - mm.r]).nice(), y = d3.scaleLinear([0, d3.max(rows, d => d.s[S.cV]) * 1.05], [H2 - mm.b, mm.t]).nice();
  const s2 = d3.select(bx).append('svg').attr('width', W2).attr('height', H2), col = cmap[S.cV] || GRAY;
  s2.append('g').attr('class', 'axis').attr('transform', `translate(0,${H2 - mm.b})`).call(d3.axisBottom(x)).call(g => g.selectAll('.tick line').clone().attr('y2', -(H2 - mm.t - mm.b)).attr('stroke', '#ebe3c9'));
  s2.append('g').attr('class', 'axis').attr('transform', `translate(${mm.l},0)`).call(d3.axisLeft(y).tickFormat(d => d + '%')).call(g => g.selectAll('.tick line').clone().attr('x2', W2 - mm.l - mm.r).attr('stroke', '#ebe3c9'));
  s2.append('text').attr('x', W2 - mm.r).attr('y', H2 - 6).attr('text-anchor', 'end').attr('font-size', 11).attr('font-weight', 600).text('Índice socioeconómico del área del puesto →');
  const w = rows.map(d => d.p.pot), xs = rows.map(d => d.p.ise), ys = rows.map(d => d.s[S.cV]), sw = d3.sum(w);
  const mxx = d3.sum(xs.map((v, i) => v * w[i])) / sw, myy = d3.sum(ys.map((v, i) => v * w[i])) / sw;
  const bb = d3.sum(xs.map((v, i) => w[i] * (v - mxx) * (ys[i] - myy))) / d3.sum(xs.map((v, i) => w[i] * (v - mxx) ** 2));
  s2.append('line').attr('x1', x(x.domain()[0])).attr('x2', x(x.domain()[1])).attr('y1', y(myy + bb * (x.domain()[0] - mxx))).attr('y2', y(myy + bb * (x.domain()[1] - mxx))).attr('stroke', d3.color(col).darker(.6)).attr('stroke-width', 2.5);
  s2.append('g').selectAll('circle').data(rows).join('circle').attr('cx', d => x(d.p.ise)).attr('cy', d => y(d.s[S.cV])).attr('r', d => Math.sqrt(d.p.pot) / 12 + 1.5).attr('fill', col).attr('fill-opacity', .5).attr('stroke', '#faf5e5')
    .on('mouseenter', (ev, d) => showTip(ev, tipPuesto(d.p, d.s, candList(S.a, S.m, S.corp), cmap))).on('mousemove', moveTip).on('mouseleave', hideTip);
  el(c, 'p', 'note', `Pendiente: ${bb > 0 ? '+' : ''}${fmt1(bb)} puntos de ${S.cV} por cada unidad del índice. Ojo: es inferencia ecológica; describe territorios, no personas.`);
}

// ================= TERRITORIOS
const CLCOL = {B: {1: '#eb6834', 2: '#eda100', 3: '#1baf7a', 4: '#2a78d6'}, S: {1: '#eb6834', 2: '#eda100', 3: '#2a78d6'}};
function pageTerritorios(c, rerender) {
  el(c, 'h1', null, S.m === 'S' ? 'Tres Soledades' : 'Cuatro Barranquillas');
  el(c, 'div', 'sub', `Clusters sociodemográficos de las áreas de puesto · ${MUNT[S.m]}, ${S.a}`);
  el(c, 'p', 'lead', 'Agrupamos los puestos según quién vive a su alrededor (k-means sobre nivel socioeconómico, densidad, edades, % de mujeres, uso mixto y estrato 1). Cada tipo de territorio vota de una manera reconocible.');
  stdControls(c, {corp: false}, rerender);
  const CL = D.meta.clusters[S.m], cc = CLCOL[S.m];
  legend(c, Object.entries(CL).map(([k, t]) => [t, cc[k]]));
  const fl = el(c, 'div', 'flex'); const W2 = Math.min(600, width(fl) * .48), H2 = W2 * (S.m === 'S' ? .92 : 1.08);
  const ps = puestos(S.a, S.m).filter(p => geoP.has(p.id) && p.cl), proj = projFor(ps.map(p => geoP.get(p.id)), W2, H2), path = d3.geoPath(proj);
  const d1 = el(fl, 'div', 'mm'); d1.style.flex = `0 0 ${W2}px`; el(d1, 'h4', null, 'Mapa de los clusters');
  const s1 = d3.select(d1).append('svg').attr('width', W2).attr('height', H2);
  s1.selectAll('path').data(ps).join('path').attr('d', p => path(geoP.get(p.id))).attr('fill', p => cc[p.cl]).attr('fill-opacity', .8).attr('stroke', '#faf5e5').attr('stroke-width', .5)
    .on('mouseenter', (ev, p) => showTip(ev, `<b>${p.n}</b> · zona ${p.z}<br>${CL[p.cl]}<br>ISE ${fmt2(p.ise)} · estrato ${fmt2(p.estr)} · educ. sup. ${pctf(p.sup)}<br>0–19: ${pctf(p.p019)} · 60+: ${pctf(p.p60)} · densidad ${fmt0(p.dens)} hab/km²<br>Participación: ${pctf(p.part)}`)).on('mousemove', moveTip).on('mouseleave', hideTip);
  drawZoneOutlines(s1, path, S.a, S.m, true);
  const d2 = el(fl, 'div', 'mm'); el(d2, 'h4', null, 'Perfil de cada cluster');
  const prof = Object.keys(CL).map(k => { const q = ps.filter(p => p.cl === +k); const w = q.map(p => p.pot), wm = f => d3.sum(q.map((p, i) => (p[f] || 0) * w[i])) / d3.sum(w);
    return {cl: CL[k], n: q.length, pot: d3.sum(w), part: wm('part'), ise: wm('ise'), estr: wm('estr'), sup: wm('sup'), p019: wm('p019'), p60: wm('p60'), dens: wm('dens')}; });
  sortableTable(d2, [{k: 'cl', t: 'Cluster'}, {k: 'n', t: 'Puestos', n: 1}, {k: 'pot', t: 'Inscritos', n: 1, f: fmt0}, {k: 'part', t: '% particip.', n: 1, f: fmt1}, {k: 'ise', t: 'ISE', n: 1, f: fmt2}, {k: 'estr', t: 'Estrato', n: 1, f: fmt2}, {k: 'sup', t: '% educ. sup.', n: 1, f: fmt1}, {k: 'p019', t: '% 0–19', n: 1, f: fmt1}, {k: 'p60', t: '% 60+', n: 1, f: fmt1}, {k: 'dens', t: 'Densidad', n: 1, f: fmt0}], prof);
  el(c, 'h2', null, '¿Cómo vota cada tipo de territorio?');
  const recs = D.clusters.filter(d => d.anio === S.a && d.municipio === MUN[S.m]);
  ['ALC', 'GOB'].forEach(cp => {
    const corp = cp === 'ALC' ? 'ALCALDE' : 'GOBERNADOR', cmap = colorMap(candList(S.a, S.m, corp));
    const keys = [...new Set(recs.flatMap(r => Object.keys(r).filter(k => k.startsWith(cp + '·') && !k.includes('no marcados'))))].map(k => k.split('·')[1]).sort((a, b) => (a === BLANK) - (b === BLANK));
    el(c, 'h3', null, cp === 'ALC' ? 'Alcaldía' : 'Gobernación');
    legend(c, keys.map(k => [k, cmap[k] || GRAY]));
    const bx = el(c, 'div', 'chart'), W = Math.min(width(bx), 980), H = 260, m = {l: 40, r: 10, t: 10, b: 40};
    const x0 = d3.scaleBand(recs.map(r => r.cluster), [m.l, W - m.r]).paddingInner(.22), x1 = d3.scaleBand(keys, [0, x0.bandwidth()]).padding(.08);
    const y = d3.scaleLinear([0, d3.max(recs, r => d3.max(keys, k => r[cp + '·' + k] || 0)) * 1.1], [H - m.b, m.t]).nice();
    const svg = d3.select(bx).append('svg').attr('width', W).attr('height', H);
    svg.append('g').attr('class', 'axis').attr('transform', `translate(${m.l},0)`).call(d3.axisLeft(y).ticks(5).tickFormat(d => d + '%')).call(g => g.selectAll('.tick line').clone().attr('x2', W - m.l - m.r).attr('stroke', '#ebe3c9')).call(g => g.select('.domain').remove());
    svg.append('g').attr('class', 'axis').attr('transform', `translate(0,${H - m.b})`).call(d3.axisBottom(x0).tickSize(0).tickFormat(t => t.split(' (')[0])).call(g => g.select('.domain').remove()).selectAll('text').attr('font-size', 11.5).attr('dy', '1.2em');
    const gg = svg.append('g').selectAll('g').data(recs).join('g').attr('transform', r => `translate(${x0(r.cluster)},0)`);
    gg.selectAll('rect').data(r => keys.map(k => ({k, v: r[cp + '·' + k] || 0, r}))).join('rect').attr('x', d => x1(d.k)).attr('width', x1.bandwidth()).attr('y', d => y(d.v)).attr('height', d => y(0) - y(d.v)).attr('rx', 3).attr('fill', d => cmap[d.k] || GRAY)
      .on('mouseenter', (ev, d) => showTip(ev, `<b>${d.k}</b><br>${d.r.cluster}<br>${pctf(d.v)} de los votos válidos`)).on('mousemove', moveTip).on('mouseleave', hideTip);
    gg.selectAll('text.v').data(r => keys.map(k => ({k, v: r[cp + '·' + k] || 0}))).join('text').attr('x', d => x1(d.k) + x1.bandwidth() / 2).attr('y', d => y(d.v) - 4).attr('text-anchor', 'middle').attr('font-size', 9.5).attr('fill', '#52514e').text(d => d.v >= 3 ? fmt0(d.v) : '');
  });
}

// ================= CENSO
const CVARS = [['estr', 'Estrato promedio', 2], ['sup', '% con educación superior', 1], ['inet', '% viviendas con internet', 1], ['e1', '% viviendas estrato 1', 1], ['p019', '% población 0–19', 1], ['p60', '% población 60+', 1], ['dens', 'Densidad (hab/km²)', 0], ['mix', '% uso mixto (negocio en casa)', 1], ['pm', '% mujeres', 1], ['ise', 'Índice socioeconómico (z)', 2]];
function pageCenso(c, rerender) {
  el(c, 'h1', null, 'El territorio por dentro');
  el(c, 'div', 'sub', `Censo Nacional de Población y Vivienda 2018 · ${MUNT[S.m]}, por área de puesto`);
  el(c, 'p', 'lead', 'Las variables del censo, agregadas desde las manzanas hasta el área de influencia de cada puesto de 2023. Escoja una variable para verla en el mapa. A la derecha, los puestos ordenados de menor a mayor: así se ve qué tan desigual es el municipio.');
  const ctl = el(c, 'div', 'controls');
  seg(ctl, 'Municipio', [['S', 'Soledad'], ['B', 'Barranquilla']], S.m, v => { S.m = v; rerender(); });
  if (!S.cv) S.cv = 'sup';
  sel(ctl, 'Variable', CVARS.map(([k, t]) => [k, t]), S.cv, v => { S.cv = v; rerender(); });
  const [k, t, dg] = CVARS.find(d => d[0] === S.cv), fm = dg === 0 ? fmt0 : dg === 2 ? fmt2 : fmt1;
  const ps = puestos(2023, S.m).filter(p => geoP.has(p.id) && p[k] != null);
  const fl = el(c, 'div', 'flex'); const W2 = Math.min(620, width(fl) * .55), H2 = W2 * (S.m === 'S' ? .92 : 1.08);
  const proj = projFor(ps.map(p => geoP.get(p.id)), W2, H2), path = d3.geoPath(proj);
  const ext = [d3.quantile(ps.map(p => p[k]).sort(d3.ascending), .03), d3.quantile(ps.map(p => p[k]).sort(d3.ascending), .97)];
  const col = d3.scaleSequential(ext, d3.interpolateRgb('#f4ecd2', '#0d366b')).clamp(true);
  const d1 = el(fl, 'div', 'mm'); d1.style.flex = `0 0 ${W2}px`; el(d1, 'h4', null, t);
  const s1 = d3.select(d1).append('svg').attr('width', W2).attr('height', H2);
  s1.selectAll('path').data(ps).join('path').attr('d', p => path(geoP.get(p.id))).attr('fill', p => col(p[k])).attr('stroke', '#faf5e5').attr('stroke-width', .5).attr('class', p => 'q' + p.id.replace(/\W/g, '_'))
    .on('mouseenter', (ev, p) => { d3.selectAll('.q' + p.id.replace(/\W/g, '_')).attr('stroke', '#1b1e23').attr('stroke-width', 2); showTip(ev, `<b>${p.n}</b> · zona ${p.z}<br>${t}: <b>${fm(p[k])}</b><br><span class="muted">Población del área: ${fmt0(p.pob)}</span>`); })
    .on('mousemove', moveTip).on('mouseleave', (ev, p) => { d3.selectAll('.q' + p.id.replace(/\W/g, '_')).attr('stroke', '#faf5e5').attr('stroke-width', .5); hideTip(); });
  drawZoneOutlines(s1, path, 2023, S.m, true);
  const d2 = el(fl, 'div', 'mm'); el(d2, 'h4', null, 'Puestos ordenados');
  const srt = ps.slice().sort((a, b) => a[k] - b[k]), W3 = Math.max(260, width(d2)), H3 = H2;
  const x = d3.scaleLinear(d3.extent(srt, p => p[k]), [40, W3 - 10]).nice(), y = d3.scaleBand(srt.map(p => p.id), [10, H3 - 30]);
  const s2 = d3.select(d2).append('svg').attr('width', W3).attr('height', H3);
  s2.append('g').attr('class', 'axis').attr('transform', `translate(0,${H3 - 30})`).call(d3.axisBottom(x).ticks(5));
  s2.selectAll('rect').data(srt).join('rect').attr('x', x(x.domain()[0])).attr('y', p => y(p.id)).attr('height', Math.max(1, y.bandwidth() - .5)).attr('width', p => x(p[k]) - x(x.domain()[0])).attr('fill', p => col(p[k])).attr('class', p => 'q' + p.id.replace(/\W/g, '_'))
    .on('mouseenter', (ev, p) => { d3.selectAll('.q' + p.id.replace(/\W/g, '_')).attr('stroke', '#1b1e23').attr('stroke-width', 2); showTip(ev, `<b>${p.n}</b> · zona ${p.z}<br>${t}: <b>${fm(p[k])}</b>`); })
    .on('mousemove', moveTip).on('mouseleave', (ev, p) => { d3.selectAll('.q' + p.id.replace(/\W/g, '_')).attr('stroke', null); hideTip(); });
  el(c, 'h2', null, 'Resumen por municipio y localidad');
  const soc = D.socio, cols = Object.keys(soc[0]).filter(k => k !== 'grupo');
  sortableTable(c, [{k: 'grupo', t: 'Territorio'}].concat(cols.map(k => ({k, t: k, n: 1, f: v => Math.abs(v) >= 1000 ? fmt0(v) : fmt1(v)}))), soc);
}

// ================= CONTINUIDAD
function pageContinuidad(c, rerender) {
  el(c, 'h1', null, 'Los mismos territorios, elección tras elección');
  el(c, 'div', 'sub', `Correlación entre el mapa de un candidato y el de otro · ${MUNT[S.m]}`);
  el(c, 'p', 'lead', 'Llevamos el porcentaje de cada candidato a cada manzana (por su puesto) y comparamos los mapas de unos con otros, ponderando por población. Rojo significa que los dos candidatos son fuertes en los mismos barrios; azul, que donde a uno le va bien al otro le va mal. Así se pueden comparar elecciones distintas aunque cambien los puestos y la numeración de las zonas.');
  const ctl = el(c, 'div', 'controls'); seg(ctl, 'Municipio', [['S', 'Soledad'], ['B', 'Barranquilla']], S.m, v => { S.m = v; rerender(); });
  const M = D.continuidad[S.m], L = M.labels, n = L.length;
  const box = el(c, 'div', 'chart'); const W = Math.min(width(box), 900), ml = 200, cs = (W - ml - 10) / n;
  const svg = d3.select(box).append('svg').attr('width', W).attr('height', ml + cs * n + 10);
  const col = d3.scaleDiverging([-1, 0, 1], t => d3.interpolateRdBu(1 - t));
  const g = svg.append('g').attr('transform', `translate(${ml},${ml})`);
  const cells = [];
  L.forEach((a, i) => L.forEach((b, j) => cells.push({i, j, v: M.m[i][j]})));
  g.selectAll('rect').data(cells).join('rect').attr('x', d => d.j * cs + 1).attr('y', d => d.i * cs + 1).attr('width', cs - 2).attr('height', cs - 2).attr('rx', 3).attr('fill', d => col(d.v))
    .on('mouseenter', function (ev, d) { g.selectAll('rect').attr('opacity', q => q.i === d.i || q.j === d.j ? 1 : .35); showTip(ev, `<b>${L[d.i]}</b><br>vs <b>${L[d.j]}</b><br>r = <b>${fmt2(d.v)}</b>`); })
    .on('mousemove', moveTip).on('mouseleave', () => { g.selectAll('rect').attr('opacity', 1); hideTip(); });
  g.selectAll('text.v').data(cells).join('text').attr('x', d => d.j * cs + cs / 2).attr('y', d => d.i * cs + cs / 2).attr('dy', '.35em').attr('text-anchor', 'middle').attr('font-size', Math.min(11, cs / 3.6)).attr('fill', d => Math.abs(d.v) > .55 ? '#fff' : '#1b1e23').style('pointer-events', 'none').text(d => fmt2(d.v).replace('0,', ',').replace('-,', '−,'));
  L.forEach((l, i) => {
    svg.append('text').attr('x', ml - 8).attr('y', ml + i * cs + cs / 2).attr('dy', '.35em').attr('text-anchor', 'end').attr('font-size', 11.5).text(l);
    svg.append('text').attr('transform', `translate(${ml + i * cs + cs / 2},${ml - 8}) rotate(-50)`).attr('font-size', 11.5).text(l);
  });
  el(c, 'p', 'note', S.m === 'S' ? '<b>Cómo leerlo en Soledad:</b> el bloque rojo de Ucrós 2015, Ucrós 2019 y Elvira Gutiérrez 2023 (0,85 a 0,91) es un mismo electorado territorial que cambió de candidato. Es el espejo de Joao Herrera 2015 y 2023 y de Torres 2019 (−0,6 a −0,87). En gobernación, Noguera 2019 y Verano 2023 ganaron en ese territorio de Ucrós, mientras Nicolás Petro 2019 y Varela 2023 rinden donde rindió Barraza.' : '<b>Cómo leerlo en Barranquilla:</b> Bohórquez 2019, Nicolás Petro 2019, Bohórquez 2023 y Varela 2023 comparten el mismo territorio (0,5 a 0,72), y Pumarejo, Noguera, Char 2023 y Verano 2023 forman el bloque opuesto.');
}

// ================= CONCEJO
function pageConcejo(c, rerender) {
  el(c, 'h1', null, 'Partidos, barrios y clanes');
  el(c, 'div', 'sub', `Concejo de ${MUNT[S.m]}, ${S.a}`);
  el(c, 'p', 'lead', 'Primero, el porcentaje de cada partido en cada zona. Luego, cada candidato como un punto, según qué tan concentrados están sus votos en una sola zona: los de la derecha tienen voto de barrio y los de la izquierda, voto disperso.');
  stdControls(c, {corp: false}, rerender);
  const pm = D.concejoPartidosMpio.filter(d => d.a === S.a && d.m === S.m && d.pa !== BLANK).sort((a, b) => b.v - a.v);
  const top = pm.slice(0, 8).map(d => d.pa);
  const PC = {}; top.forEach((p, i) => PC[p] = EXTRA.concat(['#2a78d6', '#eb6834'])[[6, 7, 5, 0, 1, 2, 3, 4][i]]);
  const pz = D.concejoPartidosZona.filter(d => d.a === S.a && d.m === S.m);
  const zz = [...new Set(pz.map(d => d.z))].sort((a, b) => a - b);
  const box = el(c, 'div', 'chart'); const W = Math.min(width(box), 1000), ml = 60, mt = 110, cw = (W - ml - 10) / top.length, ch = S.m === 'S' ? 24 : 15;
  const svg = d3.select(box).append('svg').attr('width', W).attr('height', mt + ch * zz.length + 10);
  const mx = d3.max(pz.filter(d => top.includes(d.pa)), d => d.pct);
  const col = d3.scaleSequential([0, mx], d3.interpolateRgb('#f4ecd2', '#184f95'));
  top.forEach((p, j) => { svg.append('text').attr('transform', `translate(${ml + j * cw + cw / 2},${mt - 8}) rotate(-35)`).attr('font-size', 11.5).text(`${p} (${fmt1(pm[j].pct)}%)`); });
  zz.forEach((z, i) => {
    svg.append('text').attr('x', ml - 8).attr('y', mt + i * ch + ch / 2).attr('dy', '.35em').attr('text-anchor', 'end').attr('font-size', 11).text('Z' + z);
    const row = pz.filter(d => d.z === z), best = d3.greatest(row.filter(d => d.pa !== BLANK), d => d.pct);
    top.forEach((p, j) => {
      const d = row.find(q => q.pa === p); const v = d ? d.pct : 0;
      svg.append('rect').attr('x', ml + j * cw + 1).attr('y', mt + i * ch + 1).attr('width', cw - 2).attr('height', ch - 2).attr('rx', 2).attr('fill', col(v)).attr('stroke', best && best.pa === p ? '#1b1e23' : 'none').attr('stroke-width', 1.5)
        .on('mouseenter', ev => showTip(ev, `<b>${p}</b> · zona ${z}<br>${pctf(v)} de los votos válidos al concejo (${fmt0(d ? d.v : 0)} votos)`)).on('mousemove', moveTip).on('mouseleave', hideTip);
      if (ch >= 15) svg.append('text').attr('x', ml + j * cw + cw / 2).attr('y', mt + i * ch + ch / 2).attr('dy', '.35em').attr('text-anchor', 'middle').attr('font-size', S.m === 'S' ? 10.5 : 8.5).attr('fill', v > mx * .6 ? '#fff' : '#1b1e23').style('pointer-events', 'none').text(fmt0(v));
    });
  });
  el(c, 'p', 'note', 'Recuadro negro: el partido que ganó la zona.');
  // beeswarm
  el(c, 'h2', null, '¿Voto de barrio o voto disperso?');
  const cands = D.concejoCandidatos.filter(d => d.a === S.a && d.m === S.m && d.rk <= 50);
  legend(c, top.map(p => [p, PC[p]]).concat([['Otros partidos', GRAY]]));
  const bx = el(c, 'div', 'chart'), W2 = Math.min(width(bx), 1000), H2 = 340, m = {l: 30, r: 30, t: 20, b: 40};
  const x = d3.scaleLinear([0, Math.max(50, d3.max(cands, d => d.pz) + 5)], [m.l, W2 - m.r]), r = d3.scaleSqrt([0, d3.max(cands, d => d.v)], [3, 20]);
  const nodes = cands.map(d => ({...d, x: x(d.pz), y: H2 / 2}));
  const sim = d3.forceSimulation(nodes).force('x', d3.forceX(d => x(d.pz)).strength(1)).force('y', d3.forceY(H2 / 2 - 10).strength(.06)).force('c', d3.forceCollide(d => r(d.v) + 1)).stop();
  for (let i = 0; i < 220; i++) sim.tick();
  const s2 = d3.select(bx).append('svg').attr('width', W2).attr('height', H2);
  [[35, 'Territorial (≥35% en una zona)'], [20, 'Semiterritorial']].forEach(([v, t]) => { s2.append('line').attr('x1', x(v)).attr('x2', x(v)).attr('y1', m.t).attr('y2', H2 - m.b).attr('stroke', '#a9a59a').attr('stroke-dasharray', '4,3'); s2.append('text').attr('x', x(v) + 4).attr('y', m.t + 4).attr('font-size', 10.5).attr('fill', '#6b6d70').text(t); });
  s2.append('g').attr('class', 'axis').attr('transform', `translate(0,${H2 - m.b})`).call(d3.axisBottom(x).tickFormat(d => d + '%'));
  s2.append('text').attr('x', W2 - m.r).attr('y', H2 - 6).attr('text-anchor', 'end').attr('font-size', 11).attr('font-weight', 600).text('% de los votos del candidato que salen de su zona principal →');
  s2.append('g').selectAll('circle').data(nodes).join('circle').attr('cx', d => d.x).attr('cy', d => d.y).attr('r', d => r(d.v)).attr('fill', d => PC[d.pa] || GRAY).attr('fill-opacity', .8).attr('stroke', '#faf5e5')
    .on('mouseenter', (ev, d) => showTip(ev, `<b>${d.c}</b><br>${d.pa} · puesto #${d.rk} en votos<br>${fmt0(d.v)} votos · zona principal: <b>Z${d.zp}</b> (${pctf(d.pz)})<br>Top 3 puestos: ${pctf(d.t3)}`)).on('mousemove', moveTip).on('mouseleave', hideTip);
  s2.append('g').selectAll('text').data(nodes.filter(d => d.rk <= 6)).join('text').attr('x', d => d.x).attr('y', d => d.y - r(d.v) - 3).attr('text-anchor', 'middle').attr('font-size', 9.5).attr('paint-order', 'stroke').attr('stroke', '#faf5e5').attr('stroke-width', 3).text(d => d.c.split(' ').slice(0, 1).concat(d.c.split(' ').slice(-2, -1)).join(' '));
  // clanes
  el(c, 'h2', null, 'Clanes: el mismo apellido en la misma zona');
  el(c, 'p', 'lead', 'Apellidos que se repiten en el concejo en dos o más elecciones (con al menos 800 votos). La zona se mantiene aunque cambien el candidato o el partido. El parentesco se infiere por los apellidos y no está verificado.');
  sortableTable(c, [{k: 'ap', t: 'Apellidos'}, {k: 'anios', t: 'Años', f: v => v.join(', ')}, {k: 'cands', t: 'Candidatos'}, {k: 'v', t: 'Votos (suma)', n: 1, f: fmt0}, {k: 'zonas', t: 'Zona principal', f: v => v.map(z => 'Z' + z).join(' → ')}, {k: 'pa', t: 'Partidos'}], D.clanes.filter(d => d.m === S.m));
  el(c, 'h2', null, 'Arrastre: ¿el alcalde arrastra su lista?');
  sortableTable(c, [{k: 'anio', t: 'Año', n: 1}, {k: 'alcalde', t: 'Alcalde'}, {k: 'partido', t: 'Partido'}, {k: 'pct_alcalde', t: '% alcalde', n: 1, f: fmt1}, {k: 'pct_concejo_partido', t: '% lista al concejo', n: 1, f: fmt1}, {k: 'corr_puesto', t: 'Correlación por puesto', n: 1, f: fmt2}], D.arrastre.filter(d => d.municipio === MUN[S.m]));
}

// ================= METODO
function pageMetodo(c) {
  el(c, 'h1', null, 'Método y datos');
  el(c, 'div', 'sub', 'Cómo se construyó cada pieza');
  [['Resultados', 'Votos por mesa de 2015 (base de escrutinio de la Registraduría), 2019 y 2023 (archivos MMV), para alcaldía, gobernación, concejo, asamblea y JAL. Censo electoral por puesto, con sexo y rangos de edad en 2019 y 2023.'],
   ['Ubicación de los puestos', 'Los puestos de cada elección se cruzaron por nombre (comparación aproximada) con el archivo de puestos georreferenciados. Quedaron ubicados por nombre el 95% (Barranquilla) y el 98% (Soledad) del potencial de 2023, y entre el 86% y el 96% en 2015 y 2019. Los demás quedaron en el centroide de su zona.'],
   ['Áreas de influencia y zonas', 'Cada una de las 14.948 manzanas urbanas del CNPV 2018 se asignó a su puesto más cercano en cada elección. Uniendo manzanas se reconstruyeron las zonas electorales, porque la capa original de zonas venía vacía.'],
   ['Índice socioeconómico (ISE)', 'Primer componente principal de % con educación superior, % con internet, estrato promedio, % en apartamento, personas por hogar, % sin educación o con solo primaria y % con alcantarillado. Estandarizado por municipio (media 0, desviación 1).'],
   ['Clusters', 'k-means sobre el ISE, la densidad (log), la estructura de edad, el % de mujeres, el uso mixto y el % de estrato 1, con variables recortadas en los percentiles 5 y 95. El número de grupos se eligió por silueta: 4 en Barranquilla y 3 en Soledad.'],
   ['Perfil del votante', 'Promedio de las características del área de influencia, ponderado por los votos de cada candidato. Regresiones WLS ponderadas por inscritos, con errores robustos (HC1).'],
   ['Continuidad territorial', 'Correlación, ponderada por población, del % de cada candidato asignado a cada manzana.'],
   ['Advertencias', 'Es inferencia ecológica: describe territorios, no personas. Se asume que cada quien vota en el puesto más cercano a su casa, y el indicador de inscritos por residente muestra que no siempre es así. La población cambió entre 2018 y 2023.']]
    .forEach(([h, p]) => { el(c, 'h3', null, h); el(c, 'p', null, p); });
}

boot();
