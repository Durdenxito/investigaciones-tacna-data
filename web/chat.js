(function () {
  'use strict';
  if (document.documentElement.dataset.localChat !== 'true') return;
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
    byId('chat-status').textContent = value ? 'Consultando los datos y el modelo local…' : 'Las consultas de investigación usan el modelo local.';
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
    if (stats) {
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
    if (!cited.size && !(payload.report.warnings || []).length && !payload.report.plan) { messages.append(article); scrollToLatest(); return; }
    const details = node('details'), list = node('ul', undefined, 'chat-sources');
    details.append(node('summary', cited.size ? 'Fuentes y alcance (' + cited.size + ')' : 'Alcance de la consulta'));
    if (payload.report.plan) {
      const labels = {university:'Universidad',faculty_contains:'Facultad',school_contains:'Escuela',program_contains:'Programa',publication_from:'Publicación desde',publication_to:'Publicación hasta',execution_from:'Ejecución desde',execution_to:'Ejecución hasta',application_status:'Resultado',processing_status:'Procesamiento',purpose:'Finalidad',approach:'Enfoque',contribution:'Aporte',categorization_status:'Categorización',degree_level:'Nivel académico',record_ids:'Investigaciones'};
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
  async function sendQuestion(question) {
    if (pending || !question.trim()) return;
    const welcome = byId('chat-welcome'); if (welcome) welcome.remove();
    messages.append(node('p', question, 'chat-bubble user'));
    byId('chat-question').value = ''; setPending(true);
    const waiting = node('p', 'Preparando la respuesta…', 'chat-waiting'); messages.append(waiting); scrollToLatest();
    try {
      const response = await fetch('/api/chat', {method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({question, session_id: sessionId})});
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || 'No se pudo consultar el asistente.');
      waiting.remove(); addAnswer(payload); sessionId = payload.session_id;
    } catch (error) {
      waiting.remove(); messages.append(node('p', error.message || 'No se pudo conectar con el servidor local.', 'chat-bubble chat-error'));
      byId('chat-question').value = question; scrollToLatest();
    } finally { setPending(false); if (dialog.open) byId('chat-question').focus(); }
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
  fetch('/api/chat/status').then(response => { if (!response.ok) throw new Error(); return response.json(); }).then(status => {
    if (!status.available) return;
    byId('chat-context').textContent = 'Local · ' + number.format(status.analyzed) + ' tesis analizadas';
    byId('chat-toggle').hidden = false;
  }).catch(() => {});
})();
