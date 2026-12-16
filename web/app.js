'use strict';
const $=id=>document.getElementById(id);
const number=new Intl.NumberFormat('es-PE');
const motionPreference=matchMedia('(prefers-reduced-motion: reduce)');
const localPreview=['localhost','127.0.0.1'].includes(location.hostname);
const DATA_BASE=localPreview?'/data/':'https://raw.githubusercontent.com/Durdenxito/investigaciones-tacna-data/main/data/';
const PAGE_SIZE=12;
const reports={panorama:'Vista general',temas:'Categorías',universidades:'Procedencia académica',tiempo:'Evolución',madurez:'Aplicación',explorar:'Catálogo'};
const filterKeys=['university','area','faculty','school','subarea','program','degree_level','document_type','year','publication_from','publication_to','month','day','level','purpose','approach','contribution','execution_from','execution_to','processing_status','review_status','categorization_status','topic','search'];
const months=['Enero','Febrero','Marzo','Abril','Mayo','Junio','Julio','Agosto','Septiembre','Octubre','Noviembre','Diciembre'];
const outcomeLabels={real_application_documented:'Aplicación documentada',no_real_application_documented:'Sin aplicación documentada',insufficient_evidence:'Evidencia insuficiente',not_analyzed:'Pendiente',error:'Error de procesamiento'};
const outcomeColors={real_application_documented:'#1ca8a0',no_real_application_documented:'#5884d7',insufficient_evidence:'#efb352',not_analyzed:'#d4dce8',error:'#df7b78'};
let catalog=[],records=[],selected=[],academicCache=null,analysisSnapshot={schema_version:1,records:[]},analysisRevision='',analysisBusy=false,analysisPublishedAt=0,loaded=false,page=0,view='panorama';
let searchTimer;

function element(tag,text,className){const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(className)el.className=className;return el;}
function criteria(){return Object.fromEntries(filterKeys.map(key=>[key,$(key).value]));}
function resetDependentFilters(key){if(key==='university')$('faculty').value='';if(['university','faculty'].includes(key))$('school').value='';if(['university','faculty','school'].includes(key))$('program').value='';if(key==='area')$('subarea').value='';if(key==='year'){$('month').value='';$('day').value='';}if(key==='month')$('day').value='';if(key==='level'&&$('level').value)$('processing_status').value='';if(key==='processing_status'&&['pending','error'].includes($('processing_status').value))$('level').value='';}
function applyFilter(key,value){clearTimeout(searchTimer);$(key).value=value;resetDependentFilters(key);if(['year','month'].includes(key))syncDateFilters();syncFilterOptions();page=0;render();}
function selectOutcome(row){applyFilter(['not_analyzed','error'].includes(row.value)?'processing_status':'level',row.value==='not_analyzed'?'pending':row.value);}
function showView(name){if(!reports[name])return;view=name;for(const key of Object.keys(reports)){$(key).hidden=!loaded||key!==name;$('nav-'+key).setAttribute('aria-pressed',String(key===name));$(key).classList.toggle('report-enter',key===name);}$('view-title').textContent=reports[name];if(loaded){renderView();window.scrollTo({top:0,behavior:motionPreference.matches?'auto':'smooth'});}}
function setMetric(id,value){const target=$(id);if(target.textContent===value)return;target.textContent=value;if(!motionPreference.matches&&target.animate){target.getAnimations().forEach(animation=>animation.cancel());target.animate([{opacity:.4,transform:'translateY(4px)'},{opacity:1,transform:'translateY(0)'}],{duration:240,easing:'ease-out'});}}
function groups(key,unknown=true){return ResearchCategories.groups(selected,key,unknown);}
function categoryChart(id,key,{donut=false,unknown=true,limit=8}={}){const rows=groups(key,unknown);if(key==='area')for(const row of rows)row.color=row.value==='__unknown'?'#a7b1c1':ResearchCharts.palette[(Number(row.value)-1)%ResearchCharts.palette.length];ResearchCharts[donut?'donut':'bars'](id,rows,{limit,colors:true,onSelect:row=>applyFilter(key==='universidad'?'university':key,row.value)});}
function outcomeRows(includePending=true){return Object.entries(outcomeLabels).filter(([key])=>includePending||!['not_analyzed','error'].includes(key)).map(([value,label])=>({value,label,color:outcomeColors[value],count:selected.filter(r=>value==='error'?r.processing_status==='error':r.application_status===value&&r.processing_status!=='error').length}));}
function universitySeries(unit='anio',data=selected){return ['UNJBG','UPT'].map((label,i)=>({label,color:ResearchCharts.palette[i],rows:TacnaData.timeSeries(data.filter(r=>r.universidad===label),unit).rows}));}
function renderView(){
  $('empty-state').hidden=selected.length>0;
  for(const name of Object.keys(reports))$(name).hidden=!loaded||name!==view||!selected.length;
  if(!selected.length)return;
  if(view==='panorama'){
    ResearchCharts.trend('overview-trend',universitySeries(),{onSelect:year=>applyFilter('year',year)});
    categoryChart('overview-areas','area',{donut:true});categoryChart('overview-faculties','faculty',{unknown:false});categoryChart('overview-schools','school',{unknown:false});categoryChart('overview-subareas','subarea',{unknown:false});
    ResearchCharts.donut('overview-status',outcomeRows(),{onSelect:selectOutcome});
    $('faculty-count').textContent=number.format(groups('faculty',false).length)+' facultades';$('school-count').textContent=number.format(groups('school',false).length)+' escuelas';
  }else if(view==='temas'){
    categoryChart('category-areas','area',{donut:true});categoryChart('category-subareas','subarea',{unknown:false,limit:10});ResearchCharts.heatmap('category-heatmap',selected,ResearchCategories.areas,{onSelect:(area,year)=>{applyFilter('area',area);applyFilter('year',year);}});
    ResearchCharts.bars('category-subjects',TacnaData.subjectRanking(selected),{limit:10,onSelect:row=>applyFilter('topic',row.label)});
    categoryChart('category-contributions','contribution');categoryChart('category-purpose','purpose',{donut:true});categoryChart('category-approach','approach',{donut:true});
  }else if(view==='universidades'){
    categoryChart('academic-universities','universidad',{donut:true});categoryChart('academic-faculties','faculty',{unknown:false,limit:10});categoryChart('academic-schools','school',{unknown:false,limit:10});categoryChart('academic-levels','degree_level',{donut:true});categoryChart('academic-programs','program',{unknown:false,limit:10});categoryChart('academic-documents','document_type',{donut:true});
  }else if(view==='tiempo'){
    const unit=$('time-unit').value;ResearchCharts.trend('time-trend',universitySeries(unit));ResearchCharts.heatmap('time-heatmap',selected,ResearchCategories.areas,{onSelect:(area,year)=>{applyFilter('area',area);applyFilter('year',year);}});
    const dated=selected.map(r=>({...r,publication_month:TacnaData.publicationDate(r).month}));
    const monthly=months.map((label,i)=>({label,value:String(i+1),count:dated.filter(r=>r.publication_month===i+1).length})).filter(r=>r.count);
    ResearchCharts.bars('time-months',monthly,{limit:12});
    const periods=new Map();for(const r of selected){if(!r.execution_start_year||!r.execution_end_year)continue;const label=r.execution_start_year===r.execution_end_year?String(r.execution_start_year):r.execution_start_year+'–'+r.execution_end_year;periods.set(label,(periods.get(label)||0)+1);}
    ResearchCharts.bars('time-execution',[...periods].map(([label,count])=>({label,count})).sort((a,b)=>b.count-a.count));
  }else if(view==='madurez'){
    ResearchCharts.donut('application-results',outcomeRows(false),{onSelect:selectOutcome});
    const segments=[{label:'Aplicación documentada',color:'#1ca8a0',test:r=>r.processing_status==='completed'&&r.application_status==='real_application_documented'},{label:'Sin aplicación documentada',color:'#5884d7',test:r=>r.processing_status==='completed'&&r.application_status==='no_real_application_documented'},{label:'Evidencia insuficiente',color:'#efb352',test:r=>r.processing_status==='completed'&&r.application_status==='insufficient_evidence'},{label:'Pendiente / error',color:'#d4dce8',test:r=>r.processing_status!=='completed'}];
    ResearchCharts.stacked('application-areas',groups('area',false),segments,{onSelect:row=>applyFilter('area',row.value)});ResearchCharts.stacked('application-faculties',groups('faculty',false),segments,{onSelect:row=>applyFilter('faculty',row.value)});
    const stats=ResearchAnalysis.stats(selected);ResearchCharts.donut('application-progress',[{label:'Analizadas',value:'completed',count:stats.analyzed,color:'#1ca8a0'},{label:'Pendientes',value:'pending',count:stats.pending,color:'#d4dce8'},{label:'Errores',value:'error',count:stats.errors,color:'#df7b78'}],{onSelect:row=>applyFilter('processing_status',row.value)});
    ResearchCharts.trend('application-trend',universitySeries('anio',selected.filter(r=>r.processing_status==='completed'&&r.application_status==='real_application_documented')));
  }else renderCatalog();
}
function render(){
  if(!loaded)return;const c=criteria();
  let values=TacnaData.filterRecords(records,c.year,'',c.search,c.university,c.month,c.day);
  values=ResearchAnalysis.filter(values,{...c,application:c.level});selected=ResearchCategories.filter(values,c).sort((a,b)=>(b.anio||0)-(a.anio||0)||String(b.fecha_publicacion).localeCompare(String(a.fecha_publicacion))||a.titulo.localeCompare(b.titulo,'es'));
  page=Math.min(page,Math.max(0,Math.ceil(selected.length/PAGE_SIZE)-1));const stats=ResearchAnalysis.stats(selected);
  for(const key of ['total','applied','pending','errors'])setMetric(key,number.format(stats[key]));setMetric('production',number.format(stats.analyzed));setMetric('rate',stats.rate===null?'—':stats.rate.toFixed(1)+' %');setMetric('coverage-value',stats.coverage.toFixed(1)+' %');
  $('analysis-coverage').textContent=`${stats.analyzed} analizadas de ${stats.total}. La proporción de aplicaciones usa ${stats.applied+stats.negative} análisis concluyentes; excluye pendientes, errores y evidencia insuficiente.`;
  $('insufficient').textContent=`Evidencia insuficiente: ${stats.insufficient}.`;
  const activeCount=filterKeys.filter(key=>c[key]).length;$('status').textContent=activeCount?activeCount+' filtro'+(activeCount===1?' activo':'s activos'):'Catálogo completo';
  $('time-coverage').textContent=`${selected.filter(r=>TacnaData.publicationDate(r).day!==null).length} fechas completas en la selección. Los rangos de ejecución solo incluyen periodos documentados.`;
  renderChips(c);renderView();
}
function renderChips(c){$('active-filters').replaceChildren();const active=filterKeys.filter(key=>c[key]),advanced=active.filter(key=>$(key).closest('#advanced-filters'));$('filter-count').textContent=advanced.length?String(advanced.length):'';$('clear-filters').disabled=!active.length;for(const key of active){const input=$(key),text=input.tagName==='SELECT'?input.selectedOptions[0]?.textContent:input.value;const button=element('button',text+' ×','filter-chip');button.type='button';button.title=(input.closest('label')?.firstChild.textContent.trim()||key)+': '+text;button.setAttribute('aria-label','Quitar filtro '+button.title);button.addEventListener('click',()=>{applyFilter(key,'');$('search').focus({preventScroll:true});});$('active-filters').append(button);}}
function options(id,values,all='Todos'){
  const input=$(id),current=input.value;const unique=[...new Set(values.filter(v=>v&&v!=='not_identified'))];
  input.replaceChildren(new Option(all,''));unique.sort((a,b)=>ResearchCategories.label(a).localeCompare(ResearchCategories.label(b),'es')).forEach(value=>input.add(new Option(ResearchCategories.label(value),value)));
  input.add(new Option('Sin clasificar','__unknown'));if([...input.options].some(option=>option.value===current))input.value=current;
}
function syncFilterOptions(){
  const scoped=records.filter(r=>!$('university').value||r.universidad===$('university').value);options('faculty',scoped.map(r=>r.faculty),'Todas');
  const facultyScope=scoped.filter(r=>!$('faculty').value||($('faculty').value==='__unknown'?!r.faculty:r.faculty===$('faculty').value));options('school',facultyScope.map(r=>r.school),'Todas');options('program',facultyScope.filter(r=>!$('school').value||r.school===$('school').value).map(r=>r.program));
  options('area',scoped.flatMap(r=>r.area_codes),'Todas');options('subarea',scoped.flatMap(r=>(!$('area').value||(r.area_codes||[]).includes($('area').value))?r.subarea_codes:[]));
  for(const key of ['degree_level','document_type','purpose','approach','contribution','review_status'])options(key,scoped.map(r=>r[key]));
  suggestTopics();
}
function suggestTopics(){const term=ResearchCategories.normalize($('topic').value);$('topic-options').replaceChildren();const subjects=new Set();for(const r of records)for(const topic of r.materias_lista||[]){if(!/^https?:/i.test(topic)&&ResearchCategories.normalize(topic).includes(term))subjects.add(topic);if(subjects.size>=50)break;}[...subjects].slice(0,50).forEach(value=>$('topic-options').append(new Option(value,value)));}
function syncDateFilters(){const previousMonth=$('month').value,previousDay=$('day').value;const dates=records.filter(r=>r.anio===Number($('year').value)).map(TacnaData.publicationDate);const available=[...new Set(dates.map(r=>r.month).filter(Boolean))].sort((a,b)=>a-b);$('month').replaceChildren(new Option('Todos',''));available.forEach(value=>$('month').add(new Option(months[value-1],value)));$('month').disabled=!available.length;if(available.includes(Number(previousMonth)))$('month').value=previousMonth;const days=[...new Set(dates.filter(r=>r.month===Number($('month').value)).map(r=>r.day).filter(Boolean))].sort((a,b)=>a-b);$('day').replaceChildren(new Option('Todos',''));days.forEach(value=>$('day').add(new Option(value,value)));$('day').disabled=!days.length;if(days.includes(Number(previousDay)))$('day').value=previousDay;}
function formatDate(r){const d=TacnaData.publicationDate(r);return d.day?String(d.day).padStart(2,'0')+'/'+String(d.month).padStart(2,'0')+'/'+d.year:d.month?months[d.month-1]+' '+d.year:d.year||'Sin fecha';}
function renderCatalog(){
  $('rows').replaceChildren();$('results').textContent=number.format(selected.length)+' resultados';
  for(const r of selected.slice(page*PAGE_SIZE,(page+1)*PAGE_SIZE)){
    const card=element('article',undefined,'study-card'),top=element('div',undefined,'study-top');top.append(element('span',r.universidad,'study-university'),element('span',formatDate(r),'study-date'));card.append(top,element('h3',r.titulo),element('p',r.autores||'Sin autor','authors'));
    const tags=element('div',undefined,'study-tags');for(const text of [r.school||r.program,...(r.area_codes||[]).map(code=>ResearchCategories.areas[code])].filter(Boolean))tags.append(element('span',text,'study-tag'));card.append(tags);
    if(r.abstract){const details=element('details');details.append(element('summary','Resumen'),element('p',r.abstract));card.append(details);}
    if(r.processing_status==='completed')addEvidence(card,r);
    const foot=element('div',undefined,'study-foot'),state=r.processing_status==='error'?'error':r.application_status;
    foot.append(element('span',outcomeLabels[state],'badge '+(state==='real_application_documented'?'applied':state==='no_real_application_documented'?'negative':state==='error'?'error':'')));
    const url=TacnaData.safeLink(r.enlace);if(url){const link=element('a','Abrir investigación');link.href=url;link.target='_blank';link.rel='noopener noreferrer';foot.append(link);}card.append(foot);$('rows').append(card);
  }
  if(!selected.length)$('rows').append(element('p','No hay investigaciones para esta selección','empty-results'));
  $('page-info').textContent=selected.length?`${page*PAGE_SIZE+1}–${Math.min((page+1)*PAGE_SIZE,selected.length)} de ${number.format(selected.length)}`:'0 investigaciones';$('previous').disabled=page===0;$('next').disabled=(page+1)*PAGE_SIZE>=selected.length;
}
function addEvidence(target,r){const details=element('details'),content=element('div');details.append(element('summary','Evidencia del PDF'),content);let fetched=false;details.addEventListener('toggle',async()=>{if(!details.open||fetched)return;content.textContent='Cargando evidencia';try{if(!/^[a-f0-9]{2}$/.test(r.evidence_shard))throw new Error('No evidence');const response=await fetch(DATA_BASE+'analysis/records/'+r.evidence_shard+'.json?v='+analysisRevision,{cache:'no-store',signal:AbortSignal.timeout(30000)});if(!response.ok)throw new Error('Evidence unavailable');const payload=await response.json(),proof=payload[r.registro_id];if(!proof||proof.pdf_sha256!==r.pdf_sha256||!Array.isArray(proof.claims))throw new Error('Evidence mismatch');content.replaceChildren(element('p',proof.model+' · '+proof.analyzed_at+' · Pendiente de revisión'));for(const claim of proof.claims)content.append(element('p','Página PDF '+claim.page),element('blockquote',claim.quote));fetched=true;}catch{content.textContent='No se pudo cargar. Cierra y abre para reintentar.';}});target.append(details);}
async function fetchJSON(path,{compressed=false}={}){const useGzip=compressed&&typeof DecompressionStream==='function';const response=await fetch(DATA_BASE+path+(useGzip?'.gz':''),{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(60000)});if(!response.ok)throw new Error('HTTP '+response.status);const bytes=new Uint8Array(await response.arrayBuffer());const text=useGzip&&bytes[0]===31&&bytes[1]===139?await new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).text():new TextDecoder().decode(bytes);return JSON.parse(text);}
function rebuildRecords(){records=ResearchCategories.enrich(ResearchAnalysis.join(catalog,analysisSnapshot),academicCache);syncFilterOptions();syncDateFilters();render();}
async function load(){
  $('retry').hidden=true;$('status').textContent='Cargando investigaciones';document.body.classList.add('is-loading');$('loading-panels').hidden=false;$('content').setAttribute('aria-busy','true');
  try{
    const [model,academic]=await Promise.all([fetchJSON('modelo_web.json',{compressed:true}),fetchJSON('academic_dimensions.json',{compressed:true}).catch(()=>null)]);
    catalog=TacnaData.fromStar(model);if(!catalog.length)throw new Error('Empty catalog');academicCache=academic;loaded=true;
    $('university').replaceChildren(new Option('Todas',''));[...new Set(catalog.map(r=>r.universidad))].sort().forEach(value=>$('university').add(new Option(value,value)));
    $('year').replaceChildren(new Option('Todos',''));[...new Set(catalog.map(r=>r.anio).filter(Boolean))].sort((a,b)=>b-a).forEach(value=>$('year').add(new Option(value,value)));if(catalog.some(r=>r.anio===null))$('year').add(new Option('Sin año','desconocido'));
    $('coverage').textContent=model.cobertura.map(row=>row.universidad+': '+row.alcance).join('. ');rebuildRecords();showView(view);await refreshAnalysis();
  }catch(error){loaded=false;$('status').textContent='No se pudieron cargar los datos';$('retry').hidden=false;console.error(error);}finally{document.body.classList.remove('is-loading');$('loading-panels').hidden=true;$('content').setAttribute('aria-busy','false');$('download').disabled=!loaded;$('refresh').disabled=!loaded;}
}
async function refreshAnalysis(){
  if(!loaded||analysisBusy||document.hidden)return;analysisBusy=true;$('refresh').disabled=true;$('refresh').classList.add('is-refreshing');$('refresh').setAttribute('aria-busy','true');
  try{
    const manifest=await fetchJSON('analysis_manifest.json?t='+Math.floor(Date.now()/120000));
    if(manifest.schema_version!==1||!/^[a-f0-9]{64}$/.test(manifest.revision))throw new Error('Invalid manifest');
    const published=Date.parse(manifest.generated_at);if(!Number.isFinite(published)||published<analysisPublishedAt)throw new Error('Older publication');
    if(manifest.revision!==analysisRevision){const response=await fetch(DATA_BASE+'analysis_snapshot.json?v='+manifest.revision,{cache:'no-store',credentials:'omit',signal:AbortSignal.timeout(30000)});if(!response.ok)throw new Error('Snapshot unavailable');const bytes=await response.arrayBuffer();const hash=[...new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))].map(v=>v.toString(16).padStart(2,'0')).join('');if(hash!==manifest.revision)throw new Error('Publication changing');const snapshot=JSON.parse(new TextDecoder().decode(bytes));ResearchAnalysis.join(catalog,snapshot);analysisSnapshot=snapshot;analysisRevision=manifest.revision;analysisPublishedAt=published;rebuildRecords();}
    $('analysis-updated').textContent='Actualizado '+new Date(published).toLocaleString('es-PE',{timeZone:'America/Lima',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});$('analysis-updated').dataset.state='ready';$('refresh').title=$('analysis-updated').textContent;
  }catch(error){$('analysis-updated').textContent=analysisRevision?'Últimos datos conservados':'Sin resultados del análisis';$('analysis-updated').dataset.state='error';console.warn(error.message);}finally{analysisBusy=false;$('refresh').disabled=!loaded;$('refresh').classList.remove('is-refreshing');$('refresh').setAttribute('aria-busy','false');}
}
function downloadCSV(){const fields=['registro_id','titulo','autores','universidad','faculty','school','program','degree_level','areas','subareas','fecha_publicacion','purpose','approach','contribution','application_status','processing_status','execution_start_year','execution_end_year','enlace','academic_source','academic_mapping_source'];const quote=value=>{const text=String(value??'');return '"'+(/^[=+@-]/.test(text)?"'"+text:text).replace(/"/g,'""')+'"';};const csv=[fields.map(quote).join(','),...selected.map(row=>fields.map(key=>quote(key==='areas'?(row.area_codes||[]).map(code=>ResearchCategories.areas[code]).join('; '):key==='subareas'?(row.subarea_codes||[]).map(code=>ResearchCategories.subareas[code]).join('; '):row[key])).join(','))].join('\r\n');const url=URL.createObjectURL(new Blob(['\ufeff'+csv],{type:'text/csv;charset=utf-8'}));const link=element('a');link.href=url;link.download='investigaciones_tacna_filtradas.csv';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
for(const name of Object.keys(reports)){$('nav-'+name).title=reports[name];$('nav-'+name).addEventListener('click',()=>{showView(name);if(mobileSidebar.matches)closeSidebar();});}
document.querySelectorAll('[data-view]').forEach(button=>button.addEventListener('click',()=>showView(button.dataset.view)));
$('filters').addEventListener('submit',event=>event.preventDefault());
$('filters').addEventListener('input',event=>{if(!loaded)return;clearTimeout(searchTimer);const key=event.target.id;resetDependentFilters(key);if(['year','month'].includes(key))syncDateFilters();if(['university','faculty','school','area'].includes(key))syncFilterOptions();const update=()=>{if(key==='topic')suggestTopics();page=0;render();};if(['search','topic'].includes(key))searchTimer=setTimeout(update,180);else update();});
$('filters').addEventListener('reset',()=>{clearTimeout(searchTimer);setTimeout(()=>{page=0;syncFilterOptions();syncDateFilters();render();},0);});
$('toggle-filters').addEventListener('click',()=>{const open=$('advanced-filters').hidden;$('advanced-filters').hidden=!open;$('toggle-filters').setAttribute('aria-expanded',String(open));});
$('previous').addEventListener('click',()=>{page--;renderCatalog();});$('next').addEventListener('click',()=>{page++;renderCatalog();});$('time-unit').addEventListener('change',renderView);
$('retry').addEventListener('click',load);$('refresh').addEventListener('click',refreshAnalysis);$('download').addEventListener('click',downloadCSV);
$('open-info').addEventListener('click',()=>$('info-dialog').showModal());$('close-info').addEventListener('click',()=>$('info-dialog').close());
$('info-dialog').addEventListener('click',event=>{const bounds=event.currentTarget.getBoundingClientRect();if(event.target===event.currentTarget&&(event.clientX<bounds.left||event.clientX>bounds.right||event.clientY<bounds.top||event.clientY>bounds.bottom))event.currentTarget.close();});
const mobileSidebar=matchMedia('(max-width:620px)');
let sidebarCollapsed=false,sidebarMobileOpen=false;
try{sidebarCollapsed=localStorage.getItem('research-sidebar-collapsed')==='true';}catch{}
function syncSidebar(){const mobile=mobileSidebar.matches;document.body.classList.toggle('sidebar-collapsed',!mobile&&sidebarCollapsed);document.body.classList.toggle('sidebar-open',mobile&&sidebarMobileOpen);$('sidebar-overlay').hidden=!mobile||!sidebarMobileOpen;$('sidebar').inert=mobile&&!sidebarMobileOpen;$('content').inert=mobile&&sidebarMobileOpen;if(mobile)$('sidebar').setAttribute('aria-hidden',String(!sidebarMobileOpen));else $('sidebar').removeAttribute('aria-hidden');const expanded=mobile?sidebarMobileOpen:!sidebarCollapsed;$('toggle-sidebar').setAttribute('aria-expanded',String(expanded));$('toggle-sidebar').setAttribute('aria-label',expanded?'Contraer navegación':'Abrir navegación');}
function closeSidebar(){sidebarMobileOpen=false;syncSidebar();$('toggle-sidebar').focus();}
$('toggle-sidebar').addEventListener('click',()=>{if(mobileSidebar.matches){sidebarMobileOpen=!sidebarMobileOpen;syncSidebar();if(sidebarMobileOpen)$('sidebar-close').focus();}else{sidebarCollapsed=!sidebarCollapsed;try{localStorage.setItem('research-sidebar-collapsed',String(sidebarCollapsed));}catch{}syncSidebar();}});
$('sidebar-close').addEventListener('click',closeSidebar);$('sidebar-overlay').addEventListener('click',closeSidebar);
mobileSidebar.addEventListener('change',()=>{sidebarMobileOpen=false;syncSidebar();});
document.addEventListener('keydown',event=>{if($('info-dialog').open)return;if(event.key==='Escape'&&sidebarMobileOpen){event.preventDefault();closeSidebar();}if(event.key==='Tab'&&sidebarMobileOpen){const items=[...$('sidebar').querySelectorAll('a,button')].filter(el=>el.getClientRects().length&&!el.disabled),first=items[0],last=items.at(-1);if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}}});
syncSidebar();
document.addEventListener('visibilitychange',()=>{if(!document.hidden)refreshAnalysis();});setInterval(refreshAnalysis,120000);
load();
