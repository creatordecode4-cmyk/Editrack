"""Step 3 tests: the standardisation protocol and identity resolution.

Every structure used here is a real ChEMBL 37 record read from
tests/fixtures/chembl_37_sample_records.tsv, or is derived from one of those
records with RDKit inside the test. Expected identifiers are taken from the
source records themselves. No structure or identifier is written by hand.
The only made-up inputs are deliberately invalid placeholder strings.
"""

from pathlib import Path

import pytest
from rdkit import Chem
from rdkit.Chem.MolStandardize import rdMolStandardize

from asthma_platform import db, resolve, standardise

FIXTURE = Path(__file__).parent / "fixtures" / "chembl_37_sample_records.tsv"
RETRIEVED_AT = "2026-12-31T05:34:00Z"

UNCHANGED = ["CHEMBL263879", "CHEMBL501136"]
TAUTOMER = "CHEMBL153534"
SALT, SALT_PARENT = "CHEMBL523576", "CHEMBL1187837"
CHARGED_SALTS = ["CHEMBL181886", "CHEMBL91174"]
SAME_CONNECTIVITY_PAIR = ("CHEMBL1447075", "CHEMBL1651006")
STEREOISOMER_PAIR = ("CHEMBL4300298", "CHEMBL6199623")
CONFLICTS = ["CHEMBL4795376", "CHEMBL4861433"]
EMPTY_SOURCE_INCHI = "CHEMBL1077164"


def load_fixture() -> dict[str, dict]:
    records = {}
    columns = None
    for line in FIXTURE.read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        fields = line.split("\t")
        if columns is None:
            columns = fields
            continue
        record = dict(zip(columns, fields))
        records[record["chembl_id"]] = record
    return records


RECORDS = load_fixture()
AGREEING = [chembl_id for chembl_id in RECORDS if chembl_id not in CONFLICTS]


def smiles(chembl_id):
    return RECORDS[chembl_id]["canonical_smiles"]


def source_key(chembl_id):
    return RECORDS[chembl_id]["standard_inchi_key"]


# ----- local InChIKey ----------------------------------------------------

@pytest.mark.parametrize("chembl_id", AGREEING)
def test_local_inchikey_is_computed_and_agrees_with_the_source(chembl_id):
    local = standardise.compute_local_identity(smiles(chembl_id))
    assert local.ok
    assert len(local.inchikey) == 27
    assert local.inchikey == source_key(chembl_id)


@pytest.mark.parametrize("chembl_id", CONFLICTS)
def test_local_inchikey_can_disagree_with_the_source(chembl_id):
    local = standardise.compute_local_identity(smiles(chembl_id))
    assert local.ok
    assert local.inchikey != source_key(chembl_id)
    assert standardise.skeleton(local.inchikey) == standardise.skeleton(source_key(chembl_id))


def test_local_identity_does_not_standardise():
    """A salt keeps its salt InChIKey: the original structure is never altered."""
    local = standardise.compute_local_identity(smiles(SALT))
    assert local.inchikey == source_key(SALT)
    assert local.inchikey != source_key(SALT_PARENT)


@pytest.mark.parametrize("bad", ["", "   ", None, "not-a-structure"])
def test_unusable_input_fails_with_a_reason(bad):
    local = standardise.compute_local_identity(bad)
    assert local.ok is False and local.inchikey is None and local.failure_reason
    standardised = standardise.standardise(bad)
    assert standardised.ok is False and standardised.inchikey is None and standardised.failure_reason


def test_skeleton_is_the_first_14_characters():
    key = source_key(UNCHANGED[0])
    assert standardise.skeleton(key) == key[:14]
    assert len(standardise.skeleton(key)) == 14


# ----- the five standardisation steps -------------------------------------

@pytest.mark.parametrize("chembl_id", UNCHANGED)
def test_an_already_standard_structure_is_left_alone(chembl_id):
    result = standardise.standardise(smiles(chembl_id))
    assert result.ok
    assert result.steps_that_changed == []
    assert result.inchikey == source_key(chembl_id)


def test_step2_explicit_hydrogens_are_removed():
    with_hydrogens = Chem.MolToSmiles(Chem.AddHs(Chem.MolFromSmiles(smiles(UNCHANGED[1]))))
    assert "[H]" in with_hydrogens
    result = standardise.standardise(with_hydrogens)
    assert result.ok
    assert "remove_explicit_hydrogens" in result.steps_that_changed
    assert "[H]" not in result.smiles
    assert result.inchikey == source_key(UNCHANGED[1])


def test_step3_salt_is_stripped_to_the_largest_organic_fragment():
    result = standardise.standardise(smiles(SALT))
    assert result.ok
    assert "." in smiles(SALT) and "." not in result.smiles
    assert "largest_organic_fragment" in result.steps_that_changed
    # The parent of the salt is itself a ChEMBL record: the keys must meet.
    assert result.inchikey == source_key(SALT_PARENT)


@pytest.mark.parametrize("chembl_id", CHARGED_SALTS)
def test_step4_charges_are_neutralised(chembl_id):
    result = standardise.standardise(smiles(chembl_id))
    assert result.ok
    assert "largest_organic_fragment" in result.steps_that_changed
    assert "neutralise_charges" in result.steps_that_changed
    molecule = Chem.MolFromSmiles(result.smiles)
    assert len(Chem.GetMolFrags(molecule)) == 1
    assert all(atom.GetFormalCharge() == 0 for atom in molecule.GetAtoms())


def test_step5_every_tautomer_gets_the_same_standardised_key():
    expected = standardise.standardise(smiles(TAUTOMER))
    assert expected.ok and "canonical_tautomer" in expected.steps_that_changed
    tautomers = rdMolStandardize.TautomerEnumerator().Enumerate(Chem.MolFromSmiles(smiles(TAUTOMER)))
    forms = sorted({Chem.MolToSmiles(tautomer) for tautomer in tautomers})
    assert len(forms) > 1
    for form in forms:
        assert standardise.standardise(form).inchikey == expected.inchikey


@pytest.mark.parametrize("chembl_id", UNCHANGED + [TAUTOMER, SALT, SALT_PARENT] + CHARGED_SALTS)
def test_standardising_twice_changes_nothing_more(chembl_id):
    once = standardise.standardise(smiles(chembl_id))
    twice = standardise.standardise(once.smiles)
    assert twice.ok
    assert twice.inchikey == once.inchikey
    assert twice.steps_that_changed == []


def test_stereochemistry_away_from_tautomeric_centres_is_kept():
    first, second = (standardise.standardise(smiles(chembl_id)) for chembl_id in STEREOISOMER_PAIR)
    assert first.ok and second.ok
    assert first.inchikey != second.inchikey
    assert standardise.skeleton(first.inchikey) == standardise.skeleton(second.inchikey)


def test_tautomer_step_keeps_stereochemistry_where_the_centre_survives():
    """RDKit's default would strip stereo next to tautomerisable groups. The
    protocol keeps it: each record of this pair keeps every defined stereocentre
    and stereo double bond that its source structure has."""
    for chembl_id in STEREOISOMER_PAIR:
        result = standardise.standardise(smiles(chembl_id))
        assert result.stereo_reduced_by_tautomer_step is False
        assert standardise.defined_stereo_count(result.smiles) == standardise.defined_stereo_count(smiles(chembl_id))


def test_known_limit_stereo_is_lost_when_the_canonical_tautomer_flattens_the_centre():
    """Documented in docs/standardisation.md: the standardised key is a grouping
    key, not an identity. In the canonical tautomer of this record the
    stereocentre is no longer a stereocentre, so the stereo-defined record and
    the stereo-undefined record share a standardised key. The loss is flagged,
    and the records' own InChIKeys stay different."""
    plain, stereo = SAME_CONNECTIVITY_PAIR
    assert source_key(plain) != source_key(stereo)
    with_stereo = standardise.standardise(smiles(stereo))
    assert with_stereo.stereo_reduced_by_tautomer_step is True
    assert with_stereo.inchikey == standardise.standardise(smiles(plain)).inchikey


# ----- identity resolution into the database ------------------------------

def staged(tmp_path, extra_rows=()):
    """A database whose staging table holds the fixture records (plus extras)."""
    conn = db.connect(tmp_path / "test.sqlite")
    conn.execute(
        "INSERT INTO ingestion_log (ingestion_id, source_db, source_version, file_name, download_url, sha256, "
        "file_size_bytes, retrieved_at, count_check) VALUES (1, 'ChEMBL', '37', 'fixture.tsv', "
        "'https://example.org/fixture.tsv', ?, 1, ?, 'match')", ("0" * 64, RETRIEVED_AT))
    rows = [(int(r["source_row_number"]), r["chembl_id"], r["canonical_smiles"], r["standard_inchi"],
             r["standard_inchi_key"], 1) for r in RECORDS.values()]
    rows += [(*row, 1) for row in extra_rows]
    conn.executemany("INSERT INTO source_chembl_chemreps VALUES (?, ?, ?, ?, ?, ?)", rows)
    conn.commit()
    return conn


def resolve_all(conn):
    ids = [row[0] for row in conn.execute("SELECT chembl_id FROM source_chembl_chemreps")]
    return resolve.run(conn, resolve.select_records(conn, ids), progress_every=0)


def compound_of(conn, chembl_id):
    return conn.execute(
        "SELECT c.* FROM compounds c JOIN compound_source_records r ON r.compound_id = c.compound_id "
        "WHERE r.source_record_id = ?", (chembl_id,)).fetchone()


def properties_of(conn, chembl_id):
    return {row["field_name"]: row for row in conn.execute(
        "SELECT * FROM compound_properties WHERE source_record_id = ?", (chembl_id,))}


@pytest.fixture(scope="module")
def resolved(tmp_path_factory):
    conn = staged(tmp_path_factory.mktemp("resolved"))
    counts = resolve_all(conn)
    return conn, counts


def test_outcome_counts_add_up(resolved):
    conn, counts = resolved
    assert counts == {"clean": len(RECORDS) - len(CONFLICTS), "conflict": len(CONFLICTS), "failed": 0,
                      "skipped_already_resolved": 0}
    assert conn.execute("SELECT COUNT(*) FROM compounds").fetchone()[0] == len(RECORDS)


def test_every_compound_is_keyed_by_its_locally_computed_inchikey(resolved):
    conn, _ = resolved
    for chembl_id in RECORDS:
        compound = compound_of(conn, chembl_id)
        local = standardise.compute_local_identity(smiles(chembl_id))
        assert compound["inchikey"] == local.inchikey
        assert compound["inchikey_skeleton"] == local.inchikey[:14]
        assert properties_of(conn, chembl_id)["local_inchikey"]["value"] == local.inchikey


def test_conflicts_are_recorded_and_not_resolved(resolved):
    conn, _ = resolved
    for chembl_id in CONFLICTS:
        status = conn.execute("SELECT status FROM identity_resolution_log WHERE source_record_id = ?",
                              (chembl_id,)).fetchone()[0]
        assert status == "conflict"
        conflict = conn.execute(
            "SELECT * FROM identity_conflicts WHERE source_record_id = ? AND conflict_type = 'inchikey_mismatch'",
            (chembl_id,)).fetchone()
        assert conflict["source_value"] == source_key(chembl_id)
        assert conflict["local_value"] == compound_of(conn, chembl_id)["inchikey"]
        assert conflict["source_value"] != conflict["local_value"]
        # Both values stay on the compound: the source's key is not thrown away.
        properties = properties_of(conn, chembl_id)
        assert properties["source_standard_inchi_key"]["value"] == source_key(chembl_id)
        assert properties["local_inchikey"]["value"] == conflict["local_value"]
    assert conn.execute("SELECT COUNT(DISTINCT source_record_id) FROM identity_conflicts").fetchone()[0] == len(CONFLICTS)


def test_original_structure_is_kept_next_to_the_standardised_one(resolved):
    conn, _ = resolved
    for chembl_id in RECORDS:
        properties = properties_of(conn, chembl_id)
        assert properties["source_canonical_smiles"]["value"] == smiles(chembl_id)
        assert properties["standardised_smiles"]["value"]
    salt = properties_of(conn, SALT)
    assert salt["source_canonical_smiles"]["value"] != salt["standardised_smiles"]["value"]


def test_every_property_carries_its_own_provenance(resolved):
    conn, _ = resolved
    rows = conn.execute("SELECT * FROM compound_properties").fetchall()
    assert len(rows) == len(RECORDS) * (len(resolve.VERBATIM_FIELDS) + len(resolve.COMPUTED_FIELDS))
    for row in rows:
        assert row["source_db"] == "ChEMBL"
        assert row["source_record_id"] in RECORDS
        assert row["source_version"] == "37"
        assert row["retrieved_at"] == RETRIEVED_AT
        if row["field_name"] in resolve.VERBATIM_FIELDS:
            assert row["derivation"] is None
        else:
            assert "RDKit" in row["derivation"]
        assert (row["value"] is None) == (row["null_reason"] is not None)


def test_stereo_loss_in_the_standardised_structure_is_flagged_per_record(resolved):
    conn, _ = resolved
    plain, stereo = SAME_CONNECTIVITY_PAIR
    assert properties_of(conn, stereo)["standardisation_stereo_reduced"]["value"] == "yes"
    assert properties_of(conn, plain)["standardisation_stereo_reduced"]["value"] == "no"
    for chembl_id in STEREOISOMER_PAIR:
        assert properties_of(conn, chembl_id)["standardisation_stereo_reduced"]["value"] == "no"


def test_missing_source_value_is_null_with_a_reason(resolved):
    conn, _ = resolved
    assert RECORDS[EMPTY_SOURCE_INCHI]["standard_inchi"] == ""
    missing = properties_of(conn, EMPTY_SOURCE_INCHI)["source_standard_inchi"]
    assert missing["value"] is None
    assert "empty" in missing["null_reason"]
    assert conn.execute("SELECT COUNT(*) FROM identity_conflicts WHERE source_record_id = ?",
                        (EMPTY_SOURCE_INCHI,)).fetchone()[0] == 0


def relationship(conn, kind, id_a, id_b):
    a, b = compound_of(conn, id_a)["compound_id"], compound_of(conn, id_b)["compound_id"]
    return conn.execute(
        "SELECT * FROM compound_relationships WHERE relationship_type = ? AND "
        "((compound_id_a = ? AND compound_id_b = ?) OR (compound_id_a = ? AND compound_id_b = ?))",
        (kind, a, b, b, a)).fetchone()


def test_salt_and_parent_are_separate_records_linked_by_a_relationship(resolved):
    conn, _ = resolved
    salt, parent = compound_of(conn, SALT), compound_of(conn, SALT_PARENT)
    assert salt["compound_id"] != parent["compound_id"]
    assert salt["inchikey"] != parent["inchikey"]
    link = relationship(conn, "standardises_to", SALT, SALT_PARENT)
    assert link is not None
    assert (link["compound_id_a"], link["compound_id_b"]) == (salt["compound_id"], parent["compound_id"])
    assert parent["inchikey"] in link["evidence"]


@pytest.mark.parametrize("pair", [SAME_CONNECTIVITY_PAIR, STEREOISOMER_PAIR])
def test_stereoisomers_are_separate_records_linked_by_same_connectivity(resolved, pair):
    conn, _ = resolved
    first, second = compound_of(conn, pair[0]), compound_of(conn, pair[1])
    assert first["compound_id"] != second["compound_id"]
    assert first["inchikey"] != second["inchikey"]
    assert first["inchikey_skeleton"] == second["inchikey_skeleton"]
    assert relationship(conn, "same_connectivity", *pair) is not None


def test_unrelated_records_are_not_linked(resolved):
    conn, _ = resolved
    for kind in ("standardises_to", "same_standardised_parent", "same_connectivity"):
        assert relationship(conn, kind, UNCHANGED[0], UNCHANGED[1]) is None


def test_second_run_adds_nothing(resolved):
    conn, _ = resolved
    before = [conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in
              ("compounds", "compound_properties", "identity_conflicts", "compound_relationships")]
    counts = resolve_all(conn)
    after = [conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in
             ("compounds", "compound_properties", "identity_conflicts", "compound_relationships")]
    assert counts["skipped_already_resolved"] == len(RECORDS)
    assert before == after


def test_a_record_that_cannot_be_parsed_is_logged_as_failed(tmp_path):
    bad = (9_000_001, "TEST_UNPARSEABLE", "not-a-structure", "placeholder", "placeholder")
    conn = staged(tmp_path, extra_rows=[bad])
    counts = resolve.run(conn, resolve.select_records(conn, ["TEST_UNPARSEABLE"]), progress_every=0)
    assert counts["failed"] == 1
    log = conn.execute("SELECT * FROM identity_resolution_log WHERE source_record_id = 'TEST_UNPARSEABLE'").fetchone()
    assert log["status"] == "failed" and log["failure_reason"] and log["compound_id"] is None
    assert conn.execute("SELECT COUNT(*) FROM compounds").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM compound_properties").fetchone()[0] == 0


def test_two_source_records_with_one_structure_are_recorded_as_a_conflict(tmp_path):
    original = RECORDS[UNCHANGED[1]]
    copy = (9_000_002, "TEST_DUPLICATE", original["canonical_smiles"], original["standard_inchi"],
            original["standard_inchi_key"])
    conn = staged(tmp_path, extra_rows=[copy])
    resolve.run(conn, resolve.select_records(conn, [UNCHANGED[1], "TEST_DUPLICATE"]), progress_every=0)
    assert conn.execute("SELECT COUNT(*) FROM compounds").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM compound_source_records").fetchone()[0] == 2
    conflict = conn.execute("SELECT * FROM identity_conflicts").fetchone()
    assert conflict["conflict_type"] == "duplicate_local_inchikey"
    assert conflict["source_record_id"] == "TEST_DUPLICATE"
    assert UNCHANGED[1] in conflict["detail"]


def test_test_set_selection_is_reproducible_and_evenly_spread(tmp_path):
    conn = db.connect(tmp_path / "test.sqlite")
    conn.execute(
        "INSERT INTO ingestion_log (ingestion_id, source_db, source_version, file_name, download_url, sha256, "
        "file_size_bytes, retrieved_at) VALUES (1, 'ChEMBL', '37', 'f', 'u', ?, 1, ?)", ("0" * 64, RETRIEVED_AT))
    conn.executemany("INSERT INTO source_chembl_chemreps VALUES (?, ?, 'placeholder', 'placeholder', 'placeholder', 1)",
                     [(number, f"TEST{number}") for number in range(1, 104)])
    first = [row["source_row_number"] for row in resolve.select_test_set(conn, size=10)]
    again = [row["source_row_number"] for row in resolve.select_test_set(conn, size=10)]
    shifted = [row["source_row_number"] for row in resolve.select_test_set(conn, size=10, offset=1)]
    assert first == again == [1, 11, 21, 31, 41, 51, 61, 71, 81, 91]
    assert shifted == [2, 12, 22, 32, 42, 52, 62, 72, 82, 92]
    assert set(first).isdisjoint(shifted)
