'use strict';
// Captura la interfaz real y fija datos, código y cifras a archivos locales verificables.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const {gzipSync} = require('node:zlib');
const {createHash} = require('node:crypto');
const {chromium} = require('playwright');
const core = require('../web/core.js');
const root = path.resolve(__dirname, '..');
const output = path.join(__dirname, 'latex/imagenes');
const read = file => JSON.parse(fs.readFileSync(file, 'utf8'));
const hash = file => createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const candidates = [path.join(root, 'data'), ...fs.readdirSync(path.join(root, 'chat_cache'), {withFileTypes:true}).filter(d=>d.isDirectory()).map(d=>path.join(root,'chat_cache',d.name))]
  .filter(d=>['modelo_web.json','academic_dimensions.json','analysis_manifest.json','analysis_snapshot.json'].every(f=>fs.existsSync(path.join(d,f))))
  .sort((a,b)=>Date.parse(read(path.join(b,'analysis_manifest.json')).generated_at)-Date.parse(read(path.join(a,'analysis_manifest.json')).generated_at));
const dataDir = process.argv[2] ? path.resolve(process.argv[2]) : candidates[0];
assert.ok(dataDir && dataDir.startsWith(root + path.sep), 'Usar una captura de datos dentro del proyecto.');
const manifest = read(path.join(dataDir, 'analysis_manifest.json'));
assert.equal(hash(path.join(dataDir, 'analysis_snapshot.json')), manifest.revision);
const model = read(path.join(dataDir, 'modelo_web.json'));
const snapshot = read(path.join(dataDir, 'analysis_snapshot.json'));
const records = core.fromStar(model);
const selectedIds = new Set(records.map(r=>r.registro_id));
const states = {}, outcomes = {};
for (const row of snapshot.records.filter(r=>selectedIds.has(r.record_id))) {
  states[row.processing_status]=(states[row.processing_status]||0)+1;
  outcomes[row.application_status]=(outcomes[row.application_status]||0)+1;
}
const sources = {};
for (const file of fs.readdirSync(path.join(root,'web')).filter(f=>/\.(html|css|js)$/.test(f))) sources['web/'+file]=hash(path.join(root,'web',file));
for (const file of ['modelo_web.json','academic_dimensions.json','analysis_manifest.json','analysis_snapshot.json']) sources[path.relative(root,path.join(dataDir,file)).replaceAll('\\','/')]=hash(path.join(dataDir,file));
const captures = [];
async function main() {
  fs.mkdirSync(output,{recursive:true});
  const server = http.createServer((req,res)=>{
    const url = new URL(req.url,'http://localhost');
    const name = decodeURIComponent(url.pathname);
    let file;
    if (name==='/web/' || name==='/web/index.html') file=path.join(root,'web/index.html');
    else if (/^\/web\/[a-z_]+\.(js|css)$/.test(name)) file=path.join(root,name.slice(1));
    else if (/^\/data\/(modelo_web|academic_dimensions|analysis_manifest|analysis_snapshot)\.json(?:\.gz)?$/.test(name)) file=path.join(dataDir,path.basename(name));
    if (file && file.endsWith('.gz') && !fs.existsSync(file) && fs.existsSync(file.slice(0,-3))) {
      res.writeHead(200,{'Content-Type':'application/gzip'});
      res.end(gzipSync(fs.readFileSync(file.slice(0,-3))));return;
    }
    if (!file || !fs.existsSync(file)) {res.writeHead(404);res.end();return;}
    const ext=path.extname(file);
    res.writeHead(200,{'Content-Type':({'.html':'text/html; charset=utf-8','.js':'text/javascript; charset=utf-8','.css':'text/css; charset=utf-8','.json':'application/json','.gz':'application/gzip'})[ext]});
    fs.createReadStream(file).pipe(res);
  });
  await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
  let browser;
  try {
    browser=await chromium.launch();
    const page=await browser.newPage({viewport:{width:1280,height:1000},deviceScaleFactor:1.5,locale:'es-PE',timezoneId:'America/Lima'});
    const origin='http://127.0.0.1:'+server.address().port;
    const errors=[];page.on('pageerror',e=>{errors.push(e.message);console.error('Browser:',e.message);});
    page.on('console',msg=>{if(msg.type()==='error') console.error(msg.text());});
    await page.route('**/*',route=>new URL(route.request().url()).origin===origin?route.continue():route.abort());
    await page.emulateMedia({reducedMotion:'reduce'});
    await page.goto(origin+'/web/');
    await page.waitForFunction(total=>Number(document.querySelector('#total').textContent.replace(/\D/g,''))===total,records.length);
    await page.waitForFunction(()=>document.querySelector('#analysis-updated').dataset.state==='ready');
    const actualAnalyzed=Number((await page.locator('#production').textContent()).replace(/\D/g,''));
    assert.equal(actualAnalyzed,states.completed||0);
    for (const report of ['panorama','temas','universidades','tiempo','madurez','explorar']) {
      await page.locator('#nav-'+report).click();
      assert.equal(await page.locator('[data-report]:visible').count(),1);
      const file='entrega_sistema_'+report+'.png';
      await page.screenshot({path:path.join(output,file),animations:'disabled'});
      captures.push({report,file,sha256:hash(path.join(output,file))});
    }
    await page.locator('#nav-universidades').click();
    await page.locator('#university').selectOption('UPT');
    const filtered=Number((await page.locator('#total').textContent()).replace(/\D/g,''));
    assert.equal(filtered,records.filter(r=>r.universidad==='UPT').length);
    const file='entrega_sistema_filtro_upt.png';
    await page.screenshot({path:path.join(output,file),animations:'disabled'});
    captures.push({report:'universidades',filter:'UPT',count:filtered,file,sha256:hash(path.join(output,file))});
    assert.deepEqual(errors,[]);
    const result={captured_at:new Date().toISOString(),data_directory:path.relative(root,dataDir).replaceAll('\\','/'),
      data_generated_at:manifest.generated_at,public_revision:dataDir.includes('chat_cache')?path.basename(dataDir):null,
      total:records.length,processing:states,outcomes,sources,captures,browser_errors:errors,
      note:'Capturas de interfaz real, sin iniciar el chat ni activar modelos; datos locales fijados a una revisión.'};
    fs.writeFileSync(path.join(__dirname,'evidencias_entrega.json'),JSON.stringify(result,null,2)+'\n');
    console.log(JSON.stringify({total:result.total,processing:states,outcomes,captures:captures.length,data:result.data_directory}));
  } finally {if(browser)await browser.close();await new Promise(resolve=>server.close(resolve));}
}
main().catch(error=>{console.error(error);process.exitCode=1;});
