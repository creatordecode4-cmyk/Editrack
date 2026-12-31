"""Step 3: identity resolution.

For each source structure:
  * compute the InChI and InChIKey LOCALLY with RDKit from the source SMILES;
  * compare them with the source's own values and record every disagreement
    in identity_conflicts (nothing is silently resolved);
  * create one compound per distinct locally computed InChIKey;
  * store every field in compound_properties with its own provenance;
  * store the standardised structure alongside the original, never instead of it.

Afterwards, link separate records with relationship rows (salt -> parent,
same parent, same connectivity). Records are never merged.

Run:  python -m asthma_platform.resolve             (10,000-compound test set)
      python -m asthma_platform.resolve --report    (print the report only)
      python -m asthma_platform.resolve --rebuild   (start again from the staged source data)
"""

import argparse
import sqlite3
import sys
from itertools import combinations

from asthma_platform import config, db, standardise

DEFAULT_TEST_SET_SIZE = 10_000
SOURCE_DB = config.CHEMBL_SOURCE_DB
SOURCE_VERSION = config.CHEMBL_RELEASE

# compound_properties.field_name values written by this step.
VERBATIM_FIELDS = ("source_canonical_smiles", "source_standard_inchi", "source_standard_inchi_key")
COMPUTED_FIELDS = (
    "local_inchi", "local_inchikey",
    "standardised_smiles", "standardised_inchi", "standardised_inchikey",
    "standardisation_steps_changed", "standardisation_stereo_reduced",
)


def select_test_set(conn: sqlite3.Connection, size: int = DEFAULT_TEST_SET_SIZE, offset: int = 0) -> list[sqlite3.Row]:
    """A reproducible, evenly spread sample: every k-th row of the source file.

    k = total rows // size. The same call always returns the same rows.
    offset shifts the starting row, to draw a second sample that does not
    overlap the first (0 <= offset < k).
    """
    total = conn.execute("SELECT COUNT(*) FROM source_chembl_chemreps").fetchone()[0]
    if total < size:
        raise ValueError(f"Staging table has {total:,} rows; cannot draw {size:,}")
    stride = total // size
    if not 0 <= offset < stride:
        raise ValueError(f"offset must be between 0 and {stride - 1}")
    return conn.execute(
        "SELECT s.source_row_number, s.chembl_id, s.canonical_smiles, s.standard_inchi, s.standard_inchi_key, "
        "       l.retrieved_at "
        "FROM source_chembl_chemreps s JOIN ingestion_log l ON l.ingestion_id = s.ingestion_id "
        "WHERE (s.source_row_number - 1) % ? = ? ORDER BY s.source_row_number LIMIT ?",
        (stride, offset, size),
    ).fetchall()


def select_records(conn: sqlite3.Connection, chembl_ids: list[str]) -> list[sqlite3.Row]:
    """The staged rows for the given ChEMBL IDs, in file order."""
    marks = ",".join("?" for _ in chembl_ids)
    return conn.execute(
        "SELECT s.source_row_number, s.chembl_id, s.canonical_smiles, s.standard_inchi, s.standard_inchi_key, "
        "       l.retrieved_at "
        "FROM source_chembl_chemreps s JOIN ingestion_log l ON l.ingestion_id = s.ingestion_id "
        f"WHERE s.chembl_id IN ({marks}) ORDER BY s.source_row_number",
        chembl_ids,
    ).fetchall()


def find_conflicts(source_inchi: str, source_inchikey: str, local: standardise.LocalIdentity) -> list[dict]:
    """Compare locally computed identifiers with the source's. Pure function."""
    conflicts = []
    if local.inchikey != source_inchikey:
        if standardise.skeleton(local.inchikey) == standardise.skeleton(source_inchikey):
            detail = ("connectivity block (first 14 characters) agrees; the keys differ in the second block "
                      "(stereochemistry, isotopes, protonation or InChI version flag)")
        else:
            detail = "connectivity block (first 14 characters) differs: the two keys describe different skeletons"
        conflicts.append({"conflict_type": "inchikey_mismatch", "source_value": source_inchikey,
                          "local_value": local.inchikey, "detail": detail})
    if source_inchi != "" and local.inchi != source_inchi:
        conflicts.append({"conflict_type": "inchi_mismatch", "source_value": source_inchi,
                          "local_value": local.inchi,
                          "detail": "InChI computed locally from the source SMILES differs from the source InChI"})
    return conflicts


def _insert_property(conn, compound_id, field, value, null_reason, record_id, retrieved_at, derivation):
    conn.execute(
        "INSERT INTO compound_properties (compound_id, field_name, value, null_reason, source_db, "
        "source_record_id, source_version, retrieved_at, derivation) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (compound_id, field, value, None if value is not None else null_reason,
         SOURCE_DB, record_id, SOURCE_VERSION, retrieved_at, derivation),
    )


def _insert_conflict(conn, record_id, conflict, now):
    conn.execute(
        "INSERT INTO identity_conflicts (source_db, source_record_id, source_version, conflict_type, "
        "source_value, local_value, detail, derivation, detected_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (SOURCE_DB, record_id, SOURCE_VERSION, conflict["conflict_type"], conflict["source_value"],
         conflict["local_value"], conflict["detail"], standardise.DERIVATION, now),
    )


def resolve_record(conn: sqlite3.Connection, row: sqlite3.Row) -> str:
    """Resolve one source record. Returns 'clean', 'conflict' or 'failed'."""
    record_id = row["chembl_id"]
    smiles = row["canonical_smiles"]
    retrieved_at = row["retrieved_at"]
    now = db.utc_now()

    local = standardise.compute_local_identity(smiles)
    if not local.ok:
        conn.execute(
            "INSERT INTO identity_resolution_log (source_db, source_record_id, source_version, status, "
            "failure_reason, resolved_at) VALUES (?, ?, ?, 'failed', ?, ?)",
            (SOURCE_DB, record_id, SOURCE_VERSION, local.failure_reason, now),
        )
        return "failed"

    conflicts = find_conflicts(row["standard_inchi"], row["standard_inchi_key"], local)

    existing = conn.execute("SELECT compound_id FROM compounds WHERE inchikey = ?", (local.inchikey,)).fetchone()
    if existing is None:
        compound_id = conn.execute(
            "INSERT INTO compounds (inchikey, inchikey_skeleton, created_at) VALUES (?, ?, ?)",
            (local.inchikey, standardise.skeleton(local.inchikey), now),
        ).lastrowid
    else:
        # A different source record already produced this exact InChIKey. The two
        # records share one compound row, and the fact is recorded as a conflict.
        compound_id = existing["compound_id"]
        others = [r[0] for r in conn.execute(
            "SELECT source_record_id FROM compound_source_records WHERE compound_id = ?", (compound_id,))]
        conflicts.append({"conflict_type": "duplicate_local_inchikey", "source_value": row["standard_inchi_key"],
                          "local_value": local.inchikey,
                          "detail": "same locally computed InChIKey as source record(s): " + ", ".join(others)})

    conn.execute(
        "INSERT INTO compound_source_records (compound_id, source_db, source_record_id, source_version, retrieved_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (compound_id, SOURCE_DB, record_id, SOURCE_VERSION, retrieved_at),
    )

    # Values copied verbatim from the source record (derivation is NULL).
    _insert_property(conn, compound_id, "source_canonical_smiles", smiles, None, record_id, retrieved_at, None)
    _insert_property(conn, compound_id, "source_standard_inchi", row["standard_inchi"] or None,
                     "source record has an empty standard_inchi field", record_id, retrieved_at, None)
    _insert_property(conn, compound_id, "source_standard_inchi_key", row["standard_inchi_key"] or None,
                     "source record has an empty standard_inchi_key field", record_id, retrieved_at, None)

    # Values computed locally from the source SMILES.
    derivation = standardise.DERIVATION
    _insert_property(conn, compound_id, "local_inchi", local.inchi, None, record_id, retrieved_at, derivation)
    _insert_property(conn, compound_id, "local_inchikey", local.inchikey, None, record_id, retrieved_at, derivation)

    standardised = standardise.standardise(smiles)
    reason = f"standardisation failed: {standardised.failure_reason}"
    _insert_property(conn, compound_id, "standardised_smiles", standardised.smiles if standardised.ok else None,
                     reason, record_id, retrieved_at, derivation)
    _insert_property(conn, compound_id, "standardised_inchi", standardised.inchi if standardised.ok else None,
                     reason, record_id, retrieved_at, derivation)
    _insert_property(conn, compound_id, "standardised_inchikey", standardised.inchikey if standardised.ok else None,
                     reason, record_id, retrieved_at, derivation)
    _insert_property(conn, compound_id, "standardisation_steps_changed",
                     (",".join(standardised.steps_that_changed) or "none") if standardised.ok else None,
                     reason, record_id, retrieved_at, derivation)
    _insert_property(conn, compound_id, "standardisation_stereo_reduced",
                     ("yes" if standardised.stereo_reduced_by_tautomer_step else "no") if standardised.ok else None,
                     reason, record_id, retrieved_at, derivation)

    for conflict in conflicts:
        _insert_conflict(conn, record_id, conflict, now)

    status = "conflict" if conflicts else "clean"
    conn.execute(
        "INSERT INTO identity_resolution_log (source_db, source_record_id, source_version, status, "
        "standardisation_status, standardisation_note, compound_id, resolved_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (SOURCE_DB, record_id, SOURCE_VERSION, status, "ok" if standardised.ok else "failed",
         None if standardised.ok else standardised.failure_reason, compound_id, now),
    )
    return status


def build_relationships(conn: sqlite3.Connection) -> dict[str, int]:
    """Link separate compound records. Safe to run again: existing links are kept."""
    now = db.utc_now()
    derivation = standardise.DERIVATION

    def link(a, b, kind, evidence):
        conn.execute(
            "INSERT OR IGNORE INTO compound_relationships (compound_id_a, compound_id_b, relationship_type, "
            "evidence, derivation, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (a, b, kind, evidence, derivation, now),
        )

    # compound_id -> standardised InChIKey (one value per compound; see docs/standardisation.md)
    parent_key = dict(conn.execute(
        "SELECT compound_id, MIN(value) FROM compound_properties "
        "WHERE field_name = 'standardised_inchikey' AND value IS NOT NULL GROUP BY compound_id"))
    own_key = dict(conn.execute("SELECT compound_id, inchikey FROM compounds"))
    by_own_key = {key: compound_id for compound_id, key in own_key.items()}

    # standardises_to: the standardised parent of A is itself a compound record B.
    for compound_id, key in parent_key.items():
        parent_id = by_own_key.get(key)
        if parent_id is not None and parent_id != compound_id:
            link(compound_id, parent_id, "standardises_to", f"standardised InChIKey {key}")

    # same_standardised_parent: A and B have the same standardised parent,
    # and neither of them is that parent (that case is covered above).
    groups: dict[str, list[int]] = {}
    for compound_id, key in parent_key.items():
        if own_key[compound_id] != key:
            groups.setdefault(key, []).append(compound_id)
    for key, members in groups.items():
        for a, b in combinations(sorted(members), 2):
            link(a, b, "same_standardised_parent", f"standardised InChIKey {key}")

    # same_connectivity: same 14-character skeleton, different full InChIKey.
    skeleton_groups: dict[str, list[int]] = {}
    for compound_id, skeleton in conn.execute("SELECT compound_id, inchikey_skeleton FROM compounds"):
        skeleton_groups.setdefault(skeleton, []).append(compound_id)
    for skeleton, members in skeleton_groups.items():
        for a, b in combinations(sorted(members), 2):
            link(a, b, "same_connectivity", f"InChIKey skeleton {skeleton}")

    return dict(conn.execute(
        "SELECT relationship_type, COUNT(*) FROM compound_relationships GROUP BY relationship_type"))


def run(conn: sqlite3.Connection, rows: list[sqlite3.Row], progress_every: int = 1000) -> dict[str, int]:
    """Resolve the given source rows. Records resolved in an earlier run are skipped."""
    done = {r[0] for r in conn.execute(
        "SELECT source_record_id FROM identity_resolution_log WHERE source_db = ? AND source_version = ?",
        (SOURCE_DB, SOURCE_VERSION))}
    counts = {"clean": 0, "conflict": 0, "failed": 0, "skipped_already_resolved": 0}
    for number, row in enumerate(rows, start=1):
        if row["chembl_id"] in done:
            counts["skipped_already_resolved"] += 1
        else:
            with conn:  # one transaction per record: a record is fully written or not at all
                counts[resolve_record(conn, row)] += 1
        if progress_every and number % progress_every == 0:
            print(f"  {number:,} / {len(rows):,} records", flush=True)
    with conn:
        build_relationships(conn)
    return counts


DERIVED_TABLES = (
    "compound_relationships", "identity_conflicts", "identity_resolution_log",
    "compound_properties", "compound_source_records", "compounds",
)


def clear_derived_tables(conn: sqlite3.Connection) -> None:
    """Delete everything this step produced. The staged source data is untouched."""
    with conn:
        for table in DERIVED_TABLES:
            conn.execute(f"DELETE FROM {table}")


# ----- report ----------------------------------------------------------------

def _one(conn, sql, parameters=()):
    return conn.execute(sql, parameters).fetchone()[0]


def print_report(conn: sqlite3.Connection, examples: int = 3) -> None:
    total = _one(conn, "SELECT COUNT(*) FROM identity_resolution_log")
    print(f"\nIDENTITY RESOLUTION REPORT  (ChEMBL {SOURCE_VERSION}; {standardise.DERIVATION})")
    print(f"source records examined: {total:,}")
    for status in ("clean", "conflict", "failed"):
        count = _one(conn, "SELECT COUNT(*) FROM identity_resolution_log WHERE status = ?", (status,))
        share = f"{100 * count / total:.2f}%" if total else "-"
        print(f"  {status:<9}{count:>8,}  {share}")
    print(f"compounds created: {_one(conn, 'SELECT COUNT(*) FROM compounds'):,}")
    std_failed = _one(conn, "SELECT COUNT(*) FROM identity_resolution_log WHERE standardisation_status = 'failed'")
    print(f"standardisation failed (InChIKey still computed; standardised fields NULL with reason): {std_failed:,}")

    print("\nConflicts by type:")
    conflict_types = conn.execute(
        "SELECT conflict_type, COUNT(*) FROM identity_conflicts GROUP BY conflict_type ORDER BY 2 DESC").fetchall()
    for conflict_type, count in conflict_types:
        print(f"  {conflict_type:<28}{count:>6,}")
    if not conflict_types:
        print("  (none)")

    print("\nWhich standardisation steps changed a structure:")
    for steps, count in conn.execute(
            "SELECT value, COUNT(*) FROM compound_properties WHERE field_name = 'standardisation_steps_changed' "
            "AND value IS NOT NULL GROUP BY value ORDER BY 2 DESC"):
        print(f"  {steps:<75}{count:>6,}")

    reduced = _one(conn, "SELECT COUNT(*) FROM compound_properties "
                         "WHERE field_name = 'standardisation_stereo_reduced' AND value = 'yes'")
    print(f"\nStandardised structure has less defined stereochemistry than the original "
          f"(tautomer step; flagged per record): {reduced:,}")

    print("\nRelationship rows:")
    relationship_counts = conn.execute(
        "SELECT relationship_type, COUNT(*) FROM compound_relationships GROUP BY relationship_type").fetchall()
    for kind, count in relationship_counts:
        print(f"  {kind:<28}{count:>6,}")
    if not relationship_counts:
        print("  (none)")

    def prop(compound_id, field):
        row = conn.execute(
            "SELECT value, null_reason FROM compound_properties WHERE compound_id = ? AND field_name = ? LIMIT 1",
            (compound_id, field)).fetchone()
        return row["value"] if row["value"] is not None else f"NULL ({row['null_reason']})"

    print(f"\n--- Worked examples: CLEAN (first {examples}) ---")
    for row in conn.execute(
            "SELECT source_record_id, compound_id FROM identity_resolution_log WHERE status = 'clean' "
            "ORDER BY rowid LIMIT ?", (examples,)):
        cid = row["compound_id"]
        print(f"{row['source_record_id']}")
        print(f"  source SMILES        {prop(cid, 'source_canonical_smiles')}")
        print(f"  source InChIKey      {prop(cid, 'source_standard_inchi_key')}")
        print(f"  local InChIKey       {prop(cid, 'local_inchikey')}   <- equal")
        print(f"  standardised SMILES  {prop(cid, 'standardised_smiles')}")
        print(f"  standardised key     {prop(cid, 'standardised_inchikey')}")
        print(f"  steps that changed   {prop(cid, 'standardisation_steps_changed')}")

    print(f"\n--- Worked examples: CONFLICT (up to {examples} per type) ---")
    shown = False
    for conflict_type, _ in conflict_types:
        for row in conn.execute(
                "SELECT c.*, l.compound_id FROM identity_conflicts c JOIN identity_resolution_log l "
                "ON l.source_record_id = c.source_record_id WHERE c.conflict_type = ? ORDER BY c.conflict_id LIMIT ?",
                (conflict_type, examples)):
            shown = True
            print(f"{row['source_record_id']}  [{conflict_type}]")
            print(f"  source SMILES  {prop(row['compound_id'], 'source_canonical_smiles')}")
            print(f"  source value   {row['source_value']}")
            print(f"  local value    {row['local_value']}")
            print(f"  detail         {row['detail']}")
    if not shown:
        print("  none in this run")

    print(f"\n--- Worked examples: FAILED (up to {examples}) ---")
    failed = conn.execute(
        "SELECT l.source_record_id, l.failure_reason, s.canonical_smiles FROM identity_resolution_log l "
        "JOIN source_chembl_chemreps s ON s.chembl_id = l.source_record_id WHERE l.status = 'failed' LIMIT ?",
        (examples,)).fetchall()
    for row in failed:
        print(f"{row['source_record_id']}")
        print(f"  source SMILES  {row['canonical_smiles']}")
        print(f"  reason         {row['failure_reason']}")
    if not failed:
        print("  none in this run")

    print(f"\n--- Worked examples: RELATIONSHIPS (up to {examples} per type) ---")
    shown = False
    for kind, _ in relationship_counts:
        for row in conn.execute(
                "SELECT * FROM compound_relationships WHERE relationship_type = ? ORDER BY relationship_id LIMIT ?",
                (kind, examples)):
            shown = True
            records = {}
            for side in ("a", "b"):
                compound_id = row[f"compound_id_{side}"]
                source = conn.execute("SELECT source_record_id FROM compound_source_records WHERE compound_id = ?",
                                      (compound_id,)).fetchone()[0]
                records[side] = (source, prop(compound_id, "source_canonical_smiles"))
            print(f"[{kind}]  evidence: {row['evidence']}")
            print(f"  A {records['a'][0]:<15}{records['a'][1]}")
            print(f"  B {records['b'][0]:<15}{records['b'][1]}")
    if not shown:
        print("  none in this run")


def main() -> int:
    parser = argparse.ArgumentParser(description="Identity resolution on a test set of ChEMBL structures.")
    parser.add_argument("--size", type=int, default=DEFAULT_TEST_SET_SIZE)
    parser.add_argument("--offset", type=int, default=0, help="shift the sample to draw a second, non-overlapping set")
    parser.add_argument("--report", action="store_true", help="print the report without resolving anything")
    parser.add_argument("--rebuild", action="store_true",
                        help="first delete all compounds, properties, conflicts and relationships, then resolve")
    arguments = parser.parse_args()

    conn = db.connect()
    if arguments.rebuild and not arguments.report:
        print("Deleting previously resolved data (the staged source table is kept) ...")
        clear_derived_tables(conn)
    if not arguments.report:
        rows = select_test_set(conn, arguments.size, arguments.offset)
        print(f"Resolving {len(rows):,} source records (every k-th row, offset {arguments.offset}) ...")
        counts = run(conn, rows)
        print(f"This run: {counts}")
        if sum(counts.values()) != len(rows):
            raise RuntimeError("COUNT MISMATCH: outcomes do not add up to the number of records selected. STOP.")
    print_report(conn)
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
