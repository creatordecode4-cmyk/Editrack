"""Measure two known limits of the standardisation protocol on the resolved
compounds, so that docs/standardisation.md quotes measured numbers.

  1. Fixed point: is standardise(standardised structure) the same structure?
     Only structures that standardisation changed need checking; an unchanged
     structure is a fixed point by definition.
  2. Stereo: how many standardised structures carry less defined
     stereochemistry than the structure handed to the tautomer step
     (read from the stored standardisation_stereo_reduced flag).

Read-only. Run:  python scripts/measure_standardisation_limits.py
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from asthma_platform import config, standardise  # noqa: E402


def main() -> int:
    conn = sqlite3.connect(f"file:{config.DB_PATH}?mode=ro", uri=True)
    total = conn.execute("SELECT COUNT(*) FROM compounds").fetchone()[0]
    reduced = conn.execute(
        "SELECT COUNT(*) FROM compound_properties WHERE field_name = 'standardisation_stereo_reduced' "
        "AND value = 'yes'").fetchone()[0]
    changed = conn.execute(
        "SELECT a.source_record_id, a.value, b.value FROM compound_properties a JOIN compound_properties b "
        "ON a.compound_id = b.compound_id AND a.source_record_id = b.source_record_id "
        "JOIN compound_properties c ON a.compound_id = c.compound_id AND a.source_record_id = c.source_record_id "
        "WHERE a.field_name = 'standardised_smiles' AND b.field_name = 'standardised_inchikey' "
        "AND c.field_name = 'standardisation_steps_changed' AND c.value <> 'none'").fetchall()
    conn.close()

    not_fixed = []
    for record_id, smiles, inchikey in changed:
        again = standardise.standardise(smiles)
        if not again.ok or again.inchikey != inchikey:
            not_fixed.append(record_id)

    print(f"compounds: {total:,}")
    print(f"standardisation changed the structure: {len(changed):,}")
    print(f"standardised structure is NOT a fixed point (standardising it again gives a different InChIKey): "
          f"{len(not_fixed):,}")
    print(f"  examples: {', '.join(not_fixed[:5]) or '-'}")
    print(f"standardised structure has less defined stereochemistry (flag = yes): {reduced:,}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
