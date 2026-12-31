"""Paths and source constants. No rate limits live here: those are recorded in
docs/data_sources.md from the sources' own pages and applied in pubchem.py."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
CACHE_DIR = DATA_DIR / "cache"
DB_PATH = DATA_DIR / "asthma_platform.sqlite"
SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"

# Names the project. Deliberately carries no personal email address.
USER_AGENT = "asthma-research-platform/0.1 (Phase 1 data foundation; open research project)"

CHEMBL_SOURCE_DB = "ChEMBL"
CHEMBL_RELEASE = "37"
# The release-specific directory holds byte-identical files to .../ChEMBLdb/latest/
# (same checksums.txt) but does not move when a new release comes out, so it is the
# address recorded as provenance.
CHEMBL_BASE_URL = f"https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_{CHEMBL_RELEASE}/"
CHEMBL_RAW_DIR = RAW_DIR / f"chembl_{CHEMBL_RELEASE}"
CHEMBL_CHEMREPS_FILE = f"chembl_{CHEMBL_RELEASE}_chemreps.txt.gz"
CHEMBL_RELEASE_NOTES_FILE = f"chembl_{CHEMBL_RELEASE}_release_notes.txt"
CHEMBL_CHECKSUMS_FILE = "checksums.txt"
