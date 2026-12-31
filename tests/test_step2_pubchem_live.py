"""Live PubChem tests. They call the real PUG-REST API.

    pytest -m live          run only these
    pytest -m "not live"    run everything except these

They assert on the STRUCTURE of the answers, never on chemical values, which
PubChem may legitimately change. The CIDs are just record numbers of three
long-established PubChem compound records; no chemistry is assumed about them.

If PubChem has blocked the network address the tests run from, they fail with
PubChemBlockedError. That is a true failure of the Phase 1 gate criterion
"tests passing, including the live API tests", not something to skip.
"""

import re

import pytest

from asthma_platform import pubchem

pytestmark = pytest.mark.live

KNOWN_CIDS = [2244, 3672, 2519]
INCHIKEY_SHAPE = re.compile(r"^[A-Z]{14}-[A-Z]{10}-[A-Z]$")


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    # A fresh cache directory, so the first call really goes to PubChem.
    return pubchem.PubChemClient(cache_dir=tmp_path_factory.mktemp("pubchem_cache"))


def test_property_table_structure_and_throttle_header(client):
    responses = client.compound_properties(KNOWN_CIDS, ["InChIKey", "MolecularFormula"])
    assert len(responses) == 1, "three CIDs fit in one batched request"
    response = responses[0]
    assert response.status_code == 200
    assert response.from_cache is False
    assert response.throttle_header, "PubChem sends X-Throttling-Control on every PUG-REST response"
    status = pubchem.parse_throttle_header(response.throttle_header)
    assert status.request_count in pubchem.SEVERITY
    assert status.request_time in pubchem.SEVERITY
    assert status.service in pubchem.SEVERITY

    rows = response.json()["PropertyTable"]["Properties"]
    assert sorted(row["CID"] for row in rows) == sorted(KNOWN_CIDS)
    for row in rows:
        assert INCHIKEY_SHAPE.match(row["InChIKey"])
        assert isinstance(row["MolecularFormula"], str) and row["MolecularFormula"]


def test_repeat_of_a_live_request_is_served_from_cache(client):
    before = client.network_requests
    again = client.compound_properties(KNOWN_CIDS, ["InChIKey", "MolecularFormula"])[0]
    assert again.from_cache is True
    assert client.network_requests == before


def test_inchikey_lookup_round_trip(client):
    cid = KNOWN_CIDS[0]
    table = client.compound_properties([cid], ["InChIKey"])[0].json()
    inchikey = table["PropertyTable"]["Properties"][0]["InChIKey"]
    found = client.cids_for_inchikey(inchikey).json()
    cids = found["IdentifierList"]["CID"]
    assert isinstance(cids, list) and all(isinstance(value, int) for value in cids)
    assert cid in cids


def test_unknown_record_is_a_4xx_and_is_not_retried(client):
    before = client.network_requests
    with pytest.raises(pubchem.PubChemRequestError) as caught:
        client.get("compound/cid/0/cids/JSON")
    assert 400 <= caught.value.status_code < 500
    assert client.network_requests == before + 1
