'use strict';
const assert = require('node:assert/strict');
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const {chromium} = require('playwright');
const data = require('../web/core.js');

const root = path.resolve(__dirname, '..');
const output = path.join(__dirname, 'latex', 'imagenes');
const reports = ['panorama', 'tiempo', 'universidades', 'madurez', 'temas', 'explorar'];
const sourceFiles = ['data/modelo_web.json', 'web/index.html', 'web/styles.css', 'web/core.js', 'web/app.js', 'documentos/capturar_reportes.cjs'];
const digest = file => {
  const bytes = fs.readFileSync(path.join(root, file));
  const content = /\.(json|html|css|c?js)$/.test(file) ? bytes.toString('utf8').replace(/^\uFEFF/, '').replace(/\r\n/g, '\n') : bytes;
  return createHash('sha256').update(content).digest('hex');
};
const model = JSON.parse(fs.readFileSync(path.join(root, sourceFiles[0]), 'utf8'));
const records = data.fromStar(model);
const fullDates = records.map(data.publicationDate).filter(d => d.day !== null).sort((a,b) => b.year - a.year || b.month - a.month || b.day - a.day);
const sample = fullDates[0];
const year = sample?.year || Math.max(...records.map(r => r.anio).filter(Boolean));
assert.ok(Number.isInteger(year) && year > 0, 'No hay un año disponible para capturar los reportes.');
const selected = data.filterRecords(records, String(year), '', '');
const files = new Map([
  ['/web/', ['web/index.html', 'text/html; charset=utf-8']],
  ['/web/styles.css', ['web/styles.css', 'text/css; charset=utf-8']],
  ['/web/core.js', ['web/core.js', 'text/javascript; charset=utf-8']],
  ['/web/app.js', ['web/app.js', 'text/javascript; charset=utf-8']],
  ['/data/modelo_web.json', ['data/modelo_web.json', 'application/json']],
  ['/data/modelo_web.json.gz', ['data/modelo_web.json.gz', 'application/gzip']]
]);

async function main() {
  fs.mkdirSync(output, {recursive: true});
  const server = http.createServer((req, res) => {
    const item = files.get((req.url || '').split('?')[0]);
    if (!item) { res.writeHead(404); res.end(); return; }
    res.writeHead(200, {'Content-Type': item[1]});
    fs.createReadStream(path.join(root, item[0])).pipe(res);
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    const origin = `http://127.0.0.1:${server.address().port}`;
    browser = await chromium.launch();
    const page = await browser.newPage({viewport: {width: 1000, height: 900}, deviceScaleFactor: 2, locale: 'es-PE', timezoneId: 'America/Lima'});
    page.setDefaultTimeout(30000);
    await page.route('**/*', route => new URL(route.request().url()).origin === origin ? route.continue() : route.abort());
    await page.goto(origin + '/web/');
    await page.waitForFunction(total => document.getElementById('total').textContent.replace(/\D/g, '') === String(total), records.length);
    await page.locator('#year').selectOption(String(year));
    const assertCount = async expected => assert.equal(Number((await page.locator('#total').textContent()).replace(/\D/g, '')), expected);
    await assertCount(selected.length);
    await page.addStyleTag({content: `
      body{background:white;font-size:18px}main{padding:0;max-width:none}
      .masthead,.intro,.pages,.filters,#coverage,#status,#time-coverage,footer,.notice{display:none!important}
      section[data-report]{padding:20px;background:white}h2{font-size:25px!important}
      #panorama-title{position:static;width:auto;height:auto;clip:auto;white-space:normal;margin:0 0 18px}
      .capture-filters{font-size:17px;line-height:1.5;color:#193b38;margin:0 0 20px}
      .table-heading{margin-top:0}.charts,.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}
      #panorama .charts{display:none}.metric p{font-size:19px}.metric span{font-size:16px}.metric strong{font-size:48px}
      .scope,.chart-note,summary{font-size:17px}.level-label{font-size:20px!important}.bar-chart{gap:20px}
      #temas .table-wrap{display:none}#time-chart .year-label{font-size:16px}#time-chart .year-bar span{font-size:16px}
      .summary-table{font-size:18px}.summary-table th,.summary-table caption{font-size:17px}
      #explorar table{min-width:0;font-size:17px}#explorar th{font-size:16px}#explorar td{padding:12px 10px}
      #explorar .study-title{font-size:18px}#explorar .authors{font-size:15px}#explorar .badge{white-space:normal;font-size:15px}
      #explorar .pagination,#rows tr:nth-child(n+4),#rows details{display:none}
      #explorar th:nth-child(3),#explorar td:nth-child(3){display:none}
      #explorar td:first-child{width:52%;min-width:0}
    `});
    const captures = [];
    for (let i = 0; i < reports.length; i++) {
      const name = reports[i];
      await page.locator('#nav-' + name).dispatchEvent('click');
      if (name === 'tiempo') await page.locator('#time-unit').selectOption('mes');
      await assertCount(selected.length);
      assert.equal(await page.locator('[data-report]:visible').count(), 1);
      await page.locator('#' + name).evaluate((section, year) => {
        const banner = document.createElement('p');
        banner.className = 'capture-filters';
        banner.textContent = `Filtros: año ${year} · todas las universidades · todos los meses y días · todas las señales.`;
        section.prepend(banner);
      }, year);
      const file = `reporte_${String(i + 1).padStart(2, '0')}_${name}.png`;
      await page.locator('#' + name).screenshot({path: path.join(output, file), animations: 'disabled'});
      captures.push({report: name, file, sha256: digest('documentos/latex/imagenes/' + file)});
    }
    let example = null;
    if (sample) {
      await page.locator('#nav-tiempo').dispatchEvent('click');
      await page.locator('#month').selectOption(String(sample.month), {force: true});
      const monthCount = data.filterRecords(selected, '', '', '', '', String(sample.month)).length;
      await assertCount(monthCount);
      await page.locator('#day').selectOption(String(sample.day), {force: true});
      const dayCount = data.filterRecords(selected, '', '', '', '', String(sample.month), String(sample.day)).length;
      await assertCount(dayCount);
      await page.locator('#time-unit').selectOption('dia');
      await page.locator('#tiempo .capture-filters').evaluate((node, value) => { node.textContent = value; }, `Filtros: año ${year} · mes ${sample.month} · día ${sample.day} · todas las universidades.`);
      const file = 'reporte_filtro_fecha.png';
      await page.locator('#tiempo').screenshot({path: path.join(output, file), animations: 'disabled'});
      example = {...sample, yearCount: selected.length, monthCount, dayCount, file};
      captures.push({report: 'filtro_fecha', file, sha256: digest('documentos/latex/imagenes/' + file)});
    }
    const metadata = {dataGeneratedAt: model.generated_at, total: records.length, year, selected: selected.length,
      sources: Object.fromEntries(sourceFiles.map(f => [f, digest(f)])), captures, example};
    fs.writeFileSync(path.join(__dirname, 'reportes_web.json'), JSON.stringify(metadata, null, 2) + '\n');
    const titles = ['Panorama general', 'Evolución temporal', 'Investigaciones por universidad', 'Madurez y señales de aplicación', 'Temas más frecuentes', 'Catálogo detallado de estudios'];
    const descriptions = [
      'Presenta total, señales de aplicación, porcentaje con señales y señales de producción.',
      'Agrupa por mes dentro del año elegido. Informa los registros sin detalle de fecha suficiente; el usuario también puede agrupar por año o día.',
      'Muestra distribución, participación y detalle de fechas por universidad. Las coberturas de las fuentes están declaradas y no equivalen a su producción científica total.',
      'Cuenta coincidencias textuales del resumen. Las señales no acreditan implementación real.',
      'Muestra hasta diez temas en el gráfico y veinte en la tabla web. Cada registro cuenta una vez por tema y se excluyen las URI OCDE.',
      'Extracto visual de tres estudios con fecha, universidad, clasificación y enlace. La web también muestra materias, pagina de 25 en 25 y permite abrir el resumen y la evidencia.'
    ];
    const text = [`Los seis reportes comparten filtros de universidad, año, mes, día, madurez y búsqueda. Las capturas corresponden al año ${year}: ${selected.length} de ${records.length} registros de la selección web. La presentación de las capturas se adapta al documento; los valores proceden del sitio y de su modelo JSON.`,
      'Seleccionar año habilita meses disponibles; seleccionar mes habilita días conocidos. Los registros con solo año permanecen en el análisis anual y se excluyen al pedir precisión mensual o diaria. Cambiar año limpia mes y día; cambiar mes limpia día.'];
    captures.slice(0, 6).forEach((capture, i) => text.push(`### 5.7.${i + 1}. Reporte ${i + 1}: ${titles[i]}`, descriptions[i], `![Reporte ${i + 1}: ${titles[i]}](../latex/imagenes/${capture.file})`));
    if (example) text.push('### 5.7.7. Evidencia del filtro de año, mes y día',
      `En esta captura, el año ${year} contiene ${example.yearCount} registros; el mes ${example.month}, ${example.monthCount}; el día ${example.day}, ${example.dayCount}. El ejemplo se calcula y verifica al generar las imágenes.`,
      `![Filtro temporal aplicado: año, mes y día](../latex/imagenes/${example.file})`);
    fs.writeFileSync(path.join(__dirname, 'contenido', 'reportes_web.md'), text.join('\n\n') + '\n');
    console.log(`Capturas verificadas: ${captures.length}; año ${year}; ${selected.length} registros.`);
  } finally {
    if (browser) await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
