'use strict';
const PUBLIC_MODEL = 'https://raw.githubusercontent.com/Durdenxito/investigaciones-tacna-data/main/data/modelo_web.json';
const LOCAL_MODEL = '/data/modelo_web.json';
const localPreview = ['localhost', '127.0.0.1'].includes(location.hostname);
const $ = id => document.getElementById(id);
const number = new Intl.NumberFormat('es-PE');
const labels = {sin_evidencia: 'Sin evidencia textual detectada', piloto: 'Indicios de prototipo / piloto', produccion: 'Indicios de producción', sin_resumen: 'Resumen no disponible'};
const colors = {sin_evidencia: 'var(--gray)', piloto: 'var(--blue)', produccion: 'var(--green)', sin_resumen: 'var(--gray)'};
const reports = ['panorama', 'tiempo', 'universidades', 'madurez', 'temas', 'explorar'];
const months = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'];
let records = [], catalog = [], selected = [], page = 0, view = 'panorama', loaded = false, analysisRevision = '', analysisBusy = false, topicValues = [];
const PAGE_SIZE = 25;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function showView(name) {
  view = name;
  for (const section of reports) {
    $(section).hidden = !loaded || section !== name;
    $('nav-' + section).setAttribute('aria-pressed', String(section === name));
  }
  if (!loaded) return;
  switch (name) {
    case 'panorama': renderCharts(); break;
    case 'tiempo': renderTime(); break;
    case 'universidades': renderUniversities(); break;
    case 'madurez': renderMaturity(); break;
    case 'temas': renderSubjects(); break;
    case 'explorar': renderTable(); break;
  }
}

function drawTimeline(id, rows) {
  const target = $(id), visible = rows.slice(-60);
  target.replaceChildren();
  if (!visible.length) target.append(element('p', 'No hay fechas con este detalle para los filtros seleccionados.'));
  const max = Math.max(1, ...visible.map(r => r.count));
  for (const row of visible) {
    const item = element('div', undefined, 'year-item');
    item.setAttribute('role', 'listitem');
    item.setAttribute('aria-label', `${row.label}: ${number.format(row.count)} investigaciones`);
    const bar = element('div', undefined, 'year-bar');
    bar.style.height = `${row.count / max * 82}%`;
    bar.append(element('span', number.format(row.count)));
    item.append(bar, element('span', row.label, 'year-label'));
    target.append(item);
  }
}

function drawBars(id, rows) {
  const target = $(id);
  target.replaceChildren();
  if (!rows.length) target.append(element('p', 'No hay resultados para estos filtros.'));
  const largest = Math.max(1, ...rows.map(r => r.count));
  for (const row of rows) {
    const item = element('div'); item.setAttribute('role', 'listitem');
    const label = element('div', undefined, 'level-label');
    label.append(element('span', row.label), element('strong', number.format(row.count)));
    const track = element('div', undefined, 'level-track'); track.setAttribute('aria-hidden', 'true');
    const fill = element('div', undefined, 'level-fill');
    fill.style.width = `${row.count / largest * 100}%`;
    fill.style.background = row.color || 'var(--accent)';
    if (!row.count) fill.style.display = 'none';
    track.append(fill); item.append(label, track); target.append(item);
  }
}

function drawTable(id, rows) {
  const target = $(id);
  target.replaceChildren();
  for (const values of rows) {
    const row = element('tr');
    for (const value of values) row.append(element('td', String(value)));
    target.append(row);
  }
  if (!rows.length) {
    const row = element('tr'), cell = element('td', 'No hay resultados para estos filtros.');
    cell.colSpan = target.closest('table').querySelectorAll('th').length;
    row.append(cell); target.append(row);
  }
}

function maturityRows() {
  const stats = ResearchAnalysis.stats(selected);
  return Object.entries(ResearchAnalysis.labels).map(([id, label]) => ({label,
    count: id === 'error' ? stats.errors : selected.filter(r => r.application_status === id && r.processing_status !== 'error').length,
    color: id === 'real_application_documented' ? 'var(--green)' : id === 'error' ? '#a84735' : 'var(--gray)'}));
}

function percentage(count) {
  return (selected.length ? count / selected.length * 100 : 0).toLocaleString('es-PE', {maximumFractionDigits: 2}) + ' %';
}

function renderCharts() {
  drawTimeline('years-chart', TacnaData.timeSeries(selected).rows);
  drawBars('levels-chart', maturityRows());
}

function renderTime() {
  const series = TacnaData.timeSeries(selected, $('time-unit').value);
  drawTimeline('time-chart', series.rows);
  drawTable('time-table', series.rows.map(r => [r.label, number.format(r.count)]));
  const range = series.rows.length > 60 ? `El gráfico muestra los últimos 60 de ${series.rows.length} periodos; la tabla contiene todos.` : `Se muestran ${series.rows.length} periodos con publicaciones.`;
  $('time-note').textContent = `${number.format(selected.length - series.omitted)} registros con fecha suficiente; ${number.format(series.omitted)} sin el detalle necesario. ${range}`;
}

function renderUniversities() {
  const group = $('academic-group').value;
  const label = r => !r[group] || r[group] === 'not_identified' ? 'Sin dato documentado' : ({undergraduate:'Pregrado',masters:'Maestría',doctorate:'Doctorado'})[r[group]] || r[group];
  const grouped = selected.map(r => ({...r, academic_label:label(r)}));
  const rows = TacnaData.countBy(grouped, 'academic_label');
  $('academic-column').textContent = $('academic-group').selectedOptions[0].textContent;
  $('university-chart').setAttribute('aria-label', 'Cantidad por ' + $('academic-column').textContent.toLowerCase());
  drawBars('university-chart', rows);
  drawTable('university-table', rows.map(row => {
    const values = selected.filter(r => label(r) === row.label);
    return [row.label, number.format(row.count), percentage(row.count), number.format(ResearchAnalysis.stats(values).applied), number.format(values.filter(r => TacnaData.publicationDate(r).day !== null).length)];
  }));
}

function renderMaturity() {
  const rows = maturityRows();
  drawBars('maturity-chart', rows);
  drawTable('maturity-table', rows.map(r => [r.label, number.format(r.count), percentage(r.count)]));
}

function renderSubjects() {
  const rows = TacnaData.subjectRanking(selected);
  drawBars('subject-chart', rows.slice(0, 10));
  drawTable('subject-table', rows.slice(0, 20).map(r => [r.label, number.format(r.count), percentage(r.count)]));
  $('subject-note').textContent = `${number.format(rows.length)} temas distintos en ${number.format(selected.length)} investigaciones. El gráfico muestra hasta 10 y la tabla hasta 20.`;
}

function formatDate(record) {
  const date = TacnaData.publicationDate(record);
  if (!date.year) return 'Fecha desconocida';
  if (!date.month) return `${date.year} (solo año)`;
  if (!date.day) return `${months[date.month - 1]} de ${date.year} (sin día)`;
  return `${String(date.day).padStart(2, '0')}/${String(date.month).padStart(2, '0')}/${date.year}`;
}

function renderTable() {
  $('results').textContent = number.format(selected.length); $('rows').replaceChildren();
  selected.slice(page * PAGE_SIZE, (page + 1) * PAGE_SIZE).forEach(r => {
    const row = element('tr'), titleCell = element('td');
    titleCell.append(element('p', r.titulo || 'Sin título', 'study-title'), element('p', r.universidad + ' · ' + (r.autores || 'Autor no informado'), 'authors'));
    if (r.abstract) {
      const details = element('details'); details.append(element('summary', 'Leer resumen'), element('p', r.abstract)); titleCell.append(details);
    }
    if (r.evidencia) { const proof = element('details'); proof.append(element('summary', 'Indicio del resumen (clasificación anterior)'), element('p', r.evidencia)); titleCell.append(proof); }
    const levelCell = element('td'); const state = r.processing_status === 'error' ? 'error' : r.application_status; levelCell.append(element('span', ResearchAnalysis.labels[state], 'badge' + (state === 'real_application_documented' ? ' production' : ''))); if (r.stale) levelCell.append(element('p', 'Pendiente de reanálisis')); if (r.processing_status === 'completed') { levelCell.append(element('p', 'Resultado automático pendiente de revisión')); addEvidence(levelCell, r); }
    const linkCell = element('td'), url = TacnaData.safeLink(r.enlace);
    if (url) { const link = element('a', 'Abrir estudio ↗'); link.href = url; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.setAttribute('aria-label', 'Abrir estudio: ' + r.titulo); linkCell.append(link); }
    else linkCell.textContent = 'No disponible';
    row.append(titleCell, element('td', formatDate(r)), element('td', r.materias || 'Sin materias'), levelCell, linkCell); $('rows').append(row);
  });
  if (!selected.length) { const cell = element('td', 'No hay resultados. Prueba otro periodo, nivel o término de búsqueda.'); cell.colSpan = 5; const row = element('tr'); row.append(cell); $('rows').append(row); }
  $('page-info').textContent = selected.length ? `${page * PAGE_SIZE + 1}–${Math.min((page + 1) * PAGE_SIZE, selected.length)} de ${number.format(selected.length)} investigaciones` : '0 investigaciones';
  $('previous').disabled = page === 0; $('next').disabled = (page + 1) * PAGE_SIZE >= selected.length;
}

function syncDateFilters() {
  const month = $('month').value, day = $('day').value;
  const dates = records.filter(r => r.anio === Number($('year').value)).map(TacnaData.publicationDate);
  const availableMonths = [...new Set(dates.map(r => r.month).filter(Boolean))].sort((a,b) => a - b);
  $('month').replaceChildren(new Option('Todos los meses', ''));
  availableMonths.forEach(m => $('month').add(new Option(months[m - 1], m)));
  $('month').disabled = !availableMonths.length;
  if (availableMonths.includes(Number(month))) $('month').value = month;
  const availableDays = [...new Set(dates.filter(r => r.month === Number($('month').value)).map(r => r.day).filter(Boolean))].sort((a,b) => a - b);
  $('day').replaceChildren(new Option('Todos los días', ''));
  availableDays.forEach(d => $('day').add(new Option(d, d)));
  $('day').disabled = !availableDays.length;
  if (availableDays.includes(Number(day))) $('day').value = day;
}

function render() {
  const base = TacnaData.filterRecords(records, $('year').value, '', $('search').value, $('university').value);
  const criteria = Object.fromEntries(['faculty','school','program','degree_level','topic','purpose','approach','contribution','processing_status','review_status','publication_from','publication_to','execution_from','execution_to'].map(k => [k, $(k).value])); criteria.application = $('level').value;
  selected = ResearchAnalysis.filter(TacnaData.filterRecords(base, '', '', '', '', $('month').value, $('day').value), criteria).sort((a,b) => b.anio - a.anio || String(b.fecha_publicacion).localeCompare(String(a.fecha_publicacion)) || a.titulo.localeCompare(b.titulo, 'es'));
  page = Math.min(page, Math.max(0, Math.ceil(selected.length / PAGE_SIZE)-1));
  const stats = ResearchAnalysis.stats(selected);
  ['total','applied','pending','errors','insufficient'].forEach(key => $(key).textContent = number.format(stats[key]));
  $('production').textContent = number.format(stats.analyzed);
  $('rate').textContent = stats.rate === null ? '—' : stats.rate.toLocaleString('es-PE', {maximumFractionDigits: 1}) + ' %';
  $('analysis-coverage').textContent = `${number.format(stats.analyzed)} analizadas de ${number.format(stats.total)} en la selección (${stats.coverage.toFixed(1)} %). La proporción de aplicaciones usa ${number.format(stats.applied + stats.negative)} análisis concluyentes; excluye pendientes, errores y evidencia insuficiente.`;
  $('status').textContent = selected.length === records.length
    ? `${number.format(records.length)} investigaciones`
    : `${number.format(selected.length)} de ${number.format(records.length)} investigaciones`;
  const dates = selected.map(TacnaData.publicationDate), complete = dates.filter(d => d.day !== null).length;
  const monthOnly = dates.filter(d => d.month !== null && d.day === null).length;
  const missing = base.filter(r => { const d = TacnaData.publicationDate(r); return $('day').value ? d.day === null : d.month === null; }).length;
  const detail = $('month').value || $('day').value ? ` En el año y los demás filtros, ${number.format(missing)} registros no tienen el detalle de fecha solicitado.` : ' Selecciona un año para habilitar mes y un mes para habilitar día.';
  $('time-coverage').textContent = `Fechas de la selección: ${number.format(complete)} completas, ${number.format(monthOnly)} con mes sin día y ${number.format(selected.length - complete - monthOnly)} solo con año o sin fecha.${detail}`;
  showView(view);
}

async function load() {
  $('retry').hidden = true; $('status').textContent = 'Consultando las investigaciones…';
  try {
    const compressed = typeof DecompressionStream === 'function';
    const modelURL = localPreview ? LOCAL_MODEL : PUBLIC_MODEL;
    const response = await fetch(modelURL + (compressed ? '.gz' : ''), {cache: 'no-store', credentials: 'omit', signal: AbortSignal.timeout(60000)});
    if (!response.ok) throw new Error('HTTP ' + response.status);
    const bytes = new Uint8Array(await response.arrayBuffer());
    const json = compressed && bytes[0] === 31 && bytes[1] === 139
      ? await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text()
      : new TextDecoder().decode(bytes);
    const model = JSON.parse(json);
    const data = TacnaData.fromStar(model);
    if (!data.length) throw new Error('El dataset está vacío.');
    catalog = data; records = ResearchAnalysis.join(catalog, {schema_version:1, records:[]}); loaded = true;
    $('year').replaceChildren(new Option('Todos los años', ''));
    [...new Set(records.map(r => r.anio).filter(Boolean))].sort((a,b) => b - a).forEach(year => $('year').add(new Option(year, year)));
    if (records.some(r => r.anio === null)) $('year').add(new Option('Sin año conocido', 'desconocido'));
    $('university').replaceChildren(new Option('Todas las universidades', ''));
    [...new Set(records.map(r => r.universidad))].sort((a,b) => a.localeCompare(b, 'es')).forEach(u => $('university').add(new Option(u, u)));
    $('coverage').textContent = model.cobertura.map(c => c.universidad + ': ' + (c.alcance.includes('historica') ? 'selección histórica disponible' : 'catálogo recolectado')).join(' · ');
    syncDateFilters(); render(); await refreshAnalysis();
  } catch (error) {
    $('status').textContent = 'No pudimos descargar los datos. Comprueba tu conexión e intenta de nuevo. No se muestran cifras sin verificar.';
    $('retry').hidden = false; console.error(error);
  }
}

reports.forEach(name => $('nav-' + name).addEventListener('click', () => showView(name)));
$('time-unit').addEventListener('change', () => { if (loaded) renderTime(); });
$('academic-group').addEventListener('change', () => { if (loaded) renderUniversities(); });
$('filters').addEventListener('submit', event => event.preventDefault());
$('filters').addEventListener('input', event => {
  if (!loaded) return;
  if (event.target.id === 'topic') suggestTopics();
  if (event.target.id === 'year') { $('month').value = ''; $('day').value = ''; }
  if (event.target.id === 'month') $('day').value = '';
  if (['year', 'month'].includes(event.target.id)) syncDateFilters();
  if (event.target.id === 'university') { $('faculty').value = ''; $('school').value = ''; }
  if (event.target.id === 'faculty') $('school').value = '';
  if (['university','faculty'].includes(event.target.id)) syncAcademicFilters();
  page = 0; render();
});
$('filters').addEventListener('reset', () => { setTimeout(() => { if (loaded) { page = 0; syncDateFilters(); syncAcademicFilters(); render(); } }, 0); });
$('previous').addEventListener('click', () => { page--; renderTable(); });
$('next').addEventListener('click', () => { page++; renderTable(); });
$('retry').addEventListener('click', load);
load();

const ANALYSIS_BASE = localPreview ? '/data/' : PUBLIC_MODEL.slice(0, PUBLIC_MODEL.lastIndexOf('/') + 1);
function suggestTopics() {
  const term = $('topic').value.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  $('topic-options').replaceChildren();
  topicValues.filter(v=>v.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().includes(term)).slice(0,50).forEach(v=>$('topic-options').append(new Option(v,v)));
}
function options(id, values) {
  if (id === 'topic') { topicValues = [...new Set(values)].sort((a,b)=>a.localeCompare(b,'es')); suggestTopics(); return; }
  const select = $(id), current = select.value;
  select.replaceChildren(new Option('Todos', ''));
  [...new Set(values.filter(v => v && v !== 'not_identified'))].sort((a,b) => a.localeCompare(b,'es')).forEach(value => select.add(new Option(({applied:'Aplicada (finalidad informada)',basic:'Básica',undergraduate:'Pregrado',masters:'Maestría',doctorate:'Doctorado',quantitative:'Cuantitativo',qualitative:'Cualitativo',mixed:'Mixto',pending:'Pendiente de revisión'})[value] || value, value)));
  if (id !== 'topic') select.add(new Option('Sin dato documentado', '__unknown'));
  if ([...select.options].some(o => o.value === current)) select.value = current;
}
function syncAcademicFilters() {
  const scoped = records.filter(r => !$('university').value || r.universidad === $('university').value);
  options('faculty', scoped.map(r => r.faculty));
  options('school', scoped.filter(r => !$('faculty').value || r.faculty === $('faculty').value).map(r => r.school));
}
async function refreshAnalysis() {
  if (!loaded || analysisBusy || document.hidden) return;
  analysisBusy = true;
  try {
    const response = await fetch(ANALYSIS_BASE + 'analysis_manifest.json?t=' + Math.floor(Date.now()/120000), {cache:'no-store', credentials:'omit', signal:AbortSignal.timeout(30000)});
    if (!response.ok) throw new Error('Analysis publication unavailable');
    const manifest = await response.json();
    if (manifest.schema_version !== 1 || !/^[a-f0-9]{64}$/.test(manifest.revision)) throw new Error('Invalid manifest');
    if (manifest.revision !== analysisRevision) {
      const data = await fetch(ANALYSIS_BASE + 'analysis_snapshot.json?v=' + manifest.revision, {cache:'no-store', credentials:'omit', signal:AbortSignal.timeout(30000)});
      if (!data.ok) throw new Error('Snapshot unavailable');
      const bytes = await data.arrayBuffer();
      const digest = [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');
      if (digest !== manifest.revision) throw new Error('Publication is updating; keeping last snapshot');
      const updated = ResearchAnalysis.join(catalog, JSON.parse(new TextDecoder().decode(bytes)));
      records = updated; analysisRevision = manifest.revision;
      syncAcademicFilters();
      ['program','degree_level','purpose','approach','contribution','review_status'].forEach(k => options(k, records.map(r=>r[k])));
      options('topic', records.flatMap(r=>r.materias_lista || []));
      page = Math.min(page, Math.max(0, Math.ceil(records.length / PAGE_SIZE)-1)); render();
    }
    $('analysis-updated').textContent = 'Resultados publicados: ' + new Date(manifest.generated_at).toLocaleString('es-PE') + '. Se comprueban actualizaciones cada dos minutos.';
  } catch (error) {
    $('analysis-updated').textContent = analysisRevision ? 'No se pudo comprobar la actualización. Se conserva la última versión recibida.' : 'Todavía no se recibieron resultados del análisis. El catálogo permanece disponible y sus registros figuran como pendientes.';
    console.warn(error.message);
  } finally { analysisBusy = false; }
}
function addEvidence(target, record) {
  const details = element('details'), content = element('div');
  details.append(element('summary','Ver evidencia del PDF'), content);
  let fetched = false;
  details.addEventListener('toggle', async () => {
    if (!details.open || fetched) return;
    content.textContent = 'Cargando evidencia…';
    try {
      if (!/^[a-f0-9]{2}$/.test(record.evidence_shard)) throw new Error('No evidence shard');
      const response = await fetch(ANALYSIS_BASE + 'analysis/records/' + record.evidence_shard + '.json?v=' + analysisRevision, {cache:'no-store', credentials:'omit', signal:AbortSignal.timeout(30000)});
      if (!response.ok) throw new Error('Evidence unavailable');
      const rows = await response.json(), evidence = rows[record.registro_id];
      if (!evidence || evidence.pdf_sha256 !== record.pdf_sha256 || !Array.isArray(evidence.claims)) throw new Error('Evidence version mismatch');
      content.replaceChildren(element('p', 'Analizado: ' + evidence.analyzed_at + ' · ' + evidence.model));
      for (const claim of evidence.claims) content.append(element('p', 'Página PDF ' + claim.page + ' · ' + claim.section), element('blockquote', claim.quote));
      fetched = true;
    } catch { content.textContent = 'No se pudo cargar la evidencia. Cierra y vuelve a abrir este detalle para reintentar.'; }
  });
  target.append(details);
}
setInterval(refreshAnalysis, 120000);
document.addEventListener('visibilitychange', () => { if (!document.hidden) refreshAnalysis(); });
