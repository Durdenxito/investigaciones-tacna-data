"""Compatibility entry point; use repository_metadata for new code."""
from repository_metadata import *  # noqa: F403
Cliente = RepositoryClient
Pagina = MetadataPageParser
ficha = parse_full_record
completar_upt = complete_upt_catalog
recolectar = collect_repository_records
