"""Phase 1 gate report. Checks each 'definition of done' criterion against the
database and the repository, and prints PASS or FAIL for each one.

Run:  python -m asthma_platform.gate_report

Exit code 0 only if every criterion passes. Phase 2 must not start otherwise.
"""

import subprocess
import sys

from asthma_platform import config, db, resolve, standardise

MIN_COMPOUNDS = 10_000


class Gate:
    def __init__(self):
        self.results: list[tuple[str, bool]] = []

    def criterion(self, title: str) -> None:
        print(f"\n== {title}")
        self._title = title
        self._ok = True

    def check(self, description: str, passed: bool, detail: str = "") -> None:
        mark = "ok  " if passed else "FAIL"
        print(f"   [{mark}] {description}" + (f"  ({detail})" if detail else ""))
        self._ok = self._ok and passed

    def close(self) -> None:
        print(f"   -> {'PASS' if self._ok else 'FAIL'}")
        self.results.append((self._title, self._ok))


def run_pytest(marker: str) -> tuple[bool, str]:
    completed = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-m", marker, "-p", "no:cacheprovider"],
        cwd=config.PROJECT_ROOT, capture_output=True, text=True,
    )
    lines = [line for line in completed.stdout.strip().splitlines() if line.strip()]
    return completed.returncode == 0, lines[-1] if lines else "no output"


def main() -> int:
    conn = db.connect()
    one = lambda sql, parameters=(): conn.execute(sql, parameters).fetchone()[0]  # noqa: E731
    gate = Gate()
    print(f"PHASE 1 GATE REPORT   generated {db.utc_now()}   ChEMBL release {config.CHEMBL_RELEASE}")

    # 1 ---------------------------------------------------------------------
    gate.criterion("1. 10,000+ compounds loaded, each with a locally computed InChIKey")
    compounds = one("SELECT COUNT(*) FROM compounds")
    gate.check(f"compounds table holds at least {MIN_COMPOUNDS:,} rows", compounds >= MIN_COMPOUNDS, f"{compounds:,}")
    with_local_key = one(
        "SELECT COUNT(*) FROM compounds c WHERE EXISTS (SELECT 1 FROM compound_properties p "
        "WHERE p.compound_id = c.compound_id AND p.field_name = 'local_inchikey' "
        "AND p.value = c.inchikey AND p.derivation IS NOT NULL)")
    gate.check("every compound's identity is a local_inchikey property marked as computed locally",
               with_local_key == compounds, f"{with_local_key:,} of {compounds:,}")
    recomputed_wrong = 0
    rows = conn.execute(
        "SELECT c.inchikey, p.value FROM compounds c JOIN compound_properties p ON p.compound_id = c.compound_id "
        "WHERE p.field_name = 'source_canonical_smiles'").fetchall()
    for inchikey, smiles in rows:
        if standardise.compute_local_identity(smiles).inchikey != inchikey:
            recomputed_wrong += 1
    gate.check("recomputing the InChIKey now, from the stored source SMILES, gives the stored key every time",
               recomputed_wrong == 0, f"{len(rows):,} recomputed, {recomputed_wrong} different")
    bad_skeleton = one("SELECT COUNT(*) FROM compounds WHERE inchikey_skeleton <> substr(inchikey, 1, 14)")
    gate.check("14-character skeleton block stored and indexed for every compound", bad_skeleton == 0)
    gate.close()

    # 2 ---------------------------------------------------------------------
    gate.criterion("2. Every field traceable to a source record and release version")
    properties = one("SELECT COUNT(*) FROM compound_properties")
    untraceable = one(
        "SELECT COUNT(*) FROM compound_properties p WHERE NOT EXISTS (SELECT 1 FROM source_chembl_chemreps s "
        "JOIN ingestion_log l ON l.ingestion_id = s.ingestion_id WHERE s.chembl_id = p.source_record_id "
        "AND l.source_db = p.source_db AND l.source_version = p.source_version AND l.retrieved_at = p.retrieved_at)")
    gate.check("every property row points at a staged source record, its release and its retrieval time",
               properties > 0 and untraceable == 0, f"{properties:,} property rows, {untraceable} untraceable")
    for field, column in (("source_canonical_smiles", "canonical_smiles"),
                          ("source_standard_inchi", "standard_inchi"),
                          ("source_standard_inchi_key", "standard_inchi_key")):
        altered = one(
            f"SELECT COUNT(*) FROM compound_properties p JOIN source_chembl_chemreps s "
            f"ON s.chembl_id = p.source_record_id WHERE p.field_name = ? AND COALESCE(p.value, '') <> s.{column}",
            (field,))
        gate.check(f"{field} is identical to the source file value", altered == 0, f"{altered} altered")
    unmarked = one(
        "SELECT COUNT(*) FROM compound_properties WHERE derivation IS NULL AND field_name NOT IN (?, ?, ?)",
        resolve.VERBATIM_FIELDS)
    gate.check("every locally computed value names the tool and version that produced it", unmarked == 0)
    silent_nulls = one("SELECT COUNT(*) FROM compound_properties WHERE value IS NULL AND null_reason IS NULL")
    nulls = one("SELECT COUNT(*) FROM compound_properties WHERE value IS NULL")
    gate.check("every missing value is NULL with a stated reason", silent_nulls == 0, f"{nulls} NULL values")
    orphans = one("SELECT COUNT(*) FROM compounds c WHERE NOT EXISTS "
                  "(SELECT 1 FROM compound_source_records r WHERE r.compound_id = c.compound_id)")
    gate.check("every compound is linked to at least one source record", orphans == 0)
    gate.close()

    # 3 ---------------------------------------------------------------------
    gate.criterion("3. Row counts verified against source release notes at every stage")
    logs = conn.execute("SELECT * FROM ingestion_log").fetchall()
    gate.check("ingestion_log has an entry for the source file", len(logs) >= 1)
    for log in logs:
        gate.check(
            f"{log['file_name']}: file rows = staged rows = release notes figure",
            log["count_check"] == "match" and log["rows_in_file"] == log["rows_loaded"] == log["rows_expected"],
            f"{log['rows_in_file']:,} = {log['rows_loaded']:,} = {log['rows_expected']:,}")
        gate.check(f"{log['file_name']}: SHA-256 equals the checksum published by the source",
                   log["sha256"] == log["sha256_expected"])
    staged = one("SELECT COUNT(*) FROM source_chembl_chemreps")
    gate.check("staging table still holds exactly the verified number of rows",
               bool(logs) and staged == logs[0]["rows_loaded"], f"{staged:,}")
    examined = one("SELECT COUNT(*) FROM identity_resolution_log")
    by_status = dict(conn.execute("SELECT status, COUNT(*) FROM identity_resolution_log GROUP BY status"))
    clean, conflict, failed = (by_status.get(s, 0) for s in ("clean", "conflict", "failed"))
    gate.check("identity resolution: clean + conflict + failed = records examined",
               clean + conflict + failed == examined, f"{clean:,} + {conflict:,} + {failed:,} = {examined:,}")
    linked = one("SELECT COUNT(*) FROM compound_source_records")
    gate.check("every record that did not fail is linked to a compound", linked == clean + conflict, f"{linked:,}")
    expected_properties = (clean + conflict) * (len(resolve.VERBATIM_FIELDS) + len(resolve.COMPUTED_FIELDS))
    gate.check("property rows = resolved records x fields per record", properties == expected_properties,
               f"{properties:,} = {clean + conflict:,} x {len(resolve.VERBATIM_FIELDS) + len(resolve.COMPUTED_FIELDS)}")
    gate.close()

    # 4 ---------------------------------------------------------------------
    gate.criterion("4. A documented, tested standardisation protocol")
    document = config.PROJECT_ROOT / "docs" / "standardisation.md"
    gate.check("docs/standardisation.md exists", document.exists() and document.stat().st_size > 1000)
    test_file = config.PROJECT_ROOT / "tests" / "test_step3_identity.py"
    gate.check("tests/test_step3_identity.py exists", test_file.exists())
    with_original = one("SELECT COUNT(DISTINCT compound_id) FROM compound_properties "
                        "WHERE field_name = 'source_canonical_smiles' AND value IS NOT NULL")
    gate.check("the original structure is kept for every compound, next to the standardised one",
               with_original == compounds, f"{with_original:,} of {compounds:,}")
    gate.close()

    # 5 ---------------------------------------------------------------------
    gate.criterion("5. Identity conflicts recorded, not silently resolved")
    disagreements = one(
        "SELECT COUNT(*) FROM compound_properties a JOIN compound_properties b "
        "ON a.compound_id = b.compound_id AND a.source_record_id = b.source_record_id "
        "WHERE a.field_name = 'local_inchikey' AND b.field_name = 'source_standard_inchi_key' AND a.value <> b.value")
    recorded = one("SELECT COUNT(*) FROM identity_conflicts WHERE conflict_type = 'inchikey_mismatch'")
    gate.check("every local-vs-source InChIKey disagreement has a row in identity_conflicts",
               disagreements == recorded, f"{disagreements} disagreements, {recorded} recorded")
    unlogged = one("SELECT COUNT(*) FROM identity_resolution_log l WHERE l.status = 'conflict' AND NOT EXISTS "
                   "(SELECT 1 FROM identity_conflicts c WHERE c.source_record_id = l.source_record_id)")
    mislabelled = one("SELECT COUNT(*) FROM identity_conflicts c WHERE NOT EXISTS (SELECT 1 FROM "
                      "identity_resolution_log l WHERE l.source_record_id = c.source_record_id AND l.status = 'conflict')")
    gate.check("records marked 'conflict' and rows in identity_conflicts agree in both directions",
               unlogged == 0 and mislabelled == 0)
    both_kept = one("SELECT COUNT(*) FROM identity_conflicts WHERE source_value IS NULL OR local_value IS NULL")
    gate.check("both the source value and the local value are kept for every conflict", both_kept == 0,
               f"{one('SELECT COUNT(*) FROM identity_conflicts')} conflict rows")
    gate.close()

    # 6 ---------------------------------------------------------------------
    gate.criterion("6. ATTRIBUTION.md and docs/data_sources.md written")
    attribution = config.PROJECT_ROOT / "ATTRIBUTION.md"
    text = attribution.read_text(encoding="utf-8") if attribution.exists() else ""
    gate.check("ATTRIBUTION.md records the CC BY-SA 3.0 licence", "CC BY-SA 3.0" in text)
    gate.check("ATTRIBUTION.md records the required citation", "52(D1):D1180-D1192" in text and "Zdrazil" in text)
    gate.check("ATTRIBUTION.md records the share-alike obligation on derived data", "Share-alike obligation" in text)
    sources = config.PROJECT_ROOT / "docs" / "data_sources.md"
    gate.check("docs/data_sources.md exists", sources.exists() and sources.stat().st_size > 1000)
    gate.close()

    # 7 ---------------------------------------------------------------------
    gate.criterion("7. Tests passing, including the live API tests")
    passed, summary = run_pytest("not live")
    gate.check("offline tests", passed, summary)
    passed, summary = run_pytest("live")
    gate.check("live PubChem API tests", passed, summary)
    gate.close()

    conn.close()
    print("\n" + "=" * 72)
    for title, ok in gate.results:
        print(f"  {'PASS' if ok else 'FAIL'}  {title}")
    all_passed = all(ok for _, ok in gate.results)
    print("=" * 72)
    print("PHASE 1 GATE: " + ("PASSED - Phase 2 may start." if all_passed
                              else "NOT PASSED - stay in Phase 1 until every criterion passes."))
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
