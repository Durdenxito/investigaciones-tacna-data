(function(root) {
  'use strict';
  const labels = {real_application_documented:'Aplicación real documentada', no_real_application_documented:'Sin aplicación documentada en la evidencia revisada', insufficient_evidence:'Evidencia insuficiente', not_analyzed:'Pendiente de análisis', error:'Error de lectura o procesamiento'};
  function join(records, payload) {
    if (!payload || payload.schema_version !== 1 || !Array.isArray(payload.records)) throw new Error('Invalid analysis snapshot');
    const index = new Map();
    for (const row of payload.records) {
      if (!row || typeof row.record_id !== 'string' || index.has(row.record_id) || !['pending','completed','error'].includes(row.processing_status) || !Object.hasOwn(labels, row.application_status) || (row.processing_status !== 'completed' ? row.application_status !== 'not_analyzed' : !['real_application_documented','no_real_application_documented','insufficient_evidence'].includes(row.application_status))) throw new Error('Invalid analysis record');
      index.set(row.record_id, row);
    }
    const fields = ['record_id','processing_status','application_status','faculty','school','program','degree_level','purpose','approach','contribution','execution_start_year','execution_end_year','academic_status','academic_source','academic_mapping_source','review_status','model','analyzed_at','pdf_sha256','analysis_policy','stale','evidence_shard','catalog_revision','categorization_status','categorized_at','categorization_signature'];
    return records.map(record => ({...record, processing_status:'pending', application_status:'not_analyzed', categorization_status:'not_attempted', ...Object.fromEntries(Object.entries(index.get(record.registro_id) || {}).filter(([key]) => fields.includes(key)))}));
  }
  function filter(records, criteria) {
    const textKeys = ['faculty','school','program','degree_level','purpose','approach','contribution','processing_status','review_status','categorization_status'];
    return records.filter(r => {
      if (criteria.application && (criteria.application === 'error' ? r.processing_status !== 'error' : r.application_status !== criteria.application || r.processing_status === 'error')) return false;
      if (textKeys.some(k => criteria[k] && (criteria[k] === '__unknown' ? !!r[k] && r[k] !== 'not_identified' : r[k] !== criteria[k]))) return false;
      if (criteria.topic && !(r.materias_lista || []).some(value => value.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().includes(criteria.topic.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase()))) return false;
      if (criteria.publication_from && (!r.anio || r.anio < Number(criteria.publication_from))) return false;
      if (criteria.publication_to && (!r.anio || r.anio > Number(criteria.publication_to))) return false;
      if (criteria.execution_from || criteria.execution_to) {
        const start = Number(r.execution_start_year), end = Number(r.execution_end_year);
        if (!start || !end || (criteria.execution_from && end < Number(criteria.execution_from)) || (criteria.execution_to && start > Number(criteria.execution_to))) return false;
      }
      return true;
    });
  }
  function stats(records) {
    const count = status => records.filter(r => r.processing_status === 'completed' && r.application_status === status).length;
    const applied = count('real_application_documented'), negative = count('no_real_application_documented'), insufficient = count('insufficient_evidence');
    const analyzed = applied + negative + insufficient, pending = records.filter(r => r.processing_status === 'pending').length, errors = records.filter(r => r.processing_status === 'error').length;
    return {total:records.length, analyzed, applied, negative, insufficient, pending, errors,
      coverage:records.length ? analyzed / records.length * 100 : 0, rate:applied + negative ? applied / (applied + negative) * 100 : null};
  }
  const api = {join, filter, stats, labels};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.ResearchAnalysis = api;
})(globalThis);
