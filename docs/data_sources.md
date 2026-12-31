# Data sources - what was actually found (Step 0)

Checked on **2026-12-31 (UTC)**. Everything below was read from the source's
own page or file on that date. Nothing here is written from memory. Where a
page could not be read, that is stated and no figure is given.

| Source | Page or file | Result |
| --- | --- | --- |
| ChEMBL | release notes, checksums, README, LICENSE, downloads page | Read. All figures confirmed. |
| PubChem | programmatic access page, dynamic request throttling page | Read. Policy recorded below. |
| PubChem | live PUG-REST call | **Refused: this network address is on PubChem's block list.** |
| NCBI E-utilities | https://www.ncbi.nlm.nih.gov/books/NBK25497/ | **Did not load (bot check). Limits NOT recorded.** |

## 1. ChEMBL

Pages and files read:

* https://chembl.gitbook.io/chembl-interface-documentation/downloads
  - "ChEMBLdb | Current Release 37 | Last Update May 2026".
  - Release DOI for CHEMBL37: https://doi.org/10.6019/CHEMBL.database.37
* https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/latest/ and
  https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_37/
  - Both directories list the same ChEMBL 37 files and serve the same
    `checksums.txt`. The project downloads from the release-specific directory
    because `latest/` will point at ChEMBL 38 when that is published.
* `chembl_37_release_notes.txt` (12,208 bytes): "This version of the database,
  prepared on 01/05/2026 contains:"

| Figure in the release notes | Value | Figure given in the Phase 1 brief | Status |
| --- | ---: | ---: | --- |
| compounds | 2,921,148 | 2,921,148 | confirmed |
| ... of which have mol files | 2,897,819 | (not given) | used as the expected row count |
| compound records (non-unique compounds) | 3,824,604 | (not given) | noted |
| activities | 24,527,044 | 24,527,044 | confirmed |
| assays | 1,970,438 | 1,970,438 | confirmed |
| targets | 18,552 | 18,552 | confirmed |
| documents | 101,100 | 101,100 | confirmed |

**Important for the row-count check.** The release notes line reads
"2,921,148 compounds (of which 2,897,819 have mol files)". The chemreps file
lists chemical representations, so it can only contain compounds that have a
structure. The expected row count for `chembl_37_chemreps.txt.gz` is therefore
**2,897,819**, not 2,921,148. The 23,329 compounds without a mol file
(for example biologics) are not in this file and are not in Phase 1.

Files (sizes from the directory listing and HTTP headers):

| File | Size | Published SHA-256 (`checksums.txt`) |
| --- | --- | --- |
| `chembl_37_chemreps.txt.gz` | 292,540,141 bytes (279 MiB) | `ea6181ce8dc7af41974e35b92e1febb0c9dcbe2c62f7ccc4a5d983ac19f696e7` |
| `chembl_37_sqlite.tar.gz` | 5.4 GiB (not downloaded; Phase 2) | `33c203740555f96067710cdfc1c3c55d890660e5908ec5cbf5817492c290d281` |

The chemreps file is tab-separated with the header
`chembl_id`, `canonical_smiles`, `standard_inchi`, `standard_inchi_key`.
The server supports HTTP range requests (`Accept-Ranges: bytes`), which the
downloader uses to resume an interrupted transfer.

Licence, read from `README` and `LICENSE` in the release directory and from
the "About" documentation page: **Creative Commons Attribution-ShareAlike 3.0
Unported**. Attribution wording and the citation are in `ATTRIBUTION.md`.

## 2. PubChem PUG-REST

Pages read (the site needs JavaScript; the text was read from the rendered
page and from the markdown file the page itself loads):

* https://pubchem.ncbi.nlm.nih.gov/docs/programmatic-access - "Last updated: May 19, 2025"
* https://pubchem.ncbi.nlm.nih.gov/docs/dynamic-request-throttling - "Last updated: August 19, 2026"
* https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest (request syntax and status codes)

### Usage policy, as written on the page

> We ask that any user, application, or organization not make more than
> 5 requests per second, in order to avoid overloading these servers. [...]
> We cannot offer API keys or whitelists to exceed these limits.

* **Hard ceiling used by the client: 5 requests per second.** This is the only
  numeric limit stated on the pages that were read. No per-minute figure is
  stated there, so the client applies none from memory.
* "PubChem has a standard time limit of 30 seconds per web service request."
* HTTP 503 "may be returned when the server is temporarily unable to service
  your request due to maintenance downtime or capacity problems. (Please try
  again later.) Please also note that an HTML document may be returned."
* For large volumes PubChem asks for bulk downloads rather than many requests.

### Dynamic throttling, as written on the page

Every PUG-REST response carries a header of this form:

```
X-Throttling-Control: Request Count status: Green (0%), Request Time status: Green (0%), Service status: Green (20%)
```

Request Count and Request Time describe *this client's* usage:

| State | Meaning on the page |
| --- | --- |
| Green | less than 50% of the permitted request limit has been used |
| Yellow | between 50% and 75% of the request limit has been used |
| Red | more than 75% of the request limit has been reached |
| Black | the limit has been exceeded and requests are being blocked |

Service status describes the server: Idle (Green), Moderate (Yellow),
Busy (Red), Overloaded (Black). Because requests are load-balanced over many
server instances, PubChem says to moderate request speed "according to the
worst-case usage feedback received". The client therefore acts on the worst of
the three indicators.

"Requests exceeding limits are rejected (HTTP 503 error). If the user
continuously exceeds the limit, they will be blocked for a period of time."

### PUG-REST status codes relevant to retries (from the PUG REST page)

| HTTP | Code | Meaning |
| --- | --- | --- |
| 400 | PUGREST.BadRequest | Request is improperly formed |
| 503 | PUGREST.ServerBusy | Too many requests or server is busy, retry later |
| 504 | PUGREST.Timeout | The request timed out |

Identifiers can be given as a "comma-separated list of positive integers
(e.g. cid, sid, aid)", which is what the client uses to batch CIDs.

### What a live call returned on 2026-12-31

`X-Throttling-Control` was confirmed present on a live PUG-REST response.
The single test call was, however, **refused**:

```
HTTP 503
x-throttling-control: Request Count status: Green (0%), Request Time status: Green (0%),
                      Service status: Green (20%), Message: On the blacklist. (...)
{"Fault": {"Code": "PUGREST.ServerBusy", "Message": "Too many requests or server too busy"}}
```

This was the first PUG-REST request this project ever sent, so the block is
not caused by this project. The request left through a shared cloud network
address, and PubChem's throttling page explains that shared addresses of
"internet service providers or cloud platforms" get caught when others
overuse the service. The block was respected: no retry loop was run and no
other route to PubChem was tried. Consequences:

* The client treats a header containing a block-list message as a hard stop.
* **The live API tests cannot pass from this cloud environment** until the
  address is unblocked. They need to be run from a network that PubChem has
  not blocked (for example the project owner's own computer).

## 3. NCBI E-utilities (PubMed)

https://www.ncbi.nlm.nih.gov/books/NBK25497/ **did not load.** The server
returned a bot-check page ("Checking your browser - reCAPTCHA ... Checking
your browser before accessing www.ncbi.nlm.nih.gov") instead of the document.
The check was not bypassed.

* The E-utilities rate limits, with and without an API key, are therefore
  **not verified and not recorded here**.
* Phase 1 contains no E-utilities client, so no unverified limit is used
  anywhere in the code.
* Before any PubMed / E-utilities code is written (Phase 2), a person must open
  that page in a browser and the limits must be added to this file.

## 4. Sources allowed by the brief but not used in Phase 1

UniProt, RCSB PDB, Europe PMC, ClinicalTrials.gov and LOTUS are allowed
sources. Phase 1 does not contact them, and their current terms and rate
limits have **not** been checked yet. Each must be checked and added to this
file before its first use.

## 5. Sources that must never be used

DrugBank, CAS Common Chemistry and ZINC, as set out in the project brief.
