"""Step 1: download ChEMBL chemical representations and load them, unmodified,
into the source_chembl_chemreps staging table.

Run:  python -m asthma_platform.load_chembl

The loaded row count is checked three ways and the run FAILS LOUDLY on any
disagreement:
    rows counted in the file  ==  rows in the staging table  ==  figure in the
    ChEMBL release notes ("N compounds (of which M have mol files)": M).
"""

import gzip
import re
import sqlite3
import sys

from asthma_platform import config, db
from asthma_platform.fetch import FetchResult, fetch, published_sha256

EXPECTED_HEADER = ["chembl_id", "canonical_smiles", "standard_inchi", "standard_inchi_key"]
INSERT_BATCH_ROWS = 50_000

# The figures this project was told to expect, checked against the release notes.
RELEASE_NOTE_FIGURES_TO_CONFIRM = {
    "compounds": 2_921_148,
    "activities": 24_527_044,
    "assays": 1_970_438,
    "targets": 18_552,
    "documents": 101_100,
}


class CountMismatchError(Exception):
    """A row count does not match the source release notes. Stop and report."""


def _to_int(text: str) -> int:
    return int(text.replace(",", ""))


def parse_release_notes(text: str) -> dict[str, int]:
    """Pull the headline counts out of the ChEMBL release notes."""
    figures: dict[str, int] = {}
    match = re.search(r"([\d,]+) compounds \(of which ([\d,]+) have mol files\)", text)
    if match is None:
        raise ValueError("Release notes: could not find the 'N compounds (of which M have mol files)' line")
    figures["compounds"] = _to_int(match.group(1))
    figures["compounds_with_mol_files"] = _to_int(match.group(2))
    for name in ("activities", "assays", "targets", "documents"):
        match = re.search(rf"^\s*([\d,]+) {name}\s*$", text, flags=re.MULTILINE)
        if match is None:
            raise ValueError(f"Release notes: could not find the '{name}' count")
        figures[name] = _to_int(match.group(1))
    return figures


def download_sources() -> tuple[FetchResult, FetchResult, FetchResult]:
    """Fetch checksums, release notes and the chemreps file into data/raw/."""
    base = config.CHEMBL_BASE_URL
    raw = config.CHEMBL_RAW_DIR
    checksums = fetch(base + config.CHEMBL_CHECKSUMS_FILE, raw / config.CHEMBL_CHECKSUMS_FILE, None)
    notes = fetch(base + config.CHEMBL_RELEASE_NOTES_FILE, raw / config.CHEMBL_RELEASE_NOTES_FILE, None)
    expected = published_sha256(checksums.path.read_text(encoding="utf-8"), config.CHEMBL_CHEMREPS_FILE)
    if expected is None:
        raise ValueError(f"{config.CHEMBL_CHECKSUMS_FILE} has no SHA-256 for {config.CHEMBL_CHEMREPS_FILE}")
    chemreps = fetch(base + config.CHEMBL_CHEMREPS_FILE, raw / config.CHEMBL_CHEMREPS_FILE, expected)
    return checksums, notes, chemreps


def count_data_rows(path) -> int:
    """Independent count of data rows in the gzipped file (header excluded)."""
    lines = 0
    with gzip.open(path, "rb") as handle:
        for _ in handle:
            lines += 1
    return lines - 1


def read_rows(path):
    """Yield (row_number, chembl_id, smiles, inchi, inchikey) exactly as in the file."""
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        header = handle.readline().rstrip("\n").split("\t")
        if header != EXPECTED_HEADER:
            raise ValueError(f"Unexpected header {header}; expected {EXPECTED_HEADER}")
        for row_number, line in enumerate(handle, start=1):
            fields = line.rstrip("\n").split("\t")
            if len(fields) != len(EXPECTED_HEADER):
                raise ValueError(f"Data row {row_number} has {len(fields)} fields, expected {len(EXPECTED_HEADER)}")
            yield (row_number, *fields)


def load(conn: sqlite3.Connection, chemreps: FetchResult, checksums: FetchResult, notes: FetchResult) -> dict:
    figures = parse_release_notes(notes.path.read_text(encoding="utf-8"))
    rows_expected = figures["compounds_with_mol_files"]

    already = conn.execute(
        "SELECT ingestion_id, rows_loaded FROM ingestion_log "
        "WHERE source_db = ? AND source_version = ? AND file_name = ? AND sha256 = ? AND count_check = 'match'",
        (config.CHEMBL_SOURCE_DB, config.CHEMBL_RELEASE, chemreps.path.name, chemreps.sha256),
    ).fetchone()
    in_table = conn.execute("SELECT COUNT(*) FROM source_chembl_chemreps").fetchone()[0]
    if already is not None and already["rows_loaded"] == in_table:
        print(f"Staging table already holds this exact file ({in_table:,} rows, checked). Nothing to load.")
        rows_in_file = rows_loaded = in_table
        ingestion_id = already["ingestion_id"]
    else:
        print("Counting data rows in the file ...")
        rows_in_file = count_data_rows(chemreps.path)
        print(f"Loading {chemreps.path.name} into source_chembl_chemreps ...")
        with conn:  # one transaction: either the whole file is loaded or none of it
            conn.execute("DELETE FROM source_chembl_chemreps")
            conn.execute(
                "DELETE FROM ingestion_log WHERE source_db = ? AND source_version = ? AND file_name = ?",
                (config.CHEMBL_SOURCE_DB, config.CHEMBL_RELEASE, chemreps.path.name),
            )
            cursor = conn.execute(
                "INSERT INTO ingestion_log (source_db, source_version, file_name, download_url, sha256, "
                "sha256_expected, sha256_expected_source, file_size_bytes, retrieved_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (config.CHEMBL_SOURCE_DB, config.CHEMBL_RELEASE, chemreps.path.name, chemreps.url,
                 chemreps.sha256, chemreps.sha256_expected, checksums.url, chemreps.size_bytes,
                 chemreps.retrieved_at),
            )
            ingestion_id = cursor.lastrowid
            batch = []
            for row in read_rows(chemreps.path):
                batch.append((*row, ingestion_id))
                if len(batch) >= INSERT_BATCH_ROWS:
                    conn.executemany("INSERT INTO source_chembl_chemreps VALUES (?, ?, ?, ?, ?, ?)", batch)
                    batch = []
            if batch:
                conn.executemany("INSERT INTO source_chembl_chemreps VALUES (?, ?, ?, ?, ?, ?)", batch)
        rows_loaded = conn.execute("SELECT COUNT(*) FROM source_chembl_chemreps").fetchone()[0]

    matches = rows_in_file == rows_loaded == rows_expected
    note = (
        f"release notes: {figures['compounds']:,} compounds (of which {rows_expected:,} have mol files); "
        f"the chemreps file lists only compounds that have a structure"
    )
    with conn:
        conn.execute(
            "UPDATE ingestion_log SET rows_loaded = ?, rows_in_file = ?, rows_expected = ?, "
            "rows_expected_source = ?, count_check = ?, count_check_note = ?, loaded_at = ? WHERE ingestion_id = ?",
            (rows_loaded, rows_in_file, rows_expected, notes.url, "match" if matches else "mismatch",
             note, db.utc_now(), ingestion_id),
        )
    return {
        "figures": figures,
        "rows_in_file": rows_in_file,
        "rows_loaded": rows_loaded,
        "rows_expected": rows_expected,
        "matches": matches,
        "ingestion_id": ingestion_id,
    }


def main() -> int:
    print(f"ChEMBL release {config.CHEMBL_RELEASE} - Step 1: chemical representations\n")
    checksums, notes, chemreps = download_sources()
    for result in (checksums, notes, chemreps):
        how = "downloaded now" if result.downloaded_now else "already present and valid, not downloaded"
        print(f"  {result.path.name}: {result.size_bytes:,} bytes, sha256 {result.sha256} ({how})")
    print(f"  published sha256 for {chemreps.path.name}: {chemreps.sha256_expected}  -> "
          f"{'MATCH' if chemreps.sha256 == chemreps.sha256_expected else 'MISMATCH'}\n")

    conn = db.connect()
    outcome = load(conn, chemreps, checksums, notes)

    print("\nRelease notes figures (read from the file, compared with the figures this project was given):")
    all_confirmed = True
    for name, given in RELEASE_NOTE_FIGURES_TO_CONFIRM.items():
        found = outcome["figures"][name]
        confirmed = found == given
        all_confirmed = all_confirmed and confirmed
        print(f"  {name:<10} release notes {found:>12,}   given {given:>12,}   {'confirmed' if confirmed else 'DIFFERENT'}")

    distinct_ids = conn.execute("SELECT COUNT(DISTINCT chembl_id) FROM source_chembl_chemreps").fetchone()[0]
    print("\nRow count check:")
    print(f"  data rows counted in the file      {outcome['rows_in_file']:>12,}")
    print(f"  rows in source_chembl_chemreps     {outcome['rows_loaded']:>12,}")
    print(f"  release notes, 'have mol files'    {outcome['rows_expected']:>12,}")
    print(f"  distinct chembl_id values          {distinct_ids:>12,}")
    conn.close()

    if not outcome["matches"]:
        raise CountMismatchError(
            "ROW COUNT MISMATCH - STOP. file={rows_in_file:,} table={rows_loaded:,} release notes={rows_expected:,}. "
            "Do not build anything on this data until the difference is explained.".format(**outcome)
        )
    if not all_confirmed:
        raise CountMismatchError("A release-notes figure differs from the figure this project was given. STOP.")
    print("\nRESULT: row counts MATCH at every stage.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
