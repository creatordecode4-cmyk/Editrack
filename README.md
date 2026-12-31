# Asthma research platform - Phase 1: data foundation

A provenance-first chemical data layer for asthma research. This repository is
**Phase 1 of 4**: download openly licensed source data, verify it, and resolve
chemical identity. There are no AI agents, no web interface and no 3D
visualisation here; those are later phases and depend on this layer.

This is a research data system. It gives no dosing, synthesis, therapeutic or
safety information.

ChEMBL data is from http://www.ebi.ac.uk/chembl - the version of ChEMBL is
chembl_37. See `ATTRIBUTION.md` for the licence (CC BY-SA 3.0) and citation.

## Run it

```
pip install -r requirements.txt                 # Python 3.11+
python -m asthma_platform.load_chembl           # Step 1: download + load + row-count check
python -m asthma_platform.resolve               # Step 3: identity resolution, 10,000-compound test set
python -m asthma_platform.gate_report           # prints PASS / FAIL for every Phase 1 gate criterion
pytest -m "not live"                            # offline tests
pytest -m live                                  # live PubChem API tests (need an unblocked network)
```

The first command downloads 279 MB into `data/raw/` once. A file that is
already there and matches its published SHA-256 is never downloaded again.
The database is written to `data/asthma_platform.sqlite` (about 900 MB).
Neither is committed to git.

## Layout

| Path | What it is |
| --- | --- |
| `sql/schema.sql` | The whole schema, in plain SQL |
| `asthma_platform/fetch.py` | Resumable, checksummed download |
| `asthma_platform/load_chembl.py` | Step 1: staging table + row-count check against the release notes |
| `asthma_platform/pubchem.py` | Step 2: PubChem client (throttle header, cache, retries) |
| `asthma_platform/standardise.py` | Step 3: the five-step standardisation protocol, local InChIKey |
| `asthma_platform/resolve.py` | Step 3: compounds, per-field provenance, conflicts, relationships |
| `asthma_platform/gate_report.py` | The Phase 1 gate |
| `docs/data_sources.md` | What each source's own pages said on the day they were checked |
| `docs/standardisation.md` | The standardisation protocol and its known limits |
| `ATTRIBUTION.md` | Licences, citation, share-alike obligation |

## Rules this code follows

1. Only openly licensed sources. Never DrugBank, CAS Common Chemistry or ZINC.
2. No chemical value is ever written from memory. Every SMILES, InChI and
   InChIKey is either copied from a downloaded source record or computed from
   one with RDKit, and says which.
3. Every stored value carries its source database, source record ID, source
   release and retrieval time. A missing value is NULL with a reason.
4. A row count that does not match the source's release notes stops the run.
5. Salts, free bases and stereoisomers are separate records linked by
   relationship rows. They are never merged.
