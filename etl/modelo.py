"""Compatibility entry point; use research_model for new code."""
from research_model import *  # noqa: F403
construir = build_research_model
publicar = publish_research_model
validar = validate_research_model
proyeccion_web = build_web_projection
fecha_publicacion = parse_publication_date
clasificar = classify_legacy_maturity
normalizar = normalize_text
identificador = hash_identifier
texto = clean_text
lista = read_metadata_list