"""Bounded, parameterized catalog queries. No model-generated SQL is executed."""
from collections import Counter
import re

from research_data_store import APPLICATION_STATES, normalize

GROUP_FIELDS = ('university', 'faculty', 'school', 'program', 'publication_year', 'purpose',
                'approach', 'contribution', 'application_status', 'categorization_status', 'processing_status', 'degree_level')
EXACT_FILTERS = {
    'university': ('UNJBG', 'UPT'),
    'application_status': (*APPLICATION_STATES, 'not_analyzed'),
    'purpose': ('basic', 'applied', 'not_identified'),
    'approach': ('quantitative', 'qualitative', 'mixed', 'not_identified'),
    'contribution': ('diagnosis', 'improvement_proposal', 'software', 'predictive_model', 'prototype',
                     'intervention_evaluation', 'other', 'not_identified'),
    'categorization_status': ('not_attempted', 'completed', 'error'),
    'processing_status': ('pending', 'completed', 'error'),
    'degree_level': ('undergraduate', 'masters', 'doctorate', 'specialization', 'not_identified'),
}
TEXT_FILTERS = {'faculty_contains': 'faculty', 'school_contains': 'school', 'program_contains': 'program'}
YEAR_FILTERS = {'publication_from': ('publication_year', '>='), 'publication_to': ('publication_year', '<='),
                'execution_from': ('execution_start_year', '>='), 'execution_to': ('execution_end_year', '<=')}
FILTER_NAMES = set(EXACT_FILTERS) | set(TEXT_FILTERS) | set(YEAR_FILTERS) | {'record_ids','program_names','publication_years'}


def validate_plan(plan):
    if not isinstance(plan, dict) or set(plan) != {'intent', 'scope', 'filters', 'group_by', 'text_query', 'limit'}:
        raise ValueError('La consulta debe contener exactamente intent, scope, filters, group_by, text_query y limit')
    if plan['intent'] not in ('statistics', 'search', 'compare', 'explain') or plan['scope'] not in ('analyzed', 'catalog'):
        raise ValueError('Operacion o alcance no permitido')
    if plan['group_by'] is not None and plan['group_by'] not in GROUP_FIELDS:
        raise ValueError('Agrupacion no permitida')
    if type(plan['limit']) is not int or not 1 <= plan['limit'] <= 12:
        raise ValueError('El limite debe estar entre 1 y 12')
    if not isinstance(plan['text_query'], str) or len(plan['text_query']) > 200:
        raise ValueError('Busqueda textual invalida')
    filters = plan['filters']
    if not isinstance(filters, dict) or not set(filters) <= FILTER_NAMES:
        raise ValueError('Filtro no permitido')
    for key, value in filters.items():
        if key in EXACT_FILTERS:
            if not isinstance(value, list) or not value or any(v not in EXACT_FILTERS[key] for v in value):
                raise ValueError('Valores invalidos en ' + key)
        elif key == 'publication_years':
            if not isinstance(value,list) or not 1<=len(value)<=60 or any(type(v) is not int or not 1900<=v<=2100 for v in value):
                raise ValueError('Años de publicación inválidos')
        elif key == 'program_names':
            if not isinstance(value,list) or not 1<=len(value)<=100 or any(not isinstance(v,str) or not 1<=len(v.strip())<=160 for v in value):
                raise ValueError('Programas académicos inválidos')
        elif key == 'record_ids':
            if not isinstance(value, list) or not 1 <= len(value) <= 12 or any(
                    not isinstance(v, str) or not re.fullmatch(r'hdl:20\.500\.(?:12510|12969)/\d+', v) for v in value):
                raise ValueError('Identificadores invalidos')
        elif key in YEAR_FILTERS:
            if type(value) is not int or not 1900 <= value <= 2100:
                raise ValueError('Anio invalido')
        elif not isinstance(value, str) or not 1 <= len(value.strip()) <= 160:
            raise ValueError('Filtro textual invalido')
    for prefix in ('publication', 'execution'):
        if filters.get(prefix + '_from', 0) > filters.get(prefix + '_to', 9999):
            raise ValueError('El intervalo de fechas esta invertido')
    return plan


def plan_schema(allowed_record_ids=None, allow_execution=True, publication_years=None, require_evidence=False):
    properties = {key: {'type': 'array', 'items': {'type': 'string', 'enum': list(values)}, 'minItems': 1,
                        'maxItems': len(values), 'uniqueItems': True}
                  for key, values in EXACT_FILTERS.items()}
    properties.update({key: {'type': 'string', 'minLength': 1, 'maxLength': 160} for key in TEXT_FILTERS})
    properties.update({key: {'type': 'integer', 'minimum': 1900, 'maximum': 2100} for key in YEAR_FILTERS})
    if not allow_execution:
        for key in ('execution_from', 'execution_to'):
            properties.pop(key)
    if publication_years is not None:
        for key in ('publication_from', 'publication_to'):
            if publication_years:
                properties[key]['enum'] = sorted(publication_years)
            else:
                properties.pop(key)
    if allowed_record_ids is None or allowed_record_ids:
        item = {'type': 'string', 'pattern': '^hdl:20\\.500\\.(12510|12969)/[0-9]+$'}
        if allowed_record_ids is not None:
            item['enum'] = sorted(allowed_record_ids)
        properties['record_ids'] = {'type': 'array', 'items': item, 'minItems': 1, 'maxItems': 12}
    return {'type': 'object', 'additionalProperties': False, 'properties': {
        'intent': {'type': 'string', 'enum': ['search', 'explain'] if require_evidence else ['statistics', 'search', 'compare', 'explain']},
        'scope': {'type': 'string', 'enum': ['analyzed', 'catalog']},
        'filters': {'type': 'object', 'additionalProperties': False, 'properties': properties},
        'group_by': {'enum': [None, *GROUP_FIELDS]}, 'text_query': {'type': 'string', 'maxLength': 200},
        'limit': {'type': 'integer', 'minimum': 1, 'maximum': 12}},
        'required': ['intent', 'scope', 'filters', 'group_by', 'text_query', 'limit']}


def statistics(rows):
    states = Counter(row['application_status'] for row in rows)
    positive = states['real_application_documented']
    negative = states['no_real_application_documented']
    analyzed = sum(states[key] for key in APPLICATION_STATES)
    return {'total_catalog': len(rows), 'analyzed': analyzed,
            'pending': sum(row['processing_status'] == 'pending' for row in rows),
            'errors': sum(row['processing_status'] == 'error' for row in rows),
            'real_application': positive, 'no_real_application': negative,
            'insufficient_evidence': states['insufficient_evidence'], 'conclusive': positive + negative,
            'application_rate_pct': round(100 * positive / (positive + negative), 2) if positive + negative else None,
            'analysis_coverage_pct': round(100 * analyzed / len(rows), 2) if rows else None,
            'methodology_completed': sum(row['categorization_status'] == 'completed' for row in rows)}


class ResearchQueryService:
    def __init__(self, store):
        self.store = store

    def execute(self, plan, offset=0):
        validate_plan(plan)
        if type(offset) is not int or not 0 <= offset <= 100000:
            raise ValueError('Página no válida')
        clauses, values = [], []
        # Coverage and rates describe the metadata-filtered population, before an outcome/scope selection.
        selection_filters = {}
        for key, value in plan['filters'].items():
            if key in ('application_status', 'processing_status'):
                selection_filters[key] = value
            elif key == 'publication_years':
                clauses.append('publication_year IN ('+', '.join('?' for _ in value)+')')
                values.extend(value)
            elif key == 'program_names':
                clauses.append('normalized(program) IN ('+', '.join('?' for _ in value)+')')
                values.extend(normalize(v) for v in value)
            elif key in EXACT_FILTERS or key == 'record_ids':
                column = 'record_id' if key == 'record_ids' else key
                clauses.append(column + ' IN (' + ','.join('?' for _ in value) + ')')
                values.extend(value)
            elif key in YEAR_FILTERS:
                column, operator = YEAR_FILTERS[key]
                clauses.append(column + ' ' + operator + ' ?')
                values.append(value)
            else:
                clauses.append('instr(normalized(' + TEXT_FILTERS[key] + '), ?) > 0')
                values.append(normalize(value))
        terms = meaningful_terms(plan['text_query'])
        if terms:
            clauses.append('(' + ' AND '.join("instr(normalized(title || ' ' || COALESCE(abstract,'') || ' ' || COALESCE(subjects,'')), ?) > 0" for _ in terms) + ')')
            values.extend(terms)
        elif plan['text_query'].strip():
            clauses.append('0')
        sql = 'SELECT * FROM research' + (' WHERE ' + ' AND '.join(clauses) if clauses else '')
        population = [dict(row) for row in self.store.connection.execute(sql, values)]
        selected = [row for row in population if (plan['scope'] == 'catalog' or row['application_status'] in APPLICATION_STATES)
                    and all(row[key] in value for key, value in selection_filters.items())]
        groups = []
        if plan['group_by']:
            field = plan['group_by']
            buckets = {}
            selected_ids = {row['record_id'] for row in selected}
            for row in population:
                buckets.setdefault(row[field] or 'Sin identificar', []).append(row)
            for label, rows in sorted(buckets.items(), key=lambda item: str(item[0])):
                groups.append({'label': label, **statistics(rows),
                               'selected_count': sum(row['record_id'] in selected_ids for row in rows)})
        selected.sort(key=lambda row: (-sum(normalize(row['title']).count(term) for term in terms),
                                       -(row['publication_year'] or 0), row['record_id']))
        documents = [] if plan['intent'] in ('statistics', 'compare') else selected[offset:offset+plan['limit']]
        sources = {}
        for row in documents:
            proof = self.store.evidence(row['record_id'])
            if not proof:
                continue
            requested_dimensions = set(plan['filters']) | {plan['group_by']}
            claims = sorted(proof.get('claims', []), key=lambda claim: claim.get('dimension') not in requested_dimensions)
            for claim in claims[:5]:
                if len(sources) >= 24:
                    break
                if not isinstance(claim.get('quote'), str) or type(claim.get('page')) is not int:
                    continue
                key = 'E' + str(len(sources) + 1)
                sources[key] = {'record_id': row['record_id'], 'title': row['title'], 'url': row['url'],
                                'page': claim['page'], 'dimension': claim.get('dimension', ''),
                                'quote': claim['quote'][:650], 'review_status': row['review_status']}
        warnings = list(self.store.warnings)
        stats = statistics(population)
        if stats['methodology_completed'] < stats['analyzed']:
            warnings.append('Hay analisis sin categorizacion metodologica completada; no interpretar campos vacios como ausencia.')
        if any(key in plan['filters'] for key in ('purpose', 'approach', 'contribution')):
            warnings.append('Los filtros metodologicos excluyen registros sin esa etiqueta; la cobertura mostrada corresponde al subconjunto filtrado.')
        if terms:
            warnings.append('La búsqueda exige todos los términos significativos en título, resumen o materias; omite conectores y no es una revision exhaustiva del texto completo.')
        if plan['intent'] not in ('statistics', 'compare') and len(selected) > len(documents):
            warnings.append(f'Los ejemplos cubren {len(documents)} de {len(selected)} coincidencias; las estadisticas usan toda la poblacion filtrada.')
        if documents and not sources:
            warnings.append('No se recuperaron citas verificables para los ejemplos; no se pueden justificar detalles del PDF.')
        return {'execution_coverage': {'documented':sum(bool(row['execution_start_year'] and row['execution_end_year']) for row in population), 'population':len(population)}, 'page':{'offset':offset,'limit':plan['limit'],'returned':len(documents),'has_more':offset+len(documents)<len(selected)}, 'plan': plan, 'updated_at': self.store.updated_at, 'statistics': stats, 'groups': groups,
                'selected_count': len(selected), 'documents': [{key: row[key] for key in (
                    'record_id', 'title', 'university', 'publication_year', 'url', 'application_status',
                    'purpose', 'approach', 'contribution', 'categorization_status')} for row in documents],
                'search':{'mode':'all_meaningful_terms','terms':terms}, 'evidence': sources, 'warnings': warnings}


SEARCH_STOPWORDS=set('a al algo alguna algunas alguno algunos ante aquel aquella aquellas aquellos aqui asi aun aunque bajo cada como con contra cual cuales cuando de del desde donde durante e el ella ellas ellos en entre era eran es esa esas ese esos esta estas este estos fue fueron ha han hasta hay la las le les lo los mas mediante mi mis muy nos o para pero por porque que quien quienes se segun ser si sobre su sus te tiene tienen todo todos toda todas tu tus un una unas unos y ya'.split())


def meaningful_terms(value):
    return list(dict.fromkeys(term for term in re.findall(r'\w+',normalize(value)) if term not in SEARCH_STOPWORDS))
