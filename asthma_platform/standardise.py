"""Structure standardisation and local InChIKey computation.

The protocol is written up in docs/standardisation.md. It has five steps,
always applied in this order:

    1. sanitise                 (RDKit SMILES parser with sanitisation)
    2. remove explicit hydrogens
    3. keep the largest organic fragment (strips salts and solvents)
    4. neutralise charges where this is unambiguous
    5. canonical tautomer       (configured to keep stereochemistry)

The original structure is never changed. Standardisation produces a second,
separate structure that is stored alongside it.
"""

from dataclasses import dataclass, field

import rdkit
from rdkit import Chem, RDLogger
from rdkit.Chem.MolStandardize import rdMolStandardize

# RDKit prints a line for every unusual structure. The same information is
# returned in the result objects below, so the log is silenced.
RDLogger.DisableLog("rdApp.*")

PROTOCOL_VERSION = "1"
DERIVATION = f"RDKit {rdkit.__version__}; standardisation protocol v{PROTOCOL_VERSION}"

# Explicit limits for tautomer enumeration, so that a run is reproducible.
# These are RDKit's own defaults, written out rather than left implicit.
TAUTOMER_MAX_TAUTOMERS = 1000
TAUTOMER_MAX_TRANSFORMS = 1000

INCHIKEY_LENGTH = 27
SKELETON_LENGTH = 14


@dataclass
class LocalIdentity:
    """InChI and InChIKey computed locally from a source SMILES."""

    ok: bool
    inchi: str | None = None
    inchikey: str | None = None
    failure_reason: str | None = None


@dataclass
class StandardisedStructure:
    """Result of running the five-step protocol on one source SMILES."""

    ok: bool
    smiles: str | None = None
    inchi: str | None = None
    inchikey: str | None = None
    # Names of the steps that changed the structure, in order.
    steps_that_changed: list[str] = field(default_factory=list)
    # True when the tautomer step left fewer defined stereocentres or stereo
    # double bonds than it was given. See "Known limits" in docs/standardisation.md.
    stereo_reduced_by_tautomer_step: bool = False
    failure_reason: str | None = None


def skeleton(inchikey: str) -> str:
    """First block of an InChIKey: the connectivity (skeleton) hash."""
    return inchikey[:SKELETON_LENGTH]


def _parse(smiles: str, keep_explicit_hydrogens: bool = False) -> Chem.Mol | None:
    """Step 1. Parse and sanitise. Returns None if RDKit rejects the SMILES.

    RDKit's SMILES parser removes explicit hydrogens by default. The protocol
    keeps them at this point (keep_explicit_hydrogens=True) so that removing
    them is a separate, visible step 2.
    """
    if smiles is None or smiles.strip() == "":
        return None
    parameters = Chem.SmilesParserParams()
    parameters.removeHs = not keep_explicit_hydrogens
    return Chem.MolFromSmiles(smiles, parameters)


def _inchi_and_key(mol: Chem.Mol) -> tuple[str | None, str | None]:
    inchi = Chem.MolToInchi(mol)
    if not inchi:
        return None, None
    inchikey = Chem.InchiToInchiKey(inchi)
    if not inchikey or len(inchikey) != INCHIKEY_LENGTH:
        return inchi, None
    return inchi, inchikey


def compute_local_identity(smiles: str | None) -> LocalIdentity:
    """InChI and InChIKey of the structure exactly as the source supplied it.

    No standardisation is applied here: a salt stays a salt.
    """
    if smiles is None or smiles.strip() == "":
        return LocalIdentity(ok=False, failure_reason="source SMILES is empty")
    try:
        mol = _parse(smiles)
    except Exception as exc:  # RDKit raises plain exceptions from C++
        return LocalIdentity(ok=False, failure_reason=f"RDKit parse error: {exc}")
    if mol is None:
        return LocalIdentity(ok=False, failure_reason="RDKit could not parse or sanitise the source SMILES")
    try:
        inchi, inchikey = _inchi_and_key(mol)
    except Exception as exc:
        return LocalIdentity(ok=False, failure_reason=f"InChI generation error: {exc}")
    if inchi is None:
        return LocalIdentity(ok=False, failure_reason="InChI generation returned nothing")
    if inchikey is None:
        return LocalIdentity(ok=False, inchi=inchi, failure_reason="InChIKey generation returned nothing")
    return LocalIdentity(ok=True, inchi=inchi, inchikey=inchikey)


def _tautomer_enumerator() -> rdMolStandardize.TautomerEnumerator:
    enumerator = rdMolStandardize.TautomerEnumerator()
    enumerator.SetMaxTautomers(TAUTOMER_MAX_TAUTOMERS)
    enumerator.SetMaxTransforms(TAUTOMER_MAX_TRANSFORMS)
    # RDKit's default removes stereochemistry from every centre and double bond
    # that could take part in tautomerism (for example any stereocentre next to
    # a carbonyl). Measured on the 10,000-compound test set, that default removed
    # stereo information from 1,459 compounds. Distinct stereoisomers must stay
    # distinguishable in this project, so stereochemistry is kept.
    enumerator.SetRemoveSp3Stereo(False)
    enumerator.SetRemoveBondStereo(False)
    return enumerator


_DEFINED_BOND_STEREO = (
    Chem.BondStereo.STEREOE, Chem.BondStereo.STEREOZ,
    Chem.BondStereo.STEREOCIS, Chem.BondStereo.STEREOTRANS,
)


def defined_stereo_count(smiles: str) -> int:
    """Number of defined stereocentres plus defined stereo double bonds."""
    mol = Chem.MolFromSmiles(smiles)
    centres = Chem.FindMolChiralCenters(mol, includeUnassigned=False, useLegacyImplementation=False)
    bonds = [bond for bond in mol.GetBonds() if bond.GetStereo() in _DEFINED_BOND_STEREO]
    return len(centres) + len(bonds)


def standardise(smiles: str | None) -> StandardisedStructure:
    """Run the five-step protocol on one source SMILES."""
    if smiles is None or smiles.strip() == "":
        return StandardisedStructure(ok=False, failure_reason="source SMILES is empty")

    step = "sanitise"
    try:
        mol = _parse(smiles, keep_explicit_hydrogens=True)
        if mol is None:
            return StandardisedStructure(
                ok=False, failure_reason="step 'sanitise': RDKit could not parse or sanitise the source SMILES"
            )
        changed: list[str] = []
        before = Chem.MolToSmiles(mol)

        step = "remove_explicit_hydrogens"
        mol = Chem.RemoveHs(mol)
        after = Chem.MolToSmiles(mol)
        if after != before:
            changed.append(step)
        before = after

        step = "largest_organic_fragment"
        mol = rdMolStandardize.LargestFragmentChooser(preferOrganic=True).choose(mol)
        after = Chem.MolToSmiles(mol)
        if after != before:
            changed.append(step)
        before = after

        step = "neutralise_charges"
        mol = rdMolStandardize.Uncharger().uncharge(mol)
        after = Chem.MolToSmiles(mol)
        if after != before:
            changed.append(step)
        before = after

        step = "canonical_tautomer"
        mol = _tautomer_enumerator().Canonicalize(mol)
        after = Chem.MolToSmiles(mol)
        stereo_reduced = False
        if after != before:
            changed.append(step)
            stereo_reduced = defined_stereo_count(after) < defined_stereo_count(before)

        step = "inchi_of_standardised_structure"
        inchi, inchikey = _inchi_and_key(mol)
    except Exception as exc:
        return StandardisedStructure(ok=False, failure_reason=f"step '{step}': {exc}")

    if inchi is None or inchikey is None:
        return StandardisedStructure(
            ok=False, smiles=after, failure_reason="step 'inchi_of_standardised_structure': no InChI or InChIKey"
        )
    return StandardisedStructure(
        ok=True, smiles=after, inchi=inchi, inchikey=inchikey, steps_that_changed=changed,
        stereo_reduced_by_tautomer_step=stereo_reduced,
    )
