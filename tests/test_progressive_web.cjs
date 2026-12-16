const assert = require('node:assert/strict');
const analysis = require('../web/analysis.js');
const base = [1,2,3,4,5].map(n=>({registro_id:String(n),anio:2024,materias_lista:['Agua'],madurez_id:'produccion'}));
const snapshot = {schema_version:1,records:[
  {record_id:'1',processing_status:'completed',application_status:'real_application_documented',faculty:'Ingeniería',school:'Sistemas',execution_start_year:'2021',execution_end_year:'2022'},
  {record_id:'2',processing_status:'completed',application_status:'no_real_application_documented'},
  {record_id:'3',processing_status:'completed',application_status:'insufficient_evidence'},
  {record_id:'4',processing_status:'error',application_status:'not_analyzed'}
]};
const rows=analysis.join(base,snapshot),stats=analysis.stats(rows);
assert.equal(stats.applied,1);assert.equal(stats.analyzed,3);assert.equal(stats.pending,1);assert.equal(stats.errors,1);assert.equal(stats.insufficient,1);assert.equal(stats.rate,50);assert.equal(stats.coverage,60);
assert.equal(analysis.stats(analysis.join(base,{schema_version:1,records:[]})).applied,0);
assert.equal(analysis.stats([]).rate,null);
assert.equal(analysis.filter(rows,{faculty:'Ingeniería',school:'Sistemas',execution_from:2022,execution_to:2023}).length,1);
assert.equal(analysis.filter(rows,{execution_from:2023}).length,0);
assert.equal(analysis.filter(rows,{faculty:'__unknown'}).length,4);
assert.equal(analysis.filter(rows,{publication_from:2025}).length,0);
assert.equal(analysis.filter(rows,{application:'error'}).length,1);
assert.equal(analysis.filter(rows,{application:'not_analyzed'}).length,1);
assert.equal(analysis.filter(rows,{categorization_status:'not_attempted'}).length,5);
assert.throws(()=>analysis.join(base,{...snapshot,records:[...snapshot.records,snapshot.records[0]]}));
assert.throws(()=>analysis.join(base,{schema_version:1,records:[{record_id:'1',processing_status:'completed',application_status:'not_analyzed'}]}));
assert.equal(analysis.join(base,{schema_version:1,records:[{...snapshot.records[0],titulo:'Overwritten',enlace:'bad-link'}]})[0].titulo,undefined);
console.log('OK: progressive coverage, safe pending/error states, academic and execution-period filters.');
