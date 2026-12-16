"""Genera diccionario, evidencia de cobertura y diagramas desde el modelo publicado."""
import json
import csv
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'etl'))
from research_model import TABLE_FILES


def main():
    manifest = json.loads((ROOT / 'data/manifest.json').read_text(encoding='utf-8'))
    if set(manifest['tablas']) != set(TABLE_FILES.values()):
        raise ValueError('El manifiesto no describe todas las tablas del modelo.')
    for table, info in manifest['tablas'].items():
        with (ROOT / 'data/estrella' / (table + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != info['columnas'] or sum(1 for _ in reader) != info['filas']:
                raise ValueError(f'Diccionario o conteo desactualizado: {table}')
    lines = ['## Modelo de datos implementado',
        'El catálogo normalizado alimenta una estrella de conteo. El grano es un registro público identificado por Handle o URL canónica cuando no hay Handle. Autores son menciones conservadas; sus nombres no prueban identidad personal.',
        f"El modelo conserva {manifest['registros']} registros y publica {manifest['seleccion_tacna']} menciones de Tacna. Generación del modelo: {manifest['generated_at']}. Este momento no sustituye la fecha de publicación ni de extracción de cada fuente.",
        '| Universidad | Catálogo conservado | Selección Tacna | Cobertura declarada |', '| --- | --- | --- | --- |']
    for source in manifest['cobertura']:
        name = source['universidad']
        lines.append(f"| {name} | {manifest['por_universidad'][name]} | {manifest['tacna_por_universidad'][name]} | {source['alcance']} |")
    lines += ['La captura histórica UNJBG está filtrada; no se compara su catálogo total con el catálogo completo UPT. Ambas selecciones web usan la misma regla de mención de Tacna.',
        '### Estrella compartida', '![Estrella de conteo compartida](../latex/imagenes/estrella.png)',
        'FactRegistro tiene una fila por registro_id. DimUniversidad, DimAnio y DimMadurez filtran el hecho mediante claves. El catálogo DimRegistro aporta título, resumen, fechas y procedencia. Los puentes conservan autores y materias sin multiplicar las filas del hecho.',
        '### Base normalizada', '![Modelo normalizado y puentes](../latex/imagenes/modelo.png)',
        'Repositorio pertenece a universidad; registro pertenece a repositorio. Las asociaciones de autor y materia usan claves compuestas. SQLite valida claves foráneas; los CSV relacionados y el JSON conservan los mismos identificadores.',
        '### Diccionario generado']
    for table, info in manifest['tablas'].items():
        lines += [f"#### {table}", f"Filas: {info['filas']}.", '| Campo | Tipo lógico |', '| --- | --- |']
        for field in info['columnas']:
            kind = 'entero' if field in ('anio_id', 'orden') else 'booleano' if field.startswith('coincide_') or field == 'menciona_tacna' else 'texto'
            lines.append(f'| {field} | {kind} |')
    lines += ['### Reglas y calidad',
        'Las fechas originales se conservan junto a su precisión. Un año sin mes ni día permanece como año; las fechas inválidas usan el miembro desconocido. La fecha 2026-05-8 se normaliza a 2026-05-08 sin perder su valor original.',
        f"Reglas de clasificación: versión {manifest['version_reglas']}. Cada coincidencia conserva patrón y fragmento normalizado. Sin coincidencias significa Sin evidencia textual detectada; un resumen ausente se distingue expresamente. No se verifica implementación real.",
        'Se conservan datos completos y se filtra solamente la proyección web. Esta descarga modelo_web.json, valida claves y referencias, y reconstruye una fila por hecho. Power BI importa los CSV de estrella. El CSV antiguo conserva ocho columnas para compatibilidad; su etiqueta Teorico es heredada y no debe interpretarse como resultado verificado.',
        'Las tablas puente requieren conteos distintos y recorridos de filtros definidos. Dos autores y tres materias no representan seis investigaciones. No se fusionan registros por título ni autores por nombre.',
        '### Ejecución y automatización',
        'etl/research_pipeline.py recolecta ambas fuentes y completa UPT con HTML. Ante fallo de una fuente no publica resultados parciales. Para reproducir el modelo sin red se usa python etl/research_pipeline.py --desde-json data/origen.json.',
        'El workflow de documentación genera este diccionario desde manifest.json, renderiza PlantUML, produce los seis Word y PDF y ejecuta su verificador. En pull requests valida y adjunta artefactos; los commits automáticos se restringen a main.',
        'El PBIX binario anterior se mantiene como entregable compatible; sus relaciones no se modifican automáticamente. La migración a la estrella se reproduce con powerquery/ModeloEstrella.pq, las consultas de referencia, el DAX y la guía de relaciones.']
    body = lines[0]
    for previous, current in zip(lines, lines[1:]):
        body += ('\n' if previous.startswith('|') and current.startswith('|') else '\n\n') + current
    body += '\n'
    (ROOT / 'documentos/contenido/modelo_datos.md').write_text(body, encoding='utf-8')
    summary = '\n\n'.join(['# Estado de la implementación vigente',
        f"La versión {manifest['version_reglas']} conserva {manifest['registros']} registros disponibles de UNJBG y UPT y publica {manifest['seleccion_tacna']} menciones de Tacna. La web consume la estrella JSON, filtra por universidad y muestra indicios textuales con evidencia. Power BI dispone de las mismas tablas CSV y las consultas de migración.",
        'La cobertura detallada y el diccionario se generan en FD04. La captura histórica UNJBG ya estaba filtrada y no representa todo su repositorio; UPT corresponde al catálogo recolectado. La actualización en vivo debe completar ambas fuentes antes de publicar.',
        'Los cortes numéricos y restricciones de fuente única que se conservan a continuación describen la versión inicial. Las estimaciones económicas siguen siendo supuestos académicos; no se convierten en resultados observados. El modelo actual se describe en FD04 y docs/modelo_datos.md.'])
    (ROOT / 'documentos/contenido/resumen_modelo.md').write_text(summary + '\n', encoding='utf-8')
    (ROOT / 'docs/modelo_datos.md').write_text(body.replace('../latex/imagenes/', '../documentos/latex/imagenes/'), encoding='utf-8')
    star = '''@startuml
skinparam monochrome true
left to right direction
entity "DimUniversidad" as U {
universidad_id <<PK>>
}
entity "DimAnio" as A {
anio_id <<PK>>
}
entity "DimMadurez" as M {
madurez_id <<PK>>
}
entity "FactRegistro" as F {
registro_id <<PK,FK>>
universidad_id <<FK>>
anio_id <<FK>>
madurez_id <<FK>>
menciona_tacna
}
entity "DimRegistro" as R {
registro_id <<PK>>
}
U ||--o{ F
A ||--o{ F
M ||--o{ F
R ||--|| F
@enduml
'''
    normalized = '''@startuml
skinparam monochrome true
left to right direction
entity Universidad as U
entity Repositorio as P
entity Registro as R
entity "Autor (mencion)" as A
entity RegistroAutor as RA
entity Materia as M
entity RegistroMateria as RM
U ||--o{ P
P ||--o{ R
R ||--o{ RA
A ||--o{ RA
R ||--o{ RM
M ||--o{ RM
@enduml
'''
    for name, source in [('estrella', star), ('modelo', normalized)]:
        (ROOT / 'documentos/diagramas' / (name + '.puml')).write_text(source, encoding='utf-8')
    print('Diccionario, cobertura y diagramas actualizados desde manifest.json.')


if __name__ == '__main__':
    main()
