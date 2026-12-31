# Structure standardisation and identity - protocol v1

Code: `asthma_platform/standardise.py` and `asthma_platform/resolve.py`.
Tests: `tests/test_step3_identity.py` (real ChEMBL 37 records).
Tool: RDKit 2026.09.3, including its built-in InChI generator.

Every number on this page was measured on the 10,000-compound test set drawn
from ChEMBL 37 on 2026-12-31. Re-run `python -m asthma_platform.resolve
--report` and `python scripts/measure_standardisation_limits.py` to reproduce
them.

## 1. Two structures per compound, with different jobs

| | Original structure | Standardised structure |
| --- | --- | --- |
| What it is | The source SMILES, exactly as supplied | The result of the five steps below |
| Job | **Identity** | **Grouping** (salt -> parent, tautomers) |
| Key | InChIKey computed locally from it: `compounds.inchikey` | `standardised_inchikey` property |
| Ever changed? | Never | Recomputed if the protocol version changes |

The original is never overwritten. A salt stays a salt, with its own InChIKey
and its own row in `compounds`. The standardised structure is stored next to
it as additional properties.

**The standardised key is not an identity.** Two different compounds can
share one (that is its purpose). Never use it to merge records.

## 2. Identity

1. The InChI and InChIKey are computed locally with RDKit from the source
   SMILES (`compute_local_identity`). The source's own InChIKey is not trusted.
2. Both the source values and the local values are stored. Any disagreement
   goes into `identity_conflicts` (section 5).
3. Primary identity is the full 27-character InChIKey.
4. The first 14 characters (the connectivity or "skeleton" block) are stored
   and indexed as `compounds.inchikey_skeleton`. Two compounds with the same
   skeleton block and different full keys have the same atom connectivity and
   differ in stereochemistry, isotopes or charge state.

Note that a standard InChI already treats some hydrogen-shift tautomers as one
structure. That is a property of the InChI standard, not of this protocol.

## 3. The five steps

Always applied in this order, to every structure, by `standardise()`.

| # | Step | RDKit call | What it does |
| --- | --- | --- | --- |
| 1 | Sanitise | `Chem.MolFromSmiles` (sanitisation on, explicit hydrogens kept) | Parses the SMILES and checks valences and aromaticity. A structure RDKit rejects is recorded as failed; nothing is guessed. |
| 2 | Remove explicit hydrogens | `Chem.RemoveHs` | Hydrogens written as separate atoms become implicit. Isotope-labelled hydrogens are kept. |
| 3 | Largest organic fragment | `rdMolStandardize.LargestFragmentChooser(preferOrganic=True)` | Keeps one fragment: the largest one that is organic. Counter-ions, salt formers and solvent molecules are dropped. |
| 4 | Neutralise charges where unambiguous | `rdMolStandardize.Uncharger()` | Removes a charge when adding or removing a hydrogen does it (a carboxylate becomes a carboxylic acid). Charges that cannot be removed that way are left alone (a nitro group stays as it is). |
| 5 | Canonical tautomer | `rdMolStandardize.TautomerEnumerator().Canonicalize`, max 1000 tautomers, max 1000 transforms, `RemoveSp3Stereo=False`, `RemoveBondStereo=False` | Picks one representative from the structure's tautomers by RDKit's scoring rules, so that different tautomeric drawings of one compound get the same key. |

After step 5 the InChI and InChIKey of the result are computed. If any step
raises an error, the standardised fields are stored as NULL with the step name
and error as the reason; the compound still exists, keyed by its original
InChIKey.

### Why step 5 keeps stereochemistry

RDKit's default for step 5 deletes the stereochemistry of every centre and
double bond that *could* take part in tautomerism, which includes every
stereocentre next to a carbonyl group. Measured on the test set:

| Step 5 setting | Compounds whose standardised structure lost stereo information |
| --- | ---: |
| RDKit default | 1,459 of 10,000 |
| This protocol (stereo kept) | 149 of 10,000 |

With the default, two stereoisomers that differ at such a centre would get the
same standardised key and be linked as "same parent". This project must keep
stereoisomers distinguishable, so the default is switched off. The cost is
stated in section 7, limit 2. Where the two aims conflict, the protocol prefers
a missed link over a false one.

## 4. What is stored for each source record

All in `compound_properties`, each row with `source_db`, `source_record_id`,
`source_version` and `retrieved_at`.

| `field_name` | Origin | `derivation` |
| --- | --- | --- |
| `source_canonical_smiles` | copied from the source | NULL |
| `source_standard_inchi` | copied from the source | NULL |
| `source_standard_inchi_key` | copied from the source | NULL |
| `local_inchi` | computed from the source SMILES | RDKit version + protocol version |
| `local_inchikey` | computed from the source SMILES | same |
| `standardised_smiles` | five-step protocol | same |
| `standardised_inchi` | five-step protocol | same |
| `standardised_inchikey` | five-step protocol | same |
| `standardisation_steps_changed` | which steps altered the structure, or `none` | same |
| `standardisation_stereo_reduced` | `yes` if step 5 left less defined stereo than it was given | same |

A value that is missing is NULL with `null_reason` filled in. Example: ten
ChEMBL 37 records have an empty `standard_inchi` field in the source file;
for those, `source_standard_inchi` is NULL with the reason "source record has
an empty standard_inchi field".

## 5. Conflicts (`identity_conflicts`)

Recorded, never resolved. The compound keeps both values.

| `conflict_type` | Meaning |
| --- | --- |
| `inchikey_mismatch` | The InChIKey computed from the source SMILES differs from the source's InChIKey. `detail` says whether the 14-character connectivity block agrees. |
| `inchi_mismatch` | Same comparison for the full InChI string (skipped when the source InChI is empty). |
| `duplicate_local_inchikey` | Two source records give the same local InChIKey. They share one `compounds` row and both stay listed in `compound_source_records`. |

Each source record gets one status in `identity_resolution_log`:
`clean`, `conflict`, or `failed` (no local InChIKey could be computed; no
compound is created).

## 6. Relationships (`compound_relationships`)

Salts, free bases and stereoisomers are separate records. They are linked,
not merged.

| `relationship_type` | Rule |
| --- | --- |
| `standardises_to` | A's standardised InChIKey equals the identity InChIKey of another record B. Typical case: A is a salt, B is its parent. |
| `same_standardised_parent` | A and B have the same standardised InChIKey, and neither is that parent itself. Typical case: two salts of one base. |
| `same_connectivity` | A and B share the 14-character skeleton block and differ in the full key. Typical case: stereoisomers. |

## 7. Known limits

These are properties of the method. They are measured and flagged, not hidden.

1. **The canonical tautomer is a bookkeeping choice, not the form found in
   nature or drawn in the literature.** Example from the test set:
   CHEMBL1651006 is stored in ChEMBL with a five-membered ring carrying two
   C=O groups; RDKit's canonical tautomer is the aromatic form with two OH
   groups. Never show `standardised_smiles` to a user as "the structure".
   Show the original.
2. **Stereochemistry can still be lost in step 5** when the canonical tautomer
   turns a stereocentre into a flat centre (the example in limit 1 does this).
   149 of 10,000 compounds. Each one is flagged with
   `standardisation_stereo_reduced = yes`. For those, stereoisomers may share
   a standardised key; their identity InChIKeys remain different.
3. **Tautomer invariance is not guaranteed for stereo-defined centres.**
   Because stereo is kept, a compound drawn with a stereocentre and the same
   compound drawn in a tautomer where that centre is flat can get different
   standardised keys. They are then simply not linked.
4. **Step 5 is not always a fixed point.** Standardising an already
   standardised structure a second time gave a different InChIKey for
   2 of the 1,421 structures that standardisation had changed
   (of 10,000 in total).
5. **Step 3 keeps one fragment.** For a mixture or co-crystal of two organic
   molecules the smaller one is dropped from the standardised structure. The
   original, with all fragments, is kept.
6. **Step 2 did nothing on ChEMBL 37.** None of the 2,897,819 SMILES in the
   chemreps file contains an explicit `[H]` atom. The step is tested on a
   structure to which RDKit added explicit hydrogens.
7. **The test set is a sample.** It is every 289th row of the source file
   (2,897,819 // 10,000 = 289), starting at row 1: reproducible and spread
   over the whole file, but 10,000 of 2,897,819 structures. Rates measured on
   it are estimates for the full file.

## 8. Results on the 10,000-compound test set

| Outcome | Records |
| --- | ---: |
| clean (local InChIKey equals source InChIKey) | 9,990 |
| conflict | 10 |
| failed | 0 |
| compounds created | 10,000 |
| standardisation failed | 0 |

All 10 conflicts are of the same kind: the 14-character connectivity block
agrees and the stereochemistry block differs. In each, the source InChI
carries stereo information that the source SMILES does not carry, or carries
differently.

| Steps that changed the structure | Compounds |
| --- | ---: |
| none | 8,579 |
| canonical tautomer only | 1,000 |
| largest organic fragment only | 351 |
| largest organic fragment + neutralise charges | 41 |
| largest organic fragment + canonical tautomer | 26 |
| largest organic fragment + neutralise charges + canonical tautomer | 3 |

Relationship rows found inside the sample: 1 `standardises_to`,
1 `same_standardised_parent`, 2 `same_connectivity`. The numbers are small
because related records are rarely both in a 1-in-289 sample.

### Worked examples

**Clean, unchanged.** CHEMBL501136. Local InChIKey
`NXYWPSIXDZRKNY-UHFFFAOYSA-N` equals the source InChIKey. No step changed the
structure, so the standardised key is the same key.

**Clean, tautomer changed.** CHEMBL153534. Source SMILES
`Cc1cc(-c2csc(N=C(N)N)n2)cn1C`; standardised SMILES
`Cc1cc(-c2csc(=NC(=N)N)[nH]2)cn1C`. Both have InChIKey
`MFRNFCWYPYSFQQ-UHFFFAOYSA-N`.

**Salt and parent.** CHEMBL523576 has source SMILES
`Cl.O=C1CN(CCc2ncc[nH]2)C(=O)C2(CSC3=C2C(=O)c2ccccc2C3=O)N1`. Step 3 removes
the `Cl` fragment. The standardised InChIKey `ZQIMXNZYGQXXMI-UHFFFAOYSA-N` is
the identity InChIKey of CHEMBL1187837. Result: two separate `compounds` rows
and one `standardises_to` row from CHEMBL523576 to CHEMBL1187837.

**Charged salt.** CHEMBL181886, source SMILES `CC(=O)C(=O)[O-].[Na+]`.
Step 3 removes `[Na+]`, step 4 neutralises the anion. Standardised SMILES
`CC(=O)C(=O)O`.

**Conflict: stereo in the source InChI that is not in the source SMILES.**
CHEMBL4795376. Source InChIKey `ZVCMGHYSKYHFIP-VJCWWXEVSA-N`; InChIKey computed
from the source SMILES `ZVCMGHYSKYHFIP-UHFFFAOYSA-N`. The source InChI has a
double-bond stereo layer (`/b25-24-,35-26-,...`); the source SMILES has no
stereo marks, so the InChI computed from it has no such layer.

**Conflict: source SMILES and source InChI disagree on one double bond.**
CHEMBL4861433. Source InChIKey `XAOFUSOWRJMKQF-STHWQWGOSA-N`, local
`XAOFUSOWRJMKQF-VELNXIDQSA-N`. The source InChI says `15-8-`, the InChI
computed from the source SMILES says `15-8+`.

**Same connectivity.** CHEMBL1447075 (no stereo specified) and CHEMBL1651006
(stereo specified) share the skeleton block `DGHZMBHUUITTPP`. Two separate
rows, one `same_connectivity` link. This pair is also the example for limits 1
and 2: both standardise to `SVUVHYVACKCRIO-UHFFFAOYSA-N`, and CHEMBL1651006 is
flagged `standardisation_stereo_reduced = yes`.

**Failed.** None in this test set. The failure path is tested with a
deliberately invalid input (`tests/test_step3_identity.py`).
