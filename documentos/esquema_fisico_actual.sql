-- Esquema existente, obtenido de data/catalogo.sqlite.
-- Sin tablas propuestas ni datos personales.

CREATE TABLE "anios" ("anio_id" INTEGER PRIMARY KEY,"nombre" TEXT);

CREATE TABLE "autores" ("autor_id" TEXT PRIMARY KEY,"nombre" TEXT,"nombre_normalizado" TEXT,"orcid" TEXT);

CREATE TABLE "hechos" ("registro_id" TEXT PRIMARY KEY,"universidad_id" TEXT,"anio_id" INTEGER,"madurez_id" TEXT,"menciona_tacna" INTEGER,"coincide_titulo" INTEGER,"coincide_resumen" INTEGER,"coincide_materias" INTEGER,FOREIGN KEY("registro_id") REFERENCES "registros"("registro_id"),FOREIGN KEY("universidad_id") REFERENCES "universidades"("universidad_id"),FOREIGN KEY("anio_id") REFERENCES "anios"("anio_id"),FOREIGN KEY("madurez_id") REFERENCES "madurez"("madurez_id"));

CREATE TABLE "madurez" ("madurez_id" TEXT PRIMARY KEY,"nombre" TEXT,"orden" INTEGER);

CREATE TABLE "materias" ("materia_id" TEXT PRIMARY KEY,"nombre" TEXT,"esquema" TEXT,"codigo" TEXT);

CREATE TABLE "registro_autor" ("registro_id" TEXT,"autor_id" TEXT,"orden" INTEGER,FOREIGN KEY("registro_id") REFERENCES "registros"("registro_id"),FOREIGN KEY("autor_id") REFERENCES "autores"("autor_id"),PRIMARY KEY(registro_id,autor_id));

CREATE TABLE "registro_materia" ("registro_id" TEXT,"materia_id" TEXT,FOREIGN KEY("registro_id") REFERENCES "registros"("registro_id"),FOREIGN KEY("materia_id") REFERENCES "materias"("materia_id"),PRIMARY KEY(registro_id,materia_id));

CREATE TABLE "registros" ("registro_id" TEXT PRIMARY KEY,"handle" TEXT,"repositorio_id" TEXT,"titulo" TEXT,"abstract" TEXT,"enlace" TEXT,"fecha_original" TEXT,"fecha_publicacion" TEXT,"anio_id" INTEGER,"precision_fecha" TEXT,"estado_fecha" TEXT,"fecha_ingreso_repositorio" TEXT,"fecha_extraccion" TEXT,"metodo" TEXT,"fuente" TEXT,"madurez_id" TEXT,"regla" TEXT,"evidencia" TEXT,"version_reglas" TEXT,"fecha_clasificacion" TEXT,FOREIGN KEY("repositorio_id") REFERENCES "repositorios"("repositorio_id"));

CREATE TABLE "repositorios" ("repositorio_id" TEXT PRIMARY KEY,"universidad_id" TEXT,"url" TEXT,FOREIGN KEY("universidad_id") REFERENCES "universidades"("universidad_id"));

CREATE TABLE "universidades" ("universidad_id" TEXT PRIMARY KEY,"sigla" TEXT,"nombre" TEXT);
