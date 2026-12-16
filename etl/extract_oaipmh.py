"""Compatibility entry point; use oai_metadata for new code."""
from oai_metadata import *  # noqa: F403
extractOaipmhData = collect_oai_records
parse_oai = parse_oai_response
