"""Copy a handful of real ChEMBL records out of the staging table into
tests/fixtures/chembl_37_sample_records.tsv, so that the standardisation and
identity tests run on real source data without needing the 279 MB download.

Every value in the fixture is copied verbatim from ChEMBL. Nothing is typed in
by hand. Run:  python scripts/extract_test_fixture.py
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from asthma_platform import config  # noqa: E402

FIXTURE = config.PROJECT_ROOT / "tests" / "fixtures" / "chembl_37_sample_records.tsv"

# ChEMBL IDs, with the reason each one is in the fixture. The reasons describe
# what the Phase 1 run observed for the record; the tests check them again.
RECORDS = {
    "CHEMBL263879": "unchanged by standardisation",
    "CHEMBL501136": "unchanged by standardisation",
    "CHEMBL153534": "canonical tautomer differs from the source structure",
    "CHEMBL523576": "salt whose parent is CHEMBL1187837",
    "CHEMBL1187837": "parent of the salt CHEMBL523576",
    "CHEMBL181886": "charged salt: fragment removal and neutralisation",
    "CHEMBL91174": "doubly charged salt: fragment removal and neutralisation",
    "CHEMBL1447075": "same connectivity as CHEMBL1651006, stereochemistry not specified",
    "CHEMBL1651006": "same connectivity as CHEMBL1447075, stereochemistry specified",
    "CHEMBL4300298": "stereoisomer of CHEMBL6199623",
    "CHEMBL6199623": "stereoisomer of CHEMBL4300298",
    "CHEMBL4795376": "source InChIKey disagrees with the key computed from the source SMILES",
    "CHEMBL4861433": "source InChIKey disagrees with the key computed from the source SMILES",
    "CHEMBL1077164": "source record has an empty standard_inchi field",
}


def main() -> int:
    conn = sqlite3.connect(config.DB_PATH)
    lines = [
        f"# Source: ChEMBL release {config.CHEMBL_RELEASE}, file {config.CHEMBL_CHEMREPS_FILE}",
        f"# URL: {config.CHEMBL_BASE_URL}{config.CHEMBL_CHEMREPS_FILE}",
        "# Licence: CC BY-SA 3.0. ChEMBL data is from http://www.ebi.ac.uk/chembl - the version of ChEMBL is chembl_37.",
        "# Rows are copied verbatim from the source file. Do not edit by hand.",
        "\t".join(["chembl_id", "canonical_smiles", "standard_inchi", "standard_inchi_key", "source_row_number", "why_in_fixture"]),
    ]
    for chembl_id, why in RECORDS.items():
        row = conn.execute(
            "SELECT chembl_id, canonical_smiles, standard_inchi, standard_inchi_key, source_row_number "
            "FROM source_chembl_chemreps WHERE chembl_id = ?", (chembl_id,)).fetchone()
        if row is None:
            raise SystemExit(f"{chembl_id} is not in the staging table")
        lines.append("\t".join([row[0], row[1], row[2], row[3], str(row[4]), why]))
    FIXTURE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {len(RECORDS)} records to {FIXTURE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
