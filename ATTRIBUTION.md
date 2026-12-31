# Attribution and licences

This file records the licence, required attribution and obligations for every
data source whose records are stored in or redistributed by this project.
It was written from the sources' own files, read on 2026-12-31 (see
`docs/data_sources.md` for exactly what was fetched).

## ChEMBL

ChEMBL data is from http://www.ebi.ac.uk/chembl - the version of ChEMBL is chembl_37.

| | |
| --- | --- |
| Release used | ChEMBL 37 (`chembl_37`), prepared 2026-05-01 |
| Release DOI | https://doi.org/10.6019/CHEMBL.database.37 |
| Licence | Creative Commons Attribution-ShareAlike 3.0 Unported (CC BY-SA 3.0) |
| Licence text | https://creativecommons.org/licenses/by-sa/3.0/ and the `LICENSE` file in the release directory |
| Where the licence was read | `LICENSE` and `README` in https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_37/ |

### Required attribution

The ChEMBL `README` asks that the attribution "contain the url of the ChEMBL
resource, and also the release version", and that it "be visible on the entry
portal for a web resource in which ChEMBL is integrated, or contained with the
documentation for any further distribution". The sentence at the top of this
section is that attribution. It must be carried into any later interface
(Phase 3 and 4) and into any export of the data.

### Required citation

Zdrazil B, Felix E, Hunter F, Manners EJ, Blackshaw J, Corbett S, de Veij M,
Ioannidis H, Lopez DM, Mosquera JF, Magarinos MP, Bosc N, Arcila R, Kizilören T,
Gaulton A, Bento AP, Adasme MF, Monecke P, Landrum GA, Leach AR.
The ChEMBL Database in 2023: a drug discovery platform spanning multiple
bioactivity data types and time periods.
*Nucleic Acids Res.* 2024 Jan 5;52(D1):D1180-D1192. doi:10.1093/nar/gkad1004

### Share-alike obligation

CC BY-SA 3.0 is a share-alike licence. Anything in this project that is
**derived from ChEMBL data** may only be distributed under CC BY-SA 3.0 or a
compatible licence, with the attribution above. In this project that covers:

* the `source_chembl_chemreps` staging table (a verbatim copy of ChEMBL data);
* every `compound_properties` row whose `source_db` is `ChEMBL`, including the
  values computed locally from a ChEMBL structure (InChI, InChIKey,
  standardised SMILES) - these are adaptations of ChEMBL records;
* `compounds`, `compound_relationships` and `identity_conflicts` rows that were
  produced from ChEMBL records;
* any export, dump or downstream dataset that contains the above.

Changes made to ChEMBL data must be indicated. Here every locally computed
value is marked in the `derivation` column, and the unmodified source value is
kept beside it.

The share-alike obligation applies to the data. The source code in this
repository is not ChEMBL data and is not covered by it.

## Sources deliberately not used

DrugBank, CAS Common Chemistry and ZINC are excluded by the project brief
(non-commercial or unverifiable terms). No record from any of them is stored
here. Their terms were not re-checked as part of Phase 1.

## Software

RDKit (BSD 3-Clause licence) is used to parse structures and to compute InChI,
InChIKey and standardised structures. InChI and InChIKey generation uses the
IUPAC InChI software as built into RDKit.
