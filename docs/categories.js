(function(root) {
  'use strict';
  const areas = {'1':'Ciencias naturales','2':'Ingeniería y tecnología','3':'Ciencias médicas y de la salud','4':'Ciencias agrícolas','5':'Ciencias sociales','6':'Humanidades'};
  const subareas = {
    '1.01':'Matemáticas','1.02':'Computación y ciencias de la información','1.03':'Ciencias físicas','1.04':'Ciencias químicas','1.05':'Ciencias de la Tierra y medioambiente','1.06':'Ciencias biológicas','1.07':'Otras ciencias naturales',
    '2.01':'Ingeniería civil','2.02':'Ingeniería eléctrica, electrónica e informática','2.03':'Ingeniería mecánica','2.04':'Ingeniería química','2.05':'Ingeniería de materiales','2.06':'Ingeniería médica','2.07':'Ingeniería ambiental','2.08':'Biotecnología ambiental','2.09':'Biotecnología industrial','2.10':'Nanotecnología','2.11':'Otras ingenierías y tecnologías',
    '3.01':'Medicina básica','3.02':'Medicina clínica','3.03':'Ciencias de la salud','3.04':'Biotecnología médica','3.05':'Otras ciencias médicas',
    '4.01':'Agricultura, silvicultura y pesca','4.02':'Ciencias animales y lechería','4.03':'Ciencias veterinarias','4.04':'Biotecnología agrícola','4.05':'Otras ciencias agrícolas',
    '5.01':'Psicología','5.02':'Economía y negocios','5.03':'Ciencias de la educación','5.04':'Sociología','5.05':'Derecho','5.06':'Ciencias políticas','5.07':'Geografía social y económica','5.08':'Periodismo y comunicaciones','5.09':'Otras ciencias sociales',
    '6.01':'Historia y arqueología','6.02':'Lengua y literatura','6.03':'Filosofía, ética y religión','6.04':'Arte','6.05':'Otras humanidades'};
  const display = {undergraduate:'Pregrado',masters:'Maestría',doctorate:'Doctorado',specialization:'Segunda especialidad',basic:'Básica',applied:'Aplicada',quantitative:'Cuantitativo',qualitative:'Cualitativo',mixed:'Mixto',diagnosis:'Diagnóstico',improvement_proposal:'Propuesta de mejora',software:'Software',predictive_model:'Modelo predictivo',prototype:'Prototipo',intervention_evaluation:'Evaluación de intervención',other:'Otro aporte',pending:'Pendiente de revisión',not_reviewed:'Sin revisión',conflicting_evidence:'Evidencia contradictoria'};
  const unknown = 'Sin clasificar';
  const normalize = value => String(value||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/\s+/g,' ').trim();
  const label = value => !value || value === 'not_identified' ? unknown : display[value] || areas[value] || subareas[value] || value;
  function classify(record) {
    const codes = new Set();
    for (const subject of record.materias_lista || []) {
      const match = /^https?:\/\/purl\.org\/pe-repo\/ocde\/ford#([1-6])\.(\d{1,2})(?:\.(\d{1,2}))?\/?$/i.exec(subject.trim());
      if (match) codes.add(match[1]+'.'+match[2].padStart(2,'0')+(match[3] ? '.'+match[3].padStart(2,'0') : ''));
    }
    return {...record, area_codes:[...new Set([...codes].map(c=>c[0]))], subarea_codes:[...new Set([...codes].map(c=>c.slice(0,4)).filter(c=>subareas[c]))], discipline_codes:[...codes]};
  }
  function enrich(records, cache) {
    if (cache && (cache.schema_version !== 1 || !cache.records || typeof cache.records !== 'object')) throw new Error('Invalid academic metadata');
    return records.map(record => {
      const source = cache?.records[record.registro_id];
      const academic = source?.dimensions || {};
      const safe = Object.fromEntries(Object.entries(academic).filter(([key,value])=>['faculty','school','program','degree_level','academic_source','academic_status','academic_mapping_source'].includes(key) && typeof value === 'string'));
      const types = source?.document_types || [];
      const type = types.some(t=>/bachelorThesis$/.test(t)) ? 'Tesis de pregrado' : types.some(t=>/masterThesis$/.test(t)) ? 'Tesis de maestría' : types.some(t=>/doctoralThesis$/.test(t)) ? 'Tesis doctoral' : '';
      return classify({...record,...safe,document_type:type});
    });
  }
  function filter(records, criteria) {
    return records.filter(r=>['area','subarea'].every(key=>!criteria[key] || (criteria[key]==='__unknown' ? !(r[key+'_codes']||[]).length : (r[key+'_codes']||[]).includes(criteria[key]))) && (!criteria.document_type || (criteria.document_type==='__unknown' ? !r.document_type : r.document_type===criteria.document_type)));
  }
  function groups(records, key, includeUnknown=true) {
    const result = new Map();
    for (const record of records) {
      let values = key === 'area' || key === 'subarea' ? record[key+'_codes'] || [] : [record[key]];
      values = [...new Set(values.filter(v=>v && v!=='not_identified'))];
      if (!values.length && includeUnknown) values=['__unknown'];
      for (const value of values) {
        const id = key==='area'||key==='subarea' ? value : normalize(value);
        if (!result.has(id)) result.set(id,{value,label:value==='__unknown' ? unknown : label(value),count:0,records:[]});
        const group=result.get(id);group.count++;group.records.push(record);
      }
    }
    return [...result.values()].sort((a,b)=>b.count-a.count || a.label.localeCompare(b.label,'es'));
  }
  const api={areas,subareas,label,normalize,classify,enrich,filter,groups,unknown};
  if (typeof module!=='undefined' && module.exports) module.exports=api;else root.ResearchCategories=api;
})(globalThis);
