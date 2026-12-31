# Test fixtures

`chembl_37_sample_records.tsv` holds 14 records copied verbatim from ChEMBL
release 37 (`chembl_37_chemreps.txt.gz`) by `scripts/extract_test_fixture.py`.
It exists so the standardisation and identity tests run on real source
structures without the 279 MB download. No value in it was typed by hand.

ChEMBL data is from http://www.ebi.ac.uk/chembl - the version of ChEMBL is
chembl_37. Licence: CC BY-SA 3.0 (see `ATTRIBUTION.md`).
