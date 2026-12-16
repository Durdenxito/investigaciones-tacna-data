"""Fuentes PlantUML separadas: dominio en el SRS e implementación en el SAD."""
from pathlib import Path
import sqlite3

BASE = Path(__file__).resolve().parent
STYLE = '''skinparam backgroundColor white
skinparam shadowing false
skinparam defaultFontName Arial
skinparam defaultFontSize 17
skinparam ArrowFontSize 15
skinparam classAttributeIconSize 0
skinparam packageStyle rectangle
skinparam componentStyle rectangle
skinparam roundcorner 6
skinparam nodesep 25
skinparam ranksep 30
skinparam dpi 160
skinparam wrapWidth 190
skinparam maxMessageSize 210
skinparam sequenceMessageAlign center
skinparam classBackgroundColor #F3F6FA
skinparam rectangleBackgroundColor #F3F6FA
skinparam activityBackgroundColor #F3F6FA
'''

DIAGRAMS = {
'srs_responsabilidades': r'''top to bottom direction
rectangle "Docente del curso" as D
rectangle "Responsable del proyecto" as R
rectangle "Responsable de actualización" as A
rectangle "Visitante" as V
D --> R : orienta y evalúa
R --> A : organiza el trabajo
A --> V : facilita información comprobable
''',
'srs_proceso_actual': r'''start
:Buscar en la primera universidad;
:Buscar en la segunda universidad;
:Reunir referencias de interés;
:Comparar procedencia, temas y periodos;
:Abrir los documentos;
:Examinar si describen una aplicación;
:Conservar las referencias y conclusiones;
stop
''',
'srs_proceso_propuesto': r'''start
:Reunir referencias de ambas universidades;
if (¿La información está completa para esta revisión?) then (Sí)
 :Comprobar procedencia y mención de Tacna;
 :Incorporar referencias al catálogo;
 :Examinar documentos disponibles;
 :Conservar resultados y sustento;
 :Añadir resultados terminados a la consulta;
 :Comparar investigaciones y abrir sus fuentes;
else (No)
 :Conservar la información válida anterior;
 :Comunicar la dificultad al responsable;
endif
stop
''',
'srs_paquetes': r'''top to bottom direction
package "Módulo de consulta de investigaciones" {
 package "Navegación y selección compartida" {
  rectangle "Búsqueda y filtros" as F
  rectangle "Indicadores de la selección" as I
 }
 package "Vistas del panel" {
  rectangle "Vista general" as V
  rectangle "Categorías" as C
  rectangle "Procedencia" as P
  rectangle "Evolución" as T
  rectangle "Aplicación" as A
  rectangle "Catálogo" as L
  V -[hidden]right-> C
  P -[hidden]right-> T
  A -[hidden]right-> L
  V -[hidden]down-> P
  P -[hidden]down-> A
 }
 package "Consulta de detalle y ayuda" {
  rectangle "Ficha y fuente original" as D
  rectangle "Conversación de consulta" as H
 }
}
F --> V : delimita las seis vistas
I --> V : resume la selección
L --> D : permite examinar
H --> D : orienta la búsqueda
''',
'srs_casos': r'''left to right direction
actor Visitante as V
actor "Responsable de actualización" as R
actor "Fuentes universitarias" as F
rectangle "Dashboard de investigación" {
 usecase "Consultar y comparar" as C1
 usecase "Revisar ficha y sustento" as C2
 usecase "Examinar aplicación" as C3
 usecase "Actualizar información" as C4
 usecase "Preguntar sobre investigaciones" as C5
}
V --> C1
V --> C2
V --> C5
R --> C3
R --> C4
F --> C3 : aporta documentos
F --> C4 : aporta referencias
''',
'srs_objetos': r'''top to bottom direction
boundary "Panel de consulta" as P
boundary "Fuente universitaria" as F
control "Organizar investigaciones" as O
control "Preparar consulta" as C
entity Investigación as I
entity Revisión as R
entity Evidencia as E
F --> O : entrega referencias
O --> I : reúne y comprueba
P --> C : comunica criterios
C --> I : selecciona
I --> R : dispone de resultados
R --> E : conserva sustento
''',
'srs_actividades_objetos': r'''start
:Reunir referencias universitarias;
:Referencias reunidas <<objeto>>;
:Comprobar procedencia y selección;
:Catálogo consultable <<objeto>>;
if (¿Hay documento para revisar?) then (Sí)
 :Examinar acciones, contexto y resultados;
 :Resultado de revisión <<objeto>>;
 :Conservar sustento y su ubicación;
 :Evidencia disponible <<objeto>>;
else (No)
 :Mantener investigación pendiente;
endif
:Mostrar catálogo y cobertura de revisión;
stop
''',
'srs_secuencia_consulta': r'''actor Visitante as V
boundary "Panel de consulta" as P
control "Preparar consulta" as C
entity "Catálogo de investigaciones" as I
V -> P : Elegir procedencia y periodo
P -> C : Consultar la selección
C -> I : Buscar investigaciones que cumplen los criterios
I --> C : Entregar investigaciones y situación de revisión
C --> P : Presentar totales y comparaciones
P --> V : Mostrar gráficos de la selección
V -> P : Cambiar de vista
P --> V : Conservar los criterios elegidos
''',
'srs_secuencia_revision': r'''actor "Responsable de actualización" as R
control "Revisar investigación" as C
boundary "Fuente universitaria" as F
entity "Resultado y evidencia" as E
R -> C : Solicitar revisión pendiente
C -> F : Obtener el documento disponible
F --> C : Entregar material para examinar
C -> C : Contrastar acciones, contexto y resultados
C -> E : Conservar la conclusión sustentada o la limitación encontrada
C --> R : Incorporar el resultado terminado
''',
'srs_secuencia_ayuda': r'''actor Visitante as V
boundary "Conversación de consulta" as H
control "Preparar respuesta" as C
entity "Investigaciones y sustento" as I
V -> H : Preguntar por una comparación o evidencia
H -> C : Delimitar la pregunta
C -> C : Comprobar si la pregunta corresponde al ámbito
C -> I : Consultar información solo si corresponde
I --> C : Entregar datos y sustento disponibles
C --> H : Preparar respuesta o indicar que está fuera del ámbito
H --> V : Presentar respuesta sin completar datos ausentes
''',
'srs_clases': r'''top to bottom direction
hide circle
class Universidad {
 Nombre
}
class Repositorio {
 Procedencia
}
class Investigación {
 Título
 Resumen
 Referencia de origen
}
class Autoría {
 Nombre mencionado
 Orden de aparición
}
class Tema {
 Denominación
}
class Revisión {
 Resultado sobre aplicación
 Finalidad y enfoque identificados
 Fecha de revisión
}
class Evidencia {
 Pasaje del documento
 Ubicación
}
Universidad -- Repositorio : aporta repositorios
Repositorio -- Investigación : publica investigaciones
Investigación -- Autoría : menciona autorías
Investigación -- Tema : aborda temas
Investigación -- Revisión : recibe revisiones
Revisión -- Evidencia : conserva pasajes
''',
'srs_logico': r'''top to bottom direction
rectangle Universidad as U
rectangle Repositorio as R
rectangle Investigación as I
rectangle "Autorías y temas" as A
rectangle "Procedencia académica" as P
rectangle "Periodo de publicación" as T
rectangle "Revisión de la investigación" as V
rectangle "Periodo de ejecución identificado" as X
rectangle "Pasajes y ubicación" as E
U --> R : aporta una fuente
R --> I : publica referencias
I --> A : menciona ninguno o varios
I --> P : puede indicar facultad, escuela y programa
I --> T : conserva la precisión conocida
I --> V : puede recibir revisiones sucesivas
V --> X : identifica cuando hay sustento
V --> E : conserva el sustento disponible
A -[hidden]down-> P
P -[hidden]down-> T
note bottom of V
 Se presenta un resultado vigente.
 Pendiente no significa negativo.
end note
''',
'sad_vistas': r'''top to bottom direction
rectangle "Escenarios: CU01–CU05" as C
rectangle "Vista lógica\nServicios, módulos y contratos" as L
rectangle "Vista de desarrollo\nDirectorios y componentes" as D
rectangle "Vista de procesos\nETL, análisis y consultas" as P
rectangle "Vista física\nPages, Actions, Colab y equipo local" as F
C --> L
C --> D
L --> P
D --> F
''',
'sad_casos': r'''left to right direction
actor Visitante as V
actor Mantenedor as M
rectangle "Sistema implementado" {
 usecase "CU01 Filtrar y comparar\nweb/" as C1
 usecase "CU02 Abrir ficha\nweb/ + fragmento público" as C2
 usecase "CU03 Analizar documento\netl/ + colab/" as C3
 usecase "CU04 Actualizar catálogo\nworkflow + etl/" as C4
 usecase "CU05 Preguntar\nscripts/ + servicios etl/" as C5
}
V --> C1
V --> C2
V --> C5 : entorno local
M --> C3
M --> C4
''',
'sad_paquetes': r'''top to bottom direction
package "web/" {
 [Dashboard y chat opcional] as W
}
package "scripts/" {
 [research_chat_server.py] as S
}
package "etl/" {
 [Captura y modelo] as E
 [Análisis documental] as A
 [Servicios de consulta] as C
 [Publicación progresiva] as P
}
package "data/" {
 [Catálogo, dimensiones y resultados] as D
}
package "colab/ y .github/workflows/" {
 [Ejecutores y programación] as X
}
W --> S : chat local
S --> C
W --> D : JSON público
X --> E
X --> A
A --> P
E --> D
P --> D
C --> D : lectura
''',
'sad_secuencia_etl': r'''participant "research_pipeline.py" as P
participant "repository_metadata.py" as R
participant "research_model.py" as M
database "data/" as D
P -> R : collect_repository_records(config)
R -> R : OAI-PMH + complemento HTML UPT
alt Ambas fuentes completas
 R --> P : raw, coverage
 P -> M : build_research_model(raw, coverage)
 M -> M : validate_research_model(model)
 P -> M : publish_research_model(...)
 M -> D : preparar SQLite, CSV y JSON
 M -> D : publicar salidas validadas
else Captura incompleta
 R --> P : excepción
 note over D : Conservar publicación anterior
end
''',
'sad_secuencia_analisis': r'''participant "session_runner.py" as S
participant "thesis_processing.py" as P
participant "Documento y recuperación" as D
participant "Ollama" as O
database "Drive / GitHub" as G
S -> S : require_gate(...)
S -> P : process_document(...)
P -> D : acquire + OCR + retrieve_evidence
D -> O : embeddinggemma
D --> P : pasajes con páginas
P -> O : audit_delivery: Qwen
O --> P : resultado con claims
P -> O : classify_dimensions: Qwen
O --> P : metodología y sustento
P --> S : assessment.json compatible
S -> G : checkpoint en Drive
opt Lote y credencial disponibles
 S -> G : GitHubPublisher.publish(...)
end
''',
'sad_secuencia_chat': r'''actor Usuario as U
participant "ChatHandler" as H
participant "ResearchChatService" as C
participant "Ollama" as O
participant "ResearchQueryService" as Q
database "ResearchDataStore\nSQLite :memory:" as D
U -> H : POST /api/chat
H -> H : validar entrada y disponibilidad
H -> C : ChatRuntime.ask(...)
alt Saludo o bloqueo inmediato
 C --> H : respuesta determinista
else Pregunta del dominio
 C -> O : proponer ruta y plan restringido
 O --> C : JSON del esquema
 C -> C : validate_route + validar filtros
 C -> Q : execute(plan)
 Q -> D : SELECT parametrizado
 D --> Q : filas y evidencia compatible
 Q --> C : agregados y fuentes
 opt Petición de evidencia
  C -> O : seleccionar IDs de citas permitidas
  O --> C : selección de evidencia
 end
 C --> H : cifras o citas construidas en Python
end
H --> U : JSON de respuesta
''',
'sad_colaboracion': r'''top to bottom direction
rectangle "session_runner.py" as S
rectangle "thesis_processing.py" as P
rectangle "thesis_catalog.py\nthesis_ocr.py" as D
rectangle "thesis_retrieval.py\nembeddinggemma" as R
rectangle "application_assessment.py\nresearch_dimensions.py" as A
rectangle "Ollama / Qwen" as O
rectangle "Drive + GitHubPublisher" as G
S --> P : 1: process_document
P --> D : 2: adquirir y recuperar texto
P --> R : 3: recuperar pasajes
P --> A : 4: auditar y categorizar
A --> O : 5: inferencia con esquema
P --> S : 6: resultado compatible
S --> G : 7: checkpoint y lote
''',
'sad_objetos': r'''top to bottom direction
object "handler : ChatHandler" as H <<frontera>>
object "runtime : ChatRuntime" as R <<control>>
object "chat : ResearchChatService" as C <<control>>
object "query : ResearchQueryService" as Q <<control>>
object "store : ResearchDataStore" as D <<entidad / acceso>>
object "row : dict" as I <<entidad>> {
 record_id = identificador de origen
 processing_status = valor conservado
}
object "proof : dict" as E <<entidad>> {
 page = página del PDF
 quote = pasaje guardado
}
H --> R
R --> C
C --> Q
Q --> D
D --> I : rows
D --> E : evidence
''',
'sad_clases': r'''top to bottom direction
class ChatHandler <<frontera>> {
 do_GET()
 do_POST()
}
class ChatRuntime <<control>> {
 worker
 sessions
 ask(question, session_id)
}
class ResearchChatService <<control>> {
 ask(question)
 reset()
}
class ResearchQueryService <<control>> {
 execute(plan)
}
class ResearchDataStore <<acceso a entidades>> {
 rows
 connection
 from_project(...)
 evidence(record_id)
}
class RepositoryClient <<frontera>>
class research_model <<módulo>> {
 build_research_model(...)
 publish_research_model(...)
}
class thesis_processing <<módulo de control>> {
 process_document(...)
}
class Registro <<dict / entidad>>
class Resultado <<dict / entidad>>
class Pasaje <<dict / entidad>>
ChatHandler --> ChatRuntime
ChatRuntime --> ResearchChatService
ResearchChatService --> ResearchQueryService
ResearchQueryService --> ResearchDataStore
ResearchDataStore --> Registro
ResearchDataStore --> Pasaje
research_model --> Registro : construye
thesis_processing ..> RepositoryClient : cliente de adquisición
thesis_processing --> Resultado : produce
Resultado --> Pasaje : claims
''',
'sad_paquetes_desarrollo': r'''top to bottom direction
folder "dashboard-produccion-github-epis/" {
 folder "web/" as W
 folder "scripts/" as S
 folder "etl/" as E
 folder "colab/" as C
 folder "data/" as D
 folder ".github/workflows/" as G
 folder "tests/ y evaluation/" as T
 folder "powerquery/ y dax/" as B
 folder "documentos/ y docs/ (guías)" as A
 W -[hidden]right-> S
 E -[hidden]right-> C
 D -[hidden]right-> G
 T -[hidden]right-> B
}
W --> S : interfaz local de chat
S --> E : importa servicios
C --> E : ejecuta análisis
G --> E : ejecuta ETL
E --> D : genera artefactos
T ..> E : verifica
B --> D : consume
A ..> E : documenta
''',
'sad_componentes': r'''top to bottom direction
[Dashboard web/] as W
[API local scripts/] as S
[Chat: servicios etl/] as C
[Captura: research_pipeline] as E
[Análisis: thesis_processing] as A
[Publicación: progressive_analysis] as P
[Ollama] as O
artifact "JSON / CSV públicos\ncatálogo, dimensiones y ledger" as D
database "catalogo.sqlite\n10 tablas persistentes" as B
database "SQLite :memory:\nresearch, solo lectura" as M
W --> D : descarga y valida
W --> S : POST /api/chat, local
S --> C
C --> M : plan parametrizado
C --> O : ruta y selección de citas
C --> D : catálogo y evidencia
E --> B
E --> D
A --> O
A --> P
P --> D
''',
'sad_procesos': r'''start
fork
 :GitHub Actions semanal o manual;
 :Completar UNJBG y UPT;
 :Validar y publicar catálogo;
fork again
 :Colab iniciado y configuración validada;
 :Restaurar checkpoints compatibles;
 :Procesar documento y guardar resultado;
 :Copiar checkpoint a Drive;
 :Publicar lote si hay credencial;
fork again
 :Navegador descarga versión pública;
 :Filtrar y representar gráficos;
 :Revisar manifiesto mientras esté visible;
fork again
 :Servidor local carga una revisión de datos;
 :Recibir pregunta y comprobar entrada;
 :Consultar en modo de solo lectura;
 :Responder con cifras o citas;
end fork
stop
''',
'sad_despliegue': r'''top to bottom direction
node "Navegador público" as N
cloud "GitHub" {
 node "GitHub Pages\ndocs/ del repositorio público" as P
 artifact "Repositorio público\ncódigo y datos" as G
 node "GitHub Actions\nETL y comprobaciones" as A
}
node "Google Colab\nsesión GPU iniciada por el responsable" as C
storage "Google Drive\ncheckpoints" as D
cloud "UNJBG / UPT\nOAI-PMH y HTML / PDF" as U
N --> P : HTTPS
N --> G : archivos públicos
A --> U : HTTPS, metadatos
A --> G : commit validado
C --> U : documento
C --> D : checkpoint
C --> G : lote autorizado
''',
'sad_despliegue_local': r'''top to bottom direction
cloud "Repositorio público\nrevisión Git fijada" as G
node "Equipo local" {
 node "Navegador local" as L
 node "Servidor Python\n127.0.0.1:8765" as S
 node "Ollama\n127.0.0.1:11434" as O
 artifact "Disco D: pesos existentes\nRAM: inferencia CPU opcional" as M
 artifact "chat_cache/ + SQLite :memory:" as D
 L --> S : HTTP local
 S --> O : HTTP local de inferencia
 O --> M : carga de pesos
 S --> D : datos de consulta
}
S --> G : descargar revisión y evidencia
note bottom of M
 Procesos locales separados.
 Sin contenedor Azure implementado.
end note
''',
}


def physical_catalog(dimensional=False):
    path = BASE.parent / 'data/catalogo.sqlite'
    connection = sqlite3.connect('file:' + path.resolve().as_posix() + '?mode=ro', uri=True)
    try:
        tables = connection.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
        assert len(tables) == 10, 'Actualizar la documentación del esquema del catálogo'
        sql = '-- Esquema existente, obtenido de data/catalogo.sqlite.\n-- Sin tablas propuestas ni datos personales.\n\n'
        sql += '\n\n'.join(statement + ';' for _, statement in tables) + '\n'
        (BASE / 'esquema_fisico_actual.sql').write_text(sql, encoding='utf-8')
        text = ['top to bottom direction', 'hide methods', 'hide circle']
        selected = {'universidades', 'anios', 'madurez', 'registros', 'hechos'} if dimensional else {
            'universidades', 'repositorios', 'registros', 'autores', 'materias', 'registro_autor', 'registro_materia'}
        for name, _ in tables:
            if name not in selected:
                continue
            fields = connection.execute(f'PRAGMA table_info("{name}")').fetchall()
            # Los 21 campos de registros se detallan en SQL y diccionario para mantener legible la figura.
            visible = {'registro_id', 'repositorio_id', 'titulo', 'fecha_publicacion', 'precision_fecha'}
            text.append(f'entity "{name}" as {name} {{')
            for _, field, kind, _, _, primary in fields:
                if name == 'registros' and field not in visible:
                    continue
                text.append(f'  {field} : {kind}' + (' <<PK>>' if primary else ''))
            if name == 'registros':
                text.append('  .. resto de campos: anexo SQL ..')
            text.append('}')
        for name, _ in tables:
            if name not in selected:
                continue
            for _, _, target, field, target_field, *_ in connection.execute(f'PRAGMA foreign_key_list("{name}")'):
                if target in selected:
                    text.append(f'{name} --> {target} : {field}')
        return '\n'.join(text)
    finally:
        connection.close()


def physical_chat():
    import ast
    tree = ast.parse((BASE.parent / 'etl/research_data_store.py').read_text(encoding='utf-8-sig'))
    fields = next(ast.literal_eval(node.value) for node in tree.body
                  if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'FIELDS' for t in node.targets))
    body = ['hide methods', 'hide circle', r'entity "research\nSQLite :memory: / query_only" {']
    body.extend('  ' + f + ' : ' + ('INTEGER' if f.endswith('_year') else 'TEXT') for f in fields)
    body.extend(['}', 'note bottom', ' Sin PK/FK declaradas en esta proyección.', ' Se reconstruye a partir de archivos compatibles.', 'end note'])
    return '\n'.join(body)


def write_sources():
    diagrams = {**DIAGRAMS, 'sad_fisico_catalogo': physical_catalog(),
                'sad_fisico_estrella': physical_catalog(True), 'sad_fisico_chat': physical_chat()}
    for name, body in diagrams.items():
        path = BASE / 'diagramas' / (name + '.puml')
        path.write_text('@startuml ' + name + '\n' + STYLE + body.strip() + '\n@enduml\n', encoding='utf-8')
    return list(diagrams)


if __name__ == '__main__':
    print(f'{len(write_sources())} diagramas y esquema SQL preparados.')
