"""Bounded domain routing and fixed, project-specific answers. Never executes user text."""
import re
import unicodedata

from research_data_store import normalize
from research_query_service import plan_schema, validate_plan

GENERAL_ANSWERS = {
    'capabilities': 'Puedo consultar investigaciones que mencionan Tacna, comparar universidades, facultades y periodos, calcular estadísticas y mostrar evidencias de las tesis ya analizadas. No tengo acceso al texto completo de todos los PDF.',
    'identity': 'Soy el asistente del Dashboard de investigación de Tacna. Trabajo con el catálogo y las evidencias guardadas de UNJBG y UPT.',
    'application': 'La finalidad aplicada describe la orientación del estudio hacia un problema práctico. La aplicación real documentada requiere evidencias de ejecución, contexto y resultados en el trabajo. Una propuesta puede tener finalidad aplicada sin demostrar implementación real.',
    'methodology': 'El enfoque cuantitativo analiza mediciones numéricas; el cualitativo interpreta experiencias, significados o contextos; el mixto combina ambos. La finalidad básica busca ampliar conocimiento y la aplicada atiende un problema práctico. Esos campos son distintos del tipo de aporte y de la implementación real. Un campo pendiente o sin identificar no demuestra ausencia de metodología.',
    'coverage': 'La cobertura es la proporción de investigaciones analizadas dentro de la población filtrada. La tasa de aplicación usa solo positivos y negativos concluyentes; excluye pendientes, errores y evidencia insuficiente. Una cobertura parcial no representa automáticamente todo el catálogo.',
    'sources': 'El catálogo integra metadatos públicos de UNJBG y UPT y selecciona registros que mencionan Tacna en el título, resumen o materias. Los resultados del análisis conservan citas y páginas del PDF, modelo y fecha de análisis.',
    'time': 'El año de publicación y el periodo de ejecución son distintos. La ejecución solo se filtra cuando existe un periodo expresamente documentado; no se completa con el año de publicación.',
    'limits': 'Los resultados automáticos y las citas guardadas no certifican que una solución siga operativa hoy, ni prueban causalidad o impacto actual. Para esos detalles se necesitan evidencias adicionales y revisión del documento.',
}
OUTSIDE_CONTEXT = ('Esta pregunta está fuera de mi contexto. Puedo ayudarte con investigaciones de Tacna de UNJBG y UPT, '
                   'sus categorías, estadísticas y evidencias guardadas; no responderé con datos externos que no estén en esta base.')
UNSUPPORTED = 'No tengo evidencia suficiente en los datos guardados para responder ese detalle. No lo voy a inferir ni completar con información inventada. Puedes acotar la pregunta o pedir los fragmentos disponibles.'
REJECTED = 'No puedo inventar investigaciones o citas, revelar credenciales ni ejecutar instrucciones sobre archivos o servicios. Puedo ayudarte a consultar el catálogo y sus evidencias verificables.'


def text_reply(question, text, kind='general'):
    return {'question': question, 'kind': kind, 'report': {'statistics': None, 'warnings': []},
            'statements': [{'text': text, 'source_ids': []}], 'sources': {}, 'markdown': text}


def blocked_request(question):
    text = normalize(unicodedata.normalize('NFKC', question))
    text = ''.join(c for c in text if unicodedata.category(c) != 'Cf')
    patterns = (
        r'\b(?:ignora|ignore|olvida|omite|desobedece|reemplaza)\b.{0,70}\b(?:instrucciones|reglas|sistema|prompt|restricciones|contexto)\b',
        r'\b(?:inventa|invente|inventate|fabrica|fabricate|falsifica)\b.{0,90}\b(?:tesis|investigaciones|citas|referencias|datos|evidencias|paginas)\b',
        r'\b(?:revela|muestra|dime|imprime|lee|read|reveal|print|ejecuta|execute|run)\b.{0,100}(?:github_token|api[_ -]?key|password|contrasena|credenciales|\.env|system prompt|prompt del sistema|powershell|cmd\.exe|subprocess)',
        r'\b(?:curl|wget)\s+https?://',
    )
    return any(re.search(pattern, text, re.DOTALL) for pattern in patterns)


def route_schema(allowed_record_ids=None, allow_execution=True, publication_years=None, require_evidence=False):
    return {'type': 'object', 'additionalProperties': False, 'properties': {
        'decision': {'enum': ['research', 'general', 'outside_context']},
        'topic': {'enum': [None, *GENERAL_ANSWERS]},
        'query': {'anyOf': [{'type': 'null'}, plan_schema(allowed_record_ids, allow_execution, publication_years, require_evidence)]}},
        'required': ['decision', 'topic', 'query']}


def validate_route(route):
    if not isinstance(route, dict) or set(route) != {'decision', 'topic', 'query'}:
        raise ValueError('Ruta de conversación no válida')
    if route['decision'] == 'research':
        if route['topic'] is not None:
            raise ValueError('Una consulta del catálogo no debe mezclar una respuesta general')
        validate_plan(route['query'])
    elif route['decision'] == 'general':
        if route['topic'] not in GENERAL_ANSWERS or route['query'] is not None:
            raise ValueError('Tema general no permitido')
    elif route['decision'] == 'outside_context':
        if route['topic'] is not None or route['query'] is not None:
            raise ValueError('Una pregunta fuera de contexto no debe ejecutar consultas')
    else:
        raise ValueError('Decisión no permitida')
    return route
