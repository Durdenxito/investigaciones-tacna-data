(function () {
  'use strict';
  if (document.documentElement.dataset.localChat !== 'true' && !location.hostname.endsWith('.azurestaticapps.net')) return;
  const byId = id => document.getElementById(id);
  const dialog = byId('research-chat'), messages = byId('chat-messages');
  const number = new Intl.NumberFormat('es-PE');
  let sessionId = null, pending = false, progressTimer, startedAt = 0, phase = 'planning';
  function node(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = String(text);
    if (className) el.className = className;
    return el;
  }
  function scrollToLatest() { messages.scrollTop = messages.scrollHeight; }
  function setPending(value) {
    clearInterval(progressTimer);
    pending = value;
    byId('chat-send').disabled = value;
    byId('chat-reset').disabled = value;
    byId('chat-question').readOnly = value;
    byId('chat-status').textContent = value ? 'Consultando los datos…' : 'Las consultas de investigación usan el asistente.';
    byId('chat-form').setAttribute('aria-busy', String(value));
    if (value) {
      startedAt = Date.now(); phase = 'planning';
      const labels = {planning: 'Preparando la consulta', retrieving: 'Buscando investigaciones y evidencias', answering: 'Redactando la respuesta', idle: 'Preparando la consulta'};
      progressTimer = setInterval(() => {
        const elapsed = Math.round((Date.now() - startedAt) / 1000);
        byId('chat-status').textContent = (labels[phase] || 'Procesando la pregunta') + ' · ' + elapsed + ' s';
        const waiting = messages.querySelector('.chat-waiting');
        if (waiting) waiting.textContent = labels[phase] || 'Procesando la pregunta';
        if (elapsed % 2 === 0) fetch('/api/chat/status').then(r => r.json()).then(status => { if (pending) phase = status.phase; }).catch(() => {});
      }, 1000);
    }
  }
  function addSource(list, key, source) {
    const item = node('li'), heading = node('strong', '[' + key + '] ');
    item.append(heading);
    if (source.kind === 'evidence' || source.kind === 'metadata') {
      const validId = /^hdl:20\.500\.(12510|12969)\/\d+$/.test(source.record_id);
      const title = node(validId ? 'a' : 'span', source.title || source.record_id);
      if (validId) { title.href = 'https://hdl.handle.net/' + source.record_id.slice(4); title.target = '_blank'; title.rel = 'noopener noreferrer'; }
      item.append(title);
      if (source.kind === 'evidence') item.append(node('p', 'Página PDF ' + source.page), node('blockquote', source.quote));
      else item.append(node('p', 'Metadatos del catálogo.'));
    } else if (source.kind === 'year_distribution') {
      item.append(node('span', 'Publicaciones por año dentro de la selección: ' + Object.entries(source.counts || {}).map(([year,count]) => year + ': ' + count).join('; ') + '.'));
    } else if (source.kind === 'group') {
      item.append(node('span', source.label + ': ' + source.analyzed + ' analizadas, ' + source.real_application + ' con aplicación documentada.'));
    } else {
      item.append(node('span', 'Cálculo sobre ' + source.total_catalog + ' investigaciones de la población filtrada.'));
    }
    list.append(item);
  }
  function addAnswer(payload) {
    if (!Array.isArray(payload.statements) || !payload.report || !payload.sources) throw new Error('El servidor devolvió una respuesta incompleta.');
    const article = node('article', undefined, 'chat-bubble assistant'), stats = payload.report.statistics;
    article.append(node('span', 'Asistente', 'chat-speaker'));
    if (stats && payload.report.selected_count !== 0) {
      const summary = node('div', undefined, 'chat-stats');
      summary.append(node('span', number.format(stats.analyzed) + ' analizadas'), node('span', number.format(stats.real_application) + ' con aplicación documentada'));
      article.append(summary);
    }
    const cited = new Set();
    for (const statement of payload.statements) {
      if (typeof statement.text !== 'string' || !Array.isArray(statement.source_ids)) throw new Error('Referencia de respuesta no válida.');
      const p = node('p', statement.text);
      for (const key of statement.source_ids) {
        if (!Object.hasOwn(payload.sources, key)) throw new Error('La respuesta contiene una fuente desconocida.');
        cited.add(key); p.append(node('span', ' [' + key + ']', 'chat-reference'));
      }
      article.append(p);
    }
    if (payload.kind === 'clarification' && Array.isArray(payload.choices)) {
      const choices = node('div', undefined, 'chat-clarifications');
      for (const choice of payload.choices.slice(0, Math.min(payload.choice_limit || 4, 8))) {
        if (typeof choice.label !== 'string' || typeof choice.question !== 'string') continue;
        const button = node('button', choice.label);
        button.type = 'button';
        button.addEventListener('click', () => { if (!pending) { choices.querySelectorAll('button').forEach(b => b.disabled = true); sendQuestion(choice.question); } });
        choices.append(button);
      }
      article.append(choices);
    }
    const documents = Array.isArray(payload.report.documents) ? payload.report.documents : [];
    if (documents.length) {
      const page = payload.report.page || {offset:0};
      article.append(node('h3', 'Tesis para explorar · ' + (page.offset + 1) + '–' + (page.offset + documents.length) + ' de ' + payload.report.selected_count));
      for (const document of documents) {
        if (!/^hdl:20\.500\.(12510|12969)\/\d+$/.test(document.record_id)) continue;
        const card = node('section', undefined, 'chat-thesis');
        const title = node('a', document.title || 'Abrir tesis');
        title.href = 'https://hdl.handle.net/' + document.record_id.slice(4);
        title.target = '_blank'; title.rel = 'noopener noreferrer';
        const heading = node('h4'); heading.append(title); card.append(heading);
        card.append(node('p', [document.university, document.publication_year || 'Publicación sin año', document.faculty, document.program].filter(Boolean).join(' · ')));
        if (document.abstract) card.append(node('p', 'Resumen del repositorio (extracto): ' + document.abstract));
        const labels = {real_application_documented:'Aplicación documentada en el análisis guardado',no_real_application_documented:'Sin aplicación documentada en el análisis guardado',insufficient_evidence:'Evidencia insuficiente',not_analyzed:'Análisis pendiente'};
        card.append(node('small', labels[document.application_status] || 'Sin resultado de análisis disponible'));
        const more = node('button','Ver detalles de esta tesis');more.type='button';
        more.addEventListener('click',() => { if (!pending) sendQuestion('Ver tesis ' + document.record_id); });
        card.append(more);
        const evidence = Object.entries(payload.report.evidence || {}).filter(([,source]) => source.record_id === document.record_id);
        if (evidence.length) {
          const details = node('details'), list = node('ul',undefined,'chat-sources');
          details.append(node('summary','Ver fragmentos y páginas guardados'));
          for (const [key,source] of evidence.slice(0,2)) addSource(list,key,{...source,kind:'evidence'});
          details.append(list);card.append(details);
        }
        article.append(card);
      }
    }
    if (Array.isArray(payload.suggestions) && payload.suggestions.length) {
      article.append(node('p','¿Qué quieres explorar ahora?'));
      const actions = node('div',undefined,'chat-clarifications');
      for (const suggestion of payload.suggestions.slice(0,4)) {
        if (typeof suggestion.label !== 'string' || typeof suggestion.question !== 'string') continue;
        const button = node('button',suggestion.label); button.type='button';
        button.addEventListener('click',() => { if (!pending) sendQuestion(suggestion.question); });
        actions.append(button);
      }
      article.append(actions);
    }
    if (payload.execution === 'direct' && stats) article.append(node('small', 'Cálculo directo sobre los datos publicados.'));
    if (!cited.size && !(payload.report.warnings || []).length && !payload.report.plan) { messages.append(article); scrollToLatest(); return; }
    const details = node('details'), list = node('ul', undefined, 'chat-sources');
    details.append(node('summary', cited.size ? 'Fuentes y alcance (' + cited.size + ')' : 'Alcance de la consulta'));
    if (payload.report.plan) {
      const labels = {university:'Universidad',faculty_contains:'Facultad',school_contains:'Escuela',program_contains:'Programa',program_names:'Carreras o programas',publication_years:'Años de publicación',publication_from:'Publicación desde',publication_to:'Publicación hasta',execution_from:'Ejecución desde',execution_to:'Ejecución hasta',application_status:'Resultado',processing_status:'Procesamiento',purpose:'Finalidad',approach:'Enfoque',contribution:'Aporte',categorization_status:'Categorización',degree_level:'Nivel académico',record_ids:'Investigaciones'};
      const scope = node('div', undefined, 'chat-query-scope');
      scope.append(node('p', payload.report.plan.scope === 'catalog' ? 'Base: catálogo completo.' : 'Base: investigaciones analizadas.'));
      for (const [key, value] of Object.entries(payload.report.plan.filters || {})) {
        const values = Array.isArray(value) ? value : [value];
        const text = Array.isArray(value) ? values.map(v => Object.hasOwn(ResearchAnalysis.labels, v) ? ResearchAnalysis.labels[v] : ResearchCategories.label(String(v))).join(', ') : String(value);
        scope.append(node('p', (labels[key] || key) + ': ' + text));
      }
      if (payload.report.plan.text_query) scope.append(node('p', 'Búsqueda: ' + payload.report.plan.text_query));
      details.append(scope);
    }
    for (const key of cited) addSource(list, key, payload.sources[key]);
    details.append(list);
    for (const warning of payload.report.warnings || []) details.append(node('p', warning));
    article.append(details); messages.append(article); scrollToLatest();
  }
  async function requestChat(url, options = {}) {
    const response = await fetch(url, {...options, signal:options.signal || AbortSignal.timeout(6000)});
    return {response, payload:await response.json()};
  }
  function budgetReply(question) {
    const text = 'Para afinar la búsqueda, ¿qué tema o problema quieres priorizar? Conservaremos los criterios que ya indicaste; si no elegiste universidad, incluiremos UPT y UNJBG.';
    return {kind:'clarification',execution:'guided_discovery',statements:[{text,source_ids:[]}],report:{statistics:null,warnings:[]},sources:{},choices:[{label:'Definir tema o problema',question:'Guiar por tema: '+question},{label:'Elegir año de publicación',question:'Guiar por ano: '+question}]};
  }
  async function sendQuestion(question) {
    if (pending || !question.trim()) return;
    messages.querySelectorAll('.chat-clarifications button').forEach(button => { button.disabled = true; });
    const welcome = byId('chat-welcome'); if (welcome) welcome.remove();
    messages.append(node('p', question, 'chat-bubble user'));
    byId('chat-question').value = ''; setPending(true);
    const waiting = node('p', 'Preparando la respuesta…', 'chat-waiting'); messages.append(waiting); scrollToLatest();
    const controller = new AbortController();
    const deadline = Date.now() + 8000;
    const budgetTimer = setTimeout(() => controller.abort(), 8000);
    try {
      let {response, payload} = await requestChat('/api/chat', {method: 'POST', signal:controller.signal, headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({question, session_id: sessionId})});
      while (response.status === 202 && Date.now() < deadline) {
        const taskId = payload.task_id;
        if (!taskId) throw new Error('La consulta no tiene identificador.');
        do {
          await new Promise((resolve,reject) => { const timer=setTimeout(resolve,350); controller.signal.addEventListener('abort',()=>{ clearTimeout(timer); reject(new DOMException('Budget exceeded','AbortError')); },{once:true}); });
          const result = await requestChat('/api/chat/result?id=' + encodeURIComponent(taskId), {signal:controller.signal});
          response = result.response; payload = result.payload;
        } while (response.status === 202 && Date.now() < deadline);
      }
      if (response.status === 202) throw new Error('La consulta sigue en proceso. Inténtalo de nuevo más tarde.');
      if (!response.ok) throw new Error(payload.error || 'No se pudo consultar el asistente.');
      waiting.remove(); addAnswer(payload); if (payload.session_id) sessionId = payload.session_id;
    } catch (error) {
      waiting.remove();
      if (Date.now() >= deadline || controller.signal.aborted || error.name === 'AbortError' || error.name === 'TimeoutError' || /iniciando/.test(error.message || '')) addAnswer(budgetReply(question));
      else messages.append(node('p', error.message || 'No se pudo conectar con el asistente.', 'chat-bubble chat-error'));
      byId('chat-question').value = question; scrollToLatest();
    } finally { clearTimeout(budgetTimer); controller.abort(); setPending(false); if (dialog.open) byId('chat-question').focus(); }
  }
  byId('chat-toggle').addEventListener('click', () => { dialog.showModal(); byId('chat-question').focus(); scrollToLatest(); });
  byId('chat-close').addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => byId('chat-toggle').focus());
  byId('chat-reset').addEventListener('click', () => {
    if (pending) return;
    sessionId = null; messages.replaceChildren(node('p', 'Nueva conversación. ¿Qué quieres consultar?', 'chat-bubble assistant'));
    byId('chat-question').value = ''; byId('chat-question').focus();
  });
  byId('chat-form').addEventListener('submit', event => { event.preventDefault(); sendQuestion(byId('chat-question').value.trim()); });
  byId('chat-question').addEventListener('keydown', event => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) { event.preventDefault(); byId('chat-form').requestSubmit(); }
  });
  dialog.querySelectorAll('[data-question]').forEach(button => button.addEventListener('click', () => sendQuestion(button.dataset.question)));
  byId('chat-toggle').hidden = false;
  requestChat('/api/chat/status').then(({response,payload}) => { if (!response.ok) throw new Error(); return payload; }).then(status => {
    if (!status.available) return;
    byId('chat-context').textContent = 'Asistente · ' + number.format(status.analyzed) + ' tesis analizadas';
    byId('chat-toggle').hidden = false;
  }).catch(() => {});
})();
